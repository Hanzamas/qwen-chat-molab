class GateStop(Exception):
    """A make or a check was cancelled (Stop, a new turn): Gates.run returns (None, its record)."""


_GATE_SAME = object()


class GateHit:
    """What a gate found in one output. reasons: what is wrong, as rules for the next try (and the trace); fail: this
    try fails (default: when there are reasons); n: how many to count under the gate's name (default 1 on a fail,
    else 0); out: the output as the gate leaves it (a filter, a fix; default unchanged); counts: other gates' counts the
    check made ({name: n}, e.g. the quest pick's per-candidate gates)."""

    __slots__ = ("reasons", "fail", "n", "out", "counts")

    def __init__(self, reasons=(), fail=None, n=None, out=_GATE_SAME, counts=None):
        self.reasons = [str(r) for r in (reasons or ()) if str(r)]
        self.fail = bool(self.reasons) if fail is None else bool(fail)
        self.n = (1 if self.fail else 0) if n is None else max(0, int(n or 0))
        self.out = out
        self.counts = {str(k): int(v) for k, v in (counts or {}).items() if v}


# The plain line the page shows for a gate that fired (the "Why?" view of a reply; GATE_TEXT on the page is the
# quality line's plural form of the same).
GATE_WHY = {
    "boss_parse": "The voicemail came back in a broken form.",
    "boss_options": "A question had the same option twice, so it was dropped.",
    "boss_level": "The voicemail was too hard for the level.",
    "boss_match": "A question could be answered by matching words, so it was set aside.",
    "boss_wrong_key": "A question had a wrong answer key, so it was set aside.",
    "boss_guessable": "A question could be guessed without the voicemail.",
    "boss_failed": "The boss could not be made well.",
    "quest_pick": "None of the model's quests passed the checks.",
    "quest_similar": "A quest was too much like a recent one.",
    "quest_off_scene": "A quest did not fit the scene.",
    "quest_template": "The quest was made from a phrase instead.",
    "judge_no_quote": "A quest did not count: the judge did not quote your own words.",
    "builder_claim_no": "The check did not find the sentence in your messages.",
    "rarity_list": "A word's rarity came from the word list.",
    "correction_json": "The correction came back in a broken form.",
    "builder_short": "A sentence was too short to count.",
    "builder_copy": "A sentence was a copy, so it did not count.",
    "builder_typo_fixed": "A small typo in a quest word was forgiven.",
    "story_language": "The narration was in the wrong language.",
    "story_too_much_german": "The reply had too much of the language you learn for your level.",
    "story_way_over": "The reply had far too much of the language you learn.",
    "story_slop": "The reply read like machine-made prose.",
    "story_garbled": "The reply broke, so it was written again.",
    "story_empty": "The reply came back empty, so it was written again.",
}

class Gate:
    """One check of a model output, or of the reader's own text (kind "player"). check(out, ctx) returns None (it
    passed), a reason (str), reasons (a list; empty: passed), True (failed, no reason) or a GateHit; it never calls the
    model, except the boss's blind solve and guess checks. name: the key counted in meta learn_stats["gates"]
    (counted=False: traced only); kind: the output it checks; why: the plain line the page shows when it fired."""

    def __init__(self, name, kind, check, why="", counted=True):
        self.name, self.kind, self.check, self.counted = str(name), str(kind), check, bool(counted)
        self.why = why or GATE_WHY.get(self.name, self.name.replace("_", " "))

    def __call__(self, out, ctx):
        hit = self.check(out, ctx)
        if hit is None or isinstance(hit, GateHit):
            return hit
        if isinstance(hit, str):
            return GateHit([hit]) if hit else None
        if isinstance(hit, (list, tuple)):
            return GateHit(hit) if hit else None
        return GateHit(fail=True) if hit else None

    def __repr__(self):
        return f"Gate({self.name!r}, {self.kind!r})"


class GateSink(dict):
    """The quality test's own tally for one item: {gate: count} (a plain dict of the counts) and .kinds, the runs'
    outcomes ({kind: {"runs", "first_try", ...}}). Nothing of it reaches the reader's quality line."""

    def __init__(self):
        super().__init__()
        self.kinds = {}


class _GateSinkCtx:
    def __init__(self, tls):
        self.tls = tls

    def __enter__(self):
        self.prev = getattr(self.tls, "sink", None)
        self.tls.sink = self.sink = GateSink()
        return self.sink

    def __exit__(self, *exc):
        self.tls.sink = self.prev
        return False


class _NoFrame:
    """Stands in for a trace frame when there is no trace."""
    rids = ()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def ids(self, *a, **k):
        return []


