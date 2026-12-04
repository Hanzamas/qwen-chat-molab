"""Phase 3 of the learning harness: the prompt versions and their bandit (picks by first-try pass rate with a floor,
per model preset, an off setting, versions in the trace) and the tuned thresholds (a step at a time inside limits,
logged, reset)."""
import json
import random

import pytest

from test_game import BOSS, GAME_KEYS, _reply, boss_rules
from test_game_widget import learner  # noqa: F401  (fixtures)
from test_harness_reader import LINES
from test_lang import _german_story

KEYS = GAME_KEYS + ("learn_quality_test", "learn_bandit", "learn_tuning", "learn_goals")
CAFE = "Frau Weber stands at the café counter and orders a coffee. The barista looks at you."


@pytest.fixture(autouse=True)
def _fresh(nb, fake):
    S = nb["STORE"]

    def clean():
        for k in KEYS:
            S.meta_set(k, None)
        S.x("DELETE FROM vocab")
    clean()
    yield
    fake["script"].clear()
    fake["match"].clear()
    fake["game"] = False
    clean()


def _chat(nb, engine, learner):
    chat = _german_story(nb, engine, game=True)
    nb["STORE"].chat_settings(chat, learn_correct=False)
    learner.reader_set("de", 12)  # A1: the German boss is at A2, the story's German sized for A1
    _reply(nb, chat, CAFE)
    return chat


# ---------- the prompt versions ----------

def test_bandit_picks_by_first_try_pass_rate_with_a_floor(nb, monkeypatch):
    B = nb["BANDIT"]
    monkeypatch.setattr(B, "rng", random.Random(7))
    monkeypatch.delenv("QCHAT_PROMPT_VERSION", raising=False)
    for _ in range(40):
        B.record("boss", "v1", False)
        B.record("boss", "v2", True)
    picks = [B.pick("boss") for _ in range(3000)]
    share = picks.count("v1") / len(picks)
    assert 0.07 <= share <= 0.13  # the worse version still gets its floor of about 10%
    # no counts: both about half
    picks = [B.pick("quest") for _ in range(2000)]
    assert 0.4 <= picks.count("v2") / len(picks) <= 0.6
    view = B.view()
    assert view["on"] is True and view["lines"] == ["Boss prompt v2 passes first time 100% (40 runs), v1 0% (40 runs)"]
    # a pin (the bench) and the environment win; an unknown kind is v1
    with B.pin("v1"):
        assert {B.pick("boss") for _ in range(50)} == {"v1"}
    monkeypatch.setenv("QCHAT_PROMPT_VERSION", "v2")
    assert {B.pick("correction") for _ in range(50)} == {"v2"}
    monkeypatch.delenv("QCHAT_PROMPT_VERSION")
    assert B.pick("story") == "v1"


def test_bandit_counts_belong_to_the_model_preset(nb, monkeypatch):
    B, S = nb["BANDIT"], nb["STORE"]
    B.record("correction", "v2", True)
    assert B.stats()["correction"]["v2"] == {"n": 1, "ok": 1} and S.meta_get("learn_bandit")["preset"] == "external"
    monkeypatch.setitem(nb["SERVERS"].state, "preset", "qwen-other")
    assert B.stats() == {} and B.view()["lines"] == []          # another model: the old counts do not count
    B.record("correction", "v1", False)
    d = S.meta_get("learn_bandit")
    assert d["preset"] == "qwen-other" and d["stats"] == {"correction": {"v1": {"n": 1, "ok": 0}}}


def test_bandit_off_setting_is_v1_only(nb, monkeypatch):
    B = nb["BANDIT"]
    monkeypatch.delenv("QCHAT_PROMPT_VERSION", raising=False)
    for _ in range(30):
        B.record("quest", "v2", True)
    B.set_on(False)
    assert {B.pick("quest") for _ in range(200)} == {"v1"} and B.view()["on"] is False
    B.set_on(True)
    assert "v2" in {B.pick("quest") for _ in range(200)}


