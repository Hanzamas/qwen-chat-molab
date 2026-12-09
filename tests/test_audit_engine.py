"""Audit of the turn engine: side checks see the narration, edits keep effects, tool argument bounds, the context window
(note measured, max_tokens clamped, compaction failures, oversized messages), off-screen ticks, tool caps, group speaker,
AFK branch switch, time skip stop, vocabulary double review, empty replies."""
import json
import threading
import time

from conftest import wait_idle
from test_core import _story

STORY = ("Lena berjalan mendekat dengan langkah presisi, buku catatannya didekap di dada. Dia berhenti di depan mejamu "
         "dan menatapmu sebentar sebelum bicara.\n\n"
         "Lotte muncul tepat di belakangnya dengan thermos teh herbal di satu tangan. Dia tersenyum tipis dan meletakkan "
         "lembar kerjanya di meja, lalu menunggu siapa yang akan bicara lebih dulu di antara kalian bertiga. UNIQUEMARK")


def _bodies_with(fake, start, needle):
    return [b for b in fake["log"][start:] if needle in json.dumps(b, ensure_ascii=False)]


def _call(name, **args):
    return {"name": name, "arguments": json.dumps(args)}


# ---------- 1. the checks after a turn see the narration written with recording calls ----------

def test_side_checks_see_narration_written_with_recording_calls(engine, nb, fake, monkeypatch):
    monkeypatch.setenv("QCHAT_STATE_CHECK", "1")
    chat, _ = _story(nb, engine)
    S, P = nb["STORE"], nb["PROMPT"]
    S.chat_settings(chat, length="pendek")
    fake["script"] += [{"content": STORY, "tool_calls": [_call("world_advance", minutes=20)]}, {"content": "done"}]
    n = len(fake["log"])
    engine.send(chat, "Aku menunggu.")
    wait_idle(engine, 60)
    sc = _bodies_with(fake, n, "State checker")
    assert sc and "UNIQUEMARK" in json.dumps(sc[0]["messages"], ensure_ascii=False)
    mid = engine.display(chat)["items"][-1]["answer_id"]
    assert json.loads(S.msg(mid)["tool_calls"])  # the common case: narration and its recording call in one message
    n2 = len(fake["log"])
    engine._fact_check(chat, mid, True)
    fc = _bodies_with(fake, n2, "List the specific factual claims")
    assert fc and "UNIQUEMARK" in json.dumps(fc[0]["messages"], ensure_ascii=False)
    n3 = len(fake["log"])
    fake["script"] += [{"content": json.dumps({"issues": []})}]
    engine._continuity_check(chat, mid, True)
    cc = _bodies_with(fake, n3, "Check the continuity")
    assert cc and "UNIQUEMARK" in json.dumps(cc[0]["messages"], ensure_ascii=False)
    # the side prompt keeps the text, never the unanswered call
    msgs = P.side(chat, "TASK", path=S.path(chat, head=mid))
    assert msgs[-2]["role"] == "assistant" and "UNIQUEMARK" in msgs[-2]["content"] and "tool_calls" not in msgs[-2]


def test_trailing_tool_call_never_reaches_the_server(engine, nb):
    chat = engine.new_chat("chat", "crash mid-turn")
    S, P = nb["STORE"], nb["PROMPT"]
    u = S.add_message(chat, None, "user", "Halo")
    calls = [{"id": "c1", "type": "function", "function": {"name": "memory_search", "arguments": "{}"}}]
    only_call = S.add_message(chat, u, "assistant", "", "", calls)
    msgs, _ = P.build(chat, S.path(chat, head=only_call))
    assert msgs[-1]["role"] == "user"  # a call-only message without results is dropped
    with_text = S.add_message(chat, u, "assistant", "Sebentar, aku cek dulu.", "", calls)
    msgs, _ = P.build(chat, S.path(chat, head=with_text))
    assert msgs[-1]["role"] == "assistant" and "tool_calls" not in msgs[-1]
    assert not any(m.get("tool_calls") for m in msgs)


# ---------- 2. editing a reply keeps what it recorded ----------

