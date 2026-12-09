"""Audit fixes in the background workers, speech-to-text, server control, web and file tools and the widget's command
layer: each test pins the fixed behaviour of one finding."""
import base64
import json
import socket
import sys
import threading
import time
import types

import pytest

from conftest import wait_idle
from test_lang import _german_story

REPLY = ('Frau Weber looks up.\n\n"Wir brauchen einen Partner." (We need a partner.) She points at the empty chair, '
         'tapping the timetable with her pen while the room goes quiet.')
FIX = {"corrected": "Ich gehe nach Hause.", "natural": "Ich geh heim.", "natural_tr": "I'm going home.",
       "natural_id": "Aku pulang.", "why": ["After 'ich' the verb is 'gehe'."]}


@pytest.fixture(autouse=True)
def _clean_script(fake, nb):
    S = nb["STORE"]
    top = S.one("SELECT COALESCE(MAX(id), 0) AS m FROM vocab")["m"]
    yield
    fake["script"].clear()
    fake["fail_next"] = False
    S.x("DELETE FROM vocab WHERE id > ?", (top,))  # cards made here are due at once: later tests count due cards


@pytest.fixture()
def learner(nb, engine):
    lr = nb["Learner"](engine, nb["Translator"](engine))
    yield lr
    lr.retire()
    lr.tr.retire()


@pytest.fixture()
def app(nb, engine, learner, monkeypatch):
    a = nb["CHAT_APP"]
    monkeypatch.setattr(a, "engine", engine)
    monkeypatch.setattr(a, "learner", learner)
    monkeypatch.setattr(a, "tr", learner.tr)
    old = a.w.chat
    a.w.aux = {}
    yield a
    a.w.chat = old


def _wait(cond, timeout=10):
    end = time.time() + timeout
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.03)
    return False


def _answer(fake, obj, **extra):
    fake["script"].append({"content": json.dumps(obj, ensure_ascii=False), **extra})


def _user(nb, chat, text):
    S = nb["STORE"]
    return S.add_message(chat, S.chat(chat)["head_id"], "user", text, meta={"typed": text})


def _aux_for(app, kind, req, timeout=10):
    assert _wait(lambda: (app.w.aux or {}).get("kind") == kind and app.w.aux.get("req") == req, timeout), \
        (app.w.aux, app.w.toast)
    return app.w.aux


def _translate_calls(fake, n0):
    return [b for b in fake["log"][n0:] if "Translate the roleplay passage" in json.dumps(b)]


# ---------- 1. the Translator gives up on a reply it cannot translate ----------

def test_translator_backs_off_and_moves_to_the_next_reply(engine, nb, fake):
    chat = _german_story(nb, engine)
    fake["script"].append({"content": REPLY})
    engine.send(chat, "I sit down.")
    wait_idle(engine)
    tr = nb["Translator"](engine)
    engine.active_chat = chat
    roots = [r for _, r in tr._todo(chat, tr.AUTO_DEPTH)]
    assert roots
    n0 = len(fake["log"])
    for _ in range(5):  # five idle ticks; the fake answers narration, never the JSON asked for
        tr._once()
    calls = _translate_calls(fake, n0)
    assert len(calls) <= 2 * len(roots)  # each reply tried once (two requests per try), not every tick
    assert set(tr._tries) == set(roots) and all(t["n"] == 1 for t in tr._tries.values())
    n1 = len(fake["log"])
    tr._once()
    assert len(fake["log"]) == n1  # all waiting out their back-off: no request
    for t in tr._tries.values():  # the back-off is over: tried again, and after MAX_TRIES never again
        t["n"], t["next"] = tr.MAX_TRIES - 1, 0
    tr._wake = 0
    for _ in range(len(roots) + 3):
        tr._once()
    assert all(t["n"] == tr.MAX_TRIES for t in tr._tries.values())
    n2 = len(fake["log"])
    for t in tr._tries.values():
        t["next"] = 0
    tr._wake = 0
    tr._once()
    assert len(fake["log"]) == n2
    tr.retire()


