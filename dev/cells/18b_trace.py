import queue as _queue


class StoreQueue:
    """Writes bookkeeping rows (the trace) from one background thread, so a request, a turn or a click never waits for
    them: an op is queued (a full queue drops it), the writer runs a batch of ops under the store's lock and commits
    once. A failing op is skipped. These rows do not mark the database changed (no backup, no page refresh)."""

    SIZE = 5000    # queued ops at most
    BATCH = 200    # ops per commit at most

    def __init__(self, store):
        self.store = store
        self.q = _queue.Queue(maxsize=self.SIZE)
        self._thread = None
        self._start = threading.Lock()
        self.dropped = 0

    def put(self, op):
        """Queue op(conn) for the writer thread. Never blocks, never raises; False when it was dropped."""
        try:
            self._ensure()
            self.q.put_nowait(op)
            return True
        except Exception:
            self.dropped += 1
            return False

    def _ensure(self):
        t = self._thread
        if t is not None and t.is_alive():
            return
        with self._start:
            if self._thread is None or not self._thread.is_alive():
                self._thread = threading.Thread(target=self._loop, name="qchat-trace-writer", daemon=True)
                self._thread.start()

    def _loop(self):
        while True:
            ops = [self.q.get()]
            while len(ops) < self.BATCH:
                try:
                    ops.append(self.q.get_nowait())
                except _queue.Empty:
                    break
            try:
                with self.store.lock:
                    conn = self.store.conn  # read each time: a database Load opens a new connection
                    for op in ops:
                        try:
                            op(conn)
                        except Exception:
                            pass
                    conn.commit()
            except Exception:
                pass
            finally:
                for _ in ops:
                    self.q.task_done()

    def flush(self, timeout=5.0):
        """Wait until every queued op ran (a copy of the trace, the tests). True when it did in time."""
        end = time.time() + timeout
        with self.q.all_tasks_done:
            while self.q.unfinished_tasks:
                left = end - time.time()
                if left <= 0:
                    return False
                self.q.all_tasks_done.wait(left)
        return True


