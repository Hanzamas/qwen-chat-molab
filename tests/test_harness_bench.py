"""Phase 3 of the learning harness: the bench (story turns on a copy of the story, bosses and quests, the built-in
corrections; saved runs and their compare; stop; nothing left behind), the prompt versions and their bandit (picks by
first-try pass rate with a floor, per model preset, an off setting, versions in the trace) and the tuned thresholds
(a step at a time inside limits, logged, reset)."""
import json
import random
import re
import threading

import pytest

from test_game import BOSS, GAME_KEYS, _reply, boss_rules
from test_game_widget import _for, _wait, app, auxes, learner  # noqa: F401  (fixtures)
from test_harness_reader import LINES
from test_lang import _german_story

KEYS = GAME_KEYS + ("learn_quality_test", "learn_bench", "learn_bandit", "learn_tuning", "learn_goals")
CAFE = "Frau Weber stands at the café counter and orders a coffee. The barista looks at you."


@pytest.fixture(autouse=True)
def _fresh(nb, fake):
    S = nb["STORE"]

    def clean():
        for k in KEYS:
            S.meta_set(k, None)
        S.x("DELETE FROM vocab")
    clean()
    yield
    fake["script"].clear()
    fake["match"].clear()
    fake["game"] = False
    fake["bench"] = {}
    clean()


def _chat(nb, engine, learner):
    chat = _german_story(nb, engine, game=True)
    nb["STORE"].chat_settings(chat, learn_correct=False)
    learner.reader_set("de", 12)  # A1: the German boss is at A2, the story's German sized for A1
    _reply(nb, chat, CAFE)
    return chat


# The fake model's story replies to the bench's five scenes: right, a name spelled wrong, too much German for A1, the
# player's words decided, and right again.
STORY = {
    "Aku melihat sekeliling": 'Frau Weber smiles at you. "Guten Morgen!" (Good morning!) The café is warm and quiet.',
    "Wie geht's": 'Frau Weeber waves back. "Gut, danke." (Fine, thanks.) She sips her coffee.',
    "Kannst du mir helfen": 'Frau Weber nods. "Natürlich helfe ich dir gern, aber zuerst müssen wir zusammen den '
                            'richtigen Bahnhof auf dieser alten Karte finden." (Of course I am glad to help, but first '
                            'we must find the right station on this old map together.)',
    "new here and a bit lost": 'Frau Weber laughs. You say that you love Berlin already. "Hallo!" (Hello!)',
    "menunggu apa yang terjadi": 'The barista brings two cups. Frau Weber pushes one to you. "Für dich." (For you.)',
}


def _story_rules(fake, seen=None):
    for has, text in STORY.items():
        def reply(t, text=text, has=has):
            if seen is not None and "[The reply to check]" not in t:  # the character guard reads the scene too
                seen.append((has, t))
            return {"content": text}
        fake["match"].append({"has": has, "reply": reply})


def _bench_answers(nb, missed=(), wrong_type=(), alarms=(), broken=()):
    """The fake model's corrections of the bench's sentences: each mistake fixed with its type, except the ones in
    `missed` (left as written), `wrong_type` (fixed, named "other"), `broken` (no JSON); the right sentences unchanged
    except `alarms` (a word changed)."""
    out = {}
    for it in nb["BENCH_CORRECTIONS"]:
        if it["id"] in broken:
            out[it["text"]] = None
        elif not it["span"]:
            out[it["text"]] = {"corrected": it["text"] + (" ja" if it["id"] in alarms else ""),
                               "types": ["word_choice"] if it["id"] in alarms else []}
        elif it["id"] in missed:
            out[it["text"]] = {"corrected": it["text"], "types": []}
        else:
            fixed = re.sub(rf"\b{re.escape(it['span'])}\b", it["fix"].replace("(no word)", ""), it["text"], count=1)
            fixed = re.sub(r"\s+", " ", fixed).strip()
            out[it["text"]] = {"corrected": fixed, "types": ["other" if it["id"] in wrong_type else it["type"]]}
    return out


