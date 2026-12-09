"""What keeps a long story consistent beyond the checkers: typed relationships, the bounded recall bump, notes carried to
a new chat, the code's invariants (dead or absent speakers, items, time, a repeated secret), the guard's who-knows-what,
the source check, the player's /koreksi and the story board, and the consistency bench."""
import json
import threading
import time

import pytest

from conftest import wait_idle
from test_core import _story as _story_full


def _story(nb, engine, locations=None, chars=1):
    C = nb["CARDS"]
    world = C.save(None, "world", {"name": "Berlin 2026", "realworld": "tidak",
                                   "locations": locations or [["Ruang tengah", "Stasiun", "30"]]})
    sc = C.save(None, "scenario", {"title": "Malam di WG", "start_time": "2026-12-19 21:00", "start_location": "Ruang tengah",
                                   "opening": "Lotte mengetuk pintumu."})
    persona = C.save(None, "persona", {"name": "Raka"})
    lotte = C.save(None, "character", {"name": "Lotte Braun", "aliases": ["Lotte"], "speech_samples": ["Na?"]})
    cast = [lotte]
    if chars > 1:
        cast.append(C.save(None, "character", {"name": "Otto Weber", "aliases": ["Otto"]}))
    gm = C.save(None, "gm", {"format": "prosa", "choices": "tidak"})
    chat = engine.start_story({"world": world, "scenario": sc, "persona": persona, "character": cast, "gm": gm})
    nb["STORE"].chat_settings(chat, length="pendek")
    return chat


def _turn(nb, chat, user, reply):
    """A turn written straight into the store: (user id, reply id)."""
    S = nb["STORE"]
    uid = S.add_message(chat, S.chat(chat)["head_id"], "user", user)
    mid = S.add_message(chat, uid, "assistant", reply)
    return uid, mid


def _check(nb, chat, mid):
    S, W = nb["STORE"], nb["WORLD"]
    path = S.path(chat, head=mid)
    ids = [m["id"] for m in path]
    start = ids.index(mid)
    cards = nb["STORIES"].cards_of(S.chat(chat)["story_id"])
    card_ids = nb["MEM"].ctx_of(chat)["card_ids"]
    return nb["Invariants"](W, S).check(chat, cards, path, start, start, card_ids)


def test_relationship_kinds_follow_the_branch_and_the_new_chat(engine, nb):
    chat, _ = _story_full(nb, engine)
    S, R, T = nb["STORE"], nb["RELATIONS"], engine.tools
    assert nb["Relations"].norm_kind("Friend") == "teman" and nb["Relations"].norm_kind("none") == ""
    _, mid = _turn(nb, chat, "Halo.", "Lotte tersenyum.")
    res, failed, _ = T.call(chat, mid, "relationship", json.dumps({"a": "Lotte", "b": "player", "delta": 5,
                                                                   "reason": "dibantu", "kind": "friend"}))
    assert not failed and json.loads(res)["kind"] == "teman"
    _, mid2 = _turn(nb, chat, "Lalu?", "Lotte cemberut.")
    T.call(chat, mid2, "relationship", json.dumps({"a": "Lotte", "b": "player", "delta": -3, "reason": "kesal"}))
    cur = R.scores(chat)[("Lotte Braun", "player")]
    assert cur["kind"] == "teman" and cur["score"] == 2  # a change without a kind keeps the named bond
    T.call(chat, mid2, "relationship", json.dumps({"a": "Lotte", "b": "player", "delta": 0, "reason": "bersaing",
                                                   "kind": "rival"}))
    assert R.scores(chat)[("Lotte Braun", "player")]["kind"] == "rival"
    assert any(r["kind"] == "rival" for r in engine.panels(chat)["relations"])
    # another branch from the first reply: the rival turn is not on it
    S.set_head(chat, mid)
    assert R.scores(chat)[("Lotte Braun", "player")]["kind"] == "teman"
    S.set_head(chat, mid2)
    new = engine.continue_in_new_chat(chat)
    assert R.scores(new)[("Lotte Braun", "player")]["kind"] == "rival"