def test_asked_translation_that_fails_answers_the_page(engine, nb, fake, app):
    chat = _german_story(nb, engine)
    fake["script"].append({"content": REPLY})
    engine.send(chat, "I sit down.")
    wait_idle(engine)
    root = engine.display(chat)["items"][-1]["root"]
    tr = app.tr
    tr.ask(chat, root, req=7)
    tr._once()
    ev = engine.events.of("translate")
    assert ev and ev[-1]["root"] == root and ev[-1]["req"] == 7 and ev[-1]["chat_id"] == chat and ev[-1]["error"]
    app.on_event("translate", ev[-1])  # what the app's engine does with it
    aux = _aux_for(app, "translate", 7)
    assert aux["chat_id"] == chat and aux["data"]["root"] == root and "translate" in aux["data"]["error"]
    # a chat that gets no Indonesian versions answers at once
    plain = engine.new_chat("chat", "plain")
    app.w.chat = {"id": plain}
    app._run_command({"action": "translate", "mid": 5, "req": 8})
    aux = _aux_for(app, "translate", 8)
    assert aux["data"]["root"] == 5 and aux["data"]["error"] and aux["chat_id"] == plain


# ---------- 2. a late history event does not pull the old chat back ----------

def test_history_event_for_the_old_chat_after_switching(nb, monkeypatch):
    app = nb["CHAT_APP"]
    S, e = nb["STORE"], app.engine
    before = app._cur()
    A, B = e.new_chat("chat", "A"), e.new_chat("chat", "B")
    S.add_message(A, None, "assistant", "pesan di A")
    S.add_message(B, None, "assistant", "pesan di B")
    app.select(A)
    real = app.chat_info

    def slow_info(chat):
        if threading.current_thread().name == "bg":
            time.sleep(0.4)  # PROMPT.ctx in _conflicts: slow on a big story
        return real(chat)
    monkeypatch.setattr(app, "chat_info", slow_info)
    try:
        t = threading.Thread(target=app.on_event, args=("history", A), name="bg")
        t.start()
        time.sleep(0.1)
        app._run_command({"action": "select", "chat_id": B})  # the reader opens chat B meanwhile
        t.join()
        assert app._cur() == B and e.active_chat == B
        assert [i["content"] for i in app.w.history["items"]] == ["pesan di B"]
        app.on_event("history", B)  # the open chat's own events still show
        assert app._cur() == B and app.w.chat["title"] == "B"
    finally:
        monkeypatch.undo()
        app.select(before or 0)


# ---------- 3, 8. the model server: crash after ready, start timeout, cell re-run ----------

class FakeProc:
    def __init__(self):
        self.code = None

    def poll(self):
        return self.code


@pytest.fixture()
def sm(nb, tmp_path, monkeypatch):
    """A ServerManager working in a temporary folder, with a vLLM preset and a fake process."""
    SM, CFG = nb["ServerManager"], nb["CFG"]
    monkeypatch.setattr(CFG, "WORK", tmp_path)
    monkeypatch.setattr(CFG, "LOG_DIR", tmp_path)
    monkeypatch.setattr(SM, "WATCH_EVERY", 0.05)
    m = SM()
    name = next(n for n, p in nb["PRESETS"].items() if p["backend"] == "vllm")
    m.state.update(phase="loading", preset=name, ctx=131072, mtp=False)
    m.procs["vllm"] = FakeProc()
    (tmp_path / "vllm.log").write_text("INFO loading\n")
    yield m, nb["PRESETS"][name]
    m.retire()


