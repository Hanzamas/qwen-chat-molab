"""The harness foundation (Phase 1): the gate pipeline (Gates.run and Gates.check, counts per gate and per kind, the
quality test's sink), the story's gates and its outcome per kind; the trace (one row per model request, never its text),
the "Why?" view and the Debug tab's Trace."""
import json
import queue
import time

import pytest

from conftest import wait_idle
from test_boss_quality import _qt_chat
from test_game import GAME_KEYS
from test_game_widget import app, auxes, learner  # noqa: F401  (fixtures)
from test_gates import A0_GOOD, A0_MUCH, A0_WAY
from test_lang import _german_story


@pytest.fixture(autouse=True)
def _fresh(nb, fake):
    S = nb["STORE"]

    def clean():
        for k in GAME_KEYS:
            S.meta_set(k, None)
        S.x("DELETE FROM vocab")
    clean()
    yield
    fake["script"].clear()
    fake["match"].clear()
    fake["fail_next"] = False
    fake["game"] = False
    clean()


def _gates(nb):
    return dict((nb["STORE"].meta_get("learn_stats") or {}).get("gates") or {})


def _kinds(nb):
    return nb["GATES"].by_kind()


def _row(**kw):
    return {"runs": 0, "first_try": 0, "retries": 0, "fallbacks": 0, "failed": 0, **kw}


# ---------- A. Gates.run ----------

def test_run_passes_first_try(nb):
    G, Gate = nb["GATES"], nb["Gate"]
    seen = []
    out, rec = G.run("quiz", lambda why, n: seen.append((why, n)) or {"a": 1},
                     [Gate("quiz_shape", "quiz", lambda out, ctx: None if out.get("a") else "no a")])
    assert out == {"a": 1} and seen == [([], 1)]
    assert rec["ok"] and not rec["fallback"] and not rec["cancelled"]
    assert rec["tries"] == [{"try": 1, "gates": [], "reasons": [], "checked": ["quiz_shape"], "ok": True}]
    assert _gates(nb) == {} and _kinds(nb) == {"quiz": _row(runs=1, first_try=1)}


def test_run_tries_again_with_all_reasons_of_the_last_try(nb):
    G, Gate, Hit = nb["GATES"], nb["Gate"], nb["GateHit"]
    made = []

    def make(why, attempt):
        made.append((list(why), attempt))
        return {"n": attempt}
    gates = [Gate("quiz_drop", "quiz", lambda out, ctx: Hit(fail=False, n=2)),          # counted, never fails
             Gate("quiz_two", "quiz", lambda out, ctx: ["one", "two"] if out["n"] < 2 else None),
             Gate("quiz_late", "quiz", lambda out, ctx: "never reached" if out["n"] < 2 else None)]
    out, rec = G.run("quiz", make, gates, tries=3)
    assert out == {"n": 2} and made == [([], 1), (["one", "two"], 2)]
    assert [t["gates"] for t in rec["tries"]] == [["quiz_drop", "quiz_two"], ["quiz_drop"]]
    assert rec["tries"][0]["checked"] == ["quiz_drop", "quiz_two"]  # the first fail ends the try
    assert _gates(nb) == {"quiz_drop": 4, "quiz_two": 1} and _kinds(nb) == {"quiz": _row(runs=1, retries=1)}


def test_run_falls_back_after_the_last_try(nb):
    G, Gate = nb["GATES"], nb["Gate"]
    out, rec = G.run("quest", lambda why, n: {}, [Gate("quest_x", "quest", lambda out, ctx: True, counted=False)],
                     tries=2, fallback=lambda ctx: {"safe": True}, fallback_gate="quest_template")
    assert out == {"safe": True} and rec["fallback"] and len(rec["tries"]) == 2
    assert rec["tries"][-1]["gates"] == ["quest_x", "quest_template"]
    assert _gates(nb) == {"quest_template": 1} and _kinds(nb) == {"quest": _row(runs=1, fallbacks=1)}
    # a fallback with nothing to give: no output, a failed run, nothing counted for it
    out, rec = G.run("quest", lambda why, n: {}, [Gate("quest_x", "quest", lambda out, ctx: True)],
                     fallback=lambda ctx: None, fallback_gate="quest_template")
    assert out is None and not rec["fallback"]
    assert _gates(nb) == {"quest_template": 1, "quest_x": 1}
    assert _kinds(nb)["quest"] == _row(runs=2, fallbacks=1, failed=1)