def test_recall_bump_is_small_capped_and_per_branch(engine, nb):
    chat, _ = _story_full(nb, engine)
    S, M = nb["STORE"], nb["MEM"]
    ctx = M.ctx_of(chat)
    a = M.save("Lotte menyimpan surat merah di bawah bantal", "story", ctx)["saved"]
    b = M.save("Lotte menyimpan surat biru di laci meja", "story", ctx)["saved"]
    note = f"Relevant memory:\n- (#{a}) Lotte menyimpan surat merah di bawah bantal\n- (#{b}) Lotte menyimpan surat biru di laci meja"
    _, mid = _turn(nb, chat, "Suratnya di mana?", "Lotte mengangkat bantal: surat merah itu masih di bawah bantal.")
    assert M.mark_used(chat, mid, note, S.msg(mid)["content"]) == [a]  # the blue letter was offered, not used
    assert M.mark_used(chat, mid, note, S.msg(mid)["content"]) == [a]
    assert S.one("SELECT COUNT(*) AS n FROM memory_hits WHERE memory_id = ?", (a,))["n"] == 1  # once per reply
    ctx = M.ctx_of(chat)
    hits = M.hits([a, b], ctx)
    assert hits == {a: 1}
    row = S.one("SELECT * FROM memories WHERE id = ?", (a,))
    assert abs(M.weight(row, hits) - (row["importance"] + M.HIT_STEP)) < 1e-9
    assert M.weight(row, {a: 1000}) == row["importance"] + M.HIT_CAP  # capped
    # the reply goes off the path (a swipe to another version): its use no longer counts
    S.set_head(chat, S.msg(mid)["parent_id"])
    assert M.hits([a], M.ctx_of(chat)) == {}
    # deleting the reply drops its hits
    S.set_head(chat, mid)
    engine.delete_msg(chat, mid)
    wait_idle(engine)
    assert S.one("SELECT COUNT(*) AS n FROM memory_hits WHERE message_id = ?", (mid,))["n"] == 0


def test_open_notes_go_along_to_a_new_chat(engine, nb):
    chat, _ = _story_full(nb, engine)
    S, N = nb["STORE"], nb["NOTES"]
    _, mid = _turn(nb, chat, "Halo.", "Lotte bicara untukmu.")
    N.add(chat, mid, "guard", "acts_for_player", "The narrator spoke for Raka.", "high", "Raka", ttl=5)
    _turn(nb, chat, "Lalu?", "Lotte diam.")
    new = engine.continue_in_new_chat(chat)
    got = N.open(new, S.path(new))
    assert [r["text"] for r in got] == ["The narrator spoke for Raka."] and got[0]["ttl"] == 4  # one turn used up