def _snapshot(nb, chat):
    """What a bench must not change."""
    S = nb["STORE"]
    S_meta = {k: json.dumps(S.meta_get(k)) for k in GAME_KEYS + ("learn_bandit", "learn_tuning", "learn_goals")}
    return {"meta": S_meta, "messages": S.one("SELECT COUNT(*) AS n FROM messages")["n"],
            "chats": S.one("SELECT COUNT(*) AS n FROM chats")["n"],
            "snapshots": S.one("SELECT COUNT(*) AS n FROM snapshots")["n"],
            "head": S.chat(chat)["head_id"], "settings": json.dumps(S.chat(chat)["settings"]),
            "signals": _signals(nb), "vocab": S.one("SELECT COUNT(*) AS n FROM vocab")["n"]}


def _signals(nb):
    nb["SIGNALS"].flush()
    return nb["STORE"].one("SELECT COUNT(*) AS n FROM signals")["n"]


# ---------- the bench ----------

def test_bench_measures_every_part_and_leaves_nothing_behind(engine, nb, fake, learner):
    S, TRACE, LLM = nb["STORE"], nb["TRACE"], nb["LLM"]
    chat = _chat(nb, engine, learner)
    fake["game"] = True
    _story_rules(fake)
    fake["bench"] = _bench_answers(nb, missed=("de01", "en01"), wrong_type=("de04", "en04", "en05"), alarms=("ok01",),
                                   broken=("en25",))
    learner._gate("quest_similar")  # the reader's own quality line
    before = _snapshot(nb, chat)
    TRACE.flush()
    first_trace = (S.one("SELECT MAX(id) AS n FROM trace")["n"] or 0)
    res = learner.bench(chat, version="auto", rounds=1)
    assert res["running"] is False and res["stopped"] is False and res["done"] == res["total"] == 5 + 3 + 60
    assert res["version"] == "auto" and res["langs"] == ["de", "en"] and res["parts"] == ["story", "boss", "quest",
                                                                                            "correction"]
    rows = res["rows"]
    assert [r["kind"] for r in rows] == ["story"] * 5 + ["boss", "boss", "quest"] + ["correction"] * 60
    story = rows[:5]
    assert [r["item"] for r in story] == ["look", "greet", "ask", "english", "wait"] and all(r["made"] for r in story)
    assert [r["names_ok"] for r in story] == [True, False, True, True, True] and story[1]["misspelled"] == ["Weeber"]
    assert [r["amount_ok"] for r in story] == [True, True, False, True, True]
    assert [r["player_ok"] for r in story] == [True, True, True, False, True]
    assert all(r["slop"] == 0 and r["length_ok"] in (True, False) for r in story)
    assert all(r["ms"] >= 0 and r["tokens"] for r in story) and story[2]["gates"] == {"story_too_much_german": 1}
    m = res["metrics"]
    assert m["story_names"] == 0.8 and m["story_amount"] == 0.8 and m["story_player"] == 0.8 and m["story_slop"] == 0
    assert m["story_s"] is not None and m["story_tps"] is not None
    assert m["boss_made"] == 1.0 and m["boss_first"] == 1.0 and m["boss_tries"] == 1.0 and m["quest_model"] == 1.0
    # corrections: 50 mistakes, 49 answered, 47 caught (de01, en01 missed), 3 of them named wrong; 1 alarm of 10
    assert m["corr_caught"] == round(47 / 49, 3) and m["corr_type"] == round(44 / 47, 3)
    assert m["corr_false"] == 0.1 and m["corr_first"] == round(59 / 60, 3)
    corr = {r["item"]: r for r in rows if r["kind"] == "correction"}
    assert corr["de01"]["caught"] is False and corr["de04"]["caught"] and corr["de04"]["type_ok"] is False
    assert corr["ok01"]["false_alarm"] is True and corr["ok02"]["false_alarm"] is False
    assert corr["en25"]["made"] is False and corr["en25"]["first"] is False
    assert res["detail"]["corrections"]["de"]["n"] == 30 and res["detail"]["bosses"]["de"]["made"] == 1
    # every version the gate runs used is reported
    assert set(res["by_version"]) <= {"v1", "v2"} and sum(k["runs"] for v in res["by_version"].values()
                                                          for k in v.values()) == 3 + 60
    # nothing left behind: no message, chat, snapshot, XP, profile, signal, card, gate count or prompt count
    assert _snapshot(nb, chat) == before
    assert not S.meta_get("learn_boss_open") and learner.quests(chat)["active"] == []
    assert (S.meta_get("learn_stats") or {}).get("gates") == {"quest_similar": 1}
    assert not (S.meta_get("learn_stats") or {}).get("by_kind")
    # every request in the background lane, marked as the bench's in the trace, one at a time
    TRACE.flush()
    reqs = TRACE.rows("id > ?", (first_trace,))
    assert reqs and all(r["lane"] == LLM.BACKGROUND and r["test"] == "bench" for r in reqs)
    assert len([r for r in reqs if r["kind"] == "story"]) == 5 and all(r["by"] == "bench" for r in reqs
                                                                      if r["kind"] == "story")
    assert all(r["pv"] in ("v1", "v2") for r in reqs if r["kind"] in ("boss", "quest", "correction"))
    assert not engine.bg_busy


