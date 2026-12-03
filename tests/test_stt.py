"""Local Whisper speech-to-text: install/load states, device choice, transcription, and the stt commands.
faster-whisper is replaced by a fake module, so nothing is installed or downloaded."""
import base64
import sys
import threading
import time
import types

import numpy
import pytest

GPU_IDLE = {"util": 0.0, "used_gb": 0.5, "total_gb": 80.0}  # 80 GB card, no model server yet


class FakeSegment:
    def __init__(self, text):
        self.text = text


class FakeModel:
    made = []
    fail_on = ()

    def __init__(self, name, device="auto", compute_type="default", **kw):
        if device in FakeModel.fail_on:
            raise RuntimeError("no kernel image is available for execution on the device")
        self.name, self.device, self.compute_type, self.kw, self.calls = name, device, compute_type, kw, []
        FakeModel.made.append(self)

    def transcribe(self, audio, **kw):
        self.calls.append(kw)
        segs = [FakeSegment(" Ich bin müde."), FakeSegment(" "), FakeSegment(" Und du?")]
        return iter(segs), types.SimpleNamespace(language=kw.get("language") or "de")


def _decode(f, sampling_rate=16000):
    data = f.read()
    if data == b"bad":
        raise ValueError("Invalid data found when processing input")
    return numpy.zeros(0 if data == b"silent" else 1600, dtype=numpy.float32)


@pytest.fixture()
def fw(monkeypatch):
    """A fake faster_whisper module. Not imported yet: tests that install put it in sys.modules themselves."""
    mod = types.ModuleType("faster_whisper")
    mod.WhisperModel = FakeModel
    mod.decode_audio = _decode
    FakeModel.made, FakeModel.fail_on = [], ()
    monkeypatch.delitem(sys.modules, "faster_whisper", raising=False)
    monkeypatch.delenv("QCHAT_STT_DEVICE", raising=False)
    return mod


def _wait(cond, timeout=5):
    end = time.time() + timeout
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.02)
    return False


def test_device_choice_leaves_room_for_vllm(nb, monkeypatch):
    monkeypatch.delenv("QCHAT_STT_DEVICE", raising=False)
    pick = nb["SpeechToText"].pick_device
    assert pick(None)[0] == "cpu" and "no NVIDIA GPU" in pick(None)[1]
    assert pick(GPU_IDLE, "small")[0] == "cuda"                                         # 6% of 80 GB = 4.8 >= 1.3 + 2
    assert pick({"util": 90, "used_gb": 76.4, "total_gb": 80.0}, "small")[0] == "cuda"  # vLLM + embedder running: 3.6 left
    device, why = pick({"util": 90, "used_gb": 78.0, "total_gb": 80.0}, "small")
    assert device == "cpu" and "only 2.0 GB" in why
    assert pick({"util": 0, "used_gb": 0.0, "total_gb": 24.0}, "small")[0] == "cpu"     # small card: vLLM's 94% wins
    assert pick(GPU_IDLE, "medium")[0] == "cuda" and pick(GPU_IDLE, "large-v3")[0] == "cpu"
    monkeypatch.setenv("QCHAT_STT_DEVICE", "cpu")
    assert pick(GPU_IDLE, "small") == ("cpu", "set by QCHAT_STT_DEVICE")


