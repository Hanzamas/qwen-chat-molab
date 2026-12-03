"""Quality gates of game mode: the word-frequency lists (Freq), how a line's language is found, own words, rarity from the
list, the boss's checks (level, blind solve, guess check, dispute), the quest's checks (repeats, scene, phrases, a
template, "Bad quest", the judge's quote), the story's amount of German for a beginner, hard words, the quality line,
and the widget commands quest_bad and boss_dispute."""
import base64
import json
import re
import threading
import time
import zlib

import pytest

from conftest import wait_idle
from test_game import BOSS, GAME_KEYS, QUEST, _answer, _reply, _sent, _user, _value, boss_rules
from test_lang import _german_story

CAFE = "Frau Weber stands at the café counter and orders. The barista looks at you."
BILL = {"title": "Ask for the bill", "goal": "Ask the barista for the bill in German.", "hint_chunks": ["de_zahlen_bitte"],
        "check": "Any German request for the bill counts.", "reward": "She smiles and brings it."}
TRAIN = {"title": "Buy a train ticket", "goal": "Buy a ticket for the next train at the station.", "hint_chunks": [],
         "check": "Any German try counts.", "reward": "The clerk wishes a good trip."}
BOSS5 = {**BOSS, "questions": BOSS["questions"] + [
    {"q": "Who is calling?", "options": ["Frau Weber", "Your brother", "A doctor", "The landlord"], "answer": 0},
    {"q": "How does she end the message?", "options": ["See you tomorrow", "Good night", "Call me back", "Thanks a lot"],
     "answer": 0}]}
HARD_TEXT = ("Hallo, hier ist Frau Weber. Wir treffen uns morgen um neun in der Bibliothek. Bring bitte dein Heft mit. "
             "Bis morgen!")  # Bibliothek, Heft, bring: 84% everyday words at A2 (90% needed)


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


@pytest.fixture()
def learner(nb, engine):
    lr = nb["Learner"](engine, nb["Translator"](engine))
    lr.events = []
    lr.game_listeners.append(lambda cid, ev: lr.events.append((cid, ev)))
    yield lr
    lr.retire()
    lr.tr.retire()


def _gates(nb):
    return dict((nb["STORE"].meta_get("learn_stats") or {}).get("gates") or {})


def _cafe(nb, engine, fake=None):
    chat = _german_story(nb, engine, game=True)
    nb["STORE"].chat_settings(chat, learn_correct=False)
    _reply(nb, chat, CAFE)
    return chat


# ---------- A. the frequency lists ----------

def test_freq_zipf_rank_and_word_language(nb):
    F = nb["Freq"]
    assert F.zipf("the", "en") == 7.7 and F.zipf("THE", "en") == 7.7 and F.zipf("Regenschirm", "de") == 0.0
    assert F.rank("der", "de") <= 5 and F.rank("Kaffee", "de") == 1218 and F.rank("Regenschirm", "de") is None
    assert F.rank("Kaffee-Tisch", "de") == 1260  # not in the list: its rarest part
    assert F.rank("Kaffee-Regenschirm", "de") is None
    assert [F.word_lang(w) for w in ("Kaffee", "coffee", "saya", "okay", "")] == ["de", "en", "id", "", ""]
    assert F.tokens("Geht's dir gut? 3 E-Mails!") == ["geht's", "dir", "gut", "e-mails"]


def test_freq_coverage_and_rarity(nb):
    F = nb["Freq"]
    assert F.coverage("", "de", 500) == 1.0 and F.coverage("Weber", "de", 500, skip={"Weber"}) == 1.0
    assert F.coverage("der Tisch", "de", 500) == 0.5 and F.coverage(["der", "Tisch"], "de", 2000) == 1.0
    assert F.coverage("der Tisch", "de", 500, known={"Tisch"}) == 1.0     # met in the kit: counts as everyday
    assert F.coverage("Frau Weber Tisch", "de", 500, skip={"Frau Weber"}) == 0.0  # names leave the count
    assert F.rarity("dabei", "de") == ("common", True)
    assert F.rarity("der Tisch", "de") == ("uncommon", True)  # the article does not decide
    assert F.rarity("die Bibliothek", "de") == ("rare", True)
    assert F.rarity("der Regenschirm", "de") == ("rare", False)  # not in the list: not sure
    assert F.rarity("", "de") == ("rare", False)


