class Profile:
    """What the reader knows, from evidence (the learning signals): per item (a word "w:<lang>:<word>", a pattern
    "p:<id>", a grammar type "g:<lang>:<type>", a phrase "c:<id>", a card "v:<id>") a memory strength with a half-life
    model, {h: half-life in days, last, right, wrong, seen, hist (the last graded uses, "1" right / "0" wrong)};
    p(know) = 2^(-days since last / h). A right use doubles h (cap H_MAX) and sets last to now; a wrong one halves h
    (floor H_MIN) and halves today's p (so a fresh mistake is due at once); weak signals (a hover, a replay, a listen)
    move h a little. Cold start: a word of the frequency list inside the reader's band (or of the phrase kit) is known by
    default (COLD_P) until a signal moves it; everything else starts unknown.

    Kept in its own table (profile), one row per item, plus the cursor row CURSOR: the last signal applied. The writer
    thread applies new signals right after it stored them (SignalLog.after), so the profile is derived as they are
    written; a missing cursor (a new or loaded database, a cleared table) rebuilds it from the signals table. The
    signals table keeps the last 20 000 rows; the profile outlives that pruning. Nothing here is trusted for XP."""

    H_MIN, H_MAX, H_COLD, H_NEW = 0.5, 180.0, 4.0, 1.0
    KNOWN, MASTERED_P, MASTERED_RIGHT, COLD_P, WRONG_FLOOR = 0.8, 0.9, 3, 0.85, 0.05
    COLD_TOP = {"A0": 500, "A1": 1000, "A2": 2000, "B1": 4000, "B2": 7000, "C1": 10000}  # the band's frequency list
    WEAK = {"hover": 0.8, "relisten": 0.9, "listen": 1.1, "quest_giveup": 0.8}
    HOVER_SPAN = 600.0   # a listen this soon after a hover of the word is no sign of knowing it
    HIST = 10
    CURSOR = "#cursor"
    ITEM = re.compile(r"(w|g):([a-z]{2}):(.+)|(p|c):(([a-z]{2})_.+)|v:\d+")

    def __init__(self, store, signals=None):
        self.store = store
        self.signals = signals
        self._cold = {}
        if signals is not None:
            signals.after.append(self._catch_up)

    # ---------- the model (pure) ----------

    @classmethod
    def lang_of(cls, item, lang=""):
        """The language of an item: from the item itself, else the signal's."""
        m = cls.ITEM.fullmatch(item or "")
        if not m:
            return None
        return m.group(2) or m.group(6) or (lang if re.fullmatch(r"[a-z]{2}", lang or "") else "")

    @classmethod
    def effect(cls, kind, item, value):
        """What a signal does to an item: "right", "wrong", a factor for h (a weak signal), "listen" (×1.1 unless the
        word was hovered just before) or None (no evidence: skips, bad quests, timings, Too hard / Too easy)."""
        try:
            v = float(value)
        except (TypeError, ValueError):
            return None
        if kind in ("card", "quest_done"):
            return "right" if v >= 1 else "wrong"
        if kind in ("correction", "rebuild"):
            return "right" if v >= 1 else "wrong"
        if kind in ("claim", "boss_reply"):
            return "right" if v >= 1 else 0.8
        if kind == "quiz":
            return 1.2 if v >= 1 else 0.8
        if kind == "shadow":
            return 1.1 if v >= 0.6 else 0.9
        if kind == "listen":
            return "listen"
        return cls.WEAK.get(kind)

    @classmethod
    def blank(cls, item, lang, cold):
        return {"item": item, "lang": lang, "h": cls.H_COLD if cold else cls.H_NEW, "last": 0.0, "right": 0,
                "wrong": 0, "seen": 0, "hist": "", "hover": 0.0}

    @classmethod
    def p(cls, row, now=None, cold=False):
        """p(know) of a row at `now`: graded evidence → 2^(-days since last / h); weak signals only → known by default
        for a cold word (COLD_P, moved by the weak signals' factors on h), else 0."""
        if row is None:
            return cls.COLD_P if cold else 0.0
        h = max(cls.H_MIN, float(row["h"]))
        if not (row["right"] or row["wrong"]):
            if not cold:
                return 0.0
            return 2.0 ** (-cls._cold_age() / h)
        days = max(0.0, ((time.time() if now is None else now) - float(row["last"])) / 86400)
        return 2.0 ** (-days / h)

    @classmethod
    def _cold_age(cls):
        """The age (days) that makes a cold word's p COLD_P at h = H_COLD."""
        return cls.H_COLD * math.log2(1 / cls.COLD_P)

    @classmethod
    def step(cls, row, kind, value, at, cold=False):
        """The row after one signal (a new dict; row None: a blank one). Pure."""
        eff = cls.effect(kind, row["item"] if row else "", value)
        r = dict(row)
        r["seen"] = int(r["seen"]) + 1
        if eff is None:
            return r
        if kind == "hover":
            r["hover"] = max(float(r["hover"]), at)
        if eff == "listen":
            eff = None if at - float(r["hover"]) <= cls.HOVER_SPAN else 1.1
            if eff is None:
                return r
        if isinstance(eff, float):
            r["h"] = max(cls.H_MIN, min(cls.H_MAX, float(r["h"]) * eff))
            return r
        before = cls.p(row, at, cold)
        if eff == "right":
            r["h"] = min(cls.H_MAX, float(r["h"]) * 2)
            r["last"] = max(float(r["last"]), at)
            r["right"] = int(r["right"]) + 1
        else:
            r["h"] = max(cls.H_MIN, float(r["h"]) / 2)
            target = max(cls.WRONG_FLOOR, before / 2)
            r["last"] = at - r["h"] * math.log2(1 / target) * 86400
            r["wrong"] = int(r["wrong"]) + 1
        r["hist"] = (r["hist"] + ("1" if eff == "right" else "0"))[-cls.HIST:]
        return r

    @classmethod
    def status(cls, row, now=None, cold=False):
        """"new" (never tried: no right or wrong use), "mastered" (p ≥ 0.9, right ≥ 3, the last two right), else
        "practising"."""
        if row is None or not (row["right"] or row["wrong"]):
            return "new"
        if (cls.p(row, now, cold) >= cls.MASTERED_P and row["right"] >= cls.MASTERED_RIGHT
                and str(row["hist"]).endswith("11")):
            return "mastered"
        return "practising"

    # ---------- cold start ----------

    def band(self, lang):
        try:
            return Reader.get(self.store, lang)["band"]
        except Exception:
            return "A0"

    def cold_words(self, lang, band):
        """The words known by default at a band: the phrase kit and examples up to it (Reader.known)."""
        key = (lang, band)
        if key not in self._cold:
            self._cold[key] = Reader.known(lang, band)
        return self._cold[key]

    def cold(self, item, band=None, lang=None):
        """Whether a word item is known by default at the band (the reader's own band when none is given)."""
        m = self.ITEM.fullmatch(item or "")
        if not m or m.group(1) != "w":
            return False
        lang, word = m.group(2), m.group(3)
        band = band or self.band(lang)
        r = Freq.rank(word, lang)
        return (r is not None and r <= self.COLD_TOP.get(band, 500)) or word in self.cold_words(lang, band)

    # ---------- applying the signals ----------

    def _catch_up(self, conn):
        """Apply the signals after the cursor (in the writer thread, under the store's lock). The cursor row holds the
        id and the time of the last signal applied; a missing cursor, or one whose signal is gone or another one now (a
        cleared or loaded table), rebuilds the profile from the signals table."""
        top = conn.execute("SELECT MAX(id) FROM signals").fetchone()[0] or 0
        cur = conn.execute("SELECT seen, last FROM profile WHERE item = ?", (self.CURSOR,)).fetchone()
        cursor = int(cur[0]) if cur else None
        if cursor:
            at = conn.execute("SELECT at FROM signals WHERE id = ?", (cursor,)).fetchone()
            if at is None or abs(float(at[0]) - float(cur[1])) > 1e-3:
                cursor = None
        if cursor is None:
            conn.execute("DELETE FROM profile")
            cursor = 0
        if cursor >= top:
            if cur is None or cursor == 0:
                conn.execute("INSERT OR REPLACE INTO profile (item, seen, last) VALUES (?, 0, 0)", (self.CURSOR,))
            return 0
        sigs = conn.execute("SELECT id, at, lang, kind, item, value FROM signals WHERE id > ? ORDER BY id",
                            (cursor,)).fetchall()
        rows, bands = {}, {}
        for s in sigs:
            item = s[4]
            lang = self.lang_of(item, s[2])
            if lang is None:
                continue
            if item not in rows:
                old = conn.execute("SELECT item, lang, h, last, right, wrong, seen, hist, hover FROM profile "
                                   "WHERE item = ?", (item,)).fetchone()
                rows[item] = dict(zip(("item", "lang", "h", "last", "right", "wrong", "seen", "hist", "hover"), old)) \
                    if old else None
            if lang not in bands:
                bands[lang] = self.band(lang) if lang else "A0"
            cold = self.cold(item, bands[lang]) if lang else False
            row = rows[item] or self.blank(item, lang, cold)
            rows[item] = self.step(row, s[3], s[5], float(s[1]), cold)
        conn.executemany("INSERT OR REPLACE INTO profile (item, lang, h, last, right, wrong, seen, hist, hover) "
                         "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                         [(r["item"], r["lang"], r["h"], r["last"], r["right"], r["wrong"], r["seen"], r["hist"],
                           r["hover"]) for r in rows.values() if r])
        conn.execute("INSERT OR REPLACE INTO profile (item, seen, last) VALUES (?, ?, ?)",
                     (self.CURSOR, int(sigs[-1][0]), float(sigs[-1][1])))
        return len(sigs)

    def sync(self, wait=0.0):
        """Bring the profile up to date: wait up to `wait` seconds for queued signals, then apply what is new."""
        try:
            if wait and self.signals is not None:
                self.signals.flush(wait)
            with self.store.lock:
                if self._catch_up(self.store.conn) is not None:
                    self.store.conn.commit()
        except Exception:
            pass

    def rebuild(self):
        """Throw the profile away and derive it again from the signals table."""
        with self.store.lock:
            self.store.conn.execute("DELETE FROM profile")
            self.store.conn.commit()
        self.sync()

    # ---------- reading ----------

    def _rows(self, where="1", args=()):
        return self.store.q(f"SELECT * FROM profile WHERE item != ? AND {where}", (self.CURSOR, *args))

    def view(self, row, now=None, band=None):
        """A row with its p (rounded) and status."""
        cold = self.cold(row["item"], band)
        p = self.p(row, now, cold)
        return {**row, "p": round(p, 3), "status": self.status(row, now, cold), "cold": cold}

    def get(self, item, now=None, sync=True):
        """The row of an item with "p" and "status" (a blank one when there is no evidence)."""
        if sync:
            self.sync()
        r = self.store.one("SELECT * FROM profile WHERE item = ?", (item,))
        if r is None:
            r = self.blank(item, self.lang_of(item) or "", self.cold(item))
        return self.view(r, now)

    def items(self, prefix="", lang=None, now=None, sync=True):
        """Rows (with "p" and "status") whose item starts with prefix, of a language when given."""
        if sync:
            self.sync()
        where, args = "substr(item, 1, ?) = ?", [len(prefix), prefix]
        if lang:
            where += " AND lang = ?"
            args.append(lang)
        bands = {}
        out = []
        for r in self._rows(where, args):
            b = bands.setdefault(r["lang"], self.band(r["lang"]) if r["lang"] else "A0")
            out.append(self.view(r, now, b))
        return out

    def known(self, lang, band=None, now=None):
        """The evidence about words for the game: (known: words with p ≥ KNOWN, unknown: words with evidence and a lower
        p). Words with no evidence go by the band's frequency list (cold start), which the caller applies."""
        known, unknown = set(), set()
        try:
            band = band or self.band(lang)
            for r in self.items(f"w:{lang}:", lang, now):
                cold = self.cold(r["item"], band)
                word = r["item"][5:]
                (known if self.p(r, now, cold) >= self.KNOWN else unknown).add(word)
        except Exception:
            pass
        return known, unknown

    @staticmethod
    def wrong_rate(row):
        n = int(row["right"]) + int(row["wrong"])
        return int(row["wrong"]) / n if n else 0.0

    def weaknesses(self, lang, n=3, now=None, prefixes=("w:", "p:", "g:", "c:", "v:")):
        """Items tried at least twice with the lowest p (then the highest wrong rate)."""
        rows = [r for r in self.items("", lang, now) if r["item"][:2] in prefixes
                and int(r["right"]) + int(r["wrong"]) >= 2]
        rows.sort(key=lambda r: (round(r["p"], 2), -self.wrong_rate(r), -int(r["wrong"]), r["item"]))
        return rows[:n]

    def strengths(self, lang, n=3, now=None, prefixes=("w:", "p:", "g:", "c:", "v:")):
        """Items used right at least twice with the highest p (then the most right uses)."""
        rows = [r for r in self.items("", lang, now) if r["item"][:2] in prefixes and int(r["right"]) >= 2
                and r["p"] >= self.KNOWN]
        rows.sort(key=lambda r: (-round(r["p"], 2), -int(r["right"]), r["item"]))
        return rows[:n]

    def mastered(self, lang, prefix, now=None):
        """How many items of this kind ("w:", "p:", "c:") are mastered."""
        return sum(1 for r in self.items(prefix if prefix != "w:" else f"w:{lang}:", lang, now)
                   if r["status"] == "mastered")


PROFILE = Profile(STORE, SIGNALS)
