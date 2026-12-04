"""Game mode of the learning pack: the reader's own level and how the story sizes German for it, the phrase kit,
quests, own-words XP, the word collection with rarity, the daily five, the weekly boss and badges."""
import json
import re
import sqlite3
import threading
import time

import pytest

from conftest import wait_idle
from test_lang import _german_story

GAME_KEYS = ("learn_reader", "learn_chunks", "learn_badges", "learn_stats", "learn_daily", "learn_boss", "learn_boss_open",
             "learn_new_day", "learn_boss_done", "learn_bad", "learn_rebuild", "learn_day", "learn_claims",
             "learn_pattern_misses")


@pytest.fixture(autouse=True)
def _fresh(nb, fake):
    S = nb["STORE"]

    def clean():
        for k in GAME_KEYS:  # the game's state is global (one reader): every test starts from zero
            S.meta_set(k, None)
        S.x("DELETE FROM vocab")  # and leaves no due cards behind for other test files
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


def _types(lr):
    return [ev["type"] for _, ev in lr.events]


def _answer(fake, obj):
    fake["script"].append({"content": json.dumps(obj, ensure_ascii=False)})


def _sent(fake, n):
    body = fake["log"][n]
    return body["messages"][-1]["content"], body["chat_template_kwargs"].get("enable_thinking") is False


def _user(nb, chat, text):
    S = nb["STORE"]
    return S.add_message(chat, S.chat(chat)["head_id"], "user", text, meta={"typed": text})


def _reply(nb, chat, content, typed="Aku nunggu."):
    S = nb["STORE"]
    uid = S.add_message(chat, S.chat(chat)["head_id"], "user", typed, meta={"typed": typed})
    return S.add_message(chat, uid, "assistant", content)


def _note(nb, chat, text="Aku duduk."):
    """The note of a new player turn, what the turn used, and the system prompt."""
    _user(nb, chat, text)
    msgs, used = nb["PROMPT"].build(chat)
    return msgs[-1]["content"], used, msgs[0]["content"]


def _value(lr, lang="de"):
    return lr.reader(lang)["value"]


QUEST = {"title": "Order a coffee", "goal": "Order a coffee at the counter in German.",
         "hint_chunks": ["de_kaffee_bitte", "de_nope", "de_bitte"], "check": "Any German order of a coffee counts.",
         "reward": "The barista draws a heart on the foam."}


# ---------- 1. the reader's level ----------

def test_reader_levels_bands_set_and_adjust(engine, nb, learner):
    assert learner.reader("de") == {"lang": "de", "value": 5.0, "band": "A0", "next_band": "A1", "progress": 0.5,
                                    "label": "A0 Starter", "stars": 2, "full": False, "unlocked": "A0", "cap": 10.0}
    assert learner.reader("en")["band"] == "B1" and learner.reader("en")["value"] == 55.0
    R = nb["Reader"]
    assert [R.band(v)[0] for v in (0, 10, 10.1, 25, 45, 65, 85, 86, 100)] == \
        ["A0", "A0", "A1", "A1", "A2", "B1", "B2", "C1", "C1"]
    assert learner.reader_set("de", 30)["band"] == "A2" and nb["STORE"].meta_get("learn_reader")["de"]["set_at"]
    assert learner.reader_set("de", 500)["value"] == 100.0
    chat = _german_story(nb, engine, game=True)
    learner.reader_set("de", 30)
    assert learner.reader_adjust("de", "easier", chat)["value"] == 27.0
    note, _, _ = _note(nb, chat)
    assert "feels too hard" in note and "fewer and shorter German" in note
    note, _, _ = _note(nb, chat)
    assert "too hard" not in note  # only the next turn
    assert learner.reader_adjust("de", "harder", chat)["value"] == 30.0
    learner.reader_set("de", 1)
    assert learner.reader_adjust("de", "easier", chat)["value"] == 0.0  # never below zero
    with pytest.raises(ValueError):
        learner.reader_adjust("de", "sideways")
    assert not learner.events  # settings, not gains: nothing to celebrate


