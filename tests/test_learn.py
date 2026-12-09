"""The learning pack: corrections, writing help, subject switching, cards, challenges, the session, skills, and the
background breakdown of German lines (with nouns, new words and hard English words)."""
import json
import sqlite3
import time

import pytest

from conftest import wait_idle
from test_lang import _german_story


@pytest.fixture()
def learner(nb, engine):
    lr = nb["Learner"](engine, nb["Translator"](engine))
    yield lr
    lr.retire()


@pytest.fixture(autouse=True)
def _clean_script(fake):
    yield
    fake["script"].clear()  # an answer a test did not use must not reach the next test


def _reply(nb, chat, content, typed="I wait."):
    """A player message and a story reply, stored directly (no turn)."""
    S = nb["STORE"]
    uid = S.add_message(chat, S.chat(chat)["head_id"], "user", typed, meta={"typed": typed})
    return S.add_message(chat, uid, "assistant", content)


def _user(nb, chat, text):
    S = nb["STORE"]
    return S.add_message(chat, S.chat(chat)["head_id"], "user", text, meta={"typed": text})


def _answer(fake, obj):
    fake["script"].append({"content": json.dumps(obj, ensure_ascii=False)})


def _sent(fake, n):
    """The user prompt of request n, and whether thinking was off."""
    body = fake["log"][n]
    return body["messages"][-1]["content"], body["chat_template_kwargs"].get("enable_thinking") is False


def _wait(cond, timeout=10):
    end = time.time() + timeout
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.05)
    return False


# ---------- cards ----------

def test_old_vocab_rows_become_word_cards(nb, tmp_path):
    p = tmp_path / "old.sqlite"
    con = sqlite3.connect(p)
    con.execute("CREATE TABLE vocab (id INTEGER PRIMARY KEY, term TEXT NOT NULL, lang TEXT NOT NULL DEFAULT '', "
                "translation TEXT NOT NULL DEFAULT '', note TEXT NOT NULL DEFAULT '', example TEXT NOT NULL DEFAULT '', "
                "due REAL NOT NULL, interval REAL NOT NULL DEFAULT 0, ease REAL NOT NULL DEFAULT 2.5, "
                "reps INTEGER NOT NULL DEFAULT 0, created REAL NOT NULL)")
    con.execute("INSERT INTO vocab (term, due, created) VALUES ('kalt', 0, 0)")
    con.commit()
    con.close()
    st = nb["Store"](p)
    try:
        assert st.one("SELECT kind FROM vocab WHERE term = 'kalt'")["kind"] == "word"
    finally:
        st.conn.close()


def test_save_card_kinds_and_duplicates(engine, nb, learner):
    chat = _german_story(nb, engine)
    S = nb["STORE"]
    assert learner.save_card(chat, "sentence", "Wie spät ist es jetzt eigentlich?", "jam berapa sih sekarang?")
    row = S.one("SELECT * FROM vocab WHERE term = ?", ("Wie spät ist es jetzt eigentlich?",))
    assert row["kind"] == "sentence" and row["lang"] == "de" and row["translation"] == "jam berapa sih sekarang?"
    assert not learner.save_card(chat, "word", "wie spät ist es jetzt eigentlich?")
    assert learner.save_card(chat, "word", "der Kühlschrank", "kulkas", "fridge", "Der Kühlschrank ist leer.")
    assert not learner.save_card(chat, "word", "Kühlschrank")  # the same noun without its article
    assert learner.save_card(chat, "word", "inscrutable", "susah ditebak", example="Her face was inscrutable as ever.")
    assert S.one("SELECT lang FROM vocab WHERE term = 'inscrutable'")["lang"] == "en"
    with pytest.raises(ValueError):
        learner.save_card(chat, "poem", "Erlkönig")
    assert all("kind" in r for r in engine.vocab_due(50))


# ---------- corrections ----------

