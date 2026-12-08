"""The agents around the narrator: the reranker, the blackboard (notes), the small-context checkers (archivist, character
guard), the GM plan, the repetition boost, the recall of compacted turns, the voice bank, the idle memory merge, and the
trace and bench measures built on them."""
import json
import os

import pytest

from conftest import wait_idle
from test_core import _story as _story_full


def _story(nb, engine):
    """A story whose replies are not lengthened (a short scripted reply would get the fake's paragraphs added)."""
    chat, world = _story_full(nb, engine)
    nb["STORE"].chat_settings(chat, length="pendek")
    return chat, world


@pytest.fixture()
def rerank_on(nb, monkeypatch):
    """The reranker pointed at the fake server (scores = shared words), fresh health state; off again afterwards."""
    root = os.environ["QCHAT_BASE_URL"].removesuffix("/v1")
    monkeypatch.setenv("QCHAT_RERANK_URL", root)
    rr = nb["RERANK"]
    rr._ok_at = rr._down_until = 0.0
    rr._logits = None
    yield rr
    monkeypatch.setenv("QCHAT_RERANK_URL", "http://127.0.0.1:9")
    rr._ok_at = rr._down_until = 0.0


def _last_story_request(fake):
    """The last main request of a turn (it carries the turn's note), not a side request such as adding paragraphs."""
    return next(b for b in reversed(fake["log"]) if b.get("tools") and "[System note for this turn" in json.dumps(b["messages"][-1]))


def _note_text(body):
    return "\n".join(str(m.get("content")) for m in body["messages"] if m["role"] == "user")


def test_reranker_orders_by_reading_and_falls_back(nb, rerank_on, monkeypatch):
    rr = rerank_on
    items = ["Otto sells bread at the market", "Lotte keeps the red letter under her pillow", "It rains in Berlin"]
    got, scores = rr.rank("where does Lotte keep the red letter", items, lambda s: s)
    assert got[0].startswith("Lotte keeps") and scores[0] >= scores[-1]
    got, scores = rr.rank("where does Lotte keep the red letter", items, lambda s: s, floor=0.2)
    assert got == ["Lotte keeps the red letter under her pillow"]
    # a dead reranker: the caller's order stays, and it is not asked again for a while
    monkeypatch.setenv("QCHAT_RERANK_URL", "http://127.0.0.1:9")
    rr._ok_at = rr._down_until = 0.0
    got, scores = rr.rank("red letter", items, lambda s: s)
    assert scores is None and got == items and not rr.ready()
    # switched off
    monkeypatch.setenv("QCHAT_RERANK", "0")
    assert not rr.ready()


def test_reranker_squashes_raw_logits(nb, monkeypatch):
    rr = nb["Reranker"](type("S", (), {"rerank_ready": lambda self: True, "rerank_url": lambda self: "http://x"})())
    monkeypatch.setattr(nb["Sys"], "http", staticmethod(lambda *a, **k: (200, json.dumps(
        {"results": [{"index": 0, "relevance_score": 4.0}, {"index": 1, "relevance_score": -3.0}]}))))
    s = rr.scores("q", ["a", "b"])
    assert 0.9 < s[0] <= 1 and 0 <= s[1] < 0.1
    # a document without a score: a failure, not a half answer
    monkeypatch.setattr(nb["Sys"], "http", staticmethod(lambda *a, **k: (200, json.dumps({"results": [{"index": 0,
                                                                                                        "relevance_score": 0.5}]}))))
    assert rr.scores("q", ["a", "b"]) is None and rr.stats["fails"] >= 1


def test_memory_recall_is_reranked_and_drops_what_does_not_answer(engine, nb, rerank_on):
    chat, _ = _story(nb, engine)
    M = nb["MEM"]
    ctx = M.ctx_of(chat)
    M.save("Lotte keeps the red letter under her pillow", "story", ctx)
    M.save("Lotte likes the red tram in Berlin", "story", ctx)
    rows = M.search("where is the red letter Lotte keeps", ctx, limit=5)
    assert rows and rows[0]["text"].startswith("Lotte keeps the red letter")