def test_gains_level_up_and_the_skills_view(engine, nb, fake, learner):
    chat = _german_story(nb, engine, game=True)
    learner.reader_set("de", 9.9)
    assert learner._gain(chat, "de", 0.5, "test", earned=False) == pytest.approx(0.5)  # play alone stops at the bar's top
    assert ("level_up" in _types(learner)) and (chat, {"type": "level_up", "lang": "de", "band": "A1"}) in learner.events
    assert any(ev["type"] == "badge" and ev["id"] == "band_A1" for _, ev in learner.events)
    xp = next(ev for _, ev in learner.events if ev["type"] == "xp")
    assert xp["gain"] == pytest.approx(0.5) and xp["reader"]["band"] == "A1"
    assert learner.skills(chat)["de"]["level"] == "A1"  # the old skills view shows the game's level
    off = _german_story(nb, engine)
    assert learner.skills(off)["de"]["level"] == "B1"  # without game mode: as before
    assert learner.level(chat, "de") == "A1" and learner.level(off, "de") == "B1"


# ---------- 2. what the story writes ----------

def test_story_sizes_german_for_the_reader_band(engine, nb, learner):
    chat = _german_story(nb, engine, game=True)
    for value, band, want in ((5, "A0", "at most 2-3 short German phrases in this reply, 1-4 words each"),
                              (20, "A1", "3-5 German lines in this reply, 3-6 words each, present tense"),
                              (40, "A2", "most short lines in German, 5-10 words each")):
        learner.reader_set("de", value)
        note, used, system = _note(nb, chat)
        assert f"is at {band}, so the German other characters say is sized for the reader: {want}" in note
        assert "then ALWAYS translated into English once" in note
        assert "German level is B1 (55/100): it decides what they understand" in note
        assert "do not simplify below this level" not in note
        assert used["lang"]["reader_band"] == band and used["lang"]["band"] == "B1"
        assert "The player may write in Indonesian, English, German or a mix" in note and "(a recast)" in note
    learner.reader_set("de", 5)
    assert '"Komm!", "Alles gut?", "Keine Ahnung."' in _note(nb, chat)[0]
    assert "Everything else the characters say is written in English" in _note(nb, chat)[0]
    learner.reader_set("de", 60)  # B1 and up: the character's level sizes the lines, as without game mode
    note, used, system = _note(nb, chat)
    assert "level: B1 (55/100)" in note and "8-15 words" in note and "do not simplify below this level" in note
    assert "reader_band" not in used["lang"] and "(a recast)" in note
    # the language block allows it: no rule there says otherwise
    assert nb["GAME_MARK"] in system and "German lines: the whole sentence in quotes" in system
    assert "whatever a character says beyond that is written in English" in system
    assert system.startswith("# Language and voice")


def test_game_off_keeps_the_prompt_as_it_was(engine, nb, fake, learner):
    chat = _german_story(nb, engine)
    P, S = nb["PROMPT"], nb["STORE"]
    system = P.system_text(chat)
    assert nb["GAME_MARK"] not in system
    assert P.voice_block(P.ctx(chat)) == nb["VOICE_BLOCK"].format(
        narr="English", foreign=nb["FOREIGN_LINE"].format(label="German", narr="English", extra=nb["FOREIGN_EXTRA"]["de"]))
    S.chat_settings(chat, quests={"active": [{"id": "q1", "lang": "de", "title": "x", "goal": "Say hi.", "hint_chunks": []}]})
    note, used, _ = _note(nb, chat)
    assert ("Every German sentence is written whole inside quotes and then ALWAYS translated into English once, in "
            "parentheses right after it, whatever the level. The player character's German level: B1 (55/100). Other "
            "characters' German lines to them: sentences of 8-15 words, compound sentences (weil, dass, wenn), a few "
            "idioms; do not simplify below this level.") in note
    for game_text in ("recast", "or a mix", "small goal", "learning right now", "reader"):
        assert game_text not in note
    assert "reader_band" not in used["lang"]
    learner.game_set(chat, True)  # switched on: the frozen prompt follows on the next turn
    assert nb["GAME_MARK"] in P.system_text(chat)
    learner.game_set(chat, False)
    assert P.system_text(chat) == system