class Gates:
    """The gate pipeline: every check of a model output (and of the reader's text for the builder quests) is a Gate,
    run here, so each decision is counted the same way (meta learn_stats["gates"], the page's quality line), each
    run's outcome per kind (learn_stats["by_kind"]) and each request's checks in the trace.
    run(): make, check, try again with the reasons, then a fallback or a friendly error. check(): one pass of gates
    over an output that is not made again here (the story reply, the reader's sentence)."""

    OUTCOMES = ("first_try", "retries", "fallbacks", "failed")

    def __init__(self, store, llm=None, tracer=None):
        self.store, self.llm, self.tracer = store, llm, tracer
        self._tls = threading.local()

    # ---------- counting ----------

    def sink(self):
        """with GATES.sink() as sink: gates counted in this thread go to sink ({gate: n}) and run outcomes to
        sink.kinds, never to learn_stats (the quality test)."""
        return _GateSinkCtx(self._tls)

    def _sink(self):
        return getattr(self._tls, "sink", None)

    def count(self, name, n=1, store=None):
        """Count a gate decision (learn_stats["gates"], or this thread's sink). n 0: nothing. Never raises."""
        if not n:
            return
        sink = self._sink()
        if sink is not None:
            sink[name] = int(sink.get(name) or 0) + int(n)
            return
        try:
            Reader.gate(store or self.store, name, n)
        except Exception:
            pass  # bookkeeping never stops the game

    def tally(self, kind, outcome, store=None):
        """One run of `kind` ended in `outcome` (first_try, retries, fallbacks, failed): learn_stats["by_kind"][kind]
        {"runs", "first_try", "retries", "fallbacks", "failed"} (or this thread's sink). Never raises."""
        if outcome not in self.OUTCOMES or not kind:
            return
        sink = self._sink()
        if sink is not None:
            row = sink.kinds.setdefault(kind, dict.fromkeys(("runs",) + self.OUTCOMES, 0))
            row["runs"] += 1
            row[outcome] += 1
            return
        st = store or self.store
        try:
            with st.lock:
                stats = st.meta_get("learn_stats") or {}
                stats = stats if isinstance(stats, dict) else {}
                by = stats.get("by_kind") if isinstance(stats.get("by_kind"), dict) else {}
                old = by.get(kind) if isinstance(by.get(kind), dict) else {}
                row = {k: int(old.get(k) or 0) for k in ("runs",) + self.OUTCOMES}
                row["runs"] += 1
                row[outcome] += 1
                stats["by_kind"] = {**by, kind: row}
                st.meta_set("learn_stats", stats)
        except Exception:
            pass

    def by_kind(self, store=None):
        """{kind: {"runs", "first_try", "retries", "fallbacks", "failed"}} of the reader's runs."""
        stats = (store or self.store).meta_get("learn_stats") or {}
        by = stats.get("by_kind") if isinstance(stats, dict) and isinstance(stats.get("by_kind"), dict) else {}
        return {k: {o: int(v.get(o) or 0) for o in ("runs",) + self.OUTCOMES} for k, v in by.items() if isinstance(v, dict)}

    # ---------- the trace ----------

    def _frame(self, **fields):
        fn = getattr(self.llm, "trace", None)
        try:
            return fn(**fields) if fn else _NoFrame()
        except Exception:
            return _NoFrame()

    def note(self, rids, step, **more):
        """Write a try's checks onto its requests in the trace (never raises)."""
        if not self.tracer or not rids:
            return
        try:
            self.tracer.annotate(list(rids), gates=step.get("gates") or [], reasons=step.get("reasons") or [],
                                 checked=step.get("checked") or [], ok=step.get("ok"), **more)
        except Exception:
            pass

    # ---------- running gates ----------

    def _apply(self, gates, out, ctx, step, store, stop_at_fail=True):
        """Run gates over out (in order): count what fired, keep their reasons. (out as the gates leave it, failed)."""
        failed = False
        for g in gates:
            step["checked"].append(g.name)
            hit = g(out, ctx)
            if hit is None:
                continue
            if (hit.n or hit.fail) and g.name not in step["gates"]:
                step["gates"].append(g.name)
            if hit.n and g.counted:
                self.count(g.name, hit.n, store)
            for k, v in hit.counts.items():
                if k not in step["gates"]:
                    step["gates"].append(k)
                self.count(k, v, store)
            if hit.out is not _GATE_SAME:
                out = hit.out
            if hit.fail:
                failed = True
                step["reasons"] += [r for r in hit.reasons if r not in step["reasons"]]
                if stop_at_fail:
                    break
        step["ok"] = not failed
        return out, failed

    def check(self, kind, out, gates, ctx=None, store=None):
        """One pass of all `gates` over an output made elsewhere (the story reply, the reader's sentence): each runs
        (a fail does not stop the others), what fired is counted. (out as the gates leave it, step: {"gates",
        "reasons", "checked", "ok"})."""
        step = {"try": 1, "gates": [], "reasons": [], "checked": [], "ok": True}
        out, _ = self._apply(gates, out, {} if ctx is None else ctx, step, store, stop_at_fail=False)
        return out, step

    def run(self, kind, make, gates=(), tries=1, fallback=None, ctx=None, error=None, fail_gate=None,
            fallback_gate=None, store=None, tpl=""):
        """Make an output and check it. make(reasons, attempt) calls the model (attempt 1, 2, ...; reasons: what the
        last try failed on, [] at first) and raises GateStop when cancelled. The gates run in order; the first that
        fails ends the try and its reasons go to the next make. After `tries` failed tries: fallback(ctx) (counted as
        fallback_gate; None from it means no output), else fail_gate is counted and `error` raised (a friendly
        LearnError), else no output. Every gate that fired is counted by its name, the run's outcome per kind, and the
        tries' requests in the trace get their checks. Returns (out or None, record): record {"kind", "tries": [{"try",
        "gates", "reasons", "checked", "ok"}], "ok", "fallback", "cancelled"}."""
        ctx = {} if ctx is None else ctx
        rec = {"kind": kind, "tries": [], "ok": False, "fallback": False, "cancelled": False}
        run_id = "g" + secrets.token_hex(5)
        reasons, last = [], ()
        for attempt in range(1, max(1, int(tries)) + 1):
            step = {"try": attempt, "gates": [], "reasons": [], "checked": [], "ok": False}
            rec["tries"].append(step)
            with self._frame(kind=kind, try_=attempt, run=run_id, **({"tpl": tpl} if tpl else {})) as fr:
                try:
                    out = make(list(reasons), attempt)
                    out, failed = self._apply(gates, out, ctx, step, store)
                except GateStop:
                    rec["cancelled"] = True
                    self.note(fr.rids, {**step, "ok": None})
                    return None, rec
                except BaseException:
                    self.note(fr.rids, {**step, "ok": False})
                    self.tally(kind, "failed", store)
                    raise
                last = list(fr.rids)
            self.note(last, step)
            if not failed:
                rec["ok"] = True
                self.tally(kind, "first_try" if attempt == 1 else "retries", store)
                return out, rec
            reasons = list(step["reasons"])
        if fallback is not None:
            out = fallback(ctx)
            if out is not None:
                rec["fallback"] = True
                if fallback_gate:
                    self.count(fallback_gate, 1, store)
                    rec["tries"][-1]["gates"].append(fallback_gate)
                self.note(last, rec["tries"][-1], fallback=True)
                self.tally(kind, "fallbacks", store)
                return out, rec
        self.tally(kind, "failed", store)
        if error is not None:
            if fail_gate:
                self.count(fail_gate, 1, store)
                rec["tries"][-1]["gates"].append(fail_gate)
                self.note(last, rec["tries"][-1])
            raise error
        return None, rec