def test_correction_of_german_in_a_player_message(engine, nb, fake, learner):
    chat = _german_story(nb, engine)
    S = nb["STORE"]
    text = 'I sit down. "Ich habe gestern in die Mensa gegessen." (Aku makan di Mensa kemarin.)'
    uid = _user(nb, chat, text)
    write = learner.skills(chat)["de"]["write"]
    n = len(fake["log"])
    _answer(fake, {"corrected": 'I sit down. "Ich habe gestern in der Mensa gegessen." (Aku makan di Mensa kemarin.)',
                   "natural": 'I sit down. "Gestern hab ich in der Mensa gegessen."',
                   "natural_tr": 'I sit down. "I ate at the canteen yesterday."',
                   "natural_id": 'Aku duduk. "Kemarin aku makan di Mensa."',
                   "why": ["Where something happens takes 'der' here: 'in der Mensa'."]})
    data = learner.correct(chat, uid)
    prompt, thinking_off = _sent(fake, n)
    assert thinking_off and "German and English" in prompt and "Keep their meaning" in prompt
    assert "plain English" in prompt and "street Indonesian" in prompt and "text in parentheses stay" in prompt
    assert "B1 learner" in prompt and len(fake["log"]) == n + 1
    assert data["lang"] == "de" and data["ok"] is False and data["original"] == text
    assert {"op": "del", "text": "die"} in data["diff"] and {"op": "add", "text": "der"} in data["diff"]
    assert data["diff"][0] == {"op": "same", "text": 'I sit down. "Ich habe gestern in'}
    assert set(data) == {"lang", "ok", "original", "corrected", "natural", "natural_tr", "natural_id", "why", "diff"}
    user = next(it for it in engine.display(chat)["items"] if it["kind"] == "user" and it["id"] == uid)
    assert user["correction"] == data
    card = S.one("SELECT * FROM vocab WHERE term = ?", (text,))
    assert card["kind"] == "mistake" and card["lang"] == "de" and "Mensa" in card["translation"] and "der" in card["note"]
    assert learner.skills(chat)["de"]["write"] == write + 1
    assert ("history", chat) in engine.events.items


def test_correct_lines_count_double_and_indonesian_is_left_alone(engine, nb, fake, learner):
    chat = _german_story(nb, engine)
    n = len(fake["log"])
    assert learner.correct(chat, _user(nb, chat, "Aku duduk di sebelahnya dan senyum.")) is None
    assert learner.correct(chat, _user(nb, chat, "Aku bilang \"makasih ya\" ke dia.")) is None
    assert len(fake["log"]) == n  # nothing to check: no request
    assert learner.foreign_part('Aku duduk. "Ich komme gleich wieder." (Aku segera kembali.)')[:2] == \
        ("de", "Ich komme gleich wieder.")
    assert learner.foreign_part("I think we should go now, it is late.")[:2] == ("en", "I think we should go now, it is late.")
    write = learner.skills(chat)["de"]["write"]
    cards = nb["STORE"].one("SELECT COUNT(*) AS n FROM vocab")["n"]
    uid = _user(nb, chat, 'Aku berdiri. "Ich komme gleich wieder." (Aku segera kembali.)')
    _answer(fake, {"corrected": "Ich komme gleich wieder.", "natural": "Bin gleich wieder da.",
                   "natural_tr": "Be right back.", "natural_id": "Bentar, aku balik lagi.", "why": ["Looks good."]})
    data = learner.correct(chat, uid)
    assert data["ok"] and data["why"] == [] and data["diff"] == [{"op": "same", "text": "Ich komme gleich wieder."}]
    assert data["natural_tr"] == "Be right back." and data["natural_id"] == "Bentar, aku balik lagi."
    assert learner.skills(chat)["de"]["write"] == write + 2
    assert nb["STORE"].one("SELECT COUNT(*) AS n FROM vocab")["n"] == cards  # no mistake card


def test_english_correction_has_no_english_version(engine, nb, fake, learner):
    chat = _german_story(nb, engine)
    uid = _user(nb, chat, "I am go to the library after the class.")
    _answer(fake, {"corrected": "I am going to the library after the class.", "natural": "I'm heading to the library after class.",
                   "natural_tr": "should be dropped", "natural_id": "Habis kelas aku ke perpus.",
                   "why": ["After 'am' the verb takes -ing: 'am going'."]})
    data = learner.correct(chat, uid)
    assert data["lang"] == "en" and data["natural_tr"] == "" and not data["ok"]
    assert {"op": "del", "text": "go"} in data["diff"] and {"op": "add", "text": "going"} in data["diff"]


