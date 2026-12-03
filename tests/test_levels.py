"""Game mode, bands earned through the boss: points from play fill the bar only up to the top of the unlocked band, five
stars per band, boss_ready once when the bar fills, the boss ready on a full bar (a failed try: a day later), passing it
unlocks the next band and moves the value there, the boss's scoring, changes by hand, old rows, and the weekly
practice boss at C1."""
import time

import pytest

from test_game import BOSS, GAME_KEYS, _answer, _value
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


def _evs(lr, kind=None):
    return [ev for _, ev in lr.events if kind is None or ev["type"] == kind]


def _open_boss(nb, chat, lang="de", bid="bt"):
    """A boss fight as boss() leaves it (its three questions answered by option 0), without asking the model."""
    S = nb["STORE"]
    qs = [{"q": q["q"], "options": q["options"], "answer": 0} for q in BOSS["questions"]]
    S.meta_set("learn_boss_open", {bid: {"id": bid, "lang": lang, "kind": "voicemail", "from": "Frau Weber",
                                         "text": BOSS["text"], "en": BOSS["en"], "questions": qs,
                                         "reply_prompt": "Answer her.", "chat_id": chat, "band": "A1",
                                         "created": time.time()}})
    return bid


def _fix(fake, original, corrected):
    why = [] if original == corrected else ["A fix."]
    _answer(fake, {"corrected": corrected, "natural": corrected, "natural_tr": "", "natural_id": "", "why": why})


# ---------- the cap ----------

def test_play_fills_the_bar_up_to_the_band_top_and_no_further(engine, nb, learner):
    chat = _german_story(nb, engine, game=True)
    S = nb["STORE"]
    learner.reader_set("de", 12)
    rd = learner.reader("de")
    assert rd["unlocked"] == "A1" and rd["cap"] == 25.0 and not rd["full"] and rd["stars"] == 0
    assert learner._gain(chat, "de", 20, "quest") == pytest.approx(13)  # 25 at most: the rest is dropped
    assert _value(learner) == 25.0 and learner.reader("de")["band"] == "A1" and learner.reader("de")["full"]
    assert S.meta_get("learn_reader")["de"]["earned"] == 20  # the stats count every point earned
    assert "level_up" not in [e["type"] for e in _evs(learner)]
    learner.events.clear()
    assert learner._gain(chat, "de", 0.5, "own words") == 0 and _value(learner) == 25.0
    assert _evs(learner) == []  # no "+0" events
    assert S.meta_get("learn_reader")["de"]["earned"] == 20.5
    hist = S.meta_get("learn_reader")["de"]["history"]
    assert [h[2] for h in hist] == ["set", "quest"]  # a change of nothing is not history either
    # prompt sizing keeps the value's band
    assert learner.level(chat, "de") == "A1"


def test_stars_fill_the_band_and_a_star_in_play_is_celebrated(engine, nb, learner):
    chat = _german_story(nb, engine, game=True)
    learner.reader_set("de", 10.1)
    assert learner.reader("de")["stars"] == 0
    learner._gain(chat, "de", 2.0, "own words")  # 12.1: 14% of A1
    assert learner.reader("de")["stars"] == 0 and _evs(learner, "star") == []
    learner._gain(chat, "de", 1.5, "quest")      # 13.6: 24%
    assert learner.reader("de")["stars"] == 1
    assert _evs(learner, "star") == [{"type": "star", "lang": "de", "band": "A1", "stars": 1}]
    learner._gain(chat, "de", 6.5, "quest")      # 20.1: 67%
    assert _evs(learner, "star")[-1] == {"type": "star", "lang": "de", "band": "A1", "stars": 3}
    xp = _evs(learner, "xp")[-1]
    assert xp["reader"]["stars"] == 3 and xp["reader"]["unlocked"] == "A1" and xp["reader"]["cap"] == 25.0
    # by hand: no celebration
    learner.events.clear()
    learner.reader_set("de", 24)
    learner.reader_adjust("de", "easier", chat)
    assert _evs(learner) == [] and learner.reader("de")["stars"] == 3
    # 5 stars only with a full bar
    learner._gain(chat, "de", 3.99, "quest")
    assert learner.reader("de")["stars"] == 4 and not learner.reader("de")["full"]
    learner._gain(chat, "de", 0.01, "quest")
    assert learner.reader("de")["stars"] == 5 and learner.reader("de")["full"]