def test_run_ends_with_the_friendly_error(nb):
    G, Gate, LearnError = nb["GATES"], nb["Gate"], nb["LearnError"]
    with pytest.raises(LearnError, match="could not be made"):
        G.run("boss", lambda why, n: {}, [Gate("boss_level", "boss", lambda out, ctx: ["too hard"])], tries=2,
              error=LearnError("The boss could not be made well."), fail_gate="boss_failed")
    assert _gates(nb) == {"boss_level": 2, "boss_failed": 1} and _kinds(nb) == {"boss": _row(runs=1, failed=1)}
    # no error and no fallback: no output
    out, rec = G.run("boss", lambda why, n: {}, [Gate("boss_parse", "boss", lambda out, ctx: True, counted=False)])
    assert out is None and not rec["ok"] and _kinds(nb)["boss"]["failed"] == 2


def test_run_cancelled_and_a_model_error(nb):
    G, Gate, Stop = nb["GATES"], nb["Gate"], nb["GateStop"]

    def make(why, n):
        raise Stop()
    out, rec = G.run("judge", make, [Gate("judge_no_quote", "judge", lambda out, ctx: True)])
    assert out is None and rec["cancelled"] and _gates(nb) == {} and _kinds(nb) == {}  # a cancel is no outcome

    def stop_in_check(out, ctx):  # the boss's blind solve is a model check that can be cancelled
        raise Stop()
    out, rec = G.run("boss", lambda why, n: {}, [Gate("boss_wrong_key", "boss", stop_in_check)])
    assert out is None and rec["cancelled"] and _kinds(nb) == {}

    def boom(why, n):
        raise RuntimeError("Server error: x")
    with pytest.raises(RuntimeError):
        G.run("judge", boom)
    assert _kinds(nb) == {"judge": _row(runs=1, failed=1)}


def test_gates_can_change_the_output_and_count_for_others(nb):
    G, Gate, Hit = nb["GATES"], nb["Gate"], nb["GateHit"]
    gates = [Gate("rarity_merge", "rarity", lambda out, ctx: Hit(fail=False, n=0, out=out * 2,
                                                                 counts={"rarity_list": 3}), counted=False),
             Gate("rarity_check", "rarity", lambda out, ctx: None if out == 4 else "wrong")]
    out, rec = G.run("rarity", lambda why, n: 2, gates)
    assert out == 4 and rec["tries"][0]["gates"] == ["rarity_list"] and _gates(nb) == {"rarity_list": 3}


def test_check_runs_every_gate_and_the_sink_keeps_counts_apart(nb):
    G, Gate = nb["GATES"], nb["Gate"]
    gates = [Gate("story_a", "story", lambda out, ctx: "a", counted=False), Gate("story_b", "story", lambda o, c: ["b"]),
             Gate("story_c", "story", lambda out, ctx: None)]
    out, step = G.check("story", "text", gates)
    assert out == "text" and step["gates"] == ["story_a", "story_b"] and step["reasons"] == ["a", "b"]
    assert step["checked"] == ["story_a", "story_b", "story_c"] and not step["ok"] and _gates(nb) == {"story_b": 1}
    with G.sink() as sink:
        G.check("story", "text", gates)
        G.tally("story", "first_try")
        G.count("story_x", 0)
    assert dict(sink) == {"story_b": 1} and sink.kinds == {"story": _row(runs=1, first_try=1)}
    assert _gates(nb) == {"story_b": 1} and _kinds(nb) == {}  # nothing of the sink reached the reader's line


# ---------- B. the story's gates and its outcome per kind ----------

def _send(engine, chat, fake, text, *replies):
    fake["script"].extend({"content": r} for r in replies)
    engine.send(chat, text)
    wait_idle(engine, 60)


def test_story_turns_are_counted_per_kind(engine, nb, fake):
    chat = _german_story(nb, engine, game=True)
    nb["STORE"].chat_settings(chat, learn_correct=False)
    _send(engine, chat, fake, "I nod.", A0_GOOD)
    assert _kinds(nb) == {"story": _row(runs=1, first_try=1)} and _gates(nb) == {}
    _send(engine, chat, fake, "I wait.", A0_MUCH)  # flagged and kept (the rewrite is off in the tests)
    assert _kinds(nb) == {"story": _row(runs=2, first_try=1, fallbacks=1)}
    assert _gates(nb) == {"story_too_much_german": 1}