def test_notes_board_redirects_the_next_turns(engine, nb, fake):
    chat, _ = _story(nb, engine)
    S, N = nb["STORE"], nb["NOTES"]
    fake["script"].append({"content": "Lotte memotong kalimatmu dan menjawab untukmu."})
    engine.send(chat, "Halo.")
    wait_idle(engine)
    mid = S.chat(chat)["head_id"]
    nid = N.add(chat, mid, "guard", "acts_for_player", "The narrator answered for Raka.", "SEVERE", "Raka",
                "menjawab untukmu", "Stop where Raka has to speak.")
    assert N.add(chat, mid, "guard", "acts_for_player", "The narrator answered for Raka!", "mid", "Raka") == nid  # same finding
    row = S.one("SELECT * FROM notes WHERE id = ?", (nid,))
    assert row["severity"] == "high" and row["agent"] == "guard" and row["status"] == "open"
    engine.send(chat, "Aku diam.")
    wait_idle(engine)
    note = _note_text(_last_story_request(fake))
    assert "Notes from the story checkers" in note and "The narrator answered for Raka." in note
    # after ttl (3) player turns it is no longer read
    for t in ("Satu.", "Dua.", "Tiga."):
        engine.send(chat, t)
        wait_idle(engine)
    assert "The narrator answered for Raka." not in _note_text(_last_story_request(fake))
    # a note about a reply that is not on the path (swiped away, another branch) is never read
    head = S.chat(chat)["head_id"]
    other = S.add_message(chat, S.msg(mid)["parent_id"], "assistant", "Versi lain.")
    S.set_head(chat, head)
    N.add(chat, other, "archivist", "state", "Lotte is dead in this version.", "high")
    assert all("dead in this version" not in r["text"] for r in N.open(chat, S.path(chat)))
    assert N.counts(mids=[mid])["total"] == 1


def test_continuity_check_reads_a_small_context_and_writes_notes(engine, nb, fake):
    chat, _ = _story(nb, engine)
    S, N = nb["STORE"], nb["NOTES"]
    fake["script"].append({"content": "Lotte bilang kamu dulu tinggal di Wina."})
    engine.send(chat, "Lotte, ingat aku?")
    wait_idle(engine)
    mid = S.chat(chat)["head_id"]
    assert (chat, mid) in engine.continuity_jobs and (chat, mid) in engine.guard_jobs  # both queued for the idle slots
    fake["script"].append({"content": json.dumps({"issues": [{"kind": "knowledge", "who": "Lotte Braun", "text": "knows about Vienna",
                                                              "fix": "she cannot know", "evidence": "tinggal di Wina",
                                                              "severity": "high"}]})})
    issues = engine._continuity_check(chat, mid, True)
    body = fake["log"][-1]
    assert body["messages"][0]["content"].startswith("You check one reply") and not body.get("tools")
    assert "[The reply to check]" in body["messages"][1]["content"]
    assert issues[0]["severity"] == "high"
    rows = N.for_message(mid)
    assert rows and rows[0]["agent"] == "archivist" and rows[0]["ttl"] == 5
    # the old way (the whole chat as prefix) is one GM setting away
    gm = nb["STORIES"].cards_of(S.chat(chat)["story_id"])["gm"]
    nb["CARDS"].set_field(gm["id"], "audit_context", "penuh")
    nb["STORIES"].refresh_versions(S.chat(chat)["story_id"])
    fake["script"].append({"content": json.dumps({"issues": []})})
    engine._continuity_check(chat, mid, True)
    assert fake["log"][-1].get("tools") and "[System task" in json.dumps(fake["log"][-1]["messages"][-1])