def test_freq_lists_decode_once_under_a_lock(nb, monkeypatch):
    F = nb["Freq"]
    calls, real = [], zlib.decompress
    blobs = {base64.b85decode(b) for b in nb["FREQ_DATA"].values()}

    def slow(data, *a):
        if data in blobs:
            calls.append(1)
        time.sleep(0.05)
        return real(data, *a)
    monkeypatch.setattr(zlib, "decompress", slow)
    monkeypatch.setattr(F, "_data", None)
    got = []
    threads = [threading.Thread(target=lambda: got.append(F.rank("kaffee", "de"))) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(10)
    assert got == [1218] * 8 and len(calls) == len(nb["FREQ_DATA"]) == 3


# ---------- B. a line's language, own words ----------

def test_lang_of_uses_the_lists_when_stopwords_do_not_decide(nb):
    T = nb["TXT"]
    assert T.lang_of("Kaffee bitte!") == "de"      # no stopword: the words vote
    assert T.lang_of("Hallo!") == "de"
    assert T.lang_of("die coffee is hot") == "en"  # a tie of stopwords: the words decide
    assert T.lang_of("Okay!") == "" and T.lang_of("") == "" and T.lang_of("123") == ""
    assert T.lang_of("Ich habe Hunger.") == "de" and T.lang_of("Aku mau kopi.") == "id"
    assert T.lang_of("The weather is nice today.") == "en"
    assert T.lines_in('She smiles. "Kaffee bitte!" (Coffee, please.) "Okay." "I see."', "de") == ["Kaffee bitte!"]


def test_own_words_count_words_the_lists_put_in_the_language(nb):
    own = nb["Learner"].own_words
    assert own("Aku beli Brot dan Milch.", "de") == 2  # Brot, Milch: German by the lists
    assert own("Aku pesan Kaffee.", "de") == 1
    assert own("I want Brot.", "de") == 1
    assert own("Aku bilang okay.", "de") == 0 and own("Aku duduk di sebelahnya dan senyum.", "de") == 0
    assert own("I sit down next to her.", "de") == 0
    # the story's names are no vocabulary: "Weber" reads as German to the lists, but it is a character
    assert own("Aku ketemu Weber.", "de") == 1
    assert own("Aku ketemu Weber.", "de", names={"weber"}) == 0
    assert own('"Hallo Weber, ich bin Hanz."', "de", names={"weber", "hanz"}) == 3


# ---------- C. rarity ----------

def test_rarity_merge_of_the_model_and_the_list(nb, learner):
    m = learner._rarity_merge
    assert m("halt", "de", "epic") == "epic" and m("die Bibliothek", "de", "epic") == "epic"  # epic: the model's
    assert m("dabei", "de", "rare") == "common" and m("der Tisch", "de", "") == "uncommon"     # the list's
    assert m("der Regenschirm", "de", "uncommon") == "uncommon"                              # not listed: the model's
    assert m("die Bibliothek", "de", "") == "rare" and m("die Bibliothek", "de", "legendary") == "rare"  # list sure
    assert m("der Regenschirm", "de", "") == ""                                              # nobody knows
    assert _gates(nb) == {"rarity_list": 4}


def test_fill_rarity_asks_once_for_all_cards(engine, nb, fake, learner):
    chat = _german_story(nb, engine, game=True)
    for term in ("der Regenschirm", "die Bibliothek", "dabei"):
        engine.vocab_add(term, "x", lang="de")
    n = len(fake["log"])
    # the batch is newest first: dabei, die Bibliothek, der Regenschirm
    _answer(fake, {"items": [{"n": 1, "rarity": "rare"}, {"n": 2, "rarity": ""}, {"n": 3, "rarity": "uncommon"}]})
    assert learner.fill_rarity() == 3 and len(fake["log"]) == n + 1
    assert "1. dabei" in _sent(fake, n)[0] and "3. der Regenschirm" in _sent(fake, n)[0]
    got = {r["term"]: r["rarity"] for r in nb["STORE"].q("SELECT term, rarity FROM vocab")}
    assert got == {"dabei": "common", "die Bibliothek": "rare", "der Regenschirm": "uncommon"}
    assert _gates(nb) == {"rarity_list": 2} and chat


# ---------- D. the boss ----------

def _boss_chat(nb, engine, learner):
    chat = _german_story(nb, engine, game=True)
    learner.reader_set("de", 12)  # A1: the boss is at A2
    _reply(nb, chat, "Frau Weber waves goodbye and leaves the classroom.")
    return chat


def test_boss_asks_five_and_keeps_three_that_are_not_guessable(engine, nb, fake, learner):
    chat = _boss_chat(nb, engine, learner)
    n = len(fake["log"])
    _answer(fake, BOSS5)
    boss_rules(fake, BOSS5, guessable=("Who is calling?", "How does she end the message?"))
    b = learner.boss(chat, force=True)
    assert "exactly 5 questions" in _sent(fake, n)[0] and "most common everyday words" in _sent(fake, n)[0]
    solve, guess = _sent(fake, n + 1)[0], _sent(fake, n + 2)[0]
    assert "answer each question about it" in solve and BOSS["text"] in solve and '"answer"' not in solve
    assert "cannot hear" in guess and BOSS["text"] not in guess
    assert len(fake["log"]) == n + 3
    assert [q["q"] for q in b["questions"]] == ["Where do you meet?", "When?", "What should you bring?"]
    assert _gates(nb) == {"boss_guessable": 2}


def test_boss_drops_a_question_the_blind_solve_answers_otherwise(engine, nb, fake, learner):
    chat = _boss_chat(nb, engine, learner)
    _answer(fake, BOSS5)
    boss_rules(fake, BOSS5, wrong=("When?",), guessable=("Who is calling?",))
    b = learner.boss(chat, force=True)
    assert [q["q"] for q in b["questions"]] == ["Where do you meet?", "What should you bring?",
                                                "How does she end the message?"]
    assert _gates(nb) == {"boss_wrong_key": 1, "boss_guessable": 1}
    assert all(q["options"][q["answer"]] == next(x for x in BOSS5["questions"] if x["q"] == q["q"])["options"][0]
               for q in b["questions"])  # the key follows the shuffle


def test_boss_level_check_asks_again_with_the_reason(engine, nb, fake, learner):
    chat = _boss_chat(nb, engine, learner)
    n = len(fake["log"])
    dup = {"q": "Which room?", "options": ["In the Mensa", "in the mensa!", "At home", "At school"], "answer": 0}
    _answer(fake, {**BOSS5, "text": HARD_TEXT})
    _answer(fake, {**BOSS5, "questions": BOSS5["questions"] + [dup]})
    boss_rules(fake, BOSS5)
    b = learner.boss(chat, force=True)
    again = _sent(fake, n + 1)[0]
    assert "The last try did not work. Keep to this: only the most common everyday words" in again
    assert b["text"] == BOSS["text"] and len(b["questions"]) == 3 and len(fake["log"]) == n + 4
    assert _gates(nb) == {"boss_level": 1, "boss_options": 1}


def test_boss_gives_up_after_two_generations_with_a_friendly_error(engine, nb, fake, learner):
    chat = _boss_chat(nb, engine, learner)
    n = len(fake["log"])
    _answer(fake, {**BOSS5, "text": "Hi, this is Frau Weber. We meet tomorrow at nine.", "en": ""})
    _answer(fake, {**BOSS5, "text": HARD_TEXT})
    with pytest.raises(nb["LearnError"], match=r"^The boss could not be made well this time\. Try again in a minute\.$"):
        learner.boss(chat, force=True)
    assert '"en": the message in English' in _sent(fake, n + 1)[0] and "only in German" in _sent(fake, n + 1)[0]
    assert len(fake["log"]) == n + 2 and _gates(nb) == {"boss_level": 2, "boss_failed": 1}
    # questions the voicemail does not answer: written again once, then the same error
    n = len(fake["log"])
    _answer(fake, BOSS5)
    _answer(fake, BOSS5)
    boss_rules(fake, BOSS5, wrong=("Where do you meet?", "When?", "What should you bring?"))
    with pytest.raises(nb["LearnError"]):
        learner.boss(chat, force=True)
    assert len(fake["log"]) == n + 4  # two voicemails, each solved blind once (no guess check: too few left)
    assert "each with exactly one right option" in _sent(fake, n + 2)[0]
    assert _gates(nb)["boss_wrong_key"] == 6 and _gates(nb)["boss_failed"] == 2
    assert not nb["STORE"].meta_get("learn_boss_open")


def test_boss_dispute_rescores_once_per_question_and_passes(engine, nb, fake, learner):
    chat = _boss_chat(nb, engine, learner)
    S = nb["STORE"]
    _answer(fake, BOSS)
    boss_rules(fake)
    b = learner.boss(chat, force=True)
    wrong = [(q["answer"] + 1) % 4 for q in b["questions"]]
    res = learner.boss_check(b["id"], wrong, "")
    assert res["score"] == 0 and not res["passed"]
    r = learner.boss_dispute(b["id"], 0)
    assert r["score"] == 23 and not r["passed"] and r["right"] == [True, False, False] and r["disputed"] == [0]
    with pytest.raises(nb["LearnError"], match="counts as right already"):
        learner.boss_dispute(b["id"], 0)
    with pytest.raises(nb["LearnError"], match="not in this boss"):
        learner.boss_dispute(b["id"], 5)
    with pytest.raises(nb["LearnError"], match="not in this boss"):
        learner.boss_dispute(b["id"], "x")
    with pytest.raises(nb["LearnError"], match="no longer there"):
        learner.boss_dispute("b-gone", 0)
    assert learner.boss_dispute(b["id"], 1)["score"] == 47
    learner.events.clear()
    r = learner.boss_dispute(b["id"], 2)
    assert r["score"] == 70 and r["passed"] and r["band_before"] == "A1" and r["band_after"] == "A2"
    assert r["disputed"] == [0, 1, 2] and "boss_passed" in [ev["type"] for _, ev in learner.events]
    assert _value(learner) == pytest.approx(30.1)  # the start of A2, then +5
    hist = S.meta_get("learn_boss")["de"]["history"][-1]
    assert hist["id"] == b["id"] and hist["score"] == 70 and hist["passed"] and hist["disputed"]
    st = learner.boss_status("de")
    assert not st["ready"] and st["next_at"] is None and st["band"] == "A2" and not st["full"]
    bad = S.meta_get("learn_bad")
    assert [x["kind"] for x in bad] == ["boss_answer"] * 3 and bad[0]["text"].startswith(b["questions"][0]["q"])
    assert _gates(nb)["boss_dispute"] == 3
    # the last three results are kept
    for i in range(4):
        learner._boss_done_set(f"bx{i}", {"at": time.time() + i, "right": [False]})
    assert sorted(S.meta_get("learn_boss_done")) == ["bx1", "bx2", "bx3"]


# ---------- E. quests ----------

def test_quest_repeats_and_other_scenes_are_skipped_and_phrases_checked(engine, nb, fake, learner):
    chat = _cafe(nb, engine)
    n = len(fake["log"])
    _answer(fake, {"quests": [TRAIN, {**BILL, "hint_chunks": ["de_nope", "de_mitnehmen", "de_bitte", "de_bitte"]}]})
    q = learner.quest_new(chat)
    prompt = _sent(fake, n)[0]
    assert "Make three different small quests" in prompt and '{"quests": [' in prompt and "Not one of these" not in prompt
    assert q["title"] == "Ask for the bill" and q["hint_chunks"] == ["de_bitte"]  # unknown and A1 phrases dropped
    assert _gates(nb) == {"quest_off_scene": 1}
    n = len(fake["log"])
    _answer(fake, {"quests": [BILL, {**QUEST, "hint_chunks": []}]})
    q2 = learner.quest_new(chat)
    assert "Not one of these (the player had them lately): Ask for the bill" in _sent(fake, n)[0]
    assert q2["title"] == "Order a coffee"  # the repeat is skipped
    kit = {c["id"]: c for c in nb["GAME_CHUNKS"]["de"]}
    assert 1 <= len(q2["hint_chunks"]) <= 2  # an A0 reader gets phrases that fit the goal
    assert all("cafe" in kit[h]["tags"] and kit[h]["band"] == "A0" for h in q2["hint_chunks"])
    assert _gates(nb) == {"quest_off_scene": 1, "quest_similar": 1}


def test_quest_template_when_nothing_passes_and_none_when_cancelled(engine, nb, fake, learner):
    chat = _cafe(nb, engine)
    stop = threading.Event()
    stop.set()
    _answer(fake, {"quests": [TRAIN]})
    assert learner.quest_new(chat, stop=stop) is None and learner.quests(chat)["active"] == []
    fake["script"].clear()
    _answer(fake, {"quests": [TRAIN]})
    t = learner.quest_new(chat)
    assert t["template"] is True and t["title"] == "Use a phrase" and t["reward"] == "They react warmly and the scene goes on."
    assert re.fullmatch(r'Say ".+" to someone in this scene\.', t["goal"])
    assert t["check"] == "The player uses this phrase or something close to it in German."
    kit = {c["id"]: c for c in nb["GAME_CHUNKS"]["de"]}
    assert len(t["hint_chunks"]) == 1 and kit[t["hint_chunks"][0]]["band"] == "A0"
    assert f'"{kit[t["hint_chunks"][0]]["text"]}"' in t["goal"]
    _answer(fake, {"oops": 1})
    t2 = learner.quest_new(chat)
    assert t2["template"] and t2["goal"] != t["goal"]  # another phrase
    assert _gates(nb) == {"quest_off_scene": 1, "quest_template": 2}


def test_quest_bad_drops_remembers_and_makes_a_new_one(engine, nb, fake, learner):
    chat = _cafe(nb, engine)
    S = nb["STORE"]
    _answer(fake, QUEST)
    q = learner.quest_new(chat)
    value = _value(learner)
    n = len(fake["log"])
    _answer(fake, {"quests": [QUEST, BILL]})
    res = learner.quest_bad(chat, q["id"])
    assert "Not one of these (the player had them lately): Order a coffee" in _sent(fake, n)[0]
    assert res["quest"]["title"] == "Ask for the bill"
    assert [x["id"] for x in res["quests"]["active"]] == [res["quest"]["id"]] and _value(learner) == value
    assert res["quests"]["recent"][-1]["kind"] == "bad" and res["quests"]["recent"][-1]["title"] == "Order a coffee"
    bad = S.meta_get("learn_bad")
    assert bad[-1]["kind"] == "quest" and bad[-1]["text"] == "Order a coffee: Order a coffee at the counter in German."
    assert _gates(nb) == {"quest_bad": 1, "quest_similar": 1}
    with pytest.raises(nb["LearnError"]):
        learner.quest_bad(chat, "q-gone")
    # only the last 20 are kept
    for i in range(25):
        learner._remember_bad("quest", f"q{i}")
    assert [x["text"] for x in S.meta_get("learn_bad")] == [f"q{i}" for i in range(5, 25)]


def test_quest_judge_needs_a_quote_from_the_message(engine, nb, fake, learner):
    chat = _cafe(nb, engine)
    _answer(fake, QUEST)
    q = learner.quest_new(chat)
    uid = _user(nb, chat, '"Einen Kaffee, bitte!" Aku senyum ke barista.')
    for quote in ({}, {q["id"]: "Zwei Tee, bitte"}, {q["id"]: "Aku senyum ke barista"}):
        _answer(fake, {"done": [q["id"]], "quote": quote, "why": {q["id"]: "Nice!"}})
        assert learner.quest_judge(chat, uid) == {"done": [], "why": {}}
    assert learner.quests(chat)["active"][0]["id"] == q["id"] and _gates(nb) == {"judge_no_quote": 3}
    _answer(fake, {"done": [q["id"]], "quote": {q["id"]: "einen KAFFEE bitte"}, "why": {q["id"]: "Nice!"}})
    assert learner.quest_judge(chat, uid) == {"done": [q["id"]], "why": {q["id"]: "Nice!"}}
    ok = learner._quote_ok
    msg = '"Einen Kaffee, bitte!" Aku senyum.'
    assert ok("Einen Kaffee, bitte", msg, "de") and ok("Einen Kaffee bitte!!", msg, "de")
    assert not ok("einen Kaffee bitte sehr", msg, "de")  # 3 of 4 words: under 80%
    assert not ok("Kaffee einen bitte", msg, "de")       # out of order
    assert not ok("coffee please", "I say coffee please.", "de")  # in the message, but no German word
    assert not ok("", msg, "de")


# ---------- F. the story's amount of German for a beginner ----------

A0_MUCH = ('Frau Weber looks up from her desk and smiles at you. "Hallo!" (Hello!) She points at the empty chair next to '
           'her. "Setz dich, bitte." (Sit down, please.) Then she taps the book on the table. "Das ist neu." (This is '
           'new.) She waits for a moment. "Wie geht es dir heute?" (How are you today?)')
A0_WAY = ('Frau Weber looks up from her desk and smiles at you. "Ich habe heute leider keine Zeit, weil ich noch arbeiten '
          'muss." (Sadly I have no time today, because I still have to work.) She closes her bag and waits by the door.')
A0_GOOD = ('Frau Weber looks up from her desk and smiles at you. "Hallo!" (Hello!) She closes her bag and says she has to '
           'work today, then waits by the door.')


def _flags(engine, chat):
    return {f["kind"]: f["text"] for f in engine.display(chat)["items"][-1].get("flags") or []}


def test_story_with_too_much_german_for_the_reader_is_flagged_and_noted(engine, nb, fake):
    chat = _german_story(nb, engine, game=True)
    S = nb["STORE"]
    S.chat_settings(chat, learn_correct=False)
    fake["script"].append({"content": A0_MUCH})
    engine.send(chat, "I wait.")
    wait_idle(engine)
    flags = _flags(engine, chat)
    assert "lang_much" in flags and "Too much German for a reader at A0" in flags["lang_much"]
    assert "4 lines (at most 3)" in flags["lang_much"] and "a line of 5 words (at most 4)" in flags["lang_much"]
    assert "lang_short" not in flags
    fix = S.chat(chat)["settings"]["lang_fix"]["text"]
    assert ("The previous turn had too much German for a reader at A0: at most 3 short German phrases of 1-4 everyday "
            "words; say everything else in English.") in fix
    assert _gates(nb) == {"story_too_much_german": 1} and fake["script"] == []
    n = len(fake["log"])
    fake["script"].append({"content": A0_GOOD})
    engine.send(chat, "I nod.")
    wait_idle(engine)
    assert "at most 3 short German phrases" in json.dumps(fake["log"][n], ensure_ascii=False)
    assert "lang_much" not in _flags(engine, chat)


def test_far_too_much_german_is_rewritten_once(engine, nb, fake, monkeypatch):
    monkeypatch.setenv("QCHAT_LANG_REWRITE", "1")
    chat = _german_story(nb, engine, game=True)
    S = nb["STORE"]
    S.chat_settings(chat, learn_correct=False)
    fake["script"] += [{"content": A0_WAY}, {"content": A0_GOOD}]
    n = len(fake["log"])
    engine.send(chat, "I wait.")
    wait_idle(engine, 60)
    last = engine.display(chat)["items"][-1]
    assert last["content"] == A0_GOOD and last["swipe"] == [2, 2]
    assert "far too much German for the reader, who is at A0" in json.dumps(fake["log"][n + 1], ensure_ascii=False)
    assert any("Too much German for your level" in t["text"] for t in engine.events.of("toast"))
    assert not S.chat(chat)["settings"].get("lang_fail")
    # the guard of the language rewrite: after two failed rewrites, flagged only
    S.chat_settings(chat, lang_fail=2)
    fake["script"] += [{"content": A0_WAY}, {"content": "unused"}]
    engine.send(chat, "I wait.")
    wait_idle(engine, 60)
    assert fake["script"] == [{"content": "unused"}] and "lang_much" in _flags(engine, chat)
    fake["script"].clear()


def test_no_gate_outside_game_mode_or_above_a2_and_no_fight_with_too_short(engine, nb, fake, learner):
    R = nb["Reader"]
    for band, (_, words, _) in R.LIMITS.items():
        assert R.SIZES[band][1] <= words  # a line as long as the story is asked for always passes
        assert R.amount(["Ja " * R.SIZES[band][1]], "de", band) is None
    assert R.amount(["Hallo!"] * 4, "de", "A0")["why"] == ["4 lines (at most 3)"]
    assert R.amount(["Hallo!"] * 7, "de", "A0")["way_over"]
    assert R.amount(["Hallo Frau Weber!"], "de", "A0", skip={"frau", "weber"}) is None
    assert R.amount(["Die Bibliothek und das Heft"], "de", "A1")["coverage"] < R.COVER
    assert R.amount(["Ich habe heute leider keine Zeit"], "de", "B1") is None
    assert R.amount([], "de", "A0") is None
    off = _german_story(nb, engine)  # game mode off
    nb["STORE"].chat_settings(off, learn_correct=False)
    fake["script"].append({"content": A0_MUCH})
    engine.send(off, "I wait.")
    wait_idle(engine)
    assert "lang_much" not in _flags(engine, off)
    chat = _german_story(nb, engine, game=True)
    nb["STORE"].chat_settings(chat, learn_correct=False)
    learner.reader_set("de", 15)  # A1: lines of 3-6 words
    fake["script"].append({"content": 'Frau Weber smiles at you. "Ich habe heute keine Zeit." (I have no time today.) She '
                                      'points at the door. "Wir gehen jetzt nach Hause." (We are going home now.)'})
    engine.send(chat, "I wait.")
    wait_idle(engine)
    flags = _flags(engine, chat)
    assert "lang_much" not in flags and "lang_short" not in flags
    assert "story_too_much_german" not in _gates(nb)


# ---------- G. hard words ----------

def test_hard_words_drop_what_the_list_knows_as_common(engine, nb, fake, learner):
    chat = _german_story(nb, engine)
    text = "The inscrutable timetable made her happy at the house, notwithstanding the rain."
    _answer(fake, {"hard": [{"word": "inscrutable", "id": "susah dimengerti"}, {"word": "happy", "id": "senang"},
                            {"word": "the house", "id": "rumah"}, {"word": "notwithstanding", "id": "meskipun"},
                            {"word": "inscrutable timetable", "id": "jadwal aneh"}]})
    got = learner._hard_words(learner._ctx(chat), text, threading.Event())
    assert [x["word"] for x in got] == ["inscrutable", "notwithstanding", "inscrutable timetable"]
    assert _gates(nb) == {"hard_word_dropped": 2}


# ---------- H. the quality line, and the widget ----------

def test_game_state_has_the_quality_line_and_what_was_marked_bad(engine, nb, learner):
    chat = _german_story(nb, engine, game=True)
    st = learner.game_state(chat)
    assert st["quality"] == {} and st["bad"] == []
    learner._gate("quest_similar", 2)
    learner._gate("boss_wrong_key")
    learner._gate("judge_no_quote", 0)
    learner._remember_bad("quest", "Order a coffee: ...")
    st = learner.game_state(chat)
    assert st["quality"] == {"quest_similar": 2, "boss_wrong_key": 1}
    assert [x["kind"] for x in st["bad"]] == ["quest"] and st["bad"][0]["at"]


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


def _wait(cond, timeout=10):
    end = time.time() + timeout
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.03)
    return False