def test_a_story_rewrite_is_the_retry_of_its_run(engine, nb, fake, monkeypatch):
    monkeypatch.setenv("QCHAT_LANG_REWRITE", "1")
    chat = _german_story(nb, engine, game=True)
    nb["STORE"].chat_settings(chat, learn_correct=False)
    _send(engine, chat, fake, "I wait.", A0_WAY, A0_GOOD)
    assert engine.display(chat)["items"][-1]["content"] == A0_GOOD
    assert _kinds(nb) == {"story": _row(runs=1, retries=1)} and _gates(nb) == {"story_too_much_german": 1}


def test_story_gates_leave_their_findings(nb):
    G, gates = nb["GATES"], nb["STORY_GATES"]
    ctx = {"expected": "en", "lv": None, "cards": {}}
    slop = ("The air was thick with tension — a testament to the night. It wasn't fear, it was resolve. Her voice was "
            "barely above a whisper — soft, low, careful — and the silence stretched. The tapestry of the city hummed.")
    _, step = G.check("story", slop, gates, ctx)
    assert ctx["much"] is None and ctx["way_over"] is False and ctx["dom"] == "en"
    assert ctx["slop"] == nb["SLOP"].tells(slop) and step["gates"] == ["story_slop"] and "em dashes ×3" in step["reasons"]
    assert step["reasons"] == [t.split(":")[0].strip() for t in ctx["slop"]]  # labels only, never the reply's words
    assert not any(w in json.dumps(step["reasons"]) for w in ("testament", "tapestry", "whisper"))
    assert _gates(nb) == {}
    # not English narration: no slop check
    ctx = {"expected": "id", "lv": None, "cards": {}}
    G.check("story", slop, gates, ctx)
    assert ctx["slop"] == [] and ctx["dom"] != "id"


# ---------- C. the trace ----------

def _trace(nb, where, args=()):
    nb["TRACE"].flush()
    return nb["TRACE"].rows(where, args)


def test_every_request_is_traced_without_its_text(engine, nb, fake):
    S, LLM = nb["STORE"], nb["LLM"]
    chat = engine.new_chat("chat", "Trace")
    _send(engine, chat, fake, "Zebramarker asks a question.", "Quokkamarker gives the answer.")
    reply = engine.display(chat)["items"][-1]
    rows = _trace(nb, "chat_id = ?", (chat,))
    main = [r for r in rows if r["kind"] == "chat"]
    assert len(main) == 1, rows
    r = main[0]
    assert r["mid"] == reply["id"] and r["turn"].startswith("t") and r["try"] == 1 and r["lane"] == LLM.STORY
    assert r["prompt_tokens"] > 0 and r["output_tokens"] > 0 and r["ms"] >= 0 and r["finish"] and not r["error"]
    raw = json.dumps(S.q("SELECT * FROM trace"), ensure_ascii=False)
    assert "Zebramarker" not in raw and "Quokkamarker" not in raw  # never a prompt, an output or a message


def test_untagged_requests_are_other_and_errors_are_short(nb, fake):
    L, LLM = nb["LLM_CLIENT"], nb["LLM"]
    fake["script"].append({"content": "Pelicanmarker says hi."})
    with L.trace() as fr:  # no fields: the request is still recorded, as kind "other"
        L.chat([{"role": "user", "content": "Walrusmarker"}], max_tokens=20)
    [r] = _trace(nb, "rid = ?", (fr.rids[0],))
    assert r["kind"] == "other" and r["turn"] is None and r["mid"] is None and r["chat_id"] is None
    assert r["output_tokens"] > 0 and not r["error"] and not r["test"]
    raw = json.dumps(nb["STORE"].q("SELECT * FROM trace"), ensure_ascii=False)
    assert "Walrusmarker" not in raw and "Pelicanmarker" not in raw
    # an error: kept short, the key and the tokens taken out
    short = LLM._short_error(RuntimeError("401 for Bearer sk-abcdef123456 with hf_abcdefghijklmnop " + "x" * 400))
    assert "sk-abcdef" not in short and "hf_abcdefghijk" not in short and len(short) <= 200
    fake["fail_next"] = True
    with L.trace(kind="quest", chat_id=7) as fr, pytest.raises(Exception):
        L.chat([{"role": "user", "content": "x"}], max_tokens=5, timeout=5)
    fake["fail_next"] = False
    rows = _trace(nb, "rid IN (%s)" % ", ".join("?" * len(fr.rids)), tuple(fr.rids))
    assert rows and rows[-1]["kind"] == "quest" and rows[-1]["chat_id"] == 7 and rows[-1]["error"]