def test_correction_waits_for_the_reply(engine, nb, fake, learner):
    import threading
    chat = _german_story(nb, engine)
    uid = _user(nb, chat, '"Ich gehe jetzt nach Hause." (Aku pulang sekarang.)')
    _answer(fake, {"corrected": "Ich gehe jetzt nach Hause.", "natural": "Ich geh jetzt heim.",
                   "natural_tr": "I'm heading home now.", "natural_id": "Aku cabut pulang ya.", "why": []})
    n = len(fake["log"])
    engine.busy = True  # a reply is being written: the server runs one request at a time
    t = threading.Thread(target=learner._correct_quietly, args=(chat, uid), daemon=True)
    t.start()
    time.sleep(0.8)
    assert len(fake["log"]) == n
    engine.busy = False
    t.join(10)
    assert nb["STORE"].msg(uid)["meta"]["correction"]["natural"] == "Ich geh jetzt heim."


def test_player_message_starts_a_correction_in_a_thread(engine, nb, fake, learner, monkeypatch):
    chat = _german_story(nb, engine)
    S = nb["STORE"]
    calls = []
    monkeypatch.setattr(learner, "_correct_quietly", lambda cid, uid: calls.append((cid, uid)))
    fake["script"].append({"content": "Frau Weber nods and turns back to the board."})
    engine.send(chat, '"Ich bin heute sehr müde." (Aku capek banget hari ini.)')
    wait_idle(engine)
    uid = [m for m in S.path(chat) if m["role"] == "user"][-1]["id"]
    assert _wait(lambda: calls == [(chat, uid)])
    # an edit is a new message: the old correction does not come along, the new text is checked
    S.update_message(uid, meta={**S.msg(uid)["meta"], "correction": {"ok": True}})
    fake["script"].append({"content": "Frau Weber smiles."})
    engine.edit(chat, uid, '"Ich bin heute so müde." (Aku capek banget hari ini.)')
    wait_idle(engine)
    new = [m for m in S.path(chat) if m["role"] == "user"][-1]
    assert new["id"] != uid and "correction" not in new["meta"]
    assert _wait(lambda: len(calls) == 2 and calls[1] == (chat, new["id"]))
    for text in ("Aku cuma diam.", "((ooc: Ich bin kurz weg.))"):  # Indonesian, or out of character: nothing
        fake["script"].append({"content": "Frau Weber waits."})
        engine.send(chat, text)
        wait_idle(engine)
    S.chat_settings(chat, learn_correct=False)
    fake["script"].append({"content": "Frau Weber waits."})
    engine.send(chat, '"Ich warte auf dich." (Aku nungguin kamu.)')
    wait_idle(engine)
    time.sleep(0.2)
    assert len(calls) == 2


# ---------- writing help, subjects ----------

def test_help_write_gives_three_levels_in_story_format(engine, nb, fake, learner):
    chat = _german_story(nb, engine)
    n = len(fake["log"])
    _answer(fake, {"options": [
        {"level": "A2", "text": "Darf ich hier sitzen?", "en": "May I sit here?", "id": "Boleh aku duduk sini?"},
        {"level": "level", "text": "„Ist der Platz neben dir noch frei?“ (Is the seat free?)",  # translation dropped
         "en": "Is the seat next to you free?", "id": "Kursi sebelah kamu kosong nggak?"},
        {"level": "native", "text": "\"Is hier noch frei?\"", "en": "This seat free?", "id": "Sini kosong?"}],
        "action": "I put my tray down next to her."})
    data = learner.help_write(chat, "aku taruh nampan terus tanya boleh duduk sini nggak")
    prompt, thinking_off = _sent(fake, n)
    assert thinking_off and "German" in prompt and "B1" in prompt and "doch, mal, halt" in prompt and "„...“" in prompt
    assert data["input"] == "aku taruh nampan terus tanya boleh duduk sini nggak" and data["lang"] == "de"
    assert [o["level"] for o in data["options"]] == ["A2", "level", "native"]
    assert [o["text"] for o in data["options"]] == ["„Darf ich hier sitzen?“", "„Ist der Platz neben dir noch frei?“",
                                                    "„Is hier noch frei?“"]
    assert data["options"][1]["label"] == "Your level (B1)" and data["options"][0]["en"] == "May I sit here?"
    assert data["options"][2]["id"] == "Sini kosong?" and data["action"] == "I put my tray down next to her."
    # a draft written in English is English practice: no English version, English quotes
    _answer(fake, {"options": [{"level": "A2", "text": "Can I sit here?", "en": "x", "id": "Boleh duduk sini?"},
                               {"level": "level", "text": "Is this seat taken?", "en": "x", "id": "Kursi ini kosong?"},
                               {"level": "native", "text": "Mind if I sit?", "en": "x", "id": "Boleh gabung?"}],
                   "action": ""})
    data = learner.help_write(chat, "I want to ask her if I can sit here with her")
    assert data["lang"] == "en" and [o["text"] for o in data["options"]][0] == '"Can I sit here?"'
    assert all(o["en"] == "" for o in data["options"]) and data["action"] == ""