def test_install_then_load_on_the_gpu(nb, fw, monkeypatch):
    S = nb["SpeechToText"]
    stt = S()
    assert stt.status() == {"state": "missing", "device": "", "model": "small", "error": "", "note": ""}
    cublas = {"where": ""}
    monkeypatch.setattr(S, "_load_cublas", staticmethod(lambda: cublas["where"]))
    monkeypatch.setattr(nb["Sys"], "gpu_line", staticmethod(lambda: dict(GPU_IDLE)))
    go, cmds = threading.Event(), []

    def run_live(cmd, title, log=None, env=None):
        cmds.append(cmd)
        go.wait(5)
        monkeypatch.setitem(sys.modules, "faster_whisper", fw)
        cublas["where"] = "/site-packages/nvidia/cublas/lib"
        log(title, "Installed 9 packages", 0)
        return 0
    monkeypatch.setattr(nb["Sys"], "run_live", staticmethod(run_live))
    assert stt.start() is True
    assert stt.status()["state"] == "installing" and stt.start() is False  # one setup at a time
    go.set()
    stt.thread.join(5)
    st = stt.status()
    assert st["state"] == "ready" and st["device"] == "cuda" and st["error"] == "" and "VRAM to spare" in st["note"]
    cmd = cmds[0]
    for pin in ("'faster-whisper==1.2.1'", "'ctranslate2==4.8.5'", "'nvidia-cublas-cu12==12.9.1.4'",
                "'huggingface_hub[hf_xet]==2.4.0'"):
        assert pin in cmd
    assert sys.executable in cmd and "vllm-env" not in cmd
    m = FakeModel.made[-1]
    assert (m.name, m.device, m.compute_type) == ("small", "cuda", "float16")
    assert m.kw["revision"] == "536b0662742c02347bc0e980a01041f333bce120" and m.kw["download_root"].endswith("whisper")
    assert m.calls[0]["vad_filter"] is False  # the warm-up ran
    assert "Installed 9 packages" in stt.log_file.read_text()
    assert stt.start() is False  # ready: nothing to do


def test_no_gpu_loads_on_cpu_without_pip(nb, fw, monkeypatch):
    S = nb["SpeechToText"]
    monkeypatch.setitem(sys.modules, "faster_whisper", fw)  # already installed
    monkeypatch.setattr(nb["Sys"], "gpu_line", staticmethod(lambda: None))

    def no_pip(*a, **k):
        raise AssertionError("pip must not run")
    monkeypatch.setattr(nb["Sys"], "run_live", staticmethod(no_pip))
    stt = S()
    stt.start()
    stt.thread.join(5)
    st = stt.status()
    assert st["state"] == "ready" and st["device"] == "cpu" and "no NVIDIA GPU" in st["note"]
    assert (FakeModel.made[-1].device, FakeModel.made[-1].compute_type) == ("cpu", "int8")


def test_gpu_failure_falls_back_to_cpu(nb, fw, monkeypatch):
    S = nb["SpeechToText"]
    monkeypatch.setitem(sys.modules, "faster_whisper", fw)
    monkeypatch.setattr(S, "_load_cublas", staticmethod(lambda: "system"))
    monkeypatch.setattr(nb["Sys"], "gpu_line", staticmethod(lambda: dict(GPU_IDLE)))
    FakeModel.fail_on = ("cuda",)
    stt = S()
    assert stt.load() == "cpu"
    st = stt.status()
    assert st["state"] == "ready" and st["device"] == "cpu" and "the GPU failed" in st["note"] and "no kernel image" in st["note"]
    # no cuBLAS 12 at all: straight to the CPU, without trying the GPU
    monkeypatch.setattr(S, "_load_cublas", staticmethod(lambda: ""))
    FakeModel.fail_on, n = (), len(FakeModel.made)
    assert stt.load() == "cpu" and "cuBLAS" in stt.status()["note"] and FakeModel.made[n].device == "cpu"


def test_failed_install_is_an_error_and_can_be_retried(nb, fw, monkeypatch):
    S = nb["SpeechToText"]
    monkeypatch.setattr(nb["Sys"], "gpu_line", staticmethod(lambda: None))

    def run_live(cmd, title, log=None, env=None):
        log(title, "ERROR: No matching distribution found for ctranslate2==4.8.5", 1)
        return 1
    monkeypatch.setattr(nb["Sys"], "run_live", staticmethod(run_live))
    stt = S()
    stt.start()
    stt.thread.join(5)
    st = stt.status()
    assert st["state"] == "error" and st["device"] == "" and "exit 1" in st["error"] and "No matching distribution" in st["error"]
    assert stt.start() is True  # retry allowed after an error
    stt.thread.join(5)
    assert stt.status()["state"] == "error"
    # load only (the package came some other way): pip is not run
    monkeypatch.setitem(sys.modules, "faster_whisper", fw)
    monkeypatch.setattr(nb["Sys"], "run_live", staticmethod(lambda *a, **k: pytest.fail("pip must not run")))
    assert stt.start(install=False) is True
    stt.thread.join(5)
    assert stt.status()["state"] == "ready" and stt.status()["device"] == "cpu"


