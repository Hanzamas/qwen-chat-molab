"""Game mode quality, round 2 (Part B): the word-match gate of every boss (a question that matching words answers is
dropped before the blind solve), the English boss above B1 (two sentence structures, an Indonesian translation, a
reply that asks for a structure and scores 30/25/20/5), the sentence-pattern helper, and the quality test (bosses and
quest rounds made in the background and thrown away, measured per language) with its widget commands."""
import json
import threading
import time

import pytest

import fake_server
from test_game import BOSS, GAME_KEYS, _answer, _reply, _sent, boss_rules
from test_lang import _german_story

KEYS = GAME_KEYS + ("learn_quality_test",)
BOSS_EN = fake_server.GAME_BOSS_EN
CAFE = "Frau Weber stands at the café counter and orders a coffee. The barista looks at you."


@pytest.fixture(autouse=True)
def _fresh(nb, fake):
    S = nb["STORE"]

    def clean():
        for k in KEYS:  # the reader's game state is global: every test starts from zero
            S.meta_set(k, None)
        S.x("DELETE FROM vocab")
    clean()
    yield
    fake["script"].clear()
    fake["match"].clear()
    fake["game"] = False
    clean()


@pytest.fixture()
def learner(nb, engine):
    lr = nb["Learner"](engine, nb["Translator"](engine))
    lr.events = []
    lr.game_listeners.append(lambda cid, ev: lr.events.append((cid, ev)))
    yield lr
    lr.retire()
    lr.tr.retire()


class _First:
    """The learner's random source made plain: choice takes the first, shuffle keeps the order."""

    def random(self):
        return 0.9

    def choice(self, seq):
        return seq[0]

    def shuffle(self, x):
        pass


def _gates(nb):
    return dict((nb["STORE"].meta_get("learn_stats") or {}).get("gates") or {})


def _boss_chat(nb, engine, learner, en=None):
    chat = _german_story(nb, engine, game=True)
    nb["STORE"].chat_settings(chat, learn_correct=False)
    learner.reader_set("de", 12)  # A1: the German boss is at A2
    if en is not None:
        learner.reader_set("en", en)
    _reply(nb, chat, "Frau Weber waves goodbye and leaves the classroom.")
    return chat


def _fix(fake, corrected, natural=None):
    _answer(fake, {"corrected": corrected, "natural": natural or corrected, "natural_tr": "", "natural_id": "",
                   "why": []})


# ---------- the sentence-pattern helper ----------

def test_pattern_hit_runs_the_pattern_on_the_english_sentences(learner):
    hit = learner._pattern_hit
    assert hit("Aku capek. I stayed at home although it was sunny.", "although") == "I stayed at home although it was sunny."
    assert hit("I stayed at home although it was sunny.", "en_although")  # with or without the prefix
    assert hit("Ich bleibe hier. I like tea.", "although") is None
    assert hit('Aku bilang (although it rains) "Ich komme."', "although") is None  # a translation in parentheses
    assert hit("If it rains, we'll stay inside.", "first_cond") and hit("If it rains, we'll stay inside.", "nope") is None
    used = learner._patterns_used(BOSS_EN["text"])
    assert {"en_first_cond", "en_going_to", "en_although"} <= set(used)
    assert learner._patterns_used("I want to go home because I am tired.") == []  # A2 patterns are below B1
    cue = lambda pid: learner._pattern_cue(learner._pattern_of(pid))  # noqa: E731
    assert cue("although") == "'although' or 'even though'"
    assert cue("first_cond") == "'if' and 'will'"
    assert cue("past_perfect") == "'had' + a past participle"
    assert cue("would_like") == "'I'd like' or 'I want to'"
    assert cue("passive") == "the passive" and cue("participle") == "a participle clause"


# ---------- B1. the word-match gate ----------

def test_the_word_matcher_answers_by_shared_content_words(learner):
    words = learner._match_words("Hi, it's Ms Hill. See you in room twelve! We are meeting at the library.")
    assert {"room", "twelve", "meet", "library", "hill"} <= words and not {"it's", "the", "we", "are", "you"} & words
    m = learner._boss_match
    assert m({"options": ["Room twelve", "The office", "At home", "In town"]}, words) == 0
    assert m({"options": ["Classroom 12", "The office", "At home", "In town"]}, words) is None  # said in other words
    assert m({"options": ["Classroom 12", "The meeting", "At home", "In town"]}, words) == 1  # a wrong one matches
    assert m({"options": ["Room twelve", "The library", "At home", "In town"]}, words) == 0
    assert m({"options": ["Room 5", "The library", "At home", "In town"]}, words) is None  # a tie is no answer
    assert m({"options": ["Ms Hill", "Mr Brown", "At home", "In town"]}, words, {"ms", "hill"}) is None  # names aside
    assert learner._stem("meetings") == "meeting" and learner._stem("books") == "book" and learner._stem("goes") == "goe"
    assert learner._stem("bus") == "bus" and learner._stem("walked") == "walk"