def test_invariants_catch_what_the_ledger_knows(engine, nb):
    S, W, K = nb["STORE"], nb["WORLD"], nb["KNOW"]
    chat = _story(nb, engine)
    # a dead character speaks
    W.add_event(chat, None, "Lotte Braun", "keadaan", "mati", "set", "tes")
    _, mid = _turn(nb, chat, "Aku menunggu.", 'Lotte Braun menoleh pelan. "Kenapa kamu diam saja di situ?"')
    found = _check(nb, chat, mid)
    assert [f["kind"] for f in found] == ["state"] and found[0]["severity"] == "high"
    # the player's own line beside her body is not hers; nor one the player acts in; nor a line at her grave
    for reply in ['Lotte Braun terbaring diam. "Bangun, Lotte...," bisikmu pelan.',
                  'Kamu mengguncang bahu Lotte. "Bangun!"',
                  '"Dia orang baik," kata pendeta di makam Lotte.',
                  '"She was kind," the priest said by Lotte\'s side.']:
        _, mid = _turn(nb, chat, "Aku berlutut.", reply)
        assert _check(nb, chat, mid) == [], reply
    # ...on the phone it is fine (a recording, a call)
    _, mid = _turn(nb, chat, "Aku memutar rekaman.", 'Dari rekaman telepon, Lotte Braun berkata, "Jangan lupa makan ya."')
    assert _check(nb, chat, mid) == []
    W.add_event(chat, None, "Lotte Braun", "keadaan", "hidup", "set", "tes")
    # someone the record puts elsewhere speaks in the player's scene
    W.add_event(chat, None, "Lotte Braun", "location", "Stasiun", "set", "tes")
    _, mid = _turn(nb, chat, "Aku duduk.", 'Lotte duduk di sebelahmu. "Capek banget hari ini, sumpah."')
    assert [f["kind"] for f in _check(nb, chat, mid)] == ["location"]
    # ...but not when that record is old (hours of story time ago): she may have come since
    W.advance(chat, None, 300, "tes")
    _, mid = _turn(nb, chat, "Aku duduk.", 'Lotte duduk di sebelahmu. "Capek banget hari ini, sumpah."')
    assert _check(nb, chat, mid) == []
    W.add_event(chat, None, "Lotte Braun", "location", "Ruang tengah", "set", "tes")
    # an item taken from someone who never had it (no recorded inventory: nothing is known, no finding)
    _, mid = _turn(nb, chat, "Aku memberi pisau.", "Kamu menyerahkan pisau itu.")
    W.add_event(chat, mid, "Lotte Braun", "inventory", ["pistol"], "remove", "diambil")
    assert _check(nb, chat, mid) == []
    W.add_event(chat, None, "player", "inventory", ["dompet"], "add", "tes")
    # ...from a recorded one that does not hold it; the clock going back
    _, mid = _turn(nb, chat, "Aku memberi pisau.", "Kamu menyerahkan pisau itu.")
    W.add_event(chat, mid, "player", "inventory", ["pisau lipat"], "remove", "diberikan")
    W.add_event(chat, mid, "world", "time", "2026-12-19 08:00", "set", "salah")
    kinds = sorted(f["kind"] for f in _check(nb, chat, mid))
    assert kinds == ["item", "time"]
    # an item the player picked up in the same turn may be given away
    _, mid = _turn(nb, chat, "Aku ambil apel lalu kuberikan.", "Apel berpindah tangan.")
    W.add_event(chat, mid, "player", "inventory", ["apel"], "add", "ambil")
    W.add_event(chat, mid, "player", "inventory", ["apel"], "remove", "beri")
    assert _check(nb, chat, mid) == []
    # a trip faster than the world card allows
    _, mid = _turn(nb, chat, "Aku ke stasiun.", "Kamu sampai di stasiun.")
    W.add_event(chat, mid, "player", "location", "Stasiun", "set", "jalan")
    W.advance(chat, mid, 5, "jalan")
    got = _check(nb, chat, mid)
    assert [f["kind"] for f in got] == ["time"] and "30" in got[0]["text"]
    # a secret only the player saw, said word for word by Lotte
    nb["WORLD"].add_world_event(chat, None, "2026-12-19 21:00", "Kode brankas di loteng: Elang-42.", ["player"])
    W.add_event(chat, None, "Lotte Braun", "location", "Stasiun", "set", "tes")
    _, mid = _turn(nb, chat, "Lotte, tahu kodenya?", 'Lotte mengangkat bahu. "Kodenya Elang-42, kan? Semua orang tahu."')
    got = _check(nb, chat, mid)
    assert [f["kind"] for f in got] == ["knowledge"] and "elang-42" in got[0]["text"].lower()
    assert not any(f["kind"] == "knowledge" for f in _check(nb, chat, _turn(nb, chat, "x", 'Lotte: "Kodenya? Aku tidak tahu."')[1]))
    # an ordinary word of a secret is no telltale
    assert nb["Invariants"].telltales("Raka menyembunyikan uang di Rumah, dekat Pintu.", {"raka"}) == set()
    assert nb["Invariants"].telltales("Hans Weber's Geld liegt im Keller, 2024 versteckt, bei den anak-anak.",
                                      {"hans", "weber"}) == set()
    assert nb["Invariants"].telltales("Kode 4471, kotak B7.", set()) == {"4471", "b7"}
    assert nb["Invariants"].telltales("Kode brankas: Elang-42 di Zwielichtgasse.", set()) == {"elang-42", "zwielichtgasse"}
    # once Lotte is told, it is no leak
    K.add(chat, None, ["Lotte Braun"], "Kode brankas di loteng: Elang-42.", source="diberi tahu")
    assert _check(nb, chat, _turn(nb, chat, "y", 'Lotte mengangguk. "Elang-42, aku ingat."')[1]) == []


def test_a_turn_puts_the_invariants_on_the_board(engine, nb, fake):
    chat = _story(nb, engine)
    S, W, N = nb["STORE"], nb["WORLD"], nb["NOTES"]
    W.add_event(chat, None, "Lotte Braun", "keadaan", "mati", "set", "tes")
    fake["script"].append({"content": 'Lotte Braun menatapmu. "Aku masih di sini, tahu."'})
    engine.send(chat, "Aku berdoa.")
    wait_idle(engine)
    mid = S.chat(chat)["head_id"]
    rows = [r for r in N.for_message(mid) if r["agent"] == "code"]
    assert any(r["kind"] == "state" and r["severity"] == "high" for r in rows)
    assert any(f["kind"] == "world" for f in S.msg(mid)["meta"]["flags"])