def test_character_guard_notes_and_weak_evidence(engine, nb, fake):
    chat, _ = _story(nb, engine)
    S, N = nb["STORE"], nb["NOTES"]
    fake["script"].append({"content": 'Lotte tersenyum. "Na, du bist spät dran," katanya. Raka mengangguk dan setuju.'})
    engine.send(chat, "Aku masuk.")
    wait_idle(engine)
    mid = S.chat(chat)["head_id"]
    fake["script"].append({"content": json.dumps({"issues": [
        {"kind": "acts_for_player", "who": "Raka", "text": "Raka was made to agree", "evidence": "Raka mengangguk dan setuju",
         "fix": "leave Raka's reaction to the player", "severity": "high"},
        {"kind": "voice", "who": "Lotte Braun", "text": "too formal", "evidence": "words that are not in the reply",
         "severity": "high"},
        {"kind": "weird", "text": "unknown kind becomes voice"}, "not a dict"]})})
    issues = engine._character_guard(chat, mid, True)
    assert [i["kind"] for i in issues] == ["acts_for_player", "voice", "voice"]
    assert issues[0]["severity"] == "high" and issues[1]["severity"] == "mid"  # a quote not in the reply is no proof
    assert len(N.for_message(mid)) == 3
    item = engine.display(chat)["items"][-1]
    assert item["guard"] and item["guard"][0]["kind"] == "acts_for_player"
    # a broken answer is an error on the reply, not a clean pass
    fake["script"] += [{"content": "not json"}, {"content": ""}]
    assert engine._character_guard(chat, mid, True) == []
    assert "guard_error" in S.msg(mid)["meta"]


def test_strict_checks_rewrite_only_for_severe_findings(engine, nb, fake):
    chat, _ = _story(nb, engine)
    S, C = nb["STORE"], nb["CARDS"]
    gm = nb["STORIES"].cards_of(S.chat(chat)["story_id"])["gm"]
    C.set_field(gm["id"], "continuity_check", "ketat")
    nb["STORIES"].refresh_versions(S.chat(chat)["story_id"])
    fake["script"] += [{"content": "Lotte menyapa dengan suara serak."},
                       {"content": json.dumps({"issues": [{"kind": "voice", "who": "Lotte Braun", "text": "a bit hoarse",
                                                           "fix": "", "severity": "low"}]})}]
    engine.send(chat, "Halo, Lotte.")
    wait_idle(engine, 60)
    last = engine.display(chat)["items"][-1]
    assert last["content"].startswith("Lotte menyapa") and last["swipe"] == [1, 1]  # a minor slip: a note, no rewrite
    errs = S.q("SELECT data FROM side_log WHERE kind = 'checker_error'")
    assert nb["NOTES"].for_message(S.chat(chat)["head_id"]), errs


def test_repetition_is_measured_and_boosts_the_next_turns(engine, nb, fake):
    chat, _ = _story(nb, engine)
    S, TXT = nb["STORE"], nb["TXT"]
    s = TXT.rep_score("a b c d e f g h i j k l m n o p", ["x a b c d e f g h y"])
    assert 0 < s["overlap"] < 1 and s["self"] == 0
    loop = "Hujan turun pelan di jendela kamar Lotte yang dingin. " * 6
    assert TXT.rep_score(loop, [])["self"] > 0.5
    line = "Hujan turun pelan di jendela kamar Lotte yang dingin dan sunyi malam ini, lampu jalan berkedip di luar."
    for t in ("Satu.", "Dua."):
        fake["script"].append({"content": line})
        engine.send(chat, t)
        wait_idle(engine)
    boost = S.chat(chat)["settings"].get("rep_boost")
    assert boost and boost["left"] == 2 and S.msg(S.chat(chat)["head_id"])["meta"]["rep_score"]["overlap"] >= 0.15
    fake["script"].append({"content": "Lotte membuka pintu, membawa dua cangkir teh panas."})
    engine.send(chat, "Tiga.")
    wait_idle(engine)
    body = _last_story_request(fake)
    base = float(nb["PROMPT"].sampling(nb["PROMPT"].ctx(chat)).get("presence_penalty") or 0)
    if nb["PROMPT"].ctx(chat)["preset"].get("backend") == "llama":
        assert body.get("dry_multiplier") == 0.8
    else:
        assert body.get("presence_penalty") == pytest.approx(min(0.8, base + 0.2))
    assert S.chat(chat)["settings"].get("rep_boost", {}).get("left") == 1