def test_a_matchable_question_is_dropped_before_the_blind_solve(engine, nb, fake, learner):
    chat = _boss_chat(nb, engine, learner)
    mensa = {"q": "Where do you meet?", "options": ["In the Mensa", "At the library", "At the station", "At home"],
             "answer": 0}
    five = {**BOSS, "questions": [mensa] + BOSS["questions"][1:] + [
        {"q": "Who is calling?", "options": ["Your teacher", "Your brother", "A doctor", "The landlord"], "answer": 0},
        {"q": "How does she end the message?", "options": ["See you tomorrow", "Good night", "Call me back", "Thanks"],
         "answer": 0}]}
    n = len(fake["log"])
    _answer(fake, five)
    boss_rules(fake, five)
    b = learner.boss(chat, force=True)
    solve = _sent(fake, n + 1)[0]
    assert "answer each question about it" in solve and "Where do you meet?" not in solve and "Who is calling?" in solve
    assert len(fake["log"]) == n + 3 and len(b["questions"]) == 3 and "Where do you meet?" not in [q["q"] for q in b["questions"]]
    assert _gates(nb) == {"boss_match": 1}
    # too many matchable questions: written again with the reason, no blind solve for them, then the friendly error
    words = {**BOSS, "text": "Hallo, hier ist Frau Weber. Wir treffen uns morgen um neun in der Mensa. Bring dein Buch "
                             "und einen Kaffee mit. Bis morgen!",
             "questions": [mensa, {"q": "What should you bring?", "options": ["Buch and Kaffee", "A pen", "Tea", "Milk"],
                                   "answer": 0}, BOSS["questions"][1]]}
    n = len(fake["log"])
    _answer(fake, words)
    _answer(fake, words)
    with pytest.raises(nb["LearnError"], match="could not be made well"):
        learner.boss(chat, force=True)
    assert len(fake["log"]) == n + 2  # two voicemails, no request for their questions
    again = _sent(fake, n + 1)[0]
    assert "Keep to this: questions and options in other words than the message" in again
    assert "each with exactly one right option" not in again
    assert _gates(nb)["boss_match"] == 5 and _gates(nb)["boss_failed"] == 1


def test_a_german_boss_with_english_options_is_unaffected(engine, nb, fake, learner):
    chat = _boss_chat(nb, engine, learner)
    fake["game"] = True
    n = len(fake["log"])
    b = learner.boss(chat, force=True)
    prompt = _sent(fake, n)[0]
    assert '"en": the same message in natural English.' in prompt and '"id"' not in prompt
    assert "structures" not in prompt and "other words than the message" not in prompt and "Indonesian" not in prompt
    assert len(fake["log"]) == n + 3 and len(b["questions"]) == 3 and "boss_match" not in _gates(nb)
    assert b["tr_lang"] == "en" and b["tr"] == b["en"] == fake_server.GAME_BOSS_DE["en"]
    assert "reply_pattern" not in b and b["reply_prompt"] == fake_server.GAME_BOSS_DE["reply_prompt"]


# ---------- B2, B3. the English boss above B1 ----------