def test_transcribe_options_and_decoding(nb, fw, monkeypatch):
    S = nb["SpeechToText"]
    monkeypatch.setitem(sys.modules, "faster_whisper", fw)
    stt = S()
    with pytest.raises(RuntimeError, match="not loaded"):
        stt.transcribe(b"x", "audio/webm", "de")
    stt.model = FakeModel("small", device="cpu", compute_type="int8")
    stt.state.update(state="ready", device="cpu")
    assert stt.transcribe(b"x", "audio/webm;codecs=opus", "de") == "Ich bin müde. Und du?"
    kw = stt.model.calls[-1]
    assert kw["language"] == "de" and kw["vad_filter"] is True and kw["beam_size"] == 1 and kw["without_timestamps"]
    stt.transcribe(b"x", "audio/ogg", "fr")
    assert stt.model.calls[-1]["language"] is None  # not a hint we know: Whisper detects it
    stt.state["device"] = "cuda"
    stt.transcribe(b"x", "audio/wav", "id")
    assert stt.model.calls[-1]["beam_size"] == 2 and stt.model.calls[-1]["language"] == "id"
    with pytest.raises(ValueError, match="audio/webm"):
        stt.transcribe(b"bad", "audio/webm", "en")
    n = len(stt.model.calls)
    assert stt.transcribe(b"silent", "audio/webm", "en") == "" and len(stt.model.calls) == n


@pytest.fixture()
def app(nb, fw, monkeypatch):
    """The notebook's ChatApp with its STT loaded on a fake CPU model."""
    app, stt = nb["CHAT_APP"], nb["STT"]
    monkeypatch.setitem(sys.modules, "faster_whisper", fw)
    monkeypatch.setattr(stt, "model", FakeModel("small", device="cpu", compute_type="int8"))
    for k, v in {"state": "ready", "device": "cpu"}.items():
        monkeypatch.setitem(stt.state, k, v)
    app.w.aux = {}
    return app


def _toast_after(app, cmd):
    app.w.toast = {}  # the same toast twice can carry the same time on Windows
    app._run_command(dict(cmd))
    assert _wait(lambda: bool(app.w.toast)), "no toast"
    return app.w.toast


def test_stt_command_answers_with_aux(app, nb):
    audio = base64.b64encode(b"webm bytes").decode()
    app._run_command({"action": "stt", "b64": audio, "mime": "audio/webm", "lang": "de", "purpose": "shadow", "ref": "r1"})
    assert _wait(lambda: (app.w.aux or {}).get("kind") == "stt")
    assert app.w.aux["data"] == {"text": "Ich bin müde. Und du?", "lang": "de", "purpose": "shadow", "ref": "r1"}
    app._run_command({"action": "stt", "b64": "data:audio/webm;base64," + audio, "mime": "audio/webm", "lang": "en",
                      "purpose": "dictate"})
    assert _wait(lambda: app.w.aux["data"]["purpose"] == "dictate")
    assert app.w.aux["data"]["ref"] == "" and app.w.aux["data"]["lang"] == "en"
    st = app.server_info()["stt"]
    assert st["state"] == "ready" and st["device"] == "cpu" and st["model"] == "small" and st["error"] == ""


