"""The widget's speed and self-healing: commands off the kernel's message thread, Stop at once, the database moved in
pieces both ways, history patches and coalesced history events, the heartbeat, the reader's model lane."""
import base64
import queue
import sqlite3
import threading
import time
import uuid

import pytest


def _wait(cond, timeout=10):
    end = time.time() + timeout
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.02)
    return False


@pytest.fixture()
def app(nb):
    """The notebook's ChatApp with its command worker running (the tests' conftest runs commands in place)."""
    a = nb["CHAT_APP"]
    before = a._cur()
    a._start_commands()
    yield a
    a._cmd_q = None  # the worker ends
    a.select(before or 0)


def _msg(app, sid, *cmds):
    """One message of a page: the batch of commands it repeats until they are acknowledged."""
    app.on_command({"new": {"n": time.time(), "sid": sid, "batch": [dict(c) for c in cmds]}})


def _acked(app, sid, seq):
    return (app.w.ack or {}).get("sid") == sid and app.w.ack.get("seq", 0) >= seq


def _record_aux(app, monkeypatch):
    calls, orig = [], app._aux

    def rec(kind, data, req=None, chat_id=None):
        calls.append((kind, data, req))
        orig(kind, data, req, chat_id)
    monkeypatch.setattr(app, "_aux", rec)
    return calls


# ---------- 1. commands off the receiving thread ----------

def test_commands_run_in_order_and_never_block_the_caller(app, monkeypatch):
    ran, sid = [], uuid.uuid4().hex

    def slow():
        time.sleep(0.4)
        ran.append(("slow", threading.current_thread().name))

    def fast(x=0):
        ran.append((f"fast{x}", threading.current_thread().name))
    monkeypatch.setattr(app, "c_slow", slow, raising=False)
    monkeypatch.setattr(app, "c_fast", fast, raising=False)
    t0 = time.time()
    _msg(app, sid, {"action": "slow", "_seq": 1}, {"action": "fast", "x": 1, "_seq": 2})
    # marimo merged two flushes: the next message repeats both unacknowledged commands
    _msg(app, sid, {"action": "slow", "_seq": 1}, {"action": "fast", "x": 1, "_seq": 2}, {"action": "fast", "x": 2, "_seq": 3})
    assert time.time() - t0 < 0.2  # the kernel's message thread is free at once
    assert not ran
    assert _wait(lambda: _acked(app, sid, 3))
    assert [r[0] for r in ran] == ["slow", "fast1", "fast2"]  # in order, each once
    assert {r[1] for r in ran} == {"qchat-commands"}
    # a failing command is not run again and does not stop the ones after it
    monkeypatch.setattr(app, "c_boom", lambda: (_ for _ in ()).throw(ValueError("boom")), raising=False)
    _msg(app, sid, {"action": "boom", "_seq": 4}, {"action": "fast", "x": 5, "_seq": 5})
    assert _wait(lambda: _acked(app, sid, 5))
    assert [r[0] for r in ran][-1] == "fast5" and "boom" in app.w.toast["text"]


def test_the_worker_stops_when_the_app_is_retired(nb):
    from types import SimpleNamespace
    ran, q = [], queue.Queue()
    obj = SimpleNamespace(dead=False, _cmd_q=q, _run_batch=lambda cmd: ran.append(cmd))
    t = threading.Thread(target=nb["ChatApp"]._cmd_loop, args=(obj, q), daemon=True)
    t.start()
    q.put({"sid": "x"})
    assert _wait(lambda: ran == [{"sid": "x"}], 3)
    obj.dead = True  # a re-run of the cell retired the app
    t.join(3)
    assert not t.is_alive()


def test_stop_acts_at_once_while_a_slow_command_runs(app, monkeypatch):
    stops, sid = [], uuid.uuid4().hex
    eng = app.engine
    monkeypatch.setattr(eng, "stop_now", lambda: stops.append(threading.current_thread().name))
    gate = threading.Event()

    def slow():
        gate.wait(5)
    monkeypatch.setattr(app, "c_slow", slow, raising=False)
    _msg(app, sid, {"action": "slow", "_seq": 1})
    time.sleep(0.1)
    me = threading.current_thread().name
    _msg(app, sid, {"action": "slow", "_seq": 1}, {"action": "stop", "_seq": 2})
    assert stops == [me]  # acted on in the receiving thread, before the slow command ended
    _msg(app, sid, {"action": "slow", "_seq": 1}, {"action": "stop", "_seq": 2})  # the same message again
    assert stops == [me]
    gate.set()
    assert _wait(lambda: _acked(app, sid, 2))
    assert stops == [me, "qchat-commands"]  # and once more in its place in the order (stops what came before it)
    _msg(app, sid, {"action": "stop", "_seq": 2})  # repeated after it ran: nothing
    time.sleep(0.2)
    assert stops == [me, "qchat-commands"]


