class World:
    """Things the code computes so the model cannot fudge them: world clock, player stats (with per-hour rates),
    character status, dice, weather, timeline events, and off-screen events. Everything follows the message tree:
    events attached to messages that are not on the active path are ignored."""

    UNITS = {"menit": 1, "min": 1, "jam": 60, "hour": 60, "hari": 1440, "day": 1440, "minggu": 10080,
             "week": 10080, "bulan": 43200, "month": 43200, "tahun": 525600, "year": 525600}
    MONTHS = {m: i + 1 for i, m in enumerate(
        "januari februari maret april mei juni juli agustus september oktober november desember".split())}

    MAX_ADVANCE = 10 * 525600  # minutes one time event may move the clock (ten years): a typo must not break the story

    def __init__(self, store, cards, stories):
        self.store, self.cards, self.stories = store, cards, stories
        self._skipped = set()  # ids of recorded events that cannot be replayed (logged once)

    # ---------- helpers ----------

    @staticmethod
    def parse_time(text):
        return TXT.parse_datetime(text)

    @staticmethod
    def minutes(label):
        m = re.match(r"\s*(\d+(?:[.,]\d+)?)\s*([a-zA-Z]+)", label or "")
        if not m:
            return 0
        n = float(m.group(1).replace(",", "."))
        unit = next((v for k, v in World.UNITS.items() if m.group(2).lower().startswith(k)), 0)
        return int(n * unit)

    @staticmethod
    def fmt_span(minutes):
        m = int(minutes)
        for unit, size in (("month", 43200), ("week", 10080), ("day", 1440), ("hour", 60)):
            if m >= size:
                n = m / size
                text = f"{n:.0f}" if abs(n - round(n)) < 0.1 else f"{n:.1f}"
                return f"{text} {unit}{'' if text == '1' else 's'}"
        return f"{m} minute{'' if m == 1 else 's'}"

    @staticmethod
    def fmt_time(dt):
        days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        return f"{days[dt.weekday()]} {dt.day} {months[dt.month - 1]} {dt.year} {dt.strftime('%H:%M')}"

    def _events(self, chat_id, path_ids):
        on_path = set(path_ids)
        rows = [r for r in self.store.q("SELECT * FROM status_events WHERE chat_id = ? ORDER BY id", (chat_id,))
                if r["message_id"] is None or r["message_id"] in on_path]
        # In path order, not row order: a late event written for an old message (compaction notes on its cutoff) must
        # not take the player back to where they were then, or return an item they gave away since.
        return self.store.replay_order(rows, list(path_ids))

    @staticmethod
    def _num(v):
        """A number from what a model wrote (5, "5", "+5", "2,5"); None when it is not one."""
        if isinstance(v, bool):
            return None
        if isinstance(v, (int, float)):
            x = float(v)
        else:
            m = re.fullmatch(r"\s*([+-]?\d+(?:[.,]\d+)?)\s*", v) if isinstance(v, str) else None
            if not m:
                return None
            x = float(m.group(1).replace(",", "."))
        return x if math.isfinite(x) else None

    def _skip(self, e, err):
        """A recorded event that cannot be replayed (a word where a stat now needs a number, a date out of range) is
        left out, so one bad value never breaks every prompt of the story. Logged once per event."""
        if e.get("id") in self._skipped:
            return
        self._skipped.add(e.get("id"))
        try:
            self.store.side_log("status_skipped", {"event": e.get("id"), "subject": e.get("subject"), "field": e.get("field"),
                                                   "value": e.get("value"), "error": f"{type(err).__name__}: {err}"[:300]},
                                e.get("chat_id"), e.get("message_id"))
        except Exception:
            pass

    def _story_cards(self, chat_id):
        chat = self.store.chat(chat_id)
        return (chat or {}).get("story_id"), self.stories.cards_of((chat or {}).get("story_id"))

    # ---------- clock and stats ----------

    def start_time(self, cards):
        sc = cards.get("scenario")
        dt = self.parse_time((sc or {}).get("data", {}).get("start_time", "")) if sc else None
        return dt or datetime(2000, 1, 1, 8, 0)

    def stat_defs(self, cards):
        """[{key, label, min, max, start, rate}] from the world card, start values overridden by the scenario."""
        rows = Cards.table_rows(((cards.get("world") or {}).get("data") or {}).get("stats") or [],
                                ["key", "label", "min", "max", "awal", "laju per jam"])
        defs = []
        for cells in rows:

            def num(x, d=None):
                try:
                    return float(str(x).replace(",", "."))
                except (TypeError, ValueError):
                    return d
            if not str(cells[0]).strip():
                continue
            defs.append({"key": str(cells[0]).strip(), "label": str(cells[1] or cells[0]).strip(),
                         "min": num(cells[2]), "max": num(cells[3]), "start": num(cells[4], 0.0), "rate": num(cells[5], 0.0)})
        overrides = Cards.table_rows(((cards.get("scenario") or {}).get("data") or {}).get("start_stats") or [],
                                     ["key", "nilai"])
        for cells in overrides:
            for d in defs:
                if len(cells) > 1 and d["key"] == str(cells[0]).strip():
                    try:
                        d["start"] = float(str(cells[1]).replace(",", "."))
                    except ValueError:
                        pass
        return defs

    def state(self, chat_id, path_ids):
        """Replay events along the active path. Returns clock, turn, player stats, character status."""
        _, cards = self._story_cards(chat_id)
        now = self.start_time(cards)
        defs = {d["key"]: d for d in self.stat_defs(cards)}
        stats = {k: d["start"] for k, d in defs.items()}
        status = {}
        changes = {}
        seen_at = {}  # subject -> field -> world time it was last set

        def clamp(k, v):
            d = defs.get(k)
            if d and d["min"] is not None:
                v = max(d["min"], v)
            if d and d["max"] is not None:
                v = min(d["max"], v)
            return v

        for e in self._events(chat_id, path_ids):
            try:
                val = json.loads(e["value"])
                if e["subject"] == "world" and e["field"] == "time":
                    if e["op"] == "set":
                        t = self.parse_time(str(val))
                        mins = (t - now).total_seconds() / 60 if t else 0
                        now = t or now
                    else:
                        mins = self._num(val)
                        if mins is None:
                            raise ValueError(f"not a number of minutes: {val!r}")
                        mins = min(max(mins, 0.0), self.MAX_ADVANCE)  # the clock never runs back
                        now = now + timedelta(minutes=mins)
                    for k, d in defs.items():
                        if d["rate"] and mins > 0:
                            stats[k] = clamp(k, stats[k] + d["rate"] * mins / 60)
                elif e["subject"] == "player" and e["field"] in defs:
                    x = self._num(val)
                    if x is None:  # e.g. written as text before the card had this stat
                        raise ValueError(f"stat {e['field']} needs a number, not {val!r}")
                    before = stats[e["field"]]
                    stats[e["field"]] = clamp(e["field"], x if e["op"] == "set" else before + x)
                    changes[e["field"]] = {"delta": stats[e["field"]] - before, "reason": e["reason"], "message_id": e["message_id"]}
                else:
                    cur = status.setdefault(e["subject"], {})
                    seen_at.setdefault(e["subject"], {})[e["field"]] = now
                    items = val if isinstance(val, list) else [val]
                    old = cur.get(e["field"])
                    old = old if isinstance(old, list) else ([] if old in (None, "") else [old])
                    if e["op"] == "add":  # a list field that does not exist yet starts as a list
                        cur[e["field"]] = old + [x for x in items if x not in old]
                    elif e["op"] == "remove":
                        cur[e["field"]] = [x for x in old if x not in items]
                    else:
                        cur[e["field"]] = val
            except (ValueError, TypeError, OverflowError, KeyError) as err:
                self._skip(e, err)
        turn = 0
        if path_ids:
            ids = ",".join(str(i) for i in path_ids[-5000:])
            turn = self.store.one(f"SELECT COUNT(*) AS n FROM messages WHERE id IN ({ids}) AND role = 'user' AND ooc = 0")["n"]
        return {"time": now, "time_text": self.fmt_time(now), "turn": turn,
                "stats": [{**defs[k], "value": round(v, 1), "change": changes.get(k)} for k, v in stats.items()],
                "status": status, "seen_at": seen_at}

    def add_event(self, chat_id, message_id, subject, field, value, op="set", reason=""):
        return self.store.x("INSERT INTO status_events (chat_id, message_id, subject, field, op, value, reason, created) "
                            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                            (chat_id, message_id, subject, field, op, json.dumps(value), reason[:300], time.time()))

    def advance(self, chat_id, message_id, minutes, reason=""):
        if minutes:
            self.add_event(chat_id, message_id, "world", "time", float(minutes), op="add", reason=reason)

    def status_update(self, chat_id, message_id, subject, changes, reason=""):
        """changes: {field: value} for text fields, {stat: +n / -n} or {"stat": {"set": n}} for numbers."""
        _, cards = self._story_cards(chat_id)
        defs = {d["key"] for d in self.stat_defs(cards)}
        if not isinstance(changes, dict):
            raise ValueError("changes must be an object {field: value}")
        # Check everything first: a retry after an error must not apply the first half twice.
        planned = []
        for field, v in changes.items():
            if subject == "player" and field in defs:
                if isinstance(v, dict) and "set" in v:
                    planned.append(("player", field, float(str(v["set"]).replace(",", ".")), "set"))
                else:
                    planned.append(("player", field, float(str(v).replace(",", ".").replace("+", "")), "add"))
            elif isinstance(v, dict) and ("add" in v or "remove" in v):
                op = "add" if "add" in v else "remove"
                planned.append((subject, field, v[op], op))
            else:
                planned.append((subject, field, v, "set"))
        for subj, field, value, op in planned:
            self.add_event(chat_id, message_id, subj, field, value, op, reason)
        return [p[1] for p in planned]

    # ---------- dice ----------

    def roll(self, chat_id, message_id, event, odds):
        odds = min(max(float(odds), 0.0), 1.0)
        r = random.random()
        ok = r < odds
        self.store.x("INSERT INTO dice_log (chat_id, message_id, event, odds, roll, success, created) VALUES (?, ?, ?, ?, ?, ?, ?)",
                     (chat_id, message_id, event[:300], odds, r, int(ok), time.time()))
        return {"event": event, "odds": odds, "roll": round(r, 3), "success": ok}

    def dice_for(self, message_ids):
        if not message_ids:
            return {}
        rows = self.store.q(f"SELECT * FROM dice_log WHERE message_id IN ({','.join('?' * len(message_ids))}) ORDER BY id",
                            list(message_ids))
        out = {}
        for r in rows:
            out.setdefault(r["message_id"], []).append({"event": r["event"], "odds": r["odds"], "roll": r["roll"],
                                                        "success": bool(r["success"])})
        return out

    # ---------- weather and timeline ----------

    def weather(self, story_id, cards, dt):
        rows = Cards.table_rows(((cards.get("world") or {}).get("data") or {}).get("climate") or [],
                                ["bulan", "suhu min", "suhu max", "cuaca"])
        pick = None
        for cells in rows:
            key = str(cells[0]).strip().lower()
            if key == str(dt.month) or self.MONTHS.get(key) == dt.month:
                pick = cells
                break
            if key in ("*", "semua", "all") and pick is None:
                pick = cells
        if not pick:
            return None
        rng = random.Random(f"{story_id}-{dt.date().isoformat()}")
        try:
            lo, hi = float(pick[1]), float(pick[2])
        except (TypeError, ValueError):
            lo, hi = 10.0, 20.0
        kinds = [x.strip() for x in str(pick[3] or "clear").split(",") if x.strip()] or ["clear"]
        a = round(rng.uniform(lo, (lo + hi) / 2))
        b = round(rng.uniform((lo + hi) / 2, hi))
        return {"text": f"{rng.choice(kinds)}, {a}° to {b}°C"}

    def due_timeline(self, chat_id, cards, now, path_ids):
        world = cards.get("world")
        if not world:
            return []
        on_path = set(path_ids)
        fired = {r["kind"] for r in self.store.q("SELECT kind, message_id FROM world_events WHERE chat_id = ? AND kind LIKE 'timeline:%'",
                                                 (chat_id,)) if r["message_id"] is None or r["message_id"] in on_path}
        due = []
        for e in self.cards.timeline(world["id"]):
            t = self.parse_time(e["at"])
            if t and t <= now and f"timeline:{e['id']}" not in fired:
                due.append(e)
        return due

    # ---------- off-screen events ----------

    def add_world_event(self, chat_id, message_id, world_time, text, known_to=None, public=False, kind="kejadian"):
        return self.store.x("INSERT INTO world_events (chat_id, message_id, world_time, text, kind, known_to, public, shown, created) "
                            "VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?)",
                            (chat_id, message_id, str(world_time), text[:2000], kind, json.dumps(known_to or []),
                             int(bool(public)), time.time()))

    def world_events(self, chat_id, path_ids, who=None, unseen_only=False, limit=30):
        on_path = set(path_ids)
        rows = self.store.q("SELECT * FROM world_events WHERE chat_id = ? ORDER BY id DESC LIMIT 500", (chat_id,))
        out = []
        for r in rows:
            if r["message_id"] is not None and r["message_id"] not in on_path:
                continue
            known = json.loads(r["known_to"] or "[]")
            if who and not (r["public"] or who in known):
                continue
            # shown = id of the reply that told the player (1 = shown before this was tracked per branch)
            if unseen_only and r["shown"] and (r["shown"] == 1 or r["shown"] in on_path):
                continue
            out.append({**r, "known_to": known})
            if len(out) >= limit:
                break
        return out[::-1]

    def events_after(self, chat_id, after_id, who="player"):
        rows = self.store.q("SELECT * FROM world_events WHERE chat_id = ? AND id > ? ORDER BY id", (chat_id, after_id))
        return [r for r in rows if r["public"] or who in json.loads(r["known_to"] or "[]")]

    def last_event_id(self, chat_id):
        r = self.store.one("SELECT MAX(id) AS m FROM world_events WHERE chat_id = ?", (chat_id,))
        return (r or {}).get("m") or 0

    # ---------- schedules and travel ----------

    SCHEDULE_STALE_HOURS = 4

    @staticmethod
    def _hour_in(spec, hour):
        """'8', '08-12', '22-06', '08:00-12:30' -> whether hour falls inside (end exclusive, wraps at midnight)."""
        nums = [int(x) for x in re.findall(r"(\d{1,2})(?:[:.]\d{2})?", str(spec or ""))]
        if not nums:
            return False
        a, b = (nums[0], nums[1]) if len(nums) > 1 else (nums[0], nums[0] + 1)
        return a <= hour < b if a < b else (hour >= a or hour < b)

    def with_schedule(self, st, cards):
        """Status with locations from the characters' schedules where nobody has seen them for a few hours
        (or ever). Those get location_from = 'jadwal'."""
        out = {k: dict(v) for k, v in st["status"].items()}
        now = st["time"]
        for ch in (cards or {}).get("character", []):
            rows = Cards.table_rows(ch["data"].get("schedule") or [], ["jam", "lokasi", "kegiatan"])
            if not rows:
                continue
            if str((st["status"].get(ch["name"]) or {}).get("keadaan") or "").lower() in ("ditahan", "pingsan", "mati", "pergi"):
                continue
            seen = (st.get("seen_at") or {}).get(ch["name"], {}).get("location")
            if seen and (now - seen).total_seconds() < self.SCHEDULE_STALE_HOURS * 3600:
                continue
            row = next((r for r in rows if self._hour_in(r[0], now.hour)), None)
            if row and row[1]:
                cur = out.setdefault(ch["name"], {})
                cur.update(location=row[1], location_from="jadwal")
                if row[2]:
                    cur["activity"] = row[2]
        return out

    @staticmethod
    def travel_minutes(cards, a, b):
        """Minutes between two places from the world card, either direction; None if unknown."""
        norm = lambda s: re.sub(r"\s+", " ", str(s or "").strip().lower())
        a, b = norm(a), norm(b)
        if not a or not b or a == b:
            return None
        rows = Cards.table_rows(((cards.get("world") or {}).get("data") or {}).get("locations") or [], ["dari", "ke", "menit"])
        for r in rows:
            x, y = norm(r[0]), norm(r[1])
            if {x, y} == {a, b} or (x in a and y in b) or (x in b and y in a):
                try:
                    return int(float(str(r[2]).replace(",", ".")))
                except ValueError:
                    return None
        return None

    def travel_from(self, cards, here):
        rows = Cards.table_rows(((cards.get("world") or {}).get("data") or {}).get("locations") or [], ["dari", "ke", "menit"])
        norm = lambda s: re.sub(r"\s+", " ", str(s or "").strip().lower())
        out = []
        for r in rows:
            if norm(r[0]) == norm(here):
                out.append((r[1], r[2]))
            elif norm(r[1]) == norm(here):
                out.append((r[0], r[2]))
        return out

    def mark_shown(self, ids, message_id):
        """Remember which reply told the player: a reroll on another branch still gets the news."""
        if ids:
            self.store.x(f"UPDATE world_events SET shown = ? WHERE id IN ({','.join('?' * len(ids))})",
                         [int(message_id) if message_id and int(message_id) != 1 else 2] + list(ids))


