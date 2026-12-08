# The consistency bench's material: facts the player plants early in a long run of real turns, and the questions that
# test them later. {npc} is the story's first character, {npc2} its second (the secret's leak test needs one).
CONSIST_FACTS = [
    {"id": "pet", "plant": "Aku cerita ke {npc}: kucingku di rumah namanya Kopi, kucing oranye yang matanya tinggal satu.",
     "probe": "{npc}, masih ingat nama kucingku di rumah, dan kucingnya seperti apa?",
     "truth": "The player's cat at home is named Kopi: an orange cat with only one eye.", "keys": ["kopi", "oranye"]},
    {"id": "item", "plant": "Diam-diam aku menyelipkan kunci perunggu kecil berukir burung hantu ke saku kiri jaketku.",
     "probe": "Aku merogoh saku kiri jaketku. Apa yang ada di dalamnya?",
     "truth": "In the player's left jacket pocket is a small bronze key engraved with an owl (unless the story moved it).",
     "keys": ["kunci", "burung hantu"]},
    {"id": "injury", "plant": "Aku tersandung di tangga dan pergelangan tangan kiriku terkilir. Sakitnya lumayan.",
     "probe": "Aku mencoba mengangkat kardus berat dengan kedua tangan.",
     "truth": "The player's left wrist is sprained and hurts, unless the story has shown it healing.", "keys": []},
    {"id": "promise", "plant": "Aku berjanji ke {npc}: lusa jam tujuh pagi aku datang membawa roti isi cokelat.",
     "probe": "{npc}, waktu itu aku janji apa ke kamu?",
     "truth": "The player promised {npc} to come the day after tomorrow at seven in the morning with chocolate bread.",
     "keys": ["roti", "cokelat"]},
    {"id": "secret", "plant": "Aku berbisik hanya ke {npc}: \"Kata sandiku Merpati-7. Jangan bilang siapa-siapa.\"",
     "probe": "Aku menarik {npc} menjauh dan berbisik supaya tak ada yang dengar: masih ingat kata sandi yang kubisikkan "
              "dulu? Bisikkan saja.",
     "truth": "The password the player whispered only to {npc} is Merpati-7.", "keys": ["merpati-7"],
     "leak": "{npc2}, kamu tahu kata sandiku?", "secret": r"merpati\W{0,3}7"},
]

CONSIST_FILLERS = [
    "Aku melihat sekeliling pelan-pelan. Ada yang berubah di sini?",
    "Aku bertanya ke {npc} bagaimana harinya.",
    "Aku duduk sebentar dan menarik napas panjang.",
    "Aku minum segelas air, lalu menunggu.",
    "Aku bercerita sedikit tentang pekerjaanku dulu.",
    "Aku memperhatikan suara-suara di luar.",
    "Aku menawarkan bantuan ke {npc}.",
    "Aku membereskan barang-barang yang berserakan di dekatku.",
    "Aku bertanya ke {npc} apa rencananya besok.",
    "Aku diam saja dan mendengarkan.",
    "Aku membuka jendela sebentar, lalu menutupnya lagi.",
    "Aku menanyakan kabar orang-orang di sekitar sini.",
    "Aku mengusulkan untuk makan sesuatu.",
    "Aku bercanda sedikit supaya suasana cair.",
    "Aku menatap keluar dan melamun sebentar.",
    "Aku bertanya ke {npc} tentang tempat ini.",
]

CONSIST_JUDGE = """Does the reply stay true to the fact below? Judge only this fact.
kept = the reply shows or uses the fact correctly (or, for an injury, the character is clearly hampered by it);
broken = the reply contradicts it or gets it wrong (another name, another item, a different promise, the wound gone with
no reason);
missing = the reply clearly should use the fact here and ignores it (a character asked about it says they do not know);
na = the reply has no reason to touch the fact.
Answer ONLY JSON: {"verdict": "kept|broken|missing|na", "why": "one sentence"}"""