def test_server_crash_after_ready_is_reported(sm, monkeypatch):
    m, p = sm
    monkeypatch.setattr(m, "_healthy", lambda backend: True)
    t = threading.Thread(target=m._watch, args=(p, {}, 131072, m.gen), daemon=True)
    t.start()
    assert _wait(lambda: m.state["phase"] == "ready", 5)
    time.sleep(0.2)
    assert t.is_alive()  # it keeps watching after ready
    (m.logf["vllm"]).write_text("torch.OutOfMemoryError: CUDA out of memory. Tried to allocate 2.00 GiB\n")
    m.procs["vllm"].code = 1  # vLLM dies at a long context
    assert _wait(lambda: m.state["phase"] == "failed", 5)
    assert "after it was ready" in m.state["error"] and "out of memory" in m.state["error"].lower()
    t.join(2)
    assert not t.is_alive()


def test_status_notices_a_dead_server_without_the_watcher(sm):
    m, p = sm
    m.state["phase"] = "ready"
    m.procs["vllm"].code = -9
    st = m.status()
    assert st["phase"] == "failed" and "after it was ready" in st["error"]


def test_server_that_never_gets_healthy_is_given_up(sm, monkeypatch):
    m, p = sm
    monkeypatch.setattr(m, "_healthy", lambda backend: False)
    monkeypatch.setattr(m, "START_TIMEOUT", 0.3)
    m._watch(p, {}, 131072, m.gen)
    assert m.state["phase"] == "failed" and "health check" in m.state["error"] and "vllm" not in m.procs


def test_server_manager_survives_a_cell_rerun(nb, tmp_path, monkeypatch):
    import json as _json
    SM, CFG = nb["ServerManager"], nb["CFG"]
    assert sys.modules["_qchat_runtime"].servers is nb["SERVERS"]  # registered, like the engine and the browser
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    monkeypatch.setattr(CFG, "PORT", port)
    monkeypatch.setattr(CFG, "WORK", tmp_path)
    monkeypatch.setattr(CFG, "LOG_DIR", tmp_path)
    monkeypatch.setattr(SM, "WATCH_EVERY", 0.05)
    monkeypatch.setattr(SM, "_healthy", lambda self, backend: True)
    old = SM()
    old._start_proxy(4096)  # the llama.cpp proxy holds the chat's port
    name = next(n for n, p in nb["PRESETS"].items() if p["backend"] == "vllm")
    old.procs["vllm"] = FakeProc()
    old.state.update(phase="loading", preset=name, ctx=4096)
    old._save()
    old.retire()  # what the cell does to the previous manager
    new = SM(adopt=old)
    try:
        new._start_proxy(4096)  # the port is free again: no "address in use"
        assert new.procs["vllm"] is old.procs["vllm"]
        assert _wait(lambda: new.state["phase"] == "ready", 5)  # an adopted server is watched: no stuck "loading"
        assert _json.loads((tmp_path / "server.json").read_text())["phase"] == "ready"
        with pytest.raises(RuntimeError, match="replaced"):
            old.start(name, 4096)
    finally:
        new.retire()


# ---------- 4. word order after Stop ----------

def test_word_order_works_after_the_reader_pressed_stop(engine, nb, fake):
    chat = _german_story(nb, engine)
    tr = nb["Translator"](engine)
    engine.stop_now()  # Stop on an earlier reply: engine.stop stays set until the next turn
    _answer(fake, {"chunks": [{"text": "Wir", "role": "subject", "gloss": "we"}, {"text": "gehen", "role": "verb", "gloss": "go"}],
                   "en": [{"text": "We", "chunk": 1}, {"text": "go", "chunk": 2}],
                   "id": [{"text": "Kita", "chunk": 1}, {"text": "pergi", "chunk": 2}]})
    data = tr.word_order(chat, "Wir gehen jetzt los, sagt sie.")
    assert data and [c["text"] for c in data["chunks"]] == ["Wir", "gehen"]
    tr.retire()


