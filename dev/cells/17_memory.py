class Embedder:
    """Client for the llama-server embedding endpoint plus a vector index stored in SQLite (float16 BLOBs).
    Search is brute force with numpy; everything falls back to FTS when the embedder is not running."""

    def __init__(self, store, servers):
        self.store, self.servers = store, servers
        self.queue = []      # keys (kind, ref_id) waiting, oldest first
        self.pending = {}    # key -> newest text; a key stays here while queued or being embedded
        self.qlock = threading.Lock()
        self.cache = {}      # kind -> (ids, matrix)
        self.qcache = {}     # (model, query) -> vector, a small LRU
        self.worker = None
        self.working = False
        self.gen = 0         # bumped when queued work no longer applies (Load, model change)
        self.dim = None      # size of the vectors the running model returns
        self._model = None
        self.backfilling = False
        self._dropped = set()  # keys dropped (row edited or deleted) while their text was queued or being embedded
        try:
            import numpy
            self.np = numpy
        except ImportError:
            self.np = None

    def ready(self):
        if self.np is None or not self.servers.embed_ready():
            return False
        model = self.servers.state.get("embed_model") or EMBED_DEFAULT
        if model != self._model:  # switched (Model tab, restart, Load): check the stored vectors once
            self._model = model
            self.dim = None
            try:
                self.check_model()
            except Exception:
                pass
        return True

    def reset(self):
        """Drop queued work (after Load the ids belong to another database)."""
        with self.qlock:
            self.queue = []
            self.pending = {}
            self._dropped = set()
            self.gen += 1
        self.cache.clear()
        self.qcache.clear()

    def check_model(self):
        """Vectors from another embedder model cannot be compared: rebuild them when the model changed. A database
        with no record of the model keeps only vectors of the running model's size."""
        model = self.servers.state.get("embed_model") or EMBED_DEFAULT
        have = self.store.meta_get("embed_model")
        if have == model:
            return
        with self.qlock:
            self.gen += 1  # a batch being embedded by the old model must not land
            self.queue = list(self.pending)
        if have is not None:
            self.store.x("DELETE FROM vectors")
        else:
            try:
                self.embed(["dim"])
                self.store.x("DELETE FROM vectors WHERE dim != ?", (self.dim,))
            except Exception:
                pass
        self.cache.clear()
        self.qcache.clear()
        self.store.meta_set("embed_model", model)

    def embed(self, texts, query=False):
        prefix = self.servers.embed_spec()["query_prefix"] if query else ""
        body = {"input": [prefix + t[:6000] for t in texts], "model": "embed"}
        status, text = Sys.http("POST", self.servers.embed_url() + "/v1/embeddings", body,
                                {"Authorization": f"Bearer {CFG.API_KEY}"}, timeout=120)
        if status != 200:
            raise RuntimeError(f"embedder {status}: {text[:200]}")
        vecs = [d["embedding"] for d in sorted(json.loads(text)["data"], key=lambda d: d["index"])]
        arr = self.np.asarray(vecs, dtype=self.np.float32)
        arr /= self.np.linalg.norm(arr, axis=1, keepdims=True) + 1e-9
        self.dim = int(arr.shape[1])
        return arr

    def enqueue(self, kind, ref_id, text):
        if self.np is None or not (text or "").strip():
            return
        key = (kind, ref_id)
        with self.qlock:
            self._dropped.discard(key)
            if key in self.pending:
                self.pending[key] = text  # already queued or being embedded: the newest text is embedded once
                return
            self.pending[key] = text
            self.queue.append(key)
            # The worker decides to stop under the same lock, so an item added now is never left behind.
            if not self.working:
                self.working = True
                self.worker = threading.Thread(target=self._work, daemon=True)
                self.worker.start()

    def drop(self, kind, ref_id):
        """A row whose text changed or that is gone: its old vector goes, and text of it still queued (or being
        embedded right now) never lands. An edit enqueues the new text after this."""
        key = (kind, ref_id)
        with self.qlock:
            if self.pending.pop(key, None) is not None:
                self._dropped.add(key)
        self.store.x("DELETE FROM vectors WHERE kind = ? AND ref_id = ?", (kind, ref_id))
        self.cache.pop(kind, None)

    def _settle(self, batch):
        """After a batch, done or failed (call with qlock): keys whose text changed meanwhile go back in the queue;
        the rest leave pending (a failed one is queued again by the next backfill)."""
        for k, t in batch:
            if k not in self.pending:
                continue
            if self.pending[k] == t:
                self.pending.pop(k)
            else:
                self.queue.append(k)

    def _work(self):
        while True:
            with self.qlock:
                keys, self.queue = self.queue[:32], self.queue[32:]
                if not keys:
                    self.working = False
                    return
                gen = self.gen
                batch = [(k, self.pending[k]) for k in keys if k in self.pending]
            if not batch:
                continue
            if not self.ready():
                time.sleep(2)
                with self.qlock:
                    if gen == self.gen:
                        self.queue = [k for k, _ in batch] + self.queue
                    if not self.servers.state.get("embed"):
                        self.working = False
                        return
                continue
            try:
                arr = self.embed([t for _, t in batch])
            except Exception:
                with self.qlock:
                    self._settle(batch)
                time.sleep(5)
                continue
            with self.qlock:
                stale = gen != self.gen
                if stale:  # Load or a model change happened meanwhile: embed again what is still wanted
                    self.queue += [k for k, _ in batch if k in self.pending]
            if stale:
                continue
            with self.qlock:
                alive = {k for k, _ in batch if k in self.pending}
            rows = [(k[0], k[1], arr.shape[1], arr[i].astype(self.np.float16).tobytes()) for i, (k, _) in enumerate(batch)
                    if k in alive]
            self.store.many("INSERT OR REPLACE INTO vectors (kind, ref_id, dim, v) VALUES (?, ?, ?, ?)", rows)
            with self.qlock:
                gone = [k for k, _ in batch if k in self._dropped]  # dropped while this batch was being written
                self._dropped.difference_update(k for k, _ in batch)
                self._settle(batch)
            for k in gone:
                self.store.x("DELETE FROM vectors WHERE kind = ? AND ref_id = ?", k)
            for kind in {k[0] for k, _ in batch}:
                self.cache.pop(kind, None)

    def _matrix(self, kind):
        hit = self.cache.get(kind)
        if hit is None:
            dim = self.dim or self.servers.embed_spec()["dim"]
            rows = self.store.q("SELECT ref_id, v FROM vectors WHERE kind = ? AND dim = ?", (kind, dim))
            if not rows:
                hit = ([], None)
            else:
                mat = self.np.stack([self.np.frombuffer(r["v"], dtype=self.np.float16) for r in rows]).astype(self.np.float32)
                hit = ([r["ref_id"] for r in rows], mat)
            self.cache[kind] = hit
        return hit

    def _query_vec(self, query):
        key = (self._model, query)
        v = self.qcache.get(key)
        if v is None:
            v = self.embed([query], query=True)[0]
            self.qcache[key] = v
            while len(self.qcache) > 64:
                try:
                    self.qcache.pop(next(iter(self.qcache)))
                except (StopIteration, KeyError, RuntimeError):
                    break
        return v

    def search(self, kind, query, limit=20, allowed=None):
        """[(ref_id, score)] by cosine similarity, restricted to `allowed` ids when given."""
        if not self.ready():
            return []
        ids, mat = self._matrix(kind)
        if mat is None:
            return []
        try:
            scores = mat @ self._query_vec(query)
        except Exception:  # embedder down, or a vector of another size
            return []
        order = self.np.argsort(-scores)
        out = []
        for i in order:
            if allowed is None or ids[i] in allowed:
                out.append((ids[i], float(scores[i])))
                if len(out) >= limit:
                    break
        return out

    def backfill(self):
        """Queue everything that has no vector yet (after Load, or when the embedder starts). One at a time."""
        if self.backfilling:
            return
        self.backfilling = True
        try:
            self._backfill()
        finally:
            self.backfilling = False

    def _backfill(self):
        if self.ready():
            self.check_model()
        have = {(r["kind"], r["ref_id"]) for r in self.store.q("SELECT kind, ref_id FROM vectors")}
        for kind, sql in (("mem", "SELECT id, text FROM memories"), ("fact", "SELECT id, claim AS text FROM facts"),
                          ("lore", "SELECT id, title || ': ' || text AS text FROM lore_entries"),
                          ("sum", "SELECT id, text FROM summaries"),
                          ("event", "SELECT id, text FROM world_events"),
                          ("know", "SELECT id, text FROM knowledge"),
                          ("canon", "SELECT id, section || ': ' || text AS text FROM canon_log WHERE text != ''")):
            for r in self.store.q(sql):
                if (kind, r["id"]) not in have:
                    self.enqueue(kind, r["id"], r["text"])
        # cards change: re-embed a card when its version is newer than the one embedded
        done = self.store.meta_get("emb_cards", {}) or {}
        changed = False
        for c in self.store.q("SELECT id, version FROM cards"):
            if done.get(str(c["id"])) != c["version"] or ("card", c["id"]) not in have:
                card = CARDS.get(c["id"])
                text = CARDS.render(card, mode="all", limit=4000) if card else ""
                if text:
                    self.enqueue("card", c["id"], text)
                    done[str(c["id"])] = c["version"]
                    changed = True
        if changed:
            self.store.meta_set("emb_cards", done)
        for r in self.store.q("SELECT id, content FROM messages WHERE role IN ('user', 'assistant') AND content != ''"):
            for i, piece in enumerate(Memory.chunks(r["content"])):
                if ("msg", r["id"] * 100 + i) not in have:
                    self.enqueue("msg", r["id"] * 100 + i, piece)


