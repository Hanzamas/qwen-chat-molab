"""Game mode, the English track (chat setting learn_game_en, on by default in a game-mode story in another language):
XP for the reader's own English (a mixed message feeds both languages), builder quests made and judged without the
model from the sentence patterns of the phrase kit, Rebuild (the reader's own corrected sentences in pieces), talk XP
from shadowing, and the English boss."""
import re

import pytest

from test_game import GAME_KEYS, QUEST, _answer, _sent, boss_rules
from test_lang import _german_story


@pytest.fixture(autouse=True)
def _fresh(nb, fake):
    S = nb["STORE"]

    def clean():
        for k in GAME_KEYS:  # the reader's game state is global: every test starts from zero
            S.meta_set(k, None)
        S.x("DELETE FROM vocab")
    clean()
    yield
    fake["script"].clear()
    fake["match"].clear()
    clean()


@pytest.fixture()
def learner(nb, engine):
    lr = nb["Learner"](engine, nb["Translator"](engine))
    lr.events = []
    lr.game_listeners.append(lambda cid, ev: lr.events.append((cid, ev)))
    yield lr
    lr.retire()
    lr.tr.retire()


class _Rng:
    """A stand-in for the learner's random source: random() gives `r`, choice the first, shuffle reverses."""

    def __init__(self, r=0.9):
        self.r = r

    def random(self):
        return self.r

    def choice(self, seq):
        return seq[0]

    def shuffle(self, x):
        x.reverse()


def _evs(lr, kind=None):
    return [ev for _, ev in lr.events if kind is None or ev["type"] == kind]


def _user(nb, chat, text, inserted=None, correction=None):
    S = nb["STORE"]
    meta = {"typed": text}
    if inserted:
        meta["inserted"] = inserted
    if correction:
        meta["correction"] = correction
    return S.add_message(chat, S.chat(chat)["head_id"], "user", text, meta=meta)


def _play(nb, learner, chat, text, inserted=None):
    uid = _user(nb, chat, text, inserted)
    learner._game_player(chat, uid)
    return uid


def _english_story(nb, engine):
    C = nb["CARDS"]
    world = C.save(None, "world", {"name": "London", "realworld": "tidak"})
    sc = C.save(None, "scenario", {"title": "Class", "start_time": "2026-09-01 09:00", "start_location": "Room",
                                   "opening": "Ms Hill walks in."})
    persona = C.save(None, "persona", {"name": "Hanz", "skill_levels": [["Bahasa Inggris", 55]]})
    hill = C.save(None, "character", {"name": "Ms Hill"})
    style = C.save(None, "style", {"narration_lang": "English", "target_lang": "en", "paragraphs": "1-2",
                                   "sentences": "2-4"})
    gm = C.save(None, "gm", {"format": "prosa"})
    chat = engine.start_story({"world": world, "scenario": sc, "persona": persona, "character": [hill], "gm": gm,
                               "style": style})
    nb["STORE"].chat_settings(chat, learn_game=True)
    return chat


def _no_old_corrections(nb):
    """Rebuild takes the reader's corrected sentences from every chat: those of earlier tests out of the way."""
    S = nb["STORE"]
    for r in S.q("SELECT id, meta FROM messages WHERE meta LIKE ?", ('%"correction"%',)):
        meta = {k: v for k, v in (S.msg(r["id"])["meta"] or {}).items() if k != "correction"}
        S.update_message(r["id"], meta=meta)


def _fix(text, natural=None, natural_id=""):
    return {"lang": "en", "ok": True, "original": text, "corrected": text, "natural": natural or text,
            "natural_tr": "", "natural_id": natural_id, "why": [], "diff": []}


def _order(chunks, right):
    """The indexes of `chunks` that put them in the order of `right` (alike pieces: the first one free)."""
    used, out = set(), []
    for piece in right:
        i = next(j for j, c in enumerate(chunks) if c == piece and j not in used)
        used.add(i)
        out.append(i)
    return out


# ---------- the setting ----------

