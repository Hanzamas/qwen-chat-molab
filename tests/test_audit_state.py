"""Regressions from the state audit: persistence, memory and world state (ids, branches, replay order, migrations,
housekeeping)."""
import json
import sqlite3
from datetime import datetime

import pytest

from conftest import wait_idle
from test_core import _story
from test_garbled import STORY


def _tree(S, chat):
    """head -> u1 -> a1 (branch A) and u1 -> b1 (branch B); the head ends on b1."""
    head = S.chat(chat)["head_id"]
    u1 = S.add_message(chat, head, "user", "halo")
    a1 = S.add_message(chat, u1, "assistant", "jawab A")
    b1 = S.add_message(chat, u1, "assistant", "jawab B")
    return u1, a1, b1


def _mem(S, mid):
    return S.one("SELECT * FROM memories WHERE id = ?", (mid,))


# ---------- 1. memory ids ----------

def test_memory_ids_are_never_reused(engine, nb):
    S, M = nb["STORE"], nb["MEM"]
    chat, _ = _story(nb, engine)
    m1 = S.add_message(chat, S.chat(chat)["head_id"], "assistant", "x")
    old = M.save("Lotte takut pada anjing besar", "story", M.ctx_of(chat), message_id=m1)["saved"]
    m2 = S.add_message(chat, m1, "assistant", "y")
    M.update(old, "Lotte takut pada anjing besar dan kucing", M.ctx_of(chat), message_id=m2)
    M.forget(old, M.ctx_of(chat))  # the Memory panel deletes it for good
    new = M.save("Raka punya sepeda merah di halaman", "story", M.ctx_of(chat), message_id=m2)["saved"]
    assert new != old
    hit = next(r for r in M.search("sepeda merah halaman", M.ctx_of(chat)) if r["id"] == new)
    assert hit["text"] == "Raka punya sepeda merah di halaman"


def test_old_database_gets_memory_ids_that_never_come_back(nb, tmp_path):
    p = tmp_path / "old.sqlite"
    S = nb["Store"](p)
    S.x("INSERT INTO memories (id, scope, kind, text, created, updated) VALUES (5, 'user', 'fact', 'kopi pagi', 10, 10)")
    S.x("INSERT INTO memories (id, scope, kind, text, created, updated) VALUES (7, 'user', 'fact', 'sepeda baru', 30, 30)")
    # memory 9 was deleted; memory 7 reused an id whose old log rows are still there
    S.x("INSERT INTO memory_log (memory_id, action, after, created) VALUES (9, 'save', 'hilang', 5)")
    S.x("INSERT INTO memory_log (memory_id, action, after, created) VALUES (7, 'save', 'anjing lama', 20)")
    S.x("INSERT INTO memory_log (memory_id, action, before, after, created) VALUES (7, 'update', 'anjing lama', 'anjing', 21)")
    S.x("INSERT INTO memory_log (memory_id, action, after, created) VALUES (7, 'save', 'sepeda baru', 30)")
    S.conn.close()
    # make it look like a database from before AUTOINCREMENT: same columns, plain INTEGER PRIMARY KEY
    c = sqlite3.connect(p)
    sql = c.execute("SELECT sql FROM sqlite_master WHERE name = 'memories'").fetchone()[0]
    c.execute("PRAGMA writable_schema = ON")
    c.execute("UPDATE sqlite_master SET sql = ? WHERE name = 'memories'", (sql.replace(" AUTOINCREMENT", ""),))
    c.execute("PRAGMA writable_schema = OFF")
    c.execute("DELETE FROM sqlite_sequence WHERE name = 'memories'")
    c.commit()
    c.close()
    S = nb["Store"](p)
    assert "AUTOINCREMENT" in S.one("SELECT sql FROM sqlite_master WHERE name = 'memories'")["sql"].upper()
    assert [r["id"] for r in S.q("SELECT id FROM memories ORDER BY id")] == [5, 7]
    assert S.q("SELECT rowid FROM memories_fts WHERE memories_fts MATCH 'sepeda'") == [{"rowid": 7}]
    # the rows of the memory that had id 7 before are gone; the deleted memory's log stays (undo needs it)
    assert [r["after"] for r in S.q("SELECT after FROM memory_log WHERE memory_id = 7")] == ["sepeda baru"]
    assert S.q("SELECT 1 AS x FROM memory_log WHERE memory_id = 9")
    nid = S.x("INSERT INTO memories (scope, kind, text, created, updated) VALUES ('user', 'fact', 'teh', 40, 40)")
    assert nid > 9
    assert S.q("SELECT rowid FROM memories_fts WHERE memories_fts MATCH 'teh'") == [{"rowid": nid}]
    S.conn.close()