def test_switch_subject_marks_changed_words_and_is_kept(engine, nb, fake, learner):
    chat = _german_story(nb, engine)
    sents = ["Ich wasche mir schnell die Hände.", "Du wäschst dir schnell die Hände.", "Er wäscht sich schnell die Hände.",
             "Sie wäscht sich schnell die Hände.", "Es wäscht sich schnell die Hände.", "Wir waschen uns schnell die Hände.",
             "Ihr wascht euch schnell die Hände.", "Sie waschen sich schnell die Hände.", "Sie waschen sich schnell die Hände."]
    _answer(fake, {"rows": [{"subject": "x", "sentence": s, "en": f"en {i}", "id": f"id {i}"} for i, s in enumerate(sents)]})
    data = learner.switch_subject(chat, "„Ich wasche mir schnell die Hände.“")
    assert data["text"] == "Ich wasche mir schnell die Hände."
    rows = data["rows"]
    assert [r["subject"] for r in rows] == ["ich", "du", "er", "sie (she)", "es", "wir", "ihr", "sie (they)", "Sie"]
    assert rows[0]["changed"] == [] and rows[1]["changed"] == ["Du", "wäschst", "dir"]
    assert rows[5]["changed"] == ["Wir", "waschen", "uns"] and rows[1]["en"] == "en 1" and rows[8]["id"] == "id 8"
    n = len(fake["log"])
    assert learner.switch_subject(chat, "Ich wasche mir  schnell die Hände.") == data and len(fake["log"]) == n


def test_switch_subject_asks_again_when_rows_are_missing(engine, nb, fake, learner):
    chat = _german_story(nb, engine)
    _answer(fake, {"rows": [{"subject": "ich", "sentence": "Ich trinke gern kalten Tee."}]})
    _answer(fake, {"rows": []})
    assert learner.switch_subject(chat, "Ich trinke gern kalten Tee.") is None


# ---------- background ----------

STUDY = ('Frau Weber glances at the inscrutable timetable on the wall and sighs, tapping her pen against the desk.\n\n'
         '"Die Mensa ist heute geschlossen. Wir essen beim Bäcker." (The canteen is closed today. We eat at the bakery.) '
         'She shrugs. "Hast du einen Schirm dabei?" (Do you have an umbrella with you?)')


def _items():
    def item(n, chunks):
        return {"n": n, "chunks": chunks, "en": [{"text": c["gloss"], "chunk": i + 1} for i, c in enumerate(chunks)],
                "id": [{"text": c["text"], "chunk": i + 1} for i, c in enumerate(chunks)]}
    return [item(1, [{"text": "Die Mensa", "role": "subject", "gloss": "the canteen", "gender": "f", "article": "die"},
                     {"text": "ist", "role": "verb", "gloss": "is"}, {"text": "heute", "role": "time", "gloss": "today"},
                     {"text": "geschlossen", "role": "other", "gloss": "closed"}]),
            item(2, [{"text": "Wir", "role": "subject", "gloss": "we"}, {"text": "essen", "role": "verb", "gloss": "eat"},
                     {"text": "beim Bäcker", "role": "place", "gloss": "at the baker", "gender": "m"}]),
            item(3, [{"text": "Hast", "role": "verb", "gloss": "have"}, {"text": "du", "role": "subject", "gloss": "you"},
                     {"text": "einen Schirm", "role": "object", "gloss": "an umbrella", "gender": "M", "article": "der"},
                     {"text": "dabei", "role": "place", "gloss": "with you", "gender": "x"}])]


