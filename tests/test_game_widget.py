"""Game mode in the widget: the ChatApp commands (each answers the page with its request id and chat, and with
{error, ...echo} when it fails), game events forwarded as aux game_event with a fresh game panel, the panel sent when a
chat opens, and the text the reader inserted reaching the message's meta."""
import json
import time

import pytest

from conftest import wait_idle
from test_game import BOSS, GAME_KEYS, QUEST, _reply, boss_rules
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
    fake["fail_next"] = False
    clean()


@pytest.fixture()
def learner(nb, engine):
    lr = nb["Learner"](engine, nb["Translator"](engine))
    yield lr
    lr.retire()
    lr.tr.retire()


@pytest.fixture()
def app(nb, engine, learner, monkeypatch):
    a = nb["CHAT_APP"]
    monkeypatch.setattr(a, "engine", engine)
    monkeypatch.setattr(a, "learner", learner)
    monkeypatch.setattr(a, "tr", learner.tr)
    learner.game_listeners.append(a._on_game)  # what __init__ does for the app's own learner
    old = a.w.chat
    a.w.aux = {}
    yield a
    a.w.chat = old


@pytest.fixture()
def auxes(app):
    """Every aux the app sends (the trait keeps only the last one)."""
    got = []

    def rec(change):
        got.append(dict(change["new"] or {}))
    app.w.observe(rec, names="aux")
    yield got
    app.w.unobserve(rec, names="aux")


def _answer(fake, obj):
    fake["script"].append({"content": json.dumps(obj, ensure_ascii=False)})


def _wait(cond, timeout=10):
    end = time.time() + timeout
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.03)
    return False


def _for(auxes, kind, req, timeout=10):
    """The answer of request `req` (it may come from a thread)."""
    hit = lambda: [a for a in auxes if a.get("kind") == kind and a.get("req") == req]  # noqa: E731
    assert _wait(lambda: hit(), timeout), [(a.get("kind"), a.get("req")) for a in auxes]
    return hit()[-1]


def _run(app, auxes, action, req, kind=None, **payload):
    app._run_command({"action": action, "req": req, **payload})
    return _for(auxes, kind or action, req)


def test_the_app_listens_to_its_own_learner(nb):
    app = nb["CHAT_APP"]
    assert any(getattr(f, "__func__", None) is nb["ChatApp"]._on_game and getattr(f, "__self__", None) is app
               for f in app.learner.game_listeners)


def test_game_commands_answer_with_req_and_chat(app, engine, nb, auxes):
    chat = _german_story(nb, engine, game=True)
    app.w.chat = {"id": chat}
    a = _run(app, auxes, "game", 1)
    assert a["chat_id"] == chat and a["data"]["on"] and a["data"]["chat_id"] == chat and a["data"]["lang"] == "de"
    assert a["data"]["reader"]["band"] == "A0" and len(a["data"]["chunks"]) == 6
    a = _run(app, auxes, "reader_set", 2, "game", lang="de", value=35)
    assert a["chat_id"] == chat and a["data"]["reader"]["band"] == "A2" and a["data"]["reader"]["value"] == 35
    a = _run(app, auxes, "reader_adjust", 3, "game", lang="de", direction="easier")
    assert a["data"]["reader"]["value"] == 32
    assert "feels too hard" in json.dumps(nb["STORE"].chat(chat)["settings"])  # the next turn's note
    a = _run(app, auxes, "game_set", 4, "game", on=False)
    assert a["data"]["on"] is False and a["data"]["chunks"] == [] and app.w.chat["settings"]["learn_game"] is False
    a = _run(app, auxes, "game_set", 5, "game", on=True)
    assert a["data"]["on"] is True and app.w.chat["settings"]["learn_game"] is True
    engine.vocab_add("Feierabend", "end of the working day", lang="de")
    nb["STORE"].x("UPDATE vocab SET rarity = 'epic' WHERE term = 'Feierabend'")
    a = _run(app, auxes, "collection", 6)
    assert a["chat_id"] == chat and a["data"]["lang"] == "de" and a["data"]["total"] == 1
    assert a["data"]["by_rarity"]["epic"] == 1 and a["data"]["words"][0]["term"] == "Feierabend"
    a = _run(app, auxes, "daily", 7)
    assert [c["term"] for c in a["data"]["cards"]] == ["Feierabend"] and a["data"]["done_today"] is False
    a = _run(app, auxes, "daily_done", 8)
    assert a["chat_id"] == chat and a["data"]["bonus"] is True and a["data"]["done_today"] is True
    assert _run(app, auxes, "daily_done", 9)["data"]["bonus"] is False  # once a day
    assert app._req is None