# ---------- 2. replay in path order ----------

def test_late_rows_for_an_old_message_do_not_override_newer_turns(engine, nb):
    S, W, ST = nb["STORE"], nb["WORLD"], nb["STORIES"]
    chat, _ = _story(nb, engine)
    sid = S.chat(chat)["story_id"]
    head = S.chat(chat)["head_id"]
    u1 = S.add_message(chat, head, "user", "a")
    a1 = S.add_message(chat, u1, "assistant", "a")
    W.status_update(chat, a1, "player", {"location": "Taverne", "items": {"add": ["kunci"]}})
    ST.canon_set(sid, "Tempat", "Taverne", chat, message_id=a1)
    u2 = S.add_message(chat, a1, "user", "b")
    a2 = S.add_message(chat, u2, "assistant", "b")
    W.status_update(chat, a2, "player", {"location": "Bahnhof", "items": {"remove": ["kunci"]}})
    ST.canon_set(sid, "Tempat", "Bahnhof", chat, message_id=a2)
    # compaction notes for the old range, attributed to its cutoff (a1), written after the newer turn
    W.status_update(chat, a1, "player", {"location": "Taverne", "items": {"add": ["kunci"]}})
    ST.canon_set(sid, "Tempat", "Taverne", chat, message_id=a1)
    st = W.state(chat, S.path_ids(chat))
    assert st["status"]["player"]["location"] == "Bahnhof" and "kunci" not in st["status"]["player"]["items"]
    assert ST.canon(sid, S.visible_ids(chat), chat)["Tempat"] == "Bahnhof"
    assert ST.canon(sid, set(S.visible_ids(chat)))["Tempat"] == "Bahnhof"  # a plain set works too
    # a manual edit (no message) applies where it was made in time: over the turns before it ...
    ST.canon_set(sid, "Tempat", "Dapur", chat, chat_wide=True)
    assert ST.canon(sid, S.visible_ids(chat), chat)["Tempat"] == "Dapur"
    # ... and a later turn changes it again
    u3 = S.add_message(chat, a2, "user", "c")
    a3 = S.add_message(chat, u3, "assistant", "c")
    ST.canon_set(sid, "Tempat", "Jembatan", chat, message_id=a3)
    assert ST.canon(sid, S.visible_ids(chat), chat)["Tempat"] == "Jembatan"
    # the scenario's start location (no message, written first) still counts until a turn moves the player
    chat2, _ = _story(nb, engine)
    assert W.state(chat2, S.path_ids(chat2))["status"]["player"]["location"] == "Ruang tengah"


# ---------- 3. replay tolerates bad values ----------