def test_an_english_boss_above_b1_needs_two_structures_and_an_indonesian_translation(engine, nb, fake, learner):
    chat = _boss_chat(nb, engine, learner, en=65)  # B1: the boss is at B2
    learner._rng = _First()
    plain = {**BOSS_EN, "text": "Hi, it's your teacher. We check your essay together tomorrow. Meet me in room twelve. "
                                "Don't forget the blue book!"}
    no_id = {**{k: v for k, v in BOSS_EN.items() if k != "id"}, "en": "An English translation."}
    n = len(fake["log"])
    _answer(fake, plain)
    _answer(fake, no_id)
    boss_rules(fake, BOSS_EN)
    with pytest.raises(nb["LearnError"]):  # two tries: neither passes
        learner.boss(chat, lang="en", force=True)
    first, again = _sent(fake, n)[0], _sent(fake, n + 1)[0]
    assert "The player is learning English" in first and "at B2: sentences of 10-20 words" in first
    assert '"id": the same message in natural Indonesian. Everyday Indonesian' in first
    assert "Use at least two of these structures naturally: Third conditional (" in first  # the step band's first
    assert "Questions and options use other words than the message" in first
    titles = "Third conditional, Past perfect, First conditional, A comparison, Going to"
    assert f"Keep to this: at least two of these structures: {titles}." in again
    assert _gates(nb) == {"boss_level": 2, "boss_failed": 1}
    # the third answer passes: two structures, the Indonesian meaning; the word-match gate drops one question
    n = len(fake["log"])
    _answer(fake, no_id)
    _answer(fake, BOSS_EN)
    b = learner.boss(chat, lang="en", force=True)
    assert '"id": the message in Indonesian' in _sent(fake, n + 1)[0]
    assert b["text"] == BOSS_EN["text"] and b["tr"] == BOSS_EN["id"] and b["tr_lang"] == "id" and "en" not in b
    assert len(b["questions"]) == 3 and "Who is calling?" not in [q["q"] for q in b["questions"]]
    assert _gates(nb)["boss_match"] == 1


def test_one_long_sentence_is_fine_above_b1_and_the_frequency_check_stays_below(engine, nb, fake, learner):
    chat = _boss_chat(nb, engine, learner, en=65)
    long = ("Hi, it's your teacher, and I have a lot to say to you today about the essay and about the plans that we "
            "made last week in class. ")
    one = {**BOSS_EN, "text": long + BOSS_EN["text"].split(". ", 1)[1]}
    _answer(fake, one)
    boss_rules(fake, BOSS_EN)
    assert learner.boss(chat, lang="en", force=True)["text"] == one["text"]  # one sentence over 22 words: fine
    n = len(fake["log"])
    _answer(fake, {**one, "text": long + long + "If you come, we'll talk, although I'm going to be busy."})
    _answer(fake, BOSS_EN)
    learner.boss(chat, lang="en", force=True)
    assert "Keep to this: sentences of at most 20 words" in _sent(fake, n + 1)[0]
    # an English boss at B1 (the reader at A2): the frequency check, no structures needed
    learner.reader_set("en", 30)
    rare = {**BOSS_EN, "text": "Hi, it's your teacher. The symposium about photosynthesis is postponed indefinitely. "
                               "Bring your blue book tomorrow, please."}
    simple = {**BOSS_EN, "text": "Hi, it's your teacher. We check your essay together tomorrow. Bring your blue book, "
                                 "please. See you!"}
    n = len(fake["log"])
    _answer(fake, rare)
    _answer(fake, simple)
    b = learner.boss(chat, lang="en", force=True)
    assert "at B1: sentences of 8-15 words" in _sent(fake, n)[0] and "Use at least two of these structures" in _sent(fake, n)[0]
    assert "Keep to this: only the most common everyday words" in _sent(fake, n + 1)[0]
    assert b["text"] == simple["text"]


# ---------- B4. the English boss reply asks for a structure ----------

def test_the_reply_asks_for_a_structure_not_one_of_the_last_builder_patterns(engine, nb, fake, learner):
    chat = _boss_chat(nb, engine, learner, en=65)
    learner._rng = _First()
    q = learner._quests(chat)
    q["recent_en"] = ["en_first_cond", "en_comparative"]
    learner._save_quests(chat, q)
    _answer(fake, BOSS_EN)
    boss_rules(fake, BOSS_EN)
    b = learner.boss(chat, lang="en", force=True)
    pat = learner._pattern_of("going_to")  # the first B1 or B2 pattern that is not recent
    assert b["reply_pattern"] == "en_going_to" and b["reply_example"] == pat["example"]
    assert b["reply_prompt"] == "Answer Frau Weber in English, with 'going to'."
    st = nb["STORE"].meta_get("learn_boss_open")[b["id"]]
    assert st["reply_pattern"] == "en_going_to" and st["tr_lang"] == "id"
    # the reader's band or the step band: at A2 (step B1) only A2 and B1 patterns
    learner._rng = type("R", (), {"choice": staticmethod(lambda seq: seq[-1]), "shuffle": staticmethod(lambda x: None),
                                  "random": staticmethod(lambda: 0.9)})()
    learner.reader_set("en", 30)
    assert learner._boss_reply_pattern(chat, "B1")["band"] in ("A2", "B1")
    assert learner._boss_reply_pattern(chat, "B2")["band"] in ("A2", "B2")