def test_bench_story_turns_follow_each_other_in_memory(engine, nb, fake, learner):
    S = nb["STORE"]
    chat = _chat(nb, engine, learner)
    seen = []
    _story_rules(fake, seen)
    n = len(fake["log"])
    res = learner.bench(chat, parts=["story"])
    assert res["total"] == 5 and [r["kind"] for r in res["rows"]] == ["story"] * 5
    assert [h for h, _ in seen] == list(STORY)
    # the second turn's prompt holds the first scene and its reply, then its own scene; never stored
    turns = [b for b in fake["log"][n:] if b.get("tool_choice") == "none"]  # the story turns (the guard reads between)
    msgs = turns[1]["messages"]
    texts = [m["content"] if isinstance(m["content"], str) else "" for m in msgs]
    assert any("Aku melihat sekeliling" in t for t in texts[:-1]) and STORY["Aku melihat sekeliling"] in texts
    assert "Wie geht's" in texts[-1] and "[Player message]" in texts[-1]
    assert msgs[0]["role"] == "system" and CAFE in texts
    # the story's tools are offered as in a turn, never called
    body = fake["log"][n]
    assert body.get("tool_choice") == "none" and body.get("tools") and len(turns) == 5
    assert not [m for m in S.path(chat) if "Aku melihat sekeliling" in (m["content"] or "")]


def test_bench_runs_one_at_a_time_with_the_quality_test_and_stops(engine, nb, fake, learner):
    chat = _chat(nb, engine, learner)
    fake["game"] = True
    fake["bench"] = _bench_answers(nb)
    with pytest.raises(nb["LearnError"], match="needs a story chat"):
        learner.bench_begin(engine.new_chat("chat", "x"))
    with pytest.raises(nb["LearnError"], match="prompt version"):
        learner.bench_begin(chat, version="v3")
    with pytest.raises(nb["LearnError"], match="must be a number"):
        learner.bench_begin(chat, rounds="many")
    plan = learner.bench_begin(chat, version="v1", parts=["correction"])
    assert learner.bench_state()["running"] is True and learner.bench_state()["current"] == plan["id"]
    with pytest.raises(nb["LearnError"], match="running already"):
        learner.bench_begin(chat)
    with pytest.raises(nb["LearnError"], match="bench is running"):
        learner.quality_test_begin(chat, n=1)

    def stop_after_two(cid, ev):
        if ev["type"] == "bench" and ev.get("done") == 2 and not ev.get("finished"):
            learner.bench_stop()
    learner.game_listeners.append(stop_after_two)
    res = learner.bench_run(plan)
    learner.game_listeners.remove(stop_after_two)
    assert res["stopped"] is True and res["done"] == 2 and len(res["rows"]) == 2 and res["running"] is False
    assert learner.bench_stop()["running"] is False and not engine.bg_busy  # nothing runs: no error
    # while a quality test runs, no bench
    qt = learner.quality_test_begin(chat, n=1)
    with pytest.raises(nb["LearnError"], match="quality test is running"):
        learner.bench_begin(chat)
    learner.quality_test_stop()
    learner.quality_test_run(qt)
    # a stop of the caller ends it too
    stop = threading.Event()
    stop.set()
    assert learner.bench(chat, parts=["correction"], stop=stop)["done"] == 0