def test_boss_ready_is_celebrated_once_per_band(engine, nb, learner):
    chat = _german_story(nb, engine, game=True)
    learner.reader_set("de", 20)
    learner._gain(chat, "de", 10, "quest")
    assert _evs(learner, "boss_ready") == [{"type": "boss_ready", "lang": "de", "band": "A1", "next_band": "A2"}]
    assert _evs(learner, "star")[-1]["stars"] == 5
    assert learner.boss_status("de")["ready"]
    # "Too hard" and filling it again: not again in this band
    learner.reader_adjust("de", "easier", chat)
    assert not learner.boss_status("de")["ready"] and not learner.reader("de")["full"]
    learner._gain(chat, "de", 5, "quest")
    assert learner.boss_status("de")["ready"] and len(_evs(learner, "boss_ready")) == 1
    # another band: once more
    learner.reader_set("de", 40)
    learner._gain(chat, "de", 10, "quest")
    assert _evs(learner, "boss_ready")[-1] == {"type": "boss_ready", "lang": "de", "band": "A2", "next_band": "B1"}
    assert len(_evs(learner, "boss_ready")) == 2
    # a bar filled by hand is not celebrated (no event), the boss is still ready
    learner.events.clear()
    learner.reader_set("de", 65)
    assert _evs(learner) == [] and learner.boss_status("de")["ready"]


# ---------- the boss ----------

def test_a_failed_boss_comes_back_a_day_later_without_a_penalty(engine, nb, fake, learner):
    chat = _german_story(nb, engine, game=True)
    S = nb["STORE"]
    learner.reader_set("de", 25)
    st = learner.boss_status("de")
    assert st == {"ready": True, "next_at": None, "full": True, "stars": 5, "band": "A1", "next_band": "A2"}
    bid = _open_boss(nb, chat)
    res = learner.boss_check(bid, [1, 1, 0], "")
    assert res["score"] == 23 and not res["passed"] and _value(learner) == 25.0
    assert learner.reader("de")["unlocked"] == "A1"
    st = learner.boss_status("de")
    assert not st["ready"] and st["full"] and st["next_at"] == pytest.approx(time.time() + 86400, abs=60)
    with pytest.raises(nb["LearnError"], match="back in 1 day"):
        learner.boss(chat)
    assert learner.boss_status("de", now=time.time() + 86400 + 5)["ready"]
    data = S.meta_get("learn_boss")
    data["de"]["retry_at"] = time.time() - 1
    S.meta_set("learn_boss", data)
    assert learner.boss_status("de")["ready"] and learner.boss_status("de")["next_at"] is None


def test_passing_unlocks_the_next_band_and_moves_the_value_there(engine, nb, fake, learner):
    chat = _german_story(nb, engine, game=True)
    learner.reader_set("de", 25)
    bid = _open_boss(nb, chat)
    res = learner.boss_check(bid, [0, 0, 0], "")
    assert res["score"] == 70 and res["passed"] and res["band_before"] == "A1" and res["band_after"] == "A2"
    rd = learner.reader("de")
    assert rd["value"] == pytest.approx(30.1) and rd["unlocked"] == "A2" and rd["cap"] == 45.0 and rd["stars"] == 1
    types = [e["type"] for e in _evs(learner)]
    assert {"boss_passed", "level_up", "badge"} <= set(types) and "star" not in types
    st = learner.boss_status("de")
    assert not st["ready"] and st["next_at"] is None and st["band"] == "A2" and st["next_band"] == "B1"
    learner.events.clear()
    learner._gain(chat, "de", 30, "quest")
    assert _value(learner) == 45.0 and learner.boss_status("de")["ready"]