def test_stt_command_errors_are_toasts(app, nb, monkeypatch):
    stt = nb["STT"]
    t = _toast_after(app, {"action": "stt", "b64": "!!not base64!!", "mime": "audio/webm", "lang": "de", "purpose": "dictate"})
    assert "bad base64" in t["text"] and t["kind"] == "error"
    t = _toast_after(app, {"action": "stt", "b64": "", "lang": "de", "purpose": "dictate"})
    assert "empty" in t["text"]
    monkeypatch.setattr(stt, "MAX_BYTES", 20)
    t = _toast_after(app, {"action": "stt", "b64": base64.b64encode(b"x" * 60).decode(), "lang": "de", "purpose": "dictate"})
    assert "too long" in t["text"]
    t = _toast_after(app, {"action": "stt", "b64": base64.b64encode(b"x" * 21).decode(), "lang": "de", "purpose": "dictate"})
    assert "too long" in t["text"]  # passes the base64 length check, caught after decoding
    monkeypatch.setattr(stt, "MAX_BYTES", 25 * 1024 * 1024)
    t = _toast_after(app, {"action": "stt", "b64": base64.b64encode(b"bad").decode(), "mime": "audio/ogg", "lang": "de",
                           "purpose": "dictate"})
    assert "Speech recognition failed" in t["text"] and "audio/ogg" in t["text"] and t["kind"] == "error"
    # errors answer too (the page stops waiting), with purpose and ref echoed and no text
    assert _wait(lambda: "Speech recognition failed" in (((app.w.aux or {}).get("data") or {}).get("error") or ""))
    assert app.w.aux["kind"] == "stt"
    assert app.w.aux["data"]["purpose"] == "dictate" and "text" not in app.w.aux["data"]
    t = _toast_after(app, {"action": "stt", "lang": "de", "purpose": "dictate", "ref": "r9"})  # b64 missing
    assert t["kind"] == "error"
    assert app.w.aux["kind"] == "stt" and app.w.aux["data"]["ref"] == "r9" and app.w.aux["data"]["error"]


def test_stt_command_before_whisper_is_ready(app, nb, monkeypatch):
    stt = nb["STT"]
    audio = base64.b64encode(b"x").decode()
    monkeypatch.setitem(stt.state, "state", "installing")
    assert "still being set up" in _toast_after(app, {"action": "stt", "b64": audio, "lang": "de", "purpose": "dictate"})["text"]
    monkeypatch.setitem(stt.state, "state", "error")
    monkeypatch.setitem(stt.state, "error", "RuntimeError: installing faster-whisper failed (exit 1)")
    t = _toast_after(app, {"action": "stt", "b64": audio, "lang": "de", "purpose": "dictate"})
    assert "failed to set up" in t["text"] and "exit 1" in t["text"] and t["kind"] == "error"
    started = []
    monkeypatch.setattr(stt, "start", lambda install=True: started.append(install) or True)
    monkeypatch.setitem(stt.state, "state", "missing")
    assert "Loading Whisper" in _toast_after(app, {"action": "stt", "b64": audio, "lang": "de", "purpose": "dictate"})["text"]
    assert started == [False]  # installed earlier in this session: only loaded, pip never runs from here
    monkeypatch.delitem(sys.modules, "faster_whisper")
    t = _toast_after(app, {"action": "stt", "b64": audio, "lang": "de", "purpose": "dictate"})
    assert "isn't set up" in t["text"] and started == [False]  # not installed: never installs on its own
    assert app.w.aux["kind"] == "stt" and "isn't set up" in app.w.aux["data"]["error"]  # an answer, not a text


def test_stt_install_command(app, nb, monkeypatch):
    stt = nb["STT"]
    monkeypatch.setattr(stt, "start", lambda install=True: install)
    monkeypatch.setitem(stt.state, "state", "installing")
    assert "Setting up local Whisper" in _toast_after(app, {"action": "stt_install"})["text"]
    assert app.w.server["stt"]["state"] == "installing"
    monkeypatch.setattr(stt, "start", lambda install=True: False)
    assert "already being set up" in _toast_after(app, {"action": "stt_install"})["text"]
    monkeypatch.setitem(stt.state, "state", "ready")
    assert "ready" in _toast_after(app, {"action": "stt_install"})["text"]
