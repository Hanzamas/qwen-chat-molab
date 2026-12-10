GAME_QUIZ = """A reader who is learning German (level {band}) just read this reply of a roleplay story:
{text}

Write ONE comprehension question in simple English about the German lines in it, with 3 short English options and
exactly one right. Return ONLY JSON:
{{"q": "...", "options": ["...", "...", "..."], "answer": 0, "quote": "...", "quote_en": "..."}}
Rules:
- Ask what a German line of the reply means or says, not about the narration around it.
- "quote": the German words of the reply that answer it, copied exactly.
- "quote_en": what the quote means, in English.
- "options": 3 different answers of at most 8 words each; "answer": the index (0-2) of the right one.{why}"""


class ReaderMixin:
    """The reader (Phase 2), mixed into Learner beside GameMixin: the planner (the next quest from the reader's needs,
    PROFILE), German comprehension quests at A0/A1 ("Pick the meaning", "Listen and pick": made locally from the story's
    own lines and judged locally), the comprehension quiz after a German reply (one small background request), the
    language roles, goals, tiredness and the Me view. It stays a game: no penalty, nothing lost, no probability shown,
    and every planner choice explained in one plain line ("reason")."""

    PLAN_WEAK = 0.7          # how often a quest comes from weaknesses and due items (else: something new)
    TARGET = (0.6, 0.85)     # p(know) of the items a quest prefers: about 80% success
    OUTCOMES, OUTCOMES_KEEP = 5, 10   # the quest outcomes the planner adapts to, and how many are kept per language
    STRETCH_MORE = 0.6       # the chance of an English pattern one band up after a run of successes
    PICK_XP, PICK_REPLIES, PICK_MAX = 1.0, 3, 80   # a comprehension quest, the replies its lines come from, option size
    GOALS = ("understand_de", "write_en", "speak_en")
    GOAL_LABEL = {"understand_de": "Understand everyday German", "write_en": "Write better English",
                  "speak_en": "Speak better English"}
    GOALS_KEY = "learn_goals"
    TIRED_SESSION, TIRED_GAP, TIRED_LAST, TIRED_WRONG = 45 * 60, 20 * 60, 10, 6
    TIRED_LINE = "Fresh tomorrow? You've played a lot."
    QUIZ_EVERY, QUIZ_XP, QUIZ_WORDS = 4, 0.3, 8
    FORM_TITLE = {"pick": "Pick the meaning", "listen": "Listen and pick", "phrase": "Answer with a phrase"}
    GRAMMAR_LABEL = {"article": "articles (der, die, das / a, the)", "case": "cases (den, dem, des)",
                     "word_order": "word order", "verb_form": "verb forms", "tense": "tenses",
                     "preposition": "prepositions", "spelling": "spelling", "word_choice": "choosing words",
                     "agreement": "he goes / they go", "other": "other small things"}

    # ---------- small helpers ----------

    def _roll(self):
        """A number in [0, 1) from the learner's random source (tests seed or stub it)."""
        f = getattr(self._rng, "random", None)
        return f() if callable(f) else random.random()

    def _plan_tl(self):
        tl = self.__dict__.get("_plan_local")
        if tl is None:
            tl = self.__dict__.setdefault("_plan_local", threading.local())
        return tl

    @staticmethod
    def _q(text):
        return f"'{text}'"

    # ---------- goals ----------

    def goals(self):
        """The reader's goals (up to two of GOALS; meta learn_goals). Default: the first two."""
        g = self.store.meta_get(self.GOALS_KEY)
        if not isinstance(g, list):
            return list(self.GOALS[:2])
        return [x for x in dict.fromkeys(str(x) for x in g) if x in self.GOALS][:2]

    def goals_set(self, goals):
        """Set the goals (a list, at most two; empty: none). Returns them."""
        if not isinstance(goals, list):
            raise self.Error("Goals come as a list.")
        got = [x for x in dict.fromkeys(str(x) for x in goals) if x in self.GOALS]
        if len(got) > 2:
            raise self.Error("Pick up to two goals.")
        self.store.meta_set(self.GOALS_KEY, got)
        return got

    # ---------- outcomes and adapting ----------

    def _outcomes(self, chat_id):
        raw = ((self.store.chat(chat_id) or {}).get("settings") or {}).get("quest_outcomes") if chat_id else None
        if not isinstance(raw, dict):
            return {}
        return {str(k): [str(x) for x in v][-self.OUTCOMES_KEEP:] for k, v in raw.items() if isinstance(v, list)}

    def _plan_outcome(self, chat_id, lang, outcome):
        """Remember a quest's outcome (done, miss, skip, giveup, bad) per chat and language. Never raises."""
        try:
            with self.store.lock:
                if not self.store.chat(chat_id):
                    return
                o = self._outcomes(chat_id)
                o[lang] = (o.get(lang, []) + [outcome])[-self.OUTCOMES_KEEP:]
                self.store.chat_settings(chat_id, quest_outcomes=o)
        except Exception:
            pass

    def adapt(self, chat_id, lang):
        """"stretch" (the last OUTCOMES quests above 90% done), "easier" (below 60%) or ""."""
        last = self._outcomes(chat_id).get(lang, [])[-self.OUTCOMES:] if chat_id else []
        if len(last) < self.OUTCOMES:
            return ""
        rate = sum(1 for x in last if x == "done") / len(last)
        return "stretch" if rate > 0.9 else "easier" if rate < 0.6 else ""

    # ---------- tiredness ----------

    GRADED = ("correction", "card", "rebuild", "boss_answer", "boss_reply", "claim", "quiz", "quest_done")

    def tired(self, chat_id, now=None):
        """(tired, why): a session of this chat longer than TIRED_SESSION (activity with gaps of TIRED_GAP at most), or
        TIRED_WRONG wrong among its last TIRED_LAST graded learning signals. It only lightens the offer; it never blocks
        anything."""
        now = time.time() if now is None else now
        if not chat_id:
            return False, ""
        try:
            since = now - 6 * 3600
            times = [r["created"] for r in self.store.q(
                "SELECT created FROM messages WHERE chat_id = ? AND role = 'user' AND created > ? ORDER BY created DESC "
                "LIMIT 500", (chat_id, since))]
            times += [r["at"] for r in self.store.q("SELECT at FROM signals WHERE chat_id = ? AND at > ? ORDER BY id DESC "
                                                    "LIMIT 500", (chat_id, since))]
            start, prev = None, now
            for t in sorted(set(times), reverse=True):
                if t > now:
                    continue
                if prev - t > self.TIRED_GAP:
                    break
                start, prev = t, t
            if start is not None and now - start > self.TIRED_SESSION:
                return True, f"You've played for {int((now - start) // 60)} minutes."
            graded, seen = [], set()
            rows = self.store.q(f"SELECT kind, item, value, at FROM signals WHERE chat_id = ? AND kind IN "
                                f"({', '.join('?' * len(self.GRADED))}) ORDER BY id DESC LIMIT 300",
                                (chat_id, *self.GRADED))
            for r in rows:
                if r["kind"] in ("correction", "quiz") and r["item"]:
                    continue  # the message or the question as a whole, not its words
                key = (r["kind"], round(float(r["at"]), 2))
                if r["kind"] in ("rebuild", "boss_reply", "claim", "quest_done", "card"):
                    if key in seen:
                        continue
                    seen.add(key)
                graded.append(float(r["value"]) >= 1)
                if len(graded) >= self.TIRED_LAST:
                    break
            if sum(1 for g in graded if not g) >= self.TIRED_WRONG:
                return True, "A lot of misses in a row."
        except Exception:
            pass
        return False, ""

    # ---------- language roles ----------

    def role(self, lang, band=None):
        """(role, one plain line): German (and any story language) is input at A0/A1, input and output from A2 on;
        English is output; Indonesian is support."""
        if lang == "id":
            return "support", "Support: meanings and hints. Never corrected."
        if lang == "en":
            return "output", "Output: you write and speak it. The game corrects your English."
        band = band or self.reader(lang)["band"]
        if Reader.order(band) < Reader.order("A2"):
            return "input", "Input: you read and listen. Writing opens at A2."
        return "input and output", "Input and output: you read, listen and write."

    def free_writing(self, lang, band=None):
        """Whether quests in this language may ask for free writing (output): English always, a story language from
        A2 on."""
        return self.role(lang, band)[0] != "input"

    # ---------- the profile, for the planner ----------

    def _need(self, rows):
        """Items ordered by need: due or missed ones whose p is in TARGET first (about 80% success), then the rest of
        the due or missed ones by wrong uses and p."""
        lo, hi = self.TARGET
        weak = [r for r in rows if int(r["right"]) + int(r["wrong"]) >= 1
                and (r["p"] < PROFILE.KNOWN or int(r["wrong"]) > 0) and r["status"] != "mastered"]
        weak.sort(key=lambda r: (not (lo <= r["p"] <= hi), -int(r["wrong"]), r["p"], r["item"]))
        return weak

    def _item_reason(self, row, text, stretch=False):
        """The plain line for a quest built around one item (its profile row)."""
        q = text if text.startswith("'") else self._q(text)
        if stretch:
            return f"A stretch: {q} is one band up. You're on a roll."
        wrong, tried = int(row["wrong"]), int(row["right"]) + int(row["wrong"])
        if not tried:
            return f"New for you: {q}."
        if wrong >= 2:
            return f"You missed {q} {'twice' if wrong == 2 else f'{wrong} times'}."
        if wrong == 1 and row["hist"].endswith("0"):
            return f"You missed {q} last time."
        if row["p"] < PROFILE.KNOWN:
            return f"Due again: {text.strip(chr(39))}."
        return f"More practice with {q}: you're getting it."

    # ---------- the planner: English builder patterns ----------

    def _plan_pattern(self, pats, base, up, recent):
        """The planner inside _pattern_pick: the first draw decides a stretch (one band up), the second the 70/30 mix
        (weak or due patterns of the band first, else ones not tried yet). Adapts to the chat's last outcomes (the
        builder_new context): a run of successes stretches more, a run of misses stays at an easier band."""
        chat = getattr(self._plan_tl(), "chat", None)
        mode = self.adapt(chat, "en") if chat else ""
        tired = bool(chat) and self.tired(chat)[0]
        stretch = 0.0 if mode == "easier" or tired else self.STRETCH_MORE if mode == "stretch" else self.STRETCH
        bands = sorted({p["band"] for p in pats}, key=Reader.order)
        use = up[0] if up and self._roll() < stretch else base
        if mode == "easier" and use == base:
            lower = [b for b in bands if Reader.order(b) < Reader.order(base)]
            use = lower[-1] if lower else base
        weak_first = self._roll() < self.PLAN_WEAK
        recent = set(recent or ())
        at = [p for p in pats if p["band"] == use and p["id"] not in recent]
        rows = {r["item"]: r for r in PROFILE.items("p:", "en")} if at else {}
        self._plan_tl().last = {"stretch": use != base and Reader.order(use) > Reader.order(base), "rows": rows}
        if weak_first and use == base:
            weak = self._need([rows[f"p:{p['id']}"] for p in at if f"p:{p['id']}" in rows])
            if weak:
                ids = [r["item"][2:] for r in weak[:3]]
                return self._rng.choice([p for p in at if p["id"] in ids])
        new = [p for p in at if f"p:{p['id']}" not in rows or rows[f"p:{p['id']}"]["status"] == "new"]
        for pool in (new, at, [p for p in pats if p["band"] == base and p["id"] not in recent],
                     [p for p in pats if p["id"] not in recent], pats):
            if pool:
                return self._rng.choice(pool)
        return None

    def _pattern_reason(self, pat):
        last = getattr(self._plan_tl(), "last", None) or {}
        row = (last.get("rows") or {}).get(f"p:{pat['id']}") or PROFILE.get(f"p:{pat['id']}", sync=False)
        return self._item_reason(row, self._pattern_cue(pat), stretch=bool(last.get("stretch")))

    # ---------- the planner: German ----------

    def _pick_lines(self, chat_id):
        """German lines of the newest replies with an English or Indonesian meaning (the translation in brackets, in
        the story's narration language), newest first: [(line, meaning, root)]."""
        out, seen = [], set()
        try:
            for it in self._replies(chat_id, self.PICK_REPLIES):
                for q, tr in self.german_lines(it["content"], True):
                    tr = re.sub(r"\s+", " ", str(tr or "")).strip()
                    if q in seen or not tr or len(tr) > self.PICK_MAX or TXT.lang_of(tr) not in ("en", "id") \
                            or not 1 <= len(TXT.words(q)) <= 12:
                        continue
                    seen.add(q)
                    out.append((q, tr, it["root"]))
        except Exception:
            return []
        return out

    def _plan_forms(self, chat_id, lang, band, lines):
        """Weights of the German quest forms: pick / listen (comprehension, only with a line to ask about) and phrase
        (A0/A1: answer with a phrase chip) or write (A2 on). Goals, tiredness and the last outcomes move them."""
        beginner = not self.free_writing(lang, band)
        w = {"pick": 1.0, "listen": 1.0, "phrase" if beginner else "write": 1.0 if beginner else 2.0}
        if not beginner:
            w["pick"] = w["listen"] = 0.5
        if "understand_de" in self.goals():
            w["pick"] *= 2
            w["listen"] *= 2
        mode = self.adapt(chat_id, lang)
        if mode == "easier":
            w["pick"] *= 1.5
            w["listen"] *= 1.5
        elif mode == "stretch":
            for k in ("phrase", "write"):
                if k in w:
                    w[k] *= 1.5
        tired = self.tired(chat_id)[0]
        if not lines:
            w["pick"] = w["listen"] = 0.0
        elif tired:
            for k in ("phrase", "write"):
                if k in w:
                    w[k] = 0.0
        return w, tired, mode

    def _plan_german(self, chat_id, lang, band):
        """The next German quest's form and, for a comprehension form, its line: {"form", "line": (text, meaning,
        root) or None, "tired", "mode"}."""
        lines = self._pick_lines(chat_id) if lang == "de" else []
        w, tired, mode = self._plan_forms(chat_id, lang, band, lines)
        total = sum(w.values())
        r, form = self._roll() * total, None
        for k, v in w.items():
            if v <= 0:
                continue
            form = k
            if r < v:
                break
            r -= v
        form = form or ("phrase" if not self.free_writing(lang, band) else "write")
        line = None
        if form in ("pick", "listen"):
            line = self._plan_line(lines)
        return {"form": form, "line": line, "tired": tired, "mode": mode}

    def _plan_line(self, lines):
        """The line to ask about: one with due or missed words first (70%), else the newest one not asked lately."""
        if not lines:
            return None
        if self._roll() < self.PLAN_WEAK:
            best, score = None, 0
            for ln in lines:
                rows = [PROFILE.get(it, sync=False) for it in SignalLog.words("de", ln[0], 8)]
                n = sum(1 for r in rows if int(r["right"]) + int(r["wrong"]) and r["p"] < PROFILE.KNOWN)
                if n > score:
                    best, score = ln, n
            if best:
                return best
        return lines[0]

    def _plan_focus(self, chat_id, lang, band):
        """What a German model quest is built around: (prompt line or "", reason or ""). 70% from weaknesses and due
        items (the reader's words and phrases, the mistakes deck), 30% a new phrase of the kit for the scene."""
        try:
            PROFILE.sync()
            kit = {ch["id"]: ch for ch in GAME_CHUNKS.get(lang, [])}
            rb = Reader.order(band)
            if self._roll() < self.PLAN_WEAK:
                rows = [r for r in PROFILE.items(f"c:{lang}_", lang, sync=False)
                        if r["item"][2:] in kit and Reader.order(kit[r["item"][2:]]["band"]) <= rb + 1]
                rows += PROFILE.items(f"w:{lang}:", lang, sync=False)
                weak = self._need(rows)
                if weak:
                    r = weak[0]
                    text = kit[r["item"][2:]]["text"] if r["item"].startswith("c:") else r["item"][5:].capitalize() \
                        if lang == "de" else r["item"][5:]
                    return (f'Build the quests around "{text}" (the player is practising it).',
                            self._item_reason(r, text))
                due = self.store.one("SELECT term, translation FROM vocab WHERE kind = 'mistake' AND lang = ? AND "
                                     "due <= ? ORDER BY due LIMIT 1", (lang, time.time()))
                if due:
                    fix = str(due["translation"] or due["term"])[:120]
                    return (f'Build the quests around this (the player got it wrong before): "{fix}".',
                            "From your mistakes deck: worth another go.")
            for ch in self.chunks(chat_id, 12):
                if Reader.order(ch["band"]) <= rb and PROFILE.get(f"c:{ch['id']}", sync=False)["status"] == "new":
                    return (f'Build the quests around the phrase "{ch["text"]}" ({ch["en"]}).',
                            f"New for you: {self._q(ch['text'])}.")
        except Exception:
            pass
        return "", ""

    def _quest_reason(self, quest, focus_reason=""):
        """The plain line for a German model quest: the focus it was built around, else its first phrase's state."""
        if focus_reason:
            return focus_reason
        kit = {ch["id"]: ch for ch in GAME_CHUNKS.get(quest.get("lang") or "", [])}
        for cid in quest.get("hint_chunks") or []:
            if cid in kit:
                return self._item_reason(PROFILE.get(f"c:{cid}", sync=False), kit[cid]["text"])
        return "It fits this scene."

    # ---------- comprehension quests (Pick the meaning, Listen and pick) ----------

    def _pick_options(self, right, lines, lang):
        """Three options for a line: its meaning, then other lines' meanings and the kit's meanings that are not
        alike, all in the meaning's language (English or Indonesian). None when there are not enough."""
        out = [right]
        ml = "id" if TXT.lang_of(right) == "id" else "en"
        key = "id_" if ml == "id" else "en"
        pool = [tr for _, tr, _ in lines if (TXT.lang_of(tr) == "id") == (ml == "id")] \
            + [ch[key] for ch in GAME_CHUNKS.get(lang, []) if ch.get(key) and "___" not in ch[key]]
        self._rng.shuffle(pool)
        for o in pool:
            o = str(o).strip()
            if o and all(not self._similar(o, x) and o.lower() != x.lower() for x in out):
                out.append(o)
            if len(out) == 3:
                break
        if len(out) < 3:
            return None
        self._rng.shuffle(out)
        return out

    def _pick_quest(self, chat_id, lang, plan, head):
        """A comprehension quest made here (no model request), or None."""
        line = plan.get("line")
        if not line:
            return None
        text, meaning, root = line
        lines = self._pick_lines(chat_id) + self._story_lines_en(chat_id)
        options = self._pick_options(meaning, [x for x in lines if x[1] != meaning], lang)
        if not options:
            return None
        form = plan["form"]
        words = [it[5:] for it in SignalLog.words(lang, text, 8)]
        rows = [PROFILE.get(f"w:{lang}:{w}", sync=False) for w in words]
        due = [w for w, r in zip(words, rows) if int(r["right"]) + int(r["wrong"]) and r["p"] < PROFILE.KNOWN]
        if plan.get("tired"):
            reason = "A light one: you've played a lot, so just read and pick."
        elif due:
            reason = f"Due again: {due[0].capitalize()}."
        elif form == "listen":
            reason = "Listening practice: a line from your story, by ear."
        else:
            reason = "Understanding first: a line from your story."
        return {"id": "q" + secrets.token_hex(4), "lang": lang, "kind": "pick", "form": form,
                "title": self.FORM_TITLE[form],
                "goal": "Listen to the line, then pick what it means." if form == "listen" else "What does this line mean?",
                "phrase": text, "options": options, "answer": options.index(meaning), "root": root,
                "hint_chunks": [], "check": "", "reward": "", "xp": self.PICK_XP, "reason": reason,
                "created": round(time.time(), 1), "turn": head, "done_at": None}

    def _story_lines_en(self, chat_id):
        """More meanings (English or Indonesian) for wrong options: lines of older replies (not asked about)."""
        try:
            out = []
            for it in self._replies(chat_id, 8)[self.PICK_REPLIES:]:
                for q, tr in self.german_lines(it["content"], True):
                    if tr and TXT.lang_of(tr) in ("en", "id") and len(tr) <= self.PICK_MAX:
                        out.append((q, tr, it["root"]))
            return out
        except Exception:
            return []

    @staticmethod
    def public_quest(quest):
        """A quest as the page sees it: an open comprehension quest without its answer."""
        if quest and quest.get("kind") == "pick" and not quest.get("done_at"):
            return {k: v for k, v in quest.items() if k != "answer"}
        return quest

    def quest_answer(self, chat_id, qid, choice):
        """The reader picks an option of a comprehension quest (judged here). Right: done with its XP. Wrong: done
        without XP, the meaning shown (nothing is lost). {"right", "picked", "answer", "meaning", "quest",
        "quests"}."""
        try:
            choice = int(choice)
        except (TypeError, ValueError):
            raise self.Error("Pick one of the options.")
        q = self._quests(chat_id)
        quest = next((x for x in q["active"] if x.get("id") == qid), None)
        if not quest:
            raise self.Error("That quest is no longer there.")
        if quest.get("kind") != "pick":
            raise self.Error("That quest is answered in the story.")
        opts = quest.get("options") or []
        if not 0 <= choice < len(opts):
            raise self.Error("Pick one of the options.")
        answer = int(quest.get("answer") or 0)
        right = choice == answer
        lang = quest.get("lang") or "de"
        SIGNALS.add_many("quiz", SignalLog.words(lang, quest.get("phrase") or "", self.QUIZ_WORDS), int(right), chat_id,
                         lang)
        SIGNALS.add("quiz", "", int(right), chat_id, lang)
        extra = {"picked": choice, "outcome": "done" if right else "miss"}
        if right:
            done = self._quest_done(chat_id, qid, f"Right: {self._q(quest['phrase'])} means {opts[answer]}", None,
                                    extra=extra)
        else:
            with self.store.lock:
                q = self._quests(chat_id)
                done = next((x for x in q["active"] if x.get("id") == qid), None)
                if done:
                    q["active"] = [x for x in q["active"] if x.get("id") != qid]
                    done = {**done, "done_at": round(time.time(), 1), "xp": 0,
                            "why": f"It means: {opts[answer]}", **extra}
                    q["done"].append(done)
                    q["turns"] = 0
                    self._save_quests(chat_id, q)
            if done:
                self._plan_outcome(chat_id, lang, "miss")
                self._event(chat_id, {"type": "quest_missed", "quest": done})
        if not done:
            raise self.Error("That quest is no longer there.")
        return {"right": right, "picked": choice, "answer": answer, "meaning": opts[answer], "quest": done,
                "quests": self.quests(chat_id)}

    # ---------- the comprehension quiz ----------

    def quiz_on(self, chat_id, c=None):
        """The quiz after German replies (chat setting learn_quiz, on by default in game mode in a German story)."""
        chat = self.store.chat(chat_id) if chat_id else None
        if not chat or chat["kind"] not in ("rp", "group"):
            return False
        c = c or self.prompt.ctx(chat_id)
        return Reader.game_on(c) and Lang.code(c["cards"]) == "de" \
            and (chat.get("settings") or {}).get("learn_quiz", True) is not False

    def quiz_set(self, chat_id, on):
        if not self.store.chat(chat_id):
            raise self.Error("That chat is no longer there.")
        self.store.chat_settings(chat_id, learn_quiz=bool(on))
        return self.quiz_on(chat_id)

    def _quiz_state(self, chat_id):
        s = ((self.store.chat(chat_id) or {}).get("settings") or {}).get("quiz_state") or {}
        return {"last": s.get("last"), "tried": [x for x in s.get("tried") or [] if isinstance(x, int)][-50:]} \
            if isinstance(s, dict) else {"last": None, "tried": []}

    def quiz_due(self, chat_id):
        """The newest German reply to ask about, as (chat_id, root), or None: the quiz is on, the reply has German lines,
        it was not tried before, and no quiz came in the last QUIZ_EVERY replies."""
        if not self.quiz_on(chat_id):
            return None
        items = self._replies(chat_id, 12)
        if not items:
            return None
        st, newest = self._quiz_state(chat_id), items[0]
        if newest["root"] in st["tried"] or not self.german_lines(newest["content"], True):
            return None
        roots = [it["root"] for it in items]
        if st["last"] in roots and roots.index(st["last"]) < self.QUIZ_EVERY:
            return None
        return chat_id, newest["root"]

    def _next_quiz(self):
        chat_id = self.engine.active_chat
        return self.quiz_due(chat_id) if chat_id else None

    def _quiz_gates(self, lines):
        """The quiz's gates (no model call): its shape, a German quote that is in the reply, different options, and the
        word matcher on the English meaning not pointing at a wrong option."""
        def shape(got, ctx):
            if not isinstance(got, dict):
                return "the JSON object"
            opts = got.get("options")
            try:
                ans = int(got.get("answer"))
            except (TypeError, ValueError):
                ans = -1
            if not str(got.get("q") or "").strip() or not isinstance(opts, list) or len(opts) != 3 \
                    or not all(str(o or "").strip() for o in opts) or not 0 <= ans <= 2 \
                    or not str(got.get("quote") or "").strip():
                return '"q", 3 "options", "answer" 0-2 and a "quote"'
            ctx["quiz"] = {"q": self._clean(got["q"], 200), "options": [self._clean(o, 80) for o in opts], "answer": ans,
                           "quote": self._clean(got["quote"], 200), "quote_en": self._clean(got.get("quote_en"), 200)}
            return None

        def quote(got, ctx):
            qz = ctx["quiz"]
            if TXT.lang_of(qz["quote"]) not in ("de", None, "") or \
                    not any(self._quote_ok(qz["quote"], ln, "de") for ln, _ in lines):
                return "a quote copied from a German line of the reply"
            line = next((ln, tr) for ln, tr in lines if self._quote_ok(qz["quote"], ln, "de"))
            qz["line"], qz["line_en"] = line[0], qz["quote_en"] or line[1]
            return None

        def options(got, ctx):
            o = [x.lower() for x in ctx["quiz"]["options"]]
            return None if len(set(o)) == 3 else "3 different options"

        def match(got, ctx):
            qz = ctx["quiz"]
            en = qz.get("line_en") or ""
            if not en or TXT.lang_of(en) != "en":
                return None
            pick = self._boss_match(qz, self._match_words(en))
            return None if pick is None or pick == qz["answer"] else "the right option must match the quote's meaning"
        return [Gate("quiz_shape", "quiz", shape), Gate("quiz_quote", "quiz", quote),
                Gate("quiz_options", "quiz", options), Gate("quiz_match", "quiz", match)]

    @traced("quiz", ids=True)
    def quiz_make(self, chat_id, root, stop=None):
        """The comprehension quiz for one German reply: ONE small request (the caller's lane: the background), its
        gates, then kept in the reply's meta "quiz" (with the text's hash). Tried once per reply. The quiz, or None."""
        stop = stop or self.halt
        with self.store.lock:
            st = self._quiz_state(chat_id)
            if root in st["tried"]:
                return None
            st["tried"] = (st["tried"] + [root])[-50:]
            self.store.chat_settings(chat_id, quiz_state=st)
        item = next((it for it in self._replies(chat_id, 12) if it["root"] == root), None)
        if not item:
            return None
        text = item["content"]
        lines = self.german_lines(text, True)
        if not lines:
            return None
        c = self.prompt.ctx(chat_id)
        band = self.reader("de")["band"]

        def make(why, _attempt):
            extra = ("\nThe last try was rejected: " + "; ".join(why) + ".") if why else ""
            got = self._ask_json(c, GAME_QUIZ.format(band=band, text=text[-2500:], why=extra), 600, stop,
                                 temperature=0.5)
            if self.dead or stop.is_set():
                raise GateStop()
            return got
        ctx = {}
        out, rec = GATES.run("quiz", make, self._quiz_gates(lines), tries=1, ctx=ctx, store=self.store,
                             tpl="GAME_QUIZ", trace={"chat_id": chat_id, "mid": root})
        if not out or rec["cancelled"] or "quiz" not in ctx:
            return None
        qz = ctx["quiz"]
        order = [0, 1, 2]
        self._rng.shuffle(order)
        quiz = {"q": qz["q"], "options": [qz["options"][i] for i in order], "answer": order.index(qz["answer"]),
                "quote": qz["quote"], "quote_en": qz.get("line_en") or "", "h": EngineView.quiz_digest(text),
                "at": round(time.time(), 1), "picked": None, "right": None, "dismissed": False}
        with self.store.lock:
            m = self.store.msg(root)
            if not m:
                return None
            self.store.update_message(root, meta={**(m.get("meta") or {}), "quiz": quiz})
            st = self._quiz_state(chat_id)
            st["last"] = root
            self.store.chat_settings(chat_id, quiz_state=st)
        self.engine.emit("history", chat_id)
        return quiz

    @staticmethod
    def public_quiz(quiz, content):
        return EngineView.public_quiz(quiz, content)

    def _quiz_msg(self, chat_id, root):
        m = self.store.msg(root)
        if not m or m["chat_id"] != chat_id or not isinstance((m.get("meta") or {}).get("quiz"), dict):
            raise self.Error("That question is no longer there.")
        return m

    def quiz_answer(self, chat_id, root, choice):
        """The reader answers a reply's quiz. Right the first time: +QUIZ_XP German XP (the daily cap like talk XP).
        Only the first answer counts. {"quiz": public quiz, "gain"}."""
        try:
            choice = int(choice)
        except (TypeError, ValueError):
            raise self.Error("Pick one of the options.")
        with self.store.lock:
            m = self._quiz_msg(chat_id, root)
            meta = m.get("meta") or {}
            quiz = dict(meta["quiz"])
            if not 0 <= choice < len(quiz.get("options") or []):
                raise self.Error("Pick one of the options.")
            first = quiz.get("picked") is None
            if first:
                quiz.update(picked=choice, right=choice == quiz.get("answer"))
                self.store.update_message(root, meta={**meta, "quiz": quiz})
        gain = 0.0
        if first:
            right = bool(quiz["right"])
            self._tune_story(chat_id, right)
            SIGNALS.add_many("quiz", SignalLog.words("de", quiz.get("quote") or "", self.QUIZ_WORDS), int(right),
                             chat_id, "de")
            SIGNALS.add("quiz", "", int(right), chat_id, "de")
            if right:
                gain = self._day_gain(chat_id, "de", "quiz", self.QUIZ_XP, cap=self.DAY_CAP)
            self.engine.emit("history", chat_id)
        return {"quiz": self.public_quiz(quiz, self._root_content(chat_id, root)), "gain": gain, "first": first}

    QUIZ_HOVERS = 3  # German word hovers since the last quick question that make a right answer one leaning on help

    def _tune_story(self, chat_id, right):
        """A quick question's first answer is an outcome for the story's German amount (Tuning story_cover): a pass
        when it is right and the reader hovered fewer than QUIZ_HOVERS German words since the last one (10 minutes at
        most). Nothing in play shows it. Never raises."""
        try:
            SIGNALS.flush(0.5)
            now = time.time()
            last = self.store.one("SELECT MAX(at) AS at FROM signals WHERE kind = 'quiz' AND item = '' AND lang = 'de' "
                                  "AND chat_id = ?", (chat_id,))
            since = max(float((last or {}).get("at") or 0), now - 600)
            n = self.store.one("SELECT COUNT(*) AS n FROM signals WHERE kind = 'hover' AND lang = 'de' AND chat_id = ? "
                               "AND at >= ?", (chat_id, since))["n"]
            TUNE.outcome("story_cover", "de", bool(right) and n < self.QUIZ_HOVERS, Reader.COVER)
        except Exception:
            pass

    def _root_content(self, chat_id, root):
        item = next((it for it in self.engine.display(chat_id, 200)["items"]
                     if it["kind"] == "bot" and it["root"] == root), None)
        return (item or {}).get("content") or ""

    def quiz_dismiss(self, chat_id, root):
        """Put a reply's quiz away (nothing lost)."""
        with self.store.lock:
            m = self._quiz_msg(chat_id, root)
            meta = m.get("meta") or {}
            self.store.update_message(root, meta={**meta, "quiz": {**meta["quiz"], "dismissed": True}})
        self.engine.emit("history", chat_id)
        return True

    # ---------- the Me view ----------

    def _label(self, item, vocab=None):
        """An item in plain words: a word, a phrase, a pattern's title, a kind of mistake, a card's term."""
        if item.startswith("w:"):
            return item[5:].capitalize() if item[2:4] == "de" else item[5:]
        if item.startswith("c:"):
            ch = next((x for xs in GAME_CHUNKS.values() for x in xs if x["id"] == item[2:]), None)
            return ch["text"] if ch else item[2:]
        if item.startswith("p:"):
            pat = self._pattern_of(item[2:])
            return pat["title"] if pat else item[2:]
        if item.startswith("g:"):
            return self.GRAMMAR_LABEL.get(item.split(":", 2)[2], item.split(":", 2)[2].replace("_", " "))
        if item.startswith("v:"):
            try:
                v = (vocab or {}).get(int(item[2:])) or self.store.one("SELECT term FROM vocab WHERE id = ?",
                                                                      (int(item[2:]),))
                return str((v or {}).get("term") or "a card")[:60]
            except (TypeError, ValueError):
                return "a card"
        return item

    def me(self, chat_id=None):
        """The Me view (the Play tab): per language {"lang", "label", "band", "stars", "role", "role_line",
        "words_mastered", "patterns_mastered", "patterns_label", "good_at": [text] (top 3 strengths), "practise":
        [text] (top 3 weaknesses: the lowest among items tried at least twice)}, plus "goals" and "tired". Plain
        words, no probabilities."""
        PROFILE.sync(0.5)
        c = self.prompt.ctx(chat_id) if chat_id and self.store.chat(chat_id) else None
        story = (Lang.code(c["cards"]) if c else "") or "de"
        langs = list(dict.fromkeys([story, "de", "en"]))
        out = []
        for lang in langs:
            rd = self.reader(lang)
            role, line = self.role(lang, rd["band"])
            prefix = "p:" if lang == "en" else "c:"
            out.append({"lang": lang, "label": Lang.LABEL.get(lang, lang), "band": rd["band"], "stars": rd["stars"],
                        "role": role, "role_line": line, "words_mastered": PROFILE.mastered(lang, "w:"),
                        "patterns_mastered": PROFILE.mastered(lang, prefix),
                        "patterns_label": "sentence patterns" if lang == "en" else "phrases",
                        "good_at": [self._label(r["item"]) for r in PROFILE.strengths(lang)],
                        "practise": [self._label(r["item"]) for r in PROFILE.weaknesses(lang)]})
        out.append({"lang": "id", "label": Lang.LABEL.get("id", "Indonesian"), "band": "", "stars": 0,
                    "role": "support", "role_line": self.role("id")[1], "words_mastered": 0, "patterns_mastered": 0,
                    "patterns_label": "", "good_at": [], "practise": []})
        tired, why = self.tired(chat_id) if chat_id else (False, "")
        return {"chat_id": chat_id, "langs": out, "goals": self.goals(), "tired": tired, "tired_why": why}

    def plan_state(self, chat_id):
        """The game panel's "plan": {"goals", "goal_options": [{"id", "label"}], "tired", "tired_line", "quiz_on"}."""
        tired, why = self.tired(chat_id) if chat_id else (False, "")
        return {"goals": self.goals(), "goal_options": [{"id": g, "label": self.GOAL_LABEL[g]} for g in self.GOALS],
                "tired": tired, "tired_why": why, "tired_line": self.TIRED_LINE if tired else "",
                "quiz_on": bool(chat_id) and self.quiz_on(chat_id)}
