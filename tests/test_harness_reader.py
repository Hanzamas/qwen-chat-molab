"""The reader (Phase 2): the profile (a half-life memory model per item, derived from the learning signals), the
planner (the next quest from the reader's needs, with a reason), the language roles (German comprehension quests at
A0/A1, the comprehension quiz), goals and tiredness, and the Me view."""
import json
import math
import time

import pytest

from test_game import GAME_KEYS, _answer, _reply, _user
from test_game_widget import app, auxes, learner  # noqa: F401  (fixtures)
from test_lang import _german_story

READER_KEYS = ("learn_goals",)
DAY = 86400.0


@pytest.fixture(autouse=True)
def _fresh(nb, fake):
    """Every test starts with no game state, no signals and an empty profile, and leaves none behind (the store is
    shared by the whole session)."""
    S, SG, P = nb["STORE"], nb["SIGNALS"], nb["PROFILE"]

    def clean():
        SG.flush()
        for k in GAME_KEYS + READER_KEYS:
            S.meta_set(k, None)
        S.x("DELETE FROM vocab")
        S.x("DELETE FROM signals")
        P.rebuild()
    clean()
    yield
    fake["script"].clear()
    fake["match"].clear()
    fake["game"] = False
    fake.pop("reader", None)
    clean()


def _row(nb, item, **kw):
    P = nb["Profile"]
    lang = P.lang_of(item, "de") or ""
    return {**P.blank(item, lang, kw.pop("cold", False)), **kw}


# ---------- 2.1 the profile ----------

def test_half_life_updates_per_signal(nb):
    P = nb["Profile"]
    t = 1_000_000.0
    r = _row(nb, "w:de:bahnhof")
    assert P.p(r, t) == 0.0 and P.status(r) == "new"            # not cold: unknown until used
    r1 = P.step(r, "card", 2, t)
    assert r1["h"] == 2.0 and r1["last"] == t and r1["right"] == 1 and r1["hist"] == "1" and r1["seen"] == 1
    assert P.p(r1, t) == 1.0 and abs(P.p(r1, t + 2 * DAY) - 0.5) < 1e-9   # p = 2^(-days/h)
    r2 = P.step(r1, "correction", 0, t + DAY)                   # a wrong use halves h and today's p
    assert r2["h"] == 1.0 and r2["wrong"] == 1 and r2["hist"] == "10"
    assert abs(P.p(r2, t + DAY) - P.p(r1, t + DAY) / 2) < 1e-9 and P.p(r2, t + DAY) < P.KNOWN
    r3 = P.step(P.step(r2, "rebuild", 1, t + 2 * DAY), "quest_done", 1, t + 3 * DAY)
    assert r3["h"] == 4.0 and r3["right"] == 3 and r3["last"] == t + 3 * DAY
    # caps and floors
    big = dict(r3, h=150.0)
    assert P.step(big, "card", 3, t)["h"] == P.H_MAX
    small = dict(r3, h=0.6)
    assert P.step(small, "card", 0, t)["h"] == P.H_MIN
    # weak signals move h a little and leave last alone
    assert P.step(r3, "hover", 1, t + 4 * DAY)["h"] == pytest.approx(3.2)
    assert P.step(r3, "relisten", 1, t + 4 * DAY)["h"] == pytest.approx(3.6)
    assert P.step(r3, "listen", 1, t + 4 * DAY)["h"] == pytest.approx(4.4)
    hovered = P.step(r3, "hover", 1, t + 4 * DAY)
    assert P.step(hovered, "listen", 1, t + 4 * DAY + 60)["h"] == hovered["h"]   # a listen just after a hover: no sign
    for kind in ("quest_skip", "quest_bad", "too_hard", "answer_ms"):
        assert P.step(r3, kind, 1, t)["h"] == r3["h"]