def test_a_refused_request_waits_and_is_not_asked_every_tick(engine, nb, fake, learner, monkeypatch):
    """A server error used to escape study() before its try was counted: the same reply was asked again every 3 s,
    thousands of times. Now the try counts, the background waits, and the trace keeps the server's reason."""
    chat = _german_story(nb, engine)
    root = _reply(nb, chat, STUDY)
    engine.active_chat = chat
    monkeypatch.setitem(fake, "enforce_len", True)
    monkeypatch.setitem(fake, "max_len", 10)
    n = len(fake["log"])
    with pytest.raises(Exception) as err:
        learner._once()
    assert "maximum context length is 10" in str(err.value)  # the server's own reason, not only "Bad Request"
    assert len(fake["log"]) == n + 1 and list(learner._tries.values()) == [1]
    assert [k[0] for k in learner._tries] == [root]
    assert learner._errors == 1 and learner._pause > time.time() + 50
    learner._once()  # waiting: nothing is asked
    assert len(fake["log"]) == n + 1
    learner._pause = 0
    with pytest.raises(Exception):
        learner._once()
    assert list(learner._tries.values()) == [2] and learner._pause > time.time() + 110  # longer the second time
    learner._pause = 0
    learner._once()  # given up after two tries: the next tick asks nothing about this reply
    assert len(fake["log"]) == n + 2 and learner._errors == 0


def test_a_picked_choice_is_not_corrected(engine, nb, learner, monkeypatch):
    chat = _german_story(nb, engine)
    started = []
    monkeypatch.setattr(learner, "_correct_quietly", lambda *a, **k: started.append(a[1]))
    pick = 'A) Jawab German kalem "Ja. Ich bin hier." D) Switch ke English C) Jawab English santai'
    learner.on_player_message(chat, _user(nb, chat, pick), pick)
    own = "Ich bin heute sehr müde, weil ich lange gelernt habe."
    uid = _user(nb, chat, own)
    learner.on_player_message(chat, uid, own)
    time.sleep(0.3)
    assert started == [uid]


def test_background_breakdown_nouns_words_and_hard_words(engine, nb, fake, learner):
    chat = _german_story(nb, engine)
    S = nb["STORE"]
    root = _reply(nb, chat, STUDY)
    assert learner._todo(chat, 3) == [(chat, root)]
    engine.vocab_add("geschlossen", "tutup", lang="de")  # already in the deck: not added again
    n = len(fake["log"])
    _answer(fake, {"items": _items(), "nouns": {"Mensa": "f", "Bäcker": "m", "Schirm": "m", "Tisch": "m", "Wand": "q"},
                   "words": [{"lemma": "der Schirm", "en": "umbrella", "id": "payung", "example": "Hast du einen Schirm dabei?"},
                             {"lemma": "geschlossen", "en": "closed", "id": "tutup", "example": "Die Mensa ist heute geschlossen."},
                             {"lemma": "der Bäcker", "en": "baker", "id": "tukang roti", "example": "not from the text"}]})
    _answer(fake, {"hard": [{"word": "inscrutable", "id": "susah dimengerti"}, {"word": "flabbergasted", "id": "kaget"}]})
    assert learner.study(chat, root)
    assert len(fake["log"]) == n + 2  # one request for all German lines, one for the English words
    prompt, thinking_off = _sent(fake, n)
    assert thinking_off and "1. Die Mensa ist heute geschlossen." in prompt and "3. Hast du einen Schirm dabei?" in prompt
    assert '"gender"' in prompt and "B1 learner" in prompt
    hard_prompt, _ = _sent(fake, n + 1)
    assert "inscrutable timetable" in hard_prompt and "Hast du einen Schirm" not in hard_prompt
    item = engine.display(chat)["items"][-1]
    assert item["nouns"] == {"Mensa": "f", "Bäcker": "m", "Schirm": "m"}
    assert item["hard"] == [{"word": "inscrutable", "id": "susah dimengerti"}]
    # the word-order entries are the Translator's: a click on a line is answered at once
    tr = nb["Translator"](engine)
    one = tr.word_order(chat, "Hast du einen Schirm dabei?")
    assert one["chunks"][2] == {"text": "einen Schirm", "role": "object", "gloss": "an umbrella", "gender": "m",
                                "article": "der"}
    assert "gender" not in one["chunks"][3]
    line = tr.word_order(chat, "„Die Mensa ist heute geschlossen. Wir essen beim Bäcker.“")
    assert len(line["chunks"]) == 7 and line["chunks"][6]["article"] == "der" and line["en"][4] == {"text": "we", "chunk": 5}
    assert tr.word_order(chat, "Die Mensa ist heute geschlossen.")["chunks"][0]["gender"] == "f"
    assert len(fake["log"]) == n + 2
    cards = {r["term"]: r for r in S.q("SELECT * FROM vocab WHERE term IN ('der Schirm', 'geschlossen', 'der Bäcker')")}
    assert cards["der Schirm"]["kind"] == "word" and cards["der Schirm"]["translation"] == "payung"
    assert cards["der Schirm"]["note"] == "umbrella" and cards["der Schirm"]["example"] == "Hast du einen Schirm dabei?"
    assert cards["geschlossen"]["translation"] == "tutup"  # the old card stayed
    assert cards["der Bäcker"]["example"] == "Wir essen beim Bäcker."  # an example not in the text is replaced
    assert learner._todo(chat, 3) == [] and learner.study(chat, root) and len(fake["log"]) == n + 2