def test_short_german_is_no_flag_for_a_beginner(engine, nb, fake, learner):
    chat = _german_story(nb, engine, game=True)
    nb["STORE"].chat_settings(chat, learn_correct=False)
    learner.reader_set("de", 5)
    fake["script"].append({"content": 'Frau Weber looks up. "Hallo!" (Hello!) She smiles. "Alles gut?" (All good?)'})
    engine.send(chat, "Aku duduk.")
    wait_idle(engine)
    flags = {f["kind"] for f in engine.display(chat)["items"][-1]["flags"]}
    assert "lang_short" not in flags and "lang_untranslated" not in flags
    body = json.dumps(fake["log"][-1], ensure_ascii=False)
    assert "is at A0" in body and "or a mix" in body


# ---------- 3. the phrase kit ----------

def test_phrase_kit_and_chunks_for_the_scene(engine, nb, fake, learner, monkeypatch):
    kit = nb["GAME_CHUNKS"]
    assert len([c for c in kit["de"] if c["band"] in ("A0", "A1", "A2")]) >= 80 and len(kit["en"]) >= 40
    for lang, rows in kit.items():
        assert len({c["id"] for c in rows}) == len(rows)
        for c in rows:
            assert set(c) == {"id", "text", "en", "id_", "band", "tags"} and c["id"].startswith(lang + "_")
            assert c["text"] and c["en"] and c["id_"] and c["tags"] and c["band"] in ("A0", "A1", "A2")
    chat = _german_story(nb, engine, game=True)
    monkeypatch.setattr(learner, "_game_quietly", lambda cid, uid: None)
    learner.reader_set("de", 5)
    _reply(nb, chat, 'Frau Weber points at the counter of the café. "Kaffee?" (Coffee?) The barista waits for your order.')
    n = len(fake["log"])
    got = learner.chunks(chat, 6)
    assert len(fake["log"]) == n and len(got) == 6  # no model call
    assert all(c["band"] in ("A0", "A1") for c in got) and sum("cafe" in c["tags"] for c in got[:3]) >= 2
    assert all(c["uses"] == 0 and c["mastered"] is False for c in got)
    for i in range(5):
        uid = _user(nb, chat, f'"Ich hätte gern einen Tee." Aku senyum {i}.')
        learner._game_player(chat, uid)
    assert learner.chunk_uses("de")["de_haette_gern"] == 5
    mine = next(c for c in learner.chunks(chat, 500) if c["id"] == "de_haette_gern")
    assert mine["uses"] == 5 and mine["mastered"]
    assert learner._count_chunks("de", "Was heißt Regenschirm auf Deutsch?") == ["de_was_heisst"]  # slot filled
    assert "de_wo_ist" in learner._count_chunks("de", "Wo ist ...?")  # slot left open


# ---------- 4. quests ----------