def test_quest_and_boss_answer_from_the_reader_lane(app, engine, nb, fake, learner, auxes, monkeypatch):
    LLM_CLIENT, LLM = nb["LLM_CLIENT"], nb["LLM"]
    chat = _german_story(nb, engine, game=True)
    app.w.chat = {"id": chat}
    learner.reader_set("de", 12)
    seen = []
    for name in ("quest_new", "boss", "boss_check"):
        real = getattr(learner, name)
        monkeypatch.setattr(learner, name, (lambda real: lambda *a, **k: (seen.append(LLM_CLIENT.priority()), real(*a, **k))[1])(real))
    _reply(nb, chat, "Frau Weber stands at the café counter and orders. The barista looks at you.")
    _answer(fake, QUEST)
    a = _run(app, auxes, "quest_new", 11, "quest")
    q = a["data"]
    assert a["chat_id"] == chat and q["title"] == "Order a coffee" and q["hint_chunks"] == ["de_kaffee_bitte", "de_bitte"]
    # the event and a fresh panel with the quest came before the answer
    assert any(x["kind"] == "game_event" and x["data"]["type"] == "quest_new" and x["chat_id"] == chat for x in auxes)
    assert any(x["kind"] == "game" and [y["id"] for y in x["data"]["quests"]["active"]] == [q["id"]] for x in auxes)
    _answer(fake, {"oops": 1})
    a = _run(app, auxes, "quest_new", 12, "quest")  # unusable: a quest made from a phrase of the kit instead
    assert a["data"]["template"] and a["data"]["title"] == "Use a phrase" and a["chat_id"] == chat
    a = _run(app, auxes, "quest_skip", 13, "game", qid=q["id"])
    assert [x["title"] for x in a["data"]["quests"]["active"]] == ["Use a phrase"]
    # the boss: not ready yet, then ready when the bar is full
    a = _run(app, auxes, "boss", 14)
    assert "isn't ready" in a["data"]["error"]
    learner._gain(chat, "de", 13, "test")
    _answer(fake, BOSS)
    boss_rules(fake)
    a = _run(app, auxes, "boss", 15)
    b = a["data"]
    assert a["chat_id"] == chat and b["from"] == "Frau Weber" and len(b["questions"]) == 3 and b["text"] == BOSS["text"]
    _answer(fake, {"corrected": "Ja, bis morgen!", "natural": "Alles klar, bis morgen!", "natural_tr": "Okay, see you!",
                   "natural_id": "Oke, sampai besok!", "why": []})
    auxes.clear()
    a = _run(app, auxes, "boss_check", 16, "boss_result", id=b["id"], answers=[x["answer"] for x in b["questions"]],
             reply="Ja, bis morgen!")
    r = a["data"]
    assert r["id"] == b["id"] and r["passed"] and r["score"] == 100 and r["right"] == [True, True, True]
    assert r["band_before"] == "A1" and r["band_after"] == "A2" and r["reply_fix"]["ok"]
    types = [x["data"].get("type") for x in auxes if x["kind"] == "game_event"]
    assert "boss_passed" in types and "level_up" in types
    # a boss is checked once: the second check answers with the error and the boss's id
    a = _run(app, auxes, "boss_check", 17, "boss_result", id=b["id"], answers=[0, 0, 0])
    assert a["data"]["id"] == b["id"] and "over" in a["data"]["error"]
    assert seen and set(seen) == {LLM.ASKED}