def test_background_work_follows_the_settings(engine, nb, fake, learner):
    chat = _german_story(nb, engine)
    S = nb["STORE"]
    root = _reply(nb, chat, '"Der Zug nach Hamburg fährt gleich ab." (The train to Hamburg leaves soon.)')
    engine.active_chat = chat
    assert learner._next_auto() == (chat, root)
    S.chat_settings(chat, learn_vocab=False)
    _answer(fake, {"items": [{"n": 1, "chunks": [{"text": "Der Zug", "role": "subject", "gloss": "the train", "gender": "m"}],
                              "en": [{"text": "The train", "chunk": 1}], "id": [{"text": "Keretanya", "chunk": 1}]}],
                   "nouns": {"Zug": "m", "Hamburg": "n"}, "words": [{"lemma": "der Zug", "en": "train", "id": "kereta"}]})
    assert learner.study(chat, root)  # English narration too short for hard words: one request
    assert not S.one("SELECT id FROM vocab WHERE term = 'der Zug'")  # learn_vocab off: no cards
    assert engine.display(chat)["items"][-1]["nouns"] == {"Zug": "m", "Hamburg": "n"}
    assert "hard" not in engine.display(chat)["items"][-1]
    S.chat_settings(chat, learn_wo=False)
    root2 = _reply(nb, chat, '"Der Bus kommt heute leider später." (The bus is late today.)')
    learner._seen = None
    assert learner._next_auto() is None and not learner.study(chat, root2)  # both off: nothing in the background
    S.chat_settings(chat, learn_wo=True)
    _answer(fake, {"oops": 1})
    _answer(fake, {"oops": 2})
    assert not learner.study(chat, root2) and not learner.study(chat, root2)
    assert learner._todo(chat, 3) == []  # given up after two unusable answers


def test_word_order_keeps_noun_gender(engine, nb, fake):
    chat = _german_story(nb, engine)
    tr = nb["Translator"](engine)
    n = len(fake["log"])
    _answer(fake, {"chunks": [{"text": "Das Fenster", "role": "subject", "gloss": "the window", "gender": "n"},
                              {"text": "klemmt", "role": "verb", "gloss": "sticks", "gender": "f", "article": "die"}],
                   "en": [{"text": "The window", "chunk": 1}, {"text": "sticks", "chunk": 2}],
                   "id": [{"text": "Jendelanya", "chunk": 1}, {"text": "macet", "chunk": 2}]})
    data = tr.word_order(chat, "Das Fenster klemmt schon wieder.")
    assert data["chunks"][0]["gender"] == "n" and data["chunks"][0]["article"] == "das"
    assert "gender" in data["chunks"][1]  # the model's call; kept as given when valid
    assert "dictionary article" in _sent(fake, n)[0]


# ---------- practice ----------

def test_challenge_and_its_check(engine, nb, fake, learner):
    chat = _german_story(nb, engine)
    _reply(nb, chat, 'Frau Weber looks up. "Kannst du mir kurz deinen Kuli leihen?" (Can you lend me your pen for a sec?)')
    _answer(fake, {"items": [{"en": "Can you lend me your pen?", "id": "Pinjem pulpen kamu bentar dong?"}]})
    ch = learner.challenge(chat, "de")
    assert ch == {"lang": "de", "prompt_id": "Pinjem pulpen kamu bentar dong?",
                  "ref": "Kannst du mir kurz deinen Kuli leihen?", "source": "story"}
    n = len(fake["log"])
    assert learner.challenge(chat, "de")["prompt_id"] == ch["prompt_id"] and len(fake["log"]) == n  # meaning kept
    write = learner.skills(chat)["de"]["write"]
    _answer(fake, {"score": 75, "corrected": "Kannst du mir deinen Kuli leihen?", "natural": "Leihst du mir kurz deinen Kuli?",
                   "natural_tr": "Lend me your pen for a sec?", "natural_id": "Pinjem pulpen bentar?",
                   "why": ["Kuli is masculine: 'deinen Kuli'."]})
    res = learner.challenge_check(chat, "Kannst du mir deine Kuli leihen?", ch["ref"], "de", ch["prompt_id"])
    prompt, thinking_off = _sent(fake, n)
    assert thinking_off and "Pinjem pulpen kamu bentar dong?" in prompt and ch["ref"] in prompt
    assert res["score"] == 75 and res["ref"] == ch["ref"] and not res["ok"] and res["lang"] == "de"
    assert {"op": "del", "text": "deine"} in res["diff"] and {"op": "add", "text": "deinen"} in res["diff"]
    assert learner.skills(chat)["de"]["write"] == write + 1
    assert learner.challenge(engine.new_chat("rp", "leer"), "de") is None  # no story lines yet