def test_the_english_track_is_on_by_default_beside_another_language(engine, nb, learner):
    R = nb["Reader"]
    chat = _german_story(nb, engine, game=True)
    c = nb["PROMPT"].ctx(chat)
    assert R.en_on(c) and learner._track_on(chat, "en") and learner._track_on(chat, "de")
    st = learner.game_state(chat)
    assert st["en_on"] is True and set(st["readers"]) == {"de", "en"} and set(st["bosses"]) == {"de", "en"}
    assert st["readers"]["en"]["band"] == "B1" and st["readers"]["en"]["stars"] == 2 and st["reader"]["lang"] == "de"
    assert st["bosses"]["en"] == learner.boss_status("en") and st["boss"] == learner.boss_status("de")
    st = learner.game_set(chat, True, en=False)
    assert st["en_on"] is False and nb["STORE"].chat(chat)["settings"]["learn_game_en"] is False
    assert not learner._track_on(chat, "en") and learner._track_on(chat, "de")
    assert learner.game_set(chat, True, en=True)["en_on"] is True
    assert learner.game_set(chat, False)["en_on"] is False  # game mode off: no track either
    assert nb["STORE"].chat(chat)["settings"]["learn_game_en"] is True  # the switch itself stays
    off = _german_story(nb, engine)  # game mode off
    assert not R.en_on(nb["PROMPT"].ctx(off)) and not learner._track_on(off, "en")
    en = _english_story(nb, engine)  # the story is in English: the story's own game, no second track
    assert not R.en_on(nb["PROMPT"].ctx(en)) and learner._track_on(en, "en") and not learner._track_on(en, "de")
    assert learner.game_state(en)["en_on"] is False


# ---------- XP for English ----------

def test_a_mixed_message_gives_xp_to_both_languages(engine, nb, fake, learner):
    chat = _german_story(nb, engine, game=True)
    text = 'I walk to the counter and say "Einen Kaffee, bitte."'
    n_de, n_en = learner.own_words(text, "de"), learner.own_words(text, "en")
    assert n_de == 3 and n_en >= 6
    uid = _play(nb, learner, chat, text)
    gains = {ev["lang"]: ev["gain"] for ev in _evs(learner, "xp")}
    assert gains == {"de": pytest.approx(0.05 * n_de), "en": pytest.approx(min(0.5, 0.05 * n_en))}
    de, en = learner.reader("de")["value"], learner.reader("en")["value"]
    assert de == pytest.approx(5 + 0.05 * n_de) and en == pytest.approx(55 + min(0.5, 0.05 * n_en))
    # the correction says ok: +0.2 to each language of the message
    _answer(fake, {"corrected": text, "natural": text, "natural_tr": "", "natural_id": "", "why": []})
    fix = learner.correct(chat, uid)
    assert fix["ok"] and fix["lang"] == "de"
    assert learner.reader("de")["value"] == pytest.approx(de + 0.2) and learner.reader("en")["value"] == pytest.approx(en + 0.2)
    # inserted text is not the reader's own
    learner.events.clear()
    _play(nb, learner, chat, "I want to sit near the window.", inserted=["I want to sit near the window."])
    assert not _evs(learner, "xp")
    # the English track off: English words count for nothing (as before game mode)
    nb["STORE"].chat_settings(chat, learn_game_en=False)
    learner.events.clear()
    uid = _play(nb, learner, chat, text)
    assert {ev["lang"] for ev in _evs(learner, "xp")} == {"de"}
    _answer(fake, {"corrected": text, "natural": text, "natural_tr": "", "natural_id": "", "why": []})
    learner.events.clear()
    learner.correct(chat, uid)
    assert [ev["lang"] for ev in _evs(learner, "xp")] == ["de"]


def test_an_english_line_in_a_german_story_gets_english_xp_alone(engine, nb, fake, learner):
    chat = _german_story(nb, engine, game=True)
    text = "I'm sorry, I don't understand the question."
    uid = _play(nb, learner, chat, text)
    assert [ev["lang"] for ev in _evs(learner, "xp")] == ["en"]
    _answer(fake, {"corrected": text, "natural": text, "natural_tr": "", "natural_id": "", "why": []})
    learner.events.clear()
    assert learner.correct(chat, uid)["lang"] == "en"
    xp = _evs(learner, "xp")
    assert [(ev["lang"], ev["gain"], ev["reason"]) for ev in xp] == [("en", pytest.approx(0.2), "right first time")]