def test_the_trace_keeps_the_last_turns(nb, tmp_path):
    T = nb["TraceLog"](nb["Store"](str(tmp_path / "trace.db")))
    T.KEEP_TURNS, T.PRUNE_EVERY = 3, 1
    for i in range(6):
        T.add({"at": 1000 + i, "kind": "story", "turn": f"t{i}"})
        T.add({"at": 1000.5 + i, "kind": "other"})
    T.flush()
    rows = T.rows()
    assert sorted({r["turn"] for r in rows if r["turn"]}) == ["t3", "t4", "t5"]
    assert [r["at"] for r in rows if not r["turn"]] == [1003.5, 1004.5, 1005.5]  # the side requests since then stay
    T.KEEP_ROWS = 2
    T.add({"at": 2000, "kind": "other"})
    T.flush()
    assert [r["at"] for r in T.rows()] == [1005.5, 2000]


def test_the_trace_writer_never_blocks_and_skips_a_bad_write(nb, tmp_path):
    S = nb["Store"](str(tmp_path / "writer.db"))
    Q = nb["StoreQueue"](S)
    done = []
    assert Q.put(lambda conn: 1 / 0) and Q.put(lambda conn: done.append(1))
    assert Q.flush(5) and done == [1]
    # a full queue drops the row at once: a request never waits for the trace
    Q2 = nb["StoreQueue"](S)
    Q2._ensure = lambda: None  # no writer: the queue fills up
    Q2.q = queue.Queue(maxsize=1)
    t0 = time.time()
    assert Q2.put(lambda conn: None) is True and Q2.put(lambda conn: None) is False
    assert Q2.dropped == 1 and time.time() - t0 < 0.5


def test_a_failing_trace_never_breaks_a_turn(engine, nb, fake, monkeypatch):
    T = nb["TRACE"]

    def boom(*a, **k):
        raise RuntimeError("disk full")
    for name in ("add", "annotate", "set_turn_mid"):
        monkeypatch.setattr(T, name, boom)
    chat = _german_story(nb, engine, game=True)
    nb["STORE"].chat_settings(chat, learn_correct=False)
    _send(engine, chat, fake, "I wait.", A0_MUCH)
    items = engine.display(chat)["items"]
    assert items[-1]["content"] == A0_MUCH and not items[-1].get("error")
    assert _kinds(nb) == {"story": _row(runs=1, fallbacks=1)} and _gates(nb) == {"story_too_much_german": 1}


def test_why_tells_what_the_checks_caught(app, engine, nb, fake, auxes):
    chat = _german_story(nb, engine, game=True)
    nb["STORE"].chat_settings(chat, learn_correct=False)
    app.w.chat = {"id": chat}
    _send(engine, chat, fake, "I wait.", A0_MUCH)
    mid = engine.display(chat)["items"][-1]["id"]
    app._run_command({"action": "trace_why", "mid": mid, "ids": [mid]})
    a = auxes[-1]
    assert a["kind"] == "trace_why" and a["chat_id"] == chat and a["data"]["mid"] == mid
    lines, reqs = a["data"]["lines"], a["data"]["requests"]
    assert lines[0].startswith("Written in ") and "1 model request" in lines[0]
    assert any(x.startswith("Checked: ") for x in lines) and nb["GATE_WHY"]["story_too_much_german"] in lines
    assert "It was kept with a warning, as nothing better came." in lines
    story = [r for r in reqs if r["kind"] == "story"]
    assert len(story) == 1 and story[0]["gates"] == ["story_too_much_german"] and story[0]["ok"] is False
    assert story[0]["fallback"] and "story_language" in story[0]["checked"] and story[0]["mid"] == mid
    # a reply without a record; a bad id answers with the error
    app._run_command({"action": "trace_why", "mid": 10 ** 9})
    assert auxes[-1]["data"]["lines"] == ["Nothing was recorded for this reply. Replies written before the trace began "
                                          "have no record."]
    app._run_command({"action": "trace_why", "mid": "x"})
    assert auxes[-1]["kind"] == "trace_why" and auxes[-1]["data"]["error"] and auxes[-1]["data"]["mid"] == "x"
    # a reply that passed: nothing caught
    _send(engine, chat, fake, "I nod.", A0_GOOD)
    mid = engine.display(chat)["items"][-1]["id"]
    app._run_command({"action": "trace_why", "mid": mid})
    assert "Nothing was caught." in auxes[-1]["data"]["lines"]