def test_world_state_survives_bad_values(engine, nb):
    S, W, C, P = nb["STORE"], nb["WORLD"], nb["CARDS"], nb["PROMPT"]
    world = C.save(None, "world", {"name": "W", "realworld": "tidak"})
    sc = C.save(None, "scenario", {"title": "S", "start_time": "2026-12-19 21:00", "start_location": "Ruang", "opening": "Mulai."})
    persona = C.save(None, "persona", {"name": "Raka"})
    lotte = C.save(None, "character", {"name": "Lotte Braun", "aliases": ["Lotte"]})
    chat = engine.start_story({"world": world, "scenario": sc, "persona": persona, "character": [lotte]})
    head = S.chat(chat)["head_id"]
    u = S.add_message(chat, head, "user", "aku lapar")
    a = S.add_message(chat, u, "assistant", "kamu lapar")
    W.status_update(chat, a, "player", {"lapar": "sangat lapar"})  # text, before the card had this stat
    C.save(world, "world", {**C.get(world)["data"], "stats": [["lapar", "Lapar", 0, 100, 20, 4]]})
    nb["STORIES"].refresh_versions(S.chat(chat)["story_id"])
    st = W.state(chat, S.path_ids(chat))
    assert st["stats"][0]["key"] == "lapar" and st["stats"][0]["value"] == 20  # the bad event is left out
    assert S.side_logs(chat, "status_skipped")
    S.add_message(chat, a, "user", "lanjut")
    msgs, _ = P.build(chat)  # every later prompt still builds
    assert msgs[0]["role"] == "system"
    # the clock never runs back, and a huge skip is capped instead of overflowing
    t0 = W.state(chat, S.path_ids(chat))["time"]
    W.advance(chat, a, -180, "flashback")
    assert W.state(chat, S.path_ids(chat))["time"] == t0
    W.advance(chat, a, W.minutes("10000 tahun"), "lompat")
    t1 = W.state(chat, S.path_ids(chat))["time"]
    assert t0 < t1 <= datetime(t0.year + 11, 1, 1)
    for _ in range(900):  # many capped skips together still never raise
        W.add_event(chat, a, "world", "time", W.MAX_ADVANCE, op="add")
    W.add_event(chat, a, "world", "time", "banyak", op="add")
    assert W.state(chat, S.path_ids(chat))["time"].year <= 9999


# ---------- 4. the frozen prompt follows the branch ----------

def test_frozen_prompt_is_rebuilt_on_another_branch(engine, nb):
    S, ST, P = nb["STORE"], nb["STORIES"], nb["PROMPT"]
    chat, _ = _story(nb, engine)
    sid = S.chat(chat)["story_id"]
    u1, a1, b1 = _tree(S, chat)
    ST.canon_set(sid, "Nasib Lotte", "Lotte tewas di jembatan", chat, message_id=a1)
    S.set_head(chat, a1)
    P.new_epoch(chat)  # compaction on branch A
    assert "Lotte tewas" in P.system_text(chat)
    assert not any("Lotte tewas" in p["text"] for p in ST.pending_list(sid, chat))  # it is in the frozen prompt
    S.set_head(chat, b1)  # swipe to B
    assert "Lotte tewas" not in P.system_text(chat)
    S.set_head(chat, a1)  # and back: built on B's head, so A's change is news again
    assert "Lotte tewas" in P.system_text(chat)
    epoch = S.chat(chat)["epoch"]
    assert [r["epoch"] for r in S.q("SELECT epoch FROM snapshots WHERE chat_id = ?", (chat,))] == [epoch]


def test_story_book_change_after_the_freeze_waits_on_its_branch(engine, nb):
    S, ST, P = nb["STORE"], nb["STORIES"], nb["PROMPT"]
    chat, _ = _story(nb, engine)
    sid = S.chat(chat)["story_id"]
    u1, a1, b1 = _tree(S, chat)
    S.set_head(chat, u1)
    P.new_epoch(chat)  # frozen on u1
    ST.canon_set(sid, "Cuaca", "Badai", chat, message_id=a1)
    S.set_head(chat, a1)
    assert any("Badai" in p["text"] for p in ST.pending_list(sid, chat))
    S.set_head(chat, b1)
    assert not any("Badai" in p["text"] for p in ST.pending_list(sid, chat))
    # a change written later for the head the prompt was frozen on is news too (not in that prompt)
    ST.canon_set(sid, "Musim", "Dingin", chat, message_id=u1)
    assert any("Dingin" in p["text"] for p in ST.pending_list(sid, chat))


# ---------- 5 and 12. user and card memories ----------