# ---------- builder quests ----------

PAIRS = {  # pattern: (a sentence with it, a sentence without it)
    "because": ("I open the window because it is hot.", "I open the window. It is hot."),
    "so": ("It was late, so we took a taxi.", "I am so tired."),
    "but": ("I like coffee, but I don't like tea.", "I like coffee and tea."),
    "when": ("When I see her, I always smile.", "When do you open?"),
    "there_is": ("There are two cups on the table.", "The cups are over there."),
    "would_like": ("I'd like to order a coffee, please.", "I like coffee."),
    "have_to": ("I have to go to class now.", "I have a dog."),
    "past_time": ("I met him two days ago.", "I meet him every day."),
    "polite": ("Could you help me with my bag, please?", "You can sit here."),
    "too_enough": ("The bag is too heavy to carry.", "The bag is heavy too."),
    "first_cond": ("If it rains, we'll stay inside.", "If I were you, I would wait."),
    "comparative": ("This café is cheaper than the one on the corner.", "This café is cheap."),
    "going_to": ("I'm going to ask her about the exam.", "I am going to the station."),
    "present_perfect": ("I have never seen this place before.", "I have a dog."),
    "used_to": ("I used to live in Jakarta.", "I'm used to the noise."),
    "relative": ("That's the woman who sold me the ticket.", "Who sold you the ticket?"),
    "although": ("Although I was tired, I went to the party.", "I was tired, but I went to the party."),
    "unless": ("I won't go unless you come with me.", "I won't go without you."),
    "second_cond": ("If I were rich, I would buy this whole café.", "If it rains, we'll stay inside."),
    "passive": ("The window was broken by the storm.", "I am tired."),
    "reported": ("She said that she was too busy.", 'She said "hello" to me.'),
    "rather": ("I'd rather walk than take the bus.", "I prefer tea."),
    "indirect_q": ("Do you know where the library is?", "Where is the library?"),
    "third_cond": ("If I had known, I would have come earlier.", "If I had money, I would buy it."),
    "past_perfect": ("When we arrived, the train had already left.", "I had a dog."),
    "whose_where": ("This is the café where we first met.", "Where is the café?"),
    "wish": ("I wish I had more time.", "I wish you a good day."),
    "modal_perfect": ("You should have told me earlier.", "You should have a rest."),
    "not_only": ("She is not only smart but also very kind.", "She is smart and kind."),
    "so_that": ("It was so cold that we stayed inside.", "It was so cold."),
    "the_more": ("The more I practise, the better I get.", "The more expensive one is better."),
    "no_matter": ("No matter what happens, I'll stay with you.", "It doesn't matter."),
    "participle": ("Walking to the door, I hear someone laugh.", "I walk to the door, and I hear someone laugh."),
    "inversion": ("Never have I seen such a beautiful sunset.", "I have never seen such a beautiful sunset."),
    "cleft": ("What I really need is a strong coffee.", "What is your name?"),
    "had_i": ("Had I known, I would have come earlier.", "Had you seen it before?"),
    "perfect_inf": ("She seems to have forgotten our meeting.", "She seems happy."),
    "high_time": ("It's high time we left this place.", "It is time to go."),
}
PLAIN = ["I walk to the counter.", "I smile at her.", "Thank you very much!", "I order a coffee and a cake.",
         "Hello, my name is Budi.", "I am very happy today.", "We go to the library.", "What time is it?",
         "I'm interested in art.", "I'm going to Berlin tomorrow.", "I have two brothers.", "He has a red car.",
         "I think that's a good idea.", "Good morning, everyone!", "I nod and wait for my turn."]