def test_english_challenge_uses_narration_sentences(engine, nb, fake, learner):
    chat = _german_story(nb, engine)
    _reply(nb, chat, "The rain drums against the tall windows of the lecture hall all morning long.\n\n"
                     '"Guten Morgen." (Good morning.)')
    _answer(fake, {"items": [{"en": "x", "id": "Hujan ngetuk-ngetuk jendela aula seharian."}]})
    ch = learner.challenge(chat, "en")
    assert ch["lang"] == "en" and ch["ref"].startswith("The rain drums") and ch["prompt_id"].startswith("Hujan")


def test_session_has_due_cards_lines_and_a_line_to_shadow(engine, nb, fake, learner):
    chat = _german_story(nb, engine)
    engine.vocab_add("die Haltestelle", "halte", lang="de")
    _reply(nb, chat, 'Frau Weber points outside. "Die Straßenbahn hält direkt vor der Uni." (The tram stops right in front '
                     'of the university.) She smiles. "Morgen schreiben wir einen Test über Kapitel drei."')
    _answer(fake, {"items": [{"en": "x", "id": "Tramnya berhenti pas di depan kampus."},
                             {"en": "Tomorrow we write a test on chapter three.", "id": "Besok kita ujian bab tiga."}]})
    n = len(fake["log"])
    data = learner.session(chat)
    assert any(r["term"] == "die Haltestelle" and r["kind"] == "word" for r in data["due"]) and len(data["due"]) <= 10
    assert data["lines"] == [  # the story's own translation wins; a line without one gets the model's
        {"text": "Die Straßenbahn hält direkt vor der Uni.", "en": "The tram stops right in front of the university.",
         "id": "Tramnya berhenti pas di depan kampus."},
        {"text": "Morgen schreiben wir einen Test über Kapitel drei.", "en": "Tomorrow we write a test on chapter three.",
         "id": "Besok kita ujian bab tiga."}]
    assert data["shadow"] == {"text": "Die Straßenbahn hält direkt vor der Uni.", "lang": "de"}
    assert len(fake["log"]) == n + 1 and "exactly 2 items" in _sent(fake, n)[0]


# ---------- skills ----------

def test_skills_start_at_the_story_level_and_add_up(nb, engine, learner):
    chat = _german_story(nb, engine, skill=55)
    S = nb["STORE"]
    S.meta_set("learn_skills", None)
    s = learner.skills(chat)
    assert set(s) >= {"de", "en"} and set(s["de"]) == {"listen", "speak", "read", "write", "level"}
    assert s["de"]["read"] == 55 and s["de"]["level"] == "B1" and s["en"]["level"] == "B1"
    s = learner.skill_add("de", "speak", 3, chat)
    assert s["de"]["speak"] == 58 and s["de"]["listen"] == 55
    assert learner.skill_add("de", "speak", 500, chat)["de"]["speak"] == 100  # capped
    with pytest.raises(ValueError):
        learner.skill_add("de", "dance", 1)
    assert learner.level(engine.new_chat("chat", "x"), "en") == "B1"


# ---------- the widget commands ----------

@pytest.fixture()
def app(nb, engine, learner, monkeypatch):
    a = nb["CHAT_APP"]
    monkeypatch.setattr(a, "engine", engine)
    monkeypatch.setattr(a, "learner", learner)
    monkeypatch.setattr(a, "tr", learner.tr)
    old = a.w.chat
    yield a
    a.w.chat = old


def _aux(app, kind, t0, timeout=10):
    assert _wait(lambda: (app.w.aux or {}).get("kind") == kind and app.w.aux["n"] >= t0, timeout), app.w.toast
    return app.w.aux["data"]