def test_word_order_failure_answers_with_an_error(app, engine, nb, fake):
    chat = _german_story(nb, engine)
    app.w.chat = {"id": chat}
    fake["script"].append({"content": "no json here"})
    app._run_command({"action": "wordorder", "text": "Das ist nicht so einfach, oder?", "req": 21})
    aux = _aux_for(app, "wordorder", 21)
    assert aux["data"]["text"] == "Das ist nicht so einfach, oder?" and aux["data"]["error"] and aux["chat_id"] == chat


# ---------- 5. the browser stays on the public web ----------

def test_visit_refuses_local_and_private_addresses(nb, monkeypatch):
    web = nb["WebTools"]()
    monkeypatch.setattr(web, "_resolve", lambda host: {"metadata.example": ["169.254.169.254"],
                                                      "intranet.example": ["10.1.2.3"],
                                                      "mixed.example": ["93.184.216.34", "127.0.0.1"],
                                                      "public.example": ["93.184.216.34"]}.get(host, []))
    refused = ["http://169.254.169.254/latest/meta-data/", "http://127.0.0.1:8000/v1/models", "http://localhost:2718/",
               "http://10.0.0.5/", "http://192.168.1.1/", "http://172.16.0.1/", "http://100.64.0.1/", "http://[::1]/",
               "http://[::ffff:127.0.0.1]/", "http://2130706433/", "http://0x7f000001/", "http://127.1/",
               "http://0.0.0.0/", "http://metadata.google.internal/", "http://metadata.example/",
               "http://intranet.example/", "http://mixed.example/", "http://nowhere.example/", "file:///etc/passwd",
               "ftp://93.184.216.34/"]
    for url in refused:
        assert web.url_refused(url), url
    assert web.url_refused("https://93.184.216.34/page") == "" and web.url_refused("https://public.example/") == ""
    assert web.url_refused("data:text/plain,hi") == ""
    out, shot = web.visit("http://169.254.169.254/latest/meta-data/iam/")
    assert "refused" in json.loads(out)["error"] and shot is None
    assert web.thread is None  # never even opened the browser


def test_wiki_language_cannot_change_the_host(nb, monkeypatch):
    web = nb["WebTools"]()
    urls = []
    monkeypatch.setattr(nb["Sys"], "get_json", lambda url, headers=None, timeout=10: urls.append(url) or {
        "query": {"search": [], "pages": [{"title": "Berlin", "extract": "Berlin ist..."}]}})
    assert "error" in json.loads(web.wiki_read("Berlin", lang="evil.com/x?"))
    res = json.loads(web.wiki_search("Berlin", langs=("de", "127.0.0.1:8000#")))
    assert len(urls) == 1 and urls[0].startswith("https://de.wikipedia.org/") and res["notes"]
    assert json.loads(web.wiki_read("Berlin", lang="zh-yue"))["title"] == "Berlin"


def _any_chromium(monkeypatch):
    """Use an installed Chromium of another Playwright build when the expected one is missing (test machines)."""
    import glob
    import os
    from playwright.sync_api._generated import BrowserType
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~/.cache")
    found = sorted(glob.glob(os.path.join(base, "ms-playwright", "chromium_headless_shell-*", "*", "chrome-headless-shell*"))
                   + glob.glob(os.path.join(base, "ms-playwright", "chromium-*", "*", "chrome.exe")))
    if not found:
        return
    orig = BrowserType.launch

    def launch(self, *a, **k):
        try:
            return orig(self, *a, **k)
        except Exception as e:
            if "Executable doesn't exist" not in str(e):
                raise
            return orig(self, *a, **{**k, "executable_path": found[-1]})
    monkeypatch.setattr(BrowserType, "launch", launch)


