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



BANDIT = PromptBandit(STORE, SERVERS)