# ---------- 2. heartbeat ----------

def test_the_heartbeat_ticks_on_its_own(app, monkeypatch):
    b0 = app.w.beat
    assert _wait(lambda: app.w.beat != b0, app.BEAT_S + 2)
    assert any(t.name == "qchat-beat" and t.is_alive() for t in threading.enumerate())


# ---------- 3. the database in pieces ----------

def _db_with_marker(nb, tmp_path, marker):
    S = nb["STORE"]
    src = tmp_path / "copy.sqlite"
    S.backup_to(src)
    con = sqlite3.connect(src)
    con.execute("INSERT INTO meta (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (marker, '"yes"'))
    con.commit()
    con.close()
    return src.read_bytes()


def test_chunked_load_imports_the_database_and_cleans_up(app, nb, tmp_path, monkeypatch):
    S, CFG = nb["STORE"], nb["CFG"]
    aux = _record_aux(app, monkeypatch)
    data = _db_with_marker(nb, tmp_path, "speedtest-load")
    piece = 64 * 1024
    parts = [data[i:i + piece] for i in range(0, len(data), piece)]
    sid, seq = uuid.uuid4().hex, 0

    def cmd(action, **kw):
        nonlocal seq
        seq += 1
        _msg(app, sid, {"action": action, "_seq": seq, **kw})
        assert _wait(lambda: _acked(app, sid, seq)), action

    cmd("load_begin", name="db.sqlite", size=len(data), chunks=len(parts), req=11)
    kind, ans, req = aux[-1]
    assert kind == "load" and req == 11 and ans["id"] and ans["next"] == 0
    uid = ans["id"]
    tmp = CFG.WORK / f"qchat-upload-{uid}.part"
    assert tmp.exists()
    for i, p in enumerate(parts):
        cmd("load_chunk", id=uid, i=i, b64=base64.b64encode(p).decode())
    cmd("load_chunk", id=uid, i=0, b64=base64.b64encode(parts[0]).decode())  # a piece that came twice: ignored
    assert tmp.stat().st_size == len(data)
    try:
        cmd("load_finish", id=uid, req=12)
        assert aux[-1] == ("load", {"id": uid, "done": True}, 12)
        assert S.meta_get("speedtest-load") == "yes"
        assert not tmp.exists() and not list(CFG.WORK.glob("qchat-upload-*"))
        assert "Database loaded" in app.w.toast["text"]
    finally:
        S.x("DELETE FROM meta WHERE key = 'speedtest-load'")


def test_chunked_load_failures_answer_and_delete_the_temp_file(app, nb, monkeypatch):
    CFG = nb["CFG"]
    aux = _record_aux(app, monkeypatch)
    sid, seq = uuid.uuid4().hex, 0

    def cmd(action, **kw):
        nonlocal seq
        seq += 1
        _msg(app, sid, {"action": action, "_seq": seq, **kw})
        assert _wait(lambda: _acked(app, sid, seq)), action

    cmd("load_begin", name="a.sqlite", size=10, chunks=2)
    first = aux[-1][1]["id"]
    cmd("load_begin", name="b.sqlite", size=10, chunks=2)  # a new begin drops the unfinished upload
    second = aux[-1][1]["id"]
    assert not (CFG.WORK / f"qchat-upload-{first}.part").exists()
    assert (CFG.WORK / f"qchat-upload-{second}.part").exists()
    cmd("load_chunk", id=first, i=0, b64="AAAA")  # the old upload: an answer, the new one stays
    assert aux[-1][0] == "load" and aux[-1][1]["id"] == first and "no longer running" in aux[-1][1]["error"]
    assert (CFG.WORK / f"qchat-upload-{second}.part").exists()
    cmd("load_chunk", id=second, i=1, b64="AAAA")  # a piece missing
    assert aux[-1][1]["id"] == second and "missing" in aux[-1][1]["error"]
    assert app._up is None and not list(CFG.WORK.glob("qchat-upload-*"))
    # not a database: the import fails, the page is answered, nothing is left behind
    cmd("load_begin", name="c.sqlite", size=12, chunks=1)
    third = aux[-1][1]["id"]
    cmd("load_chunk", id=third, i=0, b64=base64.b64encode(b"not a db....").decode())
    cmd("load_finish", id=third)
    assert aux[-1][1]["id"] == third and aux[-1][1]["error"]
    assert not list(CFG.WORK.glob("qchat-upload-*"))
    cmd("load_begin", name="d.sqlite", size=0, chunks=0)
    assert aux[-1][1]["error"] and aux[-1][1]["id"] is None


class _Page(threading.Thread):
    """Plays the page's side of a download: takes the xfer pieces of its sid and acknowledges them."""

    def __init__(self, app, sid, ack=True):
        super().__init__(daemon=True)
        self.app, self.sid, self.ack = app, sid, ack
        self.q, self.pieces, self.seen, self.done, self.error = queue.Queue(), {}, [], threading.Event(), None
        self.seq = 100
        app.w.observe(self._on, names="xfer")

    def _on(self, change):
        self.q.put((dict(change["new"] or {}), len(self.pieces)))

    def run(self):
        while not self.done.is_set():
            try:
                x, have = self.q.get(timeout=0.1)
            except queue.Empty:
                continue
            if x.get("sid") != self.sid:
                continue
            if x.get("error"):
                self.error = x["error"]
                self.done.set()
                return
            self.seen.append((x["i"], x["t"], have))
            self.pieces[x["i"]] = base64.b64decode(x["b64"])
            if self.ack:
                self.seq += 1
                _msg(self.app, self.sid, {"action": "xfer_ack", "id": x["id"], "i": x["i"], "_seq": self.seq})
            if self.ack and len(self.pieces) == x["n"]:
                self.done.set()

    def stop(self):
        self.done.set()
        self.app.w.unobserve(self._on, names="xfer")


def test_chunked_save_streams_a_consistent_copy_with_acks(app, nb, tmp_path, monkeypatch):
    S, CFG = nb["STORE"], nb["CFG"]
    monkeypatch.setattr(app, "XFER_CHUNK", 64 * 1024)
    sid = uuid.uuid4().hex
    other = _Page(app, uuid.uuid4().hex)  # another page: it never gets these pieces
    page = _Page(app, sid)
    other.start()
    page.start()
    # the worker is held by a slow command the whole time: the acks must not wait for it
    gate = threading.Event()
    monkeypatch.setattr(app, "c_slow", lambda: gate.wait(20), raising=False)
    try:
        _msg(app, sid, {"action": "save_db", "_seq": 1}, {"action": "slow", "_seq": 2})
        assert page.done.wait(20) and page.error is None
        n = max(page.pieces) + 1
        assert sorted(page.pieces) == list(range(n)) and n > 1
        assert [s[2] for s in page.seen] == list(range(n))  # each piece came after the one before was taken
        assert not other.pieces
    finally:
        gate.set()
        page.stop()
        other.stop()
    out = tmp_path / "saved.sqlite"
    out.write_bytes(b"".join(page.pieces[i] for i in range(n)))
    con = sqlite3.connect(out)
    try:
        assert con.execute("PRAGMA quick_check").fetchone()[0] == "ok"
        assert con.execute("SELECT COUNT(*) FROM messages").fetchone()[0] == S.one("SELECT COUNT(*) AS n FROM messages")["n"]
    finally:
        con.close()
    assert _wait(lambda: app._xfer is None and app.w.xfer == {})
    assert not list(CFG.WORK.glob("qchat-save-*"))


def test_chunked_save_without_acks_resends_then_gives_up(app, nb, monkeypatch):
    CFG = nb["CFG"]
    monkeypatch.setattr(app, "XFER_RESEND", 0.3)
    monkeypatch.setattr(app, "XFER_TIMEOUT", 1.2)
    sid = uuid.uuid4().hex
    page = _Page(app, sid, ack=False)
    page.start()
    try:
        _msg(app, sid, {"action": "save_db", "_seq": 1})
        assert page.done.wait(10)
        assert "page stopped answering" in page.error
        assert len({t for i, t, _ in page.seen if i == 0}) >= 2  # piece 0 went again before it gave up
        assert all(i == 0 for i, _, _ in page.seen)
    finally:
        page.stop()
    assert "download failed" in app.w.toast["text"] and app.w.toast["kind"] == "error"
    assert _wait(lambda: app._xfer is None)
    assert not list(CFG.WORK.glob("qchat-save-*"))


# ---------- 4. history: patches and coalescing ----------

def _apply(page, h):
    """What the page does with a history: take it whole, or apply a patch that fits (else None: ask for it whole)."""
    if not h.get("patch"):
        return {"rev": h["rev"], "chat": h.get("chat_id"), "items": list(h["items"]), "total": h["total"]}
    if not page or h["base"] != page["rev"] or h.get("chat_id") != page["chat"]:
        return None
    by = {it["key"]: it for it in page["items"]}
    by.update({it["key"]: it for it in h["upd"]})
    return {"rev": h["rev"], "chat": h["chat_id"], "items": [by[k] for k in h["order"]], "total": h["total"]}


def test_history_patches_carry_only_what_changed(nb):
    app, S = nb["CHAT_APP"], nb["STORE"]
    before = app._cur()
    chat = app.engine.new_chat("chat", "patches")
    ids, parent = [], None
    for i in range(6):
        parent = S.add_message(chat, parent, "user" if i % 2 == 0 else "assistant", f"text {i}")
        ids.append(parent)
    try:
        app.select(chat)
        full = app.w.history
        assert not full.get("patch") and full["chat_id"] == chat and len(full["items"]) == 6
        assert all(it["key"] for it in full["items"])
        page = _apply(None, full)
        S.update_message(ids[3], content="changed")
        app.on_event("history", chat)
        h = app.w.history
        assert h["patch"] and h["base"] == full["rev"] and h["rev"] == full["rev"] + 1
        assert [it["id"] for it in h["upd"]] == [ids[3]] and h["upd"][0]["content"] == "changed"
        assert h["order"] == [it["key"] for it in full["items"]] and "items" not in h
        page = _apply(page, h)
        rev = app.w.history["rev"]
        app.on_event("history", chat)  # nothing changed: nothing goes
        assert app.w.history["rev"] == rev
        new = S.add_message(chat, ids[-1], "user", "one more")
        app.on_event("history", chat)
        h = app.w.history
        assert [it["id"] for it in h["upd"]] == [new] and len(h["order"]) == 7
        page = _apply(page, h)
        assert page["items"] == app.engine.display(chat)["items"]
        # a page that missed a patch asks for the whole history: it comes from what was sent last
        app._run_command({"action": "history_full"})
        h = app.w.history
        assert not h.get("patch") and h["items"] == page["items"] and h["rev"] == page["rev"] + 1
        stale = dict(page, rev=page["rev"] - 5)
        S.update_message(new, content="again")
        app.on_event("history", chat)
        assert _apply(stale, app.w.history) is None  # the base does not fit
        app.limit = 3
        app._run_command({"action": "load_more"})  # Load earlier: whole
        assert not app.w.history.get("patch") and len(app.w.history["items"]) == 7
    finally:
        app.select(before or 0)


def test_coalescing_merges_bursts(nb, monkeypatch):
    app, S = nb["CHAT_APP"], nb["STORE"]
    Throttle = type(app._hist_soon)
    runs = []
    th = Throttle(lambda: runs.append(time.monotonic()), 0.2)
    t0 = time.monotonic()
    for _ in range(40):
        th()
    last = time.monotonic()
    assert _wait(lambda: len(runs) >= 2, 2)
    time.sleep(0.4)
    assert len(runs) == 2 and runs[0] - t0 < 0.05 and runs[1] >= last  # the first at once, one more after the burst
    # in the app: a burst of history events makes a few views, and the last change shows
    before = app._cur()
    chat = app.engine.new_chat("chat", "burst")
    first = S.add_message(chat, None, "user", "start")
    views = []
    real_view = app._view

    def counted(cur, **kw):
        views.append(kw)
        return real_view(cur, **kw)
    try:
        app.select(chat)
        monkeypatch.setattr(app, "_view", counted)
        monkeypatch.setattr(app, "_hist_soon", Throttle(app._history_now, 0.25))
        other = app.engine.new_chat("chat", "elsewhere")
        t0 = time.monotonic()
        for i in range(25):
            S.update_message(first, content=f"step {i}")
            app.on_event("history", chat)
            app.on_event("history", other)  # not the open chat: no view of it
        dur = time.monotonic() - t0
        assert _wait(lambda: app.w.history.get("patch") and (app.w.history["upd"] or [{}])[-1].get("content") == "step 24"
                     or app.w.history.get("items", [{}])[-1].get("content") == "step 24", 3)
        time.sleep(0.4)
        assert 1 <= len(views) <= 2 + int(dur / 0.25) and len(views) < 10, (views, dur)
        assert app._cur() == chat
    finally:
        monkeypatch.undo()
        app.select(before or 0)


# ---------- 5. the reader's lane ----------

def test_reader_work_runs_on_the_asked_lane(nb, monkeypatch):
    app, LLM_CLIENT, LLM = nb["CHAT_APP"], nb["LLM_CLIENT"], nb["LLM"]
    seen = []
    app._spawn(lambda: seen.append(LLM_CLIENT.priority())).join(5)
    assert seen == [LLM.ASKED]
    assert LLM_CLIENT.priority() == LLM.STORY  # the caller's lane is untouched
    got = threading.Event()

    def help_write(cid, text, lang=None):
        seen.append(LLM_CLIENT.priority())
        got.set()
        return {"options": [{"text": "x"}]}
    monkeypatch.setattr(app.learner, "help_write", help_write)
    app._run_command({"action": "help_write", "text": "hallo", "req": 5})
    assert got.wait(5) and seen[-1] == LLM.ASKED
    run = app._laned(lambda: LLM_CLIENT.priority())
    assert run() == LLM.ASKED and LLM_CLIENT.priority() == LLM.STORY