def test_quest_new_judge_reward_and_skip(engine, nb, fake, learner):
    chat = _german_story(nb, engine, game=True)
    S = nb["STORE"]
    learner.reader_set("de", 5)
    _reply(nb, chat, "Frau Weber stands at the café counter and orders. The barista looks at you.")
    n = len(fake["log"])
    fake["script"].append({"content": "Sure! Here it is:\n```json\n" + json.dumps(QUEST) + "\n```"})
    q = learner.quest_new(chat)
    prompt, thinking_off = _sent(fake, n)
    assert thinking_off and "learning German" in prompt and "at level A0" in prompt
    assert "one short phrase of 1-4 words" in prompt and "de_kaffee_bitte:" in prompt and "Return ONLY JSON" in prompt
    assert q["title"] == "Order a coffee" and q["hint_chunks"] == ["de_kaffee_bitte", "de_bitte"] and q["xp"] == 1.5
    assert q["done_at"] is None and q["lang"] == "de" and q["reward"].startswith("The barista")
    assert learner.events[-1] == (chat, {"type": "quest_new", "quest": q})
    note, _, _ = _note(nb, chat)
    assert "small goal in this scene: Order a coffee at the counter in German." in note
    assert '"Einen Kaffee, bitte."' in note and "never force them" in note
    # nothing in German: judged without a request
    uid = _user(nb, chat, "Aku senyum ke barista.")
    n = len(fake["log"])
    assert learner.quest_judge(chat, uid) == {"done": [], "why": {}} and len(fake["log"]) == n
    # done
    uid = _user(nb, chat, '"Einen Kaffee, bitte!"')
    before = _value(learner)
    _answer(fake, {"done": [q["id"], "q-unknown"], "quote": {q["id"]: "Einen Kaffee, bitte"},
                   "why": {q["id"]: "You ordered it!"}})
    res = learner.quest_judge(chat, uid)
    prompt, thinking_off = _sent(fake, n)
    assert thinking_off and q["id"] in prompt and '"Einen Kaffee, bitte!"' in prompt and "Be generous" in prompt
    assert res == {"done": [q["id"]], "why": {q["id"]: "You ordered it!"}}
    assert _value(learner) == pytest.approx(before + 1.5)
    qs = learner.quests(chat)
    assert qs["active"] == [] and qs["done"][0]["id"] == q["id"] and qs["done"][0]["done_at"]
    assert {"quest_done", "badge"} <= set(_types(learner))
    assert any(ev.get("id") == "first_quest" for _, ev in learner.events)
    # the reward goes into the next turn's note, once
    S.add_message(chat, uid, "assistant", "The barista hands you the cup.")
    assert "barista draws a heart on the foam" in _note(nb, chat)[0]
    assert "barista draws a heart" not in _note(nb, chat)[0]
    # skipping costs nothing
    _answer(fake, {**QUEST, "title": "Ask her name", "goal": "Ask the barista her name in German."})
    q2 = learner.quest_new(chat)
    assert q2["title"] == "Ask her name"
    value = _value(learner)
    assert learner.quest_skip(chat, q2["id"])["active"] == [] and _value(learner) == value
    with pytest.raises(nb["LearnError"]):
        learner.quest_skip(chat, "nope")
    _answer(fake, {"oops": 1})
    t = learner.quest_new(chat)  # unusable: a quest made from a phrase of the kit instead
    assert t["template"] and t["title"] == "Use a phrase" and learner.quests(chat)["active"] == [t]


def test_quests_are_offered_after_four_turns_and_judged_in_the_background(engine, nb, fake, learner, monkeypatch):
    chat = _german_story(nb, engine, game=True)
    S = nb["STORE"]
    S.chat_settings(chat, learn_correct=False, learn_game_en=False)  # the German quests alone (English: its own tests)
    calls = []
    monkeypatch.setattr(learner, "_game_quietly", lambda cid, uid: calls.append((cid, uid)))
    for _ in range(4):
        fake["script"].append({"content": "Frau Weber waits at the café counter."})
        engine.send(chat, "Aku diam.")
        wait_idle(engine)
    uid = [m for m in S.path(chat) if m["role"] == "user"][-1]["id"]
    assert calls == [(chat, uid)]  # only once enough turns passed
    _answer(fake, QUEST)
    res = learner.game_after(chat, uid)
    assert res["judged"] is None and res["offered"]["title"] == "Order a coffee"
    n = len(fake["log"])
    assert learner.game_after(chat, uid) == {"judged": {"done": [], "why": {}}, "offered": None}
    assert len(fake["log"]) == n  # one quest is running; the message had no German to judge
    monkeypatch.undo()
    # the background thread: waits for the reply, takes the background slot, stops when a turn starts
    uid = _user(nb, chat, '"Einen Kaffee, bitte!"')
    _answer(fake, {"done": [res["offered"]["id"]], "quote": {res["offered"]["id"]: "Einen Kaffee, bitte!"}, "why": {}})
    engine.busy = True
    t = threading.Thread(target=learner._game_quietly, args=(chat, uid, 0), daemon=True)
    t.start()
    time.sleep(0.8)
    assert len(fake["log"]) == n and learner.quests(chat)["active"]
    engine.busy = False
    t.join(10)
    assert learner.quests(chat)["active"] == [] and not engine.bg_busy
    # cancelled: nothing changes
    _answer(fake, QUEST)
    q = learner.quest_new(chat)
    stop = threading.Event()
    stop.set()
    _answer(fake, {"done": [q["id"]], "why": {}})
    assert learner.quest_judge(chat, _user(nb, chat, '"Einen Kaffee, bitte!"'), stop=stop) is None
    assert learner.quests(chat)["active"][0]["id"] == q["id"]