def test_compacted_turns_are_recalled_without_a_tool_call(engine, nb, fake, rerank_on):
    chat, _ = _story(nb, engine)
    S, P = nb["STORE"], nb["PROMPT"]
    fake["script"].append({"content": "Otto menyerahkan kunci perunggu kepadamu dan berkata gudang itu di belakang stasiun."})
    engine.send(chat, "Otto, apa yang kau punya?")
    wait_idle(engine)
    for t in ("Kita jalan.", "Aku lapar."):
        engine.send(chat, t)
        wait_idle(engine)
    path = S.path(chat)
    cut = path[-3]["id"]  # everything up to here was compacted into a summary
    S.x("INSERT INTO summaries (chat_id, node_id, from_id, level, text, core, created) VALUES (?, ?, ?, 'chunk', ?, '', 0)",
        (chat, cut, path[0]["id"], "Raka dan Lotte bertemu."))
    note, used = P.ephemeral(chat, S.path(chat), "Di mana kunci perunggu gudang stasiun itu?")
    assert "From earlier in this story" in note and "kunci perunggu" in note and used["earlier"]
    # without the reranker nothing weak is shown
    rerank_on._down_until = 10 ** 12
    note, _ = P.ephemeral(chat, S.path(chat), "Di mana kunci perunggu gudang stasiun itu?")
    assert "From earlier in this story" not in note


def test_voice_bank_takes_lines_only_the_character_said(engine, nb):
    chat, _ = _story(nb, engine)
    S, P = nb["STORE"], nb["PROMPT"]
    head = S.chat(chat)["head_id"]
    a = S.add_message(chat, head, "user", "Hai.")
    b = S.add_message(chat, a, "assistant", 'Lotte mengangkat alis. "Na, du bist wieder zu spät, Raka."\n\n'
                                            'Otto tertawa. "Ich habe dich gewarnt, mein Freund."')
    S.set_head(chat, b)
    c = P.ctx(chat)
    lotte = c["cards"]["character"][0]
    lines = P.voice_lines(c, S.path(chat), lotte, "terlambat")
    assert lines == ["Na, du bist wieder zu spät, Raka."]


def test_idle_memory_merge_is_undoable(engine, nb, rerank_on):
    chat, _ = _story(nb, engine)
    M, S = nb["MEM"], nb["STORE"]
    ctx = M.ctx_of(chat)
    a = M.save("Raka owes Otto twenty euros for the train ticket", "story", ctx, importance=0.4)["saved"]
    S.x("INSERT INTO memories (scope, story_id, kind, text, created, updated, importance) VALUES "
        "('story', ?, 'fact', ?, 0, 0, 0.9)", (ctx["story_id"], "Raka owes Otto twenty euros for the train ticket"))
    merged = M.dedup()
    assert len(merged) == 1
    left = S.q("SELECT id, importance FROM memories WHERE story_id = ? AND kind = 'fact'", (ctx["story_id"],))
    assert len(left) == 1 and left[0]["importance"] == 0.9
    log = S.one("SELECT id FROM memory_log WHERE action = 'forget' ORDER BY id DESC LIMIT 1")
    assert M.undo(log["id"]) and len(S.q("SELECT id FROM memories WHERE story_id = ?", (ctx["story_id"],))) == 2
    # different turns on different branches are never merged
    S.x("UPDATE memories SET message_id = 999999 WHERE id = ?", (a,))
    S.x("UPDATE memories SET message_id = 888888 WHERE id != ? AND story_id = ?", (a, ctx["story_id"]))
    assert M.dedup() == []


def test_gm_plan_steers_the_turn(engine, nb, fake):
    chat, _ = _story(nb, engine)
    S, C = nb["STORE"], nb["CARDS"]
    gm = nb["STORIES"].cards_of(S.chat(chat)["story_id"])["gm"]
    C.set_field(gm["id"], "gm_brief", "ya")
    nb["STORIES"].refresh_versions(S.chat(chat)["story_id"])
    fake["script"] += [{"content": json.dumps({"verdict": "not_possible", "why": "the door is bolted", "steer": "consequences",
                                               "dice": "none", "npcs": ["Lotte Braun"], "beat": "Lotte hears the noise",
                                               "threads": []})},
                       {"content": "Pintu tidak bergerak; Lotte mendengar suara itu."}]
    engine.send(chat, "Aku dobrak pintunya.")
    wait_idle(engine)
    plan_req = next(b for b in reversed(fake["log"]) if b["messages"][0]["content"].startswith("You check one reply")
                    and "[The player's message]" in b["messages"][1]["content"])
    assert "Aku dobrak pintunya." in plan_req["messages"][1]["content"]
    note = _note_text(_last_story_request(fake))
    assert "GM plan for this turn" in note and "steer by showing its consequences" in note and "Lotte hears the noise" in note
    # a broken plan costs nothing
    fake["script"] += [{"content": "no json"}, {"content": "Lotte menoleh."}]
    engine.send(chat, "Aku menunggu.")
    wait_idle(engine)
    assert "GM plan for this turn" not in _note_text(_last_story_request(fake))