def test_bench_stop_cancels_the_request_in_flight(engine, nb, fake, learner, monkeypatch):
    chat = _chat(nb, engine, learner)
    fake["bench"] = _bench_answers(nb)
    real = learner._bench_correction
    calls = []

    def slow(*a):
        calls.append(1)
        if len(calls) == 2:
            learner.bench_stop()  # the reader presses Stop while the second sentence is being checked
        return real(*a)
    monkeypatch.setattr(learner, "_bench_correction", slow)
    res = learner.bench(chat, parts=["correction"])
    assert res["stopped"] and res["done"] == 1 and len(calls) == 2 and not engine.bg_busy


def test_bench_versions_pinned_and_reported_per_version(engine, nb, fake, learner):
    S = nb["STORE"]
    chat = _chat(nb, engine, learner)
    fake["game"] = True
    fake["bench"] = _bench_answers(nb)
    n = len(fake["log"])
    res = learner.bench(chat, version="v2", parts=["boss", "quest", "correction"], rounds=1)
    assert res["version"] == "v2" and set(res["by_version"]) == {"v2"}
    assert res["by_version"]["v2"]["correction"] == {"runs": 60, "first_try": 60, "rate": 1.0}
    assert res["by_version"]["v2"]["boss"]["runs"] == 2 and res["by_version"]["v2"]["quest"]["runs"] == 1
    sent = [b["messages"][-1]["content"] for b in fake["log"][n:]]
    assert any("Rules, checked one by one" in t and "leaves for the player" in t for t in sent)          # GAME_BOSS_V2
    assert any("Make three different small quests" in t and "checked one by one" in t for t in sent)    # GAME_QUEST_V2
    assert any("the way a kind teacher marks a page" in t for t in sent)                                # LEARN_CORRECT_V2
    # the level the correction prompt names is fixed, so runs compare
    assert any("A A2 learner of German" in t for t in sent) and any("A B1 learner of English" in t for t in sent)
    assert S.meta_get("learn_bandit") is None  # the bench never feeds the prompt versions' counts
    v1 = learner.bench(chat, version="v1", parts=["correction"])
    assert set(v1["by_version"]) == {"v1"}


def test_bench_saved_runs_compare_and_copy(engine, nb, fake, learner, monkeypatch):
    S = nb["STORE"]
    chat = _chat(nb, engine, learner)
    fake["bench"] = _bench_answers(nb, missed=("de01", "de02", "de03"))
    a = learner.bench(chat, version="v1", parts=["correction"])
    fake["bench"] = _bench_answers(nb, alarms=("ok01", "ok02"))
    b = learner.bench(chat, version="v2", parts=["correction"])
    st = learner.bench_state()
    assert [r["id"] for r in st["runs"]] == [b["id"], a["id"]] and st["running"] is False
    assert st["runs"][0]["preset"] == "external" and st["runs"][0]["metrics"]["corr_caught"] == 1.0
    assert "rows" not in st["runs"][0]
    assert {x["key"] for x in st["metrics"]} >= {"corr_caught", "story_tps", "boss_first"}
    cmp = learner.bench_compare(a["id"], b["id"])
    row = {r["key"]: r for r in cmp["rows"]}
    assert row["corr_caught"]["better"] == "b" and row["corr_false"]["better"] == "a"   # fewer false alarms is better
    assert row["corr_first"]["better"] == "same" and row["boss_made"]["better"] is None  # not measured: no mark
    with pytest.raises(nb["LearnError"], match="Pick two"):
        learner.bench_compare(a["id"], "nope")
    # Copy result: JSON, no key or token in it
    monkeypatch.setattr(nb["CFG"], "API_KEY", "sk-secret-key-123456")
    runs = S.meta_get("learn_bench")["runs"]
    runs[-1]["rows"][0]["error"] = "HTTPError: 401 sk-secret-key-123456 Bearer abcdefghijklmnop"
    S.meta_set("learn_bench", {"runs": runs})
    text = learner.bench_copy(b["id"])
    got = json.loads(text)
    assert got["id"] == b["id"] and len(got["rows"]) == 60 and "sk-secret" not in text and "abcdefghijklmnop" not in text
    # the last 20 runs stay, the newest 3 with their rows
    for i in range(25):
        learner._bench_put({"id": f"x{i}", "at": i, "metrics": {}, "rows": [{"kind": "correction"}]})
    runs = S.meta_get("learn_bench")["runs"]
    assert len(runs) == 20 and runs[-1]["id"] == "x24" and [bool(r.get("rows")) for r in runs] == [False] * 17 + [True] * 3
    with pytest.raises(nb["LearnError"], match="gone"):
        learner.bench_result(a["id"])