# ---------- 5. own words ----------

def test_own_words_count_and_inserted_words_do_not(engine, nb, fake, learner):
    chat = _german_story(nb, engine, game=True)
    S = nb["STORE"]
    S.chat_settings(chat, learn_correct=False)
    own = learner.own_words
    assert own('Aku duduk. "Ich habe Hunger." (Aku laper.)', "de") == 3
    assert own("Aku bilang danke ke dia.", "de") == 1
    assert own("Aku duduk di sebelahnya dan senyum.", "de") == 0  # Indonesian never counts
    assert own("I sit down next to her.", "de") == 0
    assert own('"Ich hätte gern einen Kaffee."', "de", ["Ich hätte gern"]) == 2
    assert own("I'd like a coffee, please.", "en") >= 5 and own("Aku mau kopi.", "en") == 0
    learner.reader_set("de", 5)
    fake["script"].append({"content": "Frau Weber nods."})
    engine.send(chat, '"Ich hätte gern einen Kaffee, bitte." Aku senyum.', inserted=["Ich hätte gern", "  "])
    wait_idle(engine)
    uid = [m for m in S.path(chat) if m["role"] == "user"][-1]["id"]
    assert S.msg(uid)["meta"]["inserted"] == ["Ich hätte gern"]
    assert _value(learner) == pytest.approx(5.15)  # einen, Kaffee, bitte
    fake["script"].append({"content": "Frau Weber nods."})
    engine.send(chat, '"Ich habe heute keine Zeit, weil ich noch für die Prüfung lernen muss und dann zur Arbeit gehe."')
    wait_idle(engine)
    assert _value(learner) == pytest.approx(5.65)  # capped at +0.5 a message
    assert "inserted" not in [m for m in S.path(chat) if m["role"] == "user"][-1]["meta"]
    assert any(ev.get("id") == "first_sentence" for _, ev in learner.events)
    # a correction that says ok adds a little
    uid = _user(nb, chat, '"Ich bin müde."')
    before = _value(learner)
    _answer(fake, {"corrected": "Ich bin müde.", "natural": "Bin echt müde.", "natural_tr": "I'm really tired.",
                   "natural_id": "Capek banget.", "why": []})
    n = len(fake["log"])
    assert learner.correct(chat, uid)["ok"]
    assert "A0 learner" in _sent(fake, n)[0]  # the reader's band, not the character's
    assert _value(learner) == pytest.approx(before + 0.2)


# ---------- 6. collection, rarity, daily ----------

def test_rarity_column_is_added_to_old_databases(nb, tmp_path):
    p = tmp_path / "old.sqlite"
    con = sqlite3.connect(p)
    con.execute("CREATE TABLE vocab (id INTEGER PRIMARY KEY, term TEXT NOT NULL, lang TEXT NOT NULL DEFAULT '', "
                "translation TEXT NOT NULL DEFAULT '', note TEXT NOT NULL DEFAULT '', example TEXT NOT NULL DEFAULT '', "
                "due REAL NOT NULL, interval REAL NOT NULL DEFAULT 0, ease REAL NOT NULL DEFAULT 2.5, "
                "reps INTEGER NOT NULL DEFAULT 0, created REAL NOT NULL, kind TEXT NOT NULL DEFAULT 'word')")
    con.execute("INSERT INTO vocab (term, due, created) VALUES ('kalt', 0, 0)")
    con.commit()
    con.close()
    st = nb["Store"](p)
    try:
        row = st.one("SELECT * FROM vocab WHERE term = 'kalt'")
        assert row["rarity"] == "" and row["kind"] == "word"
    finally:
        st.conn.close()