def test_every_builder_pattern_has_a_match_and_a_non_match(nb):
    pats = nb["GAME_PATTERNS"]["en"]
    assert {p["id"] for p in pats} == {f"en_{k}" for k in PAIRS}  # each pattern is tested below
    bands = {}
    for p in pats:
        assert set(p) == {"id", "band", "title", "goal", "example", "re"} and p["goal"].endswith(".")
        bands[p["band"]] = bands.get(p["band"], 0) + 1
        yes, no = PAIRS[p["id"][3:]]
        assert re.search(p["re"], yes, re.I), (p["id"], yes)
        assert not re.search(p["re"], no, re.I), (p["id"], no)
        assert re.search(p["re"], p["example"], re.I), (p["id"], p["example"])
        hits = [s for s in PLAIN if re.search(p["re"], s, re.I)]
        assert not hits, (p["id"], hits)  # not trivially true
    assert bands == {"A2": 10, "B1": 13, "B2": 9, "C1": 6}


def test_builder_quests_are_picked_by_the_english_band(engine, nb, learner):
    learner._rng = _Rng(0.9)  # no stretch
    learner.reader_set("en", 30)  # A2
    recent = []
    for _ in range(8):
        p = learner._pattern_pick(recent[-5:])
        assert p["band"] == "A2" and p["id"] not in recent[-5:]
        recent.append(p["id"])
    assert len(set(recent)) >= 6
    learner._rng = _Rng(0.1)  # the stretch: one band above
    assert learner._pattern_pick()["band"] == "B1"
    learner.reader_set("en", 5)  # below the lowest band of patterns: A2, B1 as the stretch
    assert learner._pattern_pick()["band"] == "B1"
    learner._rng = _Rng(0.9)
    assert learner._pattern_pick()["band"] == "A2"
    learner.reader_set("en", 95)  # C1: no band above
    learner._rng = _Rng(0.1)
    assert learner._pattern_pick()["band"] == "C1"


def test_builder_quests_are_offered_after_four_turns_one_english_at_a_time(engine, nb, fake, learner, monkeypatch):
    chat = _german_story(nb, engine, game=True)
    S = nb["STORE"]
    calls = []
    monkeypatch.setattr(learner, "_game_quietly", lambda cid, uid: calls.append(uid))
    for _ in range(3):
        _play(nb, learner, chat, "Aku diam.")
    assert not calls and learner.quests(chat)["turns_en"] == 3
    uid = _play(nb, learner, chat, "Aku diam.")
    assert calls == [uid]
    S.add_message(chat, uid, "assistant", "Frau Weber waits at the café counter.")
    n = len(fake["log"])
    _answer(fake, QUEST)
    res = learner.game_after(chat, uid)
    en, de = res["offered_en"], res["offered"]
    assert len(fake["log"]) == n + 1  # the German quest asked the model; the English one did not
    assert en["kind"] == "builder" and en["lang"] == "en" and en["example"] and en["pattern"].startswith("en_")
    assert en["band"] in ("B1", "B2") and en["xp"] == 1.5 and en["hint_chunks"] == [] and not en["reward"]
    assert de["kind"] == "story" and de["lang"] == "de"
    q = learner.quests(chat)
    assert [x["id"] for x in q["active"]] == [en["id"], de["id"]] and q["turns_en"] == 0 and q["recent_en"] == [en["pattern"]]
    assert any(ev["type"] == "quest_new" and ev["quest"]["id"] == en["id"] for ev in _evs(learner))
    with pytest.raises(nb["LearnError"], match="An English quest is running"):
        learner.quest_new(chat, lang="en")
    with pytest.raises(nb["LearnError"], match="Two quests are running"):
        learner.quest_new(chat)
    # the story's note keeps the reader's English goals out of the story
    _user(nb, chat, "Aku duduk.")
    note = nb["PROMPT"].build(chat)[0][-1]["content"]
    assert de["goal"] in note and en["goal"] not in note
    # skipped: no penalty; the next English quest comes four turns later, by hand at once
    learner.quest_skip(chat, en["id"])
    assert learner.quests(chat)["turns_en"] == 0
    learner.quest_skip(chat, de["id"])
    for _ in range(3):
        _play(nb, learner, chat, "Aku diam.")
    assert learner.game_after(chat, uid) == {"judged": None, "offered": None}  # three turns: nothing due yet
    again = learner.quest_new(chat, lang="en")
    assert again["kind"] == "builder" and again["pattern"] != en["pattern"]
    assert learner.quests(chat)["recent_en"] == [en["pattern"], again["pattern"]]
    # the English track off: no builder quests
    S.chat_settings(chat, learn_game_en=False)
    learner.quest_skip(chat, again["id"])
    with pytest.raises(nb["LearnError"], match="English track is off"):
        learner.quest_new(chat, lang="en")
    assert learner.builder_new(chat, auto=True) is None