def test_widget_commands(app, engine, nb, fake):
    chat = _german_story(nb, engine)
    app.w.chat = {"id": chat}
    t0 = time.time()
    app._run_command({"action": "skills"})
    assert set(_aux(app, "skills", t0)) >= {"de", "en"}
    app._run_command({"action": "skill_add", "lang": "en", "skill": "listen", "points": 2})
    assert _aux(app, "skills", t0)["en"]["listen"] >= 2
    app._run_command({"action": "save_card", "kind": "sentence", "term": "Ich hätte gern einen Milchkaffee, bitte."})
    assert "added to your cards" in app.w.toast["text"]
    app._run_command({"action": "save_card", "kind": "sentence", "term": "Ich hätte gern einen Milchkaffee, bitte."})
    assert "already in your cards" in app.w.toast["text"]
    app._run_command({"action": "save_card", "kind": "nope", "term": "x"})
    assert app.w.toast["kind"] == "error"
    _answer(fake, {"options": [{"level": "A2", "text": "Ich bin spät.", "en": "I am late.", "id": "Aku telat."}], "action": ""})
    t0 = time.time()
    app._run_command({"action": "help_write", "text": "aku telat"})
    data = _aux(app, "help_write", t0)
    assert data["options"] == [{"level": "A2", "label": "Simple (A2)", "text": "„Ich bin spät.“", "en": "I am late.",
                                "id": "Aku telat."}]
    _reply(nb, chat, 'Frau Weber nods. "Wir sehen uns morgen in der Bibliothek." (See you tomorrow in the library.)')
    _answer(fake, {"items": [{"en": "See you tomorrow in the library.", "id": "Sampai besok di perpus."}]})
    t0 = time.time()
    app._run_command({"action": "session"})
    assert _aux(app, "session", t0)["shadow"]["text"] == "Wir sehen uns morgen in der Bibliothek."
    t0 = time.time()
    app._run_command({"action": "challenge", "lang": "de"})
    assert _aux(app, "challenge", t0)["ref"] == "Wir sehen uns morgen in der Bibliothek."  # meaning kept: instant
    _answer(fake, {"score": 100, "corrected": "Bis morgen!", "natural": "Bis morgen!", "natural_tr": "See you tomorrow!",
                   "natural_id": "Sampai besok!", "why": []})
    t0 = time.time()
    app._run_command({"action": "challenge_check", "answer": "Bis morgen!", "ref": "Bis morgen.", "lang": "de",
                      "prompt_id": "Sampai besok."})
    res = _aux(app, "challenge_result", t0)
    assert res["ok"] and res["score"] == 100 and res["ref"] == "Bis morgen."
    _answer(fake, {"rows": []})
    _answer(fake, {"rows": []})
    t0 = time.time()
    app._run_command({"action": "switch_subject", "text": "Ich lerne jeden Abend Vokabeln."})
    assert _wait(lambda: "switch the subject" in (app.w.toast or {}).get("text", "") and app.w.toast["n"] >= t0)


def test_word_order_requests_run_one_at_a_time_newest_first(nb):
    import threading as _th
    import time as _t
    from types import SimpleNamespace
    calls, gate, answers = [], _th.Event(), []

    def slow(cid, text, stop=None):
        calls.append(text)
        if len(calls) == 1:
            gate.wait(2)
        return {"text": text, "chunks": [{"text": text, "role": "other", "gloss": ""}], "en": [], "id": []}

    def aux(kind, data, req=None, chat_id=None):
        answers.append((data, req))
        app.w.aux = {"kind": kind, "data": data, "req": req, "chat_id": chat_id}
    app = SimpleNamespace(_cur=lambda: 1, tr=SimpleNamespace(word_order=slow), w=SimpleNamespace(aux=None),
                          _toast=lambda *a, **k: None, _aux=aux)
    for i, t in enumerate(("eins", "zwei", "drei", "vier")):
        app._req = i + 1
        nb["ChatApp"].c_wordorder(app, t)
    gate.set()
    for _ in range(50):
        if not getattr(app, "_wo_running", False):
            break
        _t.sleep(0.05)
    assert calls == ["eins", "vier"] and app.w.aux["data"]["text"] == "vier"
    # the lines skipped for a newer one are answered too, so the page stops waiting for them
    assert ({"text": "zwei", "skipped": True}, 2) in answers and ({"text": "drei", "skipped": True}, 3) in answers
    assert app.w.aux["req"] == 4