class Reranker:
    """Client for llama-server --reranking (POST /v1/rerank, Qwen3-Reranker). It reads each (query, text) pair and
    scores how well the text answers the query, which the hybrid search (word match + vectors, fused by rank) cannot.
    Every caller keeps its own order when the reranker is off, not running, slow or failing: it is an improvement,
    never a dependency. Scores are 0..1 (raw logits from an older server are squashed with a sigmoid)."""

    MAX_DOCS = 40       # candidates read per request (RRF keeps the 40 best of word match and vectors)
    DOC_CHARS = 1500    # a (query, text) pair must fit one server slot (2048 tokens)
    QUERY_CHARS = 1500
    TIMEOUT = 8
    FLOOR = 0.05        # below this a candidate does not answer the query at all: dropped where a caller asks for it

    SLOW = 4.0          # a call slower than this: the reranker rests (a GPU shared with the story is busy)

    def __init__(self, servers):
        self._local = threading.local()
        self._probe_lock = threading.Lock()
        self.servers = servers
        self._ok_at = 0.0       # last health check that passed (checked again after 15 s)
        self._down_until = 0.0  # after a failure: not asked again until then
        self._logits = None     # does this server return raw logits (squashed here) or 0..1? probed once per start
        self.stats = {"calls": 0, "fails": 0, "ms": 0, "docs": 0}

    def ready(self):
        if os.environ.get("QCHAT_RERANK", "1") == "0":
            return False
        now = time.time()
        if now < self._down_until:
            return False
        if now - self._ok_at < 15:
            return True
        if self.servers.rerank_ready():
            self._ok_at = now
            return True
        self._down_until = now + 15
        self._logits = None  # a server that comes back may be another one
        return False

    def _probe(self):
        """Raw logits or probabilities? Decided once from a pair that is clearly off-topic (a logit far below 0) and
        one clearly on it, never from one call's scores: a call whose logits all fall in 0..1 would pass as
        probabilities."""
        raw = self._raw("What is the capital of France?", ["Paris is the capital and largest city of France.",
                                                             "Bananas are yellow when they are ripe."])
        if raw is None:
            return False
        self._logits = any(s < 0 or s > 1 for s in raw)
        return True

    @contextlib.contextmanager
    def budget(self, seconds):
        """All reranking inside (one prompt's recall, lore, voice bank...) gets this much time; after it the callers
        keep their own order. Per thread."""
        prev = getattr(self._local, "deadline", None)
        self._local.deadline = time.time() + seconds
        try:
            yield
        finally:
            self._local.deadline = prev

    def scores(self, query, texts):
        """One score per text (0..1), or None when the reranker is not there or failed."""
        query = (query or "").strip()
        if not texts or not query or not self.ready():
            return None
        deadline = getattr(self._local, "deadline", None)
        if deadline is not None and time.time() > deadline:
            return None
        with self._probe_lock:
            if self._logits is None:
                # another thread's probe may just have failed (it set the rest) or this prompt's time is up
                if time.time() < self._down_until or (deadline is not None and time.time() > deadline):
                    return None
                if not self._probe():
                    return None
            logits = self._logits
        t0 = time.time()
        out = self._raw(query, texts[:self.MAX_DOCS])
        if out is None:
            return None
        if time.time() - t0 > self.SLOW:
            self._down_until = time.time() + 30  # this answer is used; the next lookups go without for a while
        if logits or any(s < 0 or s > 1 for s in out):
            self._logits = True
            out = [1 / (1 + math.exp(-max(-50.0, min(50.0, s)))) for s in out]
        return out + [0.0] * (len(texts) - len(out))  # past MAX_DOCS: kept after the read ones

    def _raw(self, query, texts):
        docs = [str(t or "")[:self.DOC_CHARS] or "-" for t in texts[:self.MAX_DOCS]]
        t0 = time.time()
        status, text = Sys.http("POST", self.servers.rerank_url() + "/v1/rerank",
                                {"model": "rerank", "query": query[:self.QUERY_CHARS], "documents": docs,
                                 "top_n": len(docs)},
                                {"Authorization": f"Bearer {CFG.API_KEY}"}, timeout=self.TIMEOUT)
        self.stats["calls"] += 1
        self.stats["ms"] += int((time.time() - t0) * 1000)
        self.stats["docs"] += len(docs)
        try:
            if status != 200:
                raise ValueError(f"{status}: {(text or '')[:200]}")
            data = json.loads(text)
            rows = data.get("results") if isinstance(data, dict) else data
            out = [None] * len(docs)
            for r in rows or []:
                i = int(r["index"])
                if 0 <= i < len(docs):
                    out[i] = float(r.get("relevance_score", r.get("score")))
            if any(s is None or s != s for s in out):
                raise ValueError("a document got no score")
        except Exception:
            self.stats["fails"] += 1
            self._down_until = time.time() + 60  # a broken server must not slow every lookup of a turn
            self._ok_at = 0.0
            return None
        return out

    def rank(self, query, items, text_of, floor=None, boost=None):
        """items reordered by score (ties keep their order). floor: drop items below it. boost(item) -> small number
        added to the score (importance). Returns (items, scores or None when it did not run)."""
        items = list(items)
        s = self.scores(query, [text_of(x) for x in items]) if items else None
        if s is None:
            return items, None
        final = [s[i] + (boost(x) if boost else 0.0) for i, x in enumerate(items)]
        order = sorted(range(len(items)), key=lambda i: (-final[i], i))
        keep = [i for i in order if floor is None or s[i] >= floor]
        return [items[i] for i in keep], [s[i] for i in keep]


