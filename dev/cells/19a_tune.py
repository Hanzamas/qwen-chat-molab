class _BanditPin:
    def __init__(self, tls, version):
        self.tls, self.version = tls, version

    def __enter__(self):
        self.prev = getattr(self.tls, "pin", None)
        self.tls.pin = self.version
        return self

    def __exit__(self, *exc):
        self.tls.pin = self.prev
        return False


class PromptBandit:
    """Which version of the boss, quest and correction prompts a request uses. Each has two (v1, the first; v2, a
    stricter rewrite). pick() draws one by Thompson sampling on how often each version passed its gates on the first
    try (prior Beta(1, 1) on both), then gives the other version the pick 10% of the time (FLOOR), so neither starves.
    The counts are the reader's own runs (Gates.tally, never the quality test's or the bench's sink) and belong to one
    model preset: when the preset changes they start again. Off (the Quality checks switch): always v1.
    Stored in meta learn_bandit: {"on", "preset", "stats": {kind: {version: {"n", "ok"}}}}."""

    KEY = "learn_bandit"
    KINDS = ("boss", "quest", "correction")
    VERSIONS = ("v1", "v2")
    FLOOR = 0.1
    LABEL = {"boss": "Boss prompt", "quest": "Quest prompt", "correction": "Correction prompt"}

    def __init__(self, store, servers=None):
        self.store, self.servers = store, servers
        self._tls = threading.local()
        self.rng = random.Random()

    def preset(self):
        """The model preset the stats belong to ("external": a server the chat did not start)."""
        try:
            return str((self.servers.state or {}).get("preset") or "external")
        except Exception:
            return "external"

    def _load(self):
        try:
            d = self.store.meta_get(self.KEY) or {}
        except Exception:
            d = {}
        return d if isinstance(d, dict) else {}

    def on(self):
        return self._load().get("on", True) is not False

    def set_on(self, on):
        """Turn the choice on or off (off: v1 only). The counts stay."""
        with self.store.lock:
            d = self._load()
            d["on"] = bool(on)
            self.store.meta_set(self.KEY, d)
        return self.view()

    def stats(self):
        """{kind: {version: {"n", "ok"}}} of the current preset ({} when the stored counts are another preset's)."""
        d = self._load()
        if d.get("preset") != self.preset():
            return {}
        raw = d.get("stats") if isinstance(d.get("stats"), dict) else {}
        out = {}
        for kind in self.KINDS:
            rows = raw.get(kind) if isinstance(raw.get(kind), dict) else {}
            out[kind] = {}
            for v in self.VERSIONS:
                r = rows.get(v) if isinstance(rows.get(v), dict) else {}
                n = max(0, int(r.get("n") or 0))
                out[kind][v] = {"n": n, "ok": min(n, max(0, int(r.get("ok") or 0)))}
        return out

    def pin(self, version):
        """with BANDIT.pin("v2"): this thread's picks are that version (the bench); None: picked as in play."""
        return _BanditPin(self._tls, version if version in self.VERSIONS else None)

    def pick(self, kind):
        """The version a request of `kind` uses now. Never raises; changes nothing."""
        pinned = getattr(self._tls, "pin", None)
        if pinned in self.VERSIONS:
            return pinned
        forced = os.environ.get("QCHAT_PROMPT_VERSION", "")
        if forced in self.VERSIONS:
            return forced
        try:
            if kind not in self.KINDS or not self.on():
                return "v1"
            rows = self.stats().get(kind) or {}
            draws = {v: self.rng.betavariate(1 + rows.get(v, {}).get("ok", 0),
                                             1 + rows.get(v, {}).get("n", 0) - rows.get(v, {}).get("ok", 0))
                     for v in self.VERSIONS}
            best = max(self.VERSIONS, key=lambda v: draws[v])
            if self.rng.random() < self.FLOOR:
                best = next(v for v in self.VERSIONS if v != best)
            return best
        except Exception:
            return "v1"

    def record(self, kind, version, ok):
        """One run of `kind` with `version` passed its gates on the first try (ok) or not. Counts of another preset are
        dropped first. Never raises."""
        if kind not in self.KINDS or version not in self.VERSIONS:
            return
        try:
            with self.store.lock:
                d = self._load()
                pre = self.preset()
                if d.get("preset") != pre:
                    d = {"on": d.get("on", True) is not False, "preset": pre, "stats": {}}
                stats = d.get("stats") if isinstance(d.get("stats"), dict) else {}
                rows = stats.get(kind) if isinstance(stats.get(kind), dict) else {}
                old = rows.get(version) if isinstance(rows.get(version), dict) else {}
                row = {"n": int(old.get("n") or 0) + 1, "ok": int(old.get("ok") or 0) + int(bool(ok))}
                d["stats"] = {**stats, kind: {**rows, version: row}}
                self.store.meta_set(self.KEY, d)
        except Exception:
            pass

    def view(self):
        """For Quality checks: {"on", "preset", "lines": ["Boss prompt v2 passes first time 78% (9 runs), v1 64% (11
        runs)", ...], "stats"}."""
        st = self.stats()
        lines = []
        for kind in self.KINDS:
            rows = st.get(kind) or {}
            seen = [v for v in self.VERSIONS if rows.get(v, {}).get("n")]
            if not seen:
                continue
            seen.sort(key=lambda v: (-rows[v]["ok"] / rows[v]["n"], v))
            parts = [f"{v} {round(100 * rows[v]['ok'] / rows[v]['n'])}% ({rows[v]['n']} "
                     f"{'run' if rows[v]['n'] == 1 else 'runs'})" for v in seen]
            lines.append(f"{self.LABEL[kind]} {parts[0].split(' ', 1)[0]} passes first time "
                         f"{parts[0].split(' ', 1)[1]}" + "".join(", " + p for p in parts[1:]))
        return {"on": self.on(), "preset": self.preset(), "lines": lines, "stats": st}