def _story_language(full, ctx):
    dom, shares = TXT.narration_language(full, ctx["expected"])
    ctx["dom"], ctx["shares"] = dom, shares
    return f"narration in {dom}, not {ctx['expected']}" if dom != ctx["expected"] and shares.get(dom, 0) > 0.5 else None


def _story_amount(full, ctx):
    lv, much = ctx.get("lv"), None
    if lv and lv.get("reader_band") in Reader.LIMITS:  # game mode, a beginner reader (no model call)
        much = Reader.amount(TXT.lines_in(full, lv["code"]), lv["code"], lv["reader_band"],
                             skip=Reader.names(ctx["cards"]))
    ctx["much"] = much
    return list(much["why"]) if much else None


def _story_way_over(full, ctx):
    ctx["way_over"] = bool(ctx.get("much") and ctx["much"]["way_over"])
    return "twice the lines or the words" if ctx["way_over"] else None


def _story_slop(full, ctx):
    ctx["slop"] = SLOP.tells(full) if ctx.get("expected") == "en" else []
    # the labels only: a tell's details quote the reply, and the trace never keeps its text
    return [str(x).split(":")[0].strip() for x in ctx["slop"]] or None


# The story turn's checks (26_engine _after_turn), all run on every reply (Gates.check). ctx: "expected" (the
# narration's language code), "lv" (the turn's language info), "cards"; they leave "dom", "shares", "much", "way_over"
# and "slop" in it. Only the German amount is counted in the quality line (as before); the rest are traced.
STORY_GATES = (Gate("story_language", "story", _story_language, counted=False),
               Gate("story_too_much_german", "story", _story_amount),
               Gate("story_way_over", "story", _story_way_over, counted=False),
               Gate("story_slop", "story", _story_slop, counted=False))

GATES = Gates(STORE)
