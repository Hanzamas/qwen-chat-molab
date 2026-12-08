import difflib as _difflib


class BenchMixin:
    """The bench (Quality checks): one run measures the model and the prompt versions on fixed material and keeps the
    numbers, so two runs can be compared. Like the quality test the reader starts it with a click; every request is in
    the background lane, one at a time, in the background slot (never during a reply; a new turn takes the slot and the
    item runs again after it), stoppable, and nothing is left behind: no chat, message, XP, quest, boss or profile
    change; its gates go to a sink (never the quality line or by_kind), never to the prompt versions' counts or the
    tuning. Its requests are marked test "bench" in the trace.
    Parts, in this order: story (BENCH_SCENES, one turn each on a copy of the story's path held in memory: each reply is
    checked and the next turn follows it, never stored), boss and quest (as the quality test, `rounds` of each), and
    correction (BENCH_CORRECTIONS, their mistakes known). version "v1" or "v2" pins the boss, quest and correction
    prompts; "auto" picks them as in play.
    Stored in meta learn_bench: {"runs": [the last BENCH_KEEP runs, oldest first; the newest BENCH_ROWS keep their item
    rows]}."""

    BENCH_KEY = "learn_bench"
    BENCH_KEEP, BENCH_ROWS = 20, 3
    BENCH_ROUNDS, BENCH_ROUNDS_MAX = 3, 10
    BENCH_PARTS = ("story", "boss", "quest", "correction")
    BENCH_VERSIONS = ("auto", "v1", "v2")
    BENCH_LEVEL = {"de": "A2", "en": "B1"}  # the learner level the correction prompt names: fixed, so runs compare
    # key, label, higher is better, unit ("%": a share 0..1, "s": seconds, "": a number)
    BENCH_METRICS = (
        ("boss_made", "Bosses made", True, "%"),
        ("boss_first", "Bosses passing first time", True, "%"),
        ("boss_tries", "Tries per boss", False, ""),
        ("boss_s", "Seconds per boss", False, "s"),
        ("quest_model", "Quest rounds from the model", True, "%"),
        ("quest_s", "Seconds per quest round", False, "s"),
        ("story_amount", "Story turns with the right German amount", True, "%"),
        ("story_slop", "Slop tells per story turn", False, ""),
        ("story_names", "Story turns with names spelled right", True, "%"),
        ("story_player", "Story turns that leave the player alone", True, "%"),
        ("story_length", "Story turns of the right length", True, "%"),
        ("story_s", "Seconds per story reply", False, "s"),
        ("story_ttft", "Seconds to the first token", False, "s"),
        ("story_tps", "Tokens per second", True, ""),
        ("story_rep", "Phrases reused from the last replies", False, "%"),
        ("story_guard", "Story turns the character guard passes", True, "%"),
        ("story_issues", "Guard issues per story turn", False, ""),
        ("corr_caught", "Mistakes caught", True, "%"),
        ("corr_type", "Caught with the right type", True, "%"),
        ("corr_false", "False alarms on right sentences", False, "%"),
        ("corr_first", "Corrections usable first time", True, "%"),
    )

    def _bench_init(self):
        self._bench = None  # the running bench: {"stop", "chat_id", "id"} (under _qt_lock with the quality test)

    # ---------- stored runs ----------

    def _bench_load(self):
        d = self.store.meta_get(self.BENCH_KEY)
        runs = d.get("runs") if isinstance(d, dict) and isinstance(d.get("runs"), list) else []
        return [r for r in runs if isinstance(r, dict) and r.get("id")]

    def _bench_put(self, run):
        with self.store.lock:
            runs = [r for r in self._bench_load() if r["id"] != run["id"]] + [run]
            runs = runs[-self.BENCH_KEEP:]
            for r in runs[:-self.BENCH_ROWS]:
                r.pop("rows", None)  # older runs keep their numbers, not their items
            self.store.meta_set(self.BENCH_KEY, {"runs": runs})

    def _bench_save(self, run_id, **values):
        with self.store.lock:
            runs = self._bench_load()
            for r in runs:
                if r["id"] == run_id:
                    r.update(values)
            self.store.meta_set(self.BENCH_KEY, {"runs": runs})

    def _bench_public(self, r, rows=False):
        cur = self._bench
        out = {k: r.get(k) for k in ("id", "at", "finished", "preset", "version", "rounds", "langs", "parts", "done",
                                     "total", "stopped", "metrics", "by_version", "detail")}
        out["running"] = bool(cur and cur.get("id") == r["id"])
        if rows:
            out["rows"] = list(r.get("rows") or [])
        return out

    def bench_state(self):
        """For Quality checks: {"running", "current" (the running run's id), "runs": [newest first: {"id", "at",
        "finished", "preset", "version", "rounds", "langs", "parts", "done", "total", "stopped", "running", "metrics":
        {key: value or None}, "by_version", "detail"}], "metrics": [{"key", "label", "higher", "unit"}]}."""
        cur = self._bench
        return {"running": cur is not None, "current": cur["id"] if cur else None,
                "runs": [self._bench_public(r) for r in reversed(self._bench_load())],
                "metrics": [{"key": k, "label": lb, "higher": hi, "unit": u} for k, lb, hi, u in self.BENCH_METRICS]}

    def bench_result(self, run_id):
        """One run as stored, with its item rows while it is one of the newest BENCH_ROWS. A friendly error when it is
        gone."""
        r = next((x for x in self._bench_load() if x["id"] == str(run_id)), None)
        if not r:
            raise self.Error("That bench run is gone. Run the bench again.")
        return self._bench_public(r, rows=True)

    def bench_copy(self, run_id):
        """One run as JSON text for the clipboard ("Copy result"): no prompt or reply text, keys and tokens taken
        out."""
        return Sys.redact(json.dumps(self.bench_result(run_id), ensure_ascii=False, indent=1))

    def bench_compare(self, a, b):
        """Two runs side by side: {"a", "b" (the runs), "rows": [{"key", "label", "unit", "higher", "a", "b", "better":
        "a", "b", "same" or None (not measured in both)}]}."""
        runs = {r["id"]: r for r in self._bench_load()}
        if str(a) not in runs or str(b) not in runs:
            raise self.Error("Pick two bench runs to compare.")
        ra, rb = runs[str(a)], runs[str(b)]
        out = []
        for key, label, higher, unit in self.BENCH_METRICS:
            va, vb = (ra.get("metrics") or {}).get(key), (rb.get("metrics") or {}).get(key)
            better = None
            if isinstance(va, (int, float)) and isinstance(vb, (int, float)):
                better = "same" if abs(va - vb) < 1e-9 else ("a" if (va > vb) == higher else "b")
            out.append({"key": key, "label": label, "unit": unit, "higher": higher, "a": va, "b": vb, "better": better})
        return {"a": self._bench_public(ra), "b": self._bench_public(rb), "rows": out}

    # ---------- a run ----------

    def bench_begin(self, chat_id, version="auto", rounds=None, parts=None):
        """The start of a bench run, no model call: the checks (a story chat with a language, a known version, no
        quality test or other bench running: a friendly error otherwise), the plan, the run stored as running. The
        plan for bench_run."""
        sid = chat_id if chat_id and (self.store.chat(chat_id) or {}).get("kind") in ("rp", "group") else None
        if not sid:
            raise self.Error("The bench needs a story chat. Open one first.")
        c = self.prompt.ctx(sid)
        story = Lang.code(c["cards"])
        if not story:
            raise self.Error("This story has no language to learn (Style: target language).")
        version = str(version or "auto").strip().lower()
        if version not in self.BENCH_VERSIONS:
            raise self.Error("Pick a prompt version: v1, v2, or as in play.")
        try:
            rounds = max(1, min(self.BENCH_ROUNDS_MAX, int(self.BENCH_ROUNDS if rounds is None else rounds)))
        except (TypeError, ValueError):
            raise self.Error("The number of rounds must be a number.")
        want = [str(p).strip().lower() for p in parts] if parts else list(self.BENCH_PARTS)
        parts = [p for p in self.BENCH_PARTS if p in want]
        if not parts:
            raise self.Error("Pick at least one part of the bench.")
        langs = [story] + (["en"] if story != "en" and Reader.en_on(c) else [])
        items = [("story", s["id"]) for s in BENCH_SCENES] if "story" in parts else []
        for _ in range(rounds):
            items += [("boss", x) for x in langs] if "boss" in parts else []
            items += [("quest", story)] if "quest" in parts else []
        items += [("correction", x["id"]) for x in BENCH_CORRECTIONS] if "correction" in parts else []
        rid = "b" + secrets.token_hex(4)
        with self._qt_lock:
            if self._qt is not None:
                raise self.Error("A quality test is running. Wait for it, or press Stop.")
            if self._bench is not None:
                raise self.Error("The bench is running already. Wait for it, or press Stop.")
            self._bench = run = {"stop": threading.Event(), "chat_id": sid, "id": rid}
        try:
            self._bench_put({"id": rid, "at": round(time.time(), 1), "finished": None, "preset": BANDIT.preset(),
                             "version": version, "chat_id": sid, "rounds": rounds, "langs": langs, "parts": parts,
                             "stopped": False, "done": 0, "total": len(items), "metrics": {}, "by_version": {},
                             "detail": {}, "rows": []})
        except BaseException:
            with self._qt_lock:
                self._bench = None
            raise
        self._event(sid, {"type": "bench", "id": rid, "done": 0, "total": len(items)})
        return {"chat_id": sid, "id": rid, "items": items, "run": run, "version": version}

    def bench(self, chat_id, version="auto", rounds=None, parts=None, stop=None):
        """A whole bench run (bench_begin, then bench_run). Returns bench_result of the run."""
        return self.bench_run(self.bench_begin(chat_id, version, rounds, parts), stop)

    def bench_run(self, plan, stop=None):
        """Run a bench that bench_begin started; stop (or bench_stop) ends it, what was done stays. Events bench
        {"id", "done", "total"} ({..., finished, stopped} at the end). Returns bench_result of the run."""
        run, sid, rid, total = plan["run"], plan["chat_id"], plan["id"], len(plan["items"])
        pin = None if plan["version"] == "auto" else plan["version"]
        rows, chain = [], {"path": None, "system": None, "n": 0}
        scenes = {s["id"]: s for s in BENCH_SCENES}
        corr = {x["id"]: x for x in BENCH_CORRECTIONS}
        try:
            for kind, arg in plan["items"]:
                if self.dead or run["stop"].is_set() or (stop is not None and stop.is_set()):
                    break
                if kind == "story":
                    make, lang = (lambda s, c, _l, cancel, sc=scenes[arg]: self._bench_story(s, c, sc, chain, cancel)), ""
                elif kind == "correction":
                    make, lang = (lambda s, c, _l, cancel, it=corr[arg]: self._bench_correction(s, c, it, cancel)), \
                        corr[arg]["lang"]
                else:
                    make, lang = (self._qt_boss if kind == "boss" else self._qt_quest), arg
                row = self._qt_item(sid, kind, lang, run["stop"], stop, make=make, pin=pin, test="bench")
                if row is None:
                    break
                row.pop("sample", None)
                if kind in ("story", "correction"):
                    row.setdefault("item", arg)
                if row.get("error"):
                    row["error"] = Sys.redact(row["error"])
                rows.append(row)
                self._bench_save(rid, rows=rows, done=len(rows), **self._bench_summary(rows))
                self._event(sid, {"type": "bench", "id": rid, "done": len(rows), "total": total})
        finally:
            stopped = len(rows) < total
            self._bench_save(rid, stopped=stopped, finished=round(time.time(), 1))
            with self._qt_lock:
                self._bench = None
            self._event(sid, {"type": "bench", "id": rid, "done": len(rows), "total": total, "finished": True,
                              "stopped": stopped})
        return self.bench_result(rid)

    def bench_stop(self):
        """Stop the running bench: the request in flight is cancelled, what was done stays. bench_state() (no error
        when none runs)."""
        run = self._bench
        if run:
            run["stop"].set()
        return self.bench_state()

    # ---------- the items ----------

    def _bench_msg(self, sid, role, content, chain):
        """A message row that lives only in the bench's memory (a negative id: never one of the store's)."""
        chain["n"] += 1
        parent = chain["path"][-1]["id"] if chain["path"] else None
        return {"id": -chain["n"], "chat_id": sid, "parent_id": parent, "role": role, "content": content,
                "reasoning": "", "tool_calls": None, "tool_call_id": None, "ooc": 0, "pinned": 0, "status": "done",
                "meta": {}, "created": time.time()}

    def _bench_story(self, sid, c, scene, chain, stop):
        """One story turn of the bench: the scene's player message after the copy of the path (the story's path up to
        its last reply, then the bench's own turns), the reply made as a story turn would be (the same prompt and
        tools, which it may not call) but nothing stored, then checked: the German amount for the reader's band, slop
        tells, the cards' names spelled right, the player left alone, the length; its time, first token and tokens per
        second from the trace. The next scene follows this reply."""
        if chain["path"] is None:
            path = self.store.path(sid)
            while path and path[-1]["role"] != "assistant":
                path.pop()  # a player message waiting for its reply: the bench's own message takes its place
            chain["path"], chain["system"] = path, self.prompt.system_peek(sid)
        user = self._bench_msg(sid, "user", scene["text"], chain)
        path = chain["path"] + [user]
        msgs, used = self.prompt.build(sid, path, system=chain["system"])
        t0 = time.time()
        with LLM_CLIENT.lane(LLM.BACKGROUND), self.llm.trace(kind="story", by="bench") as fr:
            acc = self.llm.complete(msgs, kwargs=self.prompt.kwargs(c), sampling=self.prompt.sampling(c),
                                    max_tokens=self.engine._default_max_tokens(c),
                                    tools=self.engine.tools.specs(c) or None, stop=stop)
        full = str((acc or {}).get("content") or "").strip()
        row = {"kind": "story", "lang": "", "item": scene["id"], "made": bool(full)}
        row.update(self._bench_speed(fr.rids, acc, t0))
        if not full:
            row["error"] = "The model gave no reply."
            return row
        narr = (self.prompt.narration_lang(c) or "Indonesia").lower()
        expected = "id" if narr.startswith(("indo", "id")) else "de" if narr.startswith(("jer", "deu", "ger", "de")) \
            else "en"
        lv = used.get("lang")
        sg = {"expected": expected, "lv": lv, "cards": c["cards"]}
        GATES.check("story", full, STORY_GATES, sg, store=self.store)  # in the bench's sink: counted for it alone
        names = self._bench_names(full, c["cards"])
        acts = TXT.acts_for_user(full, (c["cards"].get("persona") or {}).get("name", ""))
        # the blackboard's measures: code repetition against the replies before it, and the character guard's findings
        # (asked about the reply, nothing stored; off with QCHAT_GUARD=0)
        prev = [m["content"] for m in path if m["role"] == "assistant"][-8:]
        row["rep"] = TXT.rep_score(full, prev)["overlap"]
        if os.environ.get("QCHAT_GUARD", "1") != "0" and not (stop is not None and stop.is_set()):
            try:
                with LLM_CLIENT.lane(LLM.BACKGROUND), self.llm.trace(kind="guard", by="bench"):
                    got = self.engine._guard_ask(sid, c, path, path[:-1], full, scene["text"], stop)
                if got is not None and not got[1]:
                    row["guard_n"] = len([i for i in got[0] if i["severity"] in ("mid", "high")])
            except Exception:
                pass
        row.update(lang=(lv or {}).get("code") or "",
                   amount_ok=(sg.get("much") is None) if lv and lv.get("reader_band") in Reader.LIMITS else None,
                   slop=len(sg.get("slop") or []) if expected == "en" else None,
                   names_ok=not names, misspelled=names[:5], player_ok=not acts,
                   length_ok=self._bench_length(full, used.get("length")))
        chain["path"] = path + [self._bench_msg(sid, "assistant", full, chain)]
        return row

    @staticmethod
    def _bench_length(full, tgt):
        """The reply against the length target: not clearly short (as a turn is continued: under half the sentences,
        not handing over) and not over twice the most sentences. None without a target."""
        if not tgt:
            return None
        paras, sents = TXT.shape(full)
        last = full.rstrip().split("\n\n")[-1]
        handed_over = re.search(r"\?\s*[\"”“»«']?\s*$", last) or re.search(r"[\"“”„«»]", last)
        short = paras < tgt["paragraphs"] - 1 and sum(sents) * 2 < tgt["paragraphs"] * tgt["sent_lo"] and not handed_over
        return not short and sum(sents) <= 2 * tgt["paragraphs"] * tgt["sent_hi"]

    @staticmethod
    def _bench_names(text, cards):
        """Names of the cards spelled wrong in a reply: capitalised words close to a name word (similarity 0.8 or more)
        that are no name word and no common word of German, English or Indonesian."""
        names = Reader.names(cards)
        long_names = [n for n in names if len(n) >= 4]
        out = []
        for w in re.findall(r"\b[A-ZÄÖÜ][\w'’-]{3,}", text or ""):
            low = Freq.norm(w)
            if low in names or any(Freq.zipf(low, code) >= 2.5 for code in Freq.LANGS):
                continue
            if any(_difflib.SequenceMatcher(None, low, n).ratio() >= 0.8 for n in long_names) and w not in out:
                out.append(w)
        return out

    @staticmethod
    def _bench_speed(rids, acc, t0):
        """A request's time, first token and tokens per second, from its trace row (from the answer if the row is not
        there)."""
        rows = []
        if rids:
            TRACE.flush(2.0)
            rows = TRACE.rows(f"rid IN ({', '.join('?' * len(rids))})", list(rids))
        r = rows[-1] if rows else {}
        acc = acc if isinstance(acc, dict) else {}
        ms = r.get("ms") if r.get("ms") is not None else round((time.time() - t0) * 1000)
        first = acc.get("t_think") or acc.get("t_answer")
        ttft = r.get("ttft_ms") if r.get("ttft_ms") is not None else (round((first - t0) * 1000) if first else None)
        out = r.get("output_tokens") if r.get("output_tokens") is not None else \
            ((acc.get("usage") or {}).get("completion_tokens") if isinstance(acc.get("usage"), dict) else None)
        gen = (ms - (ttft or 0)) / 1000
        return {"ms": ms, "ttft_ms": ttft, "tokens": out, "tps": round(out / gen, 1) if out and gen > 0 else None}

    def _bench_correction(self, sid, c, item, stop):
        """One built-in sentence through the correction (its prompt version picked or pinned; nothing stored): whether
        the known mistake was caught (a fix touches its words) and named with the right type, or for a right sentence
        whether anything was changed (a false alarm)."""
        lang = item["lang"]
        with LLM_CLIENT.lane(LLM.BACKGROUND):
            data, rec, kinds = self._correct_run(sid, lang, [lang], item["text"], c, stop, {"chat_id": sid},
                                                 level=self.BENCH_LEVEL.get(lang))
        first = bool(rec.get("ok")) and len(rec.get("tries") or []) == 1
        row = {"kind": "correction", "lang": lang, "item": item["id"], "made": bool(data), "first": first,
               "want": item["type"] or None}
        if not data:
            row["error"] = "The model gave no usable correction."
            return row
        if item["span"]:
            caught = self._bench_caught(item["text"], data["corrected"], item["span"])
            row.update(caught=caught, type_ok=bool(caught and item["type"] in kinds), types=list(kinds)[:4])
        else:
            row["false_alarm"] = not data["ok"]
        return row

    @staticmethod
    def _bench_caught(text, corrected, span):
        """Whether the correction changed the learner's wrong words (a replaced or dropped word in the span, or a word
        put in next to it)."""
        a, b, s = Freq.tokens(text), Freq.tokens(corrected), Freq.tokens(span)
        at = next((i for i in range(len(a) - len(s) + 1) if s and a[i:i + len(s)] == s), None)
        if at is None:
            return a != b
        lo, hi = at, at + len(s)
        for tag, i1, i2, _j1, _j2 in _difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
            if tag == "insert" and lo <= i1 <= hi:
                return True
            if tag in ("replace", "delete") and i1 < hi and i2 > lo:
                return True
        return False

    # ---------- numbers ----------

    def _bench_summary(self, rows):
        """{"metrics": {key: value or None}, "by_version": {version: {kind: {"runs", "first_try", "rate"}}}, "detail":
        {"bosses": the quality test's summary of the boss and quest rows, "corrections": {lang: {"n", "caught",
        "type", "false"}}}}."""
        def share(xs):
            xs = [x for x in xs if x is not None]
            return round(sum(1 for x in xs if x) / len(xs), 3) if xs else None

        def avg(xs, nd=2):
            xs = [x for x in xs if isinstance(x, (int, float)) and not isinstance(x, bool)]
            return round(sum(xs) / len(xs), nd) if xs else None
        bs = [r for r in rows if r["kind"] == "boss"]
        qs = [r for r in rows if r["kind"] == "quest"]
        ss = [r for r in rows if r["kind"] == "story" and r.get("made")]
        cs = [r for r in rows if r["kind"] == "correction"]
        done = [r for r in cs if r.get("made")]
        m = {"boss_made": share([bool(r.get("made")) for r in bs]),
             "boss_first": share([bool(r.get("made")) and r.get("tries") == 1 for r in bs]),
             "boss_tries": avg([r.get("tries") for r in bs if r.get("tries")]),
             "boss_s": avg([r.get("seconds") for r in bs], 1),
             "quest_model": share([bool(r.get("picked")) for r in qs]),
             "quest_s": avg([r.get("seconds") for r in qs], 1),
             "story_amount": share([r.get("amount_ok") for r in ss]),
             "story_slop": avg([r.get("slop") for r in ss]),
             "story_names": share([r.get("names_ok") for r in ss]),
             "story_player": share([r.get("player_ok") for r in ss]),
             "story_length": share([r.get("length_ok") for r in ss]),
             "story_s": avg([r["ms"] / 1000 for r in ss if isinstance(r.get("ms"), (int, float))], 1),
             "story_ttft": avg([r["ttft_ms"] / 1000 for r in ss if isinstance(r.get("ttft_ms"), (int, float))]),
             "story_tps": avg([r.get("tps") for r in ss], 1),
             "story_rep": avg([r.get("rep") for r in ss], 3),
             "story_guard": share([r["guard_n"] == 0 for r in ss if isinstance(r.get("guard_n"), int)]),
             "story_issues": avg([r.get("guard_n") for r in ss]),
             "corr_caught": share([r.get("caught") for r in done if r.get("want")]),
             "corr_type": share([r.get("type_ok") for r in done if r.get("caught")]),
             "corr_false": share([r.get("false_alarm") for r in done if not r.get("want")]),
             "corr_first": share([bool(r.get("first")) for r in cs])}
        by = {}
        for r in rows:
            for kind, outcome, version in r.get("runs") or []:
                if not version:
                    continue
                row = by.setdefault(version, {}).setdefault(kind, {"runs": 0, "first_try": 0})
                row["runs"] += 1
                row["first_try"] += int(outcome == "first_try")
        for v in by.values():
            for row in v.values():
                row["rate"] = round(row["first_try"] / row["runs"], 3) if row["runs"] else None
        corrs = {}
        for lang in dict.fromkeys(r["lang"] for r in cs):
            mine = [r for r in done if r["lang"] == lang]
            corrs[lang] = {"n": len([r for r in cs if r["lang"] == lang]),
                           "caught": share([r.get("caught") for r in mine if r.get("want")]),
                           "type": share([r.get("type_ok") for r in mine if r.get("caught")]),
                           "false": share([r.get("false_alarm") for r in mine if not r.get("want")])}
        return {"metrics": m, "by_version": by,
                "detail": {"bosses": self._qt_summary([r for r in rows if r["kind"] in ("boss", "quest")]),
                           "corrections": corrs}}