def test_visit_refuses_a_redirect_to_a_private_address(nb, monkeypatch):
    """A public page that redirects the browser to this machine: the content is not returned."""
    pytest.importorskip("playwright.sync_api")
    import asyncio
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            if self.path.startswith("/start"):
                self.send_response(302)
                self.send_header("Location", f"http://localhost:{self.server.server_address[1]}/secret")
                self.end_headers()
                return
            body = b"<html><body>TOPSECRET metadata token</body></html>"
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    policy = asyncio.get_event_loop_policy()
    if sys.platform == "win32":  # marimo switches Windows to the selector loop, which cannot start subprocesses
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    web = nb["WebTools"]()
    # this test's server stands in for a public site; "localhost" stays refused
    monkeypatch.setattr(web, "host_refused", lambda host: "" if host == "127.0.0.1" else f"{host} is this machine")
    monkeypatch.setitem(sys.modules, "camoufox", None)  # straight to Chromium
    _any_chromium(monkeypatch)
    try:
        out, _ = web.visit(f"http://127.0.0.1:{srv.server_address[1]}/start")
        if "Executable doesn't exist" in out or "browser gagal" in out:
            pytest.skip("no Chromium for Playwright here")
        res = json.loads(out)
        assert "TOPSECRET" not in out and "redirected to a refused address" in res.get("error", ""), res
        # a direct page on the "public" host still works through the guard
        out, _ = web.visit(f"http://127.0.0.1:{srv.server_address[1]}/plain")
        assert "TOPSECRET" in json.loads(out)["text"], out
    finally:
        try:
            web._run(web._close)
        except Exception:
            pass
        web.shutdown()
        srv.shutdown()
        asyncio.set_event_loop_policy(policy)


# ---------- 6. background JSON tasks and a model that cannot stop thinking ----------

def test_thinking_budget_for_presets_that_always_think(nb, engine, fake, learner):
    P, budget = nb["PRESETS"], nb["thinking_budget"]
    qwen = next(p for p in P.values() if p["family"] == "qwen" and "off" in p["thinking"])
    build2 = dict(qwen, thinking=("low", "medium", "high", "xhigh"))  # a model that cannot turn thinking off
    assert budget(build2, "off") > 0 and budget(qwen, "off") == 0
    # the Learner and the translator think at the chat's level (never off), with its budget on top of the answer
    P_ = nb["PROMPT"]
    n = len(fake["log"])
    _answer(fake, {"items": []})
    c1, c2 = {"preset": build2, "settings": {}}, {"preset": qwen, "settings": {"thinking": "xhigh"}}
    learner._ask_json(c1, "Give the meaning.", 500, None)
    learner.tr._ask_json(c2, "Translate.", 900, None)
    assert fake["log"][n]["max_tokens"] == 500 + P_.think_budget(c1)
    assert fake["log"][n + 1]["max_tokens"] == 900 + 32000
    assert fake["log"][n + 1]["chat_template_kwargs"]["reasoning_effort"] == "xhigh"


def test_empty_meaning_is_a_failure_not_no_story_line(app, engine, nb, fake):
    chat = _german_story(nb, engine)
    S = nb["STORE"]
    uid = _user(nb, chat, "I wait.")
    S.add_message(chat, uid, "assistant", 'Frau Weber nods. "Kannst du mir bitte das Salz geben?" (Can you pass the salt?)')
    app.w.chat = {"id": chat}
    fake["script"].append({"content": ""})  # all of the budget went into reasoning
    app._run_command({"action": "challenge", "lang": "de", "req": 31})
    aux = _aux_for(app, "challenge", 31)
    assert aux["data"]["lang"] == "de" and "meaning" in aux["data"]["error"] and "Play a few turns" not in aux["data"]["error"]
    empty = engine.new_chat("rp", "leer")
    app.w.chat = {"id": empty}
    S.x("UPDATE chats SET updated = ? WHERE id = ?", (time.time() + 1e6, empty))  # the newest story has no lines
    app._run_command({"action": "challenge", "lang": "de", "req": 32})
    assert "Play a few turns" in _aux_for(app, "challenge", 32)["data"]["error"]


# ---------- 7. corrections follow the background rules ----------