def test_user_memory_text_is_the_same_in_every_chat(engine, nb):
    S, M = nb["STORE"], nb["MEM"]
    ca, _ = _story(nb, engine)
    cb, _ = _story(nb, engine)
    m1 = S.add_message(ca, S.chat(ca)["head_id"], "assistant", "x")
    mid = M.save("Pengguna suka kopi hitam tanpa gula", "user", M.ctx_of(ca), message_id=m1)["saved"]
    m2 = S.add_message(ca, m1, "assistant", "y")
    M.update(mid, "Pengguna sekarang suka teh hijau tanpa gula", M.ctx_of(ca), message_id=m2)
    for chat in (ca, cb):
        hit = next(r for r in M.search("teh hijau gula", M.ctx_of(chat)) if r["id"] == mid)
        frozen, _ = M.frozen(M.ctx_of(chat))
        assert "teh hijau" in hit["text"] and "teh hijau" in frozen
    S.set_head(ca, m1)  # the update's turn is rerolled away: back to the old text everywhere
    for chat in (ca, cb):
        hit = next(r for r in M.search("kopi hitam gula", M.ctx_of(chat)) if r["id"] == mid)
        frozen, _ = M.frozen(M.ctx_of(chat))
        assert "kopi hitam" in hit["text"] and "kopi hitam" in frozen and "teh hijau" not in frozen


def test_user_memory_changes_of_a_turn_follow_that_turn(engine, nb):
    S, M = nb["STORE"], nb["MEM"]
    chat, _ = _story(nb, engine)
    other, _ = _story(nb, engine)
    u1, a1, b1 = _tree(S, chat)
    keep = M.save("Pemain alergi kacang tanah sejak kecil", "user", M.ctx_of(chat))["saved"]  # Memory panel: global
    S.set_head(chat, a1)
    ghost = M.save("Pemain benci kucing oranye", "user", M.ctx_of(chat), message_id=a1)["saved"]
    assert M.forget(keep, M.ctx_of(chat), message_id=a1) == {"deleted": keep}
    assert _mem(S, keep)  # hidden, not deleted

    def seen(c, q):
        return {r["id"] for r in M.search(q, M.ctx_of(c))}
    for c in (chat, other):
        assert keep not in seen(c, "alergi kacang tanah") and ghost in seen(c, "benci kucing oranye")
    S.set_head(chat, b1)  # swipe: the turn that saved and forgot is gone
    for c in (chat, other):
        assert keep in seen(c, "alergi kacang tanah") and ghost not in seen(c, "benci kucing oranye")
        frozen, _ = M.frozen(M.ctx_of(c))
        assert "alergi kacang" in frozen and "kucing oranye" not in frozen
    assert M.where(_mem(S, ghost), M.ctx_of(other)) == "other"
    # deleting the reply (not the chat) takes its changes with it
    S.set_head(chat, a1)
    engine.delete_msg(chat, a1)
    assert keep in seen(other, "alergi kacang tanah") and not _mem(S, ghost)


def test_deleting_a_chat_keeps_what_its_live_turns_did_to_user_memories(engine, nb):
    S, M = nb["STORE"], nb["MEM"]
    chat, _ = _story(nb, engine)
    other, _ = _story(nb, engine)
    u1, a1, b1 = _tree(S, chat)
    S.set_head(chat, a1)
    live = M.save("Pemain bekerja sebagai perawat malam", "user", M.ctx_of(chat), message_id=a1)["saved"]
    dead = M.save("Pemain punya kakak di Hamburg", "user", M.ctx_of(chat), message_id=b1)["saved"]  # b1 is off the path
    S.delete_chat(chat)
    assert {r["id"] for r in M.search("perawat malam", M.ctx_of(other))} == {live}
    assert _mem(S, live)["message_id"] is None and not _mem(S, dead)


def test_fact_from_a_turn_counts_only_while_the_turn_is_live(engine, nb):
    S, M = nb["STORE"], nb["MEM"]
    chat, _ = _story(nb, engine)
    u1, a1, b1 = _tree(S, chat)
    S.set_head(chat, a1)
    fid = M.fact_save("Jembatan Oberbaum dibuka tahun 1896", message_id=a1)["saved"]
    assert any(f["id"] == fid for f in M.fact_lookup("Jembatan Oberbaum dibuka"))
    S.set_head(chat, b1)
    assert not any(f["id"] == fid for f in M.fact_lookup("Jembatan Oberbaum dibuka"))