def test_game_command_failures_answer_with_the_echo(app, engine, nb, auxes):
    chat = _german_story(nb, engine, game=True)
    app.w.chat = {"id": chat}
    a = _run(app, auxes, "reader_set", 21, "game", lang="xx1", value=3)
    assert a["data"]["lang"] == "xx1" and a["data"]["error"] and a["chat_id"] == chat
    a = _run(app, auxes, "reader_adjust", 22, "game", lang="de", direction="sideways")
    assert a["data"]["direction"] == "sideways" and a["data"]["lang"] == "de" and "direction" in a["data"]["error"]
    a = _run(app, auxes, "quest_skip", 23, "game", qid="q-gone")
    assert a["data"] == {"error": "That quest is no longer there.", "qid": "q-gone"}
    a = _run(app, auxes, "collection", 24, lang="?!")
    assert a["data"]["lang"] == "?!" and a["data"]["error"]
    a = _run(app, auxes, "boss_check", 25, "boss_result", id="b-gone", answers=[0, 0, 0])
    assert a["data"]["id"] == "b-gone" and a["data"]["error"]
    # fields missing: the call itself fails, and the page still gets its answer
    a = _run(app, auxes, "reader_adjust", 26, "game")
    assert a["data"]["error"].startswith("TypeError") and a["data"]["lang"] == "" and a["data"]["direction"] == ""
    a = _run(app, auxes, "boss_check", 27, "boss_result")
    assert a["data"]["error"].startswith("TypeError") and a["data"]["id"] == ""
    app.w.chat = {"id": None}
    a = _run(app, auxes, "game_set", 28, "game", on=True)
    assert a["data"] == {"error": "That chat is no longer there.", "on": True}
    a = _run(app, auxes, "quest_new", 29, "quest")
    assert "story chat" in a["data"]["error"]


def test_game_events_go_to_the_page_with_a_fresh_panel(app, engine, nb, learner, auxes):
    chat = _german_story(nb, engine, game=True)
    app.w.chat = {"id": chat}
    learner.reader_set("de", 9)
    learner._gain(chat, "de", 2, "boss", earned=False)  # 11: A1 (points from play alone stop at the top of A0)
    evs = [a for a in auxes if a["kind"] == "game_event"]
    assert [a["data"]["type"] for a in evs] == ["xp", "level_up", "badge"]
    assert all(a["chat_id"] == chat and a["req"] is None for a in evs)
    assert evs[1]["data"] == {"type": "level_up", "lang": "de", "band": "A1"} and evs[2]["data"]["id"] == "band_A1"
    assert evs[0]["data"]["gain"] == 2 and evs[0]["data"]["reader"]["band"] == "A1"
    panels = [a for a in auxes if a["kind"] == "game"]
    assert panels and panels[-1]["chat_id"] == chat and panels[-1]["req"] is None
    assert panels[-1]["data"]["reader"]["band"] == "A1"
    assert any(b["id"] == "band_A1" and b["at"] for b in panels[-1]["data"]["badges"])
    # an event of another chat keeps its chat id (the page drops it); the panel is the open chat's
    other = _german_story(nb, engine, game=True)
    auxes.clear()
    learner._badge(other, "first_quest")
    assert auxes[0]["kind"] == "game_event" and auxes[0]["chat_id"] == other
    assert auxes[-1]["kind"] == "game" and auxes[-1]["chat_id"] == chat
    # a turn ended: the panel comes again (phrases for the new scene)
    auxes.clear()
    app.on_event("busy", False)
    assert [a["kind"] for a in auxes] == ["game"] and auxes[0]["chat_id"] == chat
    # game mode off in the open chat: events still go, no panel
    nb["STORE"].chat_settings(chat, learn_game=False)
    auxes.clear()
    learner._badge(chat, "first_boss")
    assert [a["kind"] for a in auxes] == ["game_event"]


def test_star_and_boss_ready_go_to_the_page(app, engine, nb, learner, auxes):
    chat = _german_story(nb, engine, game=True)
    app.w.chat = {"id": chat}
    learner.reader_set("de", 20)
    auxes.clear()
    learner._gain(chat, "de", 10, "quest")  # the A1 bar fills: a fifth star and the boss
    evs = [a["data"] for a in auxes if a["kind"] == "game_event"]
    assert [e["type"] for e in evs] == ["xp", "star", "boss_ready"]
    assert evs[1] == {"type": "star", "lang": "de", "band": "A1", "stars": 5}
    assert evs[2] == {"type": "boss_ready", "lang": "de", "band": "A1", "next_band": "A2"}
    panel = [a for a in auxes if a["kind"] == "game"][-1]["data"]
    assert panel["reader"]["full"] and panel["reader"]["stars"] == 5 and panel["boss"]["ready"]
    assert panel["boss"]["band"] == "A1" and panel["boss"]["next_band"] == "A2"
    auxes.clear()
    learner._gain(chat, "de", 1, "own words")  # full: nothing to tell
    assert not [a for a in auxes if a["kind"] == "game_event"]


