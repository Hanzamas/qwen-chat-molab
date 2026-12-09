import difflib

LEARN_ID_STYLE = ("Indonesian means everyday street Indonesian, the way people really talk (nggak, udah, gimana, aja, banget, "
                  "kayak, cuma), short and natural. Never a stiff word-for-word or dictionary translation; never tersebut, "
                  "merupakan, or melakukan + noun.")

LEARN_CORRECT = """A {level} learner of {lang} wrote this in a roleplay chat:
{text}

Correct the {langs} in it. Return ONLY JSON:
{{"corrected": "...", "natural": "...", "natural_tr": "...", "natural_id": "...", "why": ["..."], "types": ["..."]}}
Rules:
- "corrected": the learner's text with only the real mistakes fixed (grammar, word order, endings, gender, case,
  spelling, a wrong word). Keep their meaning, their words and their tone wherever they work. Do not rewrite what is
  already correct and do not make it fancier. If nothing is wrong, return the text unchanged.
- Correct only the {langs}. Indonesian words, names, and text in parentheses stay exactly as they are.
- "natural": how a native speaker would say the same thing in this moment: the same meaning in everyday {lang}.
- "natural_tr": {tr_rule}
- "natural_id": the meaning of "natural" in Indonesian. {id_style}
- "why": one entry per fix that says why, in short plain English (at most 15 words, no grammar terms a learner would
  not know), naming the words. Example: "The verb comes second: 'Dann gehe ich', not 'Dann ich gehe'." Empty when
  nothing is wrong.
- "types": one entry per fix, in the order of "why": the kind of mistake, one of {types}, or "other". Empty when
  nothing is wrong."""

# The second version of LEARN_CORRECT (the same slots): the JSON shape spelled out (one type per fix, strings only) and
# the rules numbered, so the answer is usable the first time more often. PromptBandit picks one per request.
LEARN_CORRECT_V2 = """A {level} learner of {lang} wrote this in a roleplay chat:
{text}

Correct the {langs} in it, the way a kind teacher marks a page: only what is really wrong. Return ONLY JSON, nothing
before or after it:
{{"corrected": "...", "natural": "...", "natural_tr": "...", "natural_id": "...", "why": ["..."], "types": ["..."]}}
Rules:
1. "corrected": the learner's whole text with only the real mistakes fixed (grammar, word order, endings, gender, case,
   spelling, a wrong word). Keep their meaning, their words and their tone wherever they work. Never rewrite what is
   already correct and never make it fancier. If nothing is wrong, return the text unchanged.
2. Correct only the {langs}. Indonesian words, names, and text in parentheses stay exactly as they are.
3. "natural": how a native speaker would say the same thing in this moment: the same meaning in everyday {lang}.
4. "natural_tr": {tr_rule}
5. "natural_id": the meaning of "natural" in Indonesian. {id_style}
6. "why": one entry per fix that says why, in short plain English (at most 15 words, no grammar terms a learner would
   not know), naming the words. Example: "The verb comes second: 'Dann gehe ich', not 'Dann ich gehe'." Empty when
   nothing is wrong.
7. "types": exactly one entry for each entry of "why", in the same order: the kind of that mistake, one of {types}, or
   "other". Empty when nothing is wrong.
Every value is a string or a list of strings."""

LEARN_HELP_WRITE = """A learner wants their character in a roleplay to say something in {lang}. Their draft may be
Indonesian, English, broken {lang}, or a mix:
{text}

Write what the character says, once for each level below. Return ONLY JSON:
{{"options": [{{"level": "A2", "text": "...", "en": "...", "id": "..."}}, {{"level": "level", "text": "...", "en": "...",
"id": "..."}}, {{"level": "native", "text": "...", "en": "...", "id": "..."}}], "action": "..."}}
Levels:
- "A2": {a2}.
- "level": the learner's own level, {band}: {band_note}.
- "native": {native}.
Rules:
- Keep the draft's meaning and intent. Add nothing the draft does not mean.
- "text": only the spoken words, {quote_rule}.
- "en": {en_rule}
- "id": the meaning in Indonesian. {id_style}
- "action": when the draft also says what the character does (not what they say), that action as one short English
  narration line in the first person, present tense ("I sit down next to her."). Otherwise ""."""

LEARN_SWITCH = """Rewrite this German sentence once for each subject below. Change only what the new subject forces: the
verb forms, pronouns, possessives and reflexives. Keep every other word and the word order as they are.
Subjects, in this order: ich, du, er, sie (she), es, wir, ihr, sie (they), Sie (polite you).
Return ONLY JSON: {{"rows": [{{"subject": "ich", "sentence": "...", "en": "...", "id": "..."}}]}} with exactly 9 rows in
that order. "en": the sentence in natural English. "id": its meaning in Indonesian, with aku, kamu, dia, kita, kalian,
mereka and Anda for the subjects. {id_style}
Sentence: {text}"""

LEARN_MEANINGS = """Give the meaning of each numbered line below in natural English and in Indonesian. {id_style}
Return ONLY JSON: {{"items": [{{"en": "...", "id": "..."}}]}} with exactly {n} items, one per line, in the same order.
{lines}"""

LEARN_CHALLENGE = """A {level} learner of {lang} was shown this Indonesian line and wrote it in {lang}.
Indonesian: {prompt_id}
Their answer: {answer}
One correct version (other wordings with the same meaning are just as right): {ref}

Return ONLY JSON:
{{"score": 0, "corrected": "...", "natural": "...", "natural_tr": "...", "natural_id": "...", "why": ["..."]}}
Rules:
- "score", 0-100: how well the answer says the same thing in correct {lang}. Meaning counts most, then grammar and word
  choice. 100: right and natural. About 80: one small slip. About 50: half the meaning is there. 0: unrelated.
- "corrected": their answer with only the mistakes fixed, including words that change the meaning. Keep their own
  wording wherever it works; do not swap it for the correct version above.
- "natural": how a native speaker would say it.
- "natural_tr": {tr_rule}
- "natural_id": the meaning of "natural" in Indonesian. {id_style}
- "why": one entry per fix that says why, in short plain English (at most 15 words), naming the words. Empty when the
  answer is right."""