def test_builder_quests_are_judged_without_the_model(engine, nb, fake, learner, monkeypatch):
    chat = _german_story(nb, engine, game=True)
    pat = next(p for p in nb["GAME_PATTERNS"]["en"] if p["id"] == "en_but")
    monkeypatch.setattr(learner, "_pattern_pick", lambda recent=(): pat)
    q = learner.quest_new(chat, lang="en")
    assert q["title"] == "A contrast with but" and q["example"] == pat["example"]
    n = len(fake["log"])
    learner.events.clear()
    _play(nb, learner, chat, "I'm tired, but I keep walking.", inserted=["I'm tired, but I keep walking."])
    _play(nb, learner, chat, 'Aku bilang "Ich bin müde, but ich gehe weiter."')  # inside a German line: not English
    _play(nb, learner, chat, "I'm tired and I keep walking.")
    assert learner.quests(chat)["active"] == [q] and not _evs(learner, "quest_done")
    learner.events.clear()
    en = learner.reader("en")["value"]
    uid = _play(nb, learner, chat, "I sigh. I'm tired, but I keep walking.")
    done = _evs(learner, "quest_done")
    assert len(done) == 1 and done[0]["quest"]["id"] == q["id"]
    assert done[0]["why"] == 'A contrast with but: you built it! "I\'m tired, but I keep walking."'
    quest_xp = [ev for ev in _evs(learner, "xp") if ev["reason"] == "quest"]
    assert [(ev["lang"], ev["gain"]) for ev in quest_xp] == [("en", pytest.approx(1.5))]
    assert learner.reader("en")["value"] > en + 1.5
    assert len(fake["log"]) == n  # no model call
    st = learner.quests(chat)
    assert st["active"] == [] and st["done"][0]["id"] == q["id"] and st["done"][0]["done_by"] == uid
    assert not (nb["STORE"].chat(chat)["settings"] or {}).get("game_notes")  # no story reward
    # an English line in quotes counts (the reader wrote it), a translation in parentheses does not
    q2 = learner.quest_new(chat, lang="en")
    _play(nb, learner, chat, 'Aku bilang "Ich komme." (I come, but later.)')
    assert learner.quests(chat)["active"] == [q2]
    _play(nb, learner, chat, 'Aku bilang ke dia: "Sorry, but I have to go now."')
    assert learner.quests(chat)["active"] == []


# ---------- Rebuild ----------