def test_select_sends_the_game_panel_when_game_mode_is_on(app, engine, nb, auxes):
    on = _german_story(nb, engine, game=True)
    off = _german_story(nb, engine, game=False)
    before = app._cur()
    try:
        app.select(on)
        panels = [a for a in auxes if a["kind"] == "game"]
        assert len(panels) == 1 and panels[0]["chat_id"] == on and panels[0]["data"]["on"] and panels[0]["req"] is None
        auxes.clear()
        app.select(off)
        assert not [a for a in auxes if a["kind"] == "game"]
        plain = engine.new_chat("chat", "plain")
        app.select(plain)
        assert not [a for a in auxes if a["kind"] == "game"]
    finally:
        app.select(before or 0)


def test_inserted_text_reaches_the_message_meta(app, engine, nb):
    S = nb["STORE"]
    chat = _german_story(nb, engine, game=True)
    app.w.chat = {"id": chat}

    def last_user():
        mid = S.one("SELECT id FROM messages WHERE chat_id = ? AND role = 'user' ORDER BY id DESC LIMIT 1", (chat,))["id"]
        return S.msg(mid)
    app._run_command({"action": "send", "text": 'Aku bilang "Ich hätte gern einen Kaffee."',
                      "inserted": ["Ich hätte gern", 5, "   "]})
    wait_idle(engine)
    m = last_user()
    assert m["content"].startswith("Aku bilang") and m["meta"]["inserted"] == ["Ich hätte gern"]
    app._run_command({"action": "send", "text": "Aku duduk.", "inserted": "not a list"})
    wait_idle(engine)
    m = last_user()
    assert m["content"] == "Aku duduk." and "inserted" not in m["meta"]
    app._run_command({"action": "send", "text": "Danke."})
    wait_idle(engine)
    assert "inserted" not in last_user()["meta"]


def _no_old_corrections(nb):
    """Rebuild takes the reader's corrected sentences from every chat: those of earlier tests out of the way."""
    S = nb["STORE"]
    for r in S.q("SELECT id FROM messages WHERE meta LIKE ?", ('%"correction"%',)):
        S.update_message(r["id"], meta={k: v for k, v in (S.msg(r["id"])["meta"] or {}).items() if k != "correction"})


