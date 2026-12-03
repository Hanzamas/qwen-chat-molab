"""Indonesian versions of story replies, word-order breakdowns, and AI-writing tells in narration."""
import json

from conftest import wait_idle
from test_lang import _german_story

REPLY = ('Frau Weber looks up from her notes.\n\n'
         '"Wir brauchen einen Partner." (We need a partner.) She points at the empty chair.')


def _reply(engine, nb, fake, chat):
    fake["script"].append({"content": REPLY})
    engine.send(chat, "I sit down.")
    wait_idle(engine)
    return engine.display(chat)["items"][-1]


def test_reply_gets_an_indonesian_version(engine, nb, fake):
    chat = _german_story(nb, engine)
    bot = _reply(engine, nb, fake, chat)
    tr = nb["Translator"](engine)
    n = len(fake["log"])
    fake["script"].append({"content": json.dumps({"paras": ["Frau Weber ngangkat kepala dari catatannya.",
                                                            "\"Kita butuh partner.\" Dia nunjuk kursi kosong."]})})
    assert tr.translate(chat, bot["root"])
    body = json.dumps(fake["log"][n], ensure_ascii=False)
    assert "street Indonesian" in body and "Frau Weber" in body and "exactly 2 items" in body
    item = engine.display(chat)["items"][-1]
    assert item["tr_id"] == ["Frau Weber ngangkat kepala dari catatannya.", "\"Kita butuh partner.\" Dia nunjuk kursi kosong."]
    nb["STORE"].update_message(item["answer_id"], content=REPLY + " She waits.")
    assert "tr_id" not in engine.display(chat)["items"][-1]  # the text changed: the old version no longer fits


def test_stiff_or_misaligned_translations_are_redone(engine, nb, fake):
    chat = _german_story(nb, engine)
    bot = _reply(engine, nb, fake, chat)
    tr = nb["Translator"](engine)
    stiff = ["Frau Weber merupakan dosen tersebut yang melakukan pengecekan terhadap catatan.",
             "Seorang dosen tersebut menunjuk sebuah kursi."]
    fake["script"] += [{"content": json.dumps({"paras": ["cuma satu"]})},            # wrong count: asked again
                       {"content": json.dumps({"paras": stiff})},                     # too stiff: rewritten once
                       {"content": json.dumps({"paras": ["Frau Weber ngecek catatannya.", "Dia nunjuk kursi kosong."]})}]
    assert tr.translate(chat, bot["root"])
    assert engine.display(chat)["items"][-1]["tr_id"] == ["Frau Weber ngecek catatannya.", "Dia nunjuk kursi kosong."]


def test_word_order_is_made_once_and_kept(engine, nb, fake):
    chat = _german_story(nb, engine)
    tr = nb["Translator"](engine)
    fake["script"].append({"content": json.dumps({
        "chunks": [{"text": "Wir", "role": "subject", "gloss": "we"}, {"text": "brauchen", "role": "verb", "gloss": "need"},
                   {"text": "einen Partner", "role": "object", "gloss": "a partner"}],
        "en": [{"text": "We", "chunk": 1}, {"text": "need", "chunk": 2}, {"text": "a partner", "chunk": 3}],
        "id": [{"text": "Kita", "chunk": 1}, {"text": "butuh", "chunk": 2}, {"text": "partner", "chunk": 3}, {"text": "x", "chunk": 9}]})})
    data = tr.word_order(chat, "Wir brauchen einen Partner.")
    assert [c["role"] for c in data["chunks"]] == ["subject", "verb", "object"] and len(data["id"]) == 3  # chunk 9 dropped
    n = len(fake["log"])
    assert tr.word_order(chat, "Wir  brauchen einen Partner.") == data and len(fake["log"]) == n  # kept: no new request


def test_ai_tells_in_narration(nb):
    tells = nb["SLOP"].tells
    text = ("The room was a tapestry of noise, palpable and bright. It wasn't fear. It was something older. "
            "She smiled — slow. He waited. Nobody moved. Then silence. "
            '"Not just a test, but a promise," Lotte says.')
    found = " | ".join(tells(text))
    assert "tapestry" in found and "palpable" in found and "'not X but Y'" in found and "em dashes" in found
    assert "staccato" in found
    assert tells("Lena pushes the worksheet across the desk and taps the second question with her pen. "
                 "You read it twice before the words settle, and by then she has already started on the first one.") == []


def test_language_block_leads_the_prompt(engine, nb):
    chat = _german_story(nb, engine)
    text = nb["PROMPT"].system_text(chat)
    assert text.startswith("# Language and voice") and text.index("# Language and voice") < text.index("You are the narrator")
    assert "German lines: the whole sentence in quotes" in text and "doch, mal, halt" in text and "no em dashes" in text


def test_card_text_that_fights_the_language_rules(engine, nb):
    C = nb["CARDS"]
    world = C.save(None, "world", {"name": "Kampus", "realworld": "tidak"})
    sc = C.save(None, "scenario", {"title": "Hari pertama", "start_time": "2026-11-23 08:00", "opening": "Saal 2."})
    persona = C.save(None, "persona", {"name": "Hanz"})
    style = C.save(None, "style", {"narration_lang": "English", "rules": ["Tulis narasi dalam bahasa Indonesia natural.",
                                                                          "[A] Status di awal, [C] Problems di akhir."]})
    gm = C.save(None, "gm", {"format": "prosa"})
    chat = engine.start_story({"world": world, "scenario": sc, "persona": persona, "character": [], "gm": gm, "style": style})
    found = nb["PROMPT"].conflicts(nb["PROMPT"].ctx(chat))
    assert ("Style card, field rules", "asks for Indonesian narration") in found
    assert ("Style card, field rules", "asks for status, menu or world blocks inside the reply") in found


def test_machine_made_prose_is_flagged_and_reminded(engine, nb, fake):
    chat = _german_story(nb, engine)
    fake["script"].append({"content": "The hall was a tapestry of whispers, palpable and heavy. It wasn't fear. It was something "
                                      "older.\n\nFrau Weber waits by the board."})
    engine.send(chat, "I wait.")
    wait_idle(engine)
    flags = [f for f in engine.display(chat)["items"][-1]["flags"] if f["kind"] == "slop"]
    assert flags and "tapestry" in flags[0]["text"]
    assert "machine-made" in nb["STORE"].chat(chat)["settings"]["lang_fix"]["text"]