def test_why_tells_the_earlier_tries(engine, nb, fake, monkeypatch):
    monkeypatch.setenv("QCHAT_LANG_REWRITE", "1")
    chat = _german_story(nb, engine, game=True)
    nb["STORE"].chat_settings(chat, learn_correct=False)
    _send(engine, chat, fake, "I wait.", A0_WAY, A0_GOOD)
    mid = engine.display(chat)["items"][-1]["id"]
    rows = nb["TRACE"].why([mid])
    story = [r for r in rows if r["kind"] == "story"]
    assert [r["try"] for r in story] == [1, 2] and len({r["turn"] for r in story}) == 1
    assert story[0]["gates"] and story[0]["ok"] is False and story[1]["gates"] == [] and story[1]["ok"] is True
    lines = nb["trace_lines"](rows, [mid])
    assert "It took 2 tries." in lines and any(x.startswith("Try 1: ") for x in lines) and "Nothing was caught." in lines


def test_the_debug_tab_trace(app, engine, nb, fake, auxes):
    chat = _german_story(nb, engine, game=True)
    nb["STORE"].chat_settings(chat, learn_correct=False)
    app.w.chat = {"id": chat}
    _send(engine, chat, fake, "I wait.", A0_MUCH)
    mid = engine.display(chat)["items"][-1]["id"]
    app._run_command({"action": "trace", "req": 7})
    a = auxes[-1]
    assert a["kind"] == "trace" and a["req"] == 7 and a["chat_id"] == chat
    d = a["data"]
    assert d["kind"] is None and "story" in d["kinds"] and d["by_kind"] == {"story": _row(runs=1, fallbacks=1)}
    assert d["turns"][0]["mid"] == mid and d["turns"][0]["chat_id"] == chat
    assert [r["kind"] for r in d["turns"][0]["requests"]] == ["story"]
    s = d["summary"]["story"]
    assert s["requests"] >= 1 and s["runs"] >= 1 and s["fallbacks"] >= 1 and s["avg_ms"] is not None
    app._run_command({"action": "trace", "kind": "chat", "req": 8})
    d = auxes[-1]["data"]
    assert d["kind"] == "chat" and all(r["kind"] == "chat" for g in d["turns"] for r in g["requests"])
    assert all(r["kind"] == "chat" for r in d["other"])
    app._run_command({"action": "trace", "turns": "x", "req": 9})  # a bad field answers with the error
    assert auxes[-1]["kind"] == "trace" and auxes[-1]["req"] == 9 and auxes[-1]["data"]["error"]


def test_quality_test_requests_are_marked_as_test(engine, nb, fake, learner):
    chat = _qt_chat(nb, engine, learner)
    fake["game"] = True
    t0 = time.time()
    learner.quality_test(chat, n=1, langs=["de"])
    rows = _trace(nb, "at >= ? AND chat_id = ?", (t0, chat))
    made = [r for r in rows if r["kind"] in ("boss", "quest")]
    assert {r["kind"] for r in made} == {"boss", "quest"}
    assert all(r["test"] and r["turn"] is None and r["mid"] is None for r in rows), rows
    assert all(r["tpl"] for r in made)


# ---------- D. the learning signals ----------

@pytest.fixture()
def sigs(nb):
    """The signals recorded during the test: sigs(kind=None) -> [(kind, item, value, lang, chat_id)]."""
    SG = nb["SIGNALS"]
    SG.flush()
    start = (nb["STORE"].one("SELECT MAX(id) AS m FROM signals") or {}).get("m") or 0

    def got(kind=None):
        SG.flush()
        rows = SG.rows("id > ?" + (" AND kind = ?" if kind else ""), (start, kind) if kind else (start,))
        return [(r["kind"], r["item"], r["value"], r["lang"], r["chat_id"]) for r in rows]
    return got


def _msg(nb, chat, text):
    S = nb["STORE"]
    return S.add_message(chat, S.chat(chat)["head_id"], "user", text, meta={"typed": text})