def test_trace_view_shows_slots_checks_and_notes(engine, nb, fake):
    chat, _ = _story(nb, engine)
    S, N, TRACE = nb["STORE"], nb["NOTES"], nb["TRACE"]
    engine.send(chat, "Halo.")
    wait_idle(engine)
    mid = S.chat(chat)["head_id"]
    N.add(chat, mid, "code", "repetition", "Reused phrases.", "low")
    fake["script"].append({"content": json.dumps({"issues": []})})
    engine._continuity_check(chat, mid, True)
    view = TRACE.view()
    g = next(g for g in view["turns"] if g["mid"] == mid)
    assert g["notes"] and g["notes"][0]["kind"] == "repetition"
    assert any(r["kind"] == "continuity" for r in g["checks"]) and "revised" in g
    assert all("slot" in r for r in g["requests"])


def test_deleting_a_chat_drops_its_notes(engine, nb):
    chat, _ = _story(nb, engine)
    S, N = nb["STORE"], nb["NOTES"]
    N.add(chat, S.chat(chat)["head_id"], "code", "banned", "x", "low")
    S.delete_chat(chat)
    assert not S.q("SELECT id FROM notes WHERE chat_id = ?", (chat,))


def test_checkers_keep_their_slot_and_both_keep_their_findings(engine, nb, fake, monkeypatch):
    LLM, llm = nb["LLM"], nb["LLM_CLIENT"]
    assert nb["Prompt"].AUDIT_SYSTEM.startswith(LLM.OWN_PREFIX)
    monkeypatch.setattr(llm.servers, "preset", lambda: {"backend": "llama", "slots": 4})
    with llm.lane(LLM.BACKGROUND):
        # a long checker request with its own small context would only push the story's cache out of slot 0
        audit = [{"role": "system", "content": nb["Prompt"].AUDIT_SYSTEM}, {"role": "user", "content": "x" * 3 * LLM.SLOT0_FROM}]
        assert llm.slot(audit) in (2, 3)
    monkeypatch.undo()
    # continuity and the guard finish on one reply at once: neither overwrites the other's meta
    chat, _ = _story(nb, engine)
    S = nb["STORE"]
    mid = S.chat(chat)["head_id"]
    S.patch_meta(mid, continuity=[{"text": "a"}], continuity_checked=True)
    S.patch_meta(mid, guard=[], guard_checked=True)
    meta = S.msg(mid)["meta"]
    assert meta["continuity_checked"] and meta["guard_checked"] and meta["continuity"] == [{"text": "a"}]
    assert S.patch_meta(10 ** 9, x=1) is False


def test_notes_severity_words_ooc_turns_and_reused_ids(engine, nb, fake):
    chat, _ = _story(nb, engine)
    S, N = nb["STORE"], nb["NOTES"]
    assert [N.severity(x) for x in ("High", "critical", "Minor", "berat", "", "???")] == ["high", "high", "low", "high", "mid", "mid"]
    assert N.severity(None, "high") == "high"
    fake["script"].append({"content": "Lotte menjawab untukmu."})
    engine.send(chat, "Halo.")
    wait_idle(engine)
    mid = S.chat(chat)["head_id"]
    N.add(chat, mid, "guard", "acts_for_player", "The narrator answered for Raka.", "high", ttl=1)
    # an out-of-character question does not use up the note
    q = S.add_message(chat, mid, "user", "(OOC: berapa jam sekarang?)", ooc=True)
    a = S.add_message(chat, q, "assistant", "Jam tujuh.", ooc=True)
    S.set_head(chat, a)
    assert N.open(chat, S.path(chat))
    # a deleted reply takes its notes along: the id SQLite hands out next must not inherit them
    with S.lock:
        S.purge_messages([mid])
    assert not N.for_message(mid)