def test_rollback_undoes_user_memory_changes(engine, nb, fake):
    chat, _ = _story(nb, engine)
    S, M = nb["STORE"], nb["MEM"]
    keep = M.save("Pemain alergi udang sejak kecil", "user", M.ctx_of(chat))["saved"]
    fake["script"] += [
        {"content": "", "tool_calls": [{"name": "memory_forget", "arguments": json.dumps({"id": keep})},
                                       {"name": "memory_save", "arguments": json.dumps({"text": "GHOSTFACT pemain benci hujan",
                                                                                        "scope": "user"})}]},
        {"content": "Lotte tersenyum. " + "Lotte " * 60},  # runaway: the reply is rolled back
        {"content": STORY}]
    engine.send(chat, "Aku menunggu.")
    wait_idle(engine, 60)
    assert S.side_logs(chat, "garbled"), "rollback happened"
    ids = {r["id"] for r in M.search("alergi udang", M.ctx_of(chat))}
    assert keep in ids
    assert not M.search("GHOSTFACT benci hujan", M.ctx_of(chat))
    frozen, _ = M.frozen(M.ctx_of(chat))
    assert "alergi udang" in frozen and "GHOSTFACT" not in frozen


# ---------- 6. knowledge forgets per branch ----------

def test_knowledge_forget_on_one_branch_survives_a_forget_on_another(engine, nb):
    S, K = nb["STORE"], nb["KNOW"]
    chat, _ = _story(nb, engine)
    kid = K.add(chat, S.chat(chat)["head_id"], ["Lotte Braun"], "Raka menyimpan kunci di laci")[0]
    u1, a1, b1 = _tree(S, chat)
    K.forget(kid, chat, message_id=a1)
    K.forget(kid, chat, message_id=b1)
    for head in (a1, b1):
        S.set_head(chat, head)
        assert kid not in [r["id"] for r in K.of(chat, "Lotte Braun")]
    S.set_head(chat, u1)
    assert kid in [r["id"] for r in K.of(chat, "Lotte Braun")]
    S.set_head(chat, a1)
    K.restore(kid, chat)  # undoing it on A leaves B's forget
    assert kid in [r["id"] for r in K.of(chat, "Lotte Braun")]
    S.set_head(chat, b1)
    assert kid not in [r["id"] for r in K.of(chat, "Lotte Braun")]


# ---------- 7. pending notes per chat ----------

def test_new_epoch_in_one_chat_keeps_other_chats_pending_notes(engine, nb):
    S, ST, P = nb["STORE"], nb["STORIES"], nb["PROMPT"]
    ca, _ = _story(nb, engine)
    sid = S.chat(ca)["story_id"]
    cb = engine.new_chat("rp", "B", sid)
    P.system_text(cb)
    ST.pending(sid, None, "Card Lotte · personality: sekarang dingin")
    P.new_epoch(ca)
    assert not any("dingin" in p["text"] for p in ST.pending_list(sid, ca))  # in A's new prompt
    assert any("dingin" in p["text"] for p in ST.pending_list(sid, cb))      # still news for B
    cc = engine.new_chat("rp", "C", sid)  # a chat made later starts from the refreshed card versions
    assert not any("dingin" in p["text"] for p in ST.pending_list(sid, cc))
    P.new_epoch(cb)
    assert not any("dingin" in p["text"] for p in ST.pending_list(sid, cb))
    S.housekeep()  # every chat of the story has it now: the note can go
    P.system_text(cc)
    S.housekeep()
    assert not S.q("SELECT 1 AS x FROM pending_changes WHERE text LIKE '%sekarang dingin%'")


# ---------- 8. timeline ids ----------