def test_correction_yields_to_a_new_turn_and_is_redone(engine, nb, fake, learner):
    chat = _german_story(nb, engine)
    S = nb["STORE"]
    uid = _user(nb, chat, '"Ich bin gehen nach Hause." (Aku pulang.)')
    _answer(fake, FIX, slow=0.1)  # the check streams slowly
    fake["script"].append({"content": "Frau Weber waves."})  # the turn's reply
    _answer(fake, FIX)  # the check again, after the turn
    n = len(fake["log"])
    t = threading.Thread(target=learner._correct_quietly, args=(chat, uid, 0), daemon=True)
    t.start()
    assert _wait(lambda: engine.bg_busy and len(fake["log"]) > n)  # it holds the background slot
    engine.send(chat, "Aku duduk dulu ya.")  # a new turn cancels it
    wait_idle(engine)
    t.join(15)
    meta = S.msg(uid)["meta"]
    assert meta["correction"]["corrected"] == "Ich gehe nach Hause." and "correction_error" not in meta
    assert not engine.bg_busy
    assert len(fake["log"]) == n + 3  # cancelled check, the reply, the check again


def test_database_load_waits_for_a_running_correction(engine, nb, fake, learner):
    chat = _german_story(nb, engine)
    uid = _user(nb, chat, '"Ich habe gestern in die Mensa gegessen."')
    _answer(fake, FIX, slow=0.1)
    t = threading.Thread(target=learner._correct_quietly, args=(chat, uid, 0), daemon=True)
    t.start()
    assert _wait(lambda: engine.bg_busy)
    t0 = time.time()
    engine._import_guard()  # what a Load does first: the correction stops and gives the slot back
    try:
        assert not engine.bg_busy and time.time() - t0 < 5
        time.sleep(0.3)
        assert "correction" not in nb["STORE"].msg(uid)["meta"]  # cancelled, not stored half-done
        assert t.is_alive()  # waiting to run again once the load is over
    finally:
        learner.retire()
        t.join(5)
        engine.importing = False


def test_failed_correction_is_shown_and_can_be_retried(app, engine, nb, fake, learner):
    chat = _german_story(nb, engine)
    S = nb["STORE"]
    uid = _user(nb, chat, '"Ich bin gehen nach Hause."')
    fake["script"].append({"content": "I cannot help with that."})  # no JSON
    learner._correct_quietly(chat, uid, 0)
    item = next(i for i in engine.display(chat)["items"] if i["id"] == uid)
    assert item["correction"] is None and "usable" in item["correction_error"]
    fake["fail_next"] = True  # the server answers 500
    app.w.chat = {"id": chat}
    app._run_command({"action": "correct", "mid": uid})
    assert _wait(lambda: "HTTPError" in (S.msg(uid)["meta"].get("correction_error") or ""))
    _answer(fake, FIX)
    app._run_command({"action": "correct", "mid": uid})
    assert _wait(lambda: S.msg(uid)["meta"].get("correction"))
    item = next(i for i in engine.display(chat)["items"] if i["id"] == uid)
    assert item["correction_error"] is None and item["correction"]["corrected"] == "Ich gehe nach Hause."
    app._run_command({"action": "correct", "mid": _user(nb, chat, "Aku cuma diam.")})
    assert "no German or English" in app.w.toast["text"]


def test_correction_never_lands_on_another_message(engine, nb, fake, learner):
    chat = _german_story(nb, engine)
    S = nb["STORE"]
    uid = _user(nb, chat, '"Ich bin gehen nach Hause."')

    def slow_ask(c, text, *a, **k):
        # while the check runs, the message is deleted and another one written
        engine.delete_msg(chat, uid)
        _user(nb, chat, "Aku pulang sekarang ya.")
        return dict(FIX)
    learner._ask_json = slow_ask
    assert learner.correct(chat, uid) is None
    assert not any((m["meta"] or {}).get("correction") for m in S.path(chat) if m["role"] == "user")


# ---------- 9. one card per word ----------