def test_editing_a_reply_keeps_its_effects(engine, nb, fake):
    chat, _ = _story(nb, engine)
    S, W = nb["STORE"], nb["WORLD"]
    S.chat_settings(chat, length="pendek")
    fake["script"] += [{"content": STORY, "tool_calls": [_call("world_advance", minutes=40),
                                                         _call("status_update", subject="player", changes={"location": "Dapur"})]}]
    engine.send(chat, "Aku ke dapur.")
    wait_idle(engine, 60)
    assert engine.panels(chat)["time"].endswith("21:40")
    mid = engine.display(chat)["items"][-1]["answer_id"]
    nid = engine.edit(chat, mid, "Lena berjalan ke dapur bersamamu.")
    assert nid and S.chat(chat)["head_id"] == nid
    assert engine.panels(chat)["time"].endswith("21:40")
    st = W.state(chat, S.path_ids(chat))
    assert st["status"]["player"]["location"] == "Dapur"


# ---------- 3. tool argument bounds ----------

def test_world_advance_and_numeric_arguments_are_bounded(engine, nb, fake):
    chat, _ = _story(nb, engine)
    S, T = nb["STORE"], nb["TOOLS"]
    head = S.chat(chat)["head_id"]
    t0 = engine.panels(chat)["time"]
    for bad in ('{"minutes": -600}', '{"minutes": 0}', '{"minutes": NaN}', '{"minutes": 1e999}', '{"minutes": "inf"}',
                '{"minutes": "banyak"}'):
        res, failed, _ = T.call(chat, head, "world_advance", bad)
        assert failed and "error" in json.loads(res), bad
    assert engine.panels(chat)["time"] == t0  # nothing moved, never backwards
    res, failed, _ = T.call(chat, head, "world_advance", json.dumps({"minutes": 5_000_000_000}))
    assert not failed and json.loads(res)["minutes"] == T.MAX_ADVANCE and json.loads(res)["note"]
    assert "2027" in engine.panels(chat)["time"]  # one year, not an overflow
    for name, args in (("roll", '{"event": "x", "odds": NaN}'), ("roll", '{"event": "x", "odds": "nan"}'),
                       ("relationship", '{"a": "Lotte", "b": "player", "delta": "inf", "reason": "x"}'),
                       ("status_update", '{"subject": "player", "changes": {"lapar": "nan"}}'),
                       ("memory_save", '{"text": "x", "importance": Infinity}')):
        res, failed, _ = T.call(chat, head, name, args)
        assert failed and "error" in json.loads(res), (name, args)
    res, failed, _ = T.call(chat, head, "relationship", json.dumps({"a": "Lotte", "b": "player", "delta": 500, "reason": "x"}))
    assert not failed and json.loads(res)["score"] <= 20
    res, failed, _ = T.call(chat, head, "roll", json.dumps({"event": "y", "odds": 7}))
    assert not failed and json.loads(res)["odds"] <= 1
    res, failed, _ = T.call(chat, head, "roll", json.dumps({"event": "z", "odds": None}))  # optional null: the default
    assert not failed and json.loads(res)["odds"] > 0


def test_huge_world_advance_does_not_brick_the_chat(engine, nb, fake):
    chat, _ = _story(nb, engine)
    nb["STORE"].chat_settings(chat, length="pendek")
    fake["script"] += [{"content": STORY, "tool_calls": [_call("world_advance", minutes=5_000_000_000)]}]
    engine.send(chat, "Aku tidur.")
    wait_idle(engine, 60)
    fake["script"] += [{"content": STORY}]
    engine.send(chat, "Aku bangun.")
    wait_idle(engine, 60)
    assert not engine.display(chat)["items"][-1].get("error")
    assert engine.panels(chat)["time"]


def test_time_skip_longer_than_a_year_is_refused(engine, nb):
    chat, _ = _story(nb, engine)
    n = len(nb["STORE"].path(chat))
    engine.time_skip(chat, "5000 tahun")
    wait_idle(engine)
    assert len(nb["STORE"].path(chat)) == n
    assert any("at most" in t["text"] for t in engine.events.of("toast"))


# ---------- 4, 5, 13. the context window ----------

def _small_window(nb, fake, monkeypatch, size):
    monkeypatch.setitem(fake, "max_len", size)
    monkeypatch.setitem(fake, "enforce_len", True)
    nb["LLM_CLIENT"]._ctx_cache = {}