def _run(app, auxes, action, req, kind=None, **payload):
    app._run_command({"action": action, "req": req, **payload})
    kind = kind or action
    hit = lambda: [a for a in auxes if a.get("kind") == kind and a.get("req") == req]  # noqa: E731
    assert _wait(lambda: hit()), [(a.get("kind"), a.get("req")) for a in auxes]
    return hit()[-1]


def test_widget_quest_bad_answers_with_the_new_quest_then_a_fresh_panel(app, engine, nb, fake, learner, auxes,
                                                                        monkeypatch):
    LLM_CLIENT, LLM = nb["LLM_CLIENT"], nb["LLM"]
    chat = _cafe(nb, engine)
    app.w.chat = {"id": chat}
    _answer(fake, QUEST)
    q = _run(app, auxes, "quest_new", 51, "quest")["data"]
    seen = []
    real = learner.quest_new
    monkeypatch.setattr(learner, "quest_new", lambda *a, **k: (seen.append(LLM_CLIENT.priority()), real(*a, **k))[1])
    auxes.clear()
    _answer(fake, {"quests": [BILL]})
    a = _run(app, auxes, "quest_bad", 52, "quest", qid=q["id"])
    assert a["chat_id"] == chat and a["data"]["title"] == "Ask for the bill" and a["data"]["replaced"] == q["id"]
    i = auxes.index(a)
    assert _wait(lambda: any(x["kind"] == "game" for x in auxes[i + 1:]))
    g = next(x for x in auxes[i + 1:] if x["kind"] == "game")["data"]
    assert [x["title"] for x in g["quests"]["active"]] == ["Ask for the bill"] and g["quality"] == {"quest_bad": 1}
    assert g["bad"][-1]["kind"] == "quest" and seen == [LLM.ASKED]
    a = _run(app, auxes, "quest_bad", 53, "quest", qid="q-gone")
    assert a["data"] == {"error": "That quest is no longer there.", "qid": "q-gone"} and a["chat_id"] == chat
    a = _run(app, auxes, "quest_bad", 54, "quest")
    assert a["data"]["error"].startswith("TypeError") and a["data"]["qid"] == ""


