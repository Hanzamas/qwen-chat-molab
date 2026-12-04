"""Phase 3 of the learning harness: the prompt versions and their bandit (picks by first-try pass rate with a floor,
per model preset, an off setting, versions in the trace)."""
import json
import random

import pytest

from test_game import GAME_KEYS, _reply
from test_game_widget import learner  # noqa: F401  (fixtures)
from test_lang import _german_story

KEYS = GAME_KEYS + ("learn_quality_test", "learn_bandit", "learn_goals")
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
