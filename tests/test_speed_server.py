"""Several model requests at once: vLLM's command line and its fallback without priority scheduling, the priority each
request carries (the story first, then what the reader asked for, then background work), and the restart of a
server that crashed after READY."""
import json
import subprocess
import time
from pathlib import Path

import pytest

from conftest import wait_idle
from test_lang import _german_story
from test_learn import STUDY, _items, _reply, _user

REPLY = ('Frau Weber looks up.\n\n"Wir brauchen einen Partner." (We need a partner.) She points at the empty chair, '
         'tapping the timetable with her pen while the room goes quiet.')
REFUSED = ("usage: vllm serve [model_tag] [options]\n"
           "vllm serve: error: argument --scheduling-policy: invalid choice: 'priority' (choose from 'fcfs')\n")
OOM = "torch.OutOfMemoryError: CUDA out of memory. Tried to allocate 2.00 GiB\n"


def _wait(cond, timeout=10):
    end = time.time() + timeout
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.02)
    return False


def _vllm(nb):
    """The first vLLM preset with MTP heads (the default model)."""
    return next(n for n, p in nb["PRESETS"].items() if p["backend"] == "vllm" and p.get("mtp") == "heads")


@pytest.fixture(autouse=True)
def _clean_script(fake):
    yield
    fake["script"].clear()


# ---------- the model server: a fake process, a fake health check ----------

class FakeProc:
    """Stands in for a model server process: keeps its command line, ends when told (code) or killed."""

    def __init__(self, cmd, pid):
        self.cmd, self.pid, self.code = list(cmd), pid, None

    def poll(self):
        return self.code


@pytest.fixture()
def srv(nb, tmp_path, monkeypatch):
    """A ServerManager in a temporary folder whose launches make FakeProcs (in `launched`). health["ok"] is what the
    health check answers; killing a process group ends its FakeProc."""
    SM, CFG, Sys = nb["ServerManager"], nb["CFG"], nb["Sys"]
    monkeypatch.setattr(CFG, "WORK", tmp_path)
    monkeypatch.setattr(CFG, "LOG_DIR", tmp_path)
    monkeypatch.setattr(SM, "WATCH_EVERY", 0.05)
    monkeypatch.setattr(SM, "LOAD_EVERY", 0.05)
    health = {"ok": False}
    monkeypatch.setattr(SM, "_healthy", lambda self, backend: health["ok"])

    def fetch(self, repo, revision, filename=None, log=None, allow=None):
        dest = tmp_path / "models" / repo.replace("/", "__")
        if not filename:  # a vLLM repo: a config.json for a preset's config_patch
            dest.mkdir(parents=True, exist_ok=True)
            if not (dest / "config.json").exists():
                (dest / "config.json").write_text('{"model_type": "x", "text_config": {"model_type": "x_text", "n": 1}}')
        return dest / (filename or "")
    monkeypatch.setattr(SM, "fetch", fetch)
    monkeypatch.setattr(SM, "merge_lm_head", staticmethod(lambda *a, **kw: None))  # needs the vLLM venv's torch
    launched = []
    real_popen = subprocess.Popen

    def popen(cmd, *a, **kw):
        if not (isinstance(cmd, list) and cmd and Path(str(cmd[0])).name in ("vllm", "llama-server", "None")):
            return real_popen(cmd, *a, **kw)  # anything else the test session runs meanwhile
        if kw.get("stdout") is not None:
            kw["stdout"].close()  # the log file it was given
        proc = FakeProc(cmd, 5000 + len(launched))
        launched.append(proc)
        return proc
    monkeypatch.setattr(subprocess, "Popen", popen)

    def kill_group(pid_file, wait=60):
        try:
            pid = int(Path(pid_file).read_text())
        except (FileNotFoundError, ValueError):
            return None
        for proc in launched:
            if proc.pid == pid and proc.code is None:
                proc.code = -15
        Path(pid_file).unlink(missing_ok=True)
        return pid
    monkeypatch.setattr(Sys, "kill_group", staticmethod(kill_group))
    m = SM()
    yield m, launched, health
    m.retire()


def _arg(cmd, flag):
    return cmd[cmd.index(flag) + 1]