def _open_en(nb, chat, bid, pid="en_although", lang="en"):
    S = nb["STORE"]
    qs = [{"q": q["q"], "options": q["options"], "answer": 0} for q in BOSS_EN["questions"][:3]]
    open_ = S.meta_get("learn_boss_open") or {}
    open_[bid] = {"id": bid, "lang": lang, "kind": "voicemail", "from": "Ms Hill", "text": BOSS_EN["text"],
                  "tr": BOSS_EN["id"], "tr_lang": "id", "questions": qs, "reply_prompt": "Answer her.", "chat_id": chat,
                  "band": "B1", "created": time.time(), **({"reply_pattern": pid} if pid else {})}
    S.meta_set("learn_boss_open", open_)
    return bid


def test_the_english_reply_scores_30_25_20_5(engine, nb, fake, learner):
    chat = _boss_chat(nb, engine, learner, en=65)
    check = learner.boss_check
    _open_en(nb, chat, "b1")
    _fix(fake, "Although I am busy, I will come.")
    r = check("b1", [0, 0, 0], "Although I am busy, I will come.", chat_id=chat)
    assert r["score"] == 100 and r["reply_hit"] is True and r["passed"]
    _open_en(nb, chat, "b2")
    _fix(fake, "Although I am busy, I will come.")
    r = check("b2", [0, 0, 1], "Although I is busy, I will come.", chat_id=chat)
    assert r["score"] == 72 and r["reply_hit"] is True and r["passed"]  # two right need the structure
    _open_en(nb, chat, "b3")
    _fix(fake, "See you tomorrow!")
    r = check("b3", [0, 0, 1], "See you tomorrow!", chat_id=chat)
    assert r["score"] == 67 and r["reply_hit"] is False and not r["passed"]  # English without it: 20
    _open_en(nb, chat, "b4")
    _fix(fake, "Sampai besok!")
    r = check("b4", [0, 0, 1], "Sampai besok!", chat_id=chat)
    assert r["score"] == 52 and r["reply_hit"] is False  # no English: 5
    _open_en(nb, chat, "b5")
    r = check("b5", [0, 0, 0], "", chat_id=chat)
    assert r["score"] == 70 and r["passed"] and r["reply_hit"] is False  # three right pass alone
    assert nb["STORE"].meta_get("learn_boss_done")["b5"]["reply_pts"] == 0
    # an English boss from before (no structure) and the German boss: 30 / 25 / 5 as before
    _open_en(nb, chat, "b6", pid=None)
    _fix(fake, "See you tomorrow!")
    r = check("b6", [0, 0, 1], "See you tomorrow!", chat_id=chat)
    assert r["score"] == 77 and "reply_hit" not in r
    _open_en(nb, chat, "b7", pid="en_although", lang="de")
    _fix(fake, "Ja, bis morgen!", "Alles klar, bis morgen!")
    r = check("b7", [0, 0, 1], "Ja, bis morgen!", chat_id=chat)
    assert r["score"] == 77 and "reply_hit" not in r
    assert learner.BOSS_REPLY == (30.0, 25.0, 5.0) and learner.BOSS_REPLY_EN == (30.0, 25.0, 20.0, 5.0)


# ---------- B5. the quality test ----------

def _qt_chat(nb, engine, learner):
    chat = _german_story(nb, engine, game=True)
    nb["STORE"].chat_settings(chat, learn_correct=False)
    learner.reader_set("de", 12)  # A1: the German boss is at A2
    _reply(nb, chat, CAFE)
    return chat