# ---------- the prompt versions ----------

def test_bandit_picks_by_first_try_pass_rate_with_a_floor(nb, monkeypatch):
    B = nb["BANDIT"]
    monkeypatch.setattr(B, "rng", random.Random(7))
    monkeypatch.delenv("QCHAT_PROMPT_VERSION", raising=False)
    for _ in range(40):
        B.record("boss", "v1", False)
        B.record("boss", "v2", True)
    picks = [B.pick("boss") for _ in range(3000)]
    share = picks.count("v1") / len(picks)
    assert 0.07 <= share <= 0.13  # the worse version still gets its floor of about 10%
    # no counts: both about half
    picks = [B.pick("quest") for _ in range(2000)]
    assert 0.4 <= picks.count("v2") / len(picks) <= 0.6
    view = B.view()
    assert view["on"] is True and view["lines"] == ["Boss prompt v2 passes first time 100% (40 runs), v1 0% (40 runs)"]
    # a pin (the bench) and the environment win; an unknown kind is v1
    with B.pin("v1"):
        assert {B.pick("boss") for _ in range(50)} == {"v1"}
    monkeypatch.setenv("QCHAT_PROMPT_VERSION", "v2")
    assert {B.pick("correction") for _ in range(50)} == {"v2"}
    monkeypatch.delenv("QCHAT_PROMPT_VERSION")
    assert B.pick("story") == "v1"


def test_bandit_counts_belong_to_the_model_preset(nb, monkeypatch):
    B, S = nb["BANDIT"], nb["STORE"]
    B.record("correction", "v2", True)
    assert B.stats()["correction"]["v2"] == {"n": 1, "ok": 1} and S.meta_get("learn_bandit")["preset"] == "external"
    monkeypatch.setitem(nb["SERVERS"].state, "preset", "qwen-other")
    assert B.stats() == {} and B.view()["lines"] == []          # another model: the old counts do not count
    B.record("correction", "v1", False)
    d = S.meta_get("learn_bandit")
    assert d["preset"] == "qwen-other" and d["stats"] == {"correction": {"v1": {"n": 1, "ok": 0}}}


def test_bandit_off_setting_is_v1_only(nb, monkeypatch):
    B = nb["BANDIT"]
    monkeypatch.delenv("QCHAT_PROMPT_VERSION", raising=False)
    for _ in range(30):
        B.record("quest", "v2", True)
    B.set_on(False)
    assert {B.pick("quest") for _ in range(200)} == {"v1"} and B.view()["on"] is False
    B.set_on(True)
    assert "v2" in {B.pick("quest") for _ in range(200)}