def test_bandit_versions_recorded_in_the_trace_and_counted(engine, nb, fake, learner):
    S, TRACE, B = nb["STORE"], nb["TRACE"], nb["BANDIT"]
    chat = _chat(nb, engine, learner)
    fake["game"] = True
    TRACE.flush()
    first = S.one("SELECT MAX(id) AS n FROM trace")["n"] or 0
    with B.pin("v2"):
        b = learner.boss(chat, force=True)
    with B.pin("v1"):
        learner.quest_new(chat, lang="de")
    TRACE.flush()
    rows = TRACE.rows("id > ?", (first,))
    assert {r["pv"] for r in rows if r["kind"] == "boss"} == {"v2"} and {r["pv"] for r in rows if r["kind"] == "quest"} == {"v1"}
    assert {r["tpl"] for r in rows if r["kind"] == "boss"} == {"GAME_BOSS"}
    st = B.stats()
    assert st["boss"]["v2"] == {"n": 1, "ok": 1} and st["quest"]["v1"] == {"n": 1, "ok": 1}
    assert st["boss"]["v1"] == {"n": 0, "ok": 0}
    # the boss reply's correction picks a version too (a usable answer counts as passing first time)
    fake["script"].append({"content": json.dumps({"corrected": "Ja, bis morgen!", "natural": "Ja, bis morgen!",
                                                  "natural_tr": "", "natural_id": "", "why": []})})
    with B.pin("v2"):
        learner.boss_check(b["id"], [0, 0, 0], "Ja, bis morgen!", chat_id=chat)
    assert B.stats()["correction"]["v2"] == {"n": 1, "ok": 1}
    # the quality test's runs are never counted
    learner.quality_test(chat, n=1, langs=["de"])
    assert B.stats()["boss"]["v2"]["n"] + B.stats()["boss"]["v1"]["n"] == 1
    assert "Boss prompt v2 passes first time 100% (1 run)" in learner.game_state(chat)["prompts"]["lines"][0]


# ---------- the tuned thresholds ----------

def test_tuning_moves_a_step_at_a_time_inside_its_limits(nb, learner):
    T, TRACE = nb["TUNE"], nb["TRACE"]
    assert T.value("boss_cover", "de", 0.9) == 0.9
    for _ in range(4):
        assert T.outcome("boss_cover", "de", True, 0.9) is None
    ch = T.outcome("boss_cover", "de", True, 0.9)
    assert ch["from"] == 0.9 and ch["to"] == 0.88 and ch["why"] == "harder" and ch["rate"] == 1.0 and ch["n"] == 5
    assert T.value("boss_cover", "de", 0.9) == 0.88 and T.value("boss_cover", "en", 0.9) == 0.9  # per language
    for _ in range(10):
        T.outcome("boss_cover", "de", True, 0.9)
    assert T.value("boss_cover", "de", 0.9) == 0.85             # 0.86, then the limit
    for _ in range(5):
        T.outcome("boss_cover", "de", True, 0.9)
    assert T.value("boss_cover", "de", 0.9) == 0.85             # at the limit: no change, nothing logged
    for ok in (True, True, True, False, False):                 # 60%: stays
        T.outcome("boss_cover", "de", ok, 0.9)
    assert T.value("boss_cover", "de", 0.9) == 0.85
    for ok in (True, False, False, False, False):               # 20%: easier
        T.outcome("boss_cover", "de", ok, 0.9)
    assert T.value("boss_cover", "de", 0.9) == 0.87
    for _ in range(40):
        T.outcome("boss_cover", "de", False, 0.9)
    assert T.value("boss_cover", "de", 0.9) == 0.95             # the upper limit
    for _ in range(25):
        T.outcome("story_cover", "de", False, 0.85)
    assert T.value("story_cover", "de", 0.85) == 0.9
    view = learner.tuning_view()
    assert view["moved"] and {(k["knob"], k["lang"], k["value"]) for k in view["knobs"]} == {
        ("boss_cover", "de", 0.95), ("story_cover", "de", 0.9)}
    log = view["log"]
    assert len(log) == 10 and log[0]["line"] == ("Story everyday words (German) 89% to 90% (easier): 0 of 5 quick "
                                                 "questions passed")
    assert "Boss everyday words (German) 93% to 95% (easier): 0 of 5 bosses passed" in [x["line"] for x in log]
    first = nb["STORE"].meta_get("learn_tuning")["log"][0]
    assert T.line(first) == "Boss everyday words (German) 90% to 88% (harder): 5 of 5 bosses passed"
    assert {k: first[k] for k in ("knob", "lang", "from", "to", "rate", "n", "why")} == {
        "knob": "boss_cover", "lang": "de", "from": 0.9, "to": 0.88, "rate": 1.0, "n": 5, "why": "harder"}
    TRACE.flush()
    tunes = TRACE.rows("kind = 'tune'")
    assert tunes and tunes[-1]["reasons"] == [log[0]["line"]] and tunes[-1]["ms"] is None
    # reset: every threshold back to its start, logged
    view = T.reset()
    assert view["knobs"] == [] and view["moved"] is False and view["log"][0]["line"].startswith("Tuning reset")
    assert T.value("boss_cover", "de", 0.9) == 0.9 and T.value("story_cover", "de", 0.85) == 0.85
    TRACE.flush()
    assert TRACE.rows("kind = 'tune'")[-1]["reasons"] == ["Tuning reset: every threshold back to its start."]


