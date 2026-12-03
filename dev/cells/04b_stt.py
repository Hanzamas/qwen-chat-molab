import ctypes as _ctypes
import importlib as _importlib
import importlib.util as _imputil


class SpeechToText:
    """Local speech-to-text with faster-whisper (CTranslate2). Nothing is imported until it is installed and loaded on
    request, in a background thread, so the notebook also runs where the package is missing. The model runs on the GPU
    only when vLLM leaves enough VRAM; otherwise on the CPU (int8)."""

    LANGS = ("de", "en", "id")
    MAX_BYTES = 25 * 1024 * 1024  # largest recording accepted
    # VRAM the model takes on the GPU (float16 weights, CUDA context, work buffers), in GB, rounded up.
    VRAM_GB = {"tiny": 0.8, "base": 0.9, "small": 1.3, "medium": 2.6, "turbo": 2.4, "large-v3-turbo": 2.4}
    VRAM_DEFAULT_GB = 4.5  # large models
    VRAM_MARGIN_GB = 2.0   # kept free on top, for vLLM's and llama.cpp's own spikes
    VLLM_SHARE = 0.94      # the most --gpu-memory-utilization ServerManager gives vLLM (less with the embedder)

    def __init__(self):
        self.lock = threading.Lock()      # guards state and model
        self.run_lock = threading.Lock()  # one transcription at a time
        self.model = None
        self.thread = None
        self.state = {"state": "missing", "device": "", "model": CFG.STT_MODEL, "error": "", "note": ""}
        self.log_file = CFG.LOG_DIR / "stt.log"
        self.log_text = ""

    # ---------- info ----------

    def status(self):
        """{"state": "missing" | "installing" | "ready" | "error", "device": "cuda" | "cpu" | "", "model", "error", "note"}.
        Cheap: called every few seconds for the widget's server info."""
        with self.lock:
            return dict(self.state)

    @staticmethod
    def installed():
        try:
            return _imputil.find_spec("faster_whisper") is not None
        except (ImportError, ValueError):  # ValueError: a module put in sys.modules without a spec
            return "faster_whisper" in sys.modules

    @classmethod
    def pick_device(cls, gpu, model="small"):
        """("cuda" | "cpu", reason). gpu is Sys.gpu_line(). vLLM claims VLLM_SHARE of the card when it starts, so
        whatever runs beside it must fit in the rest, even while no model server runs yet; CUDA only when that rest,
        minus what is in use now, still holds the model plus a margin."""
        force = os.environ.get("QCHAT_STT_DEVICE", "").strip().lower()
        if force in ("cpu", "cuda"):
            return force, "set by QCHAT_STT_DEVICE"
        if not gpu or not gpu.get("total_gb"):
            return "cpu", "no NVIDIA GPU found"
        free = gpu["total_gb"] - gpu["used_gb"]
        room = min(free, gpu["total_gb"] * (1 - cls.VLLM_SHARE))
        need = cls.VRAM_GB.get(model, cls.VRAM_DEFAULT_GB) + cls.VRAM_MARGIN_GB
        if room >= need:
            return "cuda", f"{room:.1f} GB VRAM to spare, Whisper needs {need:.1f} with the margin"
        return "cpu", f"only {room:.1f} GB VRAM to spare (Whisper needs {need:.1f} with the margin), so it runs on the CPU"

    # ---------- install / load ----------

    def start(self, install=True):
        """Install (when needed and install is true) and load in a background thread.
        False when that already runs or the model is ready."""
        with self.lock:
            if self.state["state"] in ("installing", "ready"):
                return False
            self.state.update(state="installing", device="", error="", note="Starting")
            self.thread = threading.Thread(target=self._setup, args=(install,), daemon=True)
            self.thread.start()
        return True

    def _setup(self, install=True):
        try:
            if install:
                device, _ = self.pick_device(Sys.gpu_line(), CFG.STT_MODEL)
                self.install(cuda=device == "cuda")
            self.load()
        except Exception as e:
            with self.lock:
                self.model = None
                self.state.update(state="error", device="", error=f"{type(e).__name__}: {e}"[:3000], note="")

    def _note(self, text):
        with self.lock:
            self.state["note"] = text

    def _log(self, title, text, code):
        status = "running" if code is None else ("done" if code == 0 else f"failed (exit {code})")
        self.log_text = f"{title}: {status}\n{text}"
        try:
            self.log_file.write_text(self.log_text)
        except OSError:
            pass

    def install(self, cuda=False):
        """pip-install the pinned faster-whisper into the kernel's Python, the way ServerManager installs PIP_PINS
        (vLLM keeps its own venv and is not touched). With cuda, also cuBLAS 12 when no copy is found.
        The app's huggingface_hub pin goes along, so the resolver cannot move it. Returns True when pip ran."""
        need_cublas = cuda and not self._load_cublas()
        if self.installed() and not need_cublas:
            return False
        self._note("Installing packages")
        hub = "huggingface_hub[hf_xet]"
        pins = {**CFG.STT_PINS, **(CFG.STT_CUBLAS if need_cublas else {}), hub: CFG.PIP_PINS[hub]}
        spec = " ".join(f"'{k}=={v}'" for k, v in pins.items())
        code = Sys.run_live(f"uv pip install --python {sys.executable} {spec} || {sys.executable} -m pip install -q {spec}",
                            "Whisper packages", self._log)
        if code != 0:
            tail = "\n".join(self.log_text.splitlines()[-8:])
            raise RuntimeError(f"installing faster-whisper failed (exit {code}). Log: {self.log_file}\n{tail}")
        _importlib.invalidate_caches()
        if not self.installed():
            raise RuntimeError("faster-whisper was installed but cannot be imported. Restart the kernel and try again.")
        return True

    @staticmethod
    def _load_cublas():
        """CTranslate2 opens libcublas.so.12 by name at its first GPU call. A pip copy (nvidia-cublas-cu12) is not on
        the loader path of this already running process, so it is loaded here by full path; the later open by name
        then finds it. Returns where it came from, or "" when there is none."""
        for root in sys.path:
            lib = Path(root or ".") / "nvidia" / "cublas" / "lib"
            if (lib / "libcublas.so.12").exists():
                try:
                    for name in ("libcublasLt.so.12", "libcublas.so.12"):
                        _ctypes.CDLL(str(lib / name), mode=_ctypes.RTLD_GLOBAL)
                    return str(lib)
                except OSError:
                    pass
        try:
            _ctypes.CDLL("libcublas.so.12", mode=_ctypes.RTLD_GLOBAL)
            return "system"
        except OSError:
            return ""

    def load(self):
        """Download (faster-whisper's own Hugging Face download, pinned revision for the default model) and load.
        A GPU that fails the warm-up (no kernels for it, a missing library, out of memory) falls back to the CPU."""
        import faster_whisper  # here, not at the top: the notebook loads without it

        device, why = self.pick_device(Sys.gpu_line(), CFG.STT_MODEL)
        if device == "cuda" and not self._load_cublas():
            device, why = "cpu", "cuBLAS for CUDA 12 not found, so it runs on the CPU"
        model = None
        if device == "cuda":
            self._note("Downloading (first time) and loading the model on the GPU")
            try:
                model = self._make(faster_whisper, "cuda", "float16")
            except Exception as e:
                device, why = "cpu", f"the GPU failed ({type(e).__name__}: {str(e)[:300]}), so it runs on the CPU"
        if model is None:
            self._note("Downloading (first time) and loading the model on the CPU")
            model = self._make(faster_whisper, "cpu", "int8")
        with self.lock:
            self.model = model
            self.state.update(state="ready", device=device, error="", note=why)
        return device

    @staticmethod
    def _make(fw, device, compute_type):
        import numpy

        model = fw.WhisperModel(CFG.STT_MODEL, device=device, compute_type=compute_type,
                                cpu_threads=max(1, min(8, os.cpu_count() or 4)),
                                download_root=str(CFG.MODEL_DIR / "whisper"), revision=CFG.STT_REVISION)
        # One second of silence through the encoder and decoder: a GPU problem shows up now, not on the first recording.
        segments, _ = model.transcribe(numpy.zeros(16000, dtype=numpy.float32), language="en", beam_size=1,
                                       vad_filter=False, without_timestamps=True)
        list(segments)
        return model

    # ---------- use ----------

    def transcribe(self, audio, mime="", lang=""):
        """Text of a recording (webm/opus, ogg, wav, mp4, ...) decoded from memory by faster-whisper's bundled PyAV.
        lang (de / en / id) is a hint; anything else lets Whisper detect the language. Silence gives ""."""
        import faster_whisper

        with self.lock:
            model, device = self.model, self.state["device"]
        if model is None:
            raise RuntimeError("Whisper is not loaded.")
        try:
            wave = faster_whisper.decode_audio(io.BytesIO(audio), sampling_rate=16000)
        except Exception as e:
            raise ValueError(f"couldn't decode the recording ({mime or 'unknown type'}): {e}") from e
        if not len(wave):
            return ""
        with self.run_lock:
            segments, _ = model.transcribe(wave, language=lang if lang in self.LANGS else None,
                                           beam_size=2 if device == "cuda" else 1, temperature=0.0, vad_filter=True,
                                           condition_on_previous_text=False, without_timestamps=True)
            return " ".join(s.text.strip() for s in segments if s.text.strip()).strip()


STT = SpeechToText()