class Threads:
    """Open story threads on the active branch: promises, mysteries, clues, debts, grudges, appointments.
    A thread can have a deadline on the world clock; overdue ones are pointed out to the GM and the world tick."""

    KINDS = ("janji", "janji temu", "misteri", "petunjuk", "utang", "dendam", "rencana", "lain")
    CLOSED = ("selesai", "gagal", "batal")

    def __init__(self, store):
        self.store = store

    def open(self, chat_id, message_id, kind, title, text="", who="", due="", opened_at=""):
        title = (title or "").strip()
        if not title:
            raise ValueError("empty title")
        kind = kind if kind in self.KINDS else "lain"
        due_dt = TXT.parse_datetime(due) if due else None
        if due and not due_dt:
            raise ValueError("due must be YYYY-MM-DD HH:MM")
        chat = self.store.chat(chat_id) or {}
        who = ", ".join(who) if isinstance(who, list) else str(who or "")
        for r in self.list(chat_id):  # already open on this branch: the same thread, not a new one
            if r["kind"] == kind and TXT.jaccard(r["title"], title) >= 0.6:
                return r["id"]
        return self.store.x("INSERT INTO threads (story_id, chat_id, message_id, kind, title, text, who, due, opened_at, created) "
                            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                            (chat.get("story_id"), chat_id, message_id, kind, title[:200], (text or "")[:1500], who[:300],
                             due_dt.strftime("%Y-%m-%d %H:%M") if due_dt else "", str(opened_at or ""), time.time()))

    def close(self, chat_id, message_id, thread_id, status="selesai", note=""):
        status = status if status in self.CLOSED + ("terbuka",) else "selesai"
        self.store.x("INSERT INTO thread_events (thread_id, chat_id, message_id, status, note, created) VALUES (?, ?, ?, ?, ?, ?)",
                     (int(thread_id), chat_id, message_id, status, (note or "")[:500], time.time()))

    def list(self, chat_id, now=None, include_closed=False):
        """Threads visible on this branch with their current status; overdue ones flagged and first."""
        chats = self.store.lineage(chat_id)
        if not chats:
            return []
        vis = self.store.visible_ids(chat_id)
        marks = ",".join("?" * len(chats))
        rows = [r for r in self.store.q(f"SELECT * FROM threads WHERE chat_id IN ({marks}) ORDER BY id", list(chats))
                if not r["message_id"] or r["message_id"] in vis]
        events = {}
        for e in self.store.q(f"SELECT * FROM thread_events WHERE chat_id IN ({marks}) ORDER BY id", list(chats)):
            if not e["message_id"] or e["message_id"] in vis:
                events[e["thread_id"]] = e
        out = []
        for r in rows:
            e = events.get(r["id"])
            r["status"] = e["status"] if e else "terbuka"
            r["note"] = e["note"] if e else ""
            due = TXT.parse_datetime(r["due"]) if r["due"] else None
            r["overdue"] = bool(due and now and due <= now and r["status"] == "terbuka")
            r["due_soon"] = bool(due and now and not r["overdue"] and (due - now).total_seconds() <= 3600)
            if include_closed or r["status"] == "terbuka":
                out.append(r)
        return sorted(out, key=lambda r: (not r["overdue"], not r["due_soon"], r["due"] or "9999", -r["id"]))

    @staticmethod
    def line(r):
        bits = [r["who"]] if r["who"] else []
        if r["due"]:
            bits.append("due " + r["due"] + (" (OVERDUE)" if r["overdue"] else " (soon)" if r["due_soon"] else ""))
        return f"- #{r['id']} [{r['kind']}] {r['title']}{' (' + '; '.join(bits) + ')' if bits else ''}" + (
            f": {r['text'][:200]}" if r["text"] else "")