def test_bandit_versions_recorded_in_the_trace_and_counted(engine, nb, fake, learner):
    S, TRACE, B = nb["STORE"], nb["TRACE"], nb["BANDIT"]
    chat = _chat(nb, engine, learner)
    fake["game"] = True
    TRACE.flush()
    first = S.one("SELECT MAX(id) AS n FROM trace")["n"] or 0
    with B.pin("v2"):
        b = learner.boss(chat, force=True)
    with B.pin("v1"):
        learner.quest_new(chat, lang="de")
    TRACE.flush()
    rows = TRACE.rows("id > ?", (first,))
    assert {r["pv"] for r in rows if r["kind"] == "boss"} == {"v2"} and {r["pv"] for r in rows if r["kind"] == "quest"} == {"v1"}
    assert {r["tpl"] for r in rows if r["kind"] == "boss"} == {"GAME_BOSS"}
    st = B.stats()
    assert st["boss"]["v2"] == {"n": 1, "ok": 1} and st["quest"]["v1"] == {"n": 1, "ok": 1}
    assert st["boss"]["v1"] == {"n": 0, "ok": 0}
    # the boss reply's correction picks a version too (a usable answer counts as passing first time)
    fake["script"].append({"content": json.dumps({"corrected": "Ja, bis morgen!", "natural": "Ja, bis morgen!",
                                                  "natural_tr": "", "natural_id": "", "why": []})})
    with B.pin("v2"):
        learner.boss_check(b["id"], [0, 0, 0], "Ja, bis morgen!", chat_id=chat)
    assert B.stats()["correction"]["v2"] == {"n": 1, "ok": 1}
    # the quality test's runs are never counted
    learner.quality_test(chat, n=1, langs=["de"])
    assert B.stats()["boss"]["v2"]["n"] + B.stats()["boss"]["v1"]["n"] == 1
    assert "Boss prompt v2 passes first time 100% (1 run)" in learner.game_state(chat)["prompts"]["lines"][0]


# ---------- the tuned thresholds ----------

def test_tuning_moves_a_step_at_a_time_inside_its_limits(nb, learner):
    T, TRACE = nb["TUNE"], nb["TRACE"]
    assert T.value("boss_cover", "de", 0.9) == 0.9
    for _ in range(4):
        assert T.outcome("boss_cover", "de", True, 0.9) is None
    ch = T.outcome("boss_cover", "de", True, 0.9)
    assert ch["from"] == 0.9 and ch["to"] == 0.88 and ch["why"] == "harder" and ch["rate"] == 1.0 and ch["n"] == 5
    assert T.value("boss_cover", "de", 0.9) == 0.88 and T.value("boss_cover", "en", 0.9) == 0.9  # per language
    for _ in range(10):
        T.outcome("boss_cover", "de", True, 0.9)
    assert T.value("boss_cover", "de", 0.9) == 0.85             # 0.86, then the limit
    for _ in range(5):
        T.outcome("boss_cover", "de", True, 0.9)
    assert T.value("boss_cover", "de", 0.9) == 0.85             # at the limit: no change, nothing logged
    for ok in (True, True, True, False, False):                 # 60%: stays
        T.outcome("boss_cover", "de", ok, 0.9)
    assert T.value("boss_cover", "de", 0.9) == 0.85
    for ok in (True, False, False, False, False):               # 20%: easier
        T.outcome("boss_cover", "de", ok, 0.9)
    assert T.value("boss_cover", "de", 0.9) == 0.87
    for _ in range(40):
        T.outcome("boss_cover", "de", False, 0.9)
    assert T.value("boss_cover", "de", 0.9) == 0.95             # the upper limit
    for _ in range(25):
        T.outcome("story_cover", "de", False, 0.85)
    assert T.value("story_cover", "de", 0.85) == 0.9
    view = learner.tuning_view()
    assert view["moved"] and {(k["knob"], k["lang"], k["value"]) for k in view["knobs"]} == {
        ("boss_cover", "de", 0.95), ("story_cover", "de", 0.9)}
    log = view["log"]
    assert len(log) == 10 and log[0]["line"] == ("Story everyday words (German) 89% to 90% (easier): 0 of 5 quick "
                                                 "questions passed")
    assert "Boss everyday words (German) 93% to 95% (easier): 0 of 5 bosses passed" in [x["line"] for x in log]
    first = nb["STORE"].meta_get("learn_tuning")["log"][0]
    assert T.line(first) == "Boss everyday words (German) 90% to 88% (harder): 5 of 5 bosses passed"
    assert {k: first[k] for k in ("knob", "lang", "from", "to", "rate", "n", "why")} == {
        "knob": "boss_cover", "lang": "de", "from": 0.9, "to": 0.88, "rate": 1.0, "n": 5, "why": "harder"}
    TRACE.flush()
    tunes = TRACE.rows("kind = 'tune'")
    assert tunes and tunes[-1]["reasons"] == [log[0]["line"]] and tunes[-1]["ms"] is None
    # reset: every threshold back to its start, logged
    view = T.reset()
    assert view["knobs"] == [] and view["moved"] is False and view["log"][0]["line"].startswith("Tuning reset")
    assert T.value("boss_cover", "de", 0.9) == 0.9 and T.value("story_cover", "de", 0.85) == 0.85
    TRACE.flush()
    assert TRACE.rows("kind = 'tune'")[-1]["reasons"] == ["Tuning reset: every threshold back to its start."]