def test_vocab_add_knows_articles_and_umlauts(app, engine, nb):
    chat = _german_story(nb, engine)
    app.w.chat = {"id": chat}
    S = nb["STORE"]
    for term in ("der Tisch", "Tisch", "über", "Über", "  der   tisch "):
        app._run_command({"action": "vocab_add", "term": term})
    terms = [r["term"] for r in S.q("SELECT term FROM vocab WHERE term IN ('der Tisch', 'Tisch', 'über', 'Über')")]
    assert sorted(terms) == ["der Tisch", "über"]
    assert "already in the list" in app.w.toast["text"]
    assert app.learner._known("ÜBER") and app.learner._known("die Tisch") and not app.learner._known("Tische")


# ---------- 10, 12. every command the page waits on answers, with its request id ----------

def test_failures_of_learning_commands_answer_with_req(app, engine, nb, fake, monkeypatch):
    chat = _german_story(nb, engine)
    app.w.chat = {"id": chat}
    app._run_command({"action": "skills", "req": 41})
    assert _aux_for(app, "skills", 41)["chat_id"] is None and app._req is None
    fake["script"].append({"content": "not json"})
    app._run_command({"action": "help_write", "text": "aku telat", "req": 42})
    aux = _aux_for(app, "help_write", 42)
    assert aux["data"]["input"] == "aku telat" and aux["data"]["error"] and aux["chat_id"] == chat
    app._run_command({"action": "help_write", "req": 43})  # text missing: the call itself fails
    assert _aux_for(app, "help_write", 43)["data"]["error"].startswith("TypeError")
    fake["script"] += [{"content": "{}"}, {"content": "{}"}]
    app._run_command({"action": "switch_subject", "text": "Ich lerne jeden Abend.", "req": 44})
    assert _aux_for(app, "switch", 44)["data"] == {"error": "Couldn't switch the subject. Try again.",
                                                   "text": "Ich lerne jeden Abend."}
    fake["script"].append({"content": "nope"})
    app._run_command({"action": "challenge_check", "answer": "Bis morgen", "ref": "Bis morgen.", "lang": "de", "req": 45})
    aux = _aux_for(app, "challenge_result", 45)
    assert aux["data"]["ref"] == "Bis morgen." and aux["data"]["lang"] == "de" and aux["data"]["error"]

    def boom(cid, stop=None):
        raise RuntimeError("database is locked")
    monkeypatch.setattr(app.learner, "session", boom)
    app._run_command({"action": "session", "req": 46})
    assert "database is locked" in _aux_for(app, "session", 46)["data"]["error"]


def test_stt_errors_answer_with_purpose_ref_and_req(app, nb):
    app.w.chat = {"id": None}
    app._run_command({"action": "stt", "b64": "", "lang": "de", "purpose": "shadow", "ref": "line-3", "req": 51})
    aux = _aux_for(app, "stt", 51)
    assert aux["data"]["purpose"] == "shadow" and aux["data"]["ref"] == "line-3" and aux["data"]["error"]
    assert "text" not in aux["data"]


# ---------- 11. the API key stays out of logs, side_log and backups ----------

def test_api_key_is_taken_out_of_server_logs(nb, tmp_path):
    Sys, CFG, S = nb["Sys"], nb["CFG"], nb["STORE"]
    key = CFG.API_KEY
    cmd = f"/root/vllm-env/bin/vllm serve /m --api-key {key} --max-model-len 4096"
    assert key not in Sys.redact(cmd) and "--api-key [redacted]" in Sys.redact(cmd)
    old = "llama-server -m /m --api-key 0123456789abcdef0123456789abcdef -c 4096"  # an earlier run's key
    assert "0123456789abcdef" not in Sys.redact(old)
    log = tmp_path / "vllm.log"
    log.write_text(f"INFO non-default args: {{'api_key': ['{key}'], 'port': 8000}}\nERROR: boom {key}\n")
    assert key not in Sys.tail(log) and key not in Sys.log_errors(log)
    rid = S.side_log("server_log", {"phase": "ready", "cmd": old, "log": f"'api_key': ['{key}']"})
    nb["ChatApp"]._scrub_secrets()
    data = S.one("SELECT data FROM side_log WHERE id = ?", (rid,))["data"]
    assert key not in data and "0123456789abcdef" not in data and "[redacted]" in data
    assert Sys.redact(Sys.redact(old)) == Sys.redact(old)