def test_rebuild_puts_the_readers_own_sentences_back_in_order(engine, nb, learner):
    _no_old_corrections(nb)
    chat = _german_story(nb, engine, game=True)
    with pytest.raises(nb["LearnError"]) as e:
        learner.rebuild_next("en")
    assert str(e.value) == "Write a few English sentences in the story first: they come back here to rebuild."
    with pytest.raises(nb["LearnError"], match="Write a few German sentences"):
        learner.rebuild_next("de")
    _user(nb, chat, "I walk to door of café.", correction=_fix("I walk to the door of the café.",
                                                                natural_id="Aku jalan ke pintu kafe."))
    _user(nb, chat, "Hi.", correction=_fix("Hi there."))  # too short to rebuild
    learner._rng = _Rng()
    r = learner.rebuild_next("en")
    right = ["I", "walk", "to the door", "of the café."]  # short words stay with the next one, the dot with its word
    assert set(r) == {"id", "lang", "chunks", "meaning"} and r["lang"] == "en" and r["meaning"] == "Aku jalan ke pintu kafe."
    assert sorted(r["chunks"]) == sorted(right) and r["chunks"] != right
    with pytest.raises(nb["LearnError"], match="every piece"):
        learner.rebuild_check(r["id"], [0, 1], chat_id=chat)
    en = learner.reader("en")["value"]
    res = learner.rebuild_check(r["id"], _order(r["chunks"], right), chat_id=chat)
    assert res == {"right": True, "answer": "I walk to the door of the café.", "xp": 0.2}
    assert learner.reader("en")["value"] == pytest.approx(en + 0.2)
    assert learner.rebuild_check(r["id"], _order(r["chunks"], right), chat_id=chat)["xp"] == 0  # the first check only
    # wrong: the answer, no penalty
    r = learner.rebuild_next("en")
    res = learner.rebuild_check(r["id"], list(range(len(r["chunks"]))), chat_id=chat)
    assert res == {"right": False, "answer": "I walk to the door of the café.", "xp": 0.0}
    assert learner.reader("en")["value"] == pytest.approx(en + 0.2)
    # at most 2.0 a day per language
    got = 0.2
    for _ in range(12):
        r = learner.rebuild_next("en")
        got += learner.rebuild_check(r["id"], _order(r["chunks"], right), chat_id=chat)["xp"]
    assert got == pytest.approx(2.0) and learner.reader("en")["value"] == pytest.approx(en + 2.0)
    # only the last five stay open
    ids = [learner.rebuild_next("en")["id"] for _ in range(6)]
    with pytest.raises(nb["LearnError"], match="Tap Next"):
        learner.rebuild_check(ids[0], [0, 1, 2, 3], chat_id=chat)
    assert learner.rebuild_check(ids[-1], [0, 1, 2, 3], chat_id=chat)["answer"]


def test_rebuild_pieces_alike_german_and_the_mistakes_deck(engine, nb, learner):
    _no_old_corrections(nb)
    chat = _german_story(nb, engine, game=True)
    learner._rng = _Rng()
    _user(nb, chat, "We wait and wait and wait.", correction=_fix("We wait and wait and wait."))
    r = learner.rebuild_next("en")
    right = ["We", "wait", "and", "wait", "and", "wait."]
    assert sorted(r["chunks"]) == sorted(right) and r["meaning"] == ""
    order = _order(r["chunks"], right)
    a, b = [i for i in order if r["chunks"][i] == "wait"]
    swapped = [b if i == a else a if i == b else i for i in order]  # the two "wait" pieces the other way round
    assert swapped != order and learner.rebuild_check(r["id"], swapped, chat_id=chat)["right"]
    # German: articles and prepositions stay with the next word; no XP in German unless it counts in this chat
    fix = {"lang": "de", "ok": False, "original": "Ich gehe mit dir zu Bahnhof.", "corrected": "Ich gehe heute mit dir zum Bahnhof.",
           "natural": "Ich gehe heute mit dir zum Bahnhof.", "natural_tr": "I'm going to the station with you today.",
           "natural_id": "", "why": ["zum"], "diff": []}
    _user(nb, chat, "Ich gehe mit dir zu Bahnhof.", correction=fix)
    r = learner.rebuild_next("de")
    right = ["Ich", "gehe", "heute", "mit dir", "zum Bahnhof."]
    assert sorted(r["chunks"]) == sorted(right) and r["meaning"] == "I'm going to the station with you today."
    res = learner.rebuild_check(r["id"], _order(r["chunks"], right), chat_id=chat)
    assert res["right"] and res["xp"] == 0.2  # German is the story's language
    r = learner.rebuild_next("de")
    assert learner.rebuild_check(r["id"], _order(r["chunks"], right))["xp"] == 0  # no chat: practice only
    # the mistakes deck
    _no_old_corrections(nb)
    engine.vocab_add("She go to school yesterday.", "She went to school yesterday.", "went", "She went to school yesterday.",
                     "en", "mistake")
    r = learner.rebuild_next("en")
    assert sorted(r["chunks"]) == sorted(["She", "went", "to school", "yesterday."])


# ---------- talk XP ----------