def test_the_quality_test_measures_and_leaves_nothing_behind(engine, nb, fake, learner, monkeypatch):
    LLM_CLIENT, LLM = nb["LLM_CLIENT"], nb["LLM"]
    S = nb["STORE"]
    chat = _qt_chat(nb, engine, learner)
    fake["game"] = True
    learner._gate("quest_similar")  # the reader's own quality line
    readers = json.dumps(S.meta_get("learn_reader"))
    lanes = []
    real = learner._ask_json
    monkeypatch.setattr(learner, "_ask_json", lambda *a, **k: (lanes.append(LLM_CLIENT.priority()), real(*a, **k))[1])
    learner.events.clear()
    res = learner.quality_test(chat, n=2)
    assert res["running"] is False and res["stopped"] is False and res["done"] == res["total"] == 6
    assert res["n"] == 2 and res["langs"] == ["de", "en"] and res["chat_id"] == chat
    rows = res["rows"]
    assert [(r["kind"], r["lang"]) for r in rows] == [("boss", "de"), ("boss", "en"), ("quest", "de")] * 2
    de, en = rows[0], rows[1]
    assert de["made"] and de["tries"] == 1 and de["step"] == "A2" and de["match"] == 0 and de["solve"] == 0
    assert de["gates"] == {} and de["level"] == [] and de["seconds"] >= 0 and "error" not in de
    assert en["made"] and en["step"] == "B2" and en["match"] == 1 and en["gates"] == {"boss_match": 1}
    q = rows[2]
    assert q["made"] and q["picked"] and not q["template"] and q["candidates"] == 3 and q["title"] == "Order a coffee"
    assert q["reasons"] == [] and q["gates"] == {}
    sm = res["summary"]
    assert sm["de"]["made"] == 2 and sm["de"]["failed"] == 0 and sm["de"]["avg_tries"] == 1.0 and sm["de"]["gates"] == {}
    assert sm["en"]["made"] == 2 and sm["en"]["gates"] == {"boss_match": 2} and "quests" not in sm["en"]
    assert sm["de"]["quests"] == {"rounds": 2, "picked": 2, "template": 0, "none": 0, "avg_candidates": 3.0,
                                  "avg_seconds": sm["de"]["quests"]["avg_seconds"], "gates": {}}
    samples = res["samples"]
    assert [s["lang"] for s in samples] == ["de", "en", "de", "en"]
    assert samples[1]["text"] == BOSS_EN["text"] and samples[1]["tr"] == BOSS_EN["id"] and samples[1]["tr_lang"] == "id"
    assert len(samples[1]["questions"]) == 3 and samples[1]["reply_prompt"].startswith("Answer Frau Weber in English")
    # thrown away: no open boss, no quest, no XP, the reader's quality line as it was; the background lane only
    assert not S.meta_get("learn_boss_open") and learner.quests(chat)["active"] == []
    assert json.dumps(S.meta_get("learn_reader")) == readers and _gates(nb) == {"quest_similar": 1}
    assert not [ev for _, ev in learner.events if ev["type"] in ("xp", "quest_new", "boss_ready", "level_up")]
    assert lanes and set(lanes) == {LLM.BACKGROUND}
    prog = [ev for _, ev in learner.events if ev["type"] == "quality_test"]
    assert [(ev["done"], ev["total"]) for ev in prog] == [(i, 6) for i in range(7)] + [(6, 6)]
    assert prog[-1]["finished"] and prog[-1]["stopped"] is False
    assert learner.game_state(chat)["quality_test"] == {**S.meta_get("learn_quality_test"), "running": False}
    # samples: at most three per language
    fake["game"] = True
    res = learner.quality_test(chat, n=4, langs=["en"])
    assert res["langs"] == ["en"] and [s["lang"] for s in res["samples"]] == ["en"] * 3 and res["total"] == 8


def test_the_quality_test_runs_one_at_a_time_and_stops(engine, nb, fake, learner):
    chat = _qt_chat(nb, engine, learner)
    fake["game"] = True
    with pytest.raises(nb["LearnError"], match="needs a story chat"):
        learner.quality_test_begin(engine.new_chat("chat", "x"))
    plan = learner.quality_test_begin(chat, n=3)
    assert learner.quality_test_state()["running"] is True and learner.quality_test_state()["total"] == 9
    with pytest.raises(nb["LearnError"], match="running already"):
        learner.quality_test(chat, n=1)

    def stop_after_two(cid, ev):
        if ev["type"] == "quality_test" and ev.get("done") == 2 and not ev.get("finished"):
            learner.quality_test_stop()
    learner.game_listeners.append(stop_after_two)
    res = learner.quality_test_run(plan)
    assert res["running"] is False and res["stopped"] is True and res["done"] == 2 and len(res["rows"]) == 2
    assert learner.quality_test_stop()["running"] is False  # nothing runs: no error
    learner.game_listeners.remove(stop_after_two)
    # a stop of the caller ends it too; then a new one may start
    stop = threading.Event()
    stop.set()
    assert learner.quality_test(chat, n=1, stop=stop)["done"] == 0
    assert learner.quality_test(chat, n=1)["done"] == 3