class Tuning:
    """Thresholds that follow how the reader is doing, inside fixed limits. A knob per language: after every WINDOW
    outcomes, a pass rate of HIGH or more moves it one step harder, LOW or less one step easier, else it stays.
    boss_cover: the everyday words a boss voicemail must have (GameMixin.BOSS_COVER; outcome: a boss passed or not).
    story_cover: the everyday words the story's target-language lines must have for a beginner reader (Reader.COVER;
    outcome: a quick question answered right without leaning on word hovers). Harder is fewer everyday words. Every
    change goes to the trace (kind "tune") and the log; Reset puts every knob back. Nothing in play shows it: only
    Quality checks. Stored in meta learn_tuning: {"knobs": {"<knob>:<lang>": {"value", "n", "ok"}}, "log": [...]}."""

    KEY = "learn_tuning"
    WINDOW, HIGH, LOW = 5, 0.9, 0.3
    LOG_MAX = 30
    KNOBS = {"boss_cover": {"label": "Boss everyday words", "lo": 0.85, "hi": 0.95, "step": 0.02, "what": "bosses"},
             "story_cover": {"label": "Story everyday words", "lo": 0.80, "hi": 0.90, "step": 0.02,
                             "what": "quick questions"}}
    LANG = {"de": "German", "en": "English", "id": "Indonesian"}

    def __init__(self, store, tracer=None):
        self.store, self.tracer = store, tracer

    def _load(self):
        try:
            d = self.store.meta_get(self.KEY) or {}
        except Exception:
            d = {}
        d = d if isinstance(d, dict) else {}
        knobs = d.get("knobs") if isinstance(d.get("knobs"), dict) else {}
        log = [x for x in d.get("log") or [] if isinstance(x, dict)] if isinstance(d.get("log"), list) else []
        return {"knobs": {k: v for k, v in knobs.items() if isinstance(v, dict)}, "log": log}

    def _bound(self, knob, v):
        k = self.KNOBS[knob]
        return round(min(k["hi"], max(k["lo"], float(v))), 2)

    def value(self, knob, lang, base):
        """The knob's value for `lang` now (base until it moved). Never raises."""
        try:
            if knob not in self.KNOBS:
                return base
            row = self._load()["knobs"].get(f"{knob}:{lang}") or {}
            return self._bound(knob, row["value"]) if row.get("value") is not None else base
        except Exception:
            return base

    def _trace(self, line):
        if self.tracer is None:
            return
        try:
            self.tracer.add({"kind": "tune", "reasons": [line]})
        except Exception:
            pass

    def outcome(self, knob, lang, ok, base):
        """One outcome for the knob of `lang` (ok: passed). Every WINDOW of them it may move a step. Returns the change
        ({"at", "knob", "lang", "from", "to", "rate", "n", "why"}) or None. Never raises."""
        if knob not in self.KNOBS or not lang:
            return None
        try:
            spec = self.KNOBS[knob]
            with self.store.lock:
                d = self._load()
                key = f"{knob}:{lang}"
                row = dict(d["knobs"].get(key) or {})
                cur = self._bound(knob, row["value"]) if row.get("value") is not None else round(float(base), 2)
                n, good = int(row.get("n") or 0) + 1, int(row.get("ok") or 0) + int(bool(ok))
                change = None
                if n >= self.WINDOW:
                    rate = good / n
                    new = cur
                    if rate >= self.HIGH:
                        new, why = self._bound(knob, cur - spec["step"]), "harder"
                    elif rate <= self.LOW:
                        new, why = self._bound(knob, cur + spec["step"]), "easier"
                    if new != cur:
                        change = {"at": time.time(), "knob": knob, "lang": lang, "from": cur, "to": new,
                                  "rate": round(rate, 2), "n": n, "why": why}
                        d["log"] = (d["log"] + [change])[-self.LOG_MAX:]
                        cur = new
                    n, good = 0, 0
                d["knobs"][key] = {"value": cur, "n": n, "ok": good}
                self.store.meta_set(self.KEY, d)
            if change:
                self._trace(self.line(change))
            return change
        except Exception:
            return None

    def line(self, ch):
        """One log entry in plain words."""
        if ch.get("why") == "reset":
            return "Tuning reset: every threshold back to its start."
        spec = self.KNOBS.get(ch.get("knob"), {})
        lang = self.LANG.get(ch.get("lang"), ch.get("lang") or "")
        return (f"{spec.get('label', ch.get('knob'))} ({lang}) {round(100 * ch['from'])}% to {round(100 * ch['to'])}% "
                f"({ch['why']}): {round(ch['rate'] * ch['n'])} of {ch['n']} {spec.get('what', 'runs')} passed")

    def reset(self):
        """Every knob back to its start, the counts cleared (logged). Returns view()."""
        with self.store.lock:
            d = self._load()
            entry = {"at": time.time(), "knob": "", "lang": "", "from": None, "to": None, "rate": None, "n": 0,
                     "why": "reset"}
            self.store.meta_set(self.KEY, {"knobs": {}, "log": (d["log"] + [entry])[-self.LOG_MAX:]})
        self._trace(self.line(entry))
        return self.view()

    def view(self, bases=None):
        """For Quality checks: {"knobs": [{"knob", "lang", "label", "value", "lo", "hi", "n", "window"}], "lines",
        "log": [newest first: {"at", "line", ...}], "moved": any knob off its start}. bases: {knob: start value}."""
        d = self._load()
        bases = bases or {}
        knobs, lines = [], []
        for key in sorted(d["knobs"]):
            knob, _, lang = key.partition(":")
            if knob not in self.KNOBS:
                continue
            spec, row = self.KNOBS[knob], d["knobs"][key]
            val = self._bound(knob, row.get("value")) if row.get("value") is not None else bases.get(knob)
            item = {"knob": knob, "lang": lang, "label": spec["label"], "value": val, "base": bases.get(knob),
                    "lo": spec["lo"], "hi": spec["hi"], "n": int(row.get("n") or 0), "window": self.WINDOW}
            knobs.append(item)
            if val is not None:
                start = f", start {round(100 * item['base'])}%" if item["base"] is not None else ""
                lines.append(f"{spec['label']} ({self.LANG.get(lang, lang)}): {round(100 * val)}% (limits "
                             f"{round(100 * spec['lo'])}-{round(100 * spec['hi'])}%{start}); next check after "
                             f"{self.WINDOW - item['n']} more {spec['what']}")
        log = [{**x, "line": self.line(x)} for x in reversed(d["log"][-10:])]
        moved = any(k["base"] is not None and k["value"] is not None and abs(k["value"] - k["base"]) > 1e-9
                    for k in knobs)
        return {"knobs": knobs, "lines": lines, "log": log, "moved": moved}


BANDIT = PromptBandit(STORE, SERVERS)
TUNE = Tuning(STORE, TRACE)