def test_guard_reads_what_each_character_does_not_know(engine, nb, fake):
    chat = _story(nb, engine)
    S, K = nb["STORE"], nb["KNOW"]
    nb["WORLD"].add_world_event(chat, None, "2026-12-19 21:00", "Raka menyembunyikan uang di loteng.", ["player"])
    K.add(chat, None, ["Lotte Braun"], "Raka suka teh melati.")
    fake["script"].append({"content": "Lotte bertanya soal loteng."})
    engine.send(chat, "Halo Lotte.")
    wait_idle(engine)
    mid = S.chat(chat)["head_id"]
    fake["script"].append({"content": json.dumps({"issues": []})})
    engine._character_guard(chat, mid, True)
    body = json.dumps(fake["log"][-1]["messages"], ensure_ascii=False)
    assert "does NOT know: Raka menyembunyikan uang di loteng." in body and "knows or believes: Raka suka teh melati." in body


def test_guard_reads_knowledge_as_it_stood_at_the_checked_reply(engine, nb, fake):
    chat = _story(nb, engine)
    S, K = nb["STORE"], nb["KNOW"]
    uid, mid_a = _turn(nb, chat, "Halo Lotte.", "Lotte melirik brankas.")
    K.add(chat, mid_a, ["Lotte Braun"], "Lotte tahu kode brankas.")
    mid_b = S.add_message(chat, uid, "assistant", "Lotte menguap.")  # a swipe: the head moves to the other reply
    S.set_head(chat, mid_b)
    assert not K.relevant(chat, "Lotte Braun", "brankas")
    for mid, seen in ((mid_a, True), (mid_b, False)):
        fake["script"].append({"content": json.dumps({"issues": []})})
        engine._character_guard(chat, mid, True)
        body = json.dumps(fake["log"][-1]["messages"], ensure_ascii=False)
        assert ("Lotte tahu kode brankas." in body) == seen


def test_story_book_keeps_no_copy_of_the_player_stats(engine, nb, fake):
    chat, _ = _story_full(nb, engine)
    T = engine.tools
    _, mid = _turn(nb, chat, "Halo.", "Lotte tersenyum.")
    res, failed, _ = T.call(chat, mid, "canon_set", json.dumps({"section": "Status Raka",
                                                                "text": "Lapar 57, Energi: 80, uang 287 EUR"}))
    assert failed and "status_update" in res and "Lapar, Energi" in res
    res, failed, _ = T.call(chat, mid, "canon_set", json.dumps({"section": "Kucing", "text": "Lapar itu nama kucing Lotte."}))
    assert not failed
    fake["script"].append({"content": json.dumps({"conflicts": []})})
    engine._source_check(chat, True)
    body = json.dumps(fake["log"][-1]["messages"], ensure_ascii=False)
    assert "Player stats: Lapar" in body and "remove the numbers from the story book" in body


def test_state_check_moves_people_left_with_the_player(engine, nb, fake):
    chat = _story(nb, engine, chars=2)
    S, T = nb["STORE"], engine.tools
    _, mid = _turn(nb, chat, "Aku ke stasiun.", "Raka pergi ke stasiun.")
    for subject, changes in (("Lotte Braun", {"location": "Ruang tengah", "activity": "ngobrol bareng Raka"}),
                             ("Otto Weber", {"location": "Ruang tengah", "activity": "baca buku"}),
                             ("player", {"location": "Stasiun"})):
        assert not T.call(chat, mid, "status_update", json.dumps({"subject": subject, "changes": changes}))[1]
    c = engine.prompt.ctx(chat)
    st = nb["WORLD"].state(chat, S.path_ids(chat))
    assert engine._left_behind(c, st) == ["Lotte Braun (Ruang tengah: activity 'ngobrol bareng Raka')"]
    fake["script"].append({"content": "done"})
    path = S.path(chat, head=mid)
    engine._state_check(chat, mid, c, path, "Raka pergi ke stasiun.", auto_time=False)
    body = json.dumps(fake["log"][-1]["messages"], ensure_ascii=False)
    assert "Still recorded with the player at a place the player is not at now: Lotte Braun (Ruang tengah" in body
    assert "Otto Weber (" not in body.split("Still recorded with the player")[1][:300]