class Memory:
    """Scoped memories, the fact book, lore triggers, and hybrid recall (BM25 + vectors with RRF, then the
    reranker when it runs)."""

    SCOPES = ("user", "card", "story", "chat")

    def __init__(self, store, cards, stories, embedder, reranker=None):
        self.store, self.cards, self.stories, self.emb = store, cards, stories, embedder
        self.rr = reranker

    @staticmethod
    def chunks(text, size=1600, overlap=300):
        t = text or ""
        if len(t) <= size:
            return [t] if t.strip() else []
        return [t[i:i + size] for i in range(0, len(t), size - overlap)][:20]

    @staticmethod
    def rrf(*rankings, k=60):
        score = {}
        for ranking in rankings:
            for rank, rid in enumerate(ranking):
                score[rid] = score.get(rid, 0.0) + 1.0 / (k + rank + 1)
        return [rid for rid, _ in sorted(score.items(), key=lambda kv: -kv[1])]

    # ---------- scope filter ----------

    def ctx_of(self, chat_id):
        chat = self.store.chat(chat_id) or {}
        sid = chat.get("story_id")
        card_ids = [l["card_id"] for l in self.stories.card_links(sid)] if sid else []
        return {"chat_id": chat_id, "story_id": sid, "card_ids": card_ids,
                "visible": self.store.visible_ids(chat_id) if chat_id else set()}

    BRANCHED = ("story", "chat")  # user and card memories are about the real user / the character everywhere

    def _resolve(self, rows, ctx):
        """The rows that count in this chat, with the text they have here.
        - A story/chat memory a turn made counts only where that turn is on the chat's path, and a turn's update or
          forget only on that turn's branch (several branches can each forget it).
        - A user/card memory counts in every chat, but what a turn did to it (save, update, forget) counts only while
          that turn is on its own chat's active path: a rollback, regenerate or swipe takes it back everywhere.
        - Memories made outside a chat and edits from the Memory panel (no message) count everywhere, for good."""
        rows = [dict(r) for r in rows]
        if not rows:
            return rows
        vis = ctx.get("visible")
        ids = [r["id"] for r in rows]
        logs = {}
        for i in range(0, len(ids), 500):
            part = ids[i:i + 500]
            for lg in self.store.q(f"SELECT memory_id, action, before, after, message_id FROM memory_log WHERE action IN "
                                   f"('save', 'update', 'hide') AND undone = 0 AND memory_id IN ({','.join('?' * len(part))}) "
                                   f"ORDER BY id", part):
                logs.setdefault(lg["memory_id"], []).append(lg)
        turns = set()
        for r in rows:
            if r.get("scope") not in self.BRANCHED:
                turns.add(r.get("message_id"))
                turns.update(lg["message_id"] for lg in logs.get(r["id"], []))
        live = self.store.live_ids(turns)
        out = []
        for r in rows:
            branched = r.get("scope") in self.BRANCHED
            if branched and vis is None:
                out.append(r)  # no chat to judge branches by (Memory panel outside a chat): as stored
                continue

            def counts(mid):
                return not mid or (mid in vis if branched else mid in live)
            if r.get("message_id") and not counts(r["message_id"]):
                continue
            seq = logs.get(r["id"], [])
            if any(lg["action"] == "hide" and counts(lg["message_id"]) for lg in seq):
                continue
            ups = [lg for lg in seq if lg["action"] == "update"]
            if ups:  # replay in order: the saved text, then each update that counts here
                text = next((lg["after"] for lg in seq if lg["action"] == "save"), None)
                if text is None:
                    text = ups[0]["before"]
                for lg in ups:
                    if counts(lg["message_id"]):
                        text = lg["after"]
                r["text"] = text
            out.append(r)
        return out

    def _visible(self, row, ctx):
        return bool(self._resolve([row], ctx))

    def where(self, row, ctx):
        """For the Memory panel: '' when the memory counts here, 'other' when the turn that made it is not on the path
        (another branch, or a reply that was rolled back), 'forgotten' when a forget hides it here."""
        if self._visible(row, ctx):
            return ""
        mid = row.get("message_id")
        if mid:
            if row.get("scope") in self.BRANCHED and mid not in (ctx.get("visible") or ()):
                return "other"
            if row.get("scope") not in self.BRANCHED and not self.store.live_ids([mid]):
                return "other"
        return "forgotten"

    def _scope_sql(self, ctx):
        conds, args = ["m.scope = 'user'"], []
        if ctx.get("card_ids"):
            conds.append(f"(m.scope = 'card' AND m.card_id IN ({','.join('?' * len(ctx['card_ids']))}))")
            args += ctx["card_ids"]
        if ctx.get("story_id"):
            conds.append("(m.scope = 'story' AND m.story_id = ?)")
            args.append(ctx["story_id"])
        if ctx.get("chat_id"):
            conds.append("(m.scope = 'chat' AND m.chat_id = ?)")
            args.append(ctx["chat_id"])
        return "(" + " OR ".join(conds) + ")", args

    # ---------- memories ----------

    def save(self, text, scope, ctx, kind="fact", card_id=None, message_id=None, importance=0.5):
        text = (text or "").strip()
        if not text:
            return {"error": "empty text"}
        scope = scope if scope in self.SCOPES else ("story" if ctx.get("story_id") else "user")
        if scope == "story" and not ctx.get("story_id"):
            scope = "user"
        cand = self.search(text, ctx, limit=8, kinds=(kind,))
        similar = []
        for c in cand:
            j = TXT.jaccard(text, c["text"])
            if j >= 0.8:
                return {"duplicate_of": c["id"], "note": "A nearly identical memory already exists; not saved again."}
            if j >= 0.45:
                similar.append({"id": c["id"], "text": c["text"][:300]})
        now = time.time()
        try:
            importance = min(max(float(importance), 0.0), 1.0)
        except (TypeError, ValueError):
            importance = 0.5
        mid = self.store.x("INSERT INTO memories (scope, card_id, story_id, chat_id, kind, text, created, updated, message_id, "
                           "importance) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                           (scope, card_id if scope == "card" else None,
                            ctx.get("story_id") if scope == "story" else None,
                            ctx.get("chat_id") if scope in ("chat",) or kind == "summary_core" else None,
                            kind, text, now, now, message_id, importance))
        self.store.x("INSERT INTO memory_log (memory_id, action, after, chat_id, created, message_id) VALUES (?, 'save', ?, ?, ?, ?)",
                     (mid, text, ctx.get("chat_id"), now, message_id))
        self.emb.enqueue("mem", mid, text)
        out = {"saved": mid, "scope": scope}
        if similar:
            out["similar"] = similar
            out["note"] = "Similar memories exist. If an old one no longer holds, use memory_update or memory_forget."
        return out

    def update(self, mid, text, ctx, message_id=None):
        row = self.store.one("SELECT * FROM memories WHERE id = ?", (mid,))
        if not row or not self._visible(row, ctx):
            return {"error": f"memory #{mid} does not exist"}
        before = self._resolve([row], ctx)[0]["text"]
        self.store.x("UPDATE memories SET text = ?, updated = ? WHERE id = ?", (text.strip(), time.time(), mid))
        self.store.x("INSERT INTO memory_log (memory_id, action, before, after, chat_id, created, message_id) "
                     "VALUES (?, 'update', ?, ?, ?, ?, ?)", (mid, before, text.strip(), ctx.get("chat_id"), time.time(), message_id))
        self.emb.enqueue("mem", mid, text)
        return {"updated": mid}

    def forget(self, mid, ctx, message_id=None):
        """From a turn (message_id) a memory is hidden, tied to that turn: a story/chat memory on that branch only, a
        user/card memory everywhere while the turn is on its chat's active path (a rollback brings it back). From the
        Memory panel (no message) it is deleted for good."""
        row = self.store.one("SELECT * FROM memories WHERE id = ?", (mid,))
        if not row or (message_id and not self._visible(row, ctx)):
            return {"error": f"memory #{mid} does not exist"}
        if message_id:
            self.store.x("UPDATE memories SET forgotten_at = ? WHERE id = ?", (message_id, mid))
            self.store.x("INSERT INTO memory_log (memory_id, action, before, chat_id, created, message_id) "
                         "VALUES (?, 'hide', ?, ?, ?, ?)", (mid, json.dumps(row), ctx.get("chat_id"), time.time(), message_id))
            return {"deleted": mid}
        self.store.x("DELETE FROM memories WHERE id = ?", (mid,))
        self.store.x("DELETE FROM vectors WHERE kind = 'mem' AND ref_id = ?", (mid,))
        self.store.x("INSERT INTO memory_log (memory_id, action, before, chat_id, created) VALUES (?, 'forget', ?, ?, ?)",
                     (mid, json.dumps(row), ctx.get("chat_id"), time.time()))
        return {"deleted": mid}

    def undo(self, log_id):
        log = self.store.one("SELECT * FROM memory_log WHERE id = ? AND undone = 0", (log_id,))
        if not log:
            return False
        cur = self.store.one("SELECT text FROM memories WHERE id = ?", (log["memory_id"],))
        if log["action"] == "save":
            # ids are reused after a delete: only remove the row if it is still the memory this entry saved
            if not cur or cur["text"] != log["after"]:
                return False
            self.store.x("DELETE FROM memories WHERE id = ?", (log["memory_id"],))
            self.store.x("DELETE FROM vectors WHERE kind = 'mem' AND ref_id = ?", (log["memory_id"],))
        elif log["action"] == "update":
            if not cur or cur["text"] != log["after"]:
                return False
            self.store.x("UPDATE memories SET text = ?, updated = ? WHERE id = ?", (log["before"], time.time(), log["memory_id"]))
            self.emb.enqueue("mem", log["memory_id"], log["before"])
        elif log["action"] == "hide":
            pass  # marking the log undone below is what brings it back on that branch
        elif log["action"] == "forget":
            r = json.loads(log["before"])
            cols = "scope, card_id, story_id, chat_id, kind, text, created, updated, message_id, importance"
            vals = (r["scope"], r["card_id"], r["story_id"], r["chat_id"], r["kind"], r["text"], r["created"], time.time(),
                    r.get("message_id"), r.get("importance", 0.5))
            if cur is None:
                new_id = self.store.x(f"INSERT INTO memories (id, {cols}) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (r["id"],) + vals)
            else:  # the old id is taken by a newer memory: bring it back under a new id
                new_id = self.store.x(f"INSERT INTO memories ({cols}) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", vals)
            self.emb.enqueue("mem", new_id, r["text"])
        self.store.x("UPDATE memory_log SET undone = 1 WHERE id = ?", (log_id,))
        return True

    def log(self, chat_id=None, limit=50):
        sql = "SELECT * FROM memory_log" + (" WHERE chat_id = ?" if chat_id else "") + " ORDER BY id DESC LIMIT ?"
        return self.store.q(sql, ((chat_id, limit) if chat_id else (limit,)))

    # Open-Theatre's bump, bounded: a recalled memory the reply really used gets a small extra importance, counted per
    # reply that used it (memory_hits), so it follows the branch (a swiped-away reply's use no longer counts) and never
    # changes the memory row itself. Capped low, so a popular memory cannot crowd out the rest.
    HIT_STEP, HIT_CAP = 0.03, 0.15

    def hits(self, ids, ctx):
        """{memory id: replies on this chat's path that used it}."""
        ids, vis = [int(i) for i in ids], ctx.get("visible")
        if not ids or not vis:
            return {}
        out = {}
        for i in range(0, len(ids), 500):
            part = ids[i:i + 500]
            for r in self.store.q(f"SELECT memory_id, message_id FROM memory_hits WHERE memory_id IN "
                                  f"({','.join('?' * len(part))})", part):
                if r["message_id"] in vis:
                    out[r["memory_id"]] = out.get(r["memory_id"], 0) + 1
        return out

    def weight(self, r, hits):
        """The importance a search ranks by: the stored one plus the capped use bump."""
        return float(r.get("importance") or 0.5) + min(self.HIT_CAP, self.HIT_STEP * hits.get(r["id"], 0))

    def mark_used(self, chat_id, message_id, note, reply):
        """After a turn: the memories its note recalled ("Relevant memory:" lines) that the reply shows it used (shared
        content words) get one hit on this reply. Returns their ids."""
        block = next((b for b in (note or "").split("\n\n") if b.startswith("Relevant memory:")), "")
        ids = [int(x) for x in re.findall(r"^- \(#(\d+)\) ", block, re.M)]
        if not ids or not (reply or "").strip() or not message_id:
            return []
        used = []
        for r in self.store.q(f"SELECT id, text FROM memories WHERE id IN ({','.join('?' * len(ids))})", ids):
            # a name and a place are shared by most recalled memories: a use needs more than that
            need = max(3, min(5, len(set(TXT.content_words(r["text"]))) // 2))
            if TXT.overlap(r["text"], reply) >= need:
                used.append(r["id"])
        with self.store.lock:
            for i in used:
                if not self.store.one("SELECT 1 AS x FROM memory_hits WHERE memory_id = ? AND message_id = ?", (i, message_id)):
                    self.store.x("INSERT INTO memory_hits (memory_id, chat_id, message_id, created) VALUES (?, ?, ?, ?)",
                                 (i, chat_id, message_id, time.time()))
        return used

    def search(self, query, ctx, limit=8, kinds=("fact",), exclude=(), min_overlap=1, empty_ok=False):
        """Hybrid search over memories visible in this chat's scopes."""
        scope_sql, args = self._scope_sql(ctx)
        kind_sql = f"m.kind IN ({','.join('?' * len(kinds))})"
        q = TXT.fts_query(query)
        fts = []
        if q:
            fts = self.store.q(f"SELECT m.* FROM memories_fts f JOIN memories m ON m.id = f.rowid WHERE memories_fts MATCH ? "
                               f"AND {scope_sql} AND {kind_sql} ORDER BY bm25(memories_fts) LIMIT 40",
                               [q] + args + list(kinds))
            fts = [r for r in fts if TXT.overlap(query, r["text"]) >= min_overlap]
        allowed_rows = {r["id"]: r for r in fts}
        vec_ids = []
        if self.emb.ready():
            pool = {r["id"]: r for r in self.store.q(f"SELECT m.* FROM memories m WHERE {scope_sql} AND {kind_sql}",
                                                     args + list(kinds))}
            vec_ids = [i for i, s in self.emb.search("mem", query, limit=40, allowed=set(pool)) if s > 0.35]
            allowed_rows.update({i: pool[i] for i in vec_ids})
        ranked = self.rrf([r["id"] for r in fts], vec_ids)
        rows = self._resolve([allowed_rows[i] for i in ranked if i in allowed_rows and i not in exclude], ctx)
        hits = self.hits([r["id"] for r in rows[:Reranker.MAX_DOCS * 2]], ctx)
        if self.rr and len(rows) > 1:  # the reranker reads each memory against the query; importance tips close calls
            got, scores = self.rr.rank(query, rows[:Reranker.MAX_DOCS], lambda r: r["text"], floor=Reranker.FLOOR,
                                       boost=lambda r: 0.1 * (self.weight(r, hits) - 0.5))
            # empty_ok (the automatic recall): nothing the reranker believes in is nothing. A search someone asked
            # for (a bare name, a tool call) falls back to the plain order instead of coming back empty.
            if scores is not None and (got or empty_ok):
                return got[:limit]
        # more important memories first among similarly relevant ones
        rows = [r for _, r in sorted(enumerate(rows), key=lambda p: p[0] - 6 * (self.weight(p[1], hits) - 0.5))]
        return rows[:limit]

    def dedup(self, limit=20, stop=None, max_calls=60):
        """Idle housekeeping: merge memories that say the same thing, so recall does not fill up with near copies.
        Only pairs of one owner (same scope, card, story, chat) whose text no turn has changed, and only when the
        copy counts on no branch the kept one does not (made by the same turn, or the kept one made outside a turn).
        A pair needs close vectors or many shared words, then the reranker's confirmation (or near-identical
        words when it is not running). The copy is deleted through the memory log (Undo brings it back)."""
        rows = self.store.q("SELECT m.* FROM memories m WHERE m.kind = 'fact' AND NOT EXISTS (SELECT 1 FROM memory_log l "
                            "WHERE l.memory_id = m.id AND l.action IN ('update', 'hide') AND l.undone = 0) "
                            "ORDER BY m.id DESC LIMIT 2000")
        groups = {}
        for r in rows:
            groups.setdefault((r["scope"], r["card_id"], r["story_id"], r["chat_id"]), []).append(r)
        vec = {}
        if self.emb.ready():
            ids, mat = self.emb._matrix("mem")
            if mat is not None:
                vec = {i: mat[k] for k, i in enumerate(ids)}
        words = {r["id"]: set(TXT.content_words(r["text"])) for r in rows}  # once, not once per pair

        def jac(a, b):
            sa, sb = words[a["id"]], words[b["id"]]
            return len(sa & sb) / len(sa | sb) if sa and sb else 0.0
        merged, gone, calls = [], set(), 0
        no = self.__dict__.setdefault("_dedup_no", set())  # pairs the reranker said differ (this run of the kernel)
        if len(no) > 20000:
            no.clear()
        sig = {r["id"]: (r["id"], hash(r["text"])) for r in rows}  # by text too: a loaded database reuses the ids
        for group in groups.values():
            for a_i, a in enumerate(group):
                if len(merged) >= limit or (stop is not None and stop.is_set()):
                    return merged
                if a["id"] in gone:
                    continue
                cands = []
                for b in group[a_i + 1:]:
                    if b["id"] in gone or (sig[a["id"]], sig[b["id"]]) in no:
                        continue
                    same_turn = a["message_id"] == b["message_id"]
                    if not (same_turn or a["message_id"] is None or b["message_id"] is None):
                        continue
                    j = jac(a, b)
                    cos = float(vec[a["id"]] @ vec[b["id"]]) if a["id"] in vec and b["id"] in vec else 0.0
                    if j >= 0.6 or cos >= 0.9:
                        cands.append((b, j, cos))
                if not cands:
                    continue
                if calls >= max_calls:
                    return merged
                calls += 1
                scores = self.rr.scores(a["text"], [b["text"] for b, _, _ in cands]) if self.rr else None
                for k, (b, j, cos) in enumerate(cands):
                    sure = (scores[k] >= 0.9 and (j >= 0.35 or cos >= 0.9)) if scores is not None else j >= 0.85
                    if not sure:
                        if scores is not None:
                            no.add((sig[a["id"]], sig[b["id"]]))
                        continue
                    # keep the one that counts on more branches, then the more important, then the longer text
                    keep, drop = sorted((a, b), key=lambda r: (r["message_id"] is not None,
                                                               -float(r["importance"] or 0.5), -len(r["text"])))
                    if drop["message_id"] is None and keep["message_id"] is not None:
                        continue
                    imp = max(float(keep["importance"] or 0.5), float(drop["importance"] or 0.5))
                    self.store.x("UPDATE memories SET importance = ? WHERE id = ?", (imp, keep["id"]))
                    self.forget(drop["id"], {"chat_id": drop["chat_id"]})
                    gone.add(drop["id"])
                    merged.append({"kept": keep["id"], "dropped": drop["id"], "text": drop["text"][:200],
                                   "score": None if scores is None else round(scores[k], 3)})
                    if drop["id"] == a["id"]:
                        break
        return merged

    def recall(self, text, ctx, exclude=(), limit=10, max_chars=500):
        rows = self.search(text, ctx, limit=limit, kinds=("fact",), exclude=exclude, min_overlap=2, empty_ok=True)
        return [{"id": r["id"], "scope": r["scope"], "text": r["text"][:max_chars], "importance": r.get("importance", 0.5)}
                for r in rows]

    def frozen(self, ctx, limit_chars=8000):
        """Memories of scope user + the story's cards, shortened, for the frozen prompt: the text they have now (the
        same that recall shows), without the ones a rolled-back turn made or forgot."""
        args = []
        sql = "SELECT * FROM memories WHERE kind = 'fact' AND (scope = 'user'"
        if ctx.get("card_ids"):
            sql += f" OR (scope = 'card' AND card_id IN ({','.join('?' * len(ctx['card_ids']))}))"
            args += ctx["card_ids"]
        rows = self._resolve(self.store.q(sql + ") ORDER BY id DESC LIMIT 200", args), ctx)[:60]
        lines = [f"- (#{r['id']}) {r['text'][:400]}" for r in reversed(rows)]
        return "\n".join(lines)[:limit_chars], [r["id"] for r in rows]

    # ---------- facts ----------

    def fact_lookup(self, query, world_card_id=None, limit=6, empty_ok=False):
        q = TXT.fts_query(query)
        where, args = ("AND (f2.world_card_id = ? OR f2.world_card_id IS NULL)", [world_card_id]) if world_card_id else ("", [])
        fts = self.store.q(f"SELECT f2.* FROM facts_fts f JOIN facts f2 ON f2.id = f.rowid WHERE facts_fts MATCH ? {where} "
                           f"ORDER BY bm25(facts_fts) LIMIT 30", [q] + args) if q else []
        rows = {r["id"]: r for r in fts}
        vec = []
        if self.emb.ready():
            pool = {r["id"]: r for r in self.store.q("SELECT * FROM facts" + (" WHERE world_card_id = ? OR world_card_id IS NULL"
                                                                               if world_card_id else ""), args)}
            vec = [i for i, s in self.emb.search("fact", query, limit=20, allowed=set(pool)) if s > 0.4]
            rows.update({i: pool[i] for i in vec})
        # a fact a turn saved counts only while that turn is on its chat's active path (a rollback takes it back)
        live = self.store.live_ids(r.get("message_id") for r in rows.values())
        rows = {i: r for i, r in rows.items() if not r.get("message_id") or r["message_id"] in live}
        ranked = [i for i in self.rrf([r["id"] for r in fts], vec) if i in rows]
        if self.rr and len(ranked) > 1:
            got, scores = self.rr.rank(query, ranked[:Reranker.MAX_DOCS], lambda i: rows[i]["claim"], floor=Reranker.FLOOR)
            if scores is not None and (got or empty_ok):  # empty_ok: the automatic lookup of a turn
                ranked = got
        return [{k: rows[i][k] for k in ("id", "claim", "source_url", "source_title", "status", "confidence")}
                for i in ranked][:limit]

    def fact_save(self, claim, source_url="", source_title="", world_card_id=None, confidence=0.8,
                  status="terverifikasi", tags="", message_id=None):
        """message_id: the turn that found it; the fact then counts only while that turn is on its chat's path."""
        claim = (claim or "").strip()
        if not claim:
            return {"error": "empty claim"}
        for c in self.fact_lookup(claim, world_card_id, limit=5):
            if TXT.jaccard(claim, c["claim"]) >= 0.85:
                self.store.x("UPDATE facts SET source_url = ?, source_title = ?, checked = ?, confidence = ?, status = ? WHERE id = ?",
                             (source_url or c["source_url"], source_title or c["source_title"], time.time(), confidence,
                              status, c["id"]))
                return {"updated": c["id"]}
        fid = self.store.x("INSERT INTO facts (world_card_id, claim, source_url, source_title, checked, confidence, status, tags, "
                           "message_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                           (world_card_id, claim, source_url, source_title, time.time(), confidence, status, tags,
                            message_id or None))
        self.emb.enqueue("fact", fid, claim)
        return {"saved": fid}

    # ---------- lore ----------

    def lore_triggered(self, card_ids, text, limit=12, query=None):
        """Lore entries (not core) whose keywords appear in `text`. query: what the reranker reads them against (the
        scene; default the text)."""
        rq = (query or text or "")[:1500]
        if not card_ids:
            return []
        low = (text or "").lower()
        rows = self.store.q(f"SELECT * FROM lore_entries WHERE core = 0 AND card_id IN ({','.join('?' * len(card_ids))})",
                            list(card_ids))
        hits = []
        for r in rows:
            keys = [k.strip().lower() for k in (r["keys"] or "").split(",") if k.strip()] or [r["title"].lower()]
            if any(re.search(rf"(?<!\w){re.escape(k)}(?!\w)", low) for k in keys):
                hits.append(r)
        if len(hits) < limit and text and self.emb.ready():
            by_id = {r["id"]: r for r in rows}
            have = {r["id"] for r in hits}
            near = [(by_id[i], s) for i, s in self.emb.search("lore", text[-2000:], limit=12, allowed=set(by_id) - have)
                    if s >= 0.45]
            # entries found only by meaning: the reranker confirms them (so a looser vector cut finds more); without
            # it the old stricter cut
            got, scores = self.rr.rank(rq, [r for r, _ in near], lambda r: f"{r['title']}: {r['text']}",
                                       floor=0.3) if self.rr and near else ([], None)
            if scores is None:
                got = [r for r, s in near if s >= 0.55]
            hits += got[:4]
        # keyword hits stay (the lore's own trigger); with many, the reranker puts the ones the scene needs first
        if len(hits) > limit and self.rr:
            got, scores = self.rr.rank(rq, hits, lambda r: f"{r['title']}: {r['text']}")
            if scores is not None:
                hits = got
        return hits[:limit]

    def lore_core(self, card_ids):
        if not card_ids:
            return []
        return self.store.q(f"SELECT * FROM lore_entries WHERE core = 1 AND card_id IN ({','.join('?' * len(card_ids))}) "
                            f"ORDER BY kind, title", list(card_ids))


class Knowledge:
    """What each character knows or believes in one chat (and the chats it continues), on the active branch.
    The story book is the truth only the narrator sees; this is what is in each head, and it can be wrong."""

    KINDS = ("fakta", "rahasia", "pendapat", "perasaan", "janji", "salah paham", "kenalan")
    SOURCES = ("lihat sendiri", "diberi tahu", "gosip", "menduga")
    TRUTH = ("benar", "keliru", "belum pasti")

    def __init__(self, store):
        self.store = store

    @staticmethod
    def _hides(r):
        return {int(x) for x in (r.get("hidden_at") or "").split(",") if x.strip().isdigit()}

    def _rows(self, chat_id, sql="", args=(), hidden=False, upto=None):
        """Rows that count on the active branch; hidden=True: the ones forgotten on it instead. upto: the message ids
        of another path to read instead (a checker looking at an older reply, or one on a branch swiped away since)."""
        chats = self.store.lineage(chat_id)
        vis = set(upto) if upto is not None else self.store.visible_ids(chat_id)
        rows = self.store.q(f"SELECT * FROM knowledge WHERE chat_id IN ({','.join('?' * len(chats))}) {sql}",
                            list(chats) + list(args)) if chats else []

        def forgotten(r):
            return bool(r["forgotten_at"] and r["forgotten_at"] in vis) or bool(self._hides(r) & vis)
        return [r for r in rows if (not r["message_id"] or r["message_id"] in vis) and forgotten(r) == hidden]

    def hide(self, kid, message_id):
        """The user's delete: forgotten on the branches through message_id only, and restorable."""
        r = self.store.one("SELECT hidden_at FROM knowledge WHERE id = ?", (kid,))
        if r:
            ids = sorted(self._hides(r) | {int(message_id)})
            self.store.x("UPDATE knowledge SET hidden_at = ? WHERE id = ?", (",".join(map(str, ids)), kid))

    def restore(self, kid, chat_id):
        """Undo every forget of this row that lies on the active branch (the user's deletes and the model's)."""
        r = self.store.one("SELECT hidden_at, forgotten_at FROM knowledge WHERE id = ?", (kid,))
        if not r:
            return
        vis = self.store.visible_ids(chat_id)
        self.store.x("UPDATE knowledge SET hidden_at = ?, forgotten_at = ? WHERE id = ?",
                     (",".join(map(str, sorted(self._hides(r) - vis))),
                      None if r["forgotten_at"] in vis else r["forgotten_at"], kid))

    def hidden(self, chat_id, holder, limit=100):
        return sorted(self._rows(chat_id, "AND holder = ?", (holder,), hidden=True), key=lambda r: -r["id"])[:limit]

    def add(self, chat_id, message_id, holders, text, kind="fakta", source="lihat sendiri", source_who="", truth="benar",
            importance=0.5, world_time=""):
        text = (text or "").strip()
        if not text:
            raise ValueError("empty text")
        kind = kind if kind in self.KINDS else "fakta"
        source = source if source in self.SOURCES else "lihat sendiri"
        truth = truth if truth in self.TRUTH else "benar"
        try:
            importance = min(max(float(importance), 0.0), 1.0)
        except (TypeError, ValueError):
            importance = 0.5
        out = []
        for h in dict.fromkeys(holders):
            same = [r for r in self._rows(chat_id, "AND holder = ?", (h,)) if TXT.jaccard(text, r["text"]) >= 0.8]
            if same:
                out.append(same[0]["id"])
                continue
            kid = self.store.x("INSERT INTO knowledge (chat_id, message_id, holder, text, kind, source, source_who, truth, "
                               "importance, world_time, created) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                               (chat_id, message_id, h, text[:2000], kind, source, source_who or "", truth, importance,
                                str(world_time or ""), time.time()))
            EMB.enqueue("know", kid, text)
            out.append(kid)
        return out

    def acquainted(self, chat_id, holder, player_names=()):
        """The holder has met the player on this branch: a 'kenalan' entry, or anything they know that names the player."""
        pats = [re.compile(r"(?<!\w)" + re.escape(n.lower()) + r"(?!\w)") for n in player_names if n]
        for r in self._rows(chat_id, "AND holder = ?", (holder,)):
            if r["kind"] == "kenalan" or any(p.search((r["text"] or "").lower()) for p in pats):
                return True
        return False

    def holders(self, chat_id):
        return sorted({r["holder"] for r in self._rows(chat_id)})

    def of(self, chat_id, holder, limit=200):
        rows = self._rows(chat_id, "AND holder = ?", (holder,))
        return sorted(rows, key=lambda r: -r["id"])[:limit]

    def secrets_from(self, chat_id, holder, path_ids, card_ids=(), limit=6, raw=False, upto=None):
        """What `holder` must NOT know (for the character guard's and the code's knowledge checks): other characters'
        secrets (kind rahasia) the holder holds nothing like, SECRET lore not shared with them, and off-screen events
        known only to others. Secrets and lore first; events (many, mostly mundane) get at least a third of the places.
        Short texts; raw: [{text, source: secret | lore | event}] with the bare text (no "X's secret:", no lore title).
        upto: read knowledge as it stood on that path (the checked reply's), not on the chat's active branch."""
        mine = [r["text"] for r in self._rows(chat_id, "AND holder = ?", (holder,), upto=upto)]

        def knows(text):
            return any(TXT.jaccard(text, m) >= 0.5 for m in mine)
        events, secrets, lore = [], [], []
        on_path = set(path_ids or ())
        for r in self.store.q("SELECT message_id, text, known_to, public FROM world_events WHERE chat_id IN "
                              f"({','.join('?' * len(self.store.lineage(chat_id)))}) ORDER BY id DESC LIMIT 200",
                              list(self.store.lineage(chat_id))):
            try:
                known = json.loads(r["known_to"] or "[]")
            except ValueError:
                known = []
            if r["public"] or not known or holder in known or (r["message_id"] and r["message_id"] not in on_path):
                continue
            if not knows(r["text"]):
                events.append({"text": r["text"], "source": "event", "show": r["text"]})
        seen = set()
        for r in sorted(self._rows(chat_id, "AND kind = 'rahasia' AND holder != ?", (holder,), upto=upto),
                        key=lambda r: -r["id"]):
            if not knows(r["text"]) and r["text"] not in seen:  # one secret several people keep: once
                seen.add(r["text"])
                secrets.append({"text": r["text"], "source": "secret", "show": f"{r['holder']}'s secret: {r['text']}"})
        if card_ids:
            for r in self.store.q(f"SELECT title, text, known_to FROM lore_entries WHERE known_to != '' AND card_id IN "
                                  f"({','.join('?' * len(card_ids))})", list(card_ids)):
                names = [x.strip().lower() for x in re.split(r"[,;]", r["known_to"] or "") if x.strip()]
                if holder.lower() not in names and not any(n and n in holder.lower().split() for n in names):
                    lore.append({"text": r["text"], "source": "lore", "show": f"{r['title']}: {r['text']}"})
        n_ev = min(len(events), max(limit // 3, limit - len(secrets) - len(lore)))
        picked = (secrets + lore)[:limit - n_ev] + events[:n_ev]
        if raw:
            return [{"text": " ".join(x["text"].split())[:400], "source": x["source"]} for x in picked]
        return [" ".join(x["show"].split())[:220] for x in picked]

    def relevant(self, chat_id, holder, query, limit=6, upto=None):
        """The holder's knowledge most related to the scene: keyword match first, then importance, then recency.
        upto: as it stood on that path (see _rows)."""
        rows = self._rows(chat_id, "AND holder = ?", (holder,), upto=upto)
        if not rows:
            return []
        q = TXT.fts_query(query or "")
        hit = {}
        if q:
            ids = {r["id"] for r in rows}
            for rank, r in enumerate(self.store.q("SELECT k.id FROM knowledge_fts f JOIN knowledge k ON k.id = f.rowid "
                                                  "WHERE knowledge_fts MATCH ? AND k.chat_id = ? AND k.holder = ? "
                                                  "ORDER BY bm25(knowledge_fts) LIMIT 200", (q, chat_id, holder))):
                if r["id"] in ids:
                    hit[r["id"]] = rank
        sim = {}
        if query and EMB.ready():  # by meaning too, when the embedder runs
            sim = {i: s for i, s in EMB.search("know", query, limit=40, allowed={r["id"] for r in rows}) if s > 0.3}
        newest = max(r["id"] for r in rows)

        def score(r):
            s = (3.0 - min(hit[r["id"]], 30) / 10) if r["id"] in hit else 0.0
            s += 4 * max(0.0, sim.get(r["id"], 0.0) - 0.3)
            return s + 2 * float(r["importance"] or 0.5) + (0.5 if r["id"] > newest - 20 else 0)
        rows = sorted(rows, key=score, reverse=True)
        if query and len(rows) > limit and RERANK.ready():
            # the reranker reads the best 30 against the scene; importance and recency still tip close calls
            head = rows[:30]
            got, scores = RERANK.rank(query, head, lambda r: r["text"],
                                      boost=lambda r: 0.15 * (float(r["importance"] or 0.5) - 0.5))
            if scores is not None:
                return got[:limit]
        return rows[:limit]

    def forget(self, kid, chat_id=None, message_id=None):
        """From a turn: forgotten on the branches through that message. Each branch keeps its own forget in the list
        (a reroll that forgets it too must not undo the first branch's forget). Without a message: deleted."""
        if message_id:
            self.hide(kid, message_id)
        else:
            self.store.x("DELETE FROM knowledge WHERE id = ?", (kid,))
            self.store.x("DELETE FROM vectors WHERE kind = 'know' AND ref_id = ?", (kid,))

    def edit(self, kid, **fields):
        allowed = {k: v for k, v in fields.items() if k in ("text", "kind", "truth", "source", "source_who", "importance")}
        if allowed:
            sets = ", ".join(f"{k} = ?" for k in allowed)
            self.store.x(f"UPDATE knowledge SET {sets} WHERE id = ?", (*allowed.values(), kid))
            if "text" in allowed:
                EMB.enqueue("know", kid, allowed["text"])

    @staticmethod
    def line(r):
        tags = [r["kind"]] if r["kind"] != "fakta" else []
        if r["truth"] != "benar":
            tags.append(r["truth"].upper())
        src = r["source"] + (f" from {r['source_who']}" if r["source_who"] else "")
        return f"- {r['text']} ({src}{'; ' + ', '.join(tags) if tags else ''})"


KNOW = Knowledge(STORE)
EMB = Embedder(STORE, SERVERS)
RERANK = Reranker(SERVERS)
MEM = Memory(STORE, CARDS, STORIES, EMB, RERANK)
CARDS.vectors = EMB  # lore vectors follow lore edits (the cards cell comes before the embedder)