def test_timeline_ids_are_never_reused(engine, nb):
    S, W, C = nb["STORE"], nb["WORLD"], nb["CARDS"]
    chat, world = _story(nb, engine)
    e1 = C.timeline_save(world, "2026-12-19 21:30", "Pesta", "x")
    W.add_world_event(chat, S.chat(chat)["head_id"], "2026-12-19 21:30", "Pesta. x", ["player"], True, f"timeline:{e1}")
    C.timeline_delete(e1)
    e2 = C.timeline_save(world, "2026-12-19 21:30", "Gempa", "y")
    assert e2 != e1
    cards = nb["STORIES"].cards_of(S.chat(chat)["story_id"])
    due = W.due_timeline(chat, cards, datetime(2026, 12, 20), S.path_ids(chat))
    assert e2 in [d["id"] for d in due]
    # a database without the high-water mark: the fired keys keep old ids from coming back
    C.timeline_delete(e2)
    W.add_world_event(chat, None, "x", "x", [], True, f"timeline:{e2 + 50}")
    S.x("DELETE FROM meta WHERE key = 'hwm_timeline'")
    assert C.timeline_save(world, "2026-12-19 21:30", "Banjir", "z") > e2 + 50


# ---------- 9. lore vectors follow edits ----------

def test_lore_edit_and_delete_drop_the_old_vector(nb):
    S, C, EMB = nb["STORE"], nb["CARDS"], nb["EMB"]
    w = C.save(None, "world", {"name": "Dunia lore"})
    lid = C.lore_save(w, "Menara", "Menara tua di utara")
    S.x("INSERT OR REPLACE INTO vectors (kind, ref_id, dim, v) VALUES ('lore', ?, 2, x'0000')", (lid,))
    C.lore_save(w, "Menara", "Menara itu runtuh tahun lalu", entry_id=lid)
    assert not S.q("SELECT 1 AS x FROM vectors WHERE kind = 'lore' AND ref_id = ?", (lid,))
    if EMB.np is not None:  # queued again with the new text
        assert "runtuh" in EMB.pending.get(("lore", lid), "")
    S.x("INSERT OR REPLACE INTO vectors (kind, ref_id, dim, v) VALUES ('lore', ?, 2, x'0000')", (lid,))
    C.lore_delete(lid)
    assert not S.q("SELECT 1 AS x FROM vectors WHERE kind = 'lore' AND ref_id = ?", (lid,))
    assert ("lore", lid) not in EMB.pending


# ---------- 10. legacy migration ----------

_LEGACY = """
CREATE TABLE chats (id INTEGER PRIMARY KEY, title TEXT, system TEXT DEFAULT '', created REAL, updated REAL);
CREATE TABLE messages (id INTEGER PRIMARY KEY, chat_id INTEGER, seq INTEGER, role TEXT, content TEXT DEFAULT '',
    reasoning TEXT DEFAULT '', tool_calls TEXT, tool_call_id TEXT, meta TEXT DEFAULT '{}', created REAL);
INSERT INTO chats VALUES (1, 'lama', '', 1, 1);
INSERT INTO messages VALUES (10, 1, 1, 'user', 'halo', '', NULL, NULL, '{}', 1);
INSERT INTO messages VALUES (11, 1, 2, 'assistant', 'hai', '', NULL, NULL, '{}', NULL);
"""


def test_legacy_migration_copies_rows_with_missing_values(nb, tmp_path):
    p = tmp_path / "old.sqlite"
    c = sqlite3.connect(p)
    c.executescript(_LEGACY)
    c.close()
    s = nb["Store"](p)
    assert [r["id"] for r in s.q("SELECT id FROM messages ORDER BY id")] == [10, 11]
    assert s.path_ids(1) == [10, 11] and not [t for t in s._tables() if t.startswith("legacy_")]
    s.conn.close()