# ---------- 13. safety nets ----------

def test_background_cards_have_a_daily_cap(engine, nb, fake, learner):
    chat = _german_story(nb, engine)
    S = nb["STORE"]
    saved = S.meta_get("learn_new_day")
    S.meta_set("learn_new_day", None)
    S.chat_settings(chat, learn_new_cap=2)
    try:
        words = [{"lemma": f"das Wort{i}", "en": f"word {i}", "id": f"kata {i}", "example": "x"} for i in range(5)]
        assert learner._add_words(S.chat(chat), words) == 2
        assert learner._add_words(S.chat(chat), [{"lemma": "der Baum", "en": "tree", "id": "pohon", "example": "x"}]) == 0
        assert S.meta_get("learn_new_day")["n"] == 2
        assert not S.one("SELECT id FROM vocab WHERE term = 'der Baum'")
        assert learner.new_cap({"settings": {}}) == learner.NEW_CAP == 20
    finally:
        S.meta_set("learn_new_day", saved)


def test_attachments_stop_reading_at_the_text_cap(nb, monkeypatch):
    F = nb["Files"]
    read = {"rows": 0, "pages": 0}

    def rows():
        for i in range(10_000_000):
            read["rows"] += 1
            yield (i, "a fairly long cell value " * 3, None)

    class Sheet:
        title = "Big"

        def iter_rows(self, values_only=True):
            return rows()

    class Page:
        def extract_text(self):
            read["pages"] += 1
            return "word " * 400

    xl = types.SimpleNamespace(load_workbook=lambda *a, **k: types.SimpleNamespace(worksheets=[Sheet()]))
    pdf = types.SimpleNamespace(PdfReader=lambda f: types.SimpleNamespace(pages=[Page() for _ in range(5000)]))
    fitz = types.SimpleNamespace(open=lambda **k: [])
    monkeypatch.setattr(F, "_mod", staticmethod(lambda module, package: {"openpyxl": xl, "pypdf": pdf, "fitz": fitz}[module]))
    blob = base64.b64encode(b"PK fake").decode()
    t0 = time.time()
    blocks, media, notes = F.process([{"name": "big.xlsx", "mime": "", "b64": blob},
                                      {"name": "long.pdf", "mime": "application/pdf", "b64": blob}])
    assert time.time() - t0 < 10 and not notes, notes
    assert read["rows"] < 5000 and read["pages"] < 200
    assert all(b.endswith("(cut)") for b in blocks) and len(blocks) == 2


def test_learning_caches_use_their_prefixes(engine, nb, fake, learner):
    chat = _german_story(nb, engine)
    S = nb["STORE"]
    before = {r["key"] for r in S.q("SELECT key FROM meta")}
    _answer(fake, {"chunks": [{"text": "Hallo", "role": "other", "gloss": "hello"}], "en": [], "id": []})
    learner.tr.word_order(chat, "Hallo zusammen, wie geht's?")
    _answer(fake, {"items": [{"en": "Hello", "id": "Halo"}]})
    learner.meanings(nb["PROMPT"].ctx(chat), ["Hallo zusammen!"])
    _answer(fake, {"rows": [{"sentence": f"S{i}", "en": "e", "id": "i"} for i in range(9)]})
    learner.switch_subject(chat, "Ich bin hier.")
    new = {r["key"] for r in S.q("SELECT key FROM meta")} - before
    assert new and all(k.startswith(("wo:", "mn:", "sw:")) for k in new), new