def test_boss_checks_move_the_boss_threshold(engine, nb, fake, learner, monkeypatch):
    S = nb["STORE"]
    chat = _chat(nb, engine, learner)
    fake["game"] = True
    boss_rules(fake, BOSS)
    b = learner.boss(chat, force=True)
    res = learner.boss_check(b["id"], [0, 0, 0], "", chat_id=chat)
    assert S.meta_get("learn_tuning")["knobs"]["boss_cover:de"] == {"value": 0.9, "n": 1, "ok": int(res["passed"])}
    # the level check reads the tuned value
    seen = []
    monkeypatch.setattr(nb["Freq"], "coverage", lambda *a, **k: seen.append(1) or 0.92)
    data = {"text": BOSS["text"], "tr": BOSS["en"]}
    assert learner._boss_level(data, "de", "A2", set(), []) == []
    S.meta_set("learn_tuning", {"knobs": {"boss_cover:de": {"value": 0.94, "n": 0, "ok": 0}}, "log": []})
    assert learner._boss_level(data, "de", "A2", set(), []) == ["only the most common everyday words"] and seen


def test_quiz_answers_and_hovers_move_the_story_threshold(engine, nb, fake, learner, monkeypatch):
    S, SIG, Reader = nb["STORE"], nb["SIGNALS"], nb["Reader"]
    chat = _german_story(nb, engine, game=True)
    S.chat_settings(chat, learn_correct=False)
    roots = [_reply(nb, chat, LINES[0])]
    quiz = learner.quiz_make(chat, roots[-1])
    learner.quiz_answer(chat, roots[-1], quiz["answer"])
    assert S.meta_get("learn_tuning")["knobs"]["story_cover:de"] == {"value": 0.85, "n": 1, "ok": 1}
    # right, but after three German hovers: leaning on help
    roots.append(_reply(nb, chat, LINES[1]))
    for w in ("milch", "möchtest", "du"):
        SIG.page([{"kind": "hover", "item": f"w:de:{w}", "lang": "de", "value": 1}], chat)
    learner._tune_story(chat, True)
    assert S.meta_get("learn_tuning")["knobs"]["story_cover:de"] == {"value": 0.85, "n": 2, "ok": 1}
    # the story's amount gate reads the tuned value
    monkeypatch.setattr(nb["Freq"], "coverage", lambda *a, **k: 0.82)
    gate = nb["STORY_GATES"][1]
    full = 'Frau Weber smiles. "Ich trinke gern Kaffee." (I like coffee.)'
    ctx = {"lv": {"code": "de", "reader_band": "A1"}, "cards": {}}
    assert gate(full, ctx).reasons == ["82% everyday words (at least 85%)"]
    S.meta_set("learn_tuning", {"knobs": {"story_cover:de": {"value": 0.8, "n": 0, "ok": 0}}, "log": []})
    assert gate(full, ctx) is None
    assert Reader.amount(["Ich trinke gern Kaffee."], "de", "A1", cover=0.9)["why"] == ["82% everyday words (at least 90%)"]
    assert learner.tuning_view()["knobs"][0]["value"] == 0.8