def test_legacy_migration_is_all_or_nothing(nb, tmp_path, monkeypatch):
    p = tmp_path / "old.sqlite"
    c = sqlite3.connect(p)
    c.executescript(_LEGACY)
    c.close()
    Store = nb["Store"]
    real = Store._copy_legacy

    def broken(self, have):
        real(self, have)
        raise sqlite3.IntegrityError("bad row")
    monkeypatch.setattr(Store, "_copy_legacy", broken)
    with pytest.raises(sqlite3.IntegrityError):
        Store(p)
    c = sqlite3.connect(p)
    names = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert "seq" in {r[1] for r in c.execute("PRAGMA table_info(messages)")} and "legacy_messages" not in names
    c.close()
    monkeypatch.setattr(Store, "_copy_legacy", real)
    s = Store(p)  # the next start migrates it
    assert s.path_ids(1) == [10, 11]
    s.conn.close()


def test_half_migrated_legacy_database_is_finished(nb, tmp_path):
    """What an older version left after a failed copy: renamed legacy_* tables next to new, empty ones."""
    p = tmp_path / "old.sqlite"
    nb["Store"](p).conn.close()  # the new, empty tables
    c = sqlite3.connect(p)
    c.executescript(_LEGACY.replace("CREATE TABLE chats", "CREATE TABLE legacy_chats")
                    .replace("CREATE TABLE messages", "CREATE TABLE legacy_messages")
                    .replace("INTO chats", "INTO legacy_chats").replace("INTO messages", "INTO legacy_messages")
                    .replace("NULL, NULL, '{}', NULL", "NULL, NULL, '{}', 2"))
    c.close()
    s = nb["Store"](p)
    assert [r["title"] for r in s.chats()] == ["lama"] and s.path_ids(1) == [10, 11]
    assert not [t for t in s._tables() if t.startswith("legacy_")]
    s.conn.close()


# ---------- 11. Load and Restore bring the default schemas back ----------

def test_import_adds_the_default_schemas_again(nb, tmp_path):
    S2 = nb["Store"](tmp_path / "own.sqlite")
    C2 = nb["Cards"](S2)
    assert S2.q("SELECT type FROM card_schemas")
    src = tmp_path / "upload.sqlite"
    S2.backup_to(src)
    c = sqlite3.connect(src)
    c.execute("DELETE FROM card_schemas")
    c.commit()
    c.close()
    S2.import_bytes(src.read_bytes())
    assert {r["type"] for r in S2.q("SELECT type FROM card_schemas")} >= set(nb["DEFAULT_SCHEMAS"])
    assert C2._after_import in S2.import_hooks
    nb["Cards"](S2)  # the cell runs again: one hook, the new object's
    assert len([h for h in S2.import_hooks if type(getattr(h, "__self__", None)).__name__ == "Cards"]) == 1
    S2.conn.close()


# ---------- 13. a copied reply's threads ----------

def test_copied_reply_keeps_its_thread_events_on_the_copied_threads(engine, nb):
    S, TH = nb["STORE"], nb["THREADS"]
    chat, _ = _story(nb, engine)
    u1 = S.add_message(chat, S.chat(chat)["head_id"], "user", "a")
    a1 = S.add_message(chat, u1, "assistant", "a")
    tid = TH.open(chat, a1, "janji", "Bertemu di stasiun jam tujuh")
    TH.close(chat, a1, tid, "selesai", "sudah bertemu")
    copy = S.add_message(chat, u1, "assistant", "a")
    S.clone_effects(a1, copy)
    S.set_head(chat, copy)
    rows = TH.list(chat, include_closed=True)
    assert len(rows) == 1 and rows[0]["id"] != tid and rows[0]["status"] == "selesai"
    assert not TH.list(chat)  # closed in the copy too


# ---------- 14. no orphans ----------

def test_add_message_refuses_a_parent_that_is_gone(engine, nb):
    S = nb["STORE"]
    chat, _ = _story(nb, engine)
    u1 = S.add_message(chat, S.chat(chat)["head_id"], "user", "a")
    a1 = S.add_message(chat, u1, "assistant", "a")
    u2 = S.add_message(chat, a1, "user", "b")
    partial = S.add_message(chat, u2, "assistant", "streaming...", status="partial")
    engine.delete_msg(chat, u2)  # the user deletes the turn while its reply streams
    with pytest.raises(ValueError):
        S.add_message(chat, partial, "tool", "{}", tool_call_id="c1")
    assert S.path_ids(chat)[-1] == a1