def test_a_new_turn_cancels_an_item_and_it_runs_again(engine, nb, fake, learner, monkeypatch):
    chat = _qt_chat(nb, engine, learner)
    fake["game"] = True
    calls = []
    real = learner._qt_quest

    def turn_once(*a):
        calls.append(1)
        row = real(*a)
        if len(calls) == 1:
            engine.bg_cancel.set()  # a new turn took the slot meanwhile
        return row
    monkeypatch.setattr(learner, "_qt_quest", turn_once)
    res = learner.quality_test(chat, n=1, langs=["de"])
    assert len(calls) == 2 and [r["kind"] for r in res["rows"]] == ["boss", "quest"] and not res["stopped"]
    assert not engine.bg_busy


def test_a_failed_boss_is_a_row_with_its_reasons(engine, nb, fake, learner):
    chat = _qt_chat(nb, engine, learner)
    hard = {**fake_server.GAME_BOSS_DE, "en": ""}
    fake["match"].append({"has": "leaves for the player in a roleplay story", "reply": {"content": json.dumps(hard)}})
    fake["game"] = True
    res = learner.quality_test(chat, n=1, langs=["de"])
    row = res["rows"][0]
    assert not row["made"] and row["tries"] == 2 and row["level"] == ['"en": the message in English']
    assert row["error"].startswith("The boss could not be made well") and row["gates"] == {"boss_level": 2, "boss_failed": 1}
    assert res["summary"]["de"]["failed"] == 1 and res["summary"]["de"]["avg_tries"] == 2.0
    assert res["samples"] == [] and _gates(nb) == {}


# ---------- the widget commands ----------

@pytest.fixture()
def app(nb, engine, learner, monkeypatch):
    a = nb["CHAT_APP"]
    monkeypatch.setattr(a, "engine", engine)
    monkeypatch.setattr(a, "learner", learner)
    monkeypatch.setattr(a, "tr", learner.tr)
    learner.game_listeners.append(a._on_game)
    old = a.w.chat
    a.w.aux = {}
    yield a
    a.w.chat = old


@pytest.fixture()
def auxes(app):
    got = []

    def rec(change):
        got.append(dict(change["new"] or {}))
    app.w.observe(rec, names="aux")
    yield got
    app.w.unobserve(rec, names="aux")


def _wait(cond, timeout=20):
    end = time.time() + timeout
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.03)
    return False


def test_widget_quality_test_answers_then_reports_progress(app, engine, nb, fake, learner, auxes):
    chat = _qt_chat(nb, engine, learner)
    app.w.chat = {"id": chat}
    fake["game"] = True
    gate = threading.Event()
    learner.game_listeners.insert(0, lambda cid, ev: gate.wait(5) if ev.get("type") == "quality_test" and ev.get("done") == 1 else None)
    app._run_command({"action": "quality_test", "req": 31, "rounds": 1})
    first = next(a for a in auxes if a.get("kind") == "quality_test" and a.get("req") == 31)
    assert first["chat_id"] == chat and first["data"]["running"] is True and first["data"]["total"] == 3
    assert _wait(lambda: learner.quality_test_state()["done"] >= 1)
    app._run_command({"action": "quality_test", "req": 32, "rounds": 1})  # one at a time
    second = next(a for a in auxes if a.get("kind") == "quality_test" and a.get("req") == 32)
    assert second["data"] == {"error": "A quality test is running already. Wait for it, or press Stop.", "rounds": 1}
    gate.set()
    assert _wait(lambda: learner.quality_test_state()["running"] is False)
    ev = [a["data"] for a in auxes if a.get("kind") == "game_event" and a["data"].get("type") == "quality_test"]
    assert [(e["done"], e["total"]) for e in ev][-1] == (3, 3) and ev[-1]["finished"]
    assert all(a["chat_id"] == chat for a in auxes if a.get("kind") == "game_event")
    assert _wait(lambda: any(a.get("kind") == "game" and (a["data"].get("quality_test") or {}).get("done") == 3
                             and a["data"]["quality_test"]["running"] is False for a in auxes))
    app._run_command({"action": "quality_test_stop", "req": 33})
    stop = next(a for a in auxes if a.get("kind") == "quality_test" and a.get("req") == 33)
    assert stop["data"]["running"] is False and stop["data"]["done"] == 3 and stop["chat_id"] == chat
    app._run_command({"action": "quality_test", "req": 34, "rounds": "many"})
    bad = next(a for a in auxes if a.get("kind") == "quality_test" and a.get("req") == 34)
    assert bad["data"]["rounds"] == "many" and "number" in bad["data"]["error"]