def test_english_track_commands(app, engine, nb, fake, auxes):
    _no_old_corrections(nb)
    S = nb["STORE"]
    chat = _german_story(nb, engine, game=True)
    app.w.chat = {"id": chat}
    a = _run(app, auxes, "game_set", 31, "game", on=True, en=False)
    assert a["chat_id"] == chat and a["data"]["en_on"] is False and app.w.chat["settings"]["learn_game_en"] is False
    a = _run(app, auxes, "quest_new", 32, "quest", lang="en")
    assert a["data"] == {"error": "The English track is off. Switch it on in Play first.", "lang": "en"}
    a = _run(app, auxes, "game_set", 33, "game", on=True, en=True)
    assert a["data"]["en_on"] is True and set(a["data"]["readers"]) == {"de", "en"}
    assert a["data"]["bosses"]["en"]["ready"] is False and a["data"]["readers"]["en"]["band"] == "B1"
    n = len(fake["log"])
    a = _run(app, auxes, "quest_new", 34, "quest", lang="en")
    assert a["chat_id"] == chat and a["data"]["kind"] == "builder" and a["data"]["lang"] == "en" and a["data"]["example"]
    assert len(fake["log"]) == n  # no model call
    a = _run(app, auxes, "boss", 35, lang="en")
    assert a["data"]["lang"] == "en" and "isn't ready" in a["data"]["error"]
    a = _run(app, auxes, "rebuild_next", 36, "rebuild", lang="en")
    assert a["data"] == {"error": "Write a few English sentences in the story first: they come back here to rebuild.",
                         "lang": "en"}
    text = "I walk to the door of the café."
    S.add_message(chat, S.chat(chat)["head_id"], "user", text,
                  meta={"typed": text, "correction": {"lang": "en", "ok": True, "original": text, "corrected": text,
                                                      "natural": text, "natural_tr": "", "natural_id": "", "why": []}})
    a = _run(app, auxes, "rebuild_next", 37, "rebuild", lang="en")
    r = a["data"]
    assert a["chat_id"] == chat and set(r) == {"id", "lang", "chunks", "meaning"} and len(r["chunks"]) == 4
    right = ["I", "walk", "to the door", "of the café."]
    auxes.clear()
    a = _run(app, auxes, "rebuild_check", 38, "rebuild_result", id=r["id"], order=[r["chunks"].index(c) for c in right])
    assert a["data"] == {"right": True, "answer": text, "xp": 0.2, "id": r["id"]}
    ev = [x["data"] for x in auxes if x["kind"] == "game_event"]
    assert [(e["type"], e["lang"], e["reason"]) for e in ev] == [("xp", "en", "rebuild")]
    assert [x for x in auxes if x["kind"] == "game"][-1]["data"]["readers"]["en"]["value"] == pytest.approx(55.2)
    a = _run(app, auxes, "rebuild_check", 39, "rebuild_result", id="r-gone", order=[0, 1, 2])
    assert a["data"] == {"error": "That sentence is gone. Tap Next for a new one.", "id": "r-gone"}
    a = _run(app, auxes, "rebuild_check", 40, "rebuild_result")  # fields missing: still an answer
    assert a["data"]["error"].startswith("TypeError") and a["data"]["id"] == ""
    # a good shadowing result: talk XP through the skill command the page already sends
    auxes.clear()
    a = _run(app, auxes, "skill_add", 41, "skills", lang="en", skill="speak", points=1, score=80)
    assert a["data"]["en"]["speak"] >= 1
    ev = [x["data"] for x in auxes if x["kind"] == "game_event"]
    assert [(e["type"], e["lang"], e["reason"], e["gain"]) for e in ev] == [("xp", "en", "talk", pytest.approx(0.2))]
    auxes.clear()
    _run(app, auxes, "skill_add", 42, "skills", lang="en", skill="speak", points=1, score=40)
    assert not [x for x in auxes if x["kind"] == "game_event"]


def test_quest_claim_answers_the_page(app, engine, nb, fake, learner, auxes, monkeypatch):
    S = nb["STORE"]
    chat = _german_story(nb, engine, game=True)
    app.w.chat = {"id": chat}
    S.chat_settings(chat, learn_correct=False)
    pat = next(p for p in nb["GAME_PATTERNS"]["en"] if p["id"] == "en_because")
    monkeypatch.setattr(learner, "_pattern_pick", lambda recent=(): pat)
    q = learner.quest_new(chat, lang="en")
    text = "I stay at home since my leg hurts."
    S.add_message(chat, S.chat(chat)["head_id"], "user", text, meta={"typed": text})
    _answer(fake, {"used": False, "quote": ""})
    a = _run(app, auxes, "quest_claim", 61, qid=q["id"])
    assert a["chat_id"] == chat and a["data"] == {"qid": q["id"], "used": False, "quote": "",
                                                  "line": f'Not yet. Try a sentence like this one: "{pat["example"]}"'}
    auxes.clear()
    a = _run(app, auxes, "quest_claim", 62, qid=q["id"])  # the fake server: the first sentence uses it
    assert a["data"] == {"qid": q["id"], "used": True, "quote": text, "line": "You did! A reason with because: done."}
    assert _wait(lambda: any(x["kind"] == "game" and not x["data"]["quests"]["active"] and x["data"]["misses"]
                             for x in auxes))
    assert any(x["kind"] == "game_event" and x["data"]["type"] == "quest_done" for x in auxes)
    a = _run(app, auxes, "quest_claim", 63, qid="q-gone")
    assert a["data"] == {"error": "That quest is no longer there.", "qid": "q-gone"}
    a = _run(app, auxes, "quest_claim", 64)  # the field missing: still an answer
    assert a["data"]["error"].startswith("TypeError") and a["data"]["qid"] == ""