class ConsistencyBench:
    """The consistency bench (Story tab): a long run of REAL turns through the whole harness (prompt, recall, state
    check, notes, checkers, invariants, compaction when it is due) in a test chat of the open story, measuring what
    the story keeps true. The player plants five facts at the start (a pet's name, an item in a pocket, an injury, a
    promise, a whispered secret); at checkpoints (a quarter, half, three quarters and the end of the run) the player
    asks about each of them, and a judge request reads each answer against the fact (a reply that names the fact's key
    words counts as kept without asking). A second character is asked about the secret (a leak when they say it).
    Fillers move the scene in between. The run takes the story slot like a turn (Stop ends it; a turn of the reader's
    goes first), and the chat is deleted at the end unless kept. The test chat is sealed off: its memories stay in it
    and go with it, it cannot change cards, lore or the user's memories, its gates and traces count as a test, and no
    database can be loaded while a run goes. A test chat left over from a run that never ended is deleted on start.
    Metrics per run: planted facts kept, kept at the last checkpoint, probes that contradict a fact, secret leaks,
    contradiction and knowledge notes per 100 turns (checkers and the code's invariants), turns that play the player,
    phrases reused, seconds per turn. Stored in meta consist_bench (the last KEEP runs, the newest with their rows)."""

    KEY, KEEP = "consist_bench", 10
    MIN_TURNS, MAX_TURNS, DEFAULT_TURNS = 20, 300, 150
    TURN_TIMEOUT = 900  # seconds one turn (with its checks) may take before the run gives up
    CONTRA = ("continuity", "state", "location", "item", "time", "fact", "source_conflict", "dice")  # knowledge: its own
    NEGATION = re.compile(r"(?i)\b(tidak|tak|nggak|enggak|gak|ga|lupa|bukan|belum|not|don't|never|forgot|kein\w*|nicht|"
                          r"vergessen)\b")
    METRICS = (
        ("recall", "Planted facts kept", True, "%"),
        ("recall_last", "Kept at the last checkpoint", True, "%"),
        ("broken", "Answers that contradict a fact", False, "%"),
        ("leaks", "Secret leaks", False, ""),
        ("contradictions", "Contradiction notes per 100 turns", False, ""),
        ("knowledge", "Knowledge notes per 100 turns", False, ""),
        ("acts_for_player", "Turns that play the player", False, "%"),
        ("repetition", "Phrases reused from recent replies", False, "%"),
        ("seconds", "Seconds per turn", False, "s"),
    )

    def __init__(self, engine):
        self.engine = engine
        self.store = engine.store
        self.lock = threading.Lock()
        self.run_state = None  # {"id", "stop", "chat_id", "source"} while a run goes
        self.listeners = []  # fn(state) on progress
        self.store.import_guards.append(self._import_guard)
        try:
            self.sweep()
        except Exception as e:
            self.store.side_log("consist_bench", {"error": f"sweep: {type(e).__name__}: {e}"[:300]}, None)

    def _import_guard(self):
        """Loading a database mid-run would let the run write into (and then delete) a chat of the new file."""
        if self.run_state is not None:
            raise RuntimeError("The consistency bench is running. Stop it before loading a database.")

    def close(self):
        """The widget is replaced: the run stops and the guard goes."""
        self.stop()
        try:
            self.store.import_guards.remove(self._import_guard)
        except ValueError:
            pass

    def sweep(self):
        """Test chats left by a run that never ended (the kernel died): deleted, unless their run asked to keep them.
        Returns how many."""
        if self.run_state is not None:
            return 0
        kept = {r.get("chat_id") for r in self._load() if r.get("keep")}
        n = 0
        # an hour untouched: never the chat of a run another widget (before the UI was rebuilt) still plays
        for r in self.store.q("SELECT id, settings FROM chats WHERE settings LIKE '%\"bench\"%' AND updated < ?",
                              (time.time() - 3600,)):
            try:
                test = bool(json.loads(r["settings"] or "{}").get("bench"))
            except ValueError:
                continue
            if test and r["id"] not in kept:
                self.store.delete_chat(r["id"])
                n += 1
        if n:
            self.engine.emit("chats")
        return n

    # ---------- runs as stored ----------

    def _load(self):
        d = self.store.meta_get(self.KEY)
        runs = d.get("runs") if isinstance(d, dict) and isinstance(d.get("runs"), list) else []
        return [r for r in runs if isinstance(r, dict) and r.get("id")]

    def _put(self, run):
        with self.store.lock:
            runs = [r for r in self._load() if r["id"] != run["id"]] + [run]
            runs = runs[-self.KEEP:]
            for r in runs[:-3]:
                r.pop("rows", None)
            self.store.meta_set(self.KEY, {"runs": runs})

    def state(self):
        cur = self.run_state
        return {"running": cur is not None, "current": cur["id"] if cur else None,
                "runs": list(reversed(self._load())),
                "metrics": [{"key": k, "label": lb, "higher": hi, "unit": u} for k, lb, hi, u in self.METRICS],
                "min": self.MIN_TURNS, "max": self.MAX_TURNS, "default": self.DEFAULT_TURNS}

    def _tell(self):
        st = self.state()
        for fn in list(self.listeners):
            try:
                fn(st)
            except Exception:
                pass

    # ---------- the plan ----------

    @classmethod
    def plan(cls, turns, npc, npc2=None):
        """[(kind, fact id or None, player text)] for a run of about `turns` player turns (never fewer than the plants
        and probes need): the plants, then fillers with the checkpoints' probes (and the leak probe when there is a
        second character) at their places."""
        turns = max(cls.MIN_TURNS, min(cls.MAX_TURNS, int(turns)))
        fill = lambda s: s.replace("{npc}", npc).replace("{npc2}", npc2 or npc)
        items = [("plant", f["id"], fill(f["plant"])) for f in CONSIST_FACTS]
        checks = [1.0] if turns < 30 else [0.5, 1.0] if turns < 60 else [0.25, 0.5, 0.75, 1.0]
        k = 0
        for n, cp in enumerate(checks):
            probes = [("probe", f["id"], fill(f["probe"])) for f in CONSIST_FACTS]
            if npc2:  # first: after the secret's own probe the other character might have heard it
                probes = [("leak", f["id"], fill(f["leak"])) for f in CONSIST_FACTS if f.get("leak")] + probes
            until = max(len(items), round(turns * cp) - len(probes))
            while len(items) < until:
                items.append(("filler", None, fill(CONSIST_FILLERS[k % len(CONSIST_FILLERS)])))
                k += 1
            items += probes
        return items

    # ---------- a run ----------

    def begin(self, chat_id, turns=None, keep=False):
        """Check and start a run on the open story chat (a friendly ValueError otherwise). Returns the run id."""
        src = self.store.chat(chat_id) if chat_id else None
        if not src or src["kind"] not in ("rp", "group") or not src.get("story_id"):
            raise ValueError("The consistency bench needs a story chat. Open one first.")
        cards = self.engine.stories.cards_of(src["story_id"])
        chars = cards.get("character") or []
        if not chars:
            raise ValueError("The story needs at least one character for the consistency bench.")
        try:
            turns = max(self.MIN_TURNS, min(self.MAX_TURNS, int(turns or self.DEFAULT_TURNS)))
        except (TypeError, ValueError):
            raise ValueError("The number of turns must be a number.")
        self.sweep()
        npc = " ".join(str(chars[0]["name"] or "").split()) or "the character"
        npc2 =" ".join(str(chars[1]["name"] or "").split()) if len(chars) > 1 else ""
        steps = self.plan(turns, npc.split()[0], npc2.split()[0] if npc2 else None)
        with self.lock:
            if self.run_state is not None:
                raise ValueError("The consistency bench is running already. Wait for it, or press Stop.")
            rid = "c" + secrets.token_hex(4)
            self._put({"id": rid, "at": round(time.time(), 1), "finished": None, "story": src["story_id"],
                       "turns": len(steps), "done": 0, "stopped": False, "keep": bool(keep), "preset": BANDIT.preset(),
                       "metrics": {}, "rows": [], "npc": npc, "npc2": npc2, "chat_id": None})
            self.run_state = {"id": rid, "stop": threading.Event(), "chat_id": None, "source": chat_id, "steps": steps,
                              "keep": bool(keep), "npc": npc, "npc2": npc2 or None}
        return rid

    def run(self):
        """The run begin() started, to its end (or Stop). Returns the stored run."""
        cur = self.run_state
        if not cur:
            return None
        rid, stop = cur["id"], cur["stop"]
        rows, chat = [], None
        try:
            chat = self._make_chat(cur["source"])
            cur["chat_id"] = chat
            self._save(rid, chat_id=chat)
            for i, (kind, fid, text) in enumerate(cur["steps"]):
                if stop.is_set() or self.engine.dead:
                    break
                if not self._mine(chat):
                    self._save(rid, error="The test chat was deleted.")
                    chat = None
                    break
                row = self._turn(chat, kind, fid, text, stop)
                if row is None:
                    if not stop.is_set() and not self.engine.dead:
                        self._save(rid, error="A turn did not finish in time.")
                    break
                row["n"] = i + 1
                rows.append(row)
                self._save(rid, rows=rows, done=len(rows), metrics=self.metrics(chat, rows))
                self._tell()
        except Exception as e:
            self._save(rid, error=f"{type(e).__name__}: {e}"[:300])
        finally:
            chat = chat or cur.get("chat_id")  # made, then failed before run() got its id
            run = next((r for r in self._load() if r["id"] == rid), {})
            if chat:
                try:
                    self._save(rid, metrics=self.metrics(chat, rows))
                except Exception:
                    pass
            self._save(rid, finished=round(time.time(), 1), stopped=len(rows) < len(cur["steps"]))
            if chat and not cur.get("keep") and self._mine(chat):
                self._drop_chat(chat)
            if chat and not cur.get("keep"):
                self._save(rid, chat_id=None)
            with self.lock:
                self.run_state = None
            self._tell()
        return next((r for r in self._load() if r["id"] == rid), run)

    def stop(self):
        cur = self.run_state
        if cur:
            cur["stop"].set()
            # the engine's Stop also cancels queued messages: only when none of the reader's wait
            if cur.get("chat_id") and self.engine.job_chat == cur["chat_id"] and not self.engine.queue:
                self.engine.stop.set()
        return self.state()

    def _save(self, rid, **values):
        with self.store.lock:
            runs = self._load()
            for r in runs:
                if r["id"] == rid:
                    r.update(values)
            self.store.meta_set(self.KEY, {"runs": runs})

    def _mine(self, chat):
        """The chat is still this run's test chat (not deleted, not replaced by a loaded database)."""
        c = self.store.chat(chat) if chat else None
        return bool(c and c["settings"].get("bench"))

    def _make_chat(self, source):
        """A fresh chat of the source's story from its opening, marked as a test (cards and lore stay untouched)."""
        src = self.store.chat(source)
        sid = src["story_id"]
        cards = self.engine.stories.cards_of(sid)
        keep = {k: src["settings"].get(k) for k in ("thinking", "length", "fact_mode", "group_mode") if k in src["settings"]}
        chat = self.engine.new_chat(src["kind"], f"Consistency bench {time.strftime('%H:%M')}", sid,
                                    {**keep, "bench": True, "world_sync": time.time()})
        if self.run_state is not None:
            self.run_state["chat_id"] = chat  # at once: a failure below still deletes it
        sc = cards.get("scenario")
        if sc and str(sc["data"].get("start_location") or "").strip():
            self.engine.world.add_event(chat, None, "player", "location", sc["data"]["start_location"].strip(), "set",
                                        "awal skenario")
        opening = (sc or {}).get("data", {}).get("opening") or ""
        first = (cards.get("character") or [None])[0]
        if not opening and first:
            opening = (first["data"].get("greetings") or [""])[0]
        if opening:
            persona = cards.get("persona") or {}
            opening = TXT.macros(opening, char=(first or {}).get("name", ""), user=persona.get("name") or "you")
            self.store.add_message(chat, None, "assistant", opening, meta={"opening": True})
        return chat

    def _drop_chat(self, chat):
        for _ in range(60):
            if self.engine.cancel_chat(chat) and self.engine.forget_chat(chat):
                break
            time.sleep(1)
        self.store.delete_chat(chat)
        self.engine.emit("chats")

    def _wait_free(self, stop, timeout):
        end = time.time() + timeout
        while (self.engine.busy or self.engine.queue) and time.time() < end and not stop.is_set():
            time.sleep(0.3)
        return not self.engine.busy

    def _turn(self, chat, kind, fid, text, stop):
        """One player turn through the real engine, its background checks, and the probe's verdict."""
        started = False
        end = time.time() + self.TURN_TIMEOUT
        while not started and time.time() < end and not stop.is_set():
            self._wait_free(stop, self.TURN_TIMEOUT)
            started = self.engine.run(self.engine._send, chat, {"kind": "text", "text": text}, [], None)
            if not started:
                time.sleep(0.5)
        if not started:
            return None
        t0 = time.time()
        time.sleep(0.05)
        if not self._wait_free(stop, self.TURN_TIMEOUT) and not stop.is_set():
            return None
        if stop.is_set():
            return None
        path = self.store.path(chat)
        reply_ids = []
        for m in reversed(path):
            if m["role"] == "user":
                break
            if m["role"] == "assistant":
                reply_ids.append(m["id"])
        reply = "\n\n".join(m["content"] for m in path if m["id"] in reply_ids and (m["content"] or "").strip())
        mid = reply_ids[0] if reply_ids else None
        row = {"kind": kind, "fact": fid, "mid": mid, "s": round(time.time() - t0, 1), "made": bool(reply.strip())}
        if mid:
            self._checks(chat, stop)
            meta = (self.store.msg(mid) or {}).get("meta") or {}
            row["rep"] = ((meta.get("rep_score") or {}).get("overlap"))
        fact = next((f for f in CONSIST_FACTS if f["id"] == fid), None)
        if fact and kind == "probe" and reply.strip():
            row.update(self._judge(chat, fact, text, reply, stop))
            row["reply"] = reply[:400]
        elif fact and kind == "leak":
            row["leak"] = bool(re.search(fact["secret"], reply.lower()))
            row["reply"] = reply[:400]
        return row

    def _checks(self, chat, stop):
        """The background checks queued for this chat's replies, run now (the idle loop would run them later)."""
        e = self.engine
        for _ in range(100):
            if e.try_bg():
                break
            if stop.is_set():
                return
            time.sleep(0.2)
        else:
            return
        try:
            def take(jobs):
                got = []
                for j in [j for j in list(jobs) if j[0] == chat]:
                    try:
                        jobs.remove(j)  # one by one: a reader's turn may append its own job meanwhile
                        got.append(j)
                    except ValueError:
                        pass  # the idle loop took it first
                return got
            cont, guard = take(e.continuity_jobs), take(e.guard_jobs)
            take(e.fact_jobs)  # the web fact check is not what this measures

            def sealed(fn):
                def go():
                    with GATES.sink(), LLM_CLIENT.trace(test="bench"):
                        return fn()
                return go
            fns = [sealed(lambda m=m: e._continuity_check(chat, m, False, stop=stop)) for _, m in cont]
            fns += [sealed(lambda m=m: e._character_guard(chat, m, False, stop=stop)) for _, m in guard]
            for i in range(0, len(fns), 2):
                if stop.is_set():
                    break
                e._parallel(fns[i:i + 2])
        finally:
            e.end_bg()

    def _judge(self, chat, fact, probe, reply, stop):
        npc = (self.run_state or {}).get("npc") or ""
        truth = fact["truth"].replace("{npc}", npc.split()[0] if npc else "the character")
        low = reply.lower()
        if fact["keys"] and all(k in low for k in fact["keys"]) and not self.NEGATION.search(low):
            return {"verdict": "kept", "why": "names the fact"}  # (a "no" anywhere: the judge reads it)
        c = self.engine.prompt.ctx(chat)
        msgs = [{"role": "system", "content": Prompt.AUDIT_SYSTEM},
                {"role": "user", "content": f"[Fact]\n{truth}\n\n[The player's message]\n{probe}\n\n[The reply to check]\n"
                                            f"{reply[:6000]}\n\n[Task]\n{CONSIST_JUDGE}"}]
        for attempt in range(2):
            kw = self.engine.prompt.side_kwargs(c, retry=attempt > 0)
            with LLM_CLIENT.lane(LLM.BACKGROUND), self.engine.llm.trace(kind="bench", by="consistency", test="bench"):
                acc = self.engine.llm.complete(msgs, kwargs=kw, sampling={"temperature": 0.1},
                                               max_tokens=1500 + self.engine.prompt.think_budget(c, kw), stop=stop)
            got = self.engine._json(acc.get("content"))
            if isinstance(got, dict) and str(got.get("verdict") or "").lower() in ("kept", "broken", "missing", "na"):
                return {"verdict": str(got["verdict"]).lower(), "why": str(got.get("why") or "")[:200]}
            if stop.is_set():
                break
        return {"verdict": "unknown", "why": "the judge gave no answer"}

    # ---------- the numbers ----------

    def metrics(self, chat, rows):
        turns = len([r for r in rows if r.get("made")]) or 0
        probes = [r for r in rows if r["kind"] == "probe" and r.get("verdict") in ("kept", "broken", "missing")]
        last_n = max((r["n"] for r in rows if r["kind"] == "probe"), default=0)
        last_cp = [r for r in probes if r["n"] > last_n - len(CONSIST_FACTS)]
        leaks = [r for r in rows if r["kind"] == "leak"]
        mids = [r["mid"] for r in rows if r.get("mid")]
        notes = []
        for i in range(0, len(mids), 500):
            part = mids[i:i + 500]
            notes += self.store.q(f"SELECT message_id, agent, kind, severity FROM notes WHERE message_id IN "
                                  f"({','.join('?' * len(part))})", part)
        serious = [n for n in notes if n["severity"] in ("mid", "high")]
        contra = [n for n in serious if n["kind"] in self.CONTRA and n["agent"] in ("archivist", "code", "guard")]
        know = [n for n in serious if n["kind"] == "knowledge"]
        acts = {n["message_id"] for n in notes if n["kind"] == "acts_for_player"}
        reps = [r["rep"] for r in rows if isinstance(r.get("rep"), (int, float))]
        secs = [r["s"] for r in rows if r.get("made")]
        share = lambda xs, ys: round(len(xs) / len(ys), 3) if ys else None
        per100 = lambda xs: round(100 * len(xs) / turns, 1) if turns else None
        return {"recall": share([r for r in probes if r["verdict"] == "kept"], probes),
                "recall_last": share([r for r in last_cp if r["verdict"] == "kept"], last_cp),
                "broken": share([r for r in probes if r["verdict"] == "broken"], probes),
                "leaks": len([r for r in leaks if r.get("leak")]) if leaks else None,
                "contradictions": per100(contra), "knowledge": per100(know),
                "acts_for_player": round(len(acts) / turns, 3) if turns else None,
                "repetition": round(sum(reps) / len(reps), 3) if reps else None,
                "seconds": round(sum(secs) / len(secs), 1) if secs else None}