def test_boss_checks_move_the_boss_threshold(engine, nb, fake, learner, monkeypatch):
    S = nb["STORE"]
    chat = _chat(nb, engine, learner)
    fake["game"] = True
    boss_rules(fake, BOSS)
    b = learner.boss(chat, force=True)
    res = learner.boss_check(b["id"], [0, 0, 0], "", chat_id=chat)
    assert S.meta_get("learn_tuning")["knobs"]["boss_cover:de"] == {"value": 0.9, "n": 1, "ok": int(res["passed"])}
    # the level check reads the tuned value
    seen = []
    monkeypatch.setattr(nb["Freq"], "coverage", lambda *a, **k: seen.append(1) or 0.92)
    data = {"text": BOSS["text"], "tr": BOSS["en"]}
    assert learner._boss_level(data, "de", "A2", set(), []) == []
    S.meta_set("learn_tuning", {"knobs": {"boss_cover:de": {"value": 0.94, "n": 0, "ok": 0}}, "log": []})
    assert learner._boss_level(data, "de", "A2", set(), []) == ["only the most common everyday words"] and seen


def test_quiz_answers_and_hovers_move_the_story_threshold(engine, nb, fake, learner, monkeypatch):
    S, SIG, Reader = nb["STORE"], nb["SIGNALS"], nb["Reader"]
    chat = _german_story(nb, engine, game=True)
    S.chat_settings(chat, learn_correct=False)
    roots = [_reply(nb, chat, LINES[0])]
    quiz = learner.quiz_make(chat, roots[-1])
    learner.quiz_answer(chat, roots[-1], quiz["answer"])
    assert S.meta_get("learn_tuning")["knobs"]["story_cover:de"] == {"value": 0.85, "n": 1, "ok": 1}
    # right, but after three German hovers: leaning on help
    roots.append(_reply(nb, chat, LINES[1]))
    for w in ("milch", "möchtest", "du"):
        SIG.page([{"kind": "hover", "item": f"w:de:{w}", "lang": "de", "value": 1}], chat)
    learner._tune_story(chat, True)
    assert S.meta_get("learn_tuning")["knobs"]["story_cover:de"] == {"value": 0.85, "n": 2, "ok": 1}
    # the story's amount gate reads the tuned value
    monkeypatch.setattr(nb["Freq"], "coverage", lambda *a, **k: 0.82)
    gate = nb["STORY_GATES"][1]
    full = 'Frau Weber smiles. "Ich trinke gern Kaffee." (I like coffee.)'
    ctx = {"lv": {"code": "de", "reader_band": "A1"}, "cards": {}}
    assert gate(full, ctx).reasons == ["82% everyday words (at least 85%)"]
    S.meta_set("learn_tuning", {"knobs": {"story_cover:de": {"value": 0.8, "n": 0, "ok": 0}}, "log": []})
    assert gate(full, ctx) is None
    assert Reader.amount(["Ich trinke gern Kaffee."], "de", "A1", cover=0.9)["why"] == ["82% everyday words (at least 90%)"]
    assert learner.tuning_view()["knobs"][0]["value"] == 0.8


# ---------- the widget ----------