def test_cold_start_and_p_over_time(nb):
    P = nb["Profile"]
    t = 2_000_000.0
    cold = _row(nb, "w:de:ist", cold=True)
    assert cold["h"] == P.H_COLD and P.p(cold, t, cold=True) == pytest.approx(P.COLD_P)   # known by default
    assert P.p(None, t, cold=True) == pytest.approx(P.COLD_P) and P.p(None, t) == 0.0
    once = P.step(cold, "hover", 1, t, cold=True)
    twice = P.step(once, "hover", 1, t, cold=True)
    assert P.p(once, t, True) >= P.KNOWN > P.p(twice, t, True)     # a hover lowers it, two make it unknown
    wrong = P.step(cold, "correction", 0, t, cold=True)
    assert P.p(wrong, t, True) == pytest.approx(P.COLD_P / 2)       # a mistake lowers it at once
    right = P.step(cold, "card", 2, t, cold=True)
    ps = [P.p(right, t + d * DAY, True) for d in (0, 1, 4, 8, 16)]
    assert ps[0] == 1.0 and ps == sorted(ps, reverse=True) and ps[2] == pytest.approx(2 ** (-4 / 8))


def test_mastered_practising_new(nb):
    P = nb["Profile"]
    t = 3_000_000.0
    r = _row(nb, "p:en_although")
    assert P.status(r, t) == "new"
    r = P.step(r, "rebuild", 1, t)
    assert P.status(r, t) == "practising"
    r = P.step(P.step(r, "rebuild", 0, t), "rebuild", 1, t)
    assert P.status(r, t) == "practising"                       # right 2: not yet
    r = P.step(r, "claim", 1, t)
    assert r["right"] == 3 and r["hist"].endswith("11") and P.status(r, t) == "mastered"
    assert P.status(r, t + 60 * DAY) == "practising"            # p fell below 0.9
    r = P.step(P.step(r, "rebuild", 1, t), "rebuild", 0, t)
    assert P.status(r, t) == "practising"                       # the last two not both right


def test_profile_is_derived_as_signals_are_written_and_rebuilt(nb):
    SG, P, S = nb["SIGNALS"], nb["PROFILE"], nb["STORE"]
    SG.add("card", "w:de:bahnhof", 2, None, "de")
    SG.add("correction", "w:de:bahnhof", 0, None, "de")
    SG.add_many("rebuild", ["p:en_although"], 1, None, "en")
    SG.add("hover", "w:de:zug", 1, None, "de")
    SG.flush()
    # the writer applied them already (no sync): rows in the profile table, the cursor at the newest signal
    rows = {r["item"]: r for r in S.q("SELECT * FROM profile")}
    top = S.one("SELECT MAX(id) AS m FROM signals")["m"]
    assert rows[P.CURSOR]["seen"] == top
    assert rows["w:de:bahnhof"]["right"] == 1 and rows["w:de:bahnhof"]["wrong"] == 1 and rows["w:de:bahnhof"]["lang"] == "de"
    assert rows["p:en_although"]["lang"] == "en" and rows["w:de:zug"]["hover"] > 0
    before = {k: dict(v) for k, v in rows.items() if k != P.CURSOR}
    # missing: rebuilt from the signals table
    S.x("DELETE FROM profile")
    P.sync()
    after = {r["item"]: dict(r) for r in S.q("SELECT * FROM profile") if r["item"] != P.CURSOR}
    assert after == before
    # a cursor past the newest signal (a cleared or loaded table): rebuilt too
    S.x("DELETE FROM signals")
    SG.add("card", "w:de:zug", 3, None, "de")
    SG.flush()
    assert {r["item"] for r in S.q("SELECT item FROM profile")} == {P.CURSOR, "w:de:zug"}
    # the profile outlives the signals' pruning (the oldest rows go)
    SG.add("card", "w:de:haus", 3, None, "de")
    SG.flush()
    S.x("DELETE FROM signals WHERE item = 'w:de:zug'")
    SG.add("card", "w:de:tisch", 3, None, "de")
    SG.flush()
    assert [P.get(f"w:de:{w}")["right"] for w in ("zug", "haus", "tisch")] == [1, 1, 1]