def test_strict_rewrite_keeps_minor_findings_and_checks_the_new_version(engine, nb, fake):
    chat, _ = _story(nb, engine)
    S, C, N = nb["STORE"], nb["CARDS"], nb["NOTES"]
    gm = nb["STORIES"].cards_of(S.chat(chat)["story_id"])["gm"]
    C.set_field(gm["id"], "continuity_check", "ketat")
    nb["STORIES"].refresh_versions(S.chat(chat)["story_id"])
    fake["script"] += [{"content": "Lotte bilang Raka dulu tinggal di Wina."},
                       {"content": json.dumps({"issues": [
                           {"kind": "knowledge", "who": "Lotte Braun", "text": "she cannot know Vienna", "fix": "drop it",
                            "severity": "Critical"},
                           {"kind": "voice", "who": "Lotte Braun", "text": "a little stiff", "fix": "", "severity": "low"}]})},
                       {"content": "Lotte menatapmu lama, lalu menuang teh."}]
    engine.send(chat, "Lotte, ingat aku?")
    wait_idle(engine, 60)
    head = S.chat(chat)["head_id"]
    assert S.msg(head)["content"].startswith("Lotte menatapmu")  # "Critical" counts as severe: rewritten once
    moved = [r["text"] for r in N.for_message(head)]
    assert "a little stiff" in moved and "she cannot know Vienna" not in moved  # the minor finding follows
    assert (chat, head) in engine.continuity_jobs  # the new version is still checked, in the background


def test_explicit_search_never_comes_back_empty_but_recall_may(engine, nb, rerank_on):
    chat, _ = _story(nb, engine)
    M = nb["MEM"]
    ctx = M.ctx_of(chat)
    M.save("Otto repairs bicycles near the station", "story", ctx)
    M.save("Otto hates the winter wind", "story", ctx)
    # the reranker finds nothing in common with a bare "Otto?" beyond the name: the floor would drop all
    rr = rerank_on
    old = rr.scores
    rr.scores = lambda q, texts: [0.0] * len(texts)
    try:
        assert len(M.search("Otto", ctx, limit=5)) == 2
        assert M.search("Otto", ctx, limit=5, empty_ok=True) == []
    finally:
        rr.scores = old


def test_reranker_scale_is_probed_once(nb, monkeypatch):
    rr = nb["Reranker"](type("S", (), {"rerank_ready": lambda self: True, "rerank_url": lambda self: "http://x"})())
    calls = []

    def http(*a, **k):
        body = a[2]
        calls.append(body["query"])
        # raw logits: the probe's off-topic pair is far below 0; later calls happen to fall inside 0..1
        n = len(body["documents"])
        vals = [5.0, -6.0] if "France" in body["query"] else [0.95] * n
        return 200, json.dumps({"results": [{"index": i, "relevance_score": vals[i]} for i in range(n)]})
    monkeypatch.setattr(nb["Sys"], "http", staticmethod(http))
    s = rr.scores("q", ["a"])
    assert s[0] == pytest.approx(1 / (1 + 2.718281828 ** -0.95), rel=1e-3)  # squashed, not taken as P(yes) = 0.95
    rr.scores("q2", ["b"])
    assert sum("France" in q for q in calls) == 1


def test_gm_plan_survives_a_string_list_and_stays_out_of_the_query(engine, nb, fake):
    chat, _ = _story(nb, engine)
    S = nb["STORE"]
    gm = nb["STORIES"].cards_of(S.chat(chat)["story_id"])["gm"]
    nb["CARDS"].set_field(gm["id"], "gm_brief", "ya")
    nb["STORIES"].refresh_versions(S.chat(chat)["story_id"])
    head = S.chat(chat)["head_id"]
    u = S.add_message(chat, head, "user", "Aku buka pintunya.")
    S.set_head(chat, u)
    c = nb["PROMPT"].ctx(chat)
    fake["script"].append({"content": json.dumps({"verdict": "possible", "steer": "none", "npcs": "Lotte Braun",
                                                  "threads": "none", "beat": "the door creaks"})})
    plan = engine._gm_brief(chat, c, S.path(chat))
    assert "reacting: Lotte Braun" in plan and "L, o" not in plan and "threads to touch" not in plan
    assert "follow it, never mention it" not in plan.split("): ", 1)[-1]