def test_collection_rarity_new_words_and_lazy_fill(engine, nb, fake, learner):
    chat = _german_story(nb, engine, game=True)
    S = nb["STORE"]
    root = _reply(nb, chat, 'Frau Weber nods. "Hast du halt einen Schirm dabei?" (Got an umbrella on you?)')
    item = {"n": 1, "chunks": [{"text": "Hast", "role": "verb", "gloss": "have"}],
            "en": [{"text": "have", "chunk": 1}], "id": [{"text": "punya", "chunk": 1}]}
    _answer(fake, {"items": [item], "nouns": {"Schirm": "m"},
                   "words": [{"lemma": "der Schirm", "en": "umbrella", "id": "payung", "rarity": "rare"},
                             {"lemma": "halt", "en": "just (particle)", "id": "ya gitu", "rarity": "EPIC"},
                             {"lemma": "dabei", "en": "with you", "id": "bawa", "rarity": "legendary"}]})
    n = len(fake["log"])
    assert learner.study(chat, root)
    assert '"rarity": "common|uncommon|rare|epic"' in _sent(fake, n)[0]
    got = {r["term"]: r["rarity"] for r in S.q("SELECT term, rarity FROM vocab")}
    assert got == {"der Schirm": "rare", "halt": "epic", "dabei": "common"}  # the list knows dabei
    news = [ev for _, ev in learner.events if ev["type"] == "new_word"]
    assert news == [{"type": "new_word", "term": "der Schirm", "rarity": "rare"},
                    {"type": "new_word", "term": "halt", "rarity": "epic"}]
    assert {"first_rare", "first_epic"} <= {ev.get("id") for _, ev in learner.events}
    # old cards get theirs in the background, a batch at a time; one the model leaves out twice is given up
    engine.vocab_add("der Tisch", "meja", lang="de")
    _answer(fake, {"items": [{"n": 1, "rarity": "common"}, {"n": 2, "rarity": "uncommon"}, {"n": 3, "rarity": "??"}]})
    assert learner.fill_rarity() == 1
    got = {r["term"]: r["rarity"] for r in S.q("SELECT term, rarity FROM vocab")}
    assert got["der Tisch"] == "uncommon" and got["dabei"] == "common"  # the list's word wins over the model's
    S.x("UPDATE vocab SET interval = 30 WHERE term = 'halt'")
    col = learner.collection("de")
    assert col["total"] == 4 and col["mastered"] == 1 and col["lang"] == "de"
    assert col["by_rarity"] == {"common": 1, "uncommon": 1, "rare": 1, "epic": 1, "unknown": 0}
    assert col["words"][0]["term"] == "der Tisch" and set(col["words"][0]) == {"id", "term", "translation", "rarity",
                                                                               "reps", "interval", "met"}
    engine.vocab_add("der Regenschirm", "payung", lang="de")  # not in the list: only the model can tell
    _answer(fake, {"items": []})
    _answer(fake, {"items": []})
    assert learner.fill_rarity() == 0 and learner.fill_rarity() == 0
    assert learner.fill_rarity() == 0 and learner._rarity_tries  # given up: no third request
    off = _german_story(nb, engine)
    root = _reply(nb, off, 'Frau Weber nods. "Das ist ein Geheimnis." (That is a secret.)')
    learner.events.clear()
    item = {"n": 1, "chunks": [{"text": "Das", "role": "subject", "gloss": "that"}], "en": [{"text": "that", "chunk": 1}],
            "id": [{"text": "itu", "chunk": 1}]}
    _answer(fake, {"items": [item], "nouns": {}, "words": [{"lemma": "das Geheimnis", "en": "secret", "id": "rahasia",
                                                            "rarity": "rare"}]})
    assert learner.study(off, root)
    assert S.one("SELECT rarity FROM vocab WHERE term = 'das Geheimnis'")["rarity"] == "rare" and not learner.events


