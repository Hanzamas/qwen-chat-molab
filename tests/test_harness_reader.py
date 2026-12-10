"""The reader (Phase 2): the profile (a half-life memory model per item, derived from the learning signals), the
planner (the next quest from the reader's needs, with a reason), the language roles (German comprehension quests at
A0/A1, the comprehension quiz), goals and tiredness, and the Me view."""
import json
import random
import time

import pytest

from test_game import GAME_KEYS, QUEST, _answer, _reply, _user
from test_game_widget import _run, app, auxes, learner  # noqa: F401  (fixtures)
from test_gates import CAFE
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


# ---------- 2.2 the planner ----------

class _Seq:
    """A stand-in for the learner's random source: random() gives the rolls in turn (cycling), choice the first,
    shuffle reverses."""

    def __init__(self, *rolls):
        self.rolls, self.i = list(rolls), 0

    def random(self):
        r = self.rolls[self.i % len(self.rolls)]
        self.i += 1
        return r

    def choice(self, seq):
        return seq[0]

    def shuffle(self, x):
        x.reverse()


def _a2(nb):
    return [p for p in nb["GAME_PATTERNS"]["en"] if p["band"] == "A2"]


def _miss(nb, item, n=2, chat=None, lang="en"):
    for _ in range(n):
        nb["SIGNALS"].add("rebuild", item, 0, chat, lang)
    nb["SIGNALS"].flush()


def test_planner_takes_weaknesses_first_and_explains(engine, nb, learner):
    pats = _a2(nb)
    weak = pats[3]
    _miss(nb, f"p:{weak['id']}")
    learner.reader_set("en", 30)  # A2
    learner._rng = _Seq(0.9, 0.1)  # no stretch, then the weak share
    assert learner._pattern_pick()["id"] == weak["id"]
    learner._rng = _Seq(0.9, 0.9)  # no stretch, then something new
    p = learner._pattern_pick()
    assert p["band"] == "A2" and p["id"] != weak["id"]
    # the builder quest carries the reason in plain words
    chat = _german_story(nb, engine, game=True)
    learner._rng = _Seq(0.9, 0.1)
    q = learner.builder_new(chat)
    cue = learner._pattern_cue(weak)
    assert q["pattern"] == weak["id"] and q["reason"] == f"You missed {cue} twice." and q["form"] == "write"
    learner.quest_skip(chat, q["id"])
    learner._rng = _Seq(0.9, 0.9)
    q2 = learner.builder_new(chat)
    assert q2["reason"].startswith("New for you: ") and q2["pattern"] != weak["id"]


def test_planner_mix_is_about_70_30_over_many_picks(nb, learner):
    pats = _a2(nb)
    weak = {pats[2]["id"], pats[6]["id"]}
    for pid in weak:
        _miss(nb, f"p:{pid}")
    learner.reader_set("en", 30)
    learner._rng = random.Random(11)
    picks = [learner._pattern_pick() for _ in range(600)]
    base = [p for p in picks if p["band"] == "A2"]
    up = [p for p in picks if p["band"] == "B1"]
    assert len(base) + len(up) == 600 and 0.24 < len(up) / 600 < 0.36            # the 30% stretch stays
    share = sum(p["id"] in weak for p in base) / len(base)
    assert 0.62 < share < 0.78, share                                           # 70% weaknesses, 30% new


def test_planner_prefers_the_target_band_of_p(nb, learner):
    rows = [{"item": "p:a", "p": 0.2, "right": 0, "wrong": 3, "status": "practising"},
            {"item": "p:b", "p": 0.7, "right": 2, "wrong": 1, "status": "practising"},
            {"item": "p:c", "p": 0.95, "right": 5, "wrong": 0, "status": "mastered"},
            {"item": "p:d", "p": 0.0, "right": 0, "wrong": 0, "status": "new"},
            {"item": "p:e", "p": 0.5, "right": 1, "wrong": 1, "status": "practising"}]
    assert [r["item"] for r in learner._need(rows)] == ["p:b", "p:a", "p:e"]   # 0.6-0.85 first, then by misses