def test_widget_boss_dispute_answers_boss_result(app, engine, nb, fake, learner, auxes):
    chat = _boss_chat(nb, engine, learner)
    app.w.chat = {"id": chat}
    _answer(fake, BOSS)
    boss_rules(fake)
    b = learner.boss(chat, force=True)
    learner.boss_check(b["id"], [(q["answer"] + 1) % 4 for q in b["questions"]], "")
    a = _run(app, auxes, "boss_dispute", 61, "boss_result", id=b["id"], qi=1)
    assert a["chat_id"] == chat and a["data"]["id"] == b["id"] and a["data"]["disputed"] == [1]
    assert a["data"]["score"] == 23 and a["data"]["right"] == [False, True, False]
    a = _run(app, auxes, "boss_dispute", 62, "boss_result", id=b["id"], qi=1)
    assert a["data"] == {"error": "That answer counts as right already.", "id": b["id"], "qi": 1}
    a = _run(app, auxes, "boss_dispute", 63, "boss_result")
    assert a["data"]["error"].startswith("TypeError") and a["data"]["id"] == "" and a["data"]["qi"] == ""
    g = _run(app, auxes, "game", 64)["data"]
    assert g["quality"]["boss_dispute"] == 1 and g["bad"][-1]["kind"] == "boss_answer"