def test_gm_plan_is_asked_once_per_turn_and_kept_for_rewrites(engine, nb, fake):
    chat, _ = _story(nb, engine)
    S = nb["STORE"]
    gm = nb["STORIES"].cards_of(S.chat(chat)["story_id"])["gm"]
    nb["CARDS"].set_field(gm["id"], "gm_brief", "ya")
    nb["STORIES"].refresh_versions(S.chat(chat)["story_id"])
    head = S.chat(chat)["head_id"]
    u = S.add_message(chat, head, "user", "Aku buka pintunya.")
    c = nb["PROMPT"].ctx(chat)
    fake["script"].append({"content": json.dumps({"verdict": "possible", "steer": "none", "beat": "the door creaks"})})
    n = len(fake["log"])
    first = engine._turn_plan(chat, c, u)
    assert "the door creaks" in first and S.msg(u)["meta"]["gm_plan"] == first
    # a rewrite or a retry follows the same plan without asking again; a reroll asks again
    assert engine._turn_plan(chat, c, u, reuse=True) == first and len(fake["log"]) == n + 1
    fake["script"].append({"content": json.dumps({"verdict": "impossible", "why": "locked", "steer": "information"})})
    assert "locked" in engine._turn_plan(chat, c, u) and len(fake["log"]) == n + 2
    # switched off: nothing asked, nothing stored
    nb["CARDS"].set_field(gm["id"], "gm_brief", "tidak")
    nb["STORIES"].refresh_versions(S.chat(chat)["story_id"])
    u2 = S.add_message(chat, u, "user", "Lagi.")
    assert engine._turn_plan(chat, nb["PROMPT"].ctx(chat), u2) is None and "gm_plan" not in S.msg(u2)["meta"]


def test_rerank_time_budget_and_bounded_merge(engine, nb, rerank_on):
    rr = rerank_on
    with rr.budget(0):
        assert rr.scores("red letter", ["the red letter"]) is None  # spent: callers keep their own order
    assert rr.scores("red letter", ["the red letter"]) is not None
    chat, _ = _story(nb, engine)
    M = nb["MEM"]
    ctx = M.ctx_of(chat)
    for i in range(3):
        M.save(f"Otto keeps a blue umbrella number {i} by the door", "story", ctx)
    old = rr.scores
    rr.scores = lambda q, texts: [0.1] * len(texts)  # the reranker says they differ
    try:
        assert M.dedup(max_calls=1) == []
        calls = []
        rr.scores = lambda q, texts: calls.append(q) or [0.1] * len(texts)
        M.dedup()
        # pairs already judged different are not read again
        assert len(calls) <= 1
    finally:
        rr.scores = old


def test_rewrite_moves_only_the_checkers_findings(engine, nb, fake):
    chat, _ = _story(nb, engine)
    S, N = nb["STORE"], nb["NOTES"]
    head = S.chat(chat)["head_id"]
    a = S.add_message(chat, head, "assistant", "Versi satu.")
    b = S.add_message(chat, head, "assistant", "Versi dua.")
    N.add(chat, a, "guard", "voice", "Lotte sounds too formal.", "mid", "Lotte Braun")
    N.add(chat, a, "code", "repetition", "The reply reused phrases.", "low")
    N.add(chat, a, "archivist", "knowledge", "She cannot know Vienna.", "high")
    N.add(chat, b, "guard", "voice", "Lotte sounds too formal!", "mid", "Lotte Braun")
    assert N.move(a, b) == 0  # the only candidate is already on the new version
    N.add(chat, a, "archivist", "location", "They were in the kitchen, not the hall.", "low")
    assert N.move(a, b) == 1 and "location" in [r["kind"] for r in N.for_message(b)]
    assert len(N.for_message(a)) == 4  # copied: the old version keeps its findings for a swipe back
    assert "repetition" not in [r["kind"] for r in N.for_message(b)]
