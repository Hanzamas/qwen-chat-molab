import http.server as _hs


def _make_proxy(upstream, ctx_len):
    """HTTP handler that forwards to llama-server and adds what the chat expects from vLLM:
    max_model_len in /v1/models and /tokenize with chat messages."""

    class Proxy(_hs.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):
            pass

        def _call(self, method, path, body=None):
            hdr = {k: v for k, v in self.headers.items() if k.lower() in ("authorization", "content-type", "accept")}
            return urllib.request.urlopen(urllib.request.Request(upstream + path, data=body, method=method, headers=hdr),
                                          timeout=7200)

        def _json(self, code, obj):
            data = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _handle(self, method):
            body = self.rfile.read(int(self.headers.get("Content-Length") or 0)) if method == "POST" else None
            try:
                if method == "GET" and self.path.startswith("/v1/models"):
                    d = json.loads(self._call("GET", self.path).read())
                    for m in d.get("data", []):
                        m["max_model_len"] = ctx_len
                    return self._json(200, d)
                if method == "POST" and self.path == "/tokenize" and b'"messages"' in (body or b""):
                    req = json.loads(body)
                    req.pop("model", None)
                    prompt = json.loads(self._call("POST", "/apply-template", json.dumps(req).encode()).read())["prompt"]
                    toks = json.loads(self._call("POST", "/tokenize", json.dumps({"content": prompt}).encode()).read())["tokens"]
                    return self._json(200, {"count": len(toks)})
                resp = self._call(method, self.path, body)
                self.send_response(resp.status)
                self.send_header("Content-Type", resp.headers.get("Content-Type", "application/json"))
                self.send_header("Transfer-Encoding", "chunked")
                self.end_headers()
                while True:
                    chunk = resp.read1(65536)
                    if not chunk:
                        break
                    self.wfile.write(b"%x\r\n%s\r\n" % (len(chunk), chunk))
                    self.wfile.flush()
                self.wfile.write(b"0\r\n\r\n")
            except urllib.error.HTTPError as e:
                self._json(e.code, {"error": e.read().decode("utf-8", "replace")[:2000]})
            except (BrokenPipeError, ConnectionResetError):
                pass
            except Exception as e:
                self._json(503, {"error": f"{type(e).__name__}: {e}"})

        def do_GET(self):
            self._handle("GET")

        def do_POST(self):
            self._handle("POST")

    return Proxy


# Merges a PEFT LoRA on lm_head into a safetensors checkpoint: W = W0 + alpha/r * B @ A. Runs with the vLLM venv's
# Python (torch, safetensors). W0 is kept once as .lm_head.orig and every merge starts from it, so running it again,
# or with another LoRA revision, gives the same file. Args: model dir, LoRA dir, tag (the LoRA revision).
_MERGE_LM_HEAD = r"""
import json, os, sys
from pathlib import Path
import torch
from safetensors import safe_open
from safetensors.torch import load_file, save_file

model, lora, tag = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
done = model / ".lm-lora"
if done.exists() and done.read_text() == tag:
    print("lm_head already has LoRA", tag[:12])
    sys.exit(0)
shard = model / json.loads((model / "model.safetensors.index.json").read_text())["weight_map"]["lm_head.weight"]
orig = model / ".lm_head.orig"
if not orig.exists():
    with safe_open(str(shard), "pt") as f:
        w0 = f.get_tensor("lm_head.weight")
    save_file({"lm_head.weight": w0}, str(orig) + ".tmp")
    os.replace(str(orig) + ".tmp", orig)
cfg = json.loads((lora / "adapter_config.json").read_text())
ad = load_file(str(lora / "adapter_model.safetensors"))
a = next(v for k, v in ad.items() if k.endswith("lm_head.lora_A.weight")).float()
b = next(v for k, v in ad.items() if k.endswith("lm_head.lora_B.weight")).float()
scale = cfg["lora_alpha"] / (cfg["r"] ** 0.5 if cfg.get("use_rslora") else cfg["r"])
w = load_file(str(orig))["lm_head.weight"]
assert tuple(w.shape) == (b.shape[0], a.shape[1]), (tuple(w.shape), tuple(b.shape), tuple(a.shape))
for i in range(0, w.shape[0], 16384):  # in row blocks: a float32 copy of the whole head would be 2 GB more
    w[i:i + 16384] = (w[i:i + 16384].float() + scale * (b[i:i + 16384] @ a)).to(w.dtype)
with safe_open(str(shard), "pt") as f:
    meta = f.metadata()
    tensors = {k: f.get_tensor(k) for k in f.keys()}
tensors["lm_head.weight"] = w
save_file(tensors, str(shard) + ".tmp", metadata=meta)
os.replace(str(shard) + ".tmp", shard)
done.write_text(tag)
print("lm_head merged with LoRA", tag[:12], "rank", a.shape[0], "scale", scale, "in", shard.name)
"""