def test_known_set_from_evidence_and_band(nb):
    SG, P, Reader, Freq = nb["SIGNALS"], nb["PROFILE"], nb["Reader"], nb["Freq"]
    # "ist" is a band word (known by default); a mistake makes it unknown. "bahnhof" is not; right uses make it known
    SG.add_many("correction", [("w:de:ist", 0), ("w:de:bahnhof", 1)], 1, None, "de")
    SG.add_many("card", [("w:de:bahnhof", 2)], 1, None, "de")
    SG.flush()
    known, unknown = P.known("de", "A0")
    assert "bahnhof" in known and "ist" in unknown
    assert P.get("w:de:und")["p"] == pytest.approx(P.COLD_P) and P.get("w:de:und")["status"] == "new"
    # the amount check with the personal set: evidence first, then the band's list
    assert Freq.coverage("ist ist", "de", 500, unknown={"ist"}) == 0.0
    assert Freq.coverage("bahnhof", "de", 500, known={"bahnhof"}) == 1.0
    assert Reader.amount(["Ist es hier?"], "de", "A0") is None
    much = Reader.amount(["Ist es hier?"], "de", "A0", known=known, unknown=unknown)
    assert much and "everyday words" in much["why"][0]
    gate = next(g for g in nb["STORY_GATES"] if g.name == "story_too_much_german")
    ctx = {"lv": {"code": "de", "reader_band": "A0"}, "cards": {}}
    assert gate.check('"Ist es hier?" (Is it here?)', ctx)        # the story's gate uses the reader's own set
    nb["STORE"].x("DELETE FROM signals")
    P.rebuild()
    assert gate.check('"Ist es hier?" (Is it here?)', ctx) is None


def test_card_review_is_a_signal_and_both_stay_in_step(nb, engine):
    S, P = nb["STORE"], nb["PROFILE"]
    assert engine.vocab_add("Bahnhof", "station", "", "", "de", "word")
    vid = S.one("SELECT id FROM vocab WHERE term = 'Bahnhof'")["id"]
    assert engine.vocab_review(vid, 2)
    nb["SIGNALS"].flush()
    card = S.one("SELECT reps FROM vocab WHERE id = ?", (vid,))
    assert card["reps"] == 1 and P.get("w:de:bahnhof")["right"] == 1
    S.x("UPDATE vocab SET due = 0 WHERE id = ?", (vid,))
    assert engine.vocab_review(vid, 0)
    nb["SIGNALS"].flush()
    assert S.one("SELECT reps FROM vocab WHERE id = ?", (vid,))["reps"] == 0 and P.get("w:de:bahnhof")["wrong"] == 1


# ---------- grammar types from the correction ----------

def test_grammar_types_parsed_and_validated(nb):
    L = nb["Learner"]
    assert L.grammar_types("de", {"types": ["article", "Word order", "verb-form", "mood", 7, ""]}) == [
        "article", "word_order", "verb_form", "other", "other"]
    assert L.grammar_types("en", {"types": ["agreement", "case"]}) == ["agreement", "other"]   # case is German only
    assert L.grammar_types("de", {"types": "tense"}) == ["tense"] and L.grammar_types("de", {}) == []
    assert L.grammar_types("de", {"types": [["case", "article"]]}) == ["case"]


def test_correction_types_become_grammar_signals(engine, nb, fake, learner):
    chat = _german_story(nb, engine)
    text = 'I sit down. "Ich habe gestern in die Mensa gegessen."'
    uid = _user(nb, chat, text)
    n = len(fake["log"])
    fake["reader"] = {"fix": {"in die Mensa": ("in der Mensa", "case"), "gestern in": ("gestern in", "ARTICLE?")}}
    data = learner.correct(chat, uid)
    prompt = fake["log"][n]["messages"][-1]["content"]
    assert '"types"' in prompt and "word_order" in prompt and "article" in prompt and len(fake["log"]) == n + 1
    assert data and data["ok"] is False and "types" not in data      # the page's correction keeps its shape
    nb["SIGNALS"].flush()
    got = [(r["item"], r["value"]) for r in nb["SIGNALS"].rows("kind = 'correction' AND item LIKE 'g:%'")]
    assert got == [("g:de:case", 0.0), ("g:de:other", 0.0)]
    assert nb["PROFILE"].get("g:de:case")["wrong"] == 1