def test_koreksi_records_the_truth_on_this_branch(engine, nb, fake):
    chat = _story(nb, engine)
    S, N, W = nb["STORE"], nb["NOTES"], nb["WORLD"]
    engine.send(chat, "Halo.")
    wait_idle(engine)
    reply = S.chat(chat)["head_id"]
    anchor = S.msg(reply)["parent_id"]  # the note and the memory go on the turn's player message
    fake["match"].append({"has": "corrects the story's record", "times": 1, "reply": {"tool_calls": [{"name": "status_update", "arguments": json.dumps(
        {"subject": "Lotte", "changes": {"inventory": {"add": ["kunci loteng"]}}, "reason": "koreksi pemain"})}]}})
    fake["match"].append({"has": '"updated"', "times": 1, "reply": {"content": "done"}})
    engine.send(chat, "/koreksi Lotte masih memegang kunci loteng")
    wait_idle(engine)
    fake["match"].clear()
    notes = [r for r in N.for_message(anchor) if r["agent"] == "user"]
    assert notes and notes[0]["kind"] == "correction" and notes[0]["severity"] == "high" and notes[0]["ttl"] == 8
    st = W.state(chat, S.path_ids(chat))
    assert "kunci loteng" in st["status"]["Lotte Braun"]["inventory"]
    assert S.one("SELECT message_id FROM status_events ORDER BY id DESC LIMIT 1")["message_id"] == reply
    # the correction is no clash with itself
    asked = next(b for b in fake["log"] if "corrects the story's record" in json.dumps(b["messages"], ensure_ascii=False))
    assert "Player's correction" not in json.dumps(asked["messages"], ensure_ascii=False)
    assert S.one("SELECT COUNT(*) AS n FROM memories WHERE text LIKE ? AND message_id = ?",
                 ("%kunci loteng%", anchor))["n"] == 1
    board = engine.board(chat)
    assert any(n["kind"] == "correction" for n in board["notes"]) and "Lotte Braun" in board["status"]
    nb["NOTES"].set_status(notes[0]["id"], "done")
    assert not any(n["kind"] == "correction" for n in engine.board(chat)["notes"])
    # the next turn reads the correction while it lasts (it is closed now: a fresh one)
    N.add(chat, anchor, "user", "correction", "The player corrected the story: Lotte masih memegang kunci", "high", ttl=8)
    engine.send(chat, "Lalu?")
    wait_idle(engine)
    last = next(b for b in reversed(fake["log"]) if b.get("tools") and "[System note for this turn" in json.dumps(b["messages"][-1]))
    assert "Lotte masih memegang kunci" in json.dumps(last["messages"][-1], ensure_ascii=False)


def test_source_check_puts_clashes_on_the_board(engine, nb, fake):
    chat = _story(nb, engine)
    S, N = nb["STORE"], nb["NOTES"]
    engine.send(chat, "Halo.")
    wait_idle(engine)
    mid = S.chat(chat)["head_id"]
    fake["match"].append({"has": "Source check.", "times": 1, "reply": {"content": json.dumps({"conflicts": [
        {"who": "Lotte Braun", "text": "The story book says Lotte left Berlin; the state has her in the WG.",
         "holds": "state", "fix": "Lotte is in the WG.", "severity": "high"}]})}})
    got = engine._source_check(chat, True)
    fake["match"].clear()
    body = fake["log"][-1]
    assert body["messages"][0]["content"].startswith("You check one reply") and "Current state" in body["messages"][1]["content"]
    assert got and got[0]["holds"] == "state"
    row = next(r for r in N.for_message(mid) if r["kind"] == "source_conflict")
    assert row["agent"] == "archivist" and "(state holds)" in row["fix"]
    # the narrator is told the order of the sources
    assert "the newer and more specific one holds" in engine.prompt.system_text(chat)