def test_daily_five_once_a_day(engine, nb, learner, monkeypatch):
    S = nb["STORE"]
    for i in range(7):
        engine.vocab_add(f"Wort{i}", "kata", lang="de")
    d = learner.daily()
    assert len(d["cards"]) == 5 and d["done_today"] is False
    S.x("UPDATE vocab SET due = ?", (time.time() + 86400,))  # nothing due: the newest never reviewed
    assert [r["term"] for r in learner.daily()["cards"]] == ["Wort6", "Wort5", "Wort4", "Wort3", "Wort2"]
    v = _value(learner)
    assert learner.daily_done(lang="de")["bonus"] and _value(learner) == pytest.approx(v + 0.5)
    again = learner.daily_done(lang="de")
    assert not again["bonus"] and again["done_today"] and _value(learner) == pytest.approx(v + 0.5)
    assert learner.daily()["done_today"]
    monkeypatch.setattr(learner, "_today", lambda: "2099-01-01")
    assert learner.daily_done(lang="de")["bonus"] and _value(learner) == pytest.approx(v + 1.0)


# ---------- 7. the boss ----------

BOSS = {"text": "Hallo, hier ist Frau Weber. Wir treffen uns morgen um neun in der Mensa. Bring bitte dein Buch mit. "
                "Bis morgen!",
        "en": "Hi, it's Frau Weber. We meet tomorrow at nine in the Mensa. Please bring your book. See you!",
        "questions": [{"q": "Where do you meet?", "options": ["In the canteen", "At the library", "At the station", "At home"],
                       "answer": 0},
                      {"q": "When?", "options": ["Tomorrow at nine", "Today at nine", "Tomorrow at ten", "On Friday"],
                       "answer": 0},
                      {"q": "What should you bring?", "options": ["Your book", "A pen", "Coffee", "Your phone"],
                       "answer": 0}],
        "reply_prompt": "Answer her in German (a short phrase is fine)."}


def boss_picks(text, right, flip=()):
    """Answers to a blind-solve or guess prompt (in _boss_qtext's format): per question the option `right` names for it,
    or another one for questions in `flip`."""
    out, cur = [], None
    for line in text.split("\n"):
        m = re.match(r"^\d+\. (.+)$", line)
        if m:
            cur = m.group(1).strip()
            out.append(0)
            continue
        m = re.match(r"^\s+(\d)\) (.+)$", line)
        if m and cur is not None and m.group(2).strip() == right.get(cur):
            out[-1] = int(m.group(1)) if cur not in flip else (int(m.group(1)) + 1) % 4
    return out


def boss_rules(fake, boss=None, wrong=(), guessable=()):
    """The blind solve answers like the key (questions in `wrong`: otherwise), and the guess check misses (questions in
    `guessable`: it guesses right), whatever order the options were shuffled into."""
    right = {q["q"]: q["options"][q["answer"]] for q in (boss or BOSS)["questions"]}
    flip = [q for q in right if q not in guessable]
    fake["match"].extend([
        {"has": "answer each question about it",
         "reply": lambda t: {"content": json.dumps({"answers": boss_picks(t, right, wrong)})}},
        {"has": "voicemail you cannot hear",
         "reply": lambda t: {"content": json.dumps({"answers": boss_picks(t, right, flip)})}}])