def test_vllm_command_serves_several_requests_by_priority(nb, srv):
    m, _, _ = srv
    CFG, P = nb["CFG"], nb["PRESETS"]
    p = P[_vllm(nb)]
    cmd = m._vllm_cmd(p, {"model": "/m"}, 131072, True)
    assert CFG.PARALLEL == 4 and _arg(cmd, "--max-num-seqs") == "4"
    assert _arg(cmd, "--scheduling-policy") == "priority"
    # MTP and the memory settings as before
    assert json.loads(_arg(cmd, "--speculative-config"))["method"] == "mtp"
    assert _arg(cmd, "--gpu-memory-utilization") == "0.94" and _arg(cmd, "--max-num-batched-tokens") == "8192"
    plain = m._vllm_cmd(p, {"model": "/m"}, 131072, True, priority=False)
    assert "--scheduling-policy" not in plain and _arg(plain, "--max-num-seqs") == "4"
    assert [x for x in cmd if x not in ("--scheduling-policy", "priority")] == plain
    # llama.cpp keeps its one slot, unless the preset asks for more (test_qwen4_rp_gguf_gets_mtp_head_lora_and_four_slots)
    lp = dict(next(p for p in P.values() if p["backend"] == "llama"), slots=None)
    assert _arg(m._llama_cmd(lp, {"model": "/m"}, 131072, True), "-np") == "1"


def test_priority_refusal_lines(nb):
    E = nb["ServerManager"].PRIORITY_ERROR
    for line in ("vllm serve: error: unrecognized arguments: --scheduling-policy priority",
                 "vllm serve: error: argument --scheduling-policy: invalid choice: 'priority' (choose from 'fcfs')",
                 "ValueError: Priority scheduling is not supported with speculative decoding.",
                 "NotImplementedError: scheduling_policy=priority is not implemented for this model"):
        assert E.search(line), line
    for line in ("INFO non-default args: {'max_num_seqs': 4, 'scheduling_policy': 'priority', 'enable_prefix_caching': True}",
                 OOM, "ValueError: min_p is not supported with speculative decoding",
                 "RuntimeError: Engine core initialization failed. See root cause above."):
        assert not E.search(line), line


def test_start_records_priority_and_files_and_they_survive_a_cell_rerun(nb, srv):
    m, launched, health = srv
    name = _vllm(nb)
    m.start(name, 131072, mtp=True)
    assert len(launched) == 1 and _arg(launched[0].cmd, "--scheduling-policy") == "priority"
    assert m.state["priority"] is True and m.state["parallel"] == 4 and m.state["mtp"] is True
    assert m.state["files"]["model"].endswith(nb["PRESETS"][name]["repo"].replace("/", "__"))
    health["ok"] = True
    assert _wait(lambda: m.state["phase"] == "ready")
    saved = json.loads(m.state_file.read_text())
    assert saved["priority"] is True and saved["parallel"] == 4 and saved["files"] == m.state["files"]
    m.retire()
    new = nb["ServerManager"](adopt=m)
    try:
        assert new.state["priority"] is True and new.state["parallel"] == 4 and new.procs["vllm"] is launched[0]
    finally:
        new.retire()


def test_vllm_that_refuses_priority_starts_again_without_it_keeping_mtp(nb, srv):
    m, launched, health = srv
    m.start(_vllm(nb), 131072, mtp=True)
    first = launched[0].cmd
    m.logf["vllm"].write_text(REFUSED)
    launched[0].code = 2  # the argument parser gave up during startup
    assert _wait(lambda: len(launched) == 2 and m.state["phase"] == "loading")
    again = launched[1].cmd
    assert "--scheduling-policy" not in again and [x for x in first if x not in ("--scheduling-policy", "priority")] == again
    assert "--speculative-config" in again and m.state["mtp"] is True  # MTP stays on
    assert m.state["priority"] is False and any("priority scheduling" in w for w in m.state["warnings"])
    assert "invalid choice" in (m.logf["vllm"].parent / "vllm.crash.log").read_text()
    # only once: when it fails again, it is failed
    m.logf["vllm"].write_text(REFUSED)
    launched[1].code = 2
    assert _wait(lambda: m.state["phase"] == "failed")
    time.sleep(0.2)
    assert len(launched) == 2 and "invalid choice" in m.state["error"]


def test_plain_startup_failure_is_not_restarted(nb, srv):
    m, launched, health = srv
    m.start(_vllm(nb), 131072, mtp=True)
    m.logf["vllm"].write_text("ValueError: the model config is broken")
    launched[0].code = 1
    assert _wait(lambda: m.state["phase"] == "failed")
    time.sleep(0.2)
    assert len(launched) == 1 and m.state["priority"] is True and "after it was ready" not in m.state["error"]


def test_out_of_memory_while_loading_retries_once_with_one_request(nb, srv):
    m, launched, health = srv
    m.start(_vllm(nb), 131072, mtp=True)
    m.logf["vllm"].write_text(OOM)
    launched[0].code = 1
    assert _wait(lambda: len(launched) == 2 and m.state["phase"] == "loading")
    cmd = launched[1].cmd
    assert cmd[cmd.index("--max-num-seqs") + 1] == "1" and m.state["parallel"] == 1 and m.state["mtp"] is True
    assert any("one request at a time" in w for w in m.state["warnings"])
    m.logf["vllm"].write_text(OOM)
    launched[1].code = 1  # still out of memory: the context itself is too big, no more retries
    assert _wait(lambda: m.state["phase"] == "failed")
    time.sleep(0.2)
    assert len(launched) == 2