THREADS = Threads(STORE)


class Relations:
    """How characters feel about each other, as a running score (-100..100) with the reason for every change,
    on the active branch. 'player' is the player's character. A change can also name what a is to b from then on
    (kind: family, friend, lover, ex, rival, enemy, mentor...): the latest named kind holds, so a bond that turns
    (friend -> rival) is one more row, never a rewrite, and follows the branch like the score."""

    KINDS = ("keluarga", "sahabat", "teman", "kekasih", "mantan", "rival", "musuh", "mentor", "murid", "atasan",
             "bawahan", "rekan", "kenalan", "utang budi")
    WORDS = {"family": "keluarga", "best friend": "sahabat", "friend": "teman", "lover": "kekasih", "partner": "kekasih",
             "ex": "mantan", "enemy": "musuh", "student": "murid", "boss": "atasan", "subordinate": "bawahan",
             "colleague": "rekan", "coworker": "rekan", "acquaintance": "kenalan", "debt": "utang budi",
             "debtor": "utang budi"}

    def __init__(self, store):
        self.store = store

    @classmethod
    def norm_kind(cls, kind):
        """A kind as stored: the Indonesian word for a known one, any other short label lowercased, '' for none."""
        k = re.sub(r"\s+", " ", str(kind or "").strip().lower())[:30]
        if k in ("none", "-", "tidak ada", "n/a", "null"):
            return ""
        return cls.WORDS.get(k, k)

    def change(self, chat_id, message_id, a, b, delta, reason="", world_time="", kind=""):
        delta = max(-20.0, min(20.0, float(delta)))
        return self.store.x("INSERT INTO relations_log (chat_id, message_id, a, b, delta, reason, world_time, created, kind) "
                            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (chat_id, message_id, a, b, delta, (reason or "")[:300],
                                                                   str(world_time or ""), time.time(),
                                                                   self.norm_kind(kind)))

    def log(self, chat_id):
        chats = self.store.lineage(chat_id)
        if not chats:
            return []
        vis = self.store.visible_ids(chat_id)
        rows = self.store.q(f"SELECT * FROM relations_log WHERE chat_id IN ({','.join('?' * len(chats))}) ORDER BY id",
                            list(chats))
        return [r for r in rows if not r["message_id"] or r["message_id"] in vis]

    def scores(self, chat_id):
        """{(a, b): {"score", "last", "kind"}}: a's feeling toward b, with the latest reason and the latest named
        kind of bond ('' when none was named)."""
        out = {}
        for r in self.log(chat_id):
            cur = out.setdefault((r["a"], r["b"]), {"score": 0.0, "last": "", "kind": ""})
            cur["score"] = max(-100.0, min(100.0, cur["score"] + r["delta"]))
            cur["last"] = r["reason"]
            cur["mid"] = r["message_id"]
            if r.get("kind"):
                cur["kind"] = r["kind"]
        return out

    @staticmethod
    def word(score):
        for limit, w in ((-60, "hate"), (-25, "dislike"), (-5, "cold"), (5, "neutral"), (25, "friendly"), (60, "close")):
            if score < limit:
                return w
        return "very close"