def _quest(nb, learner, chat, **kw):
    """An active quest put in place (no model call)."""
    q = learner._quests(chat)
    quest = {"id": f"q{time.time_ns() % 10 ** 9}", "lang": "de", "kind": "story", "title": "Order a coffee",
             "goal": "Order a coffee in German.", "hint_chunks": ["de_kaffee_bitte", "de_bitte"], "check": "", "reward": "",
             "xp": 1.5, "created": time.time(), "turn": nb["STORE"].chat(chat)["head_id"], "done_at": None, **kw}
    q["active"].append(quest)
    learner._save_quests(chat, q)
    return quest


def test_signal_items_values_and_pruning(nb, tmp_path):
    SL = nb["SignalLog"]
    assert SL.item("w:DE:Haus") == "w:de:haus" and SL.item("p:en_because") == "p:en_because" and SL.item("") == ""
    for bad in ("w:de:ein Haus", "Ich habe einen Hund.", "w:de:123", "w:deu:haus", "x:1", "m:abc", "w:de:" + "a" * 41):
        assert SL.item(bad) is None, bad
    assert SL.words("de", "Ich habe einen Hund, einen Hund! 42") == ["w:de:ich", "w:de:habe", "w:de:einen", "w:de:hund"]
    assert SL.words("German", "Hallo") == []
    G = SL(nb["Store"](str(tmp_path / "signals.db")))
    G.KEEP, G.PRUNE_EVERY = 5, 1
    assert G.add("hover", "w:en:Inscrutable", 1, 3, "en") is True
    assert G.add("nonsense", "w:en:x") is False and G.add("hover", "a whole sentence of the reader") is False
    assert G.add("hover", "w:en:x", float("nan")) is False and G.add("hover", "w:en:x", "abc") is False
    assert G.add_many("card", [("w:de:hund", 2), ("v:7", 0), ("not an item", 1)], 1, None, "de") == 2
    G.flush()
    assert [(r["kind"], r["item"], r["value"], r["chat_id"], r["lang"]) for r in G.rows()] == [
        ("hover", "w:en:inscrutable", 1.0, 3, "en"), ("card", "w:de:hund", 2.0, None, "de"), ("card", "v:7", 0.0, None, "de")]
    for i in range(8):
        G.add("listen", f"w:de:wort{i}")
    G.flush()
    assert [r["item"] for r in G.rows()] == [f"w:de:wort{i}" for i in range(3, 8)]  # the last KEEP rows stay
    lines = [json.loads(x) for x in G.dump().splitlines()]
    assert len(lines) == 5 and set(lines[0]) == {"at", "chat_id", "lang", "kind", "item", "value"}
    assert G.counts() == {"total": 5, "kinds": {"listen": 5}}


def test_the_page_batch_is_checked_and_capped(app, engine, nb, auxes, sigs):
    chat = engine.new_chat("chat", "Signals")
    app.w.chat = {"id": chat}
    batch = [{"kind": "hover", "lang": "en", "item": "w:en:Inscrutable", "value": 1, "at": time.time() - 5, "chat": 5},
             {"kind": "listen", "lang": "de", "item": "w:de:hallo"},
             {"kind": "shadow", "lang": "de", "item": "", "value": 7},
             {"kind": "quest_done", "lang": "de", "item": "c:de_bitte"},  # not the page's to send
             {"kind": "hover", "lang": "en", "item": "I would like a whole sentence please"},
             {"kind": "relisten", "lang": "de", "item": "w:de:hallo", "value": "loud"}, "hover", None]
    app._run_command({"action": "signals", "batch": batch, "req": 3})
    a = auxes[-1]
    assert a["kind"] == "signals" and a["req"] == 3 and a["data"] == {"stored": 3}
    assert sigs() == [("hover", "w:en:inscrutable", 1.0, "en", 5), ("listen", "w:de:hallo", 1.0, "de", chat),
                      ("shadow", "", 1.0, "de", chat)]
    # at most 200 a batch; a batch that is no list answers with the error
    app._run_command({"action": "signals", "batch": [{"kind": "listen", "lang": "de", "item": f"w:de:w{i}"}
                                                      for i in range(250)]})
    assert auxes[-1]["data"] == {"stored": 200} and len(sigs("listen")) == 201
    app._run_command({"action": "signals", "batch": "hover", "req": 4})
    assert auxes[-1]["kind"] == "signals" and auxes[-1]["req"] == 4 and "batch" in auxes[-1]["data"]["error"]
    # Copy signals: every row kept, as JSON lines; the Debug tab's counts
    app._run_command({"action": "signals_dump", "req": 5})
    d = auxes[-1]["data"]
    rows = [json.loads(x) for x in d["text"].splitlines()]
    assert auxes[-1]["kind"] == "signals_dump" and auxes[-1]["req"] == 5 and d["n"] == len(rows)
    assert any(r == {**r, "kind": "hover", "item": "w:en:inscrutable", "chat_id": 5, "lang": "en"} for r in rows)
    app._run_command({"action": "trace", "req": 6})
    s = auxes[-1]["data"]["signals"]
    assert s["kinds"]["listen"] >= 201 and s["total"] >= 203
    # a store that cannot be read: answered with the error, no crash
    G = nb["SIGNALS"]
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(G, "dump", lambda: 1 / 0)
        app._run_command({"action": "signals_dump", "req": 7})
    a = auxes[-1]
    assert a["kind"] == "signals_dump" and a["req"] == 7 and "ZeroDivisionError" in a["data"]["error"]


