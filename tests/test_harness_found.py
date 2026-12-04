"""The harness foundation (Phase 1): the gate pipeline (Gates.run and Gates.check, counts per gate and per kind, the
quality test's sink), the story's gates and its outcome per kind."""
import json

import pytest

from conftest import wait_idle
from test_game import GAME_KEYS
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