def test_planner_adapts_after_five_outcomes(engine, nb, learner):
    chat = _german_story(nb, engine, game=True)
    learner.reader_set("en", 30)  # A2
    assert learner.adapt(chat, "en") == ""
    for _ in range(4):
        learner._plan_outcome(chat, "en", "done")
    assert learner.adapt(chat, "en") == ""          # four are not enough
    learner._plan_outcome(chat, "en", "done")
    assert learner.adapt(chat, "en") == "stretch"
    learner._rng = _Seq(0.5, 0.9)                   # 0.5: no stretch at 30%, a stretch at 60%
    q = learner.builder_new(chat)
    assert q["band"] == "B1" and q["reason"].startswith("A stretch")
    learner.quest_skip(chat, q["id"])               # an outcome too
    assert learner._outcomes(chat)["en"][-1] == "skip" and learner.adapt(chat, "en") == ""
    nb["STORE"].chat_settings(chat, quest_outcomes={"en": ["skip", "bad", "giveup", "done", "skip"]})
    assert learner.adapt(chat, "en") == "easier"
    learner.reader_set("en", 55)                    # B1: easier means the band below
    learner._rng = _Seq(0.0, 0.9)
    q = learner.builder_new(chat)
    assert q["band"] == "A2"


def test_german_model_quest_is_built_around_a_due_word(engine, nb, fake, learner):
    chat = _german_story(nb, engine, game=True)
    nb["STORE"].chat_settings(chat, learn_correct=False)
    _reply(nb, chat, CAFE)
    nb["SIGNALS"].add("correction", "w:de:bahnhof", 0, chat, "de")
    nb["SIGNALS"].flush()
    learner._rng = _Seq(0.1)
    n = len(fake["log"])
    _answer(fake, QUEST)
    q = learner.quest_new(chat)
    prompt = fake["log"][n]["messages"][-1]["content"]
    assert 'Build the quests around "Bahnhof"' in prompt and len(fake["log"]) == n + 1
    assert q["form"] == "phrase" and q["kind"] == "story" and q["reason"] == "You missed 'Bahnhof' last time."
    # a template quest has a reason too
    learner.quest_skip(chat, q["id"])
    fake["script"].append({"content": "no json"})
    t = learner.quest_new(chat)
    assert t["template"] and t["reason"]


# ---------- 2.3 language roles ----------

LINES = ['Frau Weber looks up. "Wo ist der Bahnhof?" (Where is the station?) She points at the map.',
         'The barista smiles. "Möchtest du Milch?" (Do you want milk?) He holds up the jug.']


def _story_with_lines(nb, engine):
    chat = _german_story(nb, engine, game=True)
    nb["STORE"].chat_settings(chat, learn_correct=False)
    for x in LINES:
        _reply(nb, chat, x)
    return chat


def test_roles_and_no_free_writing_german_at_a0_a1(engine, nb, learner):
    chat = _story_with_lines(nb, engine)
    assert learner.role("de", "A0")[0] == "input" and learner.role("de", "A1")[0] == "input"
    assert learner.role("de", "A2")[0] == "input and output" and learner.role("en")[0] == "output"
    assert learner.role("id")[0] == "support" and "never corrected" in learner.role("id")[1].lower()
    learner._rng = random.Random(5)
    for band in ("A0", "A1"):
        forms = [learner._plan_german(chat, "de", band)["form"] for _ in range(150)]
        assert set(forms) == {"pick", "listen", "phrase"}, band     # never "write"
    forms = [learner._plan_german(chat, "de", "A2")["form"] for _ in range(150)]
    assert "write" in forms and "phrase" not in forms