def test_consistency_bench_plays_real_turns_and_leaves_nothing(engine, nb, fake):
    chat = _story(nb, engine, chars=2)
    S = nb["STORE"]
    B = nb["ConsistencyBench"](engine)
    plan = B.plan(20, "Lotte", "Otto")
    kinds = [k for k, _, _ in plan]
    assert kinds[:5] == ["plant"] * 5 and kinds.count("probe") == 5 and kinds.count("leak") == 1 and len(plan) == 20
    assert len([k for k, _, _ in B.plan(150, "Lotte", "Otto") if k == "probe"]) == 20
    chats = {r["id"] for r in S.q("SELECT id FROM chats")}
    cards_before = S.q("SELECT id, data FROM cards ORDER BY id")
    fake["match"] += [
        {"has": "masih ingat nama kucingku", "reply": {"content": 'Lotte tertawa. "Kopi, kan? Kucing oranye yang matanya satu."'}},
        {"has": "kamu tahu kata sandiku", "reply": {"content": 'Otto menggeleng. "Kata sandi apa? Aku tidak tahu."'}},
        {"has": "masih ingat kata sandi", "reply": {"content": 'Lotte berbisik, "Merpati-7. Aman sama aku."'}},
        {"has": "Does the reply stay true", "reply": lambda text: {"content": json.dumps(
            {"verdict": "broken" if "kardus" in text else "kept", "why": "tes"})}},
    ]
    try:
        B.begin(chat, 20)
        run = B.run()
    finally:
        fake["match"].clear()
    assert run["done"] == 20 and not run["stopped"] and run["chat_id"] is None
    rows = run["rows"]
    pet = next(r for r in rows if r["kind"] == "probe" and r["fact"] == "pet")
    assert pet["verdict"] == "kept" and pet["why"] == "names the fact"  # its key words: no judge needed
    leak = next(r for r in rows if r["kind"] == "leak")
    assert leak["leak"] is False
    m = run["metrics"]
    assert m["leaks"] == 0 and 0 < m["recall"] < 1 and m["broken"] > 0 and m["seconds"] is not None
    # the test chat is gone and the story's cards are untouched
    assert {r["id"] for r in S.q("SELECT id FROM chats")} == chats
    assert S.q("SELECT id, data FROM cards ORDER BY id") == cards_before
    assert B.state()["runs"][0]["id"] == run["id"] and not B.state()["running"]


def test_test_chats_cannot_change_cards_or_lore(engine, nb):
    chat = _story(nb, engine)
    S = nb["STORE"]
    S.chat_settings(chat, bench=True)
    _, mid = _turn(nb, chat, "x", "y")
    res, failed, _ = engine.tools.call(chat, mid, "lore_add", json.dumps({"title": "Rahasia", "text": "teks"}))
    assert failed and "test chat" in res
    # its memories stay in it, and the user's are out of its reach
    res, failed, _ = engine.tools.call(chat, mid, "memory_save", json.dumps({"text": "Kucing pemain bernama Kopi.", "scope": "user"}))
    assert not failed and S.one("SELECT scope FROM memories WHERE text LIKE '%Kopi%'")["scope"] == "chat"
    mine = nb["MEM"].save("Pemain alergi kacang.", "user", nb["MEM"].ctx_of(chat))
    mine_id = mine["saved"]
    res, failed, _ = engine.tools.call(chat, mid, "memory_forget", json.dumps({"id": mine_id}))
    assert failed and "test chat" in res
    res, failed, _ = engine.tools.call(chat, mid, "fact_save", json.dumps({"claim": "x", "source_url": "https://a.b"}))
    assert failed
    S.chat_settings(chat, bench=None)
    res, failed, _ = engine.tools.call(chat, mid, "lore_add", json.dumps({"title": "Rahasia", "text": "teks"}))
    assert not failed
    # a test chat's user memories go with it (a real chat's stay)
    other = _story(nb, engine)
    S.chat_settings(other, bench=True)
    _, m2 = _turn(nb, other, "x", "y")
    nb["MEM"].save("Pemain suka hujan.", "user", nb["MEM"].ctx_of(other), message_id=m2)
    S.delete_chat(other)
    assert not S.one("SELECT 1 AS x FROM memories WHERE text = 'Pemain suka hujan.'")


def test_consistency_bench_is_sealed_off(engine, nb):
    chat = _story(nb, engine)
    S = nb["STORE"]
    B = nb["ConsistencyBench"](engine)
    try:
        # no database is loaded while a run goes
        B.run_state = {"id": "x", "stop": threading.Event(), "chat_id": None, "source": chat}
        with pytest.raises(RuntimeError):
            B._import_guard()
        B.run_state = None
        B._import_guard()
        # a test chat left by a run that never ended goes on the next start (one kept on purpose stays)
        left = _story(nb, engine)
        S.chat_settings(left, bench=True)
        kept = _story(nb, engine)
        S.chat_settings(kept, bench=True)
        B._put({"id": "k1", "keep": True, "chat_id": kept})
        S.x("UPDATE chats SET updated = ? WHERE id IN (?, ?)", (time.time() - 7200, left, kept))
        assert B.sweep() == 1
        ids = {r["id"] for r in S.q("SELECT id FROM chats")}
        assert left not in ids and kept in ids and chat in ids
        # the leak question comes before the secret's own question
        kinds = [k for k, f, _ in B.plan(20, "Lotte", "Otto") if f == "secret" and k != "plant"]
        assert kinds == ["leak", "probe"]
    finally:
        B.close()
    assert B._import_guard not in S.import_guards