def test_crash_after_ready_restarts_twice_in_half_an_hour_then_stays_failed(nb, srv):
    m, launched, health = srv
    m.start(_vllm(nb), 131072, mtp=True)
    health["ok"] = True
    assert _wait(lambda: m.state["phase"] == "ready")
    first = launched[0].cmd
    health["ok"] = False
    m.logf["vllm"].write_text(OOM)
    launched[0].code = 1  # out of memory at a long context
    assert _wait(lambda: len(launched) == 2 and m.state["phase"] == "loading")
    assert launched[1].cmd == first  # same preset, context, MTP, priority and memory settings
    assert m.state["ctx"] == 131072 and m.state["mtp"] is True and m.state["priority"] is True
    w = [x for x in m.state["warnings"] if x.startswith("Restarted after a crash")]
    assert len(w) == 1 and "(1/2)" in w[0] and "smaller context" in w[0]
    assert "out of memory" in (m.logf["vllm"].parent / "vllm.crash.log").read_text().lower()
    health["ok"] = True
    assert _wait(lambda: m.state["phase"] == "ready")
    launched[1].code = -9
    assert _wait(lambda: len(launched) == 3 and m.state["phase"] in ("loading", "ready"))
    w = [x for x in m.state["warnings"] if x.startswith("Restarted after a crash")]
    assert len(w) == 1 and "(2/2)" in w[0]
    assert _wait(lambda: m.state["phase"] == "ready")
    launched[2].code = -9  # the third crash within 30 minutes: failed, as without restarts
    assert _wait(lambda: m.state["phase"] == "failed")
    time.sleep(0.2)
    assert len(launched) == 3
    assert "after it was ready" in m.state["error"] and "2 automatic restart" in m.state["error"]


def test_restarts_older_than_the_window_do_not_count(nb, srv):
    m, launched, health = srv
    m.start(_vllm(nb), 131072, mtp=True)
    health["ok"] = True
    assert _wait(lambda: m.state["phase"] == "ready")
    old = time.time() - m.RESTART_WINDOW - 60
    m.state["restarts"] = [old, old]
    launched[0].code = 1
    assert _wait(lambda: len(launched) == 2)
    assert len(m.state["restarts"]) == 1 and any("(1/2)" in x for x in m.state["warnings"])


def test_status_sees_the_crash_first_and_restarts_once(nb, srv):
    m, launched, health = srv
    m.start(_vllm(nb), 131072, mtp=True)
    health["ok"] = True
    assert _wait(lambda: m.state["phase"] == "ready")
    m.WATCH_EVERY = 5  # the watcher looks late: the widget's status() notices the crash
    time.sleep(0.1)
    launched[0].code = 1
    st = m.status()
    assert st["phase"] in ("restarting", "loading") and not st["error"]
    m.status()
    assert _wait(lambda: m.state["phase"] == "ready")
    time.sleep(0.2)
    assert len(launched) == 2 and len(m.state["restarts"]) == 1


def test_no_restart_after_stop_or_a_model_switch(nb, srv, monkeypatch):
    m, launched, health = srv
    name = _vllm(nb)
    m.start(name, 131072, mtp=True)
    health["ok"] = True
    assert _wait(lambda: m.state["phase"] == "ready")
    m.stop()  # the reader's Stop: the process ends
    time.sleep(0.3)
    assert launched[0].code == -15 and len(launched) == 1 and m.status()["phase"] == "idle"
    m.start(name, 131072, mtp=True)
    assert _wait(lambda: m.state["phase"] == "ready")
    other = name + " (copy)"  # a second vLLM preset
    monkeypatch.setitem(nb["PRESETS"], other, dict(nb["PRESETS"][name], repo="x/other"))
    m.start(other, 131072, mtp=True)  # switching models stops the first one
    assert _wait(lambda: m.state["phase"] == "ready")
    time.sleep(0.3)
    assert launched[1].code == -15 and len(launched) == 3 and m.state["preset"] == other
    assert not any(x.startswith("Restarted") for x in m.state["warnings"]) and not m.state["restarts"]


# ---------- the priority each request carries ----------