class TraceLog:
    """The trace: one row per model request (recorded by LLM.chat), what it was for and how it went: {at, chat_id, mid
    (the message it belongs to, when known), turn (the story turn's id), run (the gate run's id), kind, lane, ms, ttft_ms
    (first token), prompt_tokens, output_tokens, finish, try, gates (the gates that fired), reasons, checked (the gates
    that ran), ok (passed its gates; None: not checked), fallback, error (short), extra: {by, test (True: the
    quality test, "bench": the bench), tpl, pv (the prompt version)}}. Never a prompt, an output or a message: they
    are big and private. Rows of the last KEEP_TURNS turns and the side requests
    around them stay (pruned on write); writes go through a queue (StoreQueue) and never block or break a turn."""

    KEEP_TURNS = 200
    KEEP_ROWS = 5000
    PRUNE_EVERY = 100
    LIST_MAX, TEXT_MAX = 12, 200   # gates, reasons, checked: items and their length
    COLS = ("rid", "at", "chat_id", "mid", "turn", "run", "kind", "lane", "ms", "ttft_ms", "prompt_tokens",
            "output_tokens", "finish", "attempt", "gates", "reasons", "checked", "ok", "fallback", "error", "extra")

    def __init__(self, store, writer=None):
        self.store = store
        self.writer = writer or StoreQueue(store)
        self._n = 0
        self._lock = threading.Lock()

    @staticmethod
    def _int(v):
        try:
            return None if v is None or isinstance(v, bool) else int(v)
        except (TypeError, ValueError):
            return None

    @classmethod
    def _text(cls, v, n=None):
        return re.sub(r"\s+", " ", str(v or "")).strip()[:n or cls.TEXT_MAX]

    @classmethod
    def _list(cls, xs):
        return json.dumps([cls._text(x) for x in list(xs or ())[:cls.LIST_MAX] if str(x or "").strip()],
                          ensure_ascii=False)

    def add(self, rec):
        """Queue one request's record (the fields above; "try" is its attempt). Its id (rid), or "" when it could not
        be queued. Never raises."""
        try:
            rid = "r" + secrets.token_hex(6)
            extra = {k: v for k, v in (rec.get("extra") or {}).items() if k in ("by", "test", "tpl", "pv") and v}
            ok = rec.get("ok")
            row = (rid, float(rec.get("at") or time.time()), self._int(rec.get("chat_id")), self._int(rec.get("mid")),
                   self._text(rec.get("turn"), 40) or None, self._text(rec.get("run"), 40) or None,
                   self._text(rec.get("kind"), 40) or "other", self._int(rec.get("lane")), self._int(rec.get("ms")),
                   self._int(rec.get("ttft_ms")), self._int(rec.get("prompt_tokens")), self._int(rec.get("output_tokens")),
                   self._text(rec.get("finish"), 40) or None, max(1, self._int(rec.get("try")) or 1),
                   self._list(rec.get("gates")), self._list(rec.get("reasons")), self._list(rec.get("checked")),
                   None if ok is None else int(bool(ok)), int(bool(rec.get("fallback"))), self._text(rec.get("error")),
                   json.dumps({k: (self._text(v, 40) if isinstance(v, str) else bool(v)) for k, v in extra.items()}))
            with self._lock:
                self._n += 1
                prune = self._n % max(1, int(self.PRUNE_EVERY)) == 0
            sql = f"INSERT INTO trace ({', '.join(self.COLS)}) VALUES ({', '.join('?' * len(self.COLS))})"

            def op(conn):
                conn.execute(sql, row)
                if prune:
                    self._prune(conn)
            return rid if self.writer.put(op) else ""
        except Exception:
            return ""

    def annotate(self, rids, **fields):
        """Add what the checks found to requests already recorded: gates, reasons, checked (lists), ok (None, True or
        False), fallback, mid (set only where it is still empty). Never raises."""
        try:
            rids = [str(r) for r in rids or () if r]
            sets, args = [], []
            for k, v in fields.items():
                if k in ("gates", "reasons", "checked"):
                    sets.append(f"{k} = ?")
                    args.append(self._list(v))
                elif k == "ok":
                    sets.append("ok = ?")
                    args.append(None if v is None else int(bool(v)))
                elif k == "fallback":
                    sets.append("fallback = ?")
                    args.append(int(bool(v)))
                elif k == "mid" and self._int(v):
                    sets.append("mid = COALESCE(mid, ?)")
                    args.append(self._int(v))
            if not rids or not sets:
                return
            for i in range(0, len(rids), 200):
                part = rids[i:i + 200]
                sql = f"UPDATE trace SET {', '.join(sets)} WHERE rid IN ({', '.join('?' * len(part))})"
                self.writer.put(lambda conn, sql=sql, a=tuple(args) + tuple(part): conn.execute(sql, a))
        except Exception:
            pass

    def set_turn_mid(self, turn, mid):
        """The turn's requests that have no message yet belong to reply `mid` (every try of the turn). Never raises."""
        try:
            if turn and self._int(mid):
                self.writer.put(lambda conn: conn.execute("UPDATE trace SET mid = ? WHERE turn = ? AND mid IS NULL",
                                                          (self._int(mid), str(turn))))
        except Exception:
            pass

    def _prune(self, conn):
        """Keep the last KEEP_TURNS turns (with every request since the oldest of them began) and at most KEEP_ROWS."""
        keep = max(1, int(self.KEEP_TURNS))
        n = conn.execute("SELECT COUNT(DISTINCT turn) FROM trace WHERE turn IS NOT NULL").fetchone()[0]
        if n > keep:
            cut = conn.execute("SELECT MIN(s) FROM (SELECT MIN(at) AS s FROM trace WHERE turn IS NOT NULL GROUP BY turn "
                               "ORDER BY s DESC LIMIT ?)", (keep,)).fetchone()[0]
            if cut is not None:
                conn.execute("DELETE FROM trace WHERE at < ? OR turn IN (SELECT turn FROM trace WHERE turn IS NOT NULL "
                             "GROUP BY turn HAVING MIN(at) < ?)", (cut, cut))
        conn.execute("DELETE FROM trace WHERE id <= (SELECT id FROM trace ORDER BY id DESC LIMIT 1 OFFSET ?)",
                     (max(1, int(self.KEEP_ROWS)),))

    def prune(self):
        """Prune now (in the writer thread). Never raises."""
        self.writer.put(self._prune)

    def flush(self, timeout=5.0):
        return self.writer.flush(timeout)

    # ---------- reading ----------

    @staticmethod
    def _row(r):
        def load(v, empty):
            try:
                x = json.loads(v) if v else empty
                return x if isinstance(x, type(empty)) else empty
            except (TypeError, ValueError):
                return empty
        extra = load(r.get("extra"), {})
        return {"id": r["id"], "rid": r["rid"], "at": r["at"], "chat_id": r["chat_id"], "mid": r["mid"],
                "turn": r["turn"], "run": r["run"], "kind": r["kind"], "lane": r["lane"], "ms": r["ms"],
                "ttft_ms": r["ttft_ms"], "prompt_tokens": r["prompt_tokens"], "output_tokens": r["output_tokens"],
                "finish": r["finish"], "try": r["attempt"], "gates": load(r.get("gates"), []),
                "reasons": load(r.get("reasons"), []), "checked": load(r.get("checked"), []),
                "ok": None if r["ok"] is None else bool(r["ok"]), "fallback": bool(r["fallback"]), "error": r["error"],
                "by": extra.get("by", ""), "tpl": extra.get("tpl", ""),
                "test": "bench" if extra.get("test") == "bench" else bool(extra.get("test")),
                "pv": extra.get("pv", ""), "slot": extra.get("slot")}

    def rows(self, where="1", args=(), limit=None):
        sql = f"SELECT * FROM trace WHERE {where} ORDER BY at, id" + (f" LIMIT {int(limit)}" if limit else "")
        return [self._row(r) for r in self.store.q(sql, args)]

    def why(self, mids):
        """The trace of one reply (its message ids): its requests and those of the earlier tries of its turn, oldest
        first."""
        mids = [m for m in (self._int(x) for x in mids or ()) if m][:200]
        if not mids:
            return []
        self.flush(1.0)
        marks = ", ".join("?" * len(mids))
        turns = [r["turn"] for r in self.store.q(f"SELECT DISTINCT turn FROM trace WHERE mid IN ({marks}) "
                                                 "AND turn IS NOT NULL", mids)]
        if not turns:
            return self.rows(f"mid IN ({marks})", mids)
        return self.rows(f"mid IN ({marks}) OR turn IN ({', '.join('?' * len(turns))})", mids + turns)

    def summary(self, rows=None):
        """Per kind: {"requests", "runs", "checked" (runs whose gates ran), "first_try" (of those, passed on the first
        try), "pass_rate" (first_try / checked, None without checks), "fallbacks", "errors", "avg_ms", "avg_prompt",
        "avg_output"}. The tuning log rows (kind "tune", not requests) are left out."""
        rows = self.rows() if rows is None else rows
        out = {}
        for kind in sorted({r["kind"] for r in rows} - {"tune"}):
            rs = [r for r in rows if r["kind"] == kind]
            runs = {}
            for r in rs:
                runs.setdefault(r["run"] or r["rid"], []).append(r)
            checked = [v for v in runs.values() if any(x["ok"] is not None for x in v)]
            first = [v for v in checked if any(x["try"] == 1 and x["ok"] for x in v)]

            def avg(key):
                xs = [r[key] for r in rs if isinstance(r[key], (int, float))]
                return round(sum(xs) / len(xs)) if xs else None
            out[kind] = {"requests": len(rs), "runs": len(runs), "checked": len(checked), "first_try": len(first),
                         "pass_rate": round(len(first) / len(checked), 3) if checked else None,
                         "fallbacks": sum(1 for v in runs.values() if any(x["fallback"] for x in v)),
                         "errors": sum(1 for r in rs if r["error"]), "avg_ms": avg("ms"),
                         "avg_prompt": avg("prompt_tokens"), "avg_output": avg("output_tokens")}
        return out

    def view(self, kind=None, turns=20, other=50):
        """The Debug tab's Trace: {"turns": [{"turn", "chat_id", "mid", "at", "requests": [row, oldest first]}, newest
        first], "other": [requests outside a turn, newest first], "summary": per kind (summary), "kinds": every kind
        recorded}. kind: only requests of that kind."""
        self.flush(1.0)
        kind = self._text(kind, 40) or None
        cond, args = ("kind = ?", [kind]) if kind else ("1", [])
        ids = [r["turn"] for r in self.store.q(f"SELECT turn, MIN(at) AS s FROM trace WHERE turn IS NOT NULL AND {cond} "
                                               "GROUP BY turn ORDER BY s DESC LIMIT ?", args + [max(1, int(turns))])]
        groups = []
        if ids:
            rs = self.rows(f"turn IN ({', '.join('?' * len(ids))}) AND {cond}", ids + args)
            for t in ids:
                reqs = [r for r in rs if r["turn"] == t]
                if reqs:
                    mid = next((r["mid"] for r in reversed(reqs) if r["mid"]), None)
                    groups.append({"turn": t, "chat_id": reqs[0]["chat_id"], "mid": mid, "at": reqs[0]["at"],
                                   "requests": reqs})
        # per turn: the checkers that read its reply later (background, outside the turn), and what they put on the
        # blackboard; whether the reply was written again
        mids = [g["mid"] for g in groups if g["mid"]]
        if mids:
            marks = ", ".join("?" * len(mids))
            later = self.rows(f"turn IS NULL AND mid IN ({marks})", mids)
            board = self.store.q(f"SELECT * FROM notes WHERE message_id IN ({marks}) ORDER BY id", mids)
            for g in groups:
                g["checks"] = [r for r in later if r["mid"] == g["mid"]]
                g["notes"] = [{k: n[k] for k in ("agent", "kind", "severity", "who", "text", "fix", "status")}
                              for n in board if n["message_id"] == g["mid"]]
                g["revised"] = any((r.get("try") or 1) > 1 for r in g["requests"])
        loose = [self._row(r) for r in self.store.q(f"SELECT * FROM trace WHERE turn IS NULL AND {cond} ORDER BY id DESC "
                                                    "LIMIT ?", args + [max(0, int(other))])]
        return {"turns": groups, "other": loose, "summary": self.summary(),
                "kinds": [r["kind"] for r in self.store.q("SELECT DISTINCT kind FROM trace ORDER BY kind")]}