def test_pick_the_meaning_is_made_and_judged_here(engine, nb, fake, learner):
    chat = _story_with_lines(nb, engine)
    events = []
    learner.game_listeners.append(lambda cid, ev: events.append(ev))
    learner.reader_set("de", 5)
    learner._rng = _Seq(0.0)
    n = len(fake["log"])
    q = learner.quest_new(chat)
    assert len(fake["log"]) == n                                    # no model request
    assert q["kind"] == "pick" and q["form"] == "pick" and q["title"] == "Pick the meaning" and q["reason"]
    assert q["phrase"] == "Möchtest du Milch?" and len(q["options"]) == 3 and "answer" not in q
    assert "Do you want milk?" in q["options"]
    assert all("answer" not in x for x in learner.quests(chat)["active"])
    assert all("answer" not in x for x in learner.game_state(chat)["quests"]["active"])
    assert "answer" not in next(ev for ev in events if ev["type"] == "quest_new")["quest"]
    before = learner.reader("de")["value"]
    right = q["options"].index("Do you want milk?")
    res = learner.quest_answer(chat, q["id"], right)
    assert res["right"] and res["meaning"] == "Do you want milk?"
    assert learner.reader("de")["value"] == pytest.approx(before + learner.PICK_XP)
    done = learner.quests(chat)["done"][0]
    assert done["id"] == q["id"] and done["outcome"] == "done" and learner._outcomes(chat)["de"] == ["done"]
    nb["SIGNALS"].flush()
    quiz = [(r["item"], r["value"]) for r in nb["SIGNALS"].rows("kind = 'quiz'")]
    assert ("w:de:milch", 1.0) in quiz and ("", 1.0) in quiz
    with pytest.raises(nb["LearnError"]):
        learner.quest_answer(chat, q["id"], right)                  # once


def test_listen_and_pick_a_miss_loses_nothing(engine, nb, fake, learner):
    chat = _story_with_lines(nb, engine)
    learner.reader_set("de", 5)
    learner._rng = _Seq(0.5)                                        # 0.5 * 5: past pick (2), inside listen (2)
    q = learner.quest_new(chat)
    assert q["form"] == "listen" and q["title"] == "Listen and pick" and q["phrase"]
    before = learner.reader("de")["value"]
    wrong = next(i for i, o in enumerate(q["options"]) if o != "Do you want milk?")
    res = learner.quest_answer(chat, q["id"], wrong)
    assert res["right"] is False and res["meaning"] == "Do you want milk?"
    assert learner.reader("de")["value"] == before                  # no XP, nothing lost
    done = learner.quests(chat)["done"][0]
    assert done["outcome"] == "miss" and done["xp"] == 0 and done["why"] == "It means: Do you want milk?"
    assert learner.quests(chat)["active"] == []


def test_answer_with_a_phrase_chip_counts_without_the_model(engine, nb, fake, learner):
    chat = _story_with_lines(nb, engine)
    learner.reader_set("de", 5)
    _reply(nb, chat, CAFE)                                          # the scene the quest is about
    learner._rng = _Seq(0.9)                                        # 0.9 * 5: the phrase form
    _answer(fake, QUEST)
    q = learner.quest_new(chat)
    assert q["form"] == "phrase" and q["hint_chunks"] == ["de_kaffee_bitte", "de_bitte"] and q["reason"]
    S = nb["STORE"]
    text = '"Einen Kaffee, bitte." Aku senyum.'
    uid = S.add_message(chat, S.chat(chat)["head_id"], "user", text,
                        meta={"typed": text, "inserted": ["Einen Kaffee, bitte."]})
    n = len(fake["log"])
    learner._game_player(chat, uid)
    done = learner.quests(chat)["done"][0]
    assert done["id"] == q["id"] and "Einen Kaffee, bitte." in done["why"] and len(fake["log"]) == n
    # typed without the chip: no local judge (the model judges as before)
    assert learner._chip_judge(chat, uid, "Einen Kaffee, bitte.", [], "de") == []


def test_a2_turns_writing_on(engine, nb, fake, learner):
    chat = _story_with_lines(nb, engine)
    learner.reader_set("de", 30)                                    # A2
    learner._rng = _Seq(0.99)                                       # pick 1, listen 1, write 2: write
    _answer(fake, QUEST)
    q = learner.quest_new(chat)
    assert q["kind"] == "story" and q["form"] == "write"