# ---------- 15. safety nets ----------

def test_frozen_prompt_keeps_to_its_share_of_the_context(engine, nb, fake):
    S, P, C, L = nb["STORE"], nb["PROMPT"], nb["CARDS"], nb["LLM_CLIENT"]
    chat, world = _story(nb, engine)
    for i in range(30):
        C.lore_save(world, f"Hukum {i}", "Aturan kota yang panjang sekali. " * 40, f"hukum{i}", "aturan", core=True)
    S.x("UPDATE chats SET system = ? WHERE id = ?", ("Tulis dengan gaya lama. " * 300, chat))
    fake["max_len"] = 20_000
    L._ctx_cache = {}
    try:
        text = P.new_epoch(chat)
    finally:
        fake["max_len"] = 200_000
        L._ctx_cache = {}
    budget = int(20_000 * P.FROZEN_SHARE * 3)
    assert len(text) <= budget + 200 and "# Additional instructions" in text
    found = P.conflicts(P.ctx(chat))
    assert any(w == "frozen system prompt" and "core lore" in t for w, t in found)
    P.new_epoch(chat)  # a context that fits: nothing cut, no warning
    assert "Hukum 29" in P.system_text(chat)
    assert not any(w == "frozen system prompt" for w, _ in P.conflicts(P.ctx(chat)))


def test_housekeeping_trims_logs_caches_and_old_prompts(nb, tmp_path):
    S = nb["Store"](tmp_path / "hk.sqlite")
    S.SIDE_LOG_KEEP, S.SIDE_LOG_KEEP_KIND, S.CACHE_KEEP = 10, 2, 5
    for i in range(3):  # an old, rare kind keeps its newest few under a flood of another kind
        S.side_log("rare", {"i": i})
    for i in range(30):
        S.side_log("chatty", {"i": i})
    for i in range(12):
        S.meta_set(f"wo:{i}", "x")
        S.meta_set(f"mn:{i}", "x")
    S.meta_set("embed_model", "0.6B")
    cid = S.new_chat("hk")
    S.x("UPDATE chats SET epoch = 3 WHERE id = ?", (cid,))
    for e in (1, 2, 3):
        S.x("INSERT INTO snapshots (chat_id, epoch, text, created) VALUES (?, ?, 'x', 0)", (cid, e))
    S.x("INSERT INTO snapshots (chat_id, epoch, text, created) VALUES (999999, 0, 'x', 0)")
    S.x("INSERT INTO memory_log (memory_id, action, after, created) VALUES (424242, 'save', 'x', 0)")
    S.housekeep()
    kinds = [r["kind"] for r in S.q("SELECT kind FROM side_log ORDER BY id")]
    assert len(kinds) == 12 and kinds.count("rare") == 2 and S.side_logs(kind="chatty", limit=1)[0]["data"] == {"i": 29}
    assert [r["data"]["i"] for r in S.side_logs(kind="rare")] == [2, 1]
    assert [r["key"] for r in S.q("SELECT key FROM meta WHERE key LIKE 'wo:%' ORDER BY rowid")] == [f"wo:{i}" for i in range(7, 12)]
    assert len(S.q("SELECT key FROM meta WHERE key LIKE 'mn:%'")) == 5 and S.meta_get("embed_model") == "0.6B"
    assert [(r["chat_id"], r["epoch"]) for r in S.q("SELECT chat_id, epoch FROM snapshots")] == [(cid, 3)]
    assert S.q("SELECT 1 AS x FROM memory_log WHERE memory_id = 424242")
    S.conn.close()


def test_load_keeps_the_last_three_replaced_files(nb, tmp_path):
    S = nb["Store"](tmp_path / "live.sqlite")
    data = S.export_bytes()
    for i in range(5):
        S.meta_set("n", i)
        S.import_bytes(data)
    names = sorted(p.name for p in tmp_path.iterdir() if ".before-import" in p.name)
    assert names == ["live.sqlite.before-import", "live.sqlite.before-import.1", "live.sqlite.before-import.2"]
    S.conn.close()