@pytest.fixture()
def by_priority(nb, monkeypatch):
    """The shared server state says: a vLLM preset started with priority scheduling (MTP off, so the body is as sent)."""
    S = nb["SERVERS"]
    monkeypatch.setitem(S.state, "preset", _vllm(nb))
    monkeypatch.setitem(S.state, "priority", True)
    monkeypatch.setitem(S.state, "mtp", False)
    return S


def test_priority_field_only_when_vllm_schedules_by_priority(nb, fake, monkeypatch):
    L, LLM, S = nb["LLM_CLIENT"], nb["LLM"], nb["SERVERS"]
    msgs = [{"role": "user", "content": "Halo."}]
    monkeypatch.setitem(S.state, "mtp", False)
    monkeypatch.setitem(S.state, "preset", None)
    monkeypatch.setitem(S.state, "priority", True)
    L.chat(msgs)
    assert "priority" not in fake["log"][-1]  # no server of ours (an external one): never
    S.state["preset"] = _vllm(nb)
    S.state["priority"] = False
    with L.lane(LLM.BACKGROUND):
        L.chat(msgs)
    assert "priority" not in fake["log"][-1]  # vLLM in arrival order refuses any priority but 0
    S.state["priority"] = True
    L.chat(msgs)
    assert fake["log"][-1]["priority"] == LLM.STORY == 0
    with L.lane(LLM.BACKGROUND):
        L.chat(msgs)
        assert fake["log"][-1]["priority"] == 5
        with L.lane(LLM.ASKED):
            L.complete(msgs)
            assert fake["log"][-1]["priority"] == 1
        L.chat(msgs)
        assert fake["log"][-1]["priority"] == 5
    assert L.priority() == 0
    S.state["preset"] = next(n for n, p in nb["PRESETS"].items() if p["backend"] == "llama")
    with L.lane(LLM.BACKGROUND):
        L.chat(msgs)
    assert "priority" not in fake["log"][-1]  # llama.cpp: never


def test_story_first_background_translation_and_idle_checks_last(engine, nb, fake, by_priority):
    chat = _german_story(nb, engine)
    fake["script"].append({"content": REPLY})
    n0 = len(fake["log"])
    engine.send(chat, "I sit down.")
    wait_idle(engine)
    turn = fake["log"][n0:]
    assert turn and all(b["priority"] == 0 for b in turn)  # the story reply and its checks
    tr = nb["Translator"](engine)
    try:
        engine.active_chat = chat
        n = len(fake["log"])
        tr._once()  # an automatic translation in the background
        auto = fake["log"][n:]
        assert auto and all("Translate the roleplay passage" in json.dumps(b) and b["priority"] == 5 for b in auto)
        root = engine.display(chat)["items"][-1]["root"]
        tr.ask(chat, root, req=3)  # the reader points at it
        n = len(fake["log"])
        tr._once()
        asked = fake["log"][n:]
        assert asked and all(b["priority"] == 1 for b in asked)
    finally:
        tr.retire()
    mid = engine.display(chat)["items"][-1]["id"]
    engine.fact_jobs[:] = [(chat, mid)]
    engine.continuity_jobs.clear()
    engine.guard_jobs.clear()
    engine.offscreen_jobs.clear()
    engine.active_chat = 0
    n = len(fake["log"])
    engine._idle_once()
    idle = fake["log"][n:]
    assert idle and all("factual claims" in json.dumps(b) and b["priority"] == 5 for b in idle)
    assert nb["LLM_CLIENT"].priority() == 0  # the lane ends with the idle work


def test_background_study_is_background_and_a_correction_is_asked(engine, nb, fake, by_priority):
    learner = nb["Learner"](engine, nb["Translator"](engine))
    try:
        chat = _german_story(nb, engine)
        _reply(nb, chat, STUDY)
        engine.active_chat = chat
        fake["script"].append({"content": json.dumps({"items": _items(), "nouns": {}, "words": []})})
        fake["script"].append({"content": json.dumps({"hard": []})})
        n = len(fake["log"])
        learner._once()
        study = fake["log"][n:]
        assert study and all(b["priority"] == 5 for b in study)
        uid = _user(nb, chat, '"Ich gehe nach Hause." (Aku pulang.)')
        fake["script"].append({"content": json.dumps({"corrected": "Ich gehe nach Hause.", "natural": "Ich geh heim.",
                                                      "natural_tr": "I'm going home.", "natural_id": "Aku pulang.",
                                                      "why": []})})
        n = len(fake["log"])
        learner._correct_quietly(chat, uid, 0)
        fix = fake["log"][n:]
        assert len(fix) == 1 and fix[0]["priority"] == 1
        assert nb["STORE"].msg(uid)["meta"]["correction"]["natural"] == "Ich geh heim."
    finally:
        learner.retire()
        learner.tr.retire()