def test_quest_signals(engine, nb, learner, sigs):
    chat = _german_story(nb, engine, game=True)
    q = _quest(nb, learner, chat)
    learner.quest_skip(chat, q["id"])
    assert sigs() == [("quest_skip", "c:de_kaffee_bitte", 1.0, "de", chat), ("quest_skip", "c:de_bitte", 1.0, "de", chat)]
    q = _quest(nb, learner, chat, hint_chunks=[])
    _msg(nb, chat, "Aku duduk.")
    _msg(nb, chat, "Aku pesan kopi.")
    learner.quest_skip(chat, q["id"])  # two of the reader's turns with it: given up
    assert sigs("quest_giveup") == [("quest_giveup", "", 1.0, "de", chat)]
    q = _quest(nb, learner, chat, lang="en", kind="builder", pattern="en_because", hint_chunks=[])
    learner.quest_bad(chat, q["id"])
    assert sigs("quest_bad") == [("quest_bad", "p:en_because", 1.0, "en", chat)]
    q = _quest(nb, learner, chat)
    assert learner._quest_done(chat, q["id"], "You ordered it!", _msg(nb, chat, '"Einen Kaffee, bitte!"'))
    assert sigs("quest_done") == [("quest_done", "c:de_kaffee_bitte", 1.0, "de", chat),
                                  ("quest_done", "c:de_bitte", 1.0, "de", chat)]
    # Too easy / Too hard: the reader's value before
    v = learner.reader("de")["value"]
    learner.reader_adjust("de", "harder", chat)
    v2 = learner.reader("de")["value"]
    learner.reader_adjust("de", "easier", chat)
    assert sigs("too_easy") == [("too_easy", "", v, "de", chat)] and sigs("too_hard") == [("too_hard", "", v2, "de", chat)]