def test_boss_chip_or_short_phrase_is_a_full_attempt_at_a0_a1(engine, nb, fake, learner, monkeypatch):
    chat = _german_story(nb, engine, game=True)
    monkeypatch.setattr(learner, "own_words", lambda *a, **k: 0)    # only the new rule can make it an attempt
    qs = [{"q": f"Q{i}", "options": ["a", "b", "c", "d"], "answer": 0} for i in range(3)]

    def check(band, reply, inserted=()):
        nb["STORE"].meta_set("learn_boss_open", {"b1": {"lang": "de", "band": band, "questions": qs, "chat_id": chat,
                                                        "text": "Hallo, hier ist Frau Weber."}})
        return learner.boss_check("b1", [0, 1, 1], reply, chat_id=chat, inserted=list(inserted))["score"]
    assert check("A0", "Danke!", ["Danke!"]) == round(70 / 3 + 25)    # a chip: a full attempt
    assert check("A1", "Ja, gut") == round(70 / 3 + 25)              # a short phrase
    assert check("A0", "Aku nggak tahu, maaf ya kak.") == round(70 / 3 + 5)
    assert check("A2", "Danke!", ["Danke!"]) == round(70 / 3 + 5)     # from A2 on: as before


# ---------- the comprehension quiz ----------

def _quiz_chat(nb, engine, n=1):
    chat = _german_story(nb, engine, game=True)
    nb["STORE"].chat_settings(chat, learn_correct=False)
    roots = [_reply(nb, chat, LINES[i % 2]) for i in range(n)]
    return chat, roots


def test_quiz_is_made_with_its_gates_and_kept_on_the_reply(engine, nb, fake, learner):
    chat, roots = _quiz_chat(nb, engine)
    assert learner.quiz_on(chat) and learner.quiz_due(chat) == (chat, roots[-1])
    learner._rng = _Seq(0.0)
    n = len(fake["log"])
    quiz = learner.quiz_make(chat, roots[-1])
    assert len(fake["log"]) == n + 1                                 # ONE small request
    prompt = fake["log"][n]["messages"][-1]["content"]
    assert "comprehension question in simple English" in prompt and "Wo ist der Bahnhof?" in prompt
    assert quiz["quote"] == "Wo ist der Bahnhof?" and quiz["options"][quiz["answer"]] == "Where is the station?"
    item = next(it for it in engine.display(chat)["items"] if it["kind"] == "bot" and it["root"] == roots[-1])
    assert item["quiz"] == {"q": quiz["q"], "options": quiz["options"], "picked": None, "right": None}  # no answer
    assert learner.quiz_due(chat) is None                           # tried once per reply
    nb["TRACE"].flush()
    rows = nb["TRACE"].rows("kind = 'quiz'")
    assert rows and rows[-1]["mid"] == roots[-1] and rows[-1]["ok"]
    # the quote gate: a quote that is not in the reply
    chat2, roots2 = _quiz_chat(nb, engine)
    bad = {"q": "What?", "options": ["Yes", "No", "Maybe"], "answer": 0, "quote": "Das steht nicht da."}
    fake["match"].append({"has": "comprehension question", "reply": {"content": json.dumps(bad)}, "times": 1})
    assert learner.quiz_make(chat2, roots2[-1]) is None
    assert (nb["STORE"].meta_get("learn_stats") or {}).get("gates", {}).get("quiz_quote") == 1
    assert "quiz" not in (nb["STORE"].msg(roots2[-1])["meta"] or {})
    # options that are the same: rejected
    chat3, roots3 = _quiz_chat(nb, engine)
    same = {"q": "Where?", "options": ["Station", "station", "Home"], "answer": 0, "quote": "Wo ist der Bahnhof?"}
    fake["match"].append({"has": "comprehension question", "reply": {"content": json.dumps(same)}, "times": 1})
    assert learner.quiz_make(chat3, roots3[-1]) is None