LEARN_BREAKDOWN = """Help a {level} learner of German read the German lines of a story. Return ONLY JSON:
{{"items": [{{"n": 1, "chunks": [{{"text": "chunk in German", "role": "verb|subject|object|place|time|negation|connector|other",
"gloss": "literal English", "gender": "m|f|n", "article": "der|die|das"}}],
"en": [{{"text": "natural English piece", "chunk": 1}}], "id": [{{"text": "natural Indonesian piece", "chunk": 1}}]}}],
"nouns": {{"Noun": "m|f|n"}},
"words": [{{"lemma": "dictionary form", "en": "English meaning", "id": "Indonesian meaning", "example": "the sentence",
"rarity": "common|uncommon|rare|epic"}}]}}
"items": one per numbered sentence below, in order; "n" is the sentence's number. Break each sentence into chunks. "en"
and "id" follow the natural word order of those languages; their chunk numbers start at 1 and point into the same
item's "chunks", so the numbers show how the order moves. Every chunk appears in "en" and in "id". A chunk built around
a noun also has "gender" and "article" (the noun's dictionary article); leave both out for every other chunk.
"nouns": every German noun in the sentences, written exactly as it appears there, with its gender.
"words": up to {max_words} words from these sentences that a {level} learner may not know yet. Skip the most basic ones
(ich, und, sein, haben, gut, ja). "lemma" is the dictionary form: nouns with their article ("der Tisch"), verbs in the
infinitive. "example" is the numbered sentence the word comes from, copied exactly. "rarity": "common" (among the
~500 most used German words), "uncommon" (~2000), "rare" (beyond that), "epic" (an idiom, slang, or a particle used the
way speakers do). {id_style}
Sentences:
{sents}"""

LEARN_HARD = """Find the English words and phrases in this story passage that a B2 reader would not know: C1 level and
above (rare, literary or idiomatic). Skip German words and names. At most {n}, in the order they appear, written exactly
as in the passage. For each, the meaning as used here in Indonesian, the short way a friend would explain it, not a
dictionary entry. {id_style}
Return ONLY JSON: {{"hard": [{{"word": "inscrutable", "id": "susah ditebak"}}]}} (an empty list when there are none).
Passage:
{text}"""


class LearnError(RuntimeError):
    """A learning task failed in a way the reader is told as it is (not as "nothing to practice with")."""