def test_large_note_is_measured_and_max_tokens_fits_the_window(engine, nb, fake, monkeypatch):
    chat, _ = _story(nb, engine)
    S, L, P = nb["STORE"], nb["LLM_CLIENT"], nb["PROMPT"]
    S.chat_settings(chat, length="pendek")
    engine.send(chat, "Halo Lotte.")
    wait_idle(engine, 60)
    c = P.ctx(chat)
    want = engine._default_max_tokens(c)
    base = engine.compactor.measure(chat, nb["TOOLS"].specs(c)) + 300  # the history and the next message, no big note
    window = int((base + want) / 0.85)  # without the note the trigger stays quiet and the full reply fits
    note_tokens = int(0.3 * (base + want))  # with it, prompt + reply no longer fit: compact and clamp
    S.chat_settings(chat, note=("Catatan penting untuk adegan ini. " * (note_tokens * 3 // 34 + 1)))
    compacted, seen = [], []
    real = engine.compactor.maybe

    def spy(*a, **kw):
        seen.append(kw.get("measured"))
        return real(*a, **kw)
    monkeypatch.setattr(engine.compactor, "maybe", spy)
    monkeypatch.setattr(engine.compactor, "_compact", lambda *a, **k: compacted.append(1) or 0)  # the trigger is tested
    try:
        _small_window(nb, fake, monkeypatch, window)
        fake["script"] += [{"content": STORY}]
        n = len(fake["log"])
        engine.send(chat, "Aku menunggu.")
        wait_idle(engine, 60)
        bot = engine.display(chat)["items"][-1]
        assert not bot.get("error"), bot.get("error")
        req = fake["log"][n]
        prompt = len(json.dumps(req["messages"], ensure_ascii=False)) // 3
        assert "Catatan penting" in json.dumps(req["messages"], ensure_ascii=False)
        assert prompt + req["max_tokens"] <= window and not fake.get("rejected")
        assert req["max_tokens"] < want  # cut to the room that is left
        # the trigger measured the request as sent (note included), and the note made it fire
        assert seen and seen[0] == L.tokenize(req["messages"]) and compacted
        assert base + want <= 0.95 * window < seen[0] + want
    finally:
        L._ctx_cache = {}


def test_compaction_failure_in_a_turn_backs_off_and_the_turn_goes_on(engine, nb, fake, monkeypatch):
    chat, _ = _story(nb, engine)
    S, L = nb["STORE"], nb["LLM_CLIENT"]
    S.chat_settings(chat, length="pendek")
    calls = []

    def boom(*a, **kw):
        calls.append(1)
        raise RuntimeError("Summary of messages 3–9 is empty")
    monkeypatch.setattr(engine.compactor, "maybe", boom)
    monkeypatch.setattr(L, "max_context", lambda: 100_000)
    monkeypatch.setattr(L, "tokenize", lambda *a, **k: 85_000)  # past the 80% threshold, but a reply still fits
    fake["script"] += [{"content": STORY}]
    n = len(fake["log"])
    engine.send(chat, "Aku menunggu.")
    wait_idle(engine, 60)
    bot = engine.display(chat)["items"][-1]
    assert not bot.get("error") and "UNIQUEMARK" in bot["content"]
    assert calls == [1] and S.side_logs(chat, "compaction_error")
    assert any("Compaction failed" in t["text"] for t in engine.events.of("toast"))
    assert fake["log"][n]["max_tokens"] <= 100_000 - 85_000
    fake["script"] += [{"content": STORY}]
    engine.send(chat, "Lagi.")
    wait_idle(engine, 60)
    assert calls == [1]  # backed off: the failing compaction is not retried on every turn
    assert not engine.display(chat)["items"][-1].get("error")
    # when even the reply's minimum no longer fits, the turn ends with a clear error instead of a server 400
    monkeypatch.setattr(L, "tokenize", lambda *a, **k: 99_500)
    n = len(fake["log"])
    engine.send(chat, "Dan sekarang?")
    wait_idle(engine, 60)
    err = engine.display(chat)["items"][-1].get("error") or ""
    assert "does not fit" in err and "Compaction failed" in err and len(fake["log"]) == n


def test_oversized_message_gets_a_clear_error(engine, nb, fake, monkeypatch):
    chat, _ = _story(nb, engine)
    L = nb["LLM_CLIENT"]
    try:
        _small_window(nb, fake, monkeypatch, 8_000)
        n = len(fake["log"])
        engine.send(chat, "Ini teks yang sangat panjang sekali. " * 1200)  # ≈15k tokens in one message
        wait_idle(engine, 60)
        err = engine.display(chat)["items"][-1].get("error") or ""
        assert "does not fit" in err and "last message alone" in err, err
        assert not fake.get("rejected") and not [b for b in fake["log"][n:] if "Ini teks yang sangat" in json.dumps(b)]
    finally:
        L._ctx_cache = {}


# ---------- 6. an off-screen tick cut short counts once ----------

class _StopAfterFirstCall:
    def __init__(self, real, ev):
        self.real, self.ev = real, ev

    def __getattr__(self, k):
        return getattr(self.real, k)

    def call(self, *a, **kw):
        out = self.real.call(*a, **kw)
        self.ev.set()  # a message arrives right after the first off-screen call ran
        return out


def test_cancelled_offscreen_tick_is_not_run_twice(engine, nb, fake):
    chat, _ = _story(nb, engine)
    S = nb["STORE"]
    S.chat_settings(chat, offscreen_sync="2026-12-19 15:00")  # world time is 21:00: 6 h due
    fake["script"] += [{"tool_calls": [_call("world_event", text="Frau Brunner pulang membawa belanjaan.", known_to=["player"]),
                                       _call("world_event", text="Frau Brunner menelepon adiknya.", known_to=["player"])]}]
    ev = threading.Event()
    real = engine.tools
    engine.tools = _StopAfterFirstCall(real, ev)
    try:
        engine._offscreen(chat, stop=ev)
    finally:
        engine.tools = real
    assert S.chat(chat)["settings"].get("offscreen_sync") == "2026-12-19 21:00"
    rows = S.q("SELECT text FROM world_events WHERE chat_id = ? AND text LIKE 'Frau Brunner%'", (chat,))
    assert len(rows) == 1  # the second call waited for the stop
    engine._offscreen(chat, stop=threading.Event())
    assert len(S.q("SELECT id FROM world_events WHERE chat_id = ? AND text LIKE 'Frau Brunner%'", (chat,))) == 1


# ---------- 7. many recording calls with a finished narration ----------

def test_many_recording_calls_keep_the_narration(engine, nb, fake):
    chat, _ = _story(nb, engine)
    S = nb["STORE"]
    S.chat_settings(chat, length="pendek")
    events = [_call("world_event", text=f"Kejadian kecil nomor {i} di Kiez.", known_to=["player"]) for i in range(14)]
    fake["script"] += [{"content": STORY, "tool_calls": events}]
    n = len(fake["log"])
    engine.send(chat, "Aku melihat sekeliling.")
    wait_idle(engine, 60)
    bot = engine.display(chat)["items"][-1]
    assert "UNIQUEMARK" in bot["content"] and not bot.get("error")
    assert not S.side_logs(chat, "garbled") and len(fake["log"]) == n + 1  # no rollback, no second try
    tools = [m for m in S.path(chat) if m["role"] == "tool"][-14:]
    assert sum(1 for m in tools if not m["meta"].get("error")) == engine.MAX_CALLS_ROUND
    assert all("too many tool calls" in m["content"] for m in tools[engine.MAX_CALLS_ROUND:])
    assert len(S.q("SELECT id FROM world_events WHERE chat_id = ? AND text LIKE 'Kejadian kecil%'", (chat,))) == 10


# ---------- 8. the @Name of a group turn survives a retry and a rewrite ----------

def test_group_speaker_survives_rollback_and_rewrite(engine, nb, fake):
    C, S = nb["CARDS"], nb["STORE"]
    lotte = C.save(None, "character", {"name": "Lotte Braun"})
    otto = C.save(None, "character", {"name": "Otto Kranz"})
    gm = C.save(None, "gm", {"format": "prosa"})
    chat = engine.start_story({"character": [lotte, otto], "gm": gm})
    S.chat_settings(chat, length="pendek")
    fake["script"] += [{"content": "Otto " * 60}, {"content": STORY}]  # runaway, then the calmer retry
    n = len(fake["log"])
    engine.send(chat, "@Otto kamu dari mana?")
    wait_idle(engine, 60)
    focus = "Who reacts/speaks this turn: Otto"
    sent = [json.dumps(b["messages"], ensure_ascii=False) for b in fake["log"][n:]]
    assert len(sent) == 2 and all(focus in s for s in sent)
    assert not S.chat(chat)["settings"].get("speaker")
    mid = engine.display(chat)["items"][-1]["answer_id"]
    assert S.msg(mid)["meta"].get("focus") == "Otto"
    fake["script"] += [{"content": STORY}]
    n = len(fake["log"])
    engine._rewrite(chat, mid, "Fix this.")
    assert focus in json.dumps(fake["log"][n]["messages"], ensure_ascii=False)


# ---------- 9. the idle AFK tick follows a branch switch ----------

def test_idle_afk_tick_skips_when_the_branch_changed(engine, nb, fake, monkeypatch):
    chat, _ = _story(nb, engine)
    S = nb["STORE"]
    S.chat_settings(chat, length="pendek")
    fake["script"] += [{"content": STORY}]
    engine.send(chat, "Aku duduk.")
    wait_idle(engine, 60)
    other = S.path_ids(chat)[0]  # the opening: another branch point
    engine.fact_jobs.clear()
    engine.continuity_jobs.clear()
    engine.active_chat = chat
    engine.last_used[chat] = int(nb["LLM_CLIENT"].max_context() * 0.8)  # idle compaction runs first (it can take minutes)
    engine.last_activity = time.time() - 3 * 3600
    S.chat_settings(chat, world_sync=time.time() - 3 * 3600)
    # the player switches to another branch while the idle compaction runs
    monkeypatch.setattr(engine.compactor, "maybe", lambda *a, **k: S.set_head(chat, other) or 100)
    engine._idle_once()
    afk = S.q("SELECT message_id FROM status_events WHERE chat_id = ? AND reason = 'AFK'", (chat,))
    assert not afk and engine.bg_busy is False
    # on the next tick (same branch throughout) the AFK span is taken on the branch now shown
    engine._idle_once()
    afk = S.q("SELECT message_id FROM status_events WHERE chat_id = ? AND reason = 'AFK'", (chat,))
    assert [r["message_id"] for r in afk] == [other]


# ---------- 10. Stop during a time skip's world tick ----------

def test_stopped_time_skip_adds_no_empty_reply(engine, nb, monkeypatch):
    chat, _ = _story(nb, engine)
    S = nb["STORE"]
    monkeypatch.setattr(engine, "_tick", lambda *a, **k: engine.stop.set() or 0)
    engine.time_skip(chat, "2 jam")
    wait_idle(engine, 60)
    last = S.path(chat)[-1]
    assert last["role"] == "user" and last["meta"].get("time_skip") == "2 jam"


# ---------- 11. a double click on a review counts once ----------

def test_vocab_review_counts_a_double_click_once(engine, nb):
    S = nb["STORE"]
    term = f"Doppelklick-{time.time()}"
    assert engine.vocab_add(term, "double click")
    vid = S.one("SELECT id FROM vocab WHERE term = ?", (term,))["id"]
    assert engine.vocab_review(vid, 2) is True
    assert engine.vocab_review(vid, 2) is False
    v = S.one("SELECT * FROM vocab WHERE id = ?", (vid,))
    assert v["reps"] == 1 and v["interval"] == 1.0


# ---------- 12. an empty reply is written again, thinking still on, with more room ----------

def test_thinking_only_reply_is_retried_with_thinking_on(engine, nb, fake):
    chat, _ = _story(nb, engine)
    S = nb["STORE"]
    S.chat_settings(chat, length="pendek")
    fake["script"] += [{"reasoning": "Aku berpikir panjang sekali tentang adegan ini.", "content": "", "finish": "length"},
                       {"content": STORY}]
    n = len(fake["log"])
    engine.send(chat, "Aku menunggu.")
    wait_idle(engine, 60)
    bot = engine.display(chat)["items"][-1]
    assert "UNIQUEMARK" in bot["content"] and not bot.get("error")
    assert fake["log"][n]["chat_template_kwargs"].get("enable_thinking") is not False
    assert fake["log"][n + 1]["chat_template_kwargs"] == fake["log"][n]["chat_template_kwargs"]
    assert fake["log"][n + 1]["max_tokens"] > fake["log"][n]["max_tokens"]
    assert S.side_logs(chat, "empty_reply")


def test_empty_reply_after_tools_is_retried_then_reported(engine, nb, fake):
    chat, _ = _story(nb, engine)
    S = nb["STORE"]
    S.chat_settings(chat, length="pendek")
    fake["script"] += [{"tool_calls": [_call("roll", event="x", odds=0.5)]}, {"content": ""}, {"content": STORY}]
    engine.send(chat, "Aku mencoba.")
    wait_idle(engine, 60)
    bot = engine.display(chat)["items"][-1]
    assert "UNIQUEMARK" in bot["content"] and not bot.get("error")
    fake["script"] += [{"content": "", "finish": "length"}, {"content": ""}]
    engine.send(chat, "Lagi.")
    wait_idle(engine, 60)
    assert "empty reply twice" in (engine.display(chat)["items"][-1].get("error") or "")