TRACE = TraceLog(STORE)


class SignalLog:
    """Learning signals: data for the reader's profile (Phase 2), recorded from day one. One row per thing the reader
    did: {at, chat_id, lang, kind, item, value}. Items: "w:<lang>:<word>" (a word, lowercase), "p:<pattern id>",
    "g:<lang>:<grammar type>", "c:<chunk id>", "m:<message id>" (answer_ms: the reader's message), "b:<boss id>" (a
    boss's questions), "v:<card id>" (a card that is no single word), or "" (the language as a whole). Never a message
    or a sentence: only items and values. The last KEEP rows stay (pruned on write). Writes go through the trace's queue
    (StoreQueue): they never wait, and a failure is ignored. Nothing here is ever trusted for XP."""

    KINDS = ("hover", "listen", "relisten", "shadow", "answer_ms", "quest_skip", "quest_giveup", "quest_bad", "too_hard",
             "too_easy", "claim", "quest_done", "correction", "rebuild", "card", "boss_answer", "boss_reply", "quiz")
    PAGE_KINDS = ("hover", "listen", "relisten", "shadow")  # the page's own (c_signals); values 0..1
    KEEP, PRUNE_EVERY = 20000, 200
    BATCH_MAX = 200    # page signals per command at most
    WORDS_MAX = 40     # word items of one text at most
    ITEM = re.compile(r"w:[a-z]{2}:\w{1,40}|p:[\w.-]{1,60}|g:[a-z]{2}:[\w-]{1,40}|c:[\w.-]{1,60}|m:\d{1,12}"
                      r"|b:[\w-]{1,40}|v:\d{1,12}|")

    def __init__(self, store, writer=None):
        self.store = store
        self.writer = writer or StoreQueue(store)
        self._n = 0
        self._lock = threading.Lock()
        self.after = []   # fn(conn) run by the writer right after the rows went in (the reader's profile); errors ignored

    @classmethod
    def item(cls, item):
        """The item as stored ("w:" and "g:" items lowercase), or None when it is no item."""
        item = str(item if item is not None else "").strip()
        if item[:2] in ("w:", "g:"):
            item = item.lower()
            if item[:2] == "w:" and item[5:].isdigit():
                return None
        return item if cls.ITEM.fullmatch(item) else None

    @classmethod
    def words(cls, lang, text, n=None):
        """The word items of a text ("w:<lang>:<word>", each once, in order; at most n, WORDS_MAX by default)."""
        out, n = [], n or cls.WORDS_MAX
        if not re.fullmatch(r"[a-z]{2}", str(lang or "")):
            return out
        for w in TXT.words(text):
            it = cls.item(f"w:{lang}:{w}")
            if it and it not in out:
                out.append(it)
                if len(out) >= n:
                    break
        return out

    def _row(self, kind, item, value, chat_id, lang, at=None):
        """One row, validated: (at, chat_id, lang, kind, item, value), or None."""
        if kind not in self.KINDS:
            return None
        item = self.item(item)
        if item is None:
            return None
        try:
            value = float(1.0 if value is None else value)
        except (TypeError, ValueError):
            return None
        if not math.isfinite(value):
            return None
        lang = str(lang or "").strip().lower()
        lang = lang if re.fullmatch(r"[a-z]{2}", lang) else ""
        try:
            chat_id = None if chat_id is None or isinstance(chat_id, bool) else int(chat_id)
        except (TypeError, ValueError):
            chat_id = None
        now = time.time()
        try:
            at = float(at) if at is not None else now
        except (TypeError, ValueError):
            at = now
        if not (now - 86400 <= at <= now + 60):  # a page clock far off: the time it arrived
            at = now
        return (round(at, 3), chat_id, lang, kind, item, max(-1e12, min(1e12, value)))

    def _put(self, rows):
        rows = [r for r in rows if r]
        if not rows:
            return 0
        with self._lock:
            before = self._n
            self._n += len(rows)
            every = max(1, int(self.PRUNE_EVERY))
            prune = before // every != self._n // every
        keep = max(1, int(self.KEEP))

        def op(conn):
            conn.executemany("INSERT INTO signals (at, chat_id, lang, kind, item, value) VALUES (?, ?, ?, ?, ?, ?)", rows)
            for fn in list(self.after):  # before the prune: nothing is pruned before the profile read it
                try:
                    fn(conn)
                except Exception:
                    pass
            if prune:
                conn.execute("DELETE FROM signals WHERE id <= (SELECT id FROM signals ORDER BY id DESC LIMIT 1 OFFSET ?)",
                             (keep,))
        return len(rows) if self.writer.put(op) else 0

    def add(self, kind, item="", value=1.0, chat_id=None, lang=""):
        """Record one signal. True when it was queued. Never raises."""
        try:
            return self._put([self._row(kind, item, value, chat_id, lang)]) == 1
        except Exception:
            return False

    def add_many(self, kind, items, value=1.0, chat_id=None, lang=""):
        """Record one signal per item (the same value), or per (item, value) pair. How many were queued. Never raises."""
        try:
            rows = []
            for x in list(items or ())[:self.BATCH_MAX]:
                it, v = x if isinstance(x, (tuple, list)) else (x, value)
                rows.append(self._row(kind, it, v, chat_id, lang))
            return self._put(rows)
        except Exception:
            return 0

    def page(self, batch, chat_id=None):
        """The page's signals (the widget command signals): a list of {kind (PAGE_KINDS), item, lang, value (0..1),
        at, chat}. Only the first BATCH_MAX count; anything malformed is skipped. How many were stored. A batch that is
        no list is an error."""
        if not isinstance(batch, list):
            raise ValueError("signals: the batch must be a list")
        rows = []
        for x in batch[:self.BATCH_MAX]:
            if not isinstance(x, dict) or x.get("kind") not in self.PAGE_KINDS:
                continue
            try:
                value = min(1.0, max(0.0, float(1.0 if x.get("value") is None else x.get("value"))))
            except (TypeError, ValueError):
                continue
            cid = x.get("chat")
            rows.append(self._row(x["kind"], str(x.get("item") or "")[:80], value,
                                  cid if isinstance(cid, int) and not isinstance(cid, bool) else chat_id,
                                  str(x.get("lang") or "")[:5], x.get("at")))
        try:
            return self._put(rows)
        except Exception:
            return 0

    def flush(self, timeout=5.0):
        return self.writer.flush(timeout)

    def rows(self, where="1", args=(), limit=None):
        """Rows, oldest first: {"id", "at", "chat_id", "lang", "kind", "item", "value"}."""
        sql = f"SELECT * FROM signals WHERE {where} ORDER BY id" + (f" LIMIT {int(limit)}" if limit else "")
        return self.store.q(sql, args)

    def counts(self):
        """{"total", "kinds": {kind: rows}} (after the queued writes, waiting a second at most)."""
        self.flush(1.0)
        kinds = {r["kind"]: r["n"] for r in self.store.q("SELECT kind, COUNT(*) AS n FROM signals GROUP BY kind "
                                                         "ORDER BY kind")}
        return {"total": sum(kinds.values()), "kinds": kinds}

    def dump(self):
        """Every row kept as JSON lines, oldest first ({at, chat_id, lang, kind, item, value})."""
        self.flush(2.0)
        return "".join(json.dumps({k: r[k] for k in ("at", "chat_id", "lang", "kind", "item", "value")},
                                  ensure_ascii=False) + "\n" for r in self.rows())


SIGNALS = SignalLog(STORE, TRACE.writer)