def test_scoring_two_right_and_an_attempt_passes(engine, nb, fake, learner):
    chat = _german_story(nb, engine, game=True)
    learner.reader_set("de", 25)
    # two right and a German reply with a mistake: 47 + 25
    bid = _open_boss(nb, chat, bid="b1")
    _fix(fake, "Ja, bis morgn!", "Ja, bis morgen!")
    res = learner.boss_check(bid, [0, 0, 1], "Ja, bis morgn!")
    assert res["score"] == 72 and res["passed"] and not res["reply_fix"]["ok"]
    learner.reader_set("de", 25)
    # two right and a right German reply: 47 + 30
    bid = _open_boss(nb, chat, bid="b2")
    _fix(fake, "Ja, bis morgen!", "Ja, bis morgen!")
    assert learner.boss_check(bid, [0, 1, 0], "Ja, bis morgen!")["score"] == 77
    learner.reader_set("de", 25)
    # two right and a reply in another language: 47 + 5
    bid = _open_boss(nb, chat, bid="b3")
    _fix(fake, "Yes, see you tomorrow!", "Yes, see you tomorrow!")
    res = learner.boss_check(bid, [1, 0, 0], "Yes, see you tomorrow!")
    assert res["score"] == 52 and not res["passed"]
    # two right and no reply: 47
    learner.reader_set("de", 25)
    bid = _open_boss(nb, chat, bid="b4")
    assert learner.boss_check(bid, [0, 0, 2], "")["score"] == 47
    assert learner.BOSS_REPLY == (30.0, 25.0, 5.0)


# ---------- by hand, old rows ----------

def test_changes_by_hand_set_the_unlocked_band(engine, nb, learner):
    chat = _german_story(nb, engine, game=True)
    assert learner.reader_set("de", 50)["unlocked"] == "B1" and learner.reader("de")["cap"] == 65.0
    assert learner.reader_set("de", 5)["unlocked"] == "A0" and learner.reader("de")["cap"] == 10.0  # down too
    # "Too easy": +3 past the cap, and the band it reaches is unlocked
    learner.reader_set("de", 9)
    rd = learner.reader_adjust("de", "harder", chat)
    assert rd["value"] == 12.0 and rd["band"] == "A1" and rd["unlocked"] == "A1" and rd["cap"] == 25.0
    # "Too hard": -3, the unlocked band stays, so play can take it back up to the top of A1
    rd = learner.reader_adjust("de", "easier", chat)
    assert rd["value"] == 9.0 and rd["band"] == "A0" and rd["unlocked"] == "A1" and rd["cap"] == 25.0
    assert not rd["full"] and rd["stars"] == 4
    assert not learner.events  # settings, not gains
    learner._gain(chat, "de", 30, "quest")
    assert _value(learner) == 25.0 and "level_up" in [e["type"] for e in _evs(learner)]
    learner.events.clear()
    learner.reader_set("de", 1)
    assert learner.reader_adjust("de", "easier", chat)["value"] == 0.0  # never below zero
    assert not learner.events


def test_old_rows_get_the_band_of_their_value(engine, nb, learner):
    chat = _german_story(nb, engine, game=True)
    S = nb["STORE"]
    S.meta_set("learn_reader", {"de": {"value": 30.0, "earned": 40.0, "history": []}})
    rd = learner.reader("de")
    assert rd["unlocked"] == "A2" and rd["cap"] == 45.0 and rd["band"] == "A2"
    assert learner.reader("en")["unlocked"] == "B1"  # no row at all: the default's band
    learner.reader_adjust("de", "easier", chat)  # 27: the band reached stays, now stored
    assert S.meta_get("learn_reader")["de"]["unlocked"] == 2
    learner._gain(chat, "de", 30, "quest")
    assert _value(learner) == 45.0 and learner.reader("de")["full"]


# ---------- C1: weekly practice ----------

def test_c1_has_a_weekly_practice_boss(engine, nb, fake, learner):
    chat = _german_story(nb, engine, game=True)
    learner.reader_set("de", 90)
    rd = learner.reader("de")
    assert rd["band"] == "C1" and rd["next_band"] is None and rd["progress"] == pytest.approx(0.333, abs=0.001)
    assert rd["stars"] == 1 and not rd["full"]
    st = learner.boss_status("de")
    assert st["ready"] and st["next_band"] is None and st["next_at"] is None  # practice: no full bar needed
    bid = _open_boss(nb, chat)
    res = learner.boss_check(bid, [0, 0, 0], "")
    assert res["passed"] and res["band_before"] == "C1" and res["band_after"] == "C1"
    assert _value(learner) == 95.0 and "level_up" not in [e["type"] for e in _evs(learner)]
    st = learner.boss_status("de")
    assert not st["ready"] and st["next_at"] == pytest.approx(time.time() + 7 * 86400, abs=60)
    learner._gain(chat, "de", 10, "quest")
    assert _value(learner) == 100.0 and learner.reader("de")["full"] and learner.reader("de")["stars"] == 5
    assert not _evs(learner, "boss_ready")  # no band above to unlock