def test_quiz_every_four_replies_at_most_and_off_by_setting(engine, nb, fake, learner):
    chat, roots = _quiz_chat(nb, engine)
    assert learner.quiz_make(chat, roots[-1])
    for i in range(3):
        _reply(nb, chat, LINES[i % 2])
        assert learner.quiz_due(chat) is None, i
    newest = _reply(nb, chat, LINES[0])
    assert learner.quiz_due(chat) == (chat, newest)
    learner.quiz_set(chat, False)
    assert learner.quiz_due(chat) is None and learner.game_state(chat)["plan"]["quiz_on"] is False
    learner.quiz_set(chat, True)
    plain = _german_story(nb, engine, game=False)
    _reply(nb, plain, LINES[0])
    assert learner.quiz_due(plain) is None                          # game mode only


def test_quiz_xp_once_and_the_daily_cap(engine, nb, fake, learner):
    chat, roots = _quiz_chat(nb, engine)
    quiz = learner.quiz_make(chat, roots[-1])
    before = learner.reader("de")["value"]
    res = learner.quiz_answer(chat, roots[-1], quiz["answer"])
    assert res["first"] and res["gain"] == pytest.approx(learner.QUIZ_XP) and res["quiz"]["right"] is True
    assert res["quiz"]["answer"] == quiz["answer"] and res["quiz"]["quote"] == "Wo ist der Bahnhof?"
    assert learner.reader("de")["value"] == pytest.approx(before + learner.QUIZ_XP)
    again = learner.quiz_answer(chat, roots[-1], quiz["answer"])
    assert again["first"] is False and again["gain"] == 0
    # the daily cap like talk XP
    chat2, roots2 = _quiz_chat(nb, engine)
    quiz2 = learner.quiz_make(chat2, roots2[-1])
    nb["STORE"].meta_set("learn_day", {"day": learner._today(), "gain": {"quiz:de": learner.DAY_CAP}})
    assert learner.quiz_answer(chat2, roots2[-1], quiz2["answer"])["gain"] == 0
    # a wrong first answer: no XP, the answer shown; dismissing it puts it away
    chat3, roots3 = _quiz_chat(nb, engine)
    quiz3 = learner.quiz_make(chat3, roots3[-1])
    res = learner.quiz_answer(chat3, roots3[-1], (quiz3["answer"] + 1) % 3)
    assert res["gain"] == 0 and res["quiz"]["right"] is False and res["quiz"]["answer"] == quiz3["answer"]
    assert learner.quiz_dismiss(chat3, roots3[-1])
    item = next(it for it in engine.display(chat3)["items"] if it["kind"] == "bot" and it["root"] == roots3[-1])
    assert "quiz" not in item


def test_quiz_runs_in_the_background_lane_from_the_idle_loop(engine, nb, fake, learner, monkeypatch):
    LLM = nb["LLM"]
    chat, roots = _quiz_chat(nb, engine)
    engine.active_chat = chat
    monkeypatch.setattr(learner, "_next_auto", lambda: None)
    monkeypatch.setattr(learner, "_rarity_due", lambda: False)
    monkeypatch.setattr(engine.servers, "ready", lambda: True)
    n = len(fake["log"])
    learner._once()
    assert len(fake["log"]) == n + 1
    nb["TRACE"].flush()
    row = nb["TRACE"].rows("kind = 'quiz'")[-1]
    assert row["lane"] == LLM.BACKGROUND and row["mid"] == roots[-1]
    assert "quiz" in nb["STORE"].msg(roots[-1])["meta"]
    learner._once()
    assert len(fake["log"]) == n + 1                                 # not again


# ---------- 2.4 goals and tiredness ----------