class ServerManager:
    """Install, start and stop the model server (vLLM or llama.cpp) and the embedder.
    Used by the control cells and by the chat's model switcher."""

    WATCH_EVERY = 3  # seconds between two looks at the model server
    LOAD_EVERY = 1  # while it loads: READY shows up to two seconds sooner (a local health check costs nothing)
    # A server process that runs but never answers its health check is given up after this (loading a large model
    # from a slow disk and compiling kernels takes a while, so it is generous).
    START_TIMEOUT = float(os.environ.get("QCHAT_START_TIMEOUT", "2700"))
    # A server that crashes after READY is started again by itself, at most this many times in this many seconds.
    RESTART_LIMIT, RESTART_WINDOW = 2, 30 * 60

    def __init__(self, adopt=None):
        """adopt: the manager of the previous run of this cell (already retired). Its model server processes keep
        running and are watched from here on."""
        self.lock = threading.RLock()
        self.pid = {k: CFG.WORK / f"{k}.pid" for k in ("vllm", "llama", "embed", "rerank")}
        self.logf = {k: CFG.LOG_DIR / f"{k}.log" for k in ("vllm", "llama", "embed", "rerank")}
        self.state_file = CFG.WORK / "server.json"
        self.proxy = None
        self.procs = dict(adopt.procs) if adopt is not None else {}
        self.gen = getattr(adopt, "gen", 0) + 1 if adopt is not None else 0
        self.dead = False
        # priority: vLLM schedules by request priority (LLM.lane); parallel: requests it serves at once;
        # files: what the server was started from (a restart after a crash uses them); restarts: when it was restarted.
        self.state = {"phase": "idle", "preset": None, "ctx": None, "mtp": False, "embed": False,
                      "warnings": [], "error": "", "started": None, "priority": False, "parallel": 1,
                      "files": {}, "restarts": []}
        try:
            saved = json.loads(self.state_file.read_text())
            # the previous manager of this kernel was retired in the middle of a restart after a crash: finish it
            restarting = adopt is not None and saved.get("phase") == "restarting"
            if saved.get("preset") and (restarting or any(self._alive(k) for k in ("vllm", "llama"))):
                self.state.update(saved)
                if saved.get("backend") == "llama" and self._alive("llama"):
                    self._start_proxy(saved["ctx"])
                # nobody watches an adopted server otherwise: it would stay "loading", or stay green after a crash
                p = PRESETS.get(saved["preset"])
                if p and restarting:
                    threading.Thread(target=self._restart, args=(p, p["backend"], self.gen), daemon=True).start()
                elif p and self.state.get("phase") in ("loading", "ready"):
                    threading.Thread(target=self._watch, args=(p, {}, saved.get("ctx"), self.gen), daemon=True).start()
        except (FileNotFoundError, ValueError):
            pass

    def retire(self):
        """A newer manager takes over (the cell ran again): free the proxy's port and end this one's watchers and any
        launch still downloading. The model server processes keep running for the new manager to adopt."""
        with self.lock:
            self.dead = True
            self.gen = getattr(self, "gen", 0) + 1
            if self.proxy:
                self.proxy.shutdown()
                self.proxy.server_close()
                self.proxy = None

    def _alive(self, backend):
        """The backend's process runs: our own child, or one started by an earlier run of the cell (by its pid file)."""
        proc = self.procs.get(backend)
        if proc is not None:
            return proc.poll() is None
        return bool(Sys.pid_alive(self.pid[backend]))

    # ---------- info ----------

    def preset(self):
        return PRESETS.get(self.state.get("preset") or "")

    def current(self):
        """What the chat needs: URLs, the preset, the context length."""
        root = CFG.BASE_URL.rstrip("/").removesuffix("/v1") if CFG.BASE_URL else f"http://127.0.0.1:{CFG.PORT}"
        return {"root_url": root, "base_url": root + "/v1", "health_url": root + "/health",
                "preset_name": self.state.get("preset"), "preset": self.preset(), "ctx": self.state.get("ctx"),
                "phase": self.state.get("phase"), "warnings": list(self.state.get("warnings") or [])}

    def ready(self):
        cur = self.current()
        if CFG.BASE_URL:
            return Sys.http("GET", cur["health_url"], timeout=2)[0] == 200
        return self.state.get("phase") == "ready" and Sys.http("GET", cur["health_url"], timeout=2)[0] == 200

    def status(self):
        self.check()
        backend = (self.preset() or {}).get("backend")
        log = self.logf.get(backend) if backend else None
        return {**self.state, "backend": backend,
                "log": Sys.tail(log, 40) if log else "", "errors": Sys.log_errors(log) if log else "",
                "embed_ready": self.embed_ready(), **self._rerank_status()}

    def check(self):
        """A server that was loading or ready and whose process has ended is failed now, with the log's error lines,
        or started again (_died) (the widget asks every few seconds; the watcher may be a few seconds away). Never
        waits for the lock."""
        p = self.preset()
        if not p or self.dead or self.state.get("phase") not in ("loading", "ready"):
            return
        backend = p["backend"]
        if backend not in self.procs:
            return  # not started by this kernel: the watcher follows it by its pid file
        if not self.lock.acquire(blocking=False):
            return  # a start or stop is running: it sets the phase itself
        try:
            if self.preset() is p and self.state.get("phase") in ("loading", "ready") and not self._alive(backend):
                self._died(p, backend, self.state.get("phase"))
        finally:
            self.lock.release()

    def _save(self):
        self.state["backend"] = (self.preset() or {}).get("backend")
        self.state_file.write_text(json.dumps(self.state))

    # ---------- install ----------

    def install(self, log=None):
        """Compiler bits, browser tools, vLLM (own venv), llama.cpp (pinned release). Safe to run again."""
        log = log or Sys.cell_log
        gpu = subprocess.run("nvidia-smi --query-gpu=driver_version --format=csv,noheader", shell=True,
                             capture_output=True, text=True).stdout.strip()
        try:
            driver = int(gpu.split(".")[0])
        except ValueError:
            driver = 0
        if not driver:
            raise RuntimeError("No GPU detected. Turn on a GPU in notebook specs, then run Install again.")
        # Triton needs cc, FlashInfer JIT needs ninja and links -lcudart from nvidia/cu13/lib64,
        # where the pip CUDA runtime only ships libcudart.so.13.
        Sys.run_live(
            "(command -v cc && command -v ninja) >/dev/null && echo 'cc + ninja present' "
            "|| (apt-get -qq update && apt-get -qq install -y gcc g++ ninja-build >/dev/null && echo 'gcc + ninja installed') "
            "|| echo 'gcc/ninja install failed'; "
            "for D in /usr/local/lib/python3.*/site-packages/nvidia/cu13 "
            f"{CFG.VENV}/lib/python3.*/site-packages/nvidia/cu13; do "
            "[ -d \"$D\" ] || continue; L=$(find \"$D\" -name 'libcudart.so.1*' | head -1); "
            "[ -n \"$L\" ] && mkdir -p \"$D/lib64\" && ln -sf \"$L\" \"$D/lib64/libcudart.so\" && echo \"libcudart.so -> $L\"; done",
            "Compiler setup", log)
        pins = " ".join(f"'{k}=={v}'" for k, v in CFG.PIP_PINS.items())
        code = Sys.run_live(
            f"(uv pip install --python {sys.executable} {pins} || {sys.executable} -m pip install -q {pins}) "
            f"&& {sys.executable} -m playwright install --with-deps chromium firefox "
            f"&& {sys.executable} -m camoufox fetch",
            "Kernel packages + Camoufox + Playwright", log)
        if code != 0:
            raise RuntimeError("Installing the kernel packages failed. See the log above.")
        CFG.VLLM_VERSION = CFG.VLLM_VERSIONS["cu129" if driver < 580 else "cu132"]
        CFG.VLLM_OK = CFG.VENV / f".install-ok-{CFG.VLLM_VERSION}"
        if not CFG.VLLM_OK.exists():
            # The nightly wheel comes from the index of its commit; uv puts that index before PyPI for vllm.
            pkg = (f'"https://github.com/vllm-project/vllm/releases/download/v{CFG.VLLM_VERSION}/'
                   f'vllm-{CFG.VLLM_VERSION}+cu129-cp38-abi3-manylinux_2_28_x86_64.whl" --torch-backend=cu129'
                   if driver < 580 else
                   f"'vllm=={CFG.VLLM_VERSION}' --extra-index-url https://wheels.vllm.ai/{CFG.VLLM_COMMIT} "
                   "--torch-backend=cu132")
            code = Sys.run_live(
                f"set -e; {CFG.UV_NET}uv venv --allow-existing {CFG.VENV}; uv pip install --python {CFG.VENV}/bin/python {pkg}; "
                f"{CFG.VLLM_BIN} download-kernels || echo 'download-kernels skipped'",
                f"vLLM {CFG.VLLM_VERSION}", log)
            if code != 0:
                raise RuntimeError("Installing vLLM failed. See the log above.")
            CFG.VLLM_OK.touch()
        if not self.llama_bin():
            code = Sys.run_live(self.llama_install_cmd(), f"llama.cpp {CFG.LLAMA_TAG}", log)
            if code != 0 or not self.llama_bin():
                raise RuntimeError("Installing llama.cpp failed. See the log above.")
        return True

    @staticmethod
    def llama_install_cmd():
        """Shell command that downloads the pinned llama.cpp release files, checks their sha256 and unpacks them."""
        base = f"https://github.com/ggml-org/llama.cpp/releases/download/{CFG.LLAMA_TAG}"
        steps = [f"rm -rf {CFG.LLAMA_DIR}", f"mkdir -p {CFG.LLAMA_DIR}", f"cd {CFG.LLAMA_DIR}"]
        for name, sha in CFG.LLAMA_ASSETS.items():
            steps += [f"curl -fL --retry 5 --retry-all-errors --retry-delay 3 -o '{name}' '{base}/{name}'",
                      f"echo '{sha}  {name}' | sha256sum -c -", f"tar xzf '{name}'", f"rm '{name}'"]
        return "set -e; " + "; ".join(steps) + "; find . -name llama-server -type f"

    def installed(self):
        return any(ok.exists() for ok in CFG.VLLM_OKS) and bool(self.llama_bin())

    @staticmethod
    def vllm_bin(p=None):
        """The vllm executable of a preset: its fork's venv (vllm_fork) or the nightly one."""
        fork = CFG.VLLM_FORKS.get((p or {}).get("vllm_fork") or "")
        return fork["venv"] / "bin" / "vllm" if fork else CFG.VLLM_BIN

    @staticmethod
    def fork_env(base=None):
        """The environment for a vLLM fork's own Python (3.12): the kernel's (molab: Python 3.13 in /tmp/uv-venv)
        leaks its site-packages into it, and torch then imports the kernel's numpy ("numpy._core._multiarray_umath").
        Unsetting PYTHONPATH was not enough; what works is what env -i gave: no PYTHON*/VIRTUAL_ENV/CONDA variables,
        nothing that names the kernel's environment, and a PATH without it."""
        base = dict(os.environ if base is None else base)
        kernel = os.path.dirname(os.path.dirname(sys.executable))  # /tmp/uv-venv on molab

        def leaks(v):
            return "uv-venv" in v or (kernel not in ("", "/", "/usr", "/usr/local") and kernel in v)
        out = {k: v for k, v in base.items()
               if not k.startswith(("PYTHON", "CONDA", "UV_PROJECT")) and k not in ("VIRTUAL_ENV", "PATH") and not leaks(v)}
        out["PATH"] = ":".join(d for d in (base.get("PATH") or "/usr/local/bin:/usr/bin:/bin").split(":")
                               if d and not leaks(d)) or "/usr/local/bin:/usr/bin:/bin"
        return out

    @staticmethod
    def fork_install_cmd(name):
        """Shell command that builds a vLLM fork's venv on a fresh machine: the pinned vLLM nightly wheel (reinstalled
        each time, so its files are clean before any patches), then, if the fork has them, its patches applied to the
        site-packages with patch -p1 --fuzz=0 and the b12x kernels of a FlashInfer fork, patched, copied over the
        installed ones. Runs in fork_env() (the kernel's Python 3.13 must not leak in). Its output also goes to
        LOG_DIR/fork-<name>.log."""
        f = CFG.VLLM_FORKS[name]
        py = f"{f['venv']}/bin/python"
        get = "curl -fsSL --retry 5 --retry-all-errors --retry-delay 3"
        steps = [f"set -e; exec > >(tee {CFG.LOG_DIR}/fork-{name}.log) 2>&1; {CFG.UV_NET}"]
        if f.get("patches"):
            steps.append("for T in git patch curl; do command -v $T >/dev/null || NEED=1; done; "
                         "[ -z \"$NEED\" ] || (apt-get -qq update && apt-get -qq install -y git patch curl >/dev/null)")
        steps += [
            f"uv venv --python 3.12 --allow-existing {f['venv']}",
            f"uv pip install --python {py} 'vllm=={f['vllm']}' {f.get('extra', '')} --reinstall-package vllm "
            f"--extra-index-url https://wheels.vllm.ai/{f['commit']} --torch-backend=cu132",
        ]
        if f.get("patches"):
            repo, rev, vllm_patches, fi_patches = f["patches"]
            base = f"https://huggingface.co/{repo}/resolve/{rev}"
            steps += [
                f"S=$({py} -c 'import sysconfig; print(sysconfig.get_paths()[\"purelib\"])'); W=$(mktemp -d)",
                *[f"{get} -o $W/{p}.patch {base}/patches/{p}.patch" for p in vllm_patches],
                *[f"{get} -o $W/{p}.diff {base}/patches-b12x/{p}.diff" for p in fi_patches],
                f'cd "$S"; for P in $W/*.patch; do echo "patch $(basename $P)"; patch -p1 --fuzz=0 --no-backup-if-mismatch < $P; done',
            ]
            if f.get("flashinfer"):
                fi_repo, fi_commit = f["flashinfer"]
                steps += [
                    f"mkdir $W/fi; {get} https://github.com/{fi_repo}/archive/{fi_commit}.tar.gz | tar -xz -C $W/fi "
                    "--strip-components=1 --wildcards '*/flashinfer/experimental/b12x/*' '*/tests/experimental/b12x/*' "
                    "'*/_flashinfer_device_constants.py' '*/_flashinfer_filelock.py'",
                    'cd $W/fi; for P in $W/*.diff; do echo "patch $(basename $P)"; patch -p1 --fuzz=0 --no-backup-if-mismatch < $P; done',
                    'rm -rf "$S/flashinfer/experimental/b12x" "$S/b12x"; mkdir -p "$S/flashinfer/experimental"; '
                    'cp -r flashinfer/experimental/b12x "$S/flashinfer/experimental/b12x"; '
                    'cp -r flashinfer/experimental/b12x/_compat/b12x "$S/b12x"; rm -rf "$S/flashinfer/experimental/b12x/_compat"; '
                    'cp _flashinfer_*.py "$S/"',
                ]
            steps.append("cd /; rm -rf $W")
        steps += [
            # The fork's server compiles kernels at run time against a CUDA of its own: molab's /usr/local/cuda has no
            # CCCL headers (Humming: "cannot open source file cuda/std/cstdint"), and the kernel's CUDA_HOME (the pip
            # CUDA of its Python 3.13) pairs an nvcc with headers of another version (FlashInfer: "CUDA compiler and
            # CUDA toolkit headers are incompatible"). The venv's pip CUDA 13 comes as one set with torch: a CUDA root
            # made of links to it is CUDA_HOME, CUDA_PATH and PATH (_launch). Humming takes, among the CUDAs of
            # torch's major version that have cuda_runtime.h, the one with the highest minor version (version.json),
            # and adds its include/cccl. Checked here: the headers it needs, and an nvcc that matches them.
            f"NV=$({py} -c 'import nvidia, os; print(os.path.join(list(nvidia.__path__)[0], \"cu13\"))'); "
            f"C={f['venv']}/cuda; rm -rf $C; mkdir -p $C; "
            "for D in include bin lib; do [ -e $NV/$D ] && ln -s $NV/$D $C/$D; done; "
            # FlashInfer links its JIT kernels with -L$CUDA_HOME/lib64 -lcudart, and the pip CUDA runtime ships only
            # libcudart.so.13 in lib/ ("ld: cannot find -lcudart"): lib64 holds links to lib/ plus libcudart.so.
            "mkdir -p $C/lib64; if [ -d $NV/lib ]; then for F in $NV/lib/*; do ln -s $F $C/lib64/; done; fi; "
            "L=$(find $NV -name 'libcudart.so.1*' | head -1); [ -n \"$L\" ] && ln -sf $L $C/lib64/libcudart.so "
            "|| (echo 'no libcudart.so.1x in the pip CUDA 13' && false); "
            "echo '{\"cuda\": {\"version\": \"13.99\"}}' > $C/version.json; "
            "ls $C/include/cccl/cuda/std/cstdint $C/include/cuda/std/cstdint 2>/dev/null | head -1 | grep -q . "
            "|| (echo 'no CCCL headers in the pip CUDA 13' && false)",
            "H=$C/include/cuda_runtime_api.h; [ -f $C/include/cuda_runtime.h ] && [ -f $H ] "
            "|| (echo \"no cuda_runtime.h or cuda_runtime_api.h in $C/include\" && false)",
            # awk, not grep: the header pads the number with more than one space ("#define CUDART_VERSION  13020")
            "NVV=$($C/bin/nvcc --version | grep -o 'release [0-9]*\\.[0-9]*' | cut -d' ' -f2); "
            "RT=$(awk '$1 == \"#define\" && $2 == \"CUDART_VERSION\" {print $3; exit}' $H); "
            'echo "nvcc $NVV, CUDA headers $RT"; [ -n "$RT" ] && [ "$NVV" = "$((RT / 1000)).$(((RT % 1000) / 10))" ] '
            "|| (echo 'nvcc and the CUDA headers of the pip CUDA 13 differ' && false)",
            f"{f['venv']}/bin/vllm --version",
        ]
        return "; ".join(x.rstrip("; ") for x in steps)

    @staticmethod
    def gpu():
        """(driver major version, compute capability major) of the first GPU; (0, 0) when nvidia-smi gives neither."""
        out = subprocess.run("nvidia-smi --query-gpu=driver_version,compute_cap --format=csv,noheader", shell=True,
                             capture_output=True, text=True).stdout.strip().splitlines()
        try:
            driver, cap = (x.strip() for x in out[0].split(","))
            return int(driver.split(".")[0]), int(cap.split(".")[0])
        except (IndexError, ValueError):
            return 0, 0

    def fork_args(self, p):
        """Server flags a preset's fork adds on this GPU: old_driver_args on an sm_12x GPU whose driver is older than
        the fork's min_driver (vLLM's Mistral 5 recipe: Marlin's MoE kernels are sm_80 PTX, which R580 cannot load
        there; Humming compiles its own with NVRTC instead)."""
        f = CFG.VLLM_FORKS.get(p.get("vllm_fork") or "") or {}
        if not f.get("min_driver"):
            return []
        driver, cap = self.gpu()
        return list(f.get("old_driver_args") or []) if cap == 12 and 0 < driver < f["min_driver"] else []

    def install_fork(self, name, log=None):
        """Install a preset's vLLM fork once: a marker in its venv names the commit and a hash of the install command, so
        a changed command (a fix to the CUDA root, say) installs again in a session that has the old one."""
        f = CFG.VLLM_FORKS[name]
        cmd = self.fork_install_cmd(name)
        ok = f["venv"] / f".install-ok-{f['commit'][:12]}-{hashlib.sha1(cmd.encode()).hexdigest()[:8]}"
        if ok.exists():
            return
        shown = [""]

        def keep(title, text, code):  # the Start cell's answer replaces its live output: keep the end for the error
            shown[0] = text
            (log or Sys.cell_log)(title, text, code)
        code = Sys.run_live(cmd, f"vLLM fork {name} ({f['commit'][:10]})", keep,
                            env=self.fork_env(), keep=40)
        if code != 0:
            raise RuntimeError(f"Installing the vLLM fork {name} failed (exit {code}). Whole log: "
                               f"{CFG.LOG_DIR}/fork-{name}.log\n\nLast lines:\n```\n{shown[0][-6000:]}\n```")
        ok.touch()

    def llama_bin(self):
        return next(iter(CFG.LLAMA_DIR.rglob("llama-server")), None) if CFG.LLAMA_DIR.exists() else None

    def _llama_env(self):
        libs = sorted({str(p.parent) for p in CFG.LLAMA_DIR.rglob("*.so*")})
        return {**os.environ, "LD_LIBRARY_PATH": ":".join(libs + [os.environ.get("LD_LIBRARY_PATH", "")])}

    # ---------- download ----------

    def fetch(self, repo, revision, filename=None, log=None, allow=None):
        """Download a file (or a whole repo, or the files of a repo matching `allow`) at a pinned revision into
        MODEL_DIR. Returns the local path."""
        dest = CFG.MODEL_DIR / repo.replace("/", "__") / revision[:12]
        target = dest / filename if filename else dest
        what = filename or ("|".join(allow) if allow else "*")
        marker = dest / f".ok-{hashlib.sha1(what.encode()).hexdigest()[:8]}"
        if marker.exists():
            return target
        call = (f"hf_hub_download('{repo}', '{filename}', revision='{revision}', local_dir='{dest}')" if filename
                else f"snapshot_download('{repo}', revision='{revision}', local_dir='{dest}'"
                     + (f", allow_patterns={list(allow)!r}" if allow else "") + ")")
        code = Sys.run_live(
            f"{sys.executable} -c \"from huggingface_hub import hf_hub_download, snapshot_download; {call}; print('done')\"",
            f"Download {repo}{'/' + filename if filename else ''}", log)
        if code != 0:
            raise RuntimeError(f"Download of {repo} failed. See the log above.")
        marker.touch()
        return target

    @staticmethod
    def patch_config(model_dir, patch):
        """Merge `patch` into model_dir/config.json (nested dicts key by key). The downloaded file is kept once as
        config.orig.json and every patch starts from it, so running this again gives the same file."""
        cfg, orig = Path(model_dir) / "config.json", Path(model_dir) / "config.orig.json"
        if not orig.exists():
            orig.write_text(cfg.read_text(encoding="utf-8"), encoding="utf-8")

        def merge(base, extra):
            for k, v in extra.items():
                base[k] = merge(dict(base.get(k) or {}), v) if isinstance(v, dict) else v
            return base
        cfg.write_text(json.dumps(merge(json.loads(orig.read_text(encoding="utf-8")), patch), indent=2), encoding="utf-8")

    @staticmethod
    def merge_lm_head(model_dir, lora_dir, tag, log=None):
        """Merge a PEFT LoRA on lm_head into the checkpoint in model_dir (see _MERGE_LM_HEAD); tag is its revision."""
        script = CFG.WORK / "merge_lm_head.py"
        script.write_text(_MERGE_LM_HEAD)
        code = Sys.run_live(f"{CFG.VENV}/bin/python -I {script} '{model_dir}' '{lora_dir}' '{tag}'",
                            "Merge the LoRA into lm_head", log)
        if code != 0:
            raise RuntimeError("Merging the LoRA into lm_head failed. See the log above.")

    # ---------- start / stop ----------

    def start(self, name, ctx, mtp=True, embed=False, log=None, embed_model=None):
        """Download (if needed) and launch a preset. Returns once the process is running;
        a watcher thread marks it ready, or retries without MTP if the drafter makes it crash."""
        p = PRESETS[name]
        if ctx > p["yarn_max"]:
            raise ValueError(f"{name} allows at most {p['yarn_max']:,} tokens. Pick a smaller context.")
        if not self.installed() and not CFG.BASE_URL:
            raise RuntimeError("Not installed yet. Click Install first.")
        if self.dead:
            raise RuntimeError("This server manager was replaced (its cell ran again). Use the new one.")
        with self.lock:
            self.stop(keep_embed=embed)
            # Each start gets a number; stop() and a newer start change it, so a launch whose download
            # finished too late is dropped instead of leaving a second server on the GPU.
            self.gen = getattr(self, "gen", 0) + 1
            gen = self.gen
            # priority: tried with every vLLM start; _died starts it once without when this vLLM refuses it.
            # A start by the reader begins a new count of restarts after a crash.
            self.state.update(phase="downloading", preset=name, ctx=ctx, mtp=bool(mtp and p.get("mtp")),
                              embed=embed, warnings=[], error="", started=time.time(),
                              priority=p["backend"] == "vllm", files={}, restarts=[], parallel_cap=None)
            if embed_model in EMBEDDERS:
                self.state["embed_model"] = embed_model
            self._save()
        try:
            if p["backend"] == "vllm":
                if p.get("vllm_fork"):
                    self.install_fork(p["vllm_fork"], log=log)
                files = {"model": self.fetch(p["repo"], p["revision"], log=log, allow=p.get("allow"))}
                if p.get("subdir"):  # the checkpoint is one folder of the repo
                    files["model"] = Path(files["model"]) / p["subdir"]
                if p.get("config_patch"):
                    self.patch_config(files["model"], p["config_patch"])
                if p.get("lm_lora"):
                    repo, rev, folder = p["lm_lora"]
                    lora = self.fetch(repo, rev, log=log, allow=(f"{folder}/*",)) / folder
                    self.merge_lm_head(files["model"], lora, rev, log=log)
                if self.state["mtp"] and p.get("mtp") == "draft":
                    files["draft"] = self.fetch(*p["draft_hf"], log=log)
            else:
                # a split GGUF: every shard in the same folder, llama.cpp opens the first and finds the rest
                shards = [p["file"]] if isinstance(p["file"], str) else list(p["file"])
                files = {"model": [self.fetch(p["repo"], p["revision"], f, log=log) for f in shards][0]}
                if p.get("mmproj"):
                    files["mmproj"] = self.fetch(p["mmproj"][0], p["mmproj"][2], p["mmproj"][1], log=log)
                if p.get("lora"):
                    files["lora"] = self.fetch(p["lora"][0], p["lora"][2], p["lora"][1], log=log)
                if self.state["mtp"] and p.get("mtp") == "draft":
                    files["draft"] = self.fetch(p["draft_gguf"][0], p["draft_gguf"][2], p["draft_gguf"][1], log=log)
            if embed:
                self.embed_start(log=log)
        except Exception as e:
            with self.lock:
                if self.gen == gen:
                    self.state.update(phase="failed", error=str(e))
                    self._save()
            raise
        with self.lock:
            if self.gen != gen:
                return self.state  # stopped, or another start took over, while downloading
            self._launch(p, files, ctx, self.state["mtp"])
        threading.Thread(target=self._watch, args=(p, files, ctx, gen), daemon=True).start()
        return self.state

    def _vllm_cmd(self, p, files, ctx, mtp, priority=True, parallel=None):
        yarn = ctx > p["max_ctx"]
        top = p["thinking"][-1]
        cmd = [str(self.vllm_bin(p)), "serve", str(files["model"]), "--served-model-name", CFG.SERVED_NAME,
               "--host", "127.0.0.1", "--port", str(CFG.PORT), "--api-key", CFG.API_KEY,
               "--max-model-len", str(ctx),
               # One long conversation: all the memory for its KV cache.
               "--gpu-memory-utilization", self.vllm_util(),
               # Several requests at once (the story reply, what the reader asked for, background work), the lowest
               # priority number first (LLM.lane). They share the one KV cache: a long story still gets all of it, and
               # when it runs short vLLM preempts the request with the lowest priority. Nothing here is sized by the
               # number of requests except vLLM's own CUDA-graph batch sizes (a few small graphs more than with one).
               "--max-num-seqs", str(parallel or CFG.PARALLEL), *(["--scheduling-policy", "priority"] if priority else []),
               # Every turn resends the whole history; prefix caching reuses its KV instead of recomputing it.
               "--enable-prefix-caching", "--max-num-batched-tokens", "8192",
               "--reasoning-parser", p["reasoning_parser"], "--enable-auto-tool-choice",
               "--tool-call-parser", p["tool_parser"],
               # Mistral's tokenizer has no template kwargs: the effort goes with every request (LLM.think_fields)
               *(["--default-chat-template-kwargs", json.dumps(thinking_kwargs(p, top))] if p["family"] != "mistral"
                 else []),
               # BF16 KV scored best at native context; with YaRN, FP8 KV scored the same (MRCR v2, n=15).
               "--kv-cache-dtype", p.get("kv_dtype") or ("fp8" if yarn else "auto")]
        if p.get("quantization"):
            cmd += ["--quantization", p["quantization"]]
        if p.get("chat_template"):
            cmd += ["--chat-template", str(Path(files["model"]) / p["chat_template"])]
        cmd += list(p.get("vllm_args") or [])
        cmd += self.fork_args(p)
        if yarn and p["family"] == "qwen":
            # YaRN override from the Qwen3.8 model card: factor 4.0 for 1M, 2.0 for ~524K.
            rope = {"mrope_interleaved": True, "mrope_section": [11, 11, 10], "rope_type": "yarn",
                    "rope_theta": 10000000, "partial_rotary_factor": 0.25,
                    "factor": 4.0 if ctx > 524288 else 2.0, "original_max_position_embeddings": 262144}
            cmd += ["--hf-overrides", json.dumps({"text_config": {"rope_parameters": rope}})]
        if mtp and p.get("mtp") == "heads":
            cmd += ["--speculative-config",
                    json.dumps({"method": "mtp", "num_speculative_tokens": 3, **(p.get("spec_extra") or {})})]
        elif mtp and p.get("mtp") == "draft" and files.get("draft"):
            # gemma4_assistant drafter: vLLM maps it to gemma4_mtp, it reads the target's KV cache.
            cmd += ["--speculative-config", json.dumps({"model": str(files["draft"]), "num_speculative_tokens": 3})]
        return cmd

    def _llama_cmd(self, p, files, ctx, mtp):
        # One slot (-np 1) by default: llama.cpp has no request priorities, and with split slots a second one would
        # take KV space from the story's cached prompt. A preset with slots > 1 gets one KV pool shared by every slot
        # (-kvu): the story can still use all of -c, and side jobs run beside it instead of waiting. LLM.slot pins each
        # lane to its slots. --no-cache-idle-slots: else an idle slot is moved to the RAM prompt cache (8 GB) and
        # cleared whenever another slot starts, and a long story would be read again from the start.
        # -c is the pool, not the story's window: the story's ctx plus slot_ctx (262K) for each other slot, so their work
        # never takes the story's room (llama.cpp cannot size slots one by one). The chat still sees ctx (the proxy's
        # max_model_len) and compacts at 80% of it. Qwen4 KV is ~11 KB per token at q8_0: 400K + 3 x 262K is ~13 GB.
        slots = int(p.get("slots") or 1)
        pool = ctx + (slots - 1) * int(p.get("slot_ctx") or 262144) if slots > 1 else ctx
        cmd = [str(self.llama_bin()), "-m", str(files["model"]), "--alias", CFG.SERVED_NAME,
               "--host", "127.0.0.1", "--port", str(CFG.LLAMA_PORT), "--api-key", CFG.API_KEY,
               "-c", str(pool), "-ngl", "999", "-np", str(slots),
               *(["-kvu", "--no-cache-idle-slots"] if slots > 1 else []),
               "-fa", "on", "--jinja", "--reasoning-format", "deepseek",
               "-ctk", "q8_0", "-ctv", "q8_0", "--metrics"]
        if files.get("mmproj"):
            cmd += ["--mmproj", str(files["mmproj"])]
        if files.get("lora"):
            cmd += ["--lora", str(files["lora"])]
        if ctx > p["max_ctx"]:
            cmd += ["--rope-scaling", "yarn", "--rope-scale", "4" if ctx > 524288 else "2", "--yarn-orig-ctx", "262144"]
        if mtp and p.get("mtp") == "heads":
            cmd += ["--spec-type", "draft-mtp", "--spec-draft-n-max", str(p.get("spec_n", 2)), "-ctkd", "q8_0", "-ctvd", "q8_0"]
        elif mtp and p.get("mtp") == "draft" and files.get("draft"):
            cmd += ["--spec-type", "draft-mtp", "-md", str(files["draft"]), "-ngld", "all",
                    "--spec-draft-n-max", str(p.get("spec_n", 3)), "-ctkd", "q8_0", "-ctvd", "q8_0"]
        return cmd

    def _launch(self, p, files, ctx, mtp):
        backend = p["backend"]
        # what a restart after a crash starts again from (paths only); priority and parallel for LLM.chat and the UI
        self.state.update(files={k: str(v) for k, v in files.items() if v},
                          priority=backend == "vllm" and bool(self.state.get("priority")),
                          parallel=min(CFG.PARALLEL, self.state.get("parallel_cap") or CFG.PARALLEL) if backend == "vllm"
                          else int(p.get("slots") or 1))
        if backend == "vllm":
            cmd = self._vllm_cmd(p, files, ctx, mtp, priority=self.state["priority"], parallel=self.state["parallel"])
            env = {**os.environ, "VLLM_ALLOW_LONG_MAX_MODEL_LEN": "1", "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True",
                   # FlashInfer JIT looks for ninja and nvcc on PATH; molab does not export the CUDA bin dir.
                   "PATH": f"{self.vllm_bin(p).parent}:/usr/local/cuda/bin:{os.environ.get('PATH', '')}",
                   "CUDA_HOME": os.environ.get("CUDA_HOME", "/usr/local/cuda"),
                   # DeepGEMM (FP8 GEMMs) compiles its kernels at run time against the CUDA 13 CCCL headers; molab's
                   # /usr/local/cuda has none ("cccl/cuda/std/utility: No such file"), so vLLM uses its other FP8
                   # kernels (CUTLASS/Triton) instead.
                   "VLLM_USE_DEEP_GEMM": "0", "VLLM_MOE_USE_DEEP_GEMM": "0"}
            if p.get("vllm_fork"):  # a fork's venv has its own Python: nothing of the kernel's environment may leak in
                env = self.fork_env(env)
            if p.get("vllm_fork"):  # run-time compilers take the venv's own CUDA (fork_install_cmd says why)
                root = str(CFG.VLLM_FORKS[p["vllm_fork"]]["venv"] / "cuda")
                env.update(CUDA_HOME=root, CUDA_PATH=root, PATH=f"{root}/bin:{env.get('PATH', '')}")
                # That CUDA has the CCCL headers DeepGEMM compiles against, so a fork keeps vLLM's own DeepGEMM
                # choice. Mistral 5 needs it: with VLLM_USE_DEEP_GEMM=0 vLLM does not pad its 4 indexer heads to 32
                # but still calls DeepGEMM's MQA logits, which assert num_heads == 16, 32 or 64.
                for k in ("VLLM_USE_DEEP_GEMM", "VLLM_MOE_USE_DEEP_GEMM"):
                    env.pop(k, None)
            env.update(p.get("env") or {})  # a preset's own environment switches
        else:
            cmd = self._llama_cmd(p, files, ctx, mtp)
            env = self._llama_env()
        # kept for the server log (UI, side_log, backups): without the API key
        (CFG.LOG_DIR / f"{backend}.cmd").write_text(Sys.redact(" ".join(cmd)))
        proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=open(self.logf[backend], "w"),
                                stderr=subprocess.STDOUT, start_new_session=True, env=env)
        self.pid[backend].write_text(str(proc.pid))
        self.procs[backend] = proc
        if backend == "llama":
            self._start_proxy(ctx)
        self.state.update(phase="loading", mtp=mtp)
        self._save()

    def _start_proxy(self, ctx):
        if self.proxy:
            self.proxy.shutdown()
            self.proxy.server_close()
        self.proxy = _hs.ThreadingHTTPServer(("127.0.0.1", CFG.PORT), _make_proxy(f"http://127.0.0.1:{CFG.LLAMA_PORT}", ctx))
        threading.Thread(target=self.proxy.serve_forever, daemon=True).start()

    SPEC_ERROR = re.compile(r"specul|draft[_ ]?model|drafter|\bmtp\b|eagle|gemma4_mtp|spec-type|spec_draft", re.I)
    # vLLM refused --scheduling-policy priority: an unknown option or value to its argument parser, or a feature it
    # cannot combine with priority scheduling. Both words on one line, so its startup dump of the options never counts.
    PRIORITY_ERROR = re.compile(
        r"(?:unrecogni[sz]ed argument|invalid choice|unknown (?:argument|option)|not (?:yet )?supported|unsupported|"
        r"not implemented|NotImplementedError|does not support)[^\n]*(?:scheduling[-_ ]policy|priority)"
        r"|(?:scheduling[-_ ]policy|priority)[^\n]*(?:unrecogni[sz]ed|invalid choice|unknown|not (?:yet )?supported|"
        r"unsupported|not implemented|does not support)", re.I)

    @classmethod
    def spec_failed(cls, log_tail):
        """Did the drafter fail? Only error lines count: vLLM's startup dump of its options (speculative_config=...)
        is in the log of every server started with MTP."""
        return any(cls.SPEC_ERROR.search(line) for line in log_tail.splitlines() if Sys.ERROR_LINE.search(line))

    @staticmethod
    def _oom(log_tail):
        low = log_tail.lower()
        return "out of memory" in low or "outofmemory" in low

    @staticmethod
    def jit_logs(log_tail):
        """vLLM's JIT kernels (humming / NVRTC) write their compiler output to a folder named in the error.
        Show it, otherwise the real cause stays hidden."""
        out = []
        for path in dict.fromkeys(re.findall(r"compiler logs: (\S+)", log_tail)):
            p = Path(path)
            files = sorted(p.glob("*")) if p.is_dir() else [p] if p.exists() else []
            for f in files:
                if f.suffix in (".log", ".txt", ".err") or "log" in f.name.lower():
                    out.append(f"--- {f} ---\n" + f.read_text(errors="replace")[-4000:])
            if not out and files:
                out.append(f"--- contents of {p} ---\n" + "\n".join(f.name for f in files))
        return ("\n\n" + "\n\n".join(out)) if out else ""

    @staticmethod
    def hint(log_tail, p):
        if "NVRTCCompiler failed" in log_tail or "humming" in log_tail:
            return ("\n\nCause: vLLM's Humming kernel compiles kernels at run time (NVRTC), and that fails on this GPU/driver. "
                    "Force another kernel in the preset: vllm_args=['--kernel-config', "
                    "'{\"linear_backend_per_quant\":{\"<quantization key>\":\"marlin\"}}'] (keys: w8a16_fp8, mixed_precision, "
                    "mxfp4, nvfp4_w4a16, ...). The compiler log is above.")
        if "out of memory" in log_tail.lower():
            return "\n\nTip: not enough VRAM. Use a smaller context or turn off the embedder."
        return ""

    def _healthy(self, backend):
        health = (f"http://127.0.0.1:{CFG.PORT}/health" if backend == "vllm"
                  else f"http://127.0.0.1:{CFG.LLAMA_PORT}/health")
        return Sys.http("GET", health, timeout=2)[0] == 200

    def _fail(self, p, backend, was="loading"):
        """phase failed with the cause from the log. was: the phase before ("ready": it crashed while in use)."""
        log_tail = Sys.tail(self.logf[backend], 400)
        # MTP is required: no silent restart without it. Show the real cause instead.
        error = Sys.log_errors(self.logf[backend]) or "server stopped"
        if self.state.get("mtp") and self.spec_failed(log_tail):
            error = "Failed in the MTP/drafter part (MTP is required; the server is not restarted without MTP).\n" + error
        if was == "ready":
            error = ("The model server stopped after it was ready (at a long context this is often the GPU running out "
                     "of memory). Start it again, with a smaller context if it happens again.\n" + error)
            n = len([t for t in self.state.get("restarts") or [] if time.time() - t < self.RESTART_WINDOW])
            if n:
                error = (f"It crashed again after {n} automatic restart(s) in {self.RESTART_WINDOW // 60} minutes, so "
                         f"it is not restarted again by itself.\n" + error)
        self.state.update(phase="failed", error=error + self.jit_logs(log_tail) + self.hint(log_tail, p))
        self._save()

    def _died(self, p, backend, was):
        """The server process ended by itself while loading or in use (the caller holds the lock). Started again where
        that helps, with MTP and every other setting as before: once without priority scheduling when this vLLM refuses
        it, and after a crash in use, at most RESTART_LIMIT times in RESTART_WINDOW. Failed with the log's cause
        otherwise, and when it was not started by this version (its files are not known)."""
        log_tail = Sys.tail(self.logf[backend], 400)
        if not (self.state.get("files") or {}).get("model"):
            return self._fail(p, backend, was)
        if was == "loading" and backend == "vllm" and self.state.get("priority") and self.PRIORITY_ERROR.search(log_tail):
            self.state["priority"] = False
            return self._restart_soon(backend, log_tail, "This vLLM refused priority scheduling, so the server was started "
                                      "again without it: requests are served in the order they come.")
        if was == "loading" and backend == "vllm" and self._oom(log_tail) and (self.state.get("parallel") or 1) > 1:
            self.state["parallel_cap"] = 1  # the extra CUDA graphs of several requests may be what did not fit
            return self._restart_soon(backend, log_tail, "The GPU ran out of memory while loading with several requests at "
                                      "once, so the server was started again serving one request at a time.")
        if was == "ready":
            now = time.time()
            recent = [t for t in self.state.get("restarts") or [] if now - t < self.RESTART_WINDOW]
            if len(recent) < self.RESTART_LIMIT:
                self.state["restarts"] = recent + [now]
                note = f"Restarted after a crash ({len(recent) + 1}/{self.RESTART_LIMIT})."
                if self._oom(log_tail):
                    note += " The log points to the GPU running out of memory: pick a smaller context if it happens again."
                return self._restart_soon(backend, log_tail, note)
        self._fail(p, backend, was)

    def _restart_soon(self, backend, log_tail, note):
        """Phase "restarting" with the note among the warnings; a thread starts the server again (the caller holds the
        lock). The watcher of the dead process ends (new gen); stop() or a new start() cancels the restart."""
        self.gen = getattr(self, "gen", 0) + 1
        warnings = [w for w in self.state.get("warnings") or [] if not w.startswith("Restarted after a crash")]
        self.state.update(phase="restarting", error="", warnings=warnings + [note])
        try:  # the new process writes a fresh log: keep the crash's (Sys.tail took the API key out)
            (CFG.LOG_DIR / f"{backend}.crash.log").write_text(log_tail)
        except OSError:
            pass
        self._save()
        threading.Thread(target=self._restart, args=(self.preset(), backend, self.gen), daemon=True).start()

    def _restart(self, p, backend, gen):
        """Start the same preset again with the same context, MTP, embedder and model files, then watch it."""
        def mine():
            return (not self.dead and self.gen == gen and self.state.get("phase") == "restarting"
                    and self.preset() is p)
        if self.state.get("embed") and mine():
            try:
                self.embed_start()  # first, as in start(); nothing happens when it still runs
            except Exception as e:
                with self.lock:
                    self.state["warnings"] = list(self.state.get("warnings") or []) + [
                        Sys.redact(f"The embedder could not be started again: {type(e).__name__}: {str(e)[:200]}")]
        with self.lock:
            if not mine():
                return  # stopped, switched to another model or replaced meanwhile
            # what is left of the dead server (its engine processes) must free the GPU first
            Sys.kill_group(self.pid[backend], wait=10)
            self.procs.pop(backend, None)
            files = {k: Path(v) for k, v in (self.state.get("files") or {}).items()}
            ctx = self.state["ctx"]
            try:
                self._launch(p, files, ctx, self.state.get("mtp"))
            except Exception as e:
                self.state.update(phase="failed", error=Sys.redact(
                    f"Starting the model server again failed: {type(e).__name__}: {e}"))
                self._save()
                return
        self._watch(p, files, ctx, gen)

    def _watch(self, p, files, ctx, gen=None):
        """Marks the server ready once it answers, then keeps watching: a crash while in use (vLLM out of memory at a
        long context) starts it again (_died) or turns the phase to failed instead of leaving it green while every
        request fails. A process that runs but never becomes healthy is stopped after START_TIMEOUT."""
        backend = p["backend"]
        started = time.time()

        def mine():
            return (not self.dead and self.state.get("preset") and PRESETS.get(self.state["preset"]) is p
                    and (gen is None or self.gen == gen))
        while mine():
            with self.lock:  # a stop() or a new start in between must win over what is seen here
                if not mine():
                    return
                phase = self.state.get("phase")
                if phase not in ("loading", "ready"):
                    return  # status() saw the end first and failed it: its error stays
                if not self._alive(backend):
                    self._died(p, backend, phase)
                    return
            if phase != "ready":
                if self._healthy(backend):
                    with self.lock:
                        if not mine():
                            return
                        self.state.update(phase="ready")
                        self._save()
                elif time.time() - started > self.START_TIMEOUT:
                    with self.lock:
                        if not mine():
                            return
                        last = Sys.log_errors(self.logf[backend]) or Sys.tail(self.logf[backend], 15)
                        self.state.update(phase="failed", error=(
                            f"The model server ran for {int(self.START_TIMEOUT // 60)} minutes without answering its "
                            f"health check, so it was stopped. The end of its log:\n{last}"))
                        self._save()
                    Sys.kill_group(self.pid[backend], wait=10)
                    self.procs.pop(backend, None)
                    return
            time.sleep(self.WATCH_EVERY if phase == "ready" else min(self.WATCH_EVERY, self.LOAD_EVERY))

    def stop(self, keep_embed=False):
        with self.lock:
            self.gen = getattr(self, "gen", 0) + 1  # a start still downloading must not launch after this
            if self.proxy:
                self.proxy.shutdown()
                self.proxy.server_close()
                self.proxy = None
            stopped = [k for k in ("vllm", "llama") if Sys.kill_group(self.pid[k])]
            for k in stopped:
                self.procs.pop(k, None)
            if not keep_embed:
                self.embed_stop()
            self.state.update(phase="idle", preset=None, ctx=None, warnings=[], error="")
            self._save()
            return stopped

    # ---------- embedder ----------

    def embed_spec(self):
        return EMBEDDERS.get(self.state.get("embed_model") or EMBED_DEFAULT, EMBEDDER)

    def rerank_spec(self):
        return RERANKERS.get(self.state.get("rerank_model") or RERANK_DEFAULT, RERANKERS["0.6B"])

    def vllm_util(self):
        """vLLM's share of the GPU: all of it but what the embedder and the reranker beside it need."""
        if not self.state.get("embed"):
            return "0.94"
        util = float(self.embed_spec()["vllm_util"])
        if os.environ.get("QCHAT_RERANK", "1") != "0":
            util -= self.rerank_spec()["vram"]
        return f"{util:.2f}"

    def embed_start(self, log=None):
        spec = self.embed_spec()
        model = self.state.get("embed_model") or EMBED_DEFAULT
        running = (CFG.LOG_DIR / "embed.model").read_text().strip() if (CFG.LOG_DIR / "embed.model").exists() else "0.6B"
        if self.embed_ready() or Sys.pid_alive(self.pid["embed"]):
            if running == model:
                self._rerank_start_quiet(log)
                return
            self.embed_stop(keep_rerank=True)  # another embedder model was chosen
        path = self.fetch(spec["repo"], spec["revision"], spec["file"], log=log)
        (CFG.LOG_DIR / "embed.model").write_text(model)
        cmd = [str(self.llama_bin()), "-m", str(path), "--embedding", "--pooling", "last", "--host", "127.0.0.1",
               "--port", str(CFG.EMBED_PORT), "--api-key", CFG.API_KEY, "-ngl", "999", "-c", "8192", "-ub", "8192",
               "-np", "1"]
        proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=open(self.logf["embed"], "w"),
                                stderr=subprocess.STDOUT, start_new_session=True, env=self._llama_env())
        self.pid["embed"].write_text(str(proc.pid))
        self.procs["embed"] = proc
        self.state["embed"] = True
        self._rerank_start_quiet(log)

    def embed_stop(self, keep_rerank=False):
        Sys.kill_group(self.pid["embed"])
        self.procs.pop("embed", None)
        self.state["embed"] = False
        if not keep_rerank:
            self.rerank_stop()

    # ---------- reranker (starts and stops with the embedder) ----------

    def _rerank_start_quiet(self, log=None):
        """Search works without the reranker (RRF order): a failed download or start is a warning, never an error."""
        if os.environ.get("QCHAT_RERANK", "1") == "0":
            return
        try:
            self.rerank_start(log=log)
        except Exception as e:
            with self.lock:
                self.state["warnings"] = list(self.state.get("warnings") or []) + [
                    Sys.redact(f"The reranker could not be started (search keeps its plain order): "
                               f"{type(e).__name__}: {str(e)[:200]}")]

    def rerank_start(self, log=None):
        spec = self.rerank_spec()
        model = self.state.get("rerank_model") or RERANK_DEFAULT
        mark = CFG.LOG_DIR / "rerank.model"
        running = mark.read_text().strip() if mark.exists() else ""
        if self.rerank_ready() or Sys.pid_alive(self.pid["rerank"]):
            if running == model:
                return
            self.rerank_stop()
        path = self.fetch(spec["repo"], spec["revision"], spec["file"], log=log)
        mark.write_text(model)
        # One request scores up to ~40 (query, text) pairs; 8 slots score them side by side. Every pair must fit one
        # slot (2048 tokens) and one micro-batch: the client cuts texts well below that.
        cmd = [str(self.llama_bin()), "-m", str(path), "--reranking", "--host", "127.0.0.1",
               "--port", str(CFG.RERANK_PORT), "--api-key", CFG.API_KEY, "-ngl", "999", "-c", "16384", "-np", "8",
               "-b", "4096", "-ub", "4096"]
        proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=open(self.logf["rerank"], "w"),
                                stderr=subprocess.STDOUT, start_new_session=True, env=self._llama_env())
        self.pid["rerank"].write_text(str(proc.pid))
        self.procs["rerank"] = proc
        self.state["rerank"] = True

    def rerank_stop(self):
        Sys.kill_group(self.pid["rerank"])
        self.procs.pop("rerank", None)
        self.state["rerank"] = False

    def rerank_url(self):
        return os.environ.get("QCHAT_RERANK_URL") or f"http://127.0.0.1:{CFG.RERANK_PORT}"

    def rerank_ready(self):
        return Sys.http("GET", self.rerank_url() + "/health", timeout=1)[0] == 200

    def _rerank_status(self):
        ready = self.rerank_ready()
        return {"rerank_ready": ready, "rerank_state": self.rerank_state(ready)}

    def rerank_state(self, ready=None):
        """For the status line: ready / loading (its process runs) / failed (started, but the process is gone) / off."""
        if os.environ.get("QCHAT_RERANK", "1") == "0":
            return "off"
        if self.rerank_ready() if ready is None else ready:
            return "ready"
        if Sys.pid_alive(self.pid["rerank"]):
            return "loading"
        return "failed" if self.state.get("rerank") else "off"

    def embed_url(self):
        return os.environ.get("QCHAT_EMBED_URL") or f"http://127.0.0.1:{CFG.EMBED_PORT}"

    def embed_ready(self):
        return Sys.http("GET", self.embed_url() + "/health", timeout=1)[0] == 200


# Re-running this cell makes a new manager. The old one must let go of the proxy's port (or the new proxy fails with
# "address in use") and stop watching; the model processes it started keep running and are adopted.
_reg = sys.modules.setdefault("_qchat_runtime", SimpleNamespace(engines=[]))
_old = getattr(_reg, "servers", None)
if _old is not None:
    _old.retire()
SERVERS = ServerManager(adopt=_old)
_reg.servers = SERVERS