def test_talk_xp_from_shadowing(engine, nb, learner):
    chat = _german_story(nb, engine, game=True)
    en, de = learner.reader("en")["value"], learner.reader("de")["value"]
    assert learner.talk("en", 59, chat) == 0 and learner.talk("en", "x", chat) == 0
    assert learner.talk("en", 60, chat) == pytest.approx(0.2)
    assert sum(learner.talk("en", 90, chat) for _ in range(12)) == pytest.approx(1.8)  # at most 2.0 a day
    assert learner.reader("en")["value"] == pytest.approx(en + 2.0)
    assert learner.talk("de", 80, chat) == pytest.approx(0.2) and learner.reader("de")["value"] == pytest.approx(de + 0.2)
    xp = [ev for ev in _evs(learner, "xp") if ev["reason"] == "talk"]
    assert {ev["lang"] for ev in xp} == {"en", "de"}
    assert learner.talk("en", 90) == 0  # no chat: nothing counts
    nb["STORE"].chat_settings(chat, learn_game_en=False)
    assert learner.talk("en", 90, chat) == 0


# ---------- the English boss ----------

BOSS_EN = {"text": "Hi, it's Ms Hill. The class starts at nine tomorrow, not at ten. Please bring your blue book and a pen. "
                   "See you in room twelve!",
           "en": "Hi, it's Ms Hill. The class starts at nine tomorrow, not at ten. Please bring your blue book and a pen. "
                 "See you in room twelve!",
           "questions": [{"q": "When does the class start?", "options": ["At nine", "At ten", "At eight", "At noon"],
                          "answer": 0},
                         {"q": "What should you bring?", "options": ["A blue book and a pen", "A laptop", "Coffee",
                                                                     "Nothing"], "answer": 0},
                         {"q": "Which room?", "options": ["Room twelve", "Room two", "Room ten", "The library"],
                          "answer": 0}],
           "reply_prompt": "Answer her in English (a short phrase is fine)."}


def test_the_english_boss(engine, nb, fake, learner):
    chat = _german_story(nb, engine, game=True)
    with pytest.raises(nb["LearnError"], match="Keep playing"):
        learner.boss(chat, lang="en")
    learner.reader_set("en", 65)  # the B1 bar full
    st = learner.game_state(chat)
    assert st["bosses"]["en"]["ready"] and st["bosses"]["en"]["next_band"] == "B2" and not st["bosses"]["de"]["ready"]
    nb["STORE"].chat_settings(chat, learn_game_en=False)
    with pytest.raises(nb["LearnError"], match="English track"):
        learner.boss(chat, lang="en")
    nb["STORE"].chat_settings(chat, learn_game_en=True)
    n = len(fake["log"])
    _answer(fake, BOSS_EN)
    boss_rules(fake, BOSS_EN)
    b = learner.boss(chat, lang="en")
    prompt, _ = _sent(fake, n)
    assert "learning English" in prompt and "reads at level B1" in prompt and "at B2:" in prompt
    assert b["lang"] == "en" and b["text"] == BOSS_EN["text"] and len(b["questions"]) == 3
    learner.events.clear()
    _answer(fake, {"corrected": "See you tomorrow!", "natural": "See you tomorrow!", "natural_tr": "",
                   "natural_id": "Sampai besok!", "why": []})
    res = learner.boss_check(b["id"], [q["answer"] for q in b["questions"]], "See you tomorrow!", chat_id=chat)
    assert res["passed"] and res["score"] == 100 and res["reply_fix"]["lang"] == "en"
    assert res["band_before"] == "B1" and res["band_after"] == "B2"
    rd = learner.reader("en")
    assert rd["band"] == "B2" and rd["unlocked"] == "B2" and learner.reader("de")["band"] == "A0"
    assert any(ev["type"] == "boss_passed" and ev["lang"] == "en" for ev in _evs(learner))
    assert not learner.boss_status("en")["ready"]
    with pytest.raises(nb["LearnError"], match="Keep playing"):
        learner.boss(chat, lang="en")
    with pytest.raises(nb["LearnError"], match="Keep playing"):  # None: the story's language, its bar not full
        learner.boss(chat)