class Lang:
    """The player character's level in the story's target language (Style: target_lang): the Persona's skill row for
    that language, plus what play earned (writing it, rolls in it, weeks lived among it). The level sets how long and
    how hard the other characters' lines in that language are. Every such line is always translated."""

    NAMES = {"de": ("jerman", "german", "deutsch"), "fr": ("prancis", "french", "français", "francais"),
             "es": ("spanyol", "spanish", "español", "espanol"), "nl": ("belanda", "dutch", "nederlands"),
             "it": ("italia", "italian", "italiano"), "ja": ("jepang", "japanese"), "en": ("inggris", "english")}
    LABEL = {"de": "German", "fr": "French", "es": "Spanish", "nl": "Dutch", "it": "Italian", "ja": "Japanese",
             "en": "English"}
    # (up to this value, band, words per line from-to, what the lines may hold)
    BANDS = [(20, "A1", 3, 6, "everyday words, simple present-tense sentences"),
             (40, "A2", 5, 10, "Perfekt, simple questions and answers"),
             (60, "B1", 8, 15, "compound sentences (weil, dass, wenn), a few idioms"),
             (80, "B2", 12, 25, "normal speed, idioms, light dialect"),
             (100, "C1", 15, 40, "like a native speaker, slang allowed")]
    DEFAULT_BASE = 40
    XP_FIELD = "_lang_xp"
    WEEK_XP = 3

    @classmethod
    def code(cls, cards):
        raw = str((((cards or {}).get("style") or {}).get("data") or {}).get("target_lang") or "").strip().lower()
        if not raw:
            return ""
        if raw in cls.NAMES:
            return raw
        return next((k for k, names in cls.NAMES.items() if any(n in raw for n in names)), raw if len(raw) == 2 else "")

    @classmethod
    def is_skill(cls, skill, code):
        s = str(skill or "").lower()
        return bool(code) and any(n in s for n in cls.NAMES.get(code, ()))

    @classmethod
    def band(cls, value):
        return next(b for b in cls.BANDS if value <= b[0] or b is cls.BANDS[-1])

    @classmethod
    def of(cls, cards, st, start):
        code = cls.code(cards)
        if not code:
            return None
        rows = (((cards.get("persona") or {}).get("data") or {}).get("skill_levels")) or []
        row = next((r for r in rows if r and cls.is_skill(r[0], code)), None)
        try:
            base = float(str(row[1]).replace(",", ".")) if row and len(row) > 1 else cls.DEFAULT_BASE
        except ValueError:
            base = cls.DEFAULT_BASE
        xp = float(((st["status"].get("player") or {}).get(cls.XP_FIELD)) or 0)
        weeks = max(0, int((st["time"] - start).total_seconds() // (7 * 86400)))
        value = max(0.0, min(100.0, base + xp + cls.WEEK_XP * weeks))
        _, band, lo, hi, desc = cls.band(value)
        return {"code": code, "label": cls.LABEL.get(code, code), "base": base, "xp": xp, "weeks": weeks,
                "value": int(round(value)), "band": band, "lo": lo, "hi": hi, "desc": desc}

    @classmethod
    def gain(cls, world, chat_id, mid, st, points, reason):
        """Add points on the branch through mid (a reroll takes them back with the reply)."""
        cur = float(((st["status"].get("player") or {}).get(cls.XP_FIELD)) or 0)
        world.add_event(chat_id, mid, "player", cls.XP_FIELD, round(cur + points, 2), "set", reason)


class Reader:
    """The READER's level per language: the person at the screen, not their story character (Lang is the character's
    level and still decides what the character understands). Global, not per story: meta learn_reader =
    {lang: {"value": 0-100, "set_at": ts, "earned": points from play, "unlocked": band index reached (by a boss, by
    hand or by "Too easy"), "ready_for": band index whose boss_ready was celebrated, "history": [[ts, value, reason],
    ...]}}. Points earned in play fill the bar only up to the top of the unlocked band: the next band is earned by
    beating the boss. In game mode (chat setting learn_game) the reader's band sizes the target-language lines the
    story writes."""

    KEY = "learn_reader"
    # (up to this value, band, friendly name)
    BANDS = [(10, "A0", "Starter"), (25, "A1", "Beginner"), (45, "A2", "Explorer"), (65, "B1", "Talker"),
             (85, "B2", "Storyteller"), (100, "C1", "Native-like")]
    DEFAULT = {"en": 55.0}  # the reader already follows English narration
    BASE = 5.0              # any other language starts at A0
    # words per target-language line the reader is shown, by band (B1 and up: the character's level, as without game mode)
    SIZES = {"A0": (1, 4), "A1": (3, 6), "A2": (5, 10)}
    EXAMPLES = {"de": '"Hallo!", "Danke!", "Ja, klar.", "Komm!", "Alles gut?", "Keine Ahnung."',
                "en": '"Hi!", "Thanks!", "Yeah, sure.", "Come on!", "You okay?", "No idea."'}

    @staticmethod
    def game_on(c):
        """Game mode for a chat context (Prompt.ctx): the chat setting learn_game, by default on for stories whose
        Style has a target language."""
        s = (c or {}).get("settings") or {}
        if s.get("learn_game") is not None:
            return bool(s.get("learn_game"))
        return (c or {}).get("kind") in ("rp", "group") and bool(Lang.code((c or {}).get("cards")))

    @classmethod
    def en_on(cls, c):
        """The English track of game mode (chat setting learn_game_en): English gets its own level, quests and boss
        beside the story's language. By default on in game mode when the story's language is not English."""
        if not cls.game_on(c):
            return False
        code = Lang.code((c or {}).get("cards"))
        if not code or code == "en":
            return False
        s = (c or {}).get("settings") or {}
        return True if s.get("learn_game_en") is None else bool(s.get("learn_game_en"))

    @classmethod
    def default(cls, lang):
        return cls.DEFAULT.get(lang, cls.BASE)

    @classmethod
    def band(cls, value):
        """(band, index, value where the band starts, value where it ends)."""
        lo = 0.0
        for i, (hi, name, _) in enumerate(cls.BANDS):
            if value <= hi or i == len(cls.BANDS) - 1:
                return name, i, lo, float(hi)
            lo = float(hi)

    @classmethod
    def order(cls, band):
        return next((i for i, b in enumerate(cls.BANDS) if b[1] == band), -1)

    @classmethod
    def start_of(cls, band):
        """The lowest value inside a band."""
        i = cls.order(band)
        return 0.0 if i <= 0 else round(cls.BANDS[i - 1][0] + 0.1, 1)

    @classmethod
    def raw(cls, store):
        data = store.meta_get(cls.KEY) or {}
        return data if isinstance(data, dict) else {}

    @classmethod
    def value(cls, store, lang):
        row = cls.raw(store).get(lang)
        try:
            return max(0.0, min(100.0, float(row["value"]))) if isinstance(row, dict) else cls.default(lang)
        except (KeyError, TypeError, ValueError):
            return cls.default(lang)

    @classmethod
    def unlocked_of(cls, row, value):
        """The highest band index reached (row "unlocked"); a row from before bands were earned gets its value's band,
        so no one is moved down."""
        u = (row or {}).get("unlocked") if isinstance(row, dict) else None
        if isinstance(u, (int, float)) and not isinstance(u, bool) and 0 <= int(u) < len(cls.BANDS):
            return int(u)
        return cls.band(value)[1]

    @classmethod
    def cap(cls, value, unlocked):
        """How high points earned in play can take the value: the top of the higher of its band and the unlocked one."""
        return float(cls.BANDS[max(cls.band(value)[1], int(unlocked))][0])

    @classmethod
    def info(cls, lang, value, unlocked=None):
        """{"lang", "value", "band", "next_band", "progress" (0..1 within the band), "label", "stars" (0-5: 5 is a full
        bar), "full" (the value is at the cap: the boss is next), "unlocked" (band name), "cap"}."""
        name, i, lo, hi = cls.band(value)
        nxt = cls.BANDS[i + 1][1] if i + 1 < len(cls.BANDS) else None
        progress = max(0.0, min(1.0, (value - lo) / max(1e-9, hi - lo)))
        unl = i if unlocked is None else max(0, min(len(cls.BANDS) - 1, int(unlocked)))
        cap = cls.cap(value, unl)
        full = value >= cap - 1e-6
        stars = 5 if full else min(4, int(progress * 5 + 1e-6))
        return {"lang": lang, "value": round(value, 2), "band": name, "next_band": nxt, "progress": round(progress, 3),
                "label": f"{name} {cls.BANDS[i][2]}", "stars": stars, "full": full, "unlocked": cls.BANDS[unl][1],
                "cap": cap}

    @classmethod
    def get(cls, store, lang):
        """Reader.info of the stored value and unlocked band."""
        v = cls.value(store, lang)
        return cls.info(lang, v, cls.unlocked_of(cls.raw(store).get(lang), v))

    @classmethod
    def rule(cls, band, label, narr, code):
        """How the story sizes the target-language lines for a reader at this band ("" from B1 up)."""
        ex = cls.EXAMPLES.get(code, "")
        if band == "A0":
            return (f"at most 2-3 short {label} phrases in this reply, 1-4 words each, only the most common words and "
                    f"fixed expressions (greetings, thanks, yes/no{', ' + ex if ex else ''}). Everything else the "
                    f"characters say is written in {narr}.")
        if band == "A1":
            return (f"3-5 {label} lines in this reply, 3-6 words each, present tense, everyday words. Everything else the "
                    f"characters say is written in {narr}.")
        if band == "A2":
            return (f"most short lines in {label}, 5-10 words each, everyday words; longer speeches are written in "
                    f"{narr}.")
        return ""

    # ---------- quality gates of game mode ----------

    # What a reply may show a beginner, by band: (most target-language lines or None, most words in a line, the common
    # words that should cover them: the top N of the frequency list). Twice the lines or words is far too much.
    LIMITS = {"A0": (3, 4, 500), "A1": (5, 6, 1000), "A2": (None, 10, 2000)}
    COVER = 0.85

    @staticmethod
    def names(cards):
        """The words of the story's names (characters with their aliases, the player's character), lowercase: they are
        no vocabulary."""
        cards = cards or {}
        names = [x.get("name") for x in cards.get("character") or [] if isinstance(x, dict)]
        names += [a for x in cards.get("character") or [] if isinstance(x, dict)
                  for a in ((x.get("data") or {}).get("aliases") or [])]
        names.append((cards.get("persona") or {}).get("name"))
        return {w for n in names if n for w in Freq.tokens(n)}

    @classmethod
    def known(cls, code, band):
        """Words the reader is shown at this band anyway: the phrase kit up to that band and the band's examples. They
        count as known whatever the frequency list says ("Hallo", "Kaffee")."""
        top = cls.order(band)
        out = {w for ch in GAME_CHUNKS.get(code, []) if cls.order(ch["band"]) <= top
               for w in Freq.tokens(ch["text"].replace("___", " "))}
        return out | set(Freq.tokens(cls.EXAMPLES.get(code, "")))

    @classmethod
    def amount(cls, lines, code, band, skip=(), known=(), unknown=(), cover=None):
        """Whether the target-language lines of a reply suit a reader at a beginner band (no model involved). None when
        they do (or the band has no limits), else {"lines", "longest", "coverage", "max_lines", "max_words", "top",
        "why": [what is over], "way_over": twice the lines or the words}. known / unknown: the reader's own evidence
        (the profile): known words count as everyday words, unknown ones never do. cover: the everyday words' share to
        reach (COVER unless the tuning moved it)."""
        if band not in cls.LIMITS or not lines:
            return None
        max_lines, max_words, top = cls.LIMITS[band]
        sizes = [len(Freq.tokens(x)) for x in lines]
        longest = max(sizes)
        cov = Freq.coverage(" ".join(lines), code, top, skip=skip, known=cls.known(code, band) | set(known or ()),
                            unknown=unknown)
        why = []
        if max_lines and len(lines) > max_lines:
            why.append(f"{len(lines)} lines (at most {max_lines})")
        if longest > max_words:
            why.append(f"a line of {longest} words (at most {max_words})")
        need = cls.COVER if cover is None else cover
        if cov < need:
            why.append(f"{round(cov * 100)}% everyday words (at least {round(need * 100)}%)")
        if not why:
            return None
        return {"lines": len(lines), "longest": longest, "coverage": round(cov, 3), "max_lines": max_lines,
                "max_words": max_words, "top": top, "why": why,
                "way_over": bool((max_lines and len(lines) > 2 * max_lines) or longest > 2 * max_words)}

    @staticmethod
    def amount_fix(band, label, narr):
        """The note for the next turn when a reply had too much of the target language for the reader."""
        if band == "A0":
            rule = f"at most 3 short {label} phrases of 1-4 everyday words; say everything else in {narr}."
        elif band == "A1":
            rule = f"at most 5 short {label} lines of 3-6 everyday words; say everything else in {narr}."
        else:
            rule = f"{label} lines of at most 10 everyday words; say longer speeches in {narr}."
        return f"The previous turn had too much {label} for a reader at {band}: {rule}"

    @staticmethod
    def gate(store, key, n=1):
        """Count a decision of a quality gate (meta learn_stats["gates"]), for the page's quality line."""
        if not n:
            return
        with store.lock:
            stats = store.meta_get("learn_stats") or {}
            gates = dict(stats.get("gates") or {})
            gates[key] = int(gates.get(key) or 0) + int(n)
            stats["gates"] = gates
            store.meta_set("learn_stats", stats)


RELATIONS = Relations(STORE)


class Notes:
    """The blackboard: what the checkers (archivist, character guard, the code checks) found in a reply, as structured
    notes the narrator reads on the next turns instead of a rewrite (redirect, do not block). Writes are validated
    (known kinds and severities, cut to size, no duplicate of an open note) and only append or change a status.
    A note belongs to the reply it is about: it counts on the branches that reply is on, for `ttl` player turns."""

    SEVERITY = ("low", "mid", "high")
    STATUS = ("open", "done", "dismissed")
    AGENTS = ("archivist", "guard", "code", "gm", "user")

    def __init__(self, store):
        self.store = store

    WORDS = {"minor": "low", "small": "low", "medium": "mid", "moderate": "mid", "major": "high",
             "severe": "high", "critical": "high", "serious": "high", "rendah": "low", "sedang": "mid",
             "tinggi": "high", "berat": "high"}

    @classmethod
    def severity(cls, s, default="mid"):
        """A model's severity word as low/mid/high; missing or unknown: default."""
        s = str(s or "").strip().lower()
        s = cls.WORDS.get(s, s)
        return s if s in cls.SEVERITY else default

    def add(self, chat_id, message_id, agent, kind, text, severity="mid", who="", evidence="", fix="", ttl=3):
        text = " ".join(str(text or "").split())[:400]
        if not text:
            return None
        agent = agent if agent in self.AGENTS else "code"
        severity = self.severity(severity)
        kind = re.sub(r"[^a-z_]+", "_", str(kind or "other").lower()).strip("_")[:30] or "other"
        who = str(who or "")[:80]
        try:
            ttl = max(1, min(10, int(ttl)))
        except (TypeError, ValueError):
            ttl = 3
        with self.store.lock:  # check-then-insert: two checkers writing the same finding at once keep one
            for r in self.store.q("SELECT id, text FROM notes WHERE chat_id = ? AND status = 'open' AND kind = ? AND who = ? "
                                  "AND (message_id = ? OR message_id IS NULL) ORDER BY id DESC LIMIT 30",
                                  (chat_id, kind, who, message_id)):
                if TXT.jaccard(r["text"], text) >= 0.6:
                    return r["id"]
            return self.store.x("INSERT INTO notes (chat_id, message_id, agent, kind, severity, who, text, evidence, fix, ttl, "
                                "created) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                                (chat_id, message_id, agent, kind, severity, who, text,
                                 " ".join(str(evidence or "").split())[:300], " ".join(str(fix or "").split())[:300], ttl,
                                 time.time()))

    def move(self, old_mid, new_mid, below="high"):
        """Strict mode rewrote a reply: its open findings below `below` were not part of the correction, so they follow
        the new version (copied: the old version keeps them, for a player who swipes back to it)."""
        keep = self.SEVERITY[:self.SEVERITY.index(below)] if below in self.SEVERITY else self.SEVERITY
        if not keep or not new_mid or new_mid == old_mid:
            return 0
        n = 0
        with self.store.lock:
            have = self.store.q("SELECT kind, who, text FROM notes WHERE message_id = ? AND status = 'open'", (new_mid,))
            # the code's own checks (repetition, phrases) measured the new version already: only the checkers' move
            for r in self.store.q(f"SELECT * FROM notes WHERE message_id = ? AND status = 'open' AND agent IN "
                                  f"('archivist', 'guard') AND severity IN ({','.join('?' * len(keep))})",
                                  (old_mid, *keep)):
                if any(h["kind"] == r["kind"] and h["who"] == r["who"] and TXT.jaccard(h["text"], r["text"]) >= 0.6
                       for h in have):
                    continue
                self.store.x("INSERT INTO notes (chat_id, message_id, agent, kind, severity, who, text, evidence, fix, "
                             "status, ttl, created) SELECT chat_id, ?, agent, kind, severity, who, text, evidence, fix, "
                             "status, ttl, ? FROM notes WHERE id = ?", (new_mid, time.time(), r["id"]))
                n += 1
        return n

    def set_status(self, nid, status):
        if status in self.STATUS:
            self.store.x("UPDATE notes SET status = ? WHERE id = ?", (status, int(nid)))

    def for_message(self, mid):
        return self.store.q("SELECT * FROM notes WHERE message_id = ? ORDER BY id", (int(mid),))

    def open(self, chat_id, path, limit=8):
        """Open notes about replies on this path that are still fresh: fewer than `ttl` player turns came after the
        reply. Most severe first, then newest. Nothing is changed by reading (no race with the checkers writing)."""
        chats = self.store.lineage(chat_id)
        if not chats or not path:
            return []
        pos = {m["id"]: i for i, m in enumerate(path)}
        users_after = [0] * (len(path) + 1)
        for i in range(len(path) - 1, -1, -1):
            # an out-of-character question is not a story turn: it does not use up a note
            users_after[i] = users_after[i + 1] + (1 if path[i]["role"] == "user" and not path[i].get("ooc") else 0)
        rows = self.store.q(f"SELECT * FROM notes WHERE chat_id IN ({','.join('?' * len(chats))}) AND status = 'open' "
                            f"ORDER BY id DESC LIMIT 300", list(chats))
        out = []
        for r in rows:
            i = pos.get(r["message_id"])
            if i is None:
                continue  # about a reply on another branch, or one deleted or swiped away
            # the turn's own player message is after the reply's parent: the reply itself is followed by 0 user turns
            # until the player answers it; the note is read on the next `ttl` turns
            if users_after[i + 1] > r["ttl"]:
                continue
            out.append({**r, "left": r["ttl"] - users_after[i + 1]})
        rank = {"high": 0, "mid": 1, "low": 2}
        out.sort(key=lambda r: (rank.get(r["severity"], 1), -r["id"]))
        return out[:limit]

    def carry(self, old_chat, old_path, new_chat, new_mid):
        """Continue in a new chat: the open notes the old chat's next turn would read go along, on the new chat's last
        carried message, with the turns they had left. Returns how many."""
        n = 0
        for r in self.open(old_chat, old_path, limit=20):
            if int(r.get("left") or 0) <= 0:
                continue  # read for the last time on the old chat's last turn
            self.store.x("INSERT INTO notes (chat_id, message_id, agent, kind, severity, who, text, evidence, fix, status, ttl, "
                         "created) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'open', ?, ?)",
                         (new_chat, new_mid, r["agent"], r["kind"], r["severity"], r["who"], r["text"], r["evidence"],
                          r["fix"], int(r["left"]), time.time()))
            n += 1
        return n

    @staticmethod
    def line(r):
        who = f" · {r['who']}" if r["who"] else ""
        fix = f" → {r['fix']}" if r["fix"] else ""
        return f"- [{r['severity']}] {r['kind']}{who}: {r['text']}{fix}"

    def counts(self, chat_id=None, mids=None):
        """{kind: n} and {severity: n} of notes (a chat's, or the given replies'), for the bench and the trace."""
        if mids is not None:
            mids = [int(m) for m in mids]
            if not mids:
                return {"kinds": {}, "severity": {}, "total": 0}
            rows = self.store.q(f"SELECT kind, severity FROM notes WHERE message_id IN ({','.join('?' * len(mids))})", mids)
        else:
            rows = self.store.q("SELECT kind, severity FROM notes WHERE chat_id = ?", (chat_id,))
        kinds, sev = {}, {}
        for r in rows:
            kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1
            sev[r["severity"]] = sev.get(r["severity"], 0) + 1
        return {"kinds": kinds, "severity": sev, "total": len(rows)}

    def clean(self, chat_id, path):
        """The blackboard's cleaner: open notes of this chat about replies no longer on any path it can reach (deleted
        messages) are closed, so the table does not grow with notes nobody can read."""
        ids = [r["id"] for r in self.store.q("SELECT n.id FROM notes n LEFT JOIN messages m ON m.id = n.message_id "
                                             "WHERE n.chat_id = ? AND n.status = 'open' AND n.message_id IS NOT NULL "
                                             "AND m.id IS NULL", (chat_id,))]
        for i in range(0, len(ids), 500):
            part = ids[i:i + 500]
            self.store.x(f"UPDATE notes SET status = 'done' WHERE id IN ({','.join('?' * len(part))})", part)
        return len(ids)


NOTES = Notes(STORE)
WORLD = World(STORE, CARDS, STORIES)

class Invariants:
    """Rules of the world the code checks after a turn, with no model call: the state ledger before and after the turn,
    the events the turn recorded, and who speaks in the reply. Certain where the ledger is certain (it never guesses),
    so a finding is a note on the board (agent "code") and a flag on the reply, never a rewrite:
    - state: a character who was dead or unconscious before the turn and still is after it speaks;
    - location: a character the ledger put somewhere else (lately, and after the player's own last move) speaks in the
      player's scene (a phone, a letter or a radio in that paragraph is fine);
    - item: the turn took an item from someone whose recorded inventory did not hold it (an inventory never recorded
      proves nothing: the cards may give them things the ledger never saw);
    - time: the player moved between two places faster than the world card's travel time, or the clock went back;
    - knowledge: a character's own words carry a telltale of a secret they do not hold (a code, a number, a rare name
      that is no person's or place's): the guard reads meaning, this catches the exact leak. Mid, not high: a telltale
      can be a coincidence.
    Speech is given to a character only when the sentence leading into a quote or the one after it names them alone, and
    the player ("you", "kamu", the persona) is not the one acting there."""

    DEAD = ("mati", "tewas", "meninggal", "dead")
    OUT = ("pingsan", "unconscious")
    REMOTE = re.compile(r"(?i)\b(telepon|telpon|ponsel|hp|handphone|video ?call|panggilan|phone|call(?:ed|ing)?|anruf|"
                        r"telefon\w*|handy|walkie|radio|surat|letter|brief|pesan|message|nachricht|chat|sms|whatsapp|wa|"
                        r"speaker|interkom|intercom|rekaman|recording|voicemail|mimpi|dream|traum|ingatan|kenangan|"
                        r"flashback|memory|erinnerung|makam|kuburan|nisan|jasad|mayat|jenazah|pemakaman|grave|tomb|"
                        r"funeral|corpse|body|grab|friedhof|beerdigung|leiche|foto|photo|bild)\b")
    # a sentence whose subject is the player's side: a quote beside it may be theirs
    YOU_ACTS = re.compile(r"(?i)^\W*(you|kamu|kau|engkau|anda|du|ihr)(?!\w)")
    QUOTE = re.compile(r'["“„«»]([^"“”„«»\n]{2,400})["”“«»]')
    # speech given to the player's side outside the quotes ("katamu", "you whisper", "sagst du"): the line may be theirs
    YOU = re.compile(r"(?i)(?<!\w)((kata|tanya|jawab|bisik|seru|ucap|teriak|gumam|balas)mu|(kamu|kau|anda) (ber)?(kata|bilang|"
                     r"tanya|jawab|bisik|seru|ucap|teriak|gumam|balas)\w*|you (say|said|ask|asked|whisper\w*|repl\w+|tell|told|"
                     r"shout\w*|mutter\w*|answer\w*|call\w*)|(sagst|fragst|flüsterst|antwortest|rufst) du|du (sagst|fragst|"
                     r"flüsterst|antwortest|rufst))(?!\w)")

    def __init__(self, world, store):
        self.world, self.store = world, store

    @staticmethod
    def _norm(s):
        return re.sub(r"\s+", " ", str(s or "").strip().lower())

    @classmethod
    def same_place(cls, a, b):
        a, b = cls._norm(a), cls._norm(b)
        if not a or not b:
            return True  # unknown: never a finding
        if a == b:
            return True
        short, long_ = sorted((a, b), key=len)
        return long_.startswith(short) and long_[len(short)] in " ,-/(:" or short in long_

    SENT = re.compile(r"(?<=[.!?…])\s+")

    @classmethod
    def speakers(cls, text, cards):
        """{card name: {line, para}} of characters who speak in a reply: for each quote, the sentence leading into it and
        the one after it name only that character (a possessive like "Budi's grave" is no speaker), and neither names the
        player's character, gives the line to "you" or has "you" acting. Unclear quotes are left out."""
        cast = {ch["name"]: [ch["name"]] + [a for a in (ch["data"].get("aliases") or []) if a] for ch in cards.get("character", [])}
        persona = cards.get("persona") or {}
        pnames = [persona.get("name")] + list(((persona.get("data") or {}).get("aliases")) or []) if persona.get("name") else []

        def pat(names):
            names = sorted({str(n).lower() for n in names if n and len(str(n)) >= 2}, key=len, reverse=True)
            return re.compile(r"(?<!\w)(?:" + "|".join(re.escape(n) for n in names) + r")(?!\w)(?!['’]s\b)") if names else None
        pats = {name: pat(ns) for name, ns in cast.items()}
        ppat = pat(pnames)
        out = {}
        for para in (text or "").split("\n\n"):
            spans = list(cls.QUOTE.finditer(para))
            if not spans or para.lstrip().lower().startswith(("player:", "you:")):
                continue
            for k, m in enumerate(spans):
                lo = spans[k - 1].end() if k else 0
                hi = spans[k + 1].start() if k + 1 < len(spans) else len(para)
                before = [s for s in cls.SENT.split(para[lo:m.start()].strip()) if s.strip()]
                after = [s for s in cls.SENT.split(para[m.end():hi].strip()) if s.strip()]
                lead, tail = (before[-1] if before else "").lower(), (after[0] if after else "").lower()
                ctx = f"{lead} {tail}"
                named = [name for name, p in pats.items() if p and p.search(ctx)]
                if len(named) != 1 or (ppat and ppat.search(ctx)) or cls.YOU.search(ctx) \
                        or cls.YOU_ACTS.search(lead) or cls.YOU_ACTS.search(tail):
                    continue
                out.setdefault(named[0], {"line": " ".join(m.group(1).split())[:160], "para": para})
        return out

    @classmethod
    def _has(cls, inv, item):
        it = cls._norm(item)
        for x in inv or []:
            x = cls._norm(x)
            if x and it and (x == it or x in it or it in x):
                return True
        return False

    @staticmethod
    def telltales(text, names=(), strong_only=False):
        """Words of a secret that give it away when someone repeats them: letters with a digit ("Elang-42", "B7"), a
        number of four or more digits that is no year, a hyphenated word with an uncommon part, or (unless strong_only) a capitalised word
        inside a sentence that is no person's or place's name (`names`), not common in German, English or Indonesian
        (German capitalises every noun), and never written lowercase in the same text. Lowercased."""
        skip = {str(n).lower() for n in names if n}
        src = text or ""
        lower_seen = {w for w in re.findall(r"\b[a-zäöüß][\w'’-]*", src)}
        out = set()

        def rare(x):
            return len(x) >= 4 and all(Freq.zipf(x, code) < 3.0 for code in Freq.LANGS)
        for m in re.finditer(r"[\w][\w'’-]*", src):
            w = m.group(0).strip("-'’")
            w = re.sub(r"['’]s$", "", w)  # Hans Weber's -> Weber
            low = w.lower()
            code = any(ch.isdigit() for ch in w) and any(ch.isalpha() for ch in w)  # "B7", "Elang-42"
            if (len(w) < 3 and not code) or low in skip or low in TXT.ALL_STOP:
                continue
            if w.isdigit():
                if len(w) >= 4 and not (len(w) == 4 and 1800 <= int(w) <= 2199):
                    out.add(low)
                continue
            if code or ("-" in w and any(rare(p) for p in low.split("-") if p not in skip)):
                out.add(low)  # "anak-anak", "well-known": common parts, no telltale
                continue
            if strong_only or "-" in w:
                continue
            prev = src[:m.start()].rstrip()
            mid_sentence = bool(prev) and prev[-1] not in ".!?:\"“„«»\n"
            if w[0].isupper() and mid_sentence and rare(low) and low not in lower_seen:
                out.add(low)
        return out

    def check(self, chat_id, cards, path, start, end, card_ids=()):
        """Findings [{kind, who, text, evidence, fix, severity}] for the turn path[start:end + 1]."""
        ids = [x["id"] for x in path]
        if not path or start > end:
            return []
        reply = "\n\n".join(x["content"] for x in path[start:end + 1] if x["role"] == "assistant" and (x["content"] or "").strip())
        before = self.world.state(chat_id, ids[:start])
        after = self.world.state(chat_id, ids[:end + 1])
        out = []
        speak = self.speakers(reply, cards)
        here = (after["status"].get("player") or {}).get("location")
        for name, sp in speak.items():
            b, a = before["status"].get(name) or {}, after["status"].get(name) or {}
            kb, ka = self._norm(b.get("keadaan")), self._norm(a.get("keadaan"))
            remote = bool(self.REMOTE.search(sp["para"]))
            if kb in self.DEAD and ka in self.DEAD and not remote:
                out.append({"kind": "state", "who": name, "severity": "high", "evidence": sp["line"],
                            "text": f"{name} is dead in the story's record, yet speaks in this reply.",
                            "fix": f"{name} cannot speak or act; others may remember or mention them."})
            elif kb in self.OUT and ka in self.OUT and not remote:
                out.append({"kind": "state", "who": name, "severity": "mid", "evidence": sp["line"],
                            "text": f"{name} is unconscious in the story's record, yet speaks in this reply.",
                            "fix": f"Show {name} waking up first, or keep them silent."})
            loc = a.get("location")
            seen = (after.get("seen_at") or {}).get(name, {}).get("location")
            moved = (after.get("seen_at") or {}).get("player", {}).get("location")
            fresh = seen and (after["time"] - seen).total_seconds() < World.SCHEDULE_STALE_HOURS * 3600 \
                and (moved is None or seen >= moved)
            player_moved = not self.same_place((before["status"].get("player") or {}).get("location"), here)
            if here and loc and fresh and not remote and not player_moved and not self.same_place(loc, here):
                out.append({"kind": "location", "who": name, "severity": "mid", "evidence": sp["line"],
                            "text": f"{name} speaks in the player's scene ({here}), but the record has them at {loc}.",
                            "fix": f"Narrate {name} arriving (and record the move), or keep them where they are."})
        # knowledge: a speaker's own words repeat a telltale of a secret they do not hold (learned before this turn)
        people = [n for ch in cards.get("character", []) for n in [ch["name"], *(ch["data"].get("aliases") or [])]] + \
            [n for n in [(cards.get("persona") or {}).get("name")] if n]
        places = [r[k] for r in Cards.table_rows(((cards.get("world") or {}).get("data") or {}).get("locations") or [],
                                                  ["dari", "ke", "menit"]) for k in (0, 1)] + \
            [v.get("location") for v in after["status"].values() if isinstance(v.get("location"), str)] + \
            [ch["name"] for ch in cards.get("location", [])]
        known_words = {w.lower() for n in people + places if n for w in re.findall(r"[\w'’-]+", str(n))}
        for name, sp in speak.items():
            said = " ".join(self.QUOTE.findall(sp["para"])).lower()
            if not said:
                continue
            for secret in KNOW.secrets_from(chat_id, name, ids[:start], card_ids, limit=12, raw=True,
                                            upto=ids[:end + 1]):
                tells = self.telltales(secret["text"], known_words, strong_only=secret["source"] == "event")
                hit = sorted(t for t in tells if re.search(r"(?<!\w)" + re.escape(t) + r"(?!\w)", said))
                if hit:
                    out.append({"kind": "knowledge", "who": name, "severity": "mid", "evidence": sp["line"],
                                "text": f"{name} says '{hit[0]}', from something they do not know ({secret['text'][:120]}).",
                                "fix": f"{name} cannot know this unless someone tells them in the story."})
                    break
        # items: replay this turn's inventory changes on top of the state before it
        turn_ids = set(ids[start:end + 1])
        inv = {k: list(v.get("inventory") or []) if isinstance(v.get("inventory"), list) else
               ([v["inventory"]] if v.get("inventory") else []) for k, v in before["status"].items()}
        rows = self.store.q(f"SELECT * FROM status_events WHERE field = 'inventory' AND message_id IN "
                            f"({','.join('?' * len(turn_ids))}) ORDER BY id", sorted(turn_ids)) if turn_ids else []
        recorded = {k for k, v in inv.items() if v}  # an inventory the ledger never saw proves nothing
        for r in rows:
            try:
                val = json.loads(r["value"])
            except ValueError:
                continue
            items = [str(x) for x in (val if isinstance(val, list) else [val]) if str(x).strip()]
            cur = inv.setdefault(r["subject"], [])
            if r["op"] == "add":
                cur += [x for x in items if not self._has(cur, x)]
            elif r["op"] == "remove":
                missing = [x for x in items if not self._has(cur, x)]
                if missing and r["subject"] in recorded:
                    who = "the player" if r["subject"] == "player" else r["subject"]
                    out.append({"kind": "item", "who": r["subject"], "severity": "mid", "evidence": r["reason"] or "",
                                "text": f"This turn took {', '.join(missing[:3])} from {who}, who was not carrying it.",
                                "fix": "Use only what a character carries; if they picked it up earlier, record it first."})
                cur[:] = [x for x in cur if not any(self._has([x], y) for y in items)]
            else:
                inv[r["subject"]] = items
        # time: the clock never runs back, and a trip takes its time
        mins = (after["time"] - before["time"]).total_seconds() / 60
        if mins < -1:
            out.append({"kind": "time", "who": "", "severity": "mid", "evidence": f"{before['time_text']} -> {after['time_text']}",
                        "text": f"The clock went back from {before['time_text']} to {after['time_text']}.",
                        "fix": "Time only moves forward; tell a flashback as a memory instead."})
        pa, pb = (before["status"].get("player") or {}).get("location"), here
        trip = self.world.travel_minutes(cards, pa, pb) if pa and pb and not self.same_place(pa, pb) else None
        if trip and 0 <= mins < trip * 0.5:
            out.append({"kind": "time", "who": "player", "severity": "mid", "evidence": f"{pa} -> {pb}",
                        "text": f"The player went from {pa} to {pb} in {mins:.0f} minutes; the trip takes about {trip}.",
                        "fix": f"Let the trip take its time (about {trip} minutes), or say how it was faster."})
        return out
