import bisect as _bisect

_SCHEMA_V1 = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS stories (
    id INTEGER PRIMARY KEY, title TEXT NOT NULL, data TEXT NOT NULL DEFAULT '{}',
    created REAL NOT NULL, updated REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS story_cards (
    story_id INTEGER NOT NULL, card_id INTEGER NOT NULL, role TEXT NOT NULL, version INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (story_id, card_id, role)
);
CREATE TABLE IF NOT EXISTS chats (
    id INTEGER PRIMARY KEY, story_id INTEGER, title TEXT NOT NULL, kind TEXT NOT NULL DEFAULT 'chat',
    system TEXT NOT NULL DEFAULT '', settings TEXT NOT NULL DEFAULT '{}', head_id INTEGER,
    strip_node INTEGER NOT NULL DEFAULT 0, epoch INTEGER NOT NULL DEFAULT 0,
    created REAL NOT NULL, updated REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY, chat_id INTEGER NOT NULL, parent_id INTEGER, role TEXT NOT NULL,
    content TEXT NOT NULL DEFAULT '', reasoning TEXT NOT NULL DEFAULT '', tool_calls TEXT, tool_call_id TEXT,
    ooc INTEGER NOT NULL DEFAULT 0, pinned INTEGER NOT NULL DEFAULT 0, status TEXT NOT NULL DEFAULT 'final',
    meta TEXT NOT NULL DEFAULT '{}', created REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS messages_chat ON messages (chat_id, parent_id);
CREATE VIRTUAL TABLE IF NOT EXISTS messages_fts USING fts5(content, reasoning, content='messages', content_rowid='id');
CREATE TRIGGER IF NOT EXISTS messages_ai AFTER INSERT ON messages BEGIN
    INSERT INTO messages_fts(rowid, content, reasoning) VALUES (new.id, new.content, new.reasoning);
END;
CREATE TRIGGER IF NOT EXISTS messages_ad AFTER DELETE ON messages BEGIN
    INSERT INTO messages_fts(messages_fts, rowid, content, reasoning) VALUES ('delete', old.id, old.content, old.reasoning);
END;
CREATE TRIGGER IF NOT EXISTS messages_au AFTER UPDATE OF content, reasoning ON messages BEGIN
    INSERT INTO messages_fts(messages_fts, rowid, content, reasoning) VALUES ('delete', old.id, old.content, old.reasoning);
    INSERT INTO messages_fts(rowid, content, reasoning) VALUES (new.id, new.content, new.reasoning);
END;
CREATE TABLE IF NOT EXISTS attachments (
    id INTEGER PRIMARY KEY, message_id INTEGER NOT NULL, kind TEXT NOT NULL,
    mime TEXT NOT NULL, name TEXT NOT NULL, data BLOB NOT NULL
);
CREATE INDEX IF NOT EXISTS attachments_msg ON attachments (message_id);
CREATE TABLE IF NOT EXISTS summaries (
    id INTEGER PRIMARY KEY, chat_id INTEGER NOT NULL, node_id INTEGER NOT NULL, from_id INTEGER NOT NULL DEFAULT 0,
    level TEXT NOT NULL DEFAULT 'chunk', text TEXT NOT NULL, core TEXT NOT NULL DEFAULT '', created REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS snapshots (
    chat_id INTEGER NOT NULL, epoch INTEGER NOT NULL, text TEXT NOT NULL, created REAL NOT NULL,
    PRIMARY KEY (chat_id, epoch)
);
CREATE TABLE IF NOT EXISTS pending_changes (
    id INTEGER PRIMARY KEY, story_id INTEGER, chat_id INTEGER, text TEXT NOT NULL, created REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS chapters (
    id INTEGER PRIMARY KEY, chat_id INTEGER NOT NULL, message_id INTEGER NOT NULL, title TEXT NOT NULL, created REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS card_schemas (type TEXT PRIMARY KEY, version INTEGER NOT NULL, json TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS cards (
    id INTEGER PRIMARY KEY, type TEXT NOT NULL, name TEXT NOT NULL, data TEXT NOT NULL DEFAULT '{}', avatar BLOB,
    version INTEGER NOT NULL DEFAULT 1, created REAL NOT NULL, updated REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS card_versions (
    card_id INTEGER NOT NULL, version INTEGER NOT NULL, data TEXT NOT NULL, created REAL NOT NULL,
    PRIMARY KEY (card_id, version)
);
CREATE TABLE IF NOT EXISTS lore_entries (
    id INTEGER PRIMARY KEY, card_id INTEGER NOT NULL, kind TEXT NOT NULL DEFAULT 'istilah', title TEXT NOT NULL,
    keys TEXT NOT NULL DEFAULT '', text TEXT NOT NULL DEFAULT '', core INTEGER NOT NULL DEFAULT 0, updated REAL NOT NULL
);
CREATE VIRTUAL TABLE IF NOT EXISTS lore_fts USING fts5(title, keys, text, content='lore_entries', content_rowid='id');
CREATE TRIGGER IF NOT EXISTS lore_ai AFTER INSERT ON lore_entries BEGIN
    INSERT INTO lore_fts(rowid, title, keys, text) VALUES (new.id, new.title, new.keys, new.text);
END;
CREATE TRIGGER IF NOT EXISTS lore_ad AFTER DELETE ON lore_entries BEGIN
    INSERT INTO lore_fts(lore_fts, rowid, title, keys, text) VALUES ('delete', old.id, old.title, old.keys, old.text);
END;
CREATE TRIGGER IF NOT EXISTS lore_au AFTER UPDATE ON lore_entries BEGIN
    INSERT INTO lore_fts(lore_fts, rowid, title, keys, text) VALUES ('delete', old.id, old.title, old.keys, old.text);
    INSERT INTO lore_fts(rowid, title, keys, text) VALUES (new.id, new.title, new.keys, new.text);
END;
CREATE TABLE IF NOT EXISTS facts (
    id INTEGER PRIMARY KEY, world_card_id INTEGER, claim TEXT NOT NULL, source_url TEXT NOT NULL DEFAULT '',
    source_title TEXT NOT NULL DEFAULT '', checked REAL NOT NULL, confidence REAL NOT NULL DEFAULT 0.7,
    status TEXT NOT NULL DEFAULT 'terverifikasi', tags TEXT NOT NULL DEFAULT ''
);
CREATE VIRTUAL TABLE IF NOT EXISTS facts_fts USING fts5(claim, tags, content='facts', content_rowid='id');
CREATE TRIGGER IF NOT EXISTS facts_ai AFTER INSERT ON facts BEGIN
    INSERT INTO facts_fts(rowid, claim, tags) VALUES (new.id, new.claim, new.tags);
END;
CREATE TRIGGER IF NOT EXISTS facts_ad AFTER DELETE ON facts BEGIN
    INSERT INTO facts_fts(facts_fts, rowid, claim, tags) VALUES ('delete', old.id, old.claim, old.tags);
END;
CREATE TRIGGER IF NOT EXISTS facts_au AFTER UPDATE ON facts BEGIN
    INSERT INTO facts_fts(facts_fts, rowid, claim, tags) VALUES ('delete', old.id, old.claim, old.tags);
    INSERT INTO facts_fts(rowid, claim, tags) VALUES (new.id, new.claim, new.tags);
END;
CREATE TABLE IF NOT EXISTS timeline (
    id INTEGER PRIMARY KEY, card_id INTEGER NOT NULL, at TEXT NOT NULL, title TEXT NOT NULL, text TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS status_events (
    id INTEGER PRIMARY KEY, chat_id INTEGER NOT NULL, message_id INTEGER, subject TEXT NOT NULL, field TEXT NOT NULL,
    op TEXT NOT NULL DEFAULT 'add', value TEXT NOT NULL, reason TEXT NOT NULL DEFAULT '', created REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS status_events_chat ON status_events (chat_id);
CREATE TABLE IF NOT EXISTS world_events (
    id INTEGER PRIMARY KEY, chat_id INTEGER NOT NULL, message_id INTEGER, world_time TEXT NOT NULL, text TEXT NOT NULL,
    kind TEXT NOT NULL DEFAULT 'kejadian', known_to TEXT NOT NULL DEFAULT '[]', public INTEGER NOT NULL DEFAULT 0,
    shown INTEGER NOT NULL DEFAULT 0, created REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS world_events_chat ON world_events (chat_id);
CREATE TABLE IF NOT EXISTS dice_log (
    id INTEGER PRIMARY KEY, chat_id INTEGER NOT NULL, message_id INTEGER, event TEXT NOT NULL, odds REAL NOT NULL,
    roll REAL NOT NULL, success INTEGER NOT NULL, created REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS memories (
    id INTEGER PRIMARY KEY AUTOINCREMENT, scope TEXT NOT NULL DEFAULT 'story', card_id INTEGER, story_id INTEGER, chat_id INTEGER,
    kind TEXT NOT NULL DEFAULT 'fact', text TEXT NOT NULL, created REAL NOT NULL, updated REAL NOT NULL
);
CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts USING fts5(text, content='memories', content_rowid='id');
CREATE TRIGGER IF NOT EXISTS memories_ai AFTER INSERT ON memories BEGIN
    INSERT INTO memories_fts(rowid, text) VALUES (new.id, new.text);
END;
CREATE TRIGGER IF NOT EXISTS memories_ad AFTER DELETE ON memories BEGIN
    INSERT INTO memories_fts(memories_fts, rowid, text) VALUES ('delete', old.id, old.text);
END;
CREATE TRIGGER IF NOT EXISTS memories_au AFTER UPDATE OF text ON memories BEGIN
    INSERT INTO memories_fts(memories_fts, rowid, text) VALUES ('delete', old.id, old.text);
    INSERT INTO memories_fts(rowid, text) VALUES (new.id, new.text);
END;
CREATE TABLE IF NOT EXISTS memory_log (
    id INTEGER PRIMARY KEY, memory_id INTEGER, action TEXT NOT NULL, before TEXT, after TEXT,
    chat_id INTEGER, created REAL NOT NULL, undone INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS vectors (kind TEXT NOT NULL, ref_id INTEGER NOT NULL, dim INTEGER NOT NULL, v BLOB NOT NULL,
    PRIMARY KEY (kind, ref_id));
CREATE TABLE IF NOT EXISTS side_log (
    id INTEGER PRIMARY KEY, kind TEXT NOT NULL, chat_id INTEGER, message_id INTEGER, data TEXT NOT NULL, created REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS side_log_chat ON side_log (chat_id, kind);
CREATE TABLE IF NOT EXISTS vocab (
    id INTEGER PRIMARY KEY, term TEXT NOT NULL, lang TEXT NOT NULL DEFAULT '', translation TEXT NOT NULL DEFAULT '',
    note TEXT NOT NULL DEFAULT '', example TEXT NOT NULL DEFAULT '', due REAL NOT NULL, interval REAL NOT NULL DEFAULT 0,
    ease REAL NOT NULL DEFAULT 2.5, reps INTEGER NOT NULL DEFAULT 0, created REAL NOT NULL,
    kind TEXT NOT NULL DEFAULT 'word', rarity TEXT NOT NULL DEFAULT ''
);
"""

SCHEMA_VERSION = 2

# Columns added after v1. ALTER TABLE ADD COLUMN for databases made before them.
_COLUMNS_V2 = [
    ("memories", "message_id", "INTEGER"),      # message that made it (NULL: made outside a chat, visible everywhere)
    ("memories", "forgotten_at", "INTEGER"),    # message that forgot it (hidden only where that message is on the path)
    ("memories", "importance", "REAL NOT NULL DEFAULT 0.5"),
    ("memory_log", "message_id", "INTEGER"),
    ("lore_entries", "known_to", "TEXT NOT NULL DEFAULT ''"),  # empty: common knowledge; else who knows this lore
    ("pending_changes", "message_id", "INTEGER"),  # a change made by a turn waits only on that turn's branch
    ("vocab", "kind", "TEXT NOT NULL DEFAULT 'word'"),  # word | sentence | mistake (older cards are words)
    ("vocab", "rarity", "TEXT NOT NULL DEFAULT ''"),  # word cards: common | uncommon | rare | epic ('' = not known yet)
]
# Columns added to tables of _SCHEMA_V2 (added after that schema ran).
_COLUMNS_V3 = [
    ("knowledge", "hidden_at", "TEXT NOT NULL DEFAULT ''"),  # messages (comma list) after which the user deleted it
    ("snapshots", "head_id", "INTEGER"),          # the head the frozen prompt was built on (NULL: built before this was kept)
    ("snapshots", "trimmed", "TEXT NOT NULL DEFAULT ''"),  # JSON: what the size budget left out of that prompt
    ("snapshots", "pending_seen", "INTEGER NOT NULL DEFAULT 0"),  # story-wide pending notes up to this id are in it
    ("facts", "message_id", "INTEGER"),           # turn that saved it (NULL: saved outside a turn, always counts)
    ("relations_log", "kind", "TEXT NOT NULL DEFAULT ''"),  # what a is to b from this change on ('' = unchanged)
]
_SCHEMA_V2 = """
CREATE TABLE IF NOT EXISTS canon_log (
    id INTEGER PRIMARY KEY, story_id INTEGER NOT NULL, chat_id INTEGER, message_id INTEGER, section TEXT NOT NULL,
    text TEXT NOT NULL DEFAULT '', created REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS canon_log_story ON canon_log (story_id);
CREATE TABLE IF NOT EXISTS threads (
    id INTEGER PRIMARY KEY, story_id INTEGER, chat_id INTEGER NOT NULL, message_id INTEGER, kind TEXT NOT NULL DEFAULT 'misteri',
    title TEXT NOT NULL, text TEXT NOT NULL DEFAULT '', who TEXT NOT NULL DEFAULT '', due TEXT NOT NULL DEFAULT '',
    opened_at TEXT NOT NULL DEFAULT '', created REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS threads_chat ON threads (chat_id);
CREATE TABLE IF NOT EXISTS thread_events (
    id INTEGER PRIMARY KEY, thread_id INTEGER NOT NULL, chat_id INTEGER, message_id INTEGER, status TEXT NOT NULL,
    note TEXT NOT NULL DEFAULT '', created REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS thread_events_thread ON thread_events (thread_id);
CREATE TABLE IF NOT EXISTS relations_log (
    id INTEGER PRIMARY KEY, chat_id INTEGER NOT NULL, message_id INTEGER, a TEXT NOT NULL, b TEXT NOT NULL,
    delta REAL NOT NULL, reason TEXT NOT NULL DEFAULT '', world_time TEXT NOT NULL DEFAULT '', created REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS relations_chat ON relations_log (chat_id);
CREATE TABLE IF NOT EXISTS card_proposals (
    id INTEGER PRIMARY KEY, chat_id INTEGER, card_id INTEGER NOT NULL, field TEXT NOT NULL, value TEXT NOT NULL,
    reason TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'menunggu', created REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS knowledge (
    id INTEGER PRIMARY KEY, chat_id INTEGER NOT NULL, message_id INTEGER, holder TEXT NOT NULL, text TEXT NOT NULL,
    kind TEXT NOT NULL DEFAULT 'fakta', source TEXT NOT NULL DEFAULT 'lihat sendiri', source_who TEXT NOT NULL DEFAULT '',
    truth TEXT NOT NULL DEFAULT 'benar', importance REAL NOT NULL DEFAULT 0.5, world_time TEXT NOT NULL DEFAULT '',
    forgotten_at INTEGER, created REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS knowledge_chat ON knowledge (chat_id, holder);
CREATE VIRTUAL TABLE IF NOT EXISTS knowledge_fts USING fts5(text, content='knowledge', content_rowid='id');
CREATE TRIGGER IF NOT EXISTS knowledge_ai AFTER INSERT ON knowledge BEGIN
    INSERT INTO knowledge_fts(rowid, text) VALUES (new.id, new.text);
END;
CREATE TRIGGER IF NOT EXISTS knowledge_ad AFTER DELETE ON knowledge BEGIN
    INSERT INTO knowledge_fts(knowledge_fts, rowid, text) VALUES ('delete', old.id, old.text);
END;
CREATE TRIGGER IF NOT EXISTS knowledge_au AFTER UPDATE OF text ON knowledge BEGIN
    INSERT INTO knowledge_fts(knowledge_fts, rowid, text) VALUES ('delete', old.id, old.text);
    INSERT INTO knowledge_fts(rowid, text) VALUES (new.id, new.text);
END;
CREATE TABLE IF NOT EXISTS trace (
    id INTEGER PRIMARY KEY, rid TEXT NOT NULL, at REAL NOT NULL, chat_id INTEGER, mid INTEGER, turn TEXT, run TEXT,
    kind TEXT NOT NULL DEFAULT 'other', lane INTEGER, ms INTEGER, ttft_ms INTEGER, prompt_tokens INTEGER,
    output_tokens INTEGER, finish TEXT, attempt INTEGER NOT NULL DEFAULT 1, gates TEXT NOT NULL DEFAULT '[]',
    reasons TEXT NOT NULL DEFAULT '[]', checked TEXT NOT NULL DEFAULT '[]', ok INTEGER, fallback INTEGER NOT NULL DEFAULT 0,
    error TEXT NOT NULL DEFAULT '', extra TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS trace_rid ON trace (rid);
CREATE INDEX IF NOT EXISTS trace_mid ON trace (mid);
CREATE INDEX IF NOT EXISTS trace_turn ON trace (turn);
CREATE TABLE IF NOT EXISTS signals (
    id INTEGER PRIMARY KEY, at REAL NOT NULL, chat_id INTEGER, lang TEXT NOT NULL DEFAULT '', kind TEXT NOT NULL,
    item TEXT NOT NULL DEFAULT '', value REAL NOT NULL DEFAULT 1
);
CREATE INDEX IF NOT EXISTS signals_kind_item ON signals (kind, item);
CREATE INDEX IF NOT EXISTS signals_item ON signals (item);
CREATE TABLE IF NOT EXISTS profile (
    item TEXT PRIMARY KEY, lang TEXT NOT NULL DEFAULT '', h REAL NOT NULL DEFAULT 1, last REAL NOT NULL DEFAULT 0,
    right INTEGER NOT NULL DEFAULT 0, wrong INTEGER NOT NULL DEFAULT 0, seen INTEGER NOT NULL DEFAULT 0,
    hist TEXT NOT NULL DEFAULT '', hover REAL NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS profile_lang ON profile (lang);
CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY, chat_id INTEGER NOT NULL, message_id INTEGER, agent TEXT NOT NULL, kind TEXT NOT NULL,
    severity TEXT NOT NULL DEFAULT 'mid', who TEXT NOT NULL DEFAULT '', text TEXT NOT NULL,
    evidence TEXT NOT NULL DEFAULT '', fix TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'open',
    ttl INTEGER NOT NULL DEFAULT 3, created REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS notes_chat ON notes (chat_id);
CREATE INDEX IF NOT EXISTS notes_message ON notes (message_id);
CREATE TABLE IF NOT EXISTS memory_hits (
    id INTEGER PRIMARY KEY, memory_id INTEGER NOT NULL, chat_id INTEGER, message_id INTEGER NOT NULL, created REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS memory_hits_memory ON memory_hits (memory_id);
CREATE INDEX IF NOT EXISTS memory_hits_message ON memory_hits (message_id);
"""


_LEGACY_TABLES = ("chats", "messages", "summaries", "memories")


class _PathSet(set):
    """A chat's visible message ids that also know their order on the path (pos: id -> index from the root)."""

    __slots__ = ("pos",)


class Store:
    """One SQLite file: chats (message trees), cards, lore, facts, world state, memories, vectors, vocabulary."""

    # Housekeeping limits (see housekeep): side task logs, translation/learning caches in meta, Load backups.
    SIDE_LOG_KEEP = 5000        # newest side_log rows kept overall ...
    SIDE_LOG_KEEP_KIND = 200    # ... and at least this many of every kind, so a chatty kind never wipes a rare one
    CACHE_PREFIXES = ("wo:", "mn:", "sw:")  # word order, mnemonics, sentence work: cheap to make again
    CACHE_KEEP = 3000           # newest keys kept per prefix
    BEFORE_IMPORT_KEEP = 3      # .before-import, .before-import.1, .before-import.2

    def __init__(self, path):
        self.file = Path(path)
        self.lock = threading.RLock()
        self.rev = 0
        self.listeners = []
        # import_guards raise when the database must not be replaced now (a reply is being written);
        # import_hooks(ok) run after every attempt (on success, caches holding ids of the old database are reset).
        self.import_guards = []
        self.import_hooks = []
        self._open()

    # ---------- connection ----------

    def _open(self):
        self.conn = sqlite3.connect(self.file, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA foreign_keys=OFF")
        # caches of the previous file (a Load replaces it)
        self._vis_cache = None
        self._live_cache = (None, {})
        self._made = {}
        self._migrate()
        try:
            self.housekeep()
        except sqlite3.Error:
            pass  # trimming old rows must never keep the database from opening

    def _columns(self, table):
        return {r[1] for r in self.conn.execute(f"PRAGMA table_info({table})")}

    def _script(self, sql):
        """Run a schema script one statement at a time (executescript would commit an open transaction)."""
        buf = ""
        for line in sql.splitlines(keepends=True):
            buf += line
            if sqlite3.complete_statement(buf):
                self.conn.execute(buf)
                buf = ""

    def _migrate(self):
        version = self.conn.execute("PRAGMA user_version").fetchone()[0]
        if version > SCHEMA_VERSION:
            raise ValueError(f"Database dibuat versi notebook yang lebih baru (skema {version}).")
        tables = self._tables()
        if ("messages" in tables and "seq" in self._columns("messages")) or any(f"legacy_{t}" in tables for t in _LEGACY_TABLES):
            self._migrate_legacy()
        # Every statement is IF NOT EXISTS, so this also adds tables introduced after a database was created.
        self.conn.executescript(_SCHEMA_V1)
        for table, col, decl in _COLUMNS_V2:
            if col not in self._columns(table):
                self.conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {decl}")
        self.conn.executescript(_SCHEMA_V2)
        for table, col, decl in _COLUMNS_V3:
            if col not in self._columns(table):
                self.conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {decl}")
        self.conn.commit()
        self._memory_ids_never_reused()
        self.conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        self.conn.commit()

    def _memory_ids_never_reused(self):
        """A memory id must never come back: memory_log rows of a deleted memory would replay onto the new memory that
        got its id, and recall would show the deleted text. Databases made before memories used AUTOINCREMENT are
        rebuilt once (same rows, same ids), counting on past every id the log has seen; log rows older than the memory
        that now holds their id belonged to an earlier memory and are dropped."""
        c = self.conn
        sql = c.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'memories'").fetchone()[0]
        if "AUTOINCREMENT" in sql.upper():
            return
        new_sql = re.sub(r'^\s*CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?"?memories"?', "CREATE TABLE memories_new", sql,
                         flags=re.I)
        new_sql = re.sub(r"\bid\s+INTEGER\s+PRIMARY\s+KEY\b", "id INTEGER PRIMARY KEY AUTOINCREMENT", new_sql, count=1, flags=re.I)
        cols = ", ".join(r[1] for r in c.execute("PRAGMA table_info(memories)"))
        c.execute("BEGIN")
        try:
            c.execute("DELETE FROM memory_log WHERE action IN ('save', 'update', 'hide') AND "
                      "created < (SELECT m.created FROM memories m WHERE m.id = memory_log.memory_id)")
            c.execute(new_sql)
            c.execute(f"INSERT INTO memories_new ({cols}) SELECT {cols} FROM memories")
            c.execute("DROP TABLE memories")  # its triggers go with it; memories_fts keeps the same rowids
            c.execute("ALTER TABLE memories_new RENAME TO memories")
            self._script(_SCHEMA_V1)  # the triggers again
            top = max(c.execute("SELECT COALESCE(MAX(id), 0) FROM memories").fetchone()[0],
                      c.execute("SELECT COALESCE(MAX(memory_id), 0) FROM memory_log").fetchone()[0])
            c.execute("DELETE FROM sqlite_sequence WHERE name = 'memories'")
            c.execute("INSERT INTO sqlite_sequence (name, seq) VALUES ('memories', ?)", (top,))
            c.commit()
        except BaseException:
            c.rollback()
            raise

    def _tables(self):
        return {r[0] for r in self.conn.execute("SELECT name FROM sqlite_master WHERE type IN ('table', 'view')")}

    def _migrate_legacy(self):
        """Database from the old notebook (linear messages with seq) -> message trees. One transaction: when a row
        cannot be copied, the old tables stay exactly as they were (and the error shows). A database an older version
        of this code left half-way (legacy_* tables next to new, empty ones) is finished here."""
        c = self.conn
        c.execute("BEGIN")
        try:
            old = self._tables()
            if "messages" in old and "seq" in self._columns("messages"):
                for t in ("messages_fts", "memories_fts"):
                    if t in old:
                        c.execute(f"DROP TABLE {t}")
                for trg in ("messages_ai", "messages_ad", "memories_ai", "memories_ad"):
                    c.execute(f"DROP TRIGGER IF EXISTS {trg}")
                for t in _LEGACY_TABLES:
                    if t in old:
                        c.execute(f"ALTER TABLE {t} RENAME TO legacy_{t}")
            have = {t for t in _LEGACY_TABLES if f"legacy_{t}" in self._tables()}
            self._script(_SCHEMA_V1)
            self._copy_legacy(have)
            for t in have:
                c.execute(f"DROP TABLE legacy_{t}")
            c.execute("DROP TABLE IF EXISTS chat_memory_snapshot")
            c.commit()
        except BaseException:
            c.rollback()
            raise

    def _copy_legacy(self, have):
        """Rows of the legacy_* tables into the new ones. Values the new schema requires get a fallback (an old row
        without a time or a title must not stop the whole migration)."""
        c = self.conn
        get = lambda row, k, d=None: row[k] if k in row.keys() and row[k] is not None else d
        now = time.time()
        seq_to_id = {}
        if "chats" in have:
            for ch in c.execute("SELECT * FROM legacy_chats ORDER BY id").fetchall():
                made = get(ch, "created", get(ch, "updated", now))
                c.execute("INSERT OR IGNORE INTO chats (id, title, system, kind, settings, created, updated) "
                          "VALUES (?, ?, ?, 'chat', '{}', ?, ?)",
                          (ch["id"], str(get(ch, "title", "") or "Chat"), get(ch, "system", ""), made, get(ch, "updated", made)))
        prev, last = {}, {}
        if "messages" in have:
            for m in c.execute("SELECT * FROM legacy_messages ORDER BY chat_id, seq").fetchall():
                parent = prev.get(m["chat_id"])
                made = get(m, "created", last.get(m["chat_id"], now))
                c.execute("INSERT OR IGNORE INTO messages (id, chat_id, parent_id, role, content, reasoning, tool_calls, "
                          "tool_call_id, meta, created) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                          (m["id"], m["chat_id"], parent, get(m, "role", "user"), get(m, "content", ""), get(m, "reasoning", ""),
                           get(m, "tool_calls"), get(m, "tool_call_id"), get(m, "meta", "{}"), made))
                prev[m["chat_id"]] = m["id"]
                last[m["chat_id"]] = made
                seq_to_id[(m["chat_id"], m["seq"])] = m["id"]
        for chat_id, head in prev.items():
            c.execute("UPDATE chats SET head_id = ? WHERE id = ?", (head, chat_id))
        if "chats" in have and "strip_upto" in {r[1] for r in c.execute("PRAGMA table_info(legacy_chats)")}:
            for ch in c.execute("SELECT id, strip_upto FROM legacy_chats").fetchall():
                node = seq_to_id.get((ch["id"], ch["strip_upto"]), 0)
                c.execute("UPDATE chats SET strip_node = ? WHERE id = ?", (node, ch["id"]))
        if "summaries" in have:
            for s in c.execute("SELECT * FROM legacy_summaries").fetchall():
                node = seq_to_id.get((s["chat_id"], get(s, "upto_seq")))
                if node:
                    c.execute("INSERT INTO summaries (chat_id, node_id, level, text, created) VALUES (?, ?, 'chunk', ?, ?)",
                              (s["chat_id"], node, get(s, "text", ""), get(s, "created", now)))
        if "memories" in have:
            for m in c.execute("SELECT * FROM legacy_memories").fetchall():
                text = get(m, "text", "")
                if not str(text).strip():
                    continue
                kind = "summary_core" if str(text).startswith("[Ringkasan chat") else "fact"
                made = get(m, "created", now)
                c.execute("INSERT INTO memories (scope, kind, text, created, updated) VALUES ('user', ?, ?, ?, ?)",
                          (kind, text, made, made))

    # ---------- housekeeping ----------

    def housekeep(self):
        """Keep the file from growing without end: old side task logs, translation and learning caches in meta (oldest
        first), frozen prompts of past epochs and of deleted chats, pending notes no chat can still see. Runs at startup
        and after a Load. memory_log is never trimmed: replaying a memory on a branch needs all of it."""
        with self.lock:
            c = self.conn
            c.execute("DELETE FROM side_log WHERE id IN (SELECT id FROM (SELECT id, "
                      "ROW_NUMBER() OVER (ORDER BY id DESC) AS n, ROW_NUMBER() OVER (PARTITION BY kind ORDER BY id DESC) AS k "
                      "FROM side_log) WHERE n > ? AND k > ?)", (self.SIDE_LOG_KEEP, self.SIDE_LOG_KEEP_KIND))
            for p in self.CACHE_PREFIXES:
                # rowid follows the first write of a key (an update keeps it): the oldest go first
                c.execute("DELETE FROM meta WHERE substr(key, 1, ?) = ? AND rowid NOT IN (SELECT rowid FROM meta WHERE "
                          "substr(key, 1, ?) = ? ORDER BY rowid DESC LIMIT ?)", (len(p), p, len(p), p, self.CACHE_KEEP))
            # only the current epoch's frozen prompt is ever read
            c.execute("DELETE FROM snapshots WHERE NOT EXISTS (SELECT 1 FROM chats WHERE chats.id = snapshots.chat_id "
                      "AND chats.epoch = snapshots.epoch)")
            c.execute("DELETE FROM pending_changes WHERE story_id IS NULL AND chat_id IS NOT NULL "
                      "AND chat_id NOT IN (SELECT id FROM chats)")
            c.execute("DELETE FROM pending_changes WHERE story_id IS NOT NULL AND story_id NOT IN (SELECT id FROM stories)")
            # A story-wide note leaves once every chat of the story has it in its frozen prompt and a new chat's first
            # prompt would have it too (story data pending_baked: the newest note the pinned card versions contain).
            for st in c.execute("SELECT id, data FROM stories WHERE id IN (SELECT story_id FROM pending_changes)").fetchall():
                try:
                    mark = int(json.loads(st["data"] or "{}").get("pending_baked") or 0)
                except (ValueError, TypeError, AttributeError):
                    mark = 0
                for (seen,) in c.execute("SELECT s.pending_seen FROM snapshots s JOIN chats ch ON ch.id = s.chat_id "
                                         "AND ch.epoch = s.epoch WHERE ch.story_id = ?", (st["id"],)).fetchall():
                    mark = min(mark, seen or 0)
                if mark:
                    c.execute("DELETE FROM pending_changes WHERE story_id = ? AND id <= ?", (st["id"], mark))
            c.commit()

    # ---------- primitives ----------

    def q(self, sql, args=()):
        with self.lock:
            return [dict(r) for r in self.conn.execute(sql, args).fetchall()]

    def one(self, sql, args=()):
        with self.lock:
            r = self.conn.execute(sql, args).fetchone()
            return dict(r) if r else None

    def x(self, sql, args=()):
        with self.lock:
            cur = self.conn.execute(sql, args)
            self.conn.commit()
            self._changed()
            return cur.lastrowid

    def many(self, sql, rows):
        with self.lock:
            self.conn.executemany(sql, rows)
            self.conn.commit()
            self._changed()

    def _changed(self):
        self.rev += 1
        for fn in list(self.listeners):
            try:
                fn(self.rev)
            except Exception:
                pass

    def meta_get(self, key, default=None):
        r = self.one("SELECT value FROM meta WHERE key = ?", (key,))
        return json.loads(r["value"]) if r else default

    def meta_set(self, key, value):
        if self.meta_get(key) == value:
            return  # unchanged: do not mark the database dirty (that would trigger a backup)
        self.x("INSERT INTO meta (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
               (key, json.dumps(value)))

    def side_log(self, kind, data, chat_id=None, message_id=None):
        """Keep the output of side tasks (drafts, explanations, transcripts, server logs) so nothing is lost."""
        text = json.dumps(data, ensure_ascii=False, default=str)
        if len(text) > 400_000:  # cut, but keep it valid JSON
            text = json.dumps({"truncated": True, "text": text[:400_000]}, ensure_ascii=False)
        return self.x("INSERT INTO side_log (kind, chat_id, message_id, data, created) VALUES (?, ?, ?, ?, ?)",
                      (kind, chat_id, message_id, text, time.time()))

    def side_logs(self, chat_id=None, kind=None, limit=50):
        sql, args = "SELECT * FROM side_log WHERE 1 = 1", []
        if chat_id:
            sql += " AND chat_id = ?"
            args.append(chat_id)
        if kind:
            sql += " AND kind = ?"
            args.append(kind)
        rows = self.q(sql + " ORDER BY id DESC LIMIT ?", args + [limit])
        for r in rows:
            try:
                r["data"] = json.loads(r["data"])
            except ValueError:
                r["data"] = {"truncated": True, "text": r["data"]}
        return rows

    # ---------- export / import ----------

    def export_bytes(self):
        with self.lock:
            self.conn.commit()
            return self.conn.serialize()

    def backup_to(self, path):
        """Consistent copy of the live database (SQLite backup API)."""
        with self.lock:
            dst = sqlite3.connect(path)
            try:
                self.conn.backup(dst)
            finally:
                dst.close()

    def import_bytes(self, data):
        """Replace the database with an uploaded one (old or new format). The upload is written to a separate file,
        checked and migrated there first; the live database is replaced only when all of that worked, and the
        previous file stays next to it as .before-import. (A file saved from a WAL database cannot be loaded with
        sqlite3.deserialize, which is why this goes through a file.)"""
        for fn in list(self.import_guards):
            fn()
        ok = False
        try:
            self._import(data)
            ok = True
        finally:
            for fn in list(self.import_hooks):
                try:
                    fn(ok)
                except Exception:
                    pass

    def _import(self, data):
        tmp = self.file.with_name(self.file.name + ".import")
        side = lambda p: [p, Path(str(p) + "-wal"), Path(str(p) + "-shm")]
        for p in side(tmp):
            p.unlink(missing_ok=True)
        tmp.write_bytes(data)
        try:
            con = sqlite3.connect(tmp)
            try:
                check = con.execute("PRAGMA quick_check").fetchone()[0]
                names = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
            finally:
                con.close()
            if check != "ok":
                raise ValueError(f"Database rusak: {check}")
            if not {"chats", "messages"} <= names:
                raise ValueError("File bukan database Qwen Chat.")
            probe = Store(tmp)  # runs the migrations on the copy; a failure leaves the live database untouched
            probe.conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            probe.conn.close()
        except sqlite3.DatabaseError as e:
            for p in side(tmp):
                p.unlink(missing_ok=True)
            raise ValueError(f"File bukan database SQLite yang bisa dibaca: {e}") from None
        except Exception:
            for p in side(tmp):
                p.unlink(missing_ok=True)
            raise
        with self.lock:
            try:
                self.conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            except sqlite3.DatabaseError:
                pass
            self.conn.close()
            for p in side(self.file)[1:]:
                p.unlink(missing_ok=True)
            if self.file.exists():
                # the last few files a Load replaced: .before-import is the newest, then .1, .2
                keep = [self.file.with_name(self.file.name + ".before-import" + (f".{i}" if i else ""))
                        for i in range(self.BEFORE_IMPORT_KEEP)]
                keep[-1].unlink(missing_ok=True)
                for newer, older in zip(keep[-2::-1], keep[:0:-1]):
                    if newer.exists():
                        os.replace(newer, older)
                os.replace(self.file, keep[0])
            os.replace(tmp, self.file)
            for p in side(tmp)[1:]:
                p.unlink(missing_ok=True)
            self._open()
            self._changed()

    # ---------- chats ----------

    def _next_id(self, table, floor=0):
        """Next id for a table that must never reuse an id (SQLite reuses the highest one after a delete).
        The high-water mark lives in meta; floor: an id known to have been used (rows that still point at it).
        Call with the lock held."""
        key = f"hwm_{table}"
        r = self.conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
        hwm = int(json.loads(r[0])) if r else 0
        top = self.conn.execute(f"SELECT MAX(id) FROM {table}").fetchone()[0] or 0
        nid = max(hwm, top, int(floor or 0)) + 1
        self.conn.execute("INSERT INTO meta (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                          (key, json.dumps(nid)))
        return nid

    def new_chat(self, title, kind="chat", story_id=None, settings=None, system=""):
        now = time.time()
        with self.lock:
            cid = self._next_id("chats")
            self.conn.execute("INSERT INTO chats (id, title, kind, story_id, settings, system, created, updated) "
                              "VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (cid, title, kind, story_id, json.dumps(settings or {}),
                                                                  system, now, now))
            self.conn.commit()
            self._changed()
            return cid

    def chat(self, chat_id):
        c = self.one("SELECT * FROM chats WHERE id = ?", (chat_id,))
        if c:
            c["settings"] = json.loads(c["settings"] or "{}")
        return c

    def chat_settings(self, chat_id, **updates):
        with self.lock:  # two threads updating different keys must not drop each other's change
            c = self.chat(chat_id)
            s = {**(c["settings"] if c else {}), **updates}
            self.x("UPDATE chats SET settings = ?, updated = ? WHERE id = ?", (json.dumps(s), time.time(), chat_id))
            return s

    def chats(self):
        return self.q("SELECT id, title, kind, story_id, updated FROM chats ORDER BY updated DESC")

    def delete_chat(self, chat_id):
        with self.lock:
            ids = [r["id"] for r in self.q("SELECT id FROM messages WHERE chat_id = ?", (chat_id,))]
            # user and card memories (and facts) the chat's live turns made stay: they are about the real user and the
            # characters everywhere, not about this chat. A test chat's (the consistency bench's) go with it: its
            # player is a script.
            test = bool(((self.chat(chat_id) or {}).get("settings") or {}).get("bench"))
            self.purge_messages(ids, keep_live=not test)
            for i in range(0, len(ids), 500):
                part = ids[i:i + 500]
                marks = ",".join("?" * len(part))
                self.conn.execute(f"DELETE FROM attachments WHERE message_id IN ({marks})", part)
                for m_id in part:  # message vectors are keyed mid*100 + chunk number
                    self.conn.execute("DELETE FROM vectors WHERE kind = 'msg' AND ref_id BETWEEN ? AND ?",
                                      (m_id * 100, m_id * 100 + 99))
            for table in ("messages", "summaries", "snapshots", "chapters", "status_events", "world_events",
                          "dice_log", "side_log"):
                self.conn.execute(f"DELETE FROM {table} WHERE chat_id = ?", (chat_id,))
            # story-wide notes written from this chat are still waiting in the story's other chats
            self.conn.execute("DELETE FROM pending_changes WHERE chat_id = ? AND story_id IS NULL", (chat_id,))
            self.conn.execute("DELETE FROM memories WHERE chat_id = ? AND (scope = 'chat' OR kind = 'summary_core')", (chat_id,))
            # the log of a memory that still exists is what replays its text on every branch: it stays
            self.conn.execute("DELETE FROM memory_log WHERE chat_id = ? AND memory_id NOT IN (SELECT id FROM memories)", (chat_id,))
            # Tahap 8 tables: what the characters know, threads, relationships, story book changes, card proposals
            for (kid,) in self.conn.execute("SELECT id FROM knowledge WHERE chat_id = ?", (chat_id,)).fetchall():
                self.conn.execute("DELETE FROM vectors WHERE kind = 'know' AND ref_id = ?", (kid,))
            for (cid_,) in self.conn.execute("SELECT id FROM canon_log WHERE chat_id = ?", (chat_id,)).fetchall():
                self.conn.execute("DELETE FROM vectors WHERE kind = 'canon' AND ref_id = ?", (cid_,))
            self.conn.execute("DELETE FROM thread_events WHERE thread_id IN (SELECT id FROM threads WHERE chat_id = ?)", (chat_id,))
            for table in ("knowledge", "threads", "thread_events", "relations_log", "canon_log", "card_proposals", "notes",
                          "memory_hits"):
                self.conn.execute(f"DELETE FROM {table} WHERE chat_id = ?", (chat_id,))
            self.conn.execute("DELETE FROM chats WHERE id = ?", (chat_id,))
            self.conn.commit()
            self._changed()

    # ---------- message trees ----------

    def add_message(self, chat_id, parent_id, role, content="", reasoning="", tool_calls=None, tool_call_id=None,
                    meta=None, ooc=False, status="final", media=None, set_head=True):
        with self.lock:
            if parent_id:
                # A parent deleted meanwhile (the user deleted the turn while its reply was streaming) would make an
                # orphan that becomes the head: the whole history would drop off the active path.
                row = self.conn.execute("SELECT chat_id FROM messages WHERE id = ?", (parent_id,)).fetchone()
                if row is None or row[0] != chat_id:
                    raise ValueError(f"message #{parent_id} no longer exists in this chat")
            mid = self._next_id("messages")
            self.conn.execute(
                "INSERT INTO messages (id, chat_id, parent_id, role, content, reasoning, tool_calls, tool_call_id, ooc, status, "
                "meta, created) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (mid, chat_id, parent_id, role, content or "", reasoning or "",
                 json.dumps(tool_calls) if tool_calls else None, tool_call_id, int(bool(ooc)), status,
                 json.dumps(meta or {}), time.time()))
            for a in media or []:
                self.conn.execute("INSERT INTO attachments (message_id, kind, mime, name, data) VALUES (?, ?, ?, ?, ?)",
                                  (mid, a["kind"], a["mime"], a["name"], a["data"]))
            if set_head:
                self.conn.execute("UPDATE chats SET head_id = ?, updated = ? WHERE id = ?", (mid, time.time(), chat_id))
            self.conn.commit()
            self._changed()
            return mid

    def update_message(self, mid, **fields):
        if "meta" in fields and isinstance(fields["meta"], dict):
            fields["meta"] = json.dumps(fields["meta"])
        if "tool_calls" in fields and isinstance(fields["tool_calls"], list):
            fields["tool_calls"] = json.dumps(fields["tool_calls"])
        sets = ", ".join(f"{k} = ?" for k in fields)
        with self.lock:
            self.x(f"UPDATE messages SET {sets} WHERE id = ?", (*fields.values(), mid))
            if "content" in fields:  # changed text: its old vectors would match words that are gone
                self.x("DELETE FROM vectors WHERE kind = 'msg' AND ref_id BETWEEN ? AND ?", (mid * 100, mid * 100 + 99))

    def patch_meta(self, mid, **kv):
        """Set some keys of a message's meta, read and written under the lock: two checkers finishing on one reply at
        once (continuity and the guard side by side) each keep their keys. False when the message is gone."""
        with self.lock:
            m = self.msg(mid)
            if not m:
                return False
            m["meta"].update(kv)
            self.update_message(mid, meta=m["meta"])
            return True

    def msg(self, mid):
        m = self.one("SELECT * FROM messages WHERE id = ?", (mid,))
        if m:
            m["meta"] = json.loads(m["meta"] or "{}")
        return m

    def set_head(self, chat_id, mid):
        self.x("UPDATE chats SET head_id = ?, updated = ? WHERE id = ?", (mid, time.time(), chat_id))

    def _parents(self, chat_id):
        return {r["id"]: r["parent_id"] for r in self.q("SELECT id, parent_id FROM messages WHERE chat_id = ?", (chat_id,))}

    def path_ids(self, chat_id, head=None):
        """Message ids from the root to `head` (default: the chat's head)."""
        if head is None:
            c = self.one("SELECT head_id FROM chats WHERE id = ?", (chat_id,))
            head = c["head_id"] if c else None
        parents = self._parents(chat_id)
        out, cur, seen = [], head, set()
        while cur and cur in parents and cur not in seen:
            seen.add(cur)
            out.append(cur)
            cur = parents[cur]
        return out[::-1]

    def purge_messages(self, ids, keep_live=False):
        """Everything a turn left behind, for messages that are being deleted (call with the lock held, before the
        messages themselves go). Memory logs stay: an update whose message is gone simply never applies again.
        User and card memories and facts a turn made count only while it is on its chat's active path; with keep_live
        (a whole chat is deleted) the ones that count now, and their updates and hides, become permanent instead."""
        ids = list(ids)
        gone = set(ids)
        live = self.live_ids(ids) if keep_live else set()
        for kid, hid in self.conn.execute("SELECT id, hidden_at FROM knowledge WHERE hidden_at != ''").fetchall():
            keep = [x for x in hid.split(",") if x.strip().isdigit() and int(x) not in gone]
            if len(keep) != len([x for x in hid.split(",") if x.strip()]):
                self.conn.execute("UPDATE knowledge SET hidden_at = ? WHERE id = ?", (",".join(keep), kid))
        for i in range(0, len(ids), 500):
            part = ids[i:i + 500]
            marks = ",".join("?" * len(part))
            for kind, table in (("know", "knowledge"), ("canon", "canon_log"), ("mem", "memories")):
                extra = " AND scope IN ('story', 'chat')" if table == "memories" else ""
                for (rid,) in self.conn.execute(f"SELECT id FROM {table} WHERE message_id IN ({marks}){extra}", part).fetchall():
                    self.conn.execute("DELETE FROM vectors WHERE kind = ? AND ref_id = ?", (kind, rid))
                self.conn.execute(f"DELETE FROM {table} WHERE message_id IN ({marks}){extra}", part)
            for kind, table, extra in (("mem", "memories", " AND scope NOT IN ('story', 'chat')"), ("fact", "facts", "")):
                for rid, m_id in self.conn.execute(f"SELECT id, message_id FROM {table} WHERE message_id IN ({marks}){extra}",
                                                   part).fetchall():
                    if m_id in live:
                        self.conn.execute(f"UPDATE {table} SET message_id = NULL WHERE id = ?", (rid,))
                    else:
                        self.conn.execute("DELETE FROM vectors WHERE kind = ? AND ref_id = ?", (kind, rid))
                        self.conn.execute(f"DELETE FROM {table} WHERE id = ?", (rid,))
            keep = [m for m in part if m in live]
            if keep:
                self.conn.execute(f"UPDATE memory_log SET message_id = NULL WHERE action IN ('update', 'hide') AND undone = 0 "
                                  f"AND message_id IN ({','.join('?' * len(keep))}) AND memory_id IN "
                                  f"(SELECT id FROM memories WHERE scope NOT IN ('story', 'chat'))", keep)
            self.conn.execute(f"UPDATE knowledge SET forgotten_at = NULL WHERE forgotten_at IN ({marks})", part)
            self.conn.execute(f"UPDATE memory_log SET undone = 1 WHERE action = 'hide' AND message_id IN ({marks})", part)
            self.conn.execute(f"UPDATE memories SET forgotten_at = (SELECT MAX(message_id) FROM memory_log WHERE memory_id = "
                              f"memories.id AND action = 'hide' AND undone = 0) WHERE forgotten_at IN ({marks})", part)
            self.conn.execute(f"DELETE FROM thread_events WHERE thread_id IN (SELECT id FROM threads WHERE message_id IN ({marks}))", part)
            # notes too: SQLite gives a deleted id to the next message, which must not inherit old findings
            for table in ("threads", "thread_events", "relations_log", "pending_changes", "notes", "memory_hits"):
                self.conn.execute(f"DELETE FROM {table} WHERE message_id IN ({marks})", part)
            for (eid,) in self.conn.execute(f"SELECT id FROM world_events WHERE message_id IN ({marks})", part).fetchall():
                self.conn.execute("DELETE FROM vectors WHERE kind = 'event' AND ref_id = ?", (eid,))
            for (sid,) in self.conn.execute(f"SELECT id FROM summaries WHERE node_id IN ({marks})", part).fetchall():
                self.conn.execute("DELETE FROM vectors WHERE kind = 'sum' AND ref_id = ?", (sid,))

    def clone_effects(self, old_mid, new_mid):
        """A copy of a reply (Continue on an older turn) carries what the original changed: time, status, dice,
        events, what characters learned and forgot, threads, relationships, story book changes, memories, facts."""
        with self.lock:
            c = self.conn
            new_ids = {}  # table -> {old row id: id of its copy}
            for table in ("status_events", "world_events", "dice_log", "knowledge", "relations_log", "canon_log", "threads",
                          "thread_events", "memories", "memory_log", "facts"):
                cols = [x for x in self._columns(table) if x not in ("id", "message_id")]
                if not cols or "message_id" not in self._columns(table):
                    continue
                where = " AND action IN ('update', 'hide') AND undone = 0" if table == "memory_log" else ""
                if table in ("threads", "memories"):  # copied one by one: their events and log rows follow the new ids
                    ids = new_ids.setdefault(table, {})
                    for (rid,) in c.execute(f"SELECT id FROM {table} WHERE message_id = ? ORDER BY id", (old_mid,)).fetchall():
                        cur = c.execute(f"INSERT INTO {table} ({', '.join(cols)}, message_id) SELECT {', '.join(cols)}, ? "
                                        f"FROM {table} WHERE id = ?", (new_mid, rid))
                        ids[rid] = cur.lastrowid
                    continue
                c.execute(f"INSERT INTO {table} ({', '.join(cols)}, message_id) SELECT {', '.join(cols)}, ? FROM {table} "
                          f"WHERE message_id = ?{where}", (new_mid, old_mid))
                # (copies get ids above every old one, so mapping one id never meets an already mapped row)
                if table == "thread_events":
                    for old, new in new_ids.get("threads", {}).items():
                        c.execute("UPDATE thread_events SET thread_id = ? WHERE message_id = ? AND thread_id = ?", (new, new_mid, old))
                if table == "memory_log":
                    for old, new in new_ids.get("memories", {}).items():
                        c.execute("UPDATE memory_log SET memory_id = ? WHERE message_id = ? AND memory_id = ?", (new, new_mid, old))
            # what characters forgot in that reply is forgotten in the copy too
            for kid, hid, fat in c.execute("SELECT id, hidden_at, forgotten_at FROM knowledge WHERE forgotten_at = ? "
                                           "OR ',' || hidden_at || ',' LIKE ?", (old_mid, f"%,{old_mid},%")).fetchall():
                marks = {int(x) for x in (hid or "").split(",") if x.strip().isdigit()} | {int(new_mid)}
                c.execute("UPDATE knowledge SET hidden_at = ? WHERE id = ?", (",".join(map(str, sorted(marks))), kid))
            c.commit()
            self._changed()

    def lineage(self, chat_id):
        """The chats whose rows count for this one. A continued chat gets a copy of what was true when it was
        continued (see Engine.continue_in_new_chat), so deleting the old chat never takes anything with it."""
        return [chat_id] if chat_id else []

    def visible_ids(self, chat_id):
        """Messages whose effects (memories, story book changes, what characters know) count in this chat: its active
        path. Other chats of the same story and branches that were rerolled away are not included. Cached until the
        next write, because one turn asks many times. The set also knows the order (pos) of the path."""
        key = (chat_id, self.rev)
        cache = getattr(self, "_vis_cache", None)
        if cache and cache[0] == key:
            return cache[1]
        order = self.path_ids(chat_id)
        out = _PathSet(order)
        out.pos = {m: i for i, m in enumerate(order)}
        self._vis_cache = (key, out)
        return out

    def live_ids(self, mids):
        """Of these message ids, the ones on their own chat's active path now. What a turn did to user and card
        memories (which count in every chat) counts only while that turn is live: a rollback, regenerate or swipe
        takes it back. Paths are cached until the next write."""
        mids = {int(m) for m in mids if m}
        if not mids:
            return set()
        rev, paths = self._live_cache
        if rev != self.rev:
            paths = {}
            self._live_cache = (self.rev, paths)
        by_chat = {}
        ids = list(mids)
        for i in range(0, len(ids), 500):
            part = ids[i:i + 500]
            for r in self.q(f"SELECT id, chat_id FROM messages WHERE id IN ({','.join('?' * len(part))})", part):
                by_chat.setdefault(r["chat_id"], []).append(r["id"])
        out = set()
        for chat_id, ms in by_chat.items():
            if chat_id not in paths:
                paths[chat_id] = set(self.path_ids(chat_id))
            out.update(m for m in ms if m in paths[chat_id])
        return out

    def created_of(self, ids):
        """{message id: created} (cached: a message's time never changes)."""
        miss = [i for i in ids if i not in self._made]
        for i in range(0, len(miss), 500):
            part = miss[i:i + 500]
            for r in self.q(f"SELECT id, created FROM messages WHERE id IN ({','.join('?' * len(part))})", part):
                self._made[r["id"]] = r["created"] or 0.0
        return {i: self._made[i] for i in ids if i in self._made}

    def path_order(self, ids):
        """Message ids of one path in path order: a list as it is, visible_ids by its pos, any other set by depth."""
        if isinstance(ids, list):
            return ids
        pos = getattr(ids, "pos", None)
        if pos is not None:
            return sorted(ids, key=lambda m: pos.get(m, -1))
        ids = list(ids)
        parent = {}
        for i in range(0, len(ids), 500):
            part = ids[i:i + 500]
            for r in self.q(f"SELECT id, parent_id FROM messages WHERE id IN ({','.join('?' * len(part))})", part):
                parent[r["id"]] = r["parent_id"]
        depth = {}
        for m in ids:
            chain, seen, x = [], set(), m
            while x in parent and x not in depth and x not in seen:
                seen.add(x)
                chain.append(x)
                x = parent[x]
            base = depth.get(x, -1)
            for y in reversed(chain):
                base += 1
                depth[y] = base
        return sorted(ids, key=lambda m: (depth.get(m, -1), m))

    def replay_order(self, rows, path):
        """Rows that replay along a path (status events, story book changes), in the order they apply: by the place of
        their message on the path, then by id. A row written late for an old message (compaction notes on its cutoff)
        so never overrides what newer turns set. A row without a message applies where it was made in time: after the
        path messages created before it (a manual edit beats the turns before it, not the ones after)."""
        order = self.path_order(path)
        pos = {m: i for i, m in enumerate(order)}
        tops = []
        if any(r.get("message_id") not in pos for r in rows):
            made, top = self.created_of(order), float("-inf")
            for m in order:
                top = max(top, made.get(m, 0.0))
                tops.append(top)

        def key(r):
            p = pos.get(r.get("message_id"))
            if p is None:
                p = _bisect.bisect_right(tops, r.get("created") or 0.0) - 1
            return (p, r["id"])
        return sorted(rows, key=key)

    def path(self, chat_id, head=None, ids=None):
        """Full message rows along the active path, in order, with meta decoded."""
        ids = ids if ids is not None else self.path_ids(chat_id, head)
        rows = {}
        for i in range(0, len(ids), 500):
            part = ids[i:i + 500]
            for r in self.q(f"SELECT * FROM messages WHERE id IN ({','.join('?' * len(part))})", part):
                r["meta"] = json.loads(r["meta"] or "{}")
                rows[r["id"]] = r
        return [rows[i] for i in ids if i in rows]

    def children(self, chat_id, parent_id):
        if parent_id is None:
            return [r["id"] for r in self.q("SELECT id FROM messages WHERE chat_id = ? AND parent_id IS NULL ORDER BY id", (chat_id,))]
        return [r["id"] for r in self.q("SELECT id FROM messages WHERE chat_id = ? AND parent_id = ? ORDER BY id",
                                        (chat_id, parent_id))]

    def deepest(self, chat_id, mid):
        """Follow the newest child down to a leaf (used when switching to another branch)."""
        kids = {}
        for r in self.q("SELECT id, parent_id FROM messages WHERE chat_id = ? ORDER BY id", (chat_id,)):
            kids.setdefault(r["parent_id"], []).append(r["id"])
        cur = mid
        while kids.get(cur):
            cur = kids[cur][-1]
        return cur

    def attachments(self, ids):
        out = {}
        for i in range(0, len(ids), 500):
            part = ids[i:i + 500]
            for a in self.q(f"SELECT id, message_id, kind, mime, name, data FROM attachments WHERE message_id IN "
                            f"({','.join('?' * len(part))}) ORDER BY id", part):
                out.setdefault(a["message_id"], []).append(a)
        return out


STORE = Store(CFG.DB_PATH)