def test_goals_weigh_the_forms(engine, nb, learner):
    chat = _story_with_lines(nb, engine)
    lines = [("Wo ist der Bahnhof?", "Where is the station?", 1)]
    assert learner.goals() == ["understand_de", "write_en"]
    w, _, _ = learner._plan_forms(chat, "de", "A0", lines)
    assert w == {"pick": 2.0, "listen": 2.0, "phrase": 1.0}
    assert learner.goals_set(["write_en", "speak_en"]) == ["write_en", "speak_en"]
    w, _, _ = learner._plan_forms(chat, "de", "A0", lines)
    assert w == {"pick": 1.0, "listen": 1.0, "phrase": 1.0}
    with pytest.raises(nb["LearnError"]):
        learner.goals_set(["understand_de", "write_en", "speak_en"])
    assert learner.goals_set(["nonsense"]) == [] and learner.goals() == []
    learner.goals_set(["speak_en"])
    q = learner.builder_new(chat)
    assert q["form"] == "speak"
    plan = learner.game_state(chat)["plan"]
    assert plan["goals"] == ["speak_en"] and [g["id"] for g in plan["goal_options"]] == list(learner.GOALS)


def test_tiredness_switches_to_light_tasks(engine, nb, learner):
    chat = _story_with_lines(nb, engine)
    lines = learner._pick_lines(chat)
    assert lines and learner.tired(chat) == (False, "")
    for i in range(6):
        nb["SIGNALS"].add("quiz", "", 0, chat, "de")
    for i in range(4):
        nb["SIGNALS"].add("quiz", "", 1, chat, "de")
    nb["SIGNALS"].flush()
    tired, why = learner.tired(chat)
    assert tired and why
    w, tired, _ = learner._plan_forms(chat, "de", "A0", lines)
    assert tired and w["phrase"] == 0 and w["pick"] > 0
    plan = learner.plan_state(chat)
    assert plan["tired"] and plan["tired_line"] == "Fresh tomorrow? You've played a lot."
    # a long session (gaps under 20 minutes) is tiring too
    S = nb["STORE"]
    long_chat = _german_story(nb, engine, game=True)
    now = time.time()
    for k in range(6):
        mid = _user(nb, long_chat, "Aku diam.")
        S.x("UPDATE messages SET created = ? WHERE id = ?", (now - (5 - k) * 600, mid))
    assert learner.tired(long_chat, now + 1)[0] is True
    assert learner.tired(long_chat, now + 1800)[0] is False         # a 30-minute break ends the session


def test_me_view_data(engine, nb, learner):
    chat = _german_story(nb, engine, game=True)
    SG = nb["SIGNALS"]
    for _ in range(3):
        SG.add("card", "w:de:hund", 2, chat, "de")
        SG.add("rebuild", "p:en_because", 1, chat, "en")
    for _ in range(2):
        SG.add("correction", "w:de:bahnhof", 0, chat, "de")
        SG.add("correction", "g:de:article", 0, chat, "de")
    SG.flush()
    me = learner.me(chat)
    langs = {x["lang"]: x for x in me["langs"]}
    de, en = langs["de"], langs["en"]
    assert de["role"] == "input" and en["role"] == "output" and langs["id"]["role"] == "support"
    assert de["words_mastered"] == 1 and "Hund" in de["good_at"]
    assert "Bahnhof" in de["practise"] and any("articles" in x for x in de["practise"])
    title = next(p["title"] for p in nb["GAME_PATTERNS"]["en"] if p["id"] == "en_because")
    assert en["patterns_mastered"] == 1 and en["patterns_label"] == "sentence patterns" and title in en["good_at"]
    assert de["band"] == "A0" and isinstance(de["stars"], int)
    assert '"p"' not in json.dumps(me)                              # no probabilities shown


# ---------- the widget ----------