def test_claim_rebuild_card_and_boss_signals(engine, nb, fake, learner, sigs):
    S = nb["STORE"]
    chat = _german_story(nb, engine, game=True)
    S.chat_settings(chat, learn_correct=False)
    q = _quest(nb, learner, chat, lang="en", kind="builder", pattern="en_because", hint_chunks=[],
               example="I stay home because it rains.")
    learner.quest_claim(chat, q["id"])  # no English sentence of the reader's yet: a no, without a model call
    assert sigs("claim") == [("claim", "p:en_because", 0.0, "en", chat)]
    _msg(nb, chat, "I stay at home because it rains.")
    fake["script"].append({"content": json.dumps({"used": True, "quote": "I stay at home because it rains."})})
    assert learner.quest_claim(chat, q["id"])["used"] is True
    assert sigs("claim")[-1] == ("claim", "p:en_because", 1.0, "en", chat)
    assert sigs("quest_done") == [("quest_done", "p:en_because", 1.0, "en", chat)]
    # Rebuild: right or wrong on the first check, with the sentence's patterns
    S.meta_set("learn_rebuild", {"open": {"r1": {"lang": "en", "chunks": ["because it rains.", "I stay home"],
                                                  "right": ["I stay home", "because it rains."],
                                                  "answer": "I stay home because it rains.", "checked": False,
                                                  "created": time.time()}}, "recent": []})
    learner.rebuild_check("r1", [1, 0], chat_id=chat)
    learner.rebuild_check("r1", [1, 0], chat_id=chat)  # the first check only
    rb = sigs("rebuild")
    assert ("rebuild", "p:en_because", 1.0, "en", chat) in rb and all(r[2] == 1.0 and r[1].startswith("p:") for r in rb)
    # the daily cards: a word card by its word, another card by its id; a review that does not count, nothing
    vid = S.x("INSERT INTO vocab (term, lang, due, created, kind) VALUES ('Hund', 'de', 0, 0, 'word')")
    mis = S.x("INSERT INTO vocab (term, lang, due, created, kind) VALUES ('Ich habe Hunger.', 'de', 0, 0, 'mistake')")
    engine.active_chat = chat
    engine.vocab_review(vid, 2)
    engine.vocab_review(mis, 0)
    engine.vocab_review(vid, 3)  # not due any more
    assert sigs("card") == [("card", "w:de:hund", 2.0, "de", chat), ("card", f"v:{mis}", 0.0, "de", chat)]
    # the boss: each answer right or wrong; the English reply's structure used or not
    two = [{"q": "A?", "options": ["a", "b"], "answer": 0}, {"q": "B?", "options": ["a", "b"], "answer": 1}]
    S.meta_set("learn_boss_open", {"b9": {"lang": "de", "chat_id": chat, "text": "Hallo.", "questions": two}})
    assert learner.boss_check("b9", [0, 0], chat_id=chat)["right"] == [True, False]
    assert sigs("boss_answer") == [("boss_answer", "b:b9", 1.0, "de", chat), ("boss_answer", "b:b9", 0.0, "de", chat)]
    S.meta_set("learn_boss_open", {"b10": {"lang": "en", "chat_id": chat, "text": "Hi.", "reply_pattern": "en_because",
                                           "questions": two[:1]}})
    learner.boss_check("b10", [1], chat_id=chat)
    assert sigs("boss_reply") == [("boss_reply", "p:en_because", 0.0, "en", chat)]  # no reply: not used


def test_correction_signals(engine, nb, fake, learner, sigs):
    chat = _german_story(nb, engine)
    text = 'I sit down. "Ich habe gestern in die Mensa gegessen." (Aku makan di Mensa kemarin.)'
    uid = _msg(nb, chat, text)
    fake["script"].append({"content": json.dumps({
        "corrected": 'I sit down. "Ich habe gestern in der Mensa gegessen." (Aku makan di Mensa kemarin.)',
        "natural": 'I sit down. "Gestern hab ich in der Mensa gegessen."', "natural_tr": "", "natural_id": "",
        "why": ["Where something happens takes 'der' here: 'in der Mensa'."]})})
    assert learner.correct(chat, uid)["ok"] is False
    rows = sigs("correction")
    assert ("correction", "", 0.0, "de", chat) in rows
    assert {i: v for _, i, v, lang, _ in rows if lang == "de" and i} == {
        "w:de:ich": 1, "w:de:habe": 1, "w:de:gestern": 1, "w:de:in": 1, "w:de:die": 0, "w:de:mensa": 1, "w:de:gegessen": 1}
    assert all(v == 1.0 for _, i, v, lang, _ in rows if lang == "en")  # only a German word changed
    assert not any("aku" in i or "kemarin" in i for _, i, *_ in rows)  # the translation is no word of the reader's
    raw = json.dumps(nb["STORE"].q("SELECT * FROM signals"))
    assert "Mensa gegessen" not in raw and "I sit down" not in raw  # words, never a sentence


def test_answer_time_is_a_signal(engine, nb, fake, sigs):
    chat = _german_story(nb, engine)
    nb["STORE"].chat_settings(chat, learn_correct=False)
    _send(engine, chat, fake, "I nod.", A0_GOOD)
    before = len(sigs("answer_ms"))
    time.sleep(0.3)
    _send(engine, chat, fake, "I wait.", A0_GOOD)
    uid = [it for it in engine.display(chat)["items"] if it["kind"] == "user"][-1]["id"]
    rows = sigs("answer_ms")
    assert len(rows) == before + 1 and rows[-1][:2] == ("answer_ms", f"m:{uid}") and rows[-1][2] >= 300
    assert rows[-1][4] == chat
    # a plain chat: no signal
    plain = engine.new_chat("chat", "Plain")
    _send(engine, plain, fake, "Hi.", "Hello.")
    _send(engine, plain, fake, "How are you?", "Fine.")
    assert len(sigs("answer_ms")) == before + 1