class Learner(GameMixin, ReaderMixin, BenchMixin):
    """The trilingual learning pack: the reader is Indonesian and learns German and English from the story.
    On request: corrections of the player's foreign lines, help writing a line, one sentence for every subject, a
    translation challenge from the story, a short daily session, and skill points. In the background (newest replies of
    the open chat, like the Translator): word-order breakdowns of every German line (kept in the same entries
    Translator.word_order reads), the German nouns with their gender, new German words for the deck, and the hard
    English words of the narration."""

    Error = LearnError
    SYSTEM = ("You are a careful language teacher for an Indonesian reader who learns German and English from a story. "
              "Answer only with JSON.")
    AUTO_DEPTH = 3  # how many of the newest replies are studied without being asked
    BATCH = 8       # German sentences per breakdown request
    MAX_WORDS = 8   # new words per reply
    NEW_CAP = 20    # new cards a day from the background (chat setting learn_new_cap): each one is due at once
    WAIT_LIMIT = 1800  # seconds a correction waits for the model before it is marked failed
    SKILLS = ("listen", "speak", "read", "write")
    SKILL_SEED = {"en": 50}  # the reader already follows English narration; others start at Lang.DEFAULT_BASE
    SUBJECTS = ("ich", "du", "er", "sie (she)", "es", "wir", "ihr", "sie (they)", "Sie")
    KINDS = ("word", "sentence", "mistake")
    LEVEL_NOTES = {"A0": "single words and fixed everyday phrases (1-4 words)",
                   "A1": "very short, everyday words, present tense (3-6 words)",
                   "A2": "short simple sentences with common words (5-10 words)",
                   "B1": "everyday sentences that may join two ideas with because, when or that (8-15 words)",
                   "B2": "fluent, natural sentences with some idioms (12-25 words)",
                   "C1": "rich and precise, idioms and slang allowed"}
    NATIVE = {"de": "how a local would really say it in this moment: everyday spoken German with the particles and short "
                    "forms people use (doch, mal, halt, ne), not textbook German",
              "en": "how a native speaker would really say it in this moment: everyday spoken English with contractions, "
                    "not textbook English"}

    def __init__(self, engine, translator=None):
        self.engine = engine
        self.tr = translator
        self.store, self.prompt, self.llm = engine.store, engine.prompt, engine.llm
        self.dead = False
        self.halt = threading.Event()  # set only when this pack is retired (the reader's Stop is for the reply)
        self._seen = None  # (chat, head, rev) last looked at for work
        self._tries = {}   # (root, text hash) -> failed attempts; a reply is given up after two
        self._errors, self._pause = 0, 0.0  # server errors in a row; background work waits until _pause after one
        self._recent = []  # lines the last challenges used, not offered again soon
        self._game_init()
        self._bench_init()
        engine.player_hooks.append(self.on_player_message)
        if os.environ.get("QCHAT_IDLE", "1") != "0":  # same switch as the engine's idle loop (tests run without it)
            threading.Thread(target=self._loop, daemon=True).start()

    def retire(self):
        self.dead = True
        self.halt.set()
        self._game_retire()

    # ---------- text ----------

    @staticmethod
    def _quotes(text):
        """Quoted lines: [(inner text, the translation in parentheses right after it or "", start, end)]."""
        text = text or ""
        out = []
        for m in TXT.QUOTE.finditer(text):
            tr = re.match(r"\s*\(([^()\n]{1,400})\)", text[m.end():])
            out.append((m.group(1).strip(), tr.group(1).strip() if tr else "", m.start(), m.end() + (tr.end() if tr else 0)))
        return out

    @classmethod
    def german_lines(cls, text, assume=False):
        """German quoted lines of a reply: [(line, its English translation or "")]. With `assume` (the story's target
        language is German) a translated quote whose own words show no language counts too ("Guten Morgen!" (...))."""
        out, seen = [], set()
        for q, tr, _, _ in cls._quotes(text):
            lang = TXT.lang_of(q)
            if (lang == "de" or (assume and tr and not lang)) and q not in seen:
                seen.add(q)
                out.append((q, tr))
        return out

    @classmethod
    def english_text(cls, text, assume=False):
        """The reply without its German lines (and their translations) when its narration is English, else ""."""
        dom, _ = TXT.narration_language(text, "en")
        if dom != "en":
            return ""
        german = {q for q, _ in cls.german_lines(text, assume)}
        out, last = [], 0
        for q, _, a, b in cls._quotes(text):
            if q in german:
                out.append(text[last:a])
                last = b
        out.append(text[last:])
        rest = re.sub(r"[ \t]+", " ", "".join(out)).strip()
        return rest if len(TXT.words(rest)) >= 12 else ""

    @classmethod
    def foreign_part(cls, text):
        """What of a player message is checked: (main language "de"|"en", the text, languages in it) or (None, "", []).
        The whole message when it is written in German or English outside its quotes, else its German or English
        quoted lines. Indonesian is never checked."""
        t = str(text or "").strip()
        quotes = [(q, TXT.lang_of(q)) for q, _, _, _ in cls._quotes(t)]
        outside = re.sub(r"\([^()]*\)", " ", TXT.QUOTE.sub(" ", t))
        out_lang = TXT.lang_of(outside) if len(TXT.words(outside)) >= 3 else ""
        if out_lang in ("de", "en"):
            langs = sorted({out_lang} | {l for q, l in quotes if l in ("de", "en") and len(TXT.words(q)) >= 2})
            return ("de" if "de" in langs else "en"), t, langs
        foreign = [(q, l) for q, l in quotes if l in ("de", "en") and len(TXT.words(q)) >= 2]
        if not foreign:
            return None, "", []
        lang = "de" if any(l == "de" for _, l in foreign) else "en"
        return lang, " ".join(q for q, l in foreign if l == lang), [lang]

    @staticmethod
    def _mostly_english(text):
        w = TXT.words(text)
        counts = {lang: sum(1 for x in w if x in stop) for lang, stop in TXT.STOP.items()}
        total = sum(counts.values())
        return total >= 2 and counts["en"] / total > 0.6

    @staticmethod
    def diff(a, b):
        """Word-level changes from a to b: [{"op": "same"|"del"|"add", "text"}]."""
        x, y = str(a or "").split(), str(b or "").split()
        out = []

        def put(op, words):
            if not words:
                return
            if out and out[-1]["op"] == op:
                out[-1]["text"] += " " + " ".join(words)
            else:
                out.append({"op": op, "text": " ".join(words)})
        for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, x, y, autojunk=False).get_opcodes():
            if tag == "equal":
                put("same", x[i1:i2])
            else:
                put("del", x[i1:i2])
                put("add", y[j1:j2])
        return out

    @classmethod
    def _changed(cls, a, b):
        out = []
        for d in cls.diff(a, b):
            if d["op"] == "add":
                for w in d["text"].split():
                    w = w.strip(".,!?;:…\"'“”„«»()")
                    if w and w not in out:
                        out.append(w)
        return out

    @staticmethod
    def _unquote(text):
        t = re.sub(r"\s+", " ", str(text or "")).strip()
        if len(t) > 2 and t[0] in "\"“„«" and t[-1] in "\"”“»":
            t = t[1:-1].strip()
        return t

    @classmethod
    def _quoted(cls, text, lang):
        """A spoken line in story format: German in „…“, English in "…" (a translation the model added is dropped:
        the option carries its own)."""
        t = cls._unquote(re.sub(r"\s*\([^()]*\)\s*$", "", str(text or "").strip()))
        return f"„{t}“" if lang == "de" else f'"{t}"'

    @staticmethod
    def term_key(term):
        """A card's term as compared for duplicates: without a leading article, case and spacing ignored. Unicode-aware
        (SQLite's lower() only knows A-Z, so "Über" and "über" would be two cards)."""
        t = re.sub(r"\s+", " ", str(term or "")).strip()
        return re.sub(r"^(der|die|das)\s+", "", t, flags=re.I).casefold()

    def _known(self, term):
        """A card for this term exists (a noun counts with or without its article, in any case)."""
        want = self.term_key(term)
        return bool(want) and any(self.term_key(r["term"]) == want for r in self.store.q("SELECT term FROM vocab"))

    # ---------- the model ----------

    def _ask_json(self, c, text, max_tokens, stop, temperature=0.4):
        msgs = [{"role": "system", "content": self.SYSTEM}, {"role": "user", "content": text}]
        # a preset that cannot turn thinking off reasons first: its budget comes on top, or the answer would be empty
        acc = self.llm.complete(msgs, kwargs=thinking_kwargs(c["preset"], "off"),
                                sampling={"temperature": temperature, "top_p": 0.95},
                                max_tokens=max_tokens + thinking_budget(c["preset"], "off"), stop=stop or self.halt)
        return self.engine._json(acc["content"]) or {}

    def _ctx(self, chat_id):
        return self.prompt.ctx(chat_id if chat_id and self.store.chat(chat_id) else None)

    def _story_chat(self, chat_id=None):
        """This chat when it is a story, else the story chat used last."""
        chat = self.store.chat(chat_id) if chat_id else None
        if chat and chat["kind"] in ("rp", "group"):
            return chat_id
        row = self.store.one("SELECT id FROM chats WHERE kind IN ('rp', 'group') ORDER BY updated DESC LIMIT 1")
        return row["id"] if row else None

    def _replies(self, chat_id, depth):
        """The newest finished story replies, newest first."""
        items = [it for it in self.engine.display(chat_id, 40)["items"] if it["kind"] == "bot" and not it.get("ooc")
                 and (it.get("content") or "").strip() and not it.get("partial")]
        return list(reversed(items[-depth:]))

    # ---------- levels and skills ----------

    def _story_value(self, chat_id, code, c=None):
        """The story's level (0-100) in its target language when that is `code`, else None."""
        try:
            if not chat_id:
                return None
            c = c or self.prompt.ctx(chat_id)
            if Lang.code(c["cards"]) != code:
                return None
            st = self.engine.world.state(chat_id, self.store.path_ids(chat_id))
            lv = Lang.of(c["cards"], st, self.engine.world.start_time(c["cards"]))
            return lv["value"] if lv else None
        except Exception:
            return None

    def level(self, chat_id, lang, c=None):
        """The reader's level in a language: the story's level when it is the story's target language, else the one
        the skill points give. In game mode: the reader's own band (Reader), not their story character's."""
        if chat_id and self.game_on(chat_id, c):
            return self.reader(lang)["band"]
        v = self._story_value(chat_id, lang, c)
        if v is not None:
            return Lang.band(v)[1]
        return self.skills(chat_id).get(lang, {}).get("level") or "B1"

    def _skills_raw(self, chat_id=None):
        data = self.store.meta_get("learn_skills") or {}
        missing = [code for code in ("de", "en") if not isinstance(data.get(code), dict)]
        if not missing:
            return data
        seeds = {code: self._story_value(chat_id, code) for code in missing}  # outside the lock: it reads the story
        with self.store.lock:
            data = self.store.meta_get("learn_skills") or {}
            for code in missing:
                if not isinstance(data.get(code), dict):
                    start = seeds[code] if seeds[code] is not None else self.SKILL_SEED.get(code, Lang.DEFAULT_BASE)
                    data[code] = {k: float(start) for k in self.SKILLS}
            self.store.meta_set("learn_skills", data)
        return data

    def skills(self, chat_id=None):
        """{lang: {listen, speak, read, write (0-100), level}}, global (not per chat). A language starts at the story's
        level for it when there is one. In a game-mode chat "level" is the reader's own band (the game's level)."""
        out = {}
        game = bool(chat_id) and self.game_on(chat_id)
        for code, row in self._skills_raw(chat_id).items():
            if not isinstance(row, dict):
                continue
            vals = {k: int(round(max(0.0, min(100.0, float(row.get(k) or 0))))) for k in self.SKILLS}
            out[code] = {**vals, "level": Reader.get(self.store, code)["band"] if game
                         else Lang.band(sum(vals.values()) / len(vals))[1]}
        return out

    def skill_add(self, lang, skill, points, chat_id=None):
        lang = str(lang or "").strip().lower()
        if skill not in self.SKILLS or not re.fullmatch(r"[a-z]{2}", lang):
            raise ValueError(f"Unknown skill: {lang} {skill}")
        points = max(-100.0, min(100.0, float(points)))
        self._skills_raw(chat_id)
        with self.store.lock:
            data = self.store.meta_get("learn_skills") or {}
            row = data.get(lang) if isinstance(data.get(lang), dict) else \
                {k: float(self.SKILL_SEED.get(lang, Lang.DEFAULT_BASE)) for k in self.SKILLS}
            row[skill] = max(0.0, min(100.0, float(row.get(skill) or 0) + points))
            data[lang] = row
            self.store.meta_set("learn_skills", data)
        return self.skills(chat_id)

    # ---------- corrections ----------

    def on_player_message(self, chat_id, uid, text):
        """Engine hook: a player message in a story. Its German or English is checked in a thread of its own. In game
        mode the reader's own words count first (no model call), and quests are judged after the reply."""
        chat = self.store.chat(chat_id)
        if self.dead or not chat:
            return
        try:
            self._game_player(chat_id, uid)
        except Exception:
            pass  # the game never stops a turn
        if not (chat.get("settings") or {}).get("learn_correct", True):
            return
        if self.CHOICE_PICK.match(str(text or "")):
            return  # a picked choice ("A) Jawab German kalem ...") is the narrator's text, not the player's own
        if not self.foreign_part(text)[0]:
            return
        threading.Thread(target=self._correct_quietly, args=(chat_id, uid), daemon=True).start()

    CHOICE_PICK = re.compile(r"\s*\(?[A-Ha-h]\)\s")  # a message that starts like a menu option: "A) ", "(b) "

    @staticmethod
    def _typed(m):
        return (m.get("meta") or {}).get("typed", m["content"])

    def _correct_quietly(self, chat_id, uid, delay=0.3):
        # The model servers run one request at a time (and llama.cpp keeps one cached prompt): the reply goes first,
        # the check right after it, so it neither delays the reply nor pushes the story's prompt out of the cache.
        # It takes the background slot like all background work: a new turn cancels it (it runs again after that
        # turn) and loading a database waits for it.
        m = self.store.msg(uid)
        if not m or m["role"] != "user":
            return
        want = self._typed(m)  # what is checked: after a database load the same id is another message
        e = self.engine
        end = time.time() + self.WAIT_LIMIT
        time.sleep(delay)
        while not self.dead and not e.dead:
            if time.time() > end:
                self._correction_failed(chat_id, uid, want, "The model was busy for too long. Try again.")
                return
            if e.busy or e.importing or not e.try_bg():
                time.sleep(0.5)
                continue
            stop = AnyEvent(e.bg_cancel, self.halt)
            try:
                with LLM_CLIENT.lane(LLM.ASKED):  # the reader waits for it under their message
                    self.correct(chat_id, uid, stop=stop, expect=want)
                if not stop.is_set():
                    return  # stored, noted as failed, or nothing to check
            except Exception as ex:
                if not stop.is_set():
                    self._correction_failed(chat_id, uid, want, f"The check failed ({type(ex).__name__}: {str(ex)[:120]}).")
                    return
            finally:
                e.end_bg()
            time.sleep(0.5)  # cancelled by a new turn or a database load: again once it is over

    def retry_correction(self, chat_id, uid):
        """The reader asks again for a correction that failed: the error goes, the check runs in the background."""
        m = self.store.msg(uid)
        if not m or m["role"] != "user" or m["chat_id"] != chat_id:
            raise LearnError("That message is no longer there.")
        if not self.foreign_part(self._typed(m))[0]:
            raise LearnError("There is no German or English in that message to check.")
        with self.store.lock:
            m = self.store.msg(uid)
            meta = {k: v for k, v in (m.get("meta") or {}).items() if k != "correction_error"}
            self.store.update_message(uid, meta=meta)
        self.engine.emit("history", chat_id)
        threading.Thread(target=self._correct_quietly, args=(chat_id, uid, 0), daemon=True).start()

    def _correction_failed(self, chat_id, uid, typed, error):
        """The check of this message failed: the page offers to try again."""
        with self.store.lock:
            m = self.store.msg(uid)
            if not m or m["chat_id"] != chat_id or self._typed(m) != typed or (m.get("meta") or {}).get("correction"):
                return
            self.store.update_message(uid, meta={**(m.get("meta") or {}), "correction_error": str(error)[:300]})
        try:
            self.builder_settle(chat_id, uid, None)  # no correction: a builder quest's second half of XP anyway
        except Exception:
            pass
        self.engine.emit("history", chat_id)

    def _correction(self, lang, original, got):
        """The correction shape from a model answer; None when the answer has no correction."""
        if not isinstance(got, dict) or not str(got.get("corrected") or "").strip():
            return None
        corrected = re.sub(r"\s+", " ", str(got["corrected"])).strip()
        if not str(original).strip().startswith(tuple("\"“„«")):
            corrected = self._unquote(corrected)  # quote marks the learner did not write are no fix
        natural = re.sub(r"\s+", " ", str(got.get("natural") or "")).strip() or corrected
        why = [re.sub(r"\s+", " ", str(x)).strip()[:200] for x in (got.get("why") or []) if str(x).strip()] \
            if isinstance(got.get("why"), list) else []
        if str(original).split() == corrected.split():
            why = []
        return {"lang": lang, "ok": re.findall(r"\w+", original) == re.findall(r"\w+", corrected),
                "original": original, "corrected": corrected, "natural": natural,
                "natural_tr": "" if lang == "en" else str(got.get("natural_tr") or "").strip(),
                "natural_id": str(got.get("natural_id") or "").strip(), "why": why[:8],
                "diff": self.diff(original, corrected)}

    def correct(self, chat_id, uid, stop=None, expect=None):
        """Check the German or English of one player message; kept in its meta "correction". A correction with
        mistakes adds a mistake card. Writing points: +2 when it was right, +1 when it had mistakes. English builder
        quests the message did get the second half of their XP, or the right form (builder_settle).
        An unusable answer is noted as "correction_error" (the page offers to try again); a stopped one is not.
        expect: the text the caller means (the message must still say it)."""
        m = self.store.msg(uid)
        if not m or m["role"] != "user" or m["chat_id"] != chat_id:
            return None
        typed = self._typed(m)
        if expect is not None and typed != expect:
            return None
        lang, original, langs = self.foreign_part(typed)
        if not lang:
            return None
        stop = stop or self.halt
        c = self.prompt.ctx(chat_id)
        data, rec, kinds = self._correct_run(chat_id, lang, langs, original, c, stop, {"chat_id": chat_id, "mid": uid})
        if rec["cancelled"]:
            return None  # cancelled, not failed: done again later
        if not data:
            self._correction_failed(chat_id, uid, typed, "The model gave no usable correction. Try again.")
            return None
        with self.store.lock:  # read and write at once: the reply being written stores its note on the same message
            m = self.store.msg(uid)
            if not m or m["chat_id"] != chat_id or self._typed(m) != typed:
                return None  # deleted, or the id is another message now (a database was loaded)
            meta = {k: v for k, v in (m.get("meta") or {}).items() if k != "correction_error"}
            self.store.update_message(uid, meta={**meta, "correction": data})
        self._correction_signals(chat_id, lang, langs, data, (m.get("meta") or {}).get("inserted") or [], kinds)
        self.skill_add(lang, "write", 2 if data["ok"] else 1, chat_id)
        if not data["ok"]:
            self.engine.vocab_add(original[:500], data["corrected"], "; ".join(data["why"]), data["natural"], lang, "mistake")
        try:
            # builder quests this message did: the second half of their XP when the sentence is right, else its right
            # form (the judge may come later: it looks for the correction itself)
            self.builder_settle(chat_id, uid, data)
        except Exception:
            pass
        try:
            if data["ok"] and self.game_on(chat_id, c):  # each language of the message that counts in this chat
                inserted, names = (m.get("meta") or {}).get("inserted") or [], Reader.names(c["cards"])
                for code in langs:
                    if self._track_on(chat_id, code, c) and self.own_words(typed, code, inserted, names):
                        self._gain(chat_id, code, self.OK_XP, "right first time")
        except Exception:
            pass
        self.engine.emit("history", chat_id)
        return data

    def _correct_run(self, chat_id, lang, langs, original, c, stop, trace, level=None):
        """One correction request through the gate pipeline (nothing stored): (the correction shape or None, the run's
        record, the kinds of mistake). The prompt's version is picked here (PromptBandit). level: the learner's level
        for the prompt (the chat's when None)."""
        pv = BANDIT.pick("correction")
        prompt = self._correct_prompt(chat_id, lang, langs, original, c, version=pv, level=level)

        def make(_why, _attempt):
            got = self._ask_json(c, prompt, 1500 + len(original) // 2, stop, temperature=0.2)
            if self.dead or stop.is_set():
                raise GateStop()
            return got

        kinds = []

        def usable(got, _ctx):  # the gate: a correction in the answer (_correction: its shape, quote marks unquoted)
            data = self._correction(lang, original, got)
            kinds[:] = self.grammar_types(lang, got) if data and not data["ok"] else []
            return GateHit(fail=False, n=0, out=data) if data else "no usable correction"
        data, rec = GATES.run("correction", make, [Gate("correction_json", "correction", usable, counted=False)],
                              store=self.store, tpl="LEARN_CORRECT", trace=trace, version=pv)
        return data, rec, list(kinds)

    def _correction_signals(self, chat_id, lang, langs, data, inserted=(), types=()):
        """A correction as signals. The words of the reader's own sentences in each language of the message
        (lang_sentences: inserted text and translations out): 1 for a word the fix kept, 0 for one it changed (at most
        SignalLog.WORDS_MAX a language). And per language (item ""): 1 when the message was right, or when only another
        language's words changed; else 0. types: the kinds of mistake (grammar_types), each "g:<lang>:<type>" with 0.
        Never raises."""
        try:
            ok = bool(data.get("ok"))
            kept, per = {}, {}
            for w in TXT.words(data.get("corrected") or ""):
                kept[w] = kept.get(w, 0) + 1
            for code in dict.fromkeys([lang] + list(langs or [])):
                words = per[code] = {}
                for s in self.lang_sentences(data.get("original") or "", code, inserted):
                    for w in TXT.words(s):
                        it = SignalLog.item(f"w:{code}:{w}")
                        if not it:
                            continue
                        good = bool(ok or kept.get(w))
                        if kept.get(w):
                            kept[w] -= 1
                        words[it] = min(words.get(it, 1), int(good))
            changed = {code for code, words in per.items() if 0 in words.values()}
            for code, words in per.items():
                SIGNALS.add("correction", "", int(ok or bool(changed and code not in changed)), chat_id, code)
                SIGNALS.add_many("correction", list(words.items())[:SignalLog.WORDS_MAX], 1, chat_id, code)
            if types:  # the kinds of mistake (grammar types), one wrong use per fix
                SIGNALS.add_many("correction", [(f"g:{lang}:{t}", 0) for t in types], 0, chat_id, lang)
        except Exception:
            pass

    def _correct_prompt(self, chat_id, lang, langs, text, c, version="v1", level=None):
        names = " and ".join(Lang.LABEL.get(x, x) for x in langs)
        tmpl = LEARN_CORRECT_V2 if version == "v2" else LEARN_CORRECT
        return tmpl.format(level=level or self.level(chat_id, lang, c), lang=Lang.LABEL[lang], langs=names, text=text,
                           tr_rule='always "" (empty).' if lang == "en" else 'the English of "natural".',
                           id_style=LEARN_ID_STYLE,
                           types=", ".join(self.GRAMMAR_TYPES.get(lang, self.GRAMMAR_TYPES["en"])))

    # the kinds of mistake a correction names (LEARN_CORRECT "types"), per language; anything else is "other"
    GRAMMAR_TYPES = {"de": ("article", "case", "word_order", "verb_form", "tense", "preposition", "spelling",
                            "word_choice"),
                     "en": ("tense", "article", "preposition", "word_order", "verb_form", "agreement", "spelling",
                            "word_choice")}

    @classmethod
    def grammar_types(cls, lang, got, n=8):
        """The kind of each fix from a correction answer ("types": one per fix), checked against the language's fixed
        list: "word order" and "Word-Order" are word_order, anything else is "other". [] when there are none."""
        raw = got.get("types") if isinstance(got, dict) else None
        if isinstance(raw, str):
            raw = [raw]
        if not isinstance(raw, list):
            return []
        known = cls.GRAMMAR_TYPES.get(lang, cls.GRAMMAR_TYPES["en"])
        out = []
        for x in raw[:n]:
            if isinstance(x, list):
                x = x[0] if x else ""
            t = re.sub(r"[\s-]+", "_", str(x or "").strip().lower())
            if t:
                out.append(t if t in known else "other")
        return out

    @traced("correction")
    def _check_text(self, chat_id, lang, text, stop=None):
        """The correction shape for a text that is no stored message (a boss reply), or None. Nothing is stored."""
        lang = lang if lang in Lang.LABEL else "de"
        c = self._ctx(chat_id)
        pv = BANDIT.pick("correction")
        with LLM_CLIENT.trace(pv=pv):
            got = self._ask_json(c, self._correct_prompt(chat_id, lang, [lang], text, c, version=pv),
                                 1500 + len(text) // 2, stop or self.halt, temperature=0.2)
        out = self._correction(lang, text, got)
        if not GATES.sinking() and not (self.dead or (stop or self.halt).is_set()):
            BANDIT.record("correction", pv, out is not None)  # usable the first time, as a gated correction counts
        return out

    # ---------- writing help, subjects, cards ----------

    @traced("help_write")
    def help_write(self, chat_id, text, lang=None, stop=None):
        """Turn the player's draft into a line in the story's target language (English when the draft is mostly English):
        simple (A2), at the reader's level, and the way a local says it, each with English and Indonesian."""
        text = str(text or "").strip()[:1500]
        if not text:
            return None
        c = self._ctx(chat_id)
        target = Lang.code(c["cards"]) or "en"
        if lang not in ("de", "en"):
            lang = "en" if target == "en" or self._mostly_english(text) else target
        band = self.level(chat_id, lang, c)

        def note(b):
            row = next((x for x in Lang.BANDS if x[1] == b), None)
            return f"{row[4]} ({row[2]}-{row[3]} words)" if lang == "de" and row else self.LEVEL_NOTES.get(b, b)
        prompt = LEARN_HELP_WRITE.format(
            lang=Lang.LABEL.get(lang, lang), text=text, a2=note("A2"), band=band, band_note=note(band),
            native=self.NATIVE.get(lang, self.NATIVE["en"]),
            quote_rule="in German quotes: „...“" if lang == "de" else 'in quotes: "..."',
            en_rule='always "" (empty).' if lang == "en" else 'the English of "text".', id_style=LEARN_ID_STYLE)
        got = self._ask_json(c, prompt, 2000, stop, temperature=0.5)
        opts = [x for x in (got.get("options") or []) if isinstance(x, dict) and str(x.get("text") or "").strip()]
        levels = ("A2", "level", "native")
        labels = {"A2": "Simple (A2)", "level": f"Your level ({band})", "native": "Like a local"}
        options = []
        for i, lv in enumerate(levels):
            x = next((o for o in opts if str(o.get("level") or "").strip().lower() == lv.lower()), None)
            if x is None and len(opts) == len(levels):
                x = opts[i]
            if x is None:
                continue
            options.append({"level": lv, "label": labels[lv], "text": self._quoted(x["text"], lang),
                            "en": "" if lang == "en" else str(x.get("en") or "").strip(),
                            "id": str(x.get("id") or "").strip()})
        if not options:
            return None
        return {"input": text, "lang": lang, "options": options, "action": str(got.get("action") or "").strip()}

    @traced("switch")
    def switch_subject(self, chat_id, text, stop=None):
        """One German sentence for every subject, with the words that changed. Kept per sentence."""
        text = self._unquote(text)[:300]
        if not text:
            return None
        key = "sw:" + Translator.digest(text)
        cached = self.store.meta_get(key)
        if cached:
            return cached
        c = self._ctx(chat_id)
        rows = None
        for attempt in range(2):
            got = self._ask_json(c, LEARN_SWITCH.format(text=text, id_style=LEARN_ID_STYLE)
                                 + ("" if not attempt else "\nExactly 9 rows, one per subject."), 2500, stop, temperature=0.2)
            raw = [x for x in (got.get("rows") or []) if isinstance(x, dict) and str(x.get("sentence") or "").strip()]
            if len(raw) == len(self.SUBJECTS):
                rows = raw
                break
        if not rows:
            return None
        out = []
        for subject, x in zip(self.SUBJECTS, rows):
            s = self._unquote(x["sentence"])
            out.append({"subject": subject, "sentence": s, "changed": self._changed(text, s),
                        "en": str(x.get("en") or "").strip(), "id": str(x.get("id") or "").strip()})
        data = {"text": text, "rows": out}
        self.store.meta_set(key, data)
        return data

    def save_card(self, chat_id, kind, term, translation="", note="", example="", lang=""):
        """A card for the review deck. False when the term is there already."""
        kind = str(kind or "word").strip().lower()
        if kind not in self.KINDS:
            raise ValueError(f"Unknown card kind: {kind}")
        term = re.sub(r"\s+", " ", str(term or "")).strip()[:500]
        if not term:
            raise ValueError("A card needs a term.")
        lang = str(lang or "").strip().lower()
        if not lang:
            lang = next((x for x in (TXT.lang_of(example), TXT.lang_of(term)) if x in ("de", "en")), "") \
                or Lang.code(self._ctx(chat_id)["cards"])
        if self._known(term):
            return False
        return self.engine.vocab_add(term, str(translation or "").strip(), str(note or "").strip(),
                                     str(example or "").strip(), lang, kind)

    # ---------- practice ----------

    def _story_lines(self, chat_id, lang, c, depth=8):
        """Lines of the newest replies to practice with, newest first: [(text, English or "")]. German: the quoted
        lines; English: whole narration sentences."""
        assume = Lang.code(c["cards"]) == "de"
        out = []
        for it in self._replies(chat_id, depth):
            if lang == "de":
                out += [(q, tr) for q, tr in self.german_lines(it["content"], assume) if 3 <= len(TXT.words(q)) <= 20]
            else:
                out += [(s, s) for s in TXT.sentences(it["content"]) if 6 <= len(TXT.words(s)) <= 24
                        and not re.search(r"[\"“”„«»()*]", s) and TXT.lang_of(s) == "en"]
        seen, uniq = set(), []
        for x in out:
            if x[0] not in seen:
                seen.add(x[0])
                uniq.append(x)
        return uniq

    @traced("meanings")
    def meanings(self, c, lines, stop=None):
        """English and Indonesian meanings of lines: [{"en", "id"}] ("" where it could not be made). Kept per line."""
        out = [self.store.meta_get("mn:" + Translator.digest(x)) for x in lines]
        todo = [i for i, x in enumerate(out) if not x]
        if todo:
            got = self._ask_json(c, LEARN_MEANINGS.format(id_style=LEARN_ID_STYLE, n=len(todo),
                                                          lines="\n".join(f"{k + 1}. {lines[i]}" for k, i in enumerate(todo))),
                                 300 + 200 * len(todo), stop, temperature=0.4)
            items = got.get("items") or []
            if len(items) == len(todo):
                for i, x in zip(todo, items):
                    if isinstance(x, dict) and str(x.get("id") or "").strip():
                        out[i] = {"en": str(x.get("en") or "").strip(), "id": str(x["id"]).strip()}
                        self.store.meta_set("mn:" + Translator.digest(lines[i]), out[i])
        return [x or {"en": "", "id": ""} for x in out]

    @traced("challenge")
    def challenge(self, chat_id, lang="de", stop=None):
        """The Indonesian meaning of a line from the recent story; the reader writes it in `lang`."""
        lang = "en" if lang == "en" else "de"
        sid = self._story_chat(chat_id)
        if not sid:
            return None
        c = self.prompt.ctx(sid)
        pool = self._story_lines(sid, lang, c)
        fresh = [x for x in pool if x[0] not in self._recent] or pool
        if not fresh:
            return None
        ref = random.choice(fresh[:8])[0]
        self._recent = (self._recent + [ref])[-20:]
        mean = self.meanings(c, [ref], stop)[0]
        if not mean["id"]:  # there is a line, the model gave no meaning for it: a failure, not "nothing to practice"
            raise LearnError("Couldn't get the meaning of a story line from the model. Try again.")
        return {"lang": lang, "prompt_id": mean["id"], "ref": ref, "source": "story"}

    @traced("challenge")
    def challenge_check(self, chat_id, answer, ref, lang, prompt_id="", stop=None):
        """The reader's answer to a challenge: the correction shape, the reference and a score 0-100."""
        answer = str(answer or "").strip()[:1000]
        if not answer:
            return None
        lang = "en" if lang == "en" else "de"
        c = self._ctx(chat_id)
        prompt = LEARN_CHALLENGE.format(level=self.level(chat_id, lang, c), lang=Lang.LABEL[lang], prompt_id=prompt_id or "-",
                                        answer=answer, ref=ref or "-", id_style=LEARN_ID_STYLE,
                                        tr_rule='always "" (empty).' if lang == "en" else 'the English of "natural".')
        got = self._ask_json(c, prompt, 1500, stop, temperature=0.2)
        data = self._correction(lang, answer, got)
        if not data:
            return None
        try:
            score = int(round(float(got.get("score"))))
        except (TypeError, ValueError):
            score = 100 if data["ok"] else 50
        self.skill_add(lang, "write", 2 if data["ok"] else 1, chat_id)
        return {**data, "ref": str(ref or ""), "score": max(0, min(100, score))}

    def session(self, chat_id, stop=None):
        """A short daily session: due cards (up to 10), up to 3 German lines from the latest story with their English
        and Indonesian, and one line to shadow."""
        due = self.engine.vocab_due(10)
        lines, shadow = [], {"text": "", "lang": "de"}
        sid = self._story_chat(chat_id)
        if sid:
            c = self.prompt.ctx(sid)
            pool = self._story_lines(sid, "de", c)[:3]
            if pool:
                mean = self.meanings(c, [q for q, _ in pool], stop)
                lines = [{"text": q, "en": tr or mean[i]["en"], "id": mean[i]["id"]} for i, (q, tr) in enumerate(pool)]
                pick = next((x for x in lines if 4 <= len(TXT.words(x["text"])) <= 14), lines[0])
                shadow = {"text": pick["text"], "lang": "de"}
            else:
                en = self._story_lines(sid, "en", c)
                if en:
                    shadow = {"text": en[0][0], "lang": "en"}
        return {"due": due, "lines": lines, "shadow": shadow}

    # ---------- background ----------

    def wanted(self, chat):
        s = (chat or {}).get("settings") or {}
        return bool(chat) and chat["kind"] in ("rp", "group") and bool(s.get("learn_wo", True) or s.get("learn_vocab", True))

    def _needs(self, content, meta, assume):
        """Which parts of a reply still need work: "de" (its German lines), "en" (its English narration)."""
        h = Translator.digest(content)
        done = meta.get("learn_h") or {}
        parts = []
        if done.get("de") != h and self.german_lines(content, assume):
            parts.append("de")
        if done.get("en") != h and self.english_text(content, assume):
            parts.append("en")
        return parts

    def _todo(self, chat_id, depth):
        assume = Lang.code(self.prompt.ctx(chat_id)["cards"]) == "de"
        out = []
        for it in self._replies(chat_id, depth):
            if self._tries.get((it["root"], Translator.digest(it["content"])), 0) >= 2:
                continue
            if self._needs(it["content"], (self.store.msg(it["root"]) or {}).get("meta") or {}, assume):
                out.append((chat_id, it["root"]))
        return out

    def _next_auto(self):
        chat_id = self.engine.active_chat
        chat = self.store.chat(chat_id) if chat_id else None
        if not self.wanted(chat):
            return None
        key = (chat_id, chat.get("head_id"), getattr(self.store, "rev", None))
        if key == self._seen:
            return None
        self._seen = key
        todo = self._todo(chat_id, self.AUTO_DEPTH)
        if todo:
            self._seen = None  # more may be left after this one
        return todo[0] if todo else None

    def _loop(self):
        while not self.dead and not self.engine.dead:
            time.sleep(3)
            try:
                self._once()
            except Exception:
                pass

    def _once(self):
        e = self.engine
        if self.dead or e.busy or e.bg_busy or e.importing or e.dead or time.time() < self._pause or not e.servers.ready():
            return
        if not e.try_bg():  # claim first: finding the next job reads the database for a while
            return
        try:
            self._work(e)
            self._errors = 0
        except Exception:
            # the server refused (or something broke): wait before the next try, longer each time in a row (1 minute,
            # doubling, at most 15), instead of asking again every tick
            if not e.bg_cancel.is_set():
                self._errors += 1
                self._pause = time.time() + min(900, 60 * 2 ** (self._errors - 1))
            raise
        finally:
            e.end_bg()

    def _work(self, e):
        """One piece of background work (the caller holds the background claim)."""
        job = self._next_auto()
        if e.busy:
            return
        if job:
            with LLM_CLIENT.lane(LLM.BACKGROUND):
                self.study(*job, stop=e.bg_cancel)
        elif self._rarity_due():  # game mode: old word cards get a rarity, a batch at a time
            with LLM_CLIENT.lane(LLM.BACKGROUND):
                self.fill_rarity(stop=e.bg_cancel)
        else:
            quiz = self._next_quiz()  # game mode: the comprehension quiz after a German reply (every 4 at most)
            if quiz and not e.busy:
                with LLM_CLIENT.lane(LLM.BACKGROUND):
                    self.quiz_make(*quiz, stop=e.bg_cancel)

    def _save_part(self, root, part, h, **values):
        with self.store.lock:  # read and write at once: the Translator writes into the same meta
            m = self.store.msg(root)
            if not m:
                return False
            meta = m.get("meta") or {}
            self.store.update_message(root, meta={**meta, **values, "learn_h": {**(meta.get("learn_h") or {}), part: h}})
        return True

    @traced("study", ids=True)
    def study(self, chat_id, root, stop=None):
        """Background work on one reply (keyed by its first message): its German lines broken down (kept per sentence
        and per line), their nouns ("nouns" in the meta) and new words (cards, when learn_vocab is on), and the hard
        English words of its narration ("hard"). True when all of it is done."""
        stop = stop or self.halt
        chat = self.store.chat(chat_id)
        if not self.wanted(chat):
            return False
        item = next((it for it in self.engine.display(chat_id, 200)["items"] if it["kind"] == "bot" and it["root"] == root), None)
        m = self.store.msg(root)
        if not item or not m or not (item.get("content") or "").strip():
            return False
        content, h = item["content"], Translator.digest(item["content"])
        try:
            return self._study(chat_id, root, chat, m, content, h, stop)
        except Exception:
            if not stop.is_set():  # a failed request counts as a failed try: the reply is given up after two
                self._tries[(root, h)] = self._tries.get((root, h), 0) + 1
            raise

    def _study(self, chat_id, root, chat, m, content, h, stop):
        c = self.prompt.ctx(chat_id)
        assume = Lang.code(c["cards"]) == "de"
        parts = self._needs(content, m.get("meta") or {}, assume)
        ok, changed = True, False
        if "de" in parts:
            got = self._breakdown(chat_id, c, [q for q, _ in self.german_lines(content, assume)], stop)
            if got is None:
                ok = False
            else:
                nouns, words = got
                changed = self._save_part(root, "de", h, nouns=nouns) or changed
                if chat["settings"].get("learn_vocab", True):
                    self._add_words(chat, words, game=self.game_on(chat_id, c))
        if "en" in parts and not stop.is_set():
            hard = self._hard_words(c, self.english_text(content, assume), stop)
            if hard is None:
                ok = False
            else:
                changed = self._save_part(root, "en", h, hard=hard) or changed
        if changed:
            self.engine.emit("history", chat_id)
        if not ok and not stop.is_set():
            self._tries[(root, h)] = self._tries.get((root, h), 0) + 1
        return ok and not stop.is_set()

    def new_cap(self, chat):
        """How many new cards the background may add a day (chat setting learn_new_cap; 0 adds none)."""
        try:
            return max(0, int(((chat or {}).get("settings") or {}).get("learn_new_cap", self.NEW_CAP)))
        except (TypeError, ValueError):
            return self.NEW_CAP

    def _add_words(self, chat, words, game=False):
        """New words of a reply as cards, within the day's cap: every new card is due at once, so a long reading
        session would otherwise bury the reader in reviews. Each keeps its rarity; in game mode a rare or epic one is
        celebrated."""
        day = time.strftime("%Y-%m-%d")
        with self.store.lock:
            row = self.store.meta_get("learn_new_day") or {}
            used = int(row.get("n") or 0) if row.get("day") == day else 0
        room, added = self.new_cap(chat) - used, 0
        for w in words:
            if added >= room:
                break
            if not self._known(w["lemma"]) and self.engine.vocab_add(w["lemma"], w["id"], w["en"], w["example"], "de",
                                                                       "word", w.get("rarity") or ""):
                added += 1
                if game:
                    self._new_word(chat["id"], w["lemma"], w.get("rarity") or "")
        if added:
            with self.store.lock:
                row = self.store.meta_get("learn_new_day") or {}
                used = int(row.get("n") or 0) if row.get("day") == day else 0
                self.store.meta_set("learn_new_day", {"day": day, "n": used + added})
        return added

    def _breakdown(self, chat_id, c, lines, stop):
        """One request per BATCH sentences for all German lines of a reply. Every sentence is kept as a word-order
        entry; a line of several sentences also as one entry. Returns (nouns, words) or None when nothing came back."""
        units = [(line, TXT.sentences(line) or [line]) for line in lines]
        sentences = list(dict.fromkeys(s for _, ss in units for s in ss))
        level = self.level(chat_id, "de", c)
        german = " ".join(sentences)
        made, nouns, words = {}, {}, []
        for i in range(0, len(sentences), self.BATCH):
            part = sentences[i:i + self.BATCH]
            if stop.is_set():
                return None
            got = self._ask_json(c, LEARN_BREAKDOWN.format(level=level, max_words=self.MAX_WORDS, id_style=LEARN_ID_STYLE,
                                                           sents="\n".join(f"{k + 1}. {s}" for k, s in enumerate(part))),
                                 800 + 700 * len(part), stop, temperature=0.3)
            items = [x for x in (got.get("items") or []) if isinstance(x, dict)]
            for k, s in enumerate(part):
                it = next((x for x in items if str(x.get("n")) == str(k + 1)), None)
                if it is None and len(items) == len(part):
                    it = items[k]
                data = Translator.wo_parse(Translator.wo_key(s)[0], it) if it else None
                if data:
                    made[s] = data
            for noun, g in (got.get("nouns") or {}).items() if isinstance(got.get("nouns"), dict) else []:
                noun, g = str(noun).strip(), str(g or "").strip().lower()[:1]
                if noun and g in ("m", "f", "n") and re.search(r"(?<!\w)" + re.escape(noun) + r"(?!\w)", german):
                    nouns[noun] = g
            for w in got.get("words") or []:
                if not isinstance(w, dict):
                    continue
                lemma = re.sub(r"\s+", " ", str(w.get("lemma") or "")).strip()[:60]
                ex = re.sub(r"\s+", " ", str(w.get("example") or "")).strip()
                if not lemma or not str(w.get("id") or w.get("en") or "").strip():
                    continue
                if ex not in sentences:
                    head = lemma.split()[-1].lower()
                    ex = next((s for s in part if head[:4] in s.lower()), part[0])
                if len(words) < self.MAX_WORDS and lemma.lower() not in {x["lemma"].lower() for x in words}:
                    rarity = self._rarity_merge(lemma, "de", str(w.get("rarity") or "").strip().lower())
                    words.append({"lemma": lemma, "en": str(w.get("en") or "").strip(), "id": str(w.get("id") or "").strip(),
                                  "example": ex, "rarity": rarity})
        if not made:
            return None
        for s, data in made.items():
            text, key = Translator.wo_key(s)
            if not self.store.meta_get(key):  # one the reader already opened stays as it was
                self.store.meta_set(key, data)
        for line, sents in units:
            if len(sents) > 1 and all(s in made for s in sents):
                text, key = Translator.wo_key(line)
                if not self.store.meta_get(key):
                    self.store.meta_set(key, self._join(text, [made[s] for s in sents]))
        return nouns, words

    @staticmethod
    def _join(text, parts):
        """Breakdowns of a line's sentences as one breakdown of the line (chunk numbers shifted)."""
        chunks, en, id_ = [], [], []
        for d in parts:
            off = len(chunks)
            chunks += d["chunks"]
            en += [{"text": x["text"], "chunk": x["chunk"] + off} for x in d["en"]]
            id_ += [{"text": x["text"], "chunk": x["chunk"] + off} for x in d["id"]]
        return {"text": text, "chunks": chunks, "en": en, "id": id_}

    HARD_ZIPF = 4.5  # an English word this common (or a phrase whose rarest word is) is no C1 word for a B1 reader

    def _hard_words(self, c, text, stop):
        """[{"word", "id"}] of the C1+ English words in the text, or None when the answer was unusable. A word the
        frequency list knows as common is dropped (the model marks some everyday words)."""
        got = self._ask_json(c, LEARN_HARD.format(n=8, text=text[:6000], id_style=LEARN_ID_STYLE), 1200, stop,
                             temperature=0.3)
        if not isinstance(got.get("hard"), list):
            return None
        low, out, dropped = text.lower(), [], 0
        for x in got["hard"]:
            if not isinstance(x, dict):
                continue
            w, mean = re.sub(r"\s+", " ", str(x.get("word") or "")).strip(), str(x.get("id") or "").strip()
            if w and mean and w.lower() in low and w.lower() not in {y["word"].lower() for y in out}:
                toks = Freq.tokens(w)
                if toks and min(Freq.zipf(t, "en") for t in toks) >= self.HARD_ZIPF:
                    dropped += 1
                    continue
                out.append({"word": w, "id": mean})
        GATES.count("hard_word_dropped", dropped, self.store)  # counted like every gate (the pipeline)
        return out[:8]