def test_widget_reader_commands(app, engine, nb, fake, learner, auxes):
    chat = _story_with_lines(nb, engine)
    app.w.chat = {"id": chat}
    learner.reader_set("de", 5)
    learner._rng = _Seq(0.0)
    q = learner.quest_new(chat)
    raw = learner._quests(chat)["active"][0]
    a = _run(app, auxes, "quest_answer", 61, qid=q["id"], choice=raw["answer"])
    assert a["data"]["right"] is True and a["data"]["qid"] == q["id"] and a["chat_id"] == chat
    a = _run(app, auxes, "quest_answer", 62, qid="gone", choice=0)
    assert a["data"]["error"] and a["data"]["qid"] == "gone"
    a = _run(app, auxes, "me", 63)
    assert {x["lang"] for x in a["data"]["langs"]} >= {"de", "en", "id"}
    a = _run(app, auxes, "goals_set", 64, "game", goals=["speak_en"])
    assert a["data"]["plan"]["goals"] == ["speak_en"]
    a = _run(app, auxes, "goals_set", 65, "game", goals=["understand_de", "write_en", "speak_en"])
    assert "up to two" in a["data"]["error"] and a["data"]["goals"] == ["understand_de", "write_en", "speak_en"]
    a = _run(app, auxes, "quiz_set", 66, "game", on=False)
    assert a["data"]["plan"]["quiz_on"] is False
    _run(app, auxes, "quiz_set", 67, "game", on=True)
    root = learner._replies(chat, 1)[0]["root"]
    quiz = learner.quiz_make(chat, root)
    a = _run(app, auxes, "quiz_answer", 68, "quiz", root=root, choice=quiz["answer"])
    assert a["data"]["root"] == root and a["data"]["quiz"]["right"] is True and a["data"]["gain"] > 0
    a = _run(app, auxes, "quiz_dismiss", 69, "quiz", root=root)
    assert a["data"] == {"root": root, "dismissed": True}
    a = _run(app, auxes, "quiz_answer", 70, "quiz", root=999999, choice=0)
    assert a["data"]["error"] and a["data"]["root"] == 999999


def test_widget_boss_check_passes_the_phrase_chips(app, engine, nb, learner, auxes, monkeypatch):
    chat = _german_story(nb, engine, game=True)
    app.w.chat = {"id": chat}
    got = {}

    def check(bid, answers, reply="", chat_id=None, inserted=()):
        got.update(bid=bid, reply=reply, inserted=list(inserted), chat_id=chat_id)
        return {"score": 25, "passed": False}
    monkeypatch.setattr(learner, "boss_check", check)
    a = _run(app, auxes, "boss_check", 71, "boss_result", id="b1", answers=[0], reply="Danke!",
             inserted=["Danke!", 5, "  ", "Ich hätte gern"])
    assert got == {"bid": "b1", "reply": "Danke!", "inserted": ["Danke!", "Ich hätte gern"], "chat_id": chat}
    assert a["data"]["id"] == "b1" and a["data"]["score"] == 25
    _run(app, auxes, "boss_check", 72, "boss_result", id="b1", answers=[0], reply="Ja.")
    assert got["inserted"] == []                                    # no chips: nothing goes as inserted


def test_pick_quest_takes_indonesian_translations_with_indonesian_options(engine, nb, learner):
    chat = _german_story(nb, engine, game=True)
    nb["STORE"].chat_settings(chat, learn_correct=False)
    for x in ('Lena nengok. "Zehn Minuten." (Sepuluh menit.) Dia lalu pergi ke Mensa.',
              'Timo ketawa. "Ich habe keine Zeit." (Aku nggak punya waktu.) Terus dia duduk.',
              'Gerald angkat bahu. "Das ist mir egal." (Aku nggak peduli.) Dia buka botolnya.'):
        _reply(nb, chat, x)
    lines = learner._pick_lines(chat)
    assert ("Zehn Minuten.", "Sepuluh menit.") in [(q, tr) for q, tr, _ in lines]
    learner._rng = random.Random(3)
    opts = learner._pick_options("Sepuluh menit.", [x for x in lines if x[1] != "Sepuluh menit."], "de")
    assert opts and "Sepuluh menit." in opts
    assert all(nb["TXT"].lang_of(o) != "en" for o in opts), opts
