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