def test_boss_ready_score_pass_and_fail(engine, nb, fake, learner):
    chat = _german_story(nb, engine, game=True)
    learner.reader_set("de", 12)
    st = learner.boss_status("de")
    assert st == {"ready": False, "next_at": None, "full": False, "stars": 0, "band": "A1", "next_band": "A2"}
    with pytest.raises(nb["LearnError"]):
        learner.boss(chat)
    learner._gain(chat, "de", 20, "test")  # the bar fills up to 25 (the top of A1), no further
    assert _value(learner) == 25.0 and learner.boss_status("de")["ready"]
    _reply(nb, chat, "Frau Weber waves goodbye and leaves the classroom.")
    n = len(fake["log"])
    _answer(fake, {**BOSS, "questions": BOSS["questions"][:2]})  # too few questions: asked again
    _answer(fake, BOSS)
    boss_rules(fake)
    b = learner.boss(chat)
    prompt, thinking_off = _sent(fake, n)
    assert thinking_off and "Frau Weber" in prompt and "reads at level A1" in prompt and "at A2:" in prompt
    assert len(fake["log"]) == n + 4  # written twice, then solved blind and guessed
    assert b["from"] == "Frau Weber" and b["kind"] == "voicemail" and b["lang"] == "de" and b["text"] == BOSS["text"]
    assert [q["options"][q["answer"]] for q in b["questions"]] == ["In the canteen", "Tomorrow at nine", "Your book"]
    assert set(b) == {"id", "lang", "kind", "from", "text", "en", "tr", "tr_lang", "questions", "reply_prompt"}
    assert b["tr"] == b["en"] == BOSS["en"] and b["tr_lang"] == "en"
    learner.events.clear()
    _answer(fake, {"corrected": "Ja, bis morgen!", "natural": "Alles klar, bis morgen!", "natural_tr": "Okay, see you!",
                   "natural_id": "Oke, sampai besok!", "why": []})
    res = learner.boss_check(b["id"], [q["answer"] for q in b["questions"]], "Ja, bis morgen!")
    assert res["score"] == 100 and res["passed"] and res["right"] == [True, True, True] and res["reply_fix"]["ok"]
    assert res["band_before"] == "A1" and res["band_after"] == "A2"
    assert _value(learner) == pytest.approx(30.1)  # the start of the next band, then +5 inside it
    assert {"boss_passed", "level_up"} <= set(_types(learner))
    assert any(ev.get("id") == "first_boss" for _, ev in learner.events)
    with pytest.raises(nb["LearnError"]):
        learner.boss_check(b["id"], [0, 0, 0], "")  # once only
    st = learner.boss_status("de")
    assert not st["ready"] and st["next_at"] is None and not st["full"] and st["band"] == "A2"
    # the A2 bar full: ready again; a failed try costs nothing and comes back a day later
    learner._gain(chat, "de", 30, "test")
    assert _value(learner) == 45.0 and learner.boss_status("de")["ready"]
    _answer(fake, BOSS)
    b = learner.boss(chat)
    value = _value(learner)
    wrong = [(q["answer"] + 1) % 4 for q in b["questions"]]
    res = learner.boss_check(b["id"], wrong, "")
    assert res == {"score": 0, "passed": False, "right": [False, False, False], "reply_fix": None, "band_before": "A2",
                   "band_after": "A2"}
    assert _value(learner) == value
    st = learner.boss_status("de")
    assert not st["ready"] and st["full"] and st["next_at"] == pytest.approx(time.time() + 86400, abs=60)


# ---------- 8. badges, 9. the whole picture ----------

def test_badges_and_game_state(engine, nb, fake, learner, monkeypatch):
    chat = _german_story(nb, engine, game=True)
    for i in range(50):
        engine.vocab_add(f"Wort{i}", "kata", lang="de")
    learner._new_word(chat, "Wort0", "common")
    days = iter([f"2026-01-0{i}" for i in range(1, 8)])
    monkeypatch.setattr(learner, "_today", lambda: next(days))
    for _ in range(7):
        learner._played_today(chat)
    got = {ev["id"] for _, ev in learner.events if ev["type"] == "badge"}
    assert got == {"words_50", "days_7"}
    assert not learner._badge(chat, "words_50")  # once
    monkeypatch.undo()
    badges = learner.badges()
    assert [b["id"] for b in badges][:3] == ["first_sentence", "first_quest", "quests_10"]
    assert next(b for b in badges if b["id"] == "words_50")["at"] and next(b for b in badges if b["id"] == "first_boss")["at"] is None
    state = learner.game_state(chat)
    assert set(state) == {"chat_id", "on", "lang", "reader", "quests", "chunks", "boss", "badges", "daily", "collection",
                          "quality", "bad", "readers", "bosses", "en_on", "quality_test", "misses", "plan",
                          "bench", "prompts", "tuning"}
    assert state["on"] and state["lang"] == "de" and state["reader"]["band"] == "A0" and len(state["chunks"]) == 6
    assert state["collection"] == {"total": 50, "mastered": 0} and state["daily"] == {"done_today": False, "due": 5}
    assert state["boss"]["ready"] is False and state["quests"]["active"] == []
    off = learner.game_set(chat, False)
    assert off["on"] is False and off["chunks"] == []
    assert learner.game_state(engine.new_chat("chat", "x"))["on"] is False