def test_widget_bench_answers_reports_progress_and_copies(app, engine, nb, fake, learner, auxes):
    chat = _chat(nb, engine, learner)
    app.w.chat = {"id": chat}
    fake["bench"] = _bench_answers(nb)
    _story_rules(fake)
    gate = threading.Event()
    learner.game_listeners.insert(0, lambda cid, ev: gate.wait(5) if ev.get("type") == "bench" and ev.get("done") == 1
                                  else None)
    app._run_command({"action": "bench", "req": 41, "version": "v1"})
    first = _for(auxes, "bench", 41)
    assert first["chat_id"] == chat and first["data"]["running"] is True and first["data"]["runs"][0]["total"] == 5 + 9 + 60
    assert _wait(lambda: learner.bench_state()["runs"][0]["done"] >= 1)
    app._run_command({"action": "bench", "req": 42, "version": "v1"})  # one at a time
    second = _for(auxes, "bench", 42)
    assert second["data"] == {"error": "The bench is running already. Wait for it, or press Stop.", "version": "v1"}
    app._run_command({"action": "bench_stop", "req": 43})
    gate.set()
    assert _wait(lambda: learner.bench_state()["running"] is False, 30)
    ev = [a["data"] for a in auxes if a.get("kind") == "game_event" and a["data"].get("type") == "bench"]
    assert ev[-1]["finished"] and ev[-1]["stopped"]
    rid = learner.bench_state()["runs"][0]["id"]
    app._run_command({"action": "bench_result", "req": 44, "id": rid})
    got = _for(auxes, "bench_result", 44)
    assert got["data"]["id"] == rid and json.loads(got["data"]["text"])["id"] == rid
    app._run_command({"action": "bench_result", "req": 45, "id": "nope"})
    assert "gone" in _for(auxes, "bench_result", 45)["data"]["error"]
    app._run_command({"action": "bench", "req": 46, "version": "v9"})
    assert "prompt version" in _for(auxes, "bench", 46)["data"]["error"]
    # the bandit switch and Reset tuning answer with a fresh game panel
    app._run_command({"action": "bandit_set", "req": 47, "on": False})
    assert _for(auxes, "game", 47)["data"]["prompts"]["on"] is False
    nb["TUNE"].outcome("boss_cover", "de", True, 0.9)
    app._run_command({"action": "tuning_reset", "req": 48})
    tun = _for(auxes, "game", 48)["data"]["tuning"]
    assert tun["knobs"] == [] and tun["log"][0]["why"] == "reset"


# ---------- pattern suggestions (dev/suggest_patterns.py): proposals only ----------

def test_suggest_patterns_proposes_and_tests_but_changes_nothing():
    import hashlib
    import sys
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    sys.path.insert(0, str(root / "dev"))
    import suggest_patterns as sp
    kit = root / "dev" / "cells" / "12d_kit.py"
    before = hashlib.sha256(kit.read_bytes()).hexdigest()
    misses = sp.read_misses(['{"pattern": "en_no_matter", "sentence": "No matter of the rain, we will go to the beach."}\n',
                             "not json\n", '{"pattern": "because", "sentence": "I stayed home cause it was raining."}\n',
                             '{"sentence": "no pattern"}\n'])
    assert [m["pattern"] for m in misses] == ["en_no_matter", "en_because"]
    res = sp.suggest(misses)
    nm = res["en_no_matter"]
    assert nm["now"] == [] and nm["proposals"] and nm["proposals"][0]["safe"]
    best = nm["proposals"][0]
    assert best["caught"] == [misses[0]["sentence"]] and best["regex"].endswith(f"|(?:{best['addition']})")
    assert best["tuning"]["precision"] >= 0.98 and best["held_out"]["precision"] >= 0.98
    assert all(not p["safe"] for p in nm["proposals"] if p["tuning"]["precision"] < 0.98)  # a wide one is never safe
    assert res["en_because"]["now"] == [misses[1]["sentence"]] and res["en_because"]["proposals"] == []
    assert "Nothing was changed" in sp.report(res)
    assert hashlib.sha256(kit.read_bytes()).hexdigest() == before  # a human applies a proposal
