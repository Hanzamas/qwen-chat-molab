GAME_QUEST = """Make three different small quests for a player who is learning {lang} through a roleplay story. It is a fun
game, not a test: each is one small thing their character can do in the current scene by saying something in {lang}.
The reader is at level {band}, so the {lang} it needs is {size}.
The scene (the latest story reply):
{scene}
Phrases the player knows from the game (id: phrase = meaning):
{kit}
{avoid}{focus}
Return ONLY JSON: {{"quests": [{{"title": "...", "goal": "...", "hint_chunks": ["id"], "check": "...", "reward": "..."}}]}}
with three quests, the best one first. Rules for each:
- "title": at most 5 English words, playful, like "Order a coffee" or "Ask her name".
- "goal": one English sentence: what the player's character does in this scene by saying it in {lang}. It uses who and
  what is in the scene above.
- "hint_chunks": up to 3 ids from the list above that help with the goal (an empty list when none fits).
- "check": what counts as done, for a judge who reads the player's next messages. Be generous: an attempt in {lang} that
  gets the meaning across counts; mistakes are fine.
- "reward": something small and pleasant that happens in the story when it is done (a smile, a free cookie, a phone
  number, a useful tip). It fits the scene and does not end it."""

# The second version of GAME_QUEST (the same slots): the rules the quest gates check (about this scene, not a repeat)
# spelled out and numbered, so more of the three pass the first time. PromptBandit picks one per request.
GAME_QUEST_V2 = """Make three different small quests for a player who is learning {lang} through a roleplay story. It is a fun
game, not a test: each is one small thing their character can do in the current scene by saying something in {lang}.
The reader is at level {band}, so the {lang} it needs is {size}.
The scene (the latest story reply):
{scene}
Phrases the player knows from the game (id: phrase = meaning):
{kit}
{avoid}{focus}
Return ONLY JSON, nothing before or after it: {{"quests": [{{"title": "...", "goal": "...", "hint_chunks": ["id"], "check": "...",
"reward": "..."}}]}}
with three quests, the best one first. Rules for each, checked one by one:
1. "title": at most 5 English words, playful, like "Order a coffee" or "Ask her name".
2. "goal": one English sentence: what the player's character does in this scene by saying it in {lang}. Name a person,
   a thing or a place from the scene above with the same word the scene uses, so it clearly happens here and now.
3. The three quests are about different things, and none is like one the player had lately.
4. "hint_chunks": up to 3 ids from the list above that help with the goal (an empty list when none fits).
5. "check": what counts as done, for a judge who reads the player's next messages. Be generous: an attempt in {lang}
   that gets the meaning across counts; mistakes are fine.
6. "reward": something small and pleasant that happens in the story when it is done (a smile, a free cookie, a phone
   number, a useful tip). It fits the scene and does not end it."""

GAME_JUDGE = """A player who is learning {lang} has these small quests in a roleplay story:
{quests}
The story just before their message:
{scene}
The player's message:
{text}

Which quests does this message complete? Be generous: an attempt in {lang} that gets the meaning across counts, and
mistakes are fine. A quest needs some {lang} in the message; the same thing said only in {others} does not count.
Return ONLY JSON: {{"done": ["quest id"], "quote": {{"quest id": "the exact words from the player's message that do it"}},
"why": {{"quest id": "a short, warm reason in English"}}}} ("done" is an empty list when no quest is complete; "quote"
copies the words of the message as written)."""

GAME_CLAIM = """A player who is learning English has this small goal in a roleplay story: use the structure "{title}".
{goal}
An example of it: "{example}"

English sentences the player wrote:
{sentences}

Does one of these sentences use this structure as a real clause? A grammar mistake or a typo is fine. The keyword alone
in another meaning, a question about the words, or a fragment without a verb does not count.
Return ONLY JSON: {{"used": true or false, "quote": "the sentence that uses it, copied exactly as written, or empty"}}"""

GAME_BOSS = """Write a short voicemail that {who} leaves for the player in a roleplay story. The player is learning {lang}
and reads at level {band}; write it one step harder, at {step}: {size}. It fits the story so far:
{scene}

Return ONLY JSON: {{"text": "...", "{tr}": "...", "questions": [{{"q": "...", "options": ["...", "...", "...", "..."],
"answer": 0}}], "reply_prompt": "..."}}
Rules:
- "text": what {who} says, only in {lang}: 2-5 short sentences of natural spoken {lang}, the way people talk on a
  voicemail, with the most common everyday words. No translation in it.{structures}
- "{tr}": the same message in natural {tr_lang}.{tr_style}
- "questions": exactly 5 questions in simple English about what the message says. Each needs the message to answer (not
  common sense) and has 4 short, different English options; "answer" is the index (0-3) of the one right option.{paraphrase}
- "reply_prompt": one short English line that asks the player to answer {who} in {lang} (a short phrase is fine)."""

# the lines only an English boss gets (GAME_BOSS's slots stay empty for the other languages)
GAME_BOSS_EN = {
    "structures": "\n  Use at least two of these structures naturally: {structs}.",
    "tr_style": " Everyday Indonesian, the way people really talk, not word for word.",
    "paraphrase": "\n  Questions and options use other words than the message (say it in other words); the wrong options also"
                  "\n  use words from the message, so matching words does not find the answer."}

# The second version of GAME_BOSS (the same slots): the boss gates' rules (in the language, short everyday sentences,
# questions only the message answers, four different options) numbered and checked before answering, so the voicemail
# passes the first time more often. PromptBandit picks one per request.
GAME_BOSS_V2 = """Write a short voicemail that {who} leaves for the player in a roleplay story. The player is learning {lang}
and reads at level {band}; write it one step harder, at {step}: {size}. It fits the story so far:
{scene}

Return ONLY JSON, nothing before or after it: {{"text": "...", "{tr}": "...", "questions": [{{"q": "...", "options":
["...", "...", "...", "..."], "answer": 0}}], "reply_prompt": "..."}}
Rules, checked one by one:
1. "text": what {who} says, only in {lang}: 2-5 short sentences of natural spoken {lang}, the way people talk on a
  voicemail. Use the most common everyday words and keep every sentence short; names from the story are fine. No
  translation in it.{structures}
2. "{tr}": the same message in natural {tr_lang}.{tr_style} Keep it sentence for sentence.
3. "questions": exactly 5 questions in simple English about what the message says. Each asks for a detail only the
  message gives (a time, a place, a thing, a reason), never common sense. Each has 4 short options that are all
  different; "answer" is the index (0-3) of the one right option.{paraphrase}
4. "reply_prompt": one short English line that asks the player to answer {who} in {lang} (a short phrase is fine).
Before you answer, check: 5 questions, 4 different options each, every "answer" between 0 and 3."""

GAME_BOSS_SOLVE = """Read this {lang} voicemail, then answer each question about it.
The voicemail:
{text}

The questions (each with its options, numbered from 0):
{questions}

Return ONLY JSON: {{"answers": [0]}} with one number per question, in order: the option the voicemail says."""

GAME_BOSS_GUESS = """These are questions about a voicemail you cannot hear. Guess the most likely answer to each one from
the question and its options alone (common sense, how such messages usually go).
{questions}

Return ONLY JSON: {{"answers": [0]}} with one number per question, in order: your best guess (options are numbered from
0)."""

GAME_RARITY = """How rare is each numbered {lang} word or phrase below for a learner? Return ONLY JSON:
{{"items": [{{"n": 1, "rarity": "common"}}]}} with one item per numbered line, in order.
"common": among the ~500 most used words. "uncommon": among the ~2000 most used. "rare": beyond that. "epic": an idiom,
slang, or a particle used the way speakers do (doch, halt, mal).
{lines}"""

GAME_BADGES = [
    ("first_sentence", "First sentence", "You wrote a whole sentence yourself."),
    ("first_quest", "First quest", "You finished your first quest."),
    ("quests_10", "Quest hero", "Ten quests done."),
    ("words_50", "50 words", "50 words in your collection."),
    ("words_100", "100 words", "100 words in your collection."),
    ("words_250", "250 words", "250 words in your collection."),
    ("first_rare", "Rare find", "Your first rare word."),
    ("first_epic", "Epic find", "Your first epic word."),
    ("first_boss", "Boss beaten", "You beat your first boss."),
    ("days_7", "Seven days", "You played on seven different days."),
    ("band_A1", "Reached A1", "Your level reached A1."),
    ("band_A2", "Reached A2", "Your level reached A2."),
    ("band_B1", "Reached B1", "Your level reached B1."),
    ("band_B2", "Reached B2", "Your level reached B2."),
    ("band_C1", "Reached C1", "Your level reached C1."),
]


class GameMixin:
    """Game mode of the learning pack (chat setting learn_game): the reader's own level (Reader), a phrase kit, quests
    the story offers, words collected with a rarity, a daily five, a boss that opens the next band and badges. Points
    from play fill the bar of the band (five stars); a full bar brings the boss. Never a penalty and never a lost
    streak. The English track (setting learn_game_en, on by default beside a story in another language) levels English
    too: its words, builder quests judged without the model (GAME_PATTERNS), Rebuild, talk XP and an English boss.
    Celebrations go to game_listeners as fn(chat_id, event) (the widget subscribes); game_state() is the whole picture
    for the page. Mixed into Learner, which provides the model calls, corrections and the store."""

    WORD_XP, WORD_XP_MAX, OK_XP = 0.05, 0.5, 0.2   # own words in a player message, and a correction that says ok
    QUEST_XP, DAILY_XP, BOSS_XP, ADJUST = 1.5, 0.5, 5.0, 3.0
    QUEST_TURNS = 4      # player turns since the last offer before the story offers a new quest
    MAX_QUESTS = 2
    MASTERED = 5         # uses of a phrase that make it mastered
    # the boss: a band boss is ready when the bar is full (a failed try: again a day later); at the top band (C1) it is
    # weekly practice. The reply scores right 30, an attempt in the language 25, anything else 5 (questions: 70).
    BOSS_DAYS, BOSS_RETRY_DAYS, BOSS_PASS = 7, 1, 70
    BOSS_REPLY = (30.0, 25.0, 5.0)
    # an English boss's reply asks for a sentence structure: used and right 30, used 25, English without it 20, else 5
    # (three right answers pass alone; two need the structure)
    BOSS_REPLY_EN = (30.0, 25.0, 20.0, 5.0)
    # the English track (chat setting learn_game_en): builder quests from GAME_PATTERNS, Rebuild and talk XP
    PATTERN_RECENT, STRETCH = 5, 0.3   # patterns a new builder quest must not repeat; the chance of one band above
    # the builder judge's gates: a sentence of at least 5 words, no near copy of the example (word Jaccard), no line of
    # the last 3 story replies (share of its words found there, in order)
    BUILDER_WORDS, BUILDER_COPY, BUILDER_STORY, BUILDER_REPLIES = 5, 0.6, 0.8, 3
    # a builder quest gives half its XP at the hit and the other half when the message's correction says the sentence
    # is right (or none comes: corrections off, failed, or not here after FIX_WAIT seconds)
    FIX_WAIT = 120.0
    # "I did use it": claims a day, and the sentences the patterns missed that are kept (meta learn_pattern_misses)
    CLAIM_DAY, MISSES_KEEP = 5, 50
    REBUILD_XP, TALK_XP, DAY_CAP = 0.2, 0.2, 2.0   # a Rebuild right at once, a good shadowing; each at most 2.0 a day
    TALK_MIN = 60        # the shadowing score that gives talk XP
    REBUILD_WORDS, REBUILD_CHUNKS, REBUILD_OPEN, REBUILD_RECENT = (4, 14), (3, 7), 5, 20
    # short words that stay with the word after them when a sentence is cut into Rebuild pieces
    GLUE = {"en": {"a", "an", "the", "to", "of", "in", "on", "at", "my", "your", "his", "her", "its", "our", "their"},
            "de": {"der", "die", "das", "den", "dem", "des", "ein", "eine", "einen", "einem", "einer", "eines", "kein",
                   "keine", "keinen", "keinem", "keiner", "mein", "meine", "meinen", "meinem", "meiner", "dein", "deine",
                   "deinen", "deinem", "deiner", "sein", "seine", "seinen", "seinem", "seiner", "ihr", "ihre", "ihren",
                   "ihrem", "ihrer", "unser", "unsere", "unseren", "unserem", "in", "im", "an", "am", "auf", "zu", "zum",
                   "zur", "mit", "von", "vom", "bei", "beim", "nach", "aus", "für", "um", "über", "unter", "vor",
                   "hinter", "neben", "zwischen", "durch", "gegen", "ohne", "ins", "ans", "aufs"}}
    RARITIES = ("common", "uncommon", "rare", "epic")
    QUEST_SIZE = {"A0": "one short phrase of 1-4 words", "A1": "one short sentence of 3-6 words",
                  "A2": "one or two short sentences", "B1": "a few sentences", "B2": "a few sentences",
                  "C1": "a few sentences"}
    BOSS_SIZE = {"A1": "sentences of 3-6 words, present tense, everyday words",
                 "A2": "sentences of 5-10 words, everyday words, the Perfekt allowed",
                 "B1": "sentences of 8-15 words that may join two ideas", "B2": "natural speed with some idioms",
                 "C1": "like a native speaker, slang allowed"}
    BOSS_SIZE_EN = {**BOSS_SIZE, "A2": "sentences of 5-10 words, everyday words, the past simple allowed",
                    "B2": "sentences of 10-20 words at natural speed, with some idioms",
                    "C1": "sentences of 12-25 words, like a native speaker, slang allowed"}
    # an English boss above B1 (the frequency list stops at B1): the voicemail uses 2 sentence structures of band B1 or
    # higher (5 are offered), and at most one sentence is longer than the band's
    BOSS_EN_HIGH, BOSS_STRUCTS, BOSS_STRUCTS_NEED = ("B2", "C1"), 5, 2
    MATCH_ZIPF = 6.0     # the word-match gate: words this common (the, und, yang) are no content words
    INTERNATIONAL = {"okay", "ok", "super", "hi", "cool", "wifi", "wlan", "bro", "deadline", "party"}
    # quality gates: the model's mistakes (a wrong answer key, text too hard, a quest done that was not) never reach the
    # reader; a failed gate means another try, then something safe (counted in meta learn_stats["gates"])
    SIMILAR = 0.5        # word overlap (Jaccard) of title and goal that makes a quest a repeat
    RECENT = 10          # quests done, skipped or marked bad that a new one must not repeat
    BAD_KEEP = 20        # what the reader marked bad (meta learn_bad)
    BOSS_ASK, BOSS_SHOW, BOSS_TRIES = 5, 3, 2   # questions asked of the model, shown, and generations at most
    BOSS_COVER, BOSS_SLACK = 0.9, 2             # everyday words in the voicemail, and words over the band's sentences
    BOSS_TOP = {"A0": 1000, "A1": 1000, "A2": 2000, "B1": 4000}  # the frequency list's top N per band (B2 up: no check)
    QUOTE_SHARE = 0.8    # how much of the judge's quote must be in the player's message, in order
    GENERIC = {"say", "ask", "tell", "use", "try", "make", "get", "give", "someone", "something", "player", "character",
               "scene", "story", "phrase", "word", "words", "german", "english", "indonesian", "deutsch", "small", "short",
               "simple", "quest", "goal", "speak", "talk"}
    # the quality test (one run measures the real model: bosses and quest rounds made and thrown away, meta
    # learn_quality_test): at most this many per language, and the made bosses kept as samples per language
    QT_KEY, QT_MAX, QT_SAMPLES = "learn_quality_test", 30, 3

    def _game_init(self):
        self.game_listeners = []  # fn(chat_id, event) for small celebrations (the widget's game_event)
        self._judged = set()      # player messages whose quests were judged
        self._rarity_tries = {}   # card id -> failed rarity answers (given up after two)
        self._rarity_rev = None
        self._rng = random.Random()  # builder quests and Rebuild (tests seed it)
        self._qt_lock = threading.Lock()
        self._qt = None           # the running quality test: {"stop": Event, "chat_id"}
        self.prompt.game_hooks.append(self._game_note)

    def _game_retire(self):
        if self._game_note in self.prompt.game_hooks:
            self.prompt.game_hooks.remove(self._game_note)

    # ---------- basics ----------

    def game_on(self, chat_id, c=None):
        """Game mode in this chat (setting learn_game; on by default in stories with a target language)."""
        try:
            if not chat_id or not self.store.chat(chat_id):
                return False
            return Reader.game_on(c or self.prompt.ctx(chat_id))
        except Exception:
            return False

    def game_set(self, chat_id, on, en=None):
        """Switch game mode for a chat (and with `en` the English track, setting learn_game_en); the frozen prompt
        follows on the next turn. Returns game_state."""
        if not self.store.chat(chat_id):
            raise self.Error("That chat is no longer there.")
        if en is None:
            self.store.chat_settings(chat_id, learn_game=bool(on))
        else:
            self.store.chat_settings(chat_id, learn_game=bool(on), learn_game_en=bool(en))
        return self.game_state(chat_id)

    def _track_on(self, chat_id, lang, c=None):
        """Play in `lang` counts in this chat: game mode is on and it is the story's language, or English with the
        English track on."""
        try:
            if not chat_id or not self.store.chat(chat_id):
                return False
            c = c or self.prompt.ctx(chat_id)
            if not Reader.game_on(c):
                return False
            return lang == Lang.code(c["cards"]) or (lang == "en" and Reader.en_on(c))
        except Exception:
            return False

    def _day_gain(self, chat_id, lang, kind, points, cap=None):
        """XP with a daily cap per kind and language (meta learn_day). The points given (0 when the cap is reached)."""
        cap = self.DAY_CAP if cap is None else cap
        day = self._today()
        with self.store.lock:
            d = self.store.meta_get("learn_day") or {}
            if not isinstance(d, dict) or d.get("day") != day:
                d = {"day": day, "gain": {}}
            key = f"{kind}:{lang}"
            used = float((d.get("gain") or {}).get(key) or 0)
            give = round(max(0.0, min(float(points), cap - used)), 3)
            if give <= 0:
                return 0.0
            d.setdefault("gain", {})[key] = round(used + give, 3)
            self.store.meta_set("learn_day", d)
        self._gain(chat_id, lang, give, kind)
        return give

    @staticmethod
    def _lang_code(lang):
        lang = str(lang or "").strip().lower()
        if not re.fullmatch(r"[a-z]{2}", lang):
            raise ValueError(f"Unknown language: {lang}")
        return lang

    def _game_lang(self, chat_id, c=None):
        """The language this chat's game is about (the story's target language), or ""."""
        try:
            c = c or self._ctx(chat_id)
            return Lang.code(c["cards"]) or ""
        except Exception:
            return ""

    def _event(self, chat_id, ev):
        for fn in list(self.game_listeners):
            try:
                fn(chat_id, ev)
            except Exception:
                pass

    def _today(self):
        return time.strftime("%Y-%m-%d")

    @staticmethod
    def norm(text):
        """Lowercase words separated by single spaces (punctuation and quote marks gone): how phrases are matched."""
        return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", str(text or "").casefold())).strip()

    # ---------- the quality log ----------

    def _gate(self, key, n=1):
        """Count a decision of a quality gate (shown on the page as the quality line), through the gate pipeline
        (GATES.count). In the quality test's thread the count goes to that test's own tally instead (GATES.sink), never
        to the reader's line."""
        GATES.count(key, n, self.store)

    def _remember_bad(self, kind, text):
        """Something the reader marked as bad (a quest, a boss answer): meta learn_bad, the last 20."""
        with self.store.lock:
            rows = [x for x in self.store.meta_get("learn_bad") or [] if isinstance(x, dict)]
            rows.append({"kind": kind, "text": str(text or "")[:300], "at": round(time.time(), 1)})
            self.store.meta_set("learn_bad", rows[-self.BAD_KEEP:])

    def quality(self):
        """{gate: count} of the gates that fired (none: {})."""
        gates = (self.store.meta_get("learn_stats") or {}).get("gates") or {}
        return {k: int(v) for k, v in gates.items() if isinstance(v, (int, float)) and v}

    # ---------- the reader's level ----------

    def reader(self, lang):
        """{"lang", "value", "band", "next_band", "progress" (0..1 within the band), "label", "stars" (0-5), "full" (the
        bar is full: the boss is next), "unlocked" (band name), "cap" (how high play can take the value)}."""
        return Reader.get(self.store, self._lang_code(lang))

    def reader_set(self, lang, value):
        """The reader sets their own level (0-100); the band it falls in becomes the unlocked one (up or down). No
        celebration: it is a setting, not a gain."""
        lang = self._lang_code(lang)
        v = max(0.0, min(100.0, float(value)))
        with self.store.lock:
            raw = Reader.raw(self.store)
            row = dict(raw.get(lang)) if isinstance(raw.get(lang), dict) else {}
            now = round(time.time(), 1)
            row.update(value=round(v, 3), set_at=now, unlocked=Reader.band(v)[1])
            row["history"] = ((row.get("history") or []) + [[now, row["value"], "set"]])[-50:]
            raw[lang] = row
            self.store.meta_set(Reader.KEY, raw)
        return self.reader(lang)

    def reader_adjust(self, lang, direction, chat_id=None):
        """The reader says the story's {lang} is too easy ("harder": +3 past the cap, and the band it reaches is
        unlocked) or too hard ("easier": -3, the unlocked band stays). The next turn's note tells the story at once."""
        lang = self._lang_code(lang)
        if direction not in ("harder", "easier"):
            raise ValueError(f"Unknown direction: {direction}")
        harder = direction == "harder"
        SIGNALS.add("too_easy" if harder else "too_hard", "", self.reader(lang)["value"], chat_id, lang)
        self._gain(chat_id, lang, self.ADJUST if harder else -self.ADJUST, "too easy" if harder else "too hard",
                   earned=False, quiet=True)
        label = Lang.LABEL.get(lang, lang)
        sid = self._story_chat(chat_id)
        if sid:
            self._add_note(sid, f"The reader said the {label} feels too easy: from this turn on, a little more {label} and "
                                f"slightly longer lines." if harder else
                           f"The reader said the {label} feels too hard: from this turn on, fewer and shorter {label} "
                           f"lines with the most common words only.")
        return self.reader(lang)

    def _gain(self, chat_id, lang, points, reason, floor=None, earned=True, quiet=False, start=None):
        """Change the reader's value (0-100). Points earned in play (earned) fill the bar only up to the cap, the top
        of the unlocked band (what goes over is dropped, and still counts in "earned" for the stats); other changes
        (the boss, "Too easy") go past it and unlock the band they reach. start: the value moves up to it first (the
        boss: the start of the next band). Unless quiet: an xp event (none for a change of 0), level_up and its badge
        for a band reached, a star gained in play, and boss_ready once when the bar fills (again only in another band).
        Returns the change."""
        with self.store.lock:
            raw = Reader.raw(self.store)
            row = dict(raw.get(lang)) if isinstance(raw.get(lang), dict) else {}
            before = Reader.value(self.store, lang)
            unl = Reader.unlocked_of(row, before)
            base = max(before, float(start)) if start is not None else before
            val = max(0.0, min(100.0, base + float(points)))
            if floor is not None:
                val = max(val, float(floor))
            if earned and points > 0:
                val = min(val, max(before, Reader.cap(before, unl)))
                row["earned"] = round(float(row.get("earned") or 0) + float(points), 3)
            elif not earned:
                unl = max(unl, Reader.band(val)[1])
            val = round(val, 3)
            info0, info1 = Reader.info(lang, before, unl), Reader.info(lang, val, unl)
            ready = not quiet and val != round(before, 3) and info1["full"] and bool(info1["next_band"]) \
                and row.get("ready_for") != Reader.band(val)[1]
            if ready:
                row["ready_for"] = Reader.band(val)[1]
            row.update(value=val, unlocked=unl)
            if val != round(before, 3):
                row["history"] = ((row.get("history") or []) + [[round(time.time(), 1), val, reason]])[-50:]
            raw[lang] = row
            self.store.meta_set(Reader.KEY, raw)
        gain = round(val - before, 3)
        if quiet or not gain:
            return val - before
        b0, b1 = Reader.band(before), Reader.band(val)
        self._event(chat_id, {"type": "xp", "lang": lang, "gain": gain, "reason": reason, "reader": info1})
        if b1[1] > b0[1]:
            self._event(chat_id, {"type": "level_up", "lang": lang, "band": b1[0]})
            for i in range(b0[1] + 1, b1[1] + 1):
                self._badge(chat_id, "band_" + Reader.BANDS[i][1])
        elif earned and info1["stars"] > info0["stars"]:
            self._event(chat_id, {"type": "star", "lang": lang, "band": b1[0], "stars": info1["stars"]})
        if ready:
            self._event(chat_id, {"type": "boss_ready", "lang": lang, "band": info1["band"],
                                  "next_band": info1["next_band"]})
        return val - before

    def _earned(self, lang):
        """Every point earned in play, also what went over a full bar (stats)."""
        row = Reader.raw(self.store).get(lang)
        try:
            return float(row.get("earned") or 0) if isinstance(row, dict) else 0.0
        except (TypeError, ValueError):
            return 0.0

    # ---------- notes for the next turn ----------

    def _add_note(self, chat_id, text, after=None):
        """A line for the note of the first player message after message `after` (default: anything there now)."""
        if after is None:
            row = self.store.one("SELECT MAX(id) AS m FROM messages")
            after = int((row or {}).get("m") or 0)
        with self.store.lock:
            notes = list(((self.store.chat(chat_id) or {}).get("settings") or {}).get("game_notes") or [])
            notes.append({"text": text, "after": int(after), "at": round(time.time(), 1)})
            self.store.chat_settings(chat_id, game_notes=notes[-8:])

    def _pending_notes(self, chat_id, path):
        """Notes waiting for this turn: the current player message is the first one on the path after their message
        (a reroll of that reply gets them again; later turns do not)."""
        if not path or path[-1]["role"] != "user":
            return []
        notes = ((self.store.chat(chat_id) or {}).get("settings") or {}).get("game_notes") or []
        users = [m["id"] for m in path if m["role"] == "user"]
        out = []
        for n in notes:
            later = [u for u in users if u > int(n.get("after") or 0)]
            if later and later[0] == path[-1]["id"] and n.get("text"):
                out.append(str(n["text"]))
        return out

    def _game_note(self, chat_id, c, path):
        """Prompt hook: what game mode adds to the note of a turn (the phrases to recycle, active quests, rewards)."""
        if self.dead or self.engine.dead:
            return []
        lang = Lang.code(c["cards"])
        if not lang:
            return []
        label = Lang.LABEL.get(lang, lang)
        out = []
        phrases = self.recycle(chat_id, lang)
        if phrases:
            out.append(f"{label} the reader is learning right now (let characters reuse one or two of these naturally "
                       f"where they fit; never force them): " + " · ".join(f'"{p}"' for p in phrases))
        for q in self._model_active(self._quests(chat_id)):
            out.append(f"The player has a small goal in this scene: {q['goal']} Give them a natural chance to do it "
                       f"(a character asks, or the situation invites it); never mention goals or quests.")
        return out + self._pending_notes(chat_id, path)

    def recycle(self, chat_id, lang, n=6):
        """Up to n phrases the reader is learning now: the active quests' phrases, due or newly met words, then the
        phrases that fit the scene and are not mastered yet."""
        kit = {ch["id"]: ch for ch in GAME_CHUNKS.get(lang, [])}
        out = []
        for q in self._quests(chat_id)["active"]:
            out += [kit[h]["text"] for h in q.get("hint_chunks") or [] if h in kit]
        now = time.time()
        out += [r["term"] for r in self.store.q(
            "SELECT term FROM vocab WHERE kind = 'word' AND lang = ? AND (due <= ? OR created >= ?) ORDER BY due LIMIT 3",
            (lang, now, now - 3 * 86400))]
        out += [ch["text"] for ch in self.chunks(chat_id, n) if not ch["mastered"]]
        seen, uniq = set(), []
        for p in out:
            if p and p.casefold() not in seen:
                seen.add(p.casefold())
                uniq.append(p)
        return uniq[:n]

    # ---------- phrases ----------

    @classmethod
    def _chunk_rx(cls, text):
        """A phrase as a pattern over normalized text: "___" is a slot, filled (up to 4 words) or not."""
        parts = [cls.norm(p) for p in str(text).split("___")]
        segs = []
        for i, p in enumerate(parts):
            if p:
                segs.append(re.escape(p))
            if i < len(parts) - 1:
                segs.append(r"(?:\s*\S+){0,4}?")
        return re.compile(r"(?<!\w)" + r"\s*".join(segs) + r"(?!\w)")

    def _chunk_patterns(self, lang):
        cache = getattr(type(self), "_rx_cache", None)
        if cache is None:
            cache = type(self)._rx_cache = {}
        if lang not in cache:
            cache[lang] = [(ch["id"], self._chunk_rx(ch["text"])) for ch in GAME_CHUNKS.get(lang, [])
                           if self.norm(ch["text"].replace("___", ""))]
        return cache[lang]

    def chunk_uses(self, lang):
        data = self.store.meta_get("learn_chunks") or {}
        row = data.get(lang) if isinstance(data, dict) else None
        return row if isinstance(row, dict) else {}

    def _count_chunks(self, lang, text):
        """Phrases of the kit in a player message: each counts one use (5 = mastered). Returns their ids."""
        t = self.norm(text)
        hit = [cid for cid, rx in self._chunk_patterns(lang) if rx.search(t)]
        if hit:
            with self.store.lock:
                data = self.store.meta_get("learn_chunks") or {}
                row = dict(data.get(lang) or {})
                for cid in hit:
                    row[cid] = int(row.get(cid) or 0) + 1
                data[lang] = row
                self.store.meta_set("learn_chunks", data)
        return hit

    def _scene_text(self, chat_id, n=3):
        """The newest messages of the story (its latest reply and the player's message), for matching phrases."""
        try:
            path = self.store.path(chat_id)
        except Exception:
            return ""
        msgs = [m for m in path if m["role"] in ("user", "assistant") and (m.get("content") or "").strip()][-n:]
        return "\n".join(m["content"] for m in msgs)[-4000:]

    def _last_reply(self, chat_id, before=None):
        try:
            path = self.store.path(chat_id)
        except Exception:
            return ""
        if before is not None:
            ids = [m["id"] for m in path]
            path = path[:ids.index(before)] if before in ids else path
        for m in reversed(path):
            if m["role"] == "assistant" and (m.get("content") or "").strip() and not m.get("ooc"):
                return m["content"]
        return ""

    @staticmethod
    def _tag_hits(text):
        """{tag: how many of its scene words the text has} (GAME_TAGS)."""
        blob = " " + " ".join(set(TXT.words(text))) + " "  # a key matches a whole word, or the start of one of 4+ letters
        return {tag: sum(1 for k in keys if (" " + k + ("" if len(k) >= 4 else " ")) in blob)
                for tag, keys in GAME_TAGS.items()}

    def chunks(self, chat_id, n=6, extra=""):
        """Phrases for this scene and the reader's band, no model call: the active quests' phrases first, then those
        whose tags match the latest messages (and `extra`, e.g. a quest's goal), near the reader's band, not mastered
        yet (rotating daily). Each with "uses" and "mastered"."""
        lang = self._game_lang(chat_id)
        kit = GAME_CHUNKS.get(lang) or []
        if not kit:
            return []
        rb = Reader.order(self.reader(lang)["band"])
        uses = self.chunk_uses(lang)
        active = self._quests(chat_id)["active"] if chat_id and self.store.chat(chat_id) else []
        hints = {h for q in active for h in q.get("hint_chunks") or []}
        tag_hits = self._tag_hits(self._scene_text(chat_id) + " " + " ".join(q.get("goal", "") for q in active) + " "
                                  + str(extra or ""))
        day = self._today()
        scored = []
        for ch in kit:
            bi = Reader.order(ch["band"])
            if bi > rb + 1 and ch["id"] not in hints:
                continue
            s = 10.0 if ch["id"] in hints else 0.0
            s += 1.5 * min(3, sum(tag_hits.get(t, 0) for t in ch["tags"]))
            s += 2.0 if bi == rb else 1.0 if bi < rb else 0.5
            if int(uses.get(ch["id"]) or 0) >= self.MASTERED:
                s -= 2.5
            s += int(hashlib.md5((day + ch["id"]).encode()).hexdigest()[:4], 16) / 65535 * 0.9
            scored.append((s, ch))
        scored.sort(key=lambda x: -x[0])
        return [self._chunk_out(ch, uses) for _, ch in scored[:max(0, int(n))]]

    def _chunk_out(self, ch, uses):
        u = int(uses.get(ch["id"]) or 0)
        return {**ch, "tags": list(ch["tags"]), "uses": u, "mastered": u >= self.MASTERED}

    # ---------- the reader's own words ----------

    @classmethod
    def _lexicon(cls, lang):
        cache = getattr(cls, "_lex_cache", None)
        if cache is None:
            cache = cls._lex_cache = {}
        if lang not in cache:
            mine = {w for ch in GAME_CHUNKS.get(lang, []) for w in TXT.words(ch["text"].replace("___", " "))}
            others = {w for code, rows in GAME_CHUNKS.items() if code != lang
                      for ch in rows for w in TXT.words(ch["text"].replace("___", " "))}
            cache[lang] = ((mine - others) | TXT.STOP.get(lang, set())) - cls.INTERNATIONAL
        return cache[lang]

    @staticmethod
    def _without(text, inserted=()):
        """The message without the text the reader inserted from suggestions or phrase chips."""
        t = str(text or "")
        for s in inserted or ():
            s = str(s or "").strip()
            if not s:
                continue
            for cand in (s, s.strip("\"'“”„«»"), re.sub(r"\s*\([^()]*\)\s*$", "", s).strip("\"'“”„«» ")):
                i = t.find(cand) if cand else -1
                if i >= 0:
                    t = t[:i] + " " + t[i + len(cand):]
                    break
        return t

    @classmethod
    def lang_sentences(cls, text, lang, inserted=()):
        """The sentences in `lang` of a text, as the reader wrote them: inserted text and translations in parentheses
        out, quoted lines in `lang` as sentences of their own, quoted lines in another language left out."""
        t = re.sub(r"\([^()]*\)", " ", cls._without(text, inserted))
        segs = [s for m in TXT.QUOTE.finditer(t) if TXT.lang_of(m.group(1)) == lang for s in TXT.sentences(m.group(1))]
        segs += [s for s in TXT.sentences(TXT.QUOTE.sub(" ", t)) if TXT.lang_of(s) == lang]
        out = []
        for s in segs:
            s = re.sub(r"\s+", " ", s).strip(" *_~-–—\"'“”„«»")
            if len(TXT.words(s)) >= 2 and s not in out:
                out.append(s)
        return out

    @classmethod
    def own_words(cls, text, lang, inserted=(), names=()):
        """How many words of `lang` the reader typed themselves in a message: text they inserted from suggestions or
        phrase chips does not count, translations in parentheses do not count, the story's names (`names`, lowercase
        words as Reader.names gives them) do not count, Indonesian never counts. A sentence
        in `lang` counts its words; elsewhere only words of `lang` count: the phrase kit's, and any the frequency lists
        clearly put in `lang` ("Aku bilang danke", "Aku pesan Kaffee")."""
        t = re.sub(r"\([^()]*\)", " ", cls._without(text, inserted))
        lex = cls._lexicon(lang)
        other = set().union(*(v for k, v in TXT.STOP.items() if k != lang))
        segs = [m.group(1) for m in TXT.QUOTE.finditer(t)]
        segs += TXT.sentences(TXT.QUOTE.sub(" ", t))
        n = 0
        for seg in segs:
            is_lang = TXT.lang_of(seg) == lang
            for w in TXT.words(seg):
                if w.isdigit() or w in cls.INTERNATIONAL or w in names:
                    continue
                if is_lang:
                    n += w not in other or w in lex
                elif w not in other and (w in lex or Freq.word_lang(w) == lang):
                    n += 1
        return n

    # ---------- after a player message ----------

    def _game_player(self, chat_id, uid):
        """Engine hook part for game mode (no model call, in the turn's thread): XP for the reader's own words, phrase
        uses, the day played, the quest turn counter; quests are judged and offered in a thread after the reply."""
        c = self.prompt.ctx(chat_id)
        if not Reader.game_on(c):
            return False
        lang = Lang.code(c["cards"])
        m = self.store.msg(uid)
        if not lang or not m or m["role"] != "user" or m["chat_id"] != chat_id:
            return False
        typed = self._typed(m)
        inserted, names = (m.get("meta") or {}).get("inserted") or [], Reader.names(c["cards"])
        self._builder_settle_due(chat_id)  # a half still waiting after FIX_WAIT (its timer lost to a restart): given now
        n = self.own_words(typed, lang, inserted, names)
        if n:
            self._gain(chat_id, lang, min(self.WORD_XP_MAX, self.WORD_XP * n), "own words")
            if n >= 3:
                self._badge(chat_id, "first_sentence")
        en = Reader.en_on(c)
        if en:  # the English track: English words of the same message count for English too
            ne = self.own_words(typed, "en", inserted, names)
            if ne:
                self._gain(chat_id, "en", min(self.WORD_XP_MAX, self.WORD_XP * ne), "own words")
            self._builder_judge(chat_id, uid, typed, inserted)
        self._count_chunks(lang, typed)
        self._played_today(chat_id)
        self._chip_judge(chat_id, uid, typed, inserted, lang)
        with self.store.lock:
            q = self._quests(chat_id)
            q["turns"] += 1
            q["turns_en"] += 1 if en else 0
            self._save_quests(chat_id, q)
        if self._model_active(q) or self._offer_due(q) or (en and self._offer_en_due(q)):
            threading.Thread(target=self._game_quietly, args=(chat_id, uid), daemon=True).start()
        return True

    @staticmethod
    def _model_active(q):
        """The active quests the model made and judges (not the English builder quests, not the comprehension quests
        judged here)."""
        return [x for x in q["active"] if x.get("kind") not in ("builder", "pick")]

    @staticmethod
    def _story_active(q):
        """The active quests of the story's language (a model quest or a comprehension quest)."""
        return [x for x in q["active"] if x.get("kind") != "builder"]

    def _offer_due(self, q):
        return not self._story_active(q) and len(q["active"]) < self.MAX_QUESTS and q["turns"] >= self.QUEST_TURNS \
            and time.time() >= float(q.get("next_at") or 0)

    def _offer_en_due(self, q):
        return not any(x.get("lang") == "en" for x in q["active"]) and len(q["active"]) < self.MAX_QUESTS \
            and q["turns_en"] >= self.QUEST_TURNS

    def _chip_fixed(self, ch):
        """The fixed parts of a phrase of the kit, normalised ("Ich hätte gern ___." -> ["ich hätte gern"])."""
        return [self.norm(x).strip(" .,!?;:") for x in ch["text"].split("___") if self.norm(x).strip(" .,!?;:")]

    def _chip_used(self, typed, inserted, ch):
        """The message uses this phrase as a chip: an inserted part is one of its fixed parts and is in the message."""
        low = self.norm(typed)
        fixed = self._chip_fixed(ch)
        for ins in inserted or ():
            n = self.norm(str(ins or "")).strip(" .,!?;:")
            if n and n in low and (n in fixed or n == " ".join(fixed)):
                return True
        return False

    def _chip_judge(self, chat_id, uid, typed, inserted, lang):
        """An "Answer with a phrase" quest (A0/A1) is done when the message uses one of its phrases as a chip: judged
        here, no model call. The quests done."""
        if not inserted:
            return []
        kit = {ch["id"]: ch for ch in GAME_CHUNKS.get(lang, [])}
        done = []
        for quest in [x for x in self._quests(chat_id)["active"] if x.get("form") == "phrase"]:
            ch = next((kit[h] for h in quest.get("hint_chunks") or [] if h in kit
                       and self._chip_used(typed, inserted, kit[h])), None)
            if ch and self._quest_done(chat_id, quest["id"], f"You used {ch['text']} in the scene!", uid):
                done.append(quest["id"])
        return done

    def _game_quietly(self, chat_id, uid, delay=0.3):
        """Quests after the reply, in the background slot like corrections: a new turn cancels it (it runs again
        after that turn), loading a database waits for it."""
        e = self.engine
        end = time.time() + self.WAIT_LIMIT
        time.sleep(delay)
        while not self.dead and not e.dead and time.time() < end:
            if e.busy or e.importing or not e.try_bg():
                time.sleep(0.5)
                continue
            stop = AnyEvent(e.bg_cancel, self.halt)
            try:
                self.game_after(chat_id, uid, stop=stop)
                if not stop.is_set():
                    return
            except Exception:
                if not stop.is_set():
                    return  # failed softly: the next player message tries again
            finally:
                e.end_bg()
            time.sleep(0.5)

    def game_after(self, chat_id, uid, stop=None):
        """After the reply to a player message: offer an English builder quest when one is due (English track, no
        model call), judge the active quests (one request), then offer a new quest when none is active and enough turns
        passed. {"judged": result or None, "offered": quest or None} (+ "offered_en" when a builder quest was due)."""
        stop = stop or self.halt
        out = {"judged": None, "offered": None}
        if not self.store.chat(chat_id):
            return out
        if self._offer_en_due(self._quests(chat_id)) and Reader.en_on(self.prompt.ctx(chat_id)):
            out["offered_en"] = self.builder_new(chat_id, auto=True)  # no model call: at once
        if self._model_active(self._quests(chat_id)) and uid not in self._judged:
            with LLM_CLIENT.lane(LLM.ASKED):
                out["judged"] = self.quest_judge(chat_id, uid, stop=stop)
            if stop.is_set():
                return out
            self._judged.add(uid)
        q = self._quests(chat_id)
        if self._offer_due(q) and not self.engine.busy and not stop.is_set():
            out["offered"] = self.quest_new(chat_id, stop=stop, auto=True)
        return out

    def _played_today(self, chat_id):
        day = self._today()
        with self.store.lock:
            stats = self.store.meta_get("learn_stats") or {}
            days = list(stats.get("days") or [])
            if day in days:
                return
            stats["days"] = (days + [day])[-60:]
            self.store.meta_set("learn_stats", stats)
        if len(stats["days"]) >= 7:
            self._badge(chat_id, "days_7")

    # ---------- quests ----------

    def _quests(self, chat_id):
        q = ((self.store.chat(chat_id) or {}).get("settings") or {}).get("quests") or {}
        return {"active": [x for x in q.get("active") or [] if isinstance(x, dict)],
                "done": [x for x in q.get("done") or [] if isinstance(x, dict)],
                "recent": [x for x in q.get("recent") or [] if isinstance(x, dict)],
                "next_at": q.get("next_at"), "turns": int(q.get("turns") or 0),
                "turns_en": int(q.get("turns_en") or 0),
                "recent_en": [str(x) for x in q.get("recent_en") or []][-self.PATTERN_RECENT:]}

    def _save_quests(self, chat_id, q):
        self.store.chat_settings(chat_id, quests={"active": q["active"][-self.MAX_QUESTS:], "done": q["done"][-30:],
                                                  "recent": (q.get("recent") or [])[-self.RECENT:],
                                                  "next_at": q.get("next_at"), "turns": int(q.get("turns") or 0),
                                                  "turns_en": int(q.get("turns_en") or 0),
                                                  "recent_en": list(q.get("recent_en") or [])[-self.PATTERN_RECENT:]})

    def quests(self, chat_id):
        """{"active": [quest], "done": [quest, newest first, up to 10], "recent": [skipped or bad: {"title", "goal",
        "kind", "at"}], "next_at", "turns", "turns_en", "recent_en": [pattern ids]}. A quest has "lang" and "kind"
        ("story": the model's, judged by the model; "builder": an English sentence pattern, judged without it)."""
        q = self._quests(chat_id)
        return {**q, "active": [self.public_quest(x) for x in q["active"]], "done": list(reversed(q["done"]))[:10]}

    @staticmethod
    def _clean(text, n):
        return re.sub(r"\s+", " ", str(text or "")).strip()[:n]

    @classmethod
    def _quest_words(cls, text):
        """The words that make a quest what it is (stopwords and language names aside), for spotting repeats."""
        return {w for w in TXT.words(text) if len(w) > 1 and w not in TXT.ALL_STOP and w not in cls.GENERIC}

    @classmethod
    def _similar(cls, a, b):
        wa, wb = cls._quest_words(a), cls._quest_words(b)
        return bool(wa and wb) and len(wa & wb) / len(wa | wb) >= cls.SIMILAR

    @classmethod
    def _scene_fit(cls, goal, scene, names=()):
        """The goal is about this scene: one of its words (3+ letters, not a stopword) is in the scene, or the story
        character it names is there. True when there is no scene yet or the goal has no such word to look for."""
        if not str(scene or "").strip():
            return True

        def stem(w):  # "orders" and "order", "coffees" and "coffee"
            return w[:5] if len(w) > 5 else w
        seen = {stem(w) for w in TXT.words(scene)}
        names = set(names or ())
        named = [w for w in TXT.words(goal) if w in names]
        if named:
            return any(stem(w) in seen for w in named)
        words = [w for w in TXT.words(goal) if len(w) >= 3 and w not in TXT.ALL_STOP and w not in cls.GENERIC]
        return not words or any(stem(w) in seen for w in words)

    @staticmethod
    def _quest_cands(got):
        """The quests in the model's answer: {"quests": [...]} or one quest object."""
        if not isinstance(got, dict):
            return []
        if isinstance(got.get("quests"), list):
            return [x for x in got["quests"] if isinstance(x, dict)][:5]
        return [got] if got.get("title") or got.get("goal") else []

    # the quest pick's gates, per candidate (no model call): not a repeat of a recent quest, about this scene
    QUEST_GATES = (Gate("quest_similar", "quest", lambda it, ctx: any(ctx["similar"](it["text"], s) for s in ctx["seen"])),
                   Gate("quest_off_scene", "quest", lambda it, ctx: not ctx["fit"](it["goal"], ctx["scene"], ctx["names"])))

    def _quest_pick(self, chat_id, lang, band, cands, scene, names, counts=None):
        """The best of the model's quests that passes the checks (no model call): a title and a goal, not a repeat of
        an active, recent, skipped or bad quest, about this scene (QUEST_GATES); its phrases are real ones up to the
        reader's band (more of them is better). Each rejection is counted (into `counts`, {gate: n}, when given: the
        gate pipeline counts them). The quest's fields, or None."""
        kit = {ch["id"]: ch for ch in GAME_CHUNKS.get(lang, [])}
        rb = Reader.order(band)
        q = self._quests(chat_id)
        seen = [f"{x.get('title', '')} {x.get('goal', '')}" for x in q["active"] + q["done"][-self.RECENT:]
                + q["recent"][-self.RECENT:] if x.get("kind") not in ("builder", "pick")]
        gctx = {"seen": seen, "scene": scene, "names": names, "similar": self._similar, "fit": self._scene_fit}
        best, best_score = None, None
        for cand in cands:
            title, goal = self._clean(cand.get("title"), 60), self._clean(cand.get("goal"), 300)
            if not title or not goal:
                continue
            stopped = next((g for g in self.QUEST_GATES if g({"text": f"{title} {goal}", "goal": goal}, gctx)), None)
            if stopped:
                if counts is None:
                    self._gate(stopped.name)
                else:
                    counts[stopped.name] = int(counts.get(stopped.name) or 0) + 1
                continue
            raw = cand.get("hint_chunks") if isinstance(cand.get("hint_chunks"), list) else []
            hints = [h for h in dict.fromkeys(str(x).strip() for x in raw)
                     if h in kit and Reader.order(kit[h]["band"]) <= rb][:3]
            if best_score is None or len(hints) > best_score:
                best_score = len(hints)
                best = {"title": title, "goal": goal, "hint_chunks": hints,
                        "check": self._clean(cand.get("check"), 300) or goal, "reward": self._clean(cand.get("reward"), 300)}
            seen.append(f"{title} {goal}")  # two alike in one answer: the first stays
        if best and not best["hint_chunks"] and band in ("A0", "A1"):  # a beginner gets phrases that fit the goal
            want = {t for t, n in self._tag_hits(best["goal"]).items() if n}
            best["hint_chunks"] = [ch["id"] for ch in self.chunks(chat_id, 12, extra=best["goal"])
                                   if want & set(ch["tags"]) and Reader.order(ch["band"]) <= rb][:2]
        return best

    def _quest_template(self, chat_id, lang, band):
        """A safe quest when the model gave none that passes: say a phrase of the kit that fits the scene."""
        rb = Reader.order(band)
        q = self._quests(chat_id)
        used = " ".join(x.get("goal", "") for x in q["active"] + q["recent"][-self.RECENT:] + q["done"][-self.RECENT:])
        label = Lang.LABEL.get(lang, lang)
        for ch in self.chunks(chat_id, 12):
            if Reader.order(ch["band"]) > rb or f'"{ch["text"]}"' in used:
                continue
            return {"title": "Use a phrase", "goal": f'Say "{ch["text"]}" to someone in this scene.',
                    "hint_chunks": [ch["id"]], "check": f"The player uses this phrase or something close to it in {label}.",
                    "reward": "They react warmly and the scene goes on.", "template": True}
        return None

    def quest_new(self, chat_id, stop=None, auto=False, lang=None):
        """A small quest for the current scene at the reader's band: the model offers three (one request, JSON), the
        best that passes the checks is taken, else a quest made from a phrase of the kit. auto: offered by the story
        after a reply (background lane; nothing when one is active by then). lang "en" in a story in another language:
        an English builder quest (builder_new). Returns the quest, or None when it was cancelled (or no phrase fits
        either)."""
        stop = stop or self.halt
        chat = self.store.chat(chat_id)
        if not chat or chat["kind"] not in ("rp", "group"):
            raise self.Error("Quests happen in a story chat.")
        c = self.prompt.ctx(chat_id)
        story = Lang.code(c["cards"])
        if lang and self._lang_code(lang) != story:
            if self._lang_code(lang) == "en":
                return self.builder_new(chat_id, auto=auto)
            raise self.Error(f"This story's quests are in {Lang.LABEL.get(story, story or 'no language')}.")
        lang = story
        if not lang:
            raise self.Error("This story has no language to learn (Style: target language).")
        q = self._quests(chat_id)
        if len(q["active"]) >= self.MAX_QUESTS or (auto and self._story_active(q)):
            if auto:
                return None
            raise self.Error("Two quests are running already. Finish or skip one first.")
        # the planner: the form (comprehension at A0/A1 when the story has a line to ask about), the items it builds on
        band = self.reader(lang)["band"]
        plan = self._plan_german(chat_id, lang, band)
        quest = self._pick_quest(chat_id, lang, plan, chat.get("head_id")) if plan["form"] in ("pick", "listen") \
            else None
        if not quest:
            focus, reason = self._plan_focus(chat_id, lang, band)
            fields = self._quest_make(chat_id, c, lang, stop, LLM.BACKGROUND if auto else LLM.ASKED, focus=focus)
            if not fields:
                return None
            quest = {"id": "q" + secrets.token_hex(4), "lang": lang, "kind": "story",
                     "form": "write" if self.free_writing(lang, band) else "phrase", **fields,
                     "xp": self.QUEST_XP, "created": round(time.time(), 1), "turn": chat.get("head_id"), "done_at": None}
            quest["reason"] = self._quest_reason(quest, reason)
        with self.store.lock:  # read again: a quest may have started meanwhile
            q = self._quests(chat_id)
            if len(q["active"]) >= self.MAX_QUESTS or (auto and self._story_active(q)):
                return None
            q["active"].append(quest)
            q["turns"], q["next_at"] = 0, None
            self._save_quests(chat_id, q)
        quest = self.public_quest(quest)
        self._event(chat_id, {"type": "quest_new", "quest": quest})
        return quest

    def _quest_make(self, chat_id, c, lang, stop, lane, info=None, focus=""):
        """A quest's fields for the current scene at the reader's band, not stored: the model offers three (one
        request in `lane`), the best that passes the checks is taken, else a quest made from a phrase of the kit
        (gate quest_template). None when cancelled or when no phrase fits either. info (a dict) gets "candidates" (how
        many the model gave), "picked" (one of them passed) and "template". focus: the planner's line (what to build
        the quests around), or ""."""
        q = self._quests(chat_id)
        label = Lang.LABEL.get(lang, lang)
        rd = self.reader(lang)
        kit = self.chunks(chat_id, 12)
        scene = self._last_reply(chat_id)[-1500:]
        recent = [x.get("title") for x in q["active"] + q["done"][-self.RECENT:] + q["recent"][-self.RECENT:]
                  if x.get("title") and x.get("kind") not in ("builder", "pick")]
        avoid = ("Not one of these (the player had them lately): " + "; ".join(dict.fromkeys(recent)) + "\n") \
            if recent else ""
        pv = BANDIT.pick("quest")  # the prompt's version (PromptBandit): v1 GAME_QUEST, v2 GAME_QUEST_V2
        prompt = (GAME_QUEST_V2 if pv == "v2" else GAME_QUEST).format(
            lang=label, band=rd["band"], size=self.QUEST_SIZE.get(rd["band"], "a few sentences"),
            scene=scene or "(the story is just starting)", avoid=avoid,
            focus=(focus.strip() + "\n") if focus and focus.strip() else "",
            kit="\n".join(f"{ch['id']}: {ch['text']} = {ch['en']}" for ch in kit) or "-")
        info = info if isinstance(info, dict) else {}

        def make(_why, _attempt):
            with LLM_CLIENT.lane(lane):
                got = self._ask_json(c, prompt, 1400, stop, temperature=0.7)
            if self.dead or stop.is_set():
                raise GateStop()
            return got

        def pick(got, _ctx):  # the gate: the best candidate that passes QUEST_GATES, their rejections counted
            cands, counts = self._quest_cands(got), {}
            fields = self._quest_pick(chat_id, lang, rd["band"], cands, scene, Reader.names(c["cards"]), counts)
            info.update(candidates=len(cands), picked=bool(fields), template=False)
            return GateHit(fail=not fields, n=0, out=fields, counts=counts)

        def template(_ctx):
            fields = self._quest_template(chat_id, lang, rd["band"])
            if fields:
                info["template"] = True
            return fields
        fields, _ = GATES.run("quest", make, [Gate("quest_pick", "quest", pick, counted=False)], fallback=template,
                              fallback_gate="quest_template", store=self.store, tpl="GAME_QUEST",
                              trace={"chat_id": chat_id}, version=pv)
        return fields

    def _pattern_pick(self, recent=()):
        """A sentence pattern for a builder quest at the reader's English band (the lowest band's below it), one band
        above as a stretch 30% of the time, not one of the last five. The planner (_plan_pattern) picks inside the
        band: weak or due patterns 70% of the time, else ones not tried yet."""
        pats = GAME_PATTERNS.get("en") or []
        if not pats:
            return None
        bands = sorted({p["band"] for p in pats}, key=Reader.order)
        rb = Reader.order(self.reader("en")["band"])
        base = max([b for b in bands if Reader.order(b) <= rb], key=Reader.order, default=bands[0])
        up = [b for b in bands if Reader.order(b) > Reader.order(base)]
        return self._plan_pattern(pats, base, up, recent)

    def builder_new(self, chat_id, auto=False):
        """An English builder quest (the English track; no model call): write one English sentence with a pattern of
        GAME_PATTERNS at the reader's English band. auto: offered after a reply (None when an English quest is active,
        two quests are, or the track is off). Returns the quest."""
        chat = self.store.chat(chat_id)
        if not chat or chat["kind"] not in ("rp", "group"):
            raise self.Error("Quests happen in a story chat.")
        if not Reader.en_on(self.prompt.ctx(chat_id)):
            if auto:
                return None
            raise self.Error("The English track is off. Switch it on in Play first.")
        with self.store.lock:
            q = self._quests(chat_id)
            if any(x.get("lang") == "en" for x in q["active"]):
                if auto:
                    return None
                raise self.Error("An English quest is running already. Finish or skip it first.")
            if len(q["active"]) >= self.MAX_QUESTS:
                if auto:
                    return None
                raise self.Error("Two quests are running already. Finish or skip one first.")
            tl = self._plan_tl()
            tl.chat, tl.last = chat_id, None
            try:
                pat = self._pattern_pick(q["recent_en"])
            finally:
                tl.chat = None
            if not pat:
                return None
            quest = {"id": "q" + secrets.token_hex(4), "lang": "en", "kind": "builder", "pattern": pat["id"],
                     "band": pat["band"], "title": pat["title"], "goal": pat["goal"], "example": pat["example"],
                     "hint_chunks": [], "check": pat["goal"], "reward": "", "xp": self.QUEST_XP,
                     "created": round(time.time(), 1), "turn": chat.get("head_id"), "done_at": None,
                     "form": "speak" if "speak_en" in self.goals() else "write", "reason": self._pattern_reason(pat)}
            q["active"].append(quest)
            q["turns_en"] = 0
            q["recent_en"] = (q["recent_en"] + [pat["id"]])[-self.PATTERN_RECENT:]
            self._save_quests(chat_id, q)
        self._event(chat_id, {"type": "quest_new", "quest": quest})
        return quest

    @classmethod
    def _builder_units(cls, text, inserted=()):
        """The English sentences of a message as the reader wrote them (lang_sentences), a roleplay action between
        asterisks apart from the words around it ("*sighs* Walking to the door, I ...")."""
        out = []
        for s in cls.lang_sentences(text, "en", inserted):
            for part in re.split(r"\*+", s):
                part = part.strip(" _~-–—\"'“”„«»")
                if part and part not in out:
                    out.append(part)
        return out

    @staticmethod
    def _story_sents(text):
        """The sentences of a story reply, and those of its quoted lines on their own."""
        t = str(text or "")
        return TXT.sentences(t) + [s for m in TXT.QUOTE.finditer(t) for s in TXT.sentences(m.group(1))]

    @staticmethod
    def _in_order(words, other):
        """How many of `words` are in `other`, in order (the longest common subsequence)."""
        prev = [0] * (len(other) + 1)
        for a in words:
            cur = [0]
            for j, b in enumerate(other):
                cur.append(prev[j] + 1 if a == b else max(prev[j + 1], cur[j]))
            prev = cur
        return prev[-1]

    # The builder judge's gates check the reader's own sentence, not a model output (kind "player"); they are counted
    # like the model's. A sentence with the pattern is stopped by the first that fires; the typo gate only notes a fix.
    BUILDER_GATES = (Gate("builder_short", "player", lambda u, ctx: len(u["words"]) < ctx["min"]),
                     Gate("builder_copy", "player", lambda u, ctx: ctx["copy"](u)))
    BUILDER_TYPO = Gate("builder_typo_fixed", "player", lambda res, ctx: bool(res.get("hit") and res.get("fixed")))

    @classmethod
    def builder_match(cls, text, pat, story=(), inserted=()):
        """The English builder judge for one pattern (no model): the first English sentence of a player message that
        has the pattern once keyword typos are fixed (en_fix_keywords) and that the reader built: at least
        BUILDER_WORDS words, not the quest's example or a near copy of it (word Jaccard BUILDER_COPY or more), not a
        line of the story (BUILDER_STORY of its words, in order, in one sentence of `story`: the last replies' texts).
        {"hit": the sentence as written or None, "gates": the gates that stopped a sentence with the pattern
        ("builder_short", "builder_copy"), "fixed": the hit needed a typo fix}."""
        ex = set(Freq.tokens(en_fix_keywords(pat.get("example") or "")))
        lines = [Freq.tokens(s) for r in story or () for s in cls._story_sents(r)]

        def copied(u):
            words, ws = u["words"], u["set"]
            return bool((ex and len(ws & ex) / len(ws | ex) >= cls.BUILDER_COPY) or
                        any(cls._in_order(words, line) >= cls.BUILDER_STORY * len(words) for line in lines))
        gctx = {"min": cls.BUILDER_WORDS, "copy": copied}
        gates = []
        for s in cls._builder_units(text, inserted):
            fixed = en_fix_keywords(s)
            if not re.search(pat["re"], fixed, re.I):
                continue
            words = Freq.tokens(fixed)
            stopped = next((g for g in cls.BUILDER_GATES if g({"words": words, "set": set(words)}, gctx)), None)
            if stopped:
                gates.append(stopped.name)
                continue
            return {"hit": s, "gates": gates, "fixed": not re.search(pat["re"], s, re.I)}
        return {"hit": None, "gates": gates, "fixed": False}

    def _builder_story(self, chat_id, before):
        """The texts of the last BUILDER_REPLIES story replies before message `before` (the builder judge's copy
        check)."""
        try:
            path = self.store.path(chat_id)
        except Exception:
            return []
        ids = [m["id"] for m in path]
        path = path[:ids.index(before)] if before in ids else path
        return [m["content"] for m in path if m["role"] == "assistant" and (m.get("content") or "").strip()
                and not m.get("ooc")][-self.BUILDER_REPLIES:]

    def _builder_judge(self, chat_id, uid, typed, inserted=()):
        """The English builder quests a player message completes (no model call): one of its English sentences, as
        the reader wrote it, has the quest's pattern (builder_match, against the last story replies; its gates are
        counted). A quest done gives half its XP at once; the other half waits for the message's correction (A3:
        builder_settle) when one will look at the sentence, else it comes at once too. The quests done."""
        active = [x for x in self._quests(chat_id)["active"] if x.get("kind") == "builder"]
        if not active:
            return []
        pats = {p["id"]: p for p in GAME_PATTERNS.get("en") or []}
        story = self._builder_story(chat_id, uid)
        done, wait = [], False
        for quest in active:
            pat = pats.get(quest.get("pattern"))
            if not pat:
                continue
            res = self.builder_match(typed, pat, story=story, inserted=inserted)
            for g in res["gates"]:
                self._gate(g)
            hit = res["hit"]
            if not hit:
                if res["gates"]:  # the pattern was there, but every sentence with it was stopped
                    GATES.tally("player", "failed", self.store)
                continue
            if self.BUILDER_TYPO(res, {}):
                self._gate(self.BUILDER_TYPO.name)
            GATES.tally("player", "retries" if res["gates"] else "first_try", self.store)
            xp = float(quest.get("xp") or self.QUEST_XP)
            coming = self._fix_coming(chat_id, typed, hit)
            why = f'{quest["title"]}: you built it! "{self._clean(hit, 160)}"'
            pending = {"pending_fix": {"uid": uid, "sentence": hit, "xp": round(xp / 2, 3),
                                       "at": int(time.time())}} if coming else None
            if self._quest_done(chat_id, quest["id"], why, uid, xp=xp / 2 if coming else xp, extra=pending):
                done.append(quest["id"])
                wait = wait or coming
        if wait:
            self._fix_check(chat_id, uid)  # the correction may have come first
            t = threading.Timer(self.FIX_WAIT, self._fix_timeout, args=(chat_id, uid))
            t.daemon = True
            t.start()
        return done

    def _fix_coming(self, chat_id, typed, sentence):
        """A correction will look at this English sentence of a player message: corrections are on in the chat
        (learn_correct) and the text they check (foreign_part) holds the sentence."""
        if not ((self.store.chat(chat_id) or {}).get("settings") or {}).get("learn_correct", True):
            return False
        try:
            lang, original, langs = self.foreign_part(typed)
        except Exception:
            return False
        return bool(lang) and "en" in langs and self.norm(sentence) in self.norm(original)

    def _fix_check(self, chat_id, uid):
        """Builder quests waiting on message `uid` settled now when its correction is there already (or failed)."""
        meta = (self.store.msg(uid) or {}).get("meta") or {}
        if isinstance(meta.get("correction"), dict):
            self.builder_settle(chat_id, uid, meta["correction"])
        elif meta.get("correction_error"):
            self.builder_settle(chat_id, uid, None)

    def _fix_timeout(self, chat_id, uid):
        if self.dead:
            return
        try:
            self._fix_check(chat_id, uid)
            self.builder_settle(chat_id, uid, None)  # no correction in FIX_WAIT seconds: the other half anyway
        except Exception:
            pass  # the next player message settles it (_builder_settle_due)

    def _builder_settle_due(self, chat_id):
        """Builder quests still waiting for a correction after FIX_WAIT seconds (their timer was lost) settled now."""
        try:
            now = time.time()
            uids = {x["pending_fix"].get("uid") for x in self._quests(chat_id)["done"]
                    if isinstance(x.get("pending_fix"), dict)
                    and now - float(x["pending_fix"].get("at") or 0) >= self.FIX_WAIT}
            for uid in uids:
                self._fix_check(chat_id, uid)
                self.builder_settle(chat_id, uid, None)
        except Exception:
            pass  # bookkeeping never stops a turn

    @classmethod
    def _counterpart(cls, sentence, text):
        """The sentence of `text` closest to `sentence` (most of its words, in order): a sentence's form in the
        corrected message. "" when no sentence shares a word."""
        words = Freq.tokens(sentence)
        best, score = "", 0.0
        for s in cls._story_sents(text):
            for part in re.split(r"\*+", s):
                part = part.strip(" _~-–—\"'“”„«»")
                w = Freq.tokens(part)
                if w and words:
                    sc = cls._in_order(words, w) / max(len(words), len(w))
                    if sc > score:
                        best, score = part, sc
        return best

    @classmethod
    def builder_verdict(cls, pat, sentence, correction):
        """(right, the right form) of a builder quest's sentence from its message's correction (no model): right when
        the correction says ok, or the sentence's corrected or natural form still has the pattern; else the corrected
        form. No correction (None): right, unchecked."""
        if not isinstance(correction, dict) or correction.get("ok"):
            return True, ""
        forms = [cls._counterpart(sentence, correction.get(k) or "") for k in ("corrected", "natural")]
        if pat and any(f and re.search(pat["re"], en_fix_keywords(f), re.I) for f in forms):
            return True, ""
        return False, forms[0] or cls._clean(correction.get("corrected"), 200)

    def builder_settle(self, chat_id, uid, correction=None):
        """The builder quests message `uid` did, once its correction is known (correction: its meta "correction"), or
        once none will come (None): right → the other half of the XP, and a ✓ on "why" when the correction checked it;
        almost right → no more XP, and "fix" is the right form ('Almost! The right form: "..."'). Each sends quest_fix
        {qid, right, fix, checked, quest}. Settles each quest once (the correction and the judge come in either
        order). Returns the quests settled."""
        pats = {p["id"]: p for p in GAME_PATTERNS.get("en") or []}
        out = []
        with self.store.lock:
            q = self._quests(chat_id)
            for i, x in enumerate(q["done"]):
                pf = x.get("pending_fix")
                if not isinstance(pf, dict) or pf.get("uid") != uid:
                    continue
                right, form = self.builder_verdict(pats.get(x.get("pattern")), str(pf.get("sentence") or ""),
                                                   correction)
                checked = isinstance(correction, dict)
                x = {k: v for k, v in x.items() if k != "pending_fix"}
                if right and checked:
                    x["why"] = (str(x.get("why") or "") + " ✓").strip()
                if not right:
                    x["fix"] = f'Almost! The right form: "{self._clean(form, 200)}"'
                q["done"][i] = x
                out.append((x, right, checked, float(pf.get("xp") or 0)))
            if out:
                self._save_quests(chat_id, q)
        for x, right, checked, half in out:
            if right and half > 0:
                self._gain(chat_id, x.get("lang") or "en", half, "quest")
            self._event(chat_id, {"type": "quest_fix", "qid": x["id"], "right": right, "fix": x.get("fix", ""),
                                  "checked": checked, "quest": x})
        return [x for x, *_ in out]

    # ---------- "I did use it": the reader claims a builder quest the patterns missed (one model call) ----------

    def _own_english(self, chat_id, n=3):
        """[(message id, its English sentences as the reader wrote them)] of the reader's last n messages."""
        try:
            path = self.store.path(chat_id)
        except Exception:
            return []
        out = []
        for m in [m for m in path if m["role"] == "user"][-n:]:
            sents = self.lang_sentences(self._typed(m), "en", (m.get("meta") or {}).get("inserted") or [])
            if sents:
                out.append((m["id"], sents))
        return out

    def quest_claim(self, chat_id, qid, stop=None):
        """"I did use it" on an active builder quest: one model call (run it in the reader's lane) reads the English
        sentences of the reader's last 3 messages (own words) and says whether one uses the structure; its quote must
        be in them (_quote_ok). Used: the quest is done with its full XP (gate builder_claim_ok) and the sentence goes
        to meta learn_pattern_misses (the last MISSES_KEEP: {"pattern", "sentence", "at"}) to improve the patterns.
        Not used: a friendly line with the example (gate builder_claim_no). At most CLAIM_DAY claims a day.
        {"used", "line", "quote", "quests"}, or None when cancelled."""
        stop = stop or self.halt
        quest = next((x for x in self._quests(chat_id)["active"] if x.get("id") == qid), None)
        if not quest:
            raise self.Error("That quest is no longer there.")
        if quest.get("kind") != "builder":
            raise self.Error("Only English sentence quests can be checked like this.")
        day = self._today()
        claims = self.store.meta_get("learn_claims") or {}
        if not isinstance(claims, dict) or claims.get("day") != day:
            claims = {"day": day, "n": 0}
        if int(claims.get("n") or 0) >= self.CLAIM_DAY:
            raise self.Error(f"You can ask {self.CLAIM_DAY} times a day. Try again tomorrow!")
        example = quest.get("example") or ""
        msgs = self._own_english(chat_id)
        sents = [s for _, ss in msgs for s in ss]
        claimed = lambda ok: SIGNALS.add_many("claim", self._quest_items(quest), int(ok), chat_id, "en")  # noqa: E731
        if not sents:
            claimed(False)
            return {"used": False, "quote": "", "quests": self.quests(chat_id),
                    "line": f'No English sentence of yours yet. Try one like this: "{example}"'}
        prompt = GAME_CLAIM.format(title=quest.get("title", ""), goal=quest.get("goal", ""), example=example,
                                   sentences="\n".join(f"- {s}" for s in sents[-12:]))
        def make(_why, _attempt):
            with LLM_CLIENT.lane(LLM.ASKED):  # the reader waits for it
                got = self._ask_json(self._ctx(chat_id), prompt, 200, stop, temperature=0.1)
            if self.dead or stop.is_set():
                raise GateStop()
            with self.store.lock:
                claims = self.store.meta_get("learn_claims") or {}
                if not isinstance(claims, dict) or claims.get("day") != day:
                    claims = {"day": day, "n": 0}
                claims["n"] = int(claims.get("n") or 0) + 1
                self.store.meta_set("learn_claims", claims)
            return got

        def quoted(got, _ctx):  # the gate: used, and the quote is one of the reader's sentences (_quote_ok)
            quote = self._clean(got.get("quote"), 300)
            where = next(((uid, s) for uid, ss in msgs for s in ss if quote and self._quote_ok(quote, s, "en")), None)
            if got.get("used") is not True or not where:
                return "not used, or the quote is not one of the reader's sentences"
            return GateHit(fail=False, out=where)
        where, rec = GATES.run("claim", make, [Gate("builder_claim_no", "claim", quoted)], store=self.store,
                               tpl="GAME_CLAIM", trace={"chat_id": chat_id})
        if rec["cancelled"]:
            return None
        claimed(bool(where))
        if not where:
            return {"used": False, "quote": "", "quests": self.quests(chat_id),
                    "line": f'Not yet. Try a sentence like this one: "{example}"'}
        uid, sentence = where
        why = f'{quest["title"]}: you used it! "{self._clean(sentence, 160)}"'
        if not self._quest_done(chat_id, qid, why, uid, xp=float(quest.get("xp") or self.QUEST_XP)):
            raise self.Error("That quest is no longer there.")
        self._gate("builder_claim_ok")
        with self.store.lock:
            rows = [x for x in self.store.meta_get("learn_pattern_misses") or [] if isinstance(x, dict)]
            rows.append({"pattern": quest.get("pattern", ""), "sentence": sentence, "at": round(time.time(), 1)})
            self.store.meta_set("learn_pattern_misses", rows[-self.MISSES_KEEP:])
        return {"used": True, "quote": sentence, "quests": self.quests(chat_id),
                "line": f"You did! {quest['title']}: done."}

    def pattern_misses(self):
        """The sentences the builder patterns missed and the reader showed ("I did use it"): [{"pattern", "sentence",
        "at"}], oldest first."""
        return [x for x in self.store.meta_get("learn_pattern_misses") or [] if isinstance(x, dict)][-self.MISSES_KEEP:]

    def _drop_quest(self, chat_id, qid, kind):
        """An active quest out, remembered as skipped or bad (a new quest must not repeat it). Returns it."""
        with self.store.lock:
            q = self._quests(chat_id)
            quest = next((x for x in q["active"] if x.get("id") == qid), None)
            if not quest:
                raise self.Error("That quest is no longer there.")
            q["active"] = [x for x in q["active"] if x.get("id") != qid]
            if quest.get("kind") == "builder":
                q["turns_en"] = 0  # the pattern is in recent_en already
            else:
                q["turns"] = 0
                q["recent"].append({"title": quest.get("title", ""), "goal": quest.get("goal", ""), "kind": kind,
                                    "at": round(time.time(), 1)})
            self._save_quests(chat_id, q)
        return quest

    def quest_skip(self, chat_id, qid):
        """Drop an active quest, no penalty. The next one comes after a few turns. Returns quests(). A signal: the
        quest's items as quest_skip, or quest_giveup when the reader played GIVEUP_TURNS turns or more with it."""
        quest = self._drop_quest(chat_id, qid, "skip")
        try:
            n = (self.store.one("SELECT COUNT(*) AS n FROM messages WHERE chat_id = ? AND role = 'user' AND id > ?",
                                (chat_id, int(quest.get("turn") or 0))) or {}).get("n") or 0
        except Exception:
            n = 0
        SIGNALS.add_many("quest_giveup" if n >= self.GIVEUP_TURNS else "quest_skip", self._quest_items(quest), 1,
                         chat_id, quest.get("lang") or "")
        self._plan_outcome(chat_id, quest.get("lang") or self._game_lang(chat_id),
                           "giveup" if n >= self.GIVEUP_TURNS else "skip")
        return self.quests(chat_id)

    GIVEUP_TURNS = 2  # a Skip after this many of the reader's turns with the quest is giving it up

    @staticmethod
    def _quest_items(quest):
        """A quest's signal items: its pattern (an English builder quest) or its phrases (chunks), else "" (a
        comprehension quest: its words are graded by quest_answer)."""
        if quest.get("kind") == "pick":
            return [""]
        if quest.get("pattern"):
            return [f"p:{quest['pattern']}"]
        return [f"c:{x}" for x in quest.get("hint_chunks") or [] if isinstance(x, str) and x][:10] or [""]

    def quest_bad(self, chat_id, qid, stop=None):
        """The reader says a quest is bad (it makes no sense, does not fit): dropped like a skip, remembered (meta
        learn_bad), and a new one made at once (the reader's lane). {"quests": quests(), "quest": the new one, or None
        when cancelled}."""
        quest = self._drop_quest(chat_id, qid, "bad")
        self._gate("quest_bad")
        SIGNALS.add_many("quest_bad", self._quest_items(quest), 1, chat_id, quest.get("lang") or "")
        self._plan_outcome(chat_id, quest.get("lang") or self._game_lang(chat_id), "bad")
        self._remember_bad("quest", f"{quest.get('title', '')}: {quest.get('goal', '')}")
        if quest.get("kind") == "builder":
            return {"quests": self.quests(chat_id), "quest": self.builder_new(chat_id)}
        with LLM_CLIENT.lane(LLM.ASKED):
            new = self.quest_new(chat_id, stop=stop)
        return {"quests": self.quests(chat_id), "quest": new}

    def _quote_ok(self, quote, text, lang):
        """The judge's quote is really in the player's message: at least 80% of its words there, in order (case,
        punctuation and spacing aside), and it holds a word of the language."""
        qt, mt = self.norm(quote).split(), self.norm(text).split()
        if not qt or not mt:
            return False
        prev = [0] * (len(mt) + 1)  # the longest common subsequence of the two word lists
        for a in qt:
            cur = [0]
            for j, b in enumerate(mt):
                cur.append(prev[j] + 1 if a == b else max(prev[j + 1], cur[j]))
            prev = cur
        return prev[-1] >= self.QUOTE_SHARE * len(qt) and self.own_words(quote, lang) > 0

    def quest_judge(self, chat_id, uid, stop=None):
        """Did this player message complete active quests? One request for all of them. A quest counts only with
        evidence: the judge quotes the words that do it, and the quote must be in the message. Done quests give XP, a
        quest_done event, and their reward goes into the next turn's note. {"done": [ids], "why": {id: str}}, or None
        when cancelled. No request when the message has no word of the quests' language."""
        stop = stop or self.halt
        m = self.store.msg(uid)
        if not m or m["role"] != "user" or m["chat_id"] != chat_id:
            return {"done": [], "why": {}}
        typed = self._typed(m)
        active = self._model_active(self._quests(chat_id))
        lang = (active[0].get("lang") if active else "") or self._game_lang(chat_id)
        active = [x for x in active if (x.get("lang") or lang) == lang]
        if not active or not self.own_words(typed, lang):
            return {"done": [], "why": {}}
        label = Lang.LABEL.get(lang, lang)
        others = "Indonesian" if lang == "en" else "Indonesian or English"
        prompt = GAME_JUDGE.format(lang=label, others=others, text=typed[:1500],
                                   scene=self._last_reply(chat_id, before=uid)[-1200:] or "-",
                                   quests="\n".join(f"- id {x['id']}: {x['goal']} Counts when: {x.get('check') or x['goal']}"
                                                    for x in active))
        def make(_why, _attempt):
            got = self._ask_json(self._ctx(chat_id), prompt, 500, stop, temperature=0.2)
            if self.dead or stop.is_set():
                raise GateStop()
            return got

        def quoted(got, ctx):  # the gate: a quest counts only when its quote is in the message (_quote_ok)
            ids = {x["id"] for x in active}
            done = [str(i) for i in (got.get("done") or []) if str(i) in ids] if isinstance(got.get("done"), list) else []
            quotes = got.get("quote") if isinstance(got.get("quote"), dict) else {}
            ctx["kept"] = [i for i in dict.fromkeys(done) if self._quote_ok(str(quotes.get(i) or ""), typed, lang)]
            missing = len(dict.fromkeys(done)) - len(ctx["kept"])
            return GateHit(fail=False, n=missing) if missing else None
        jctx = {"kept": []}
        got, rec = GATES.run("judge", make, [Gate("judge_no_quote", "judge", quoted)], ctx=jctx, store=self.store,
                             tpl="GAME_JUDGE", trace={"chat_id": chat_id, "mid": uid})
        if rec["cancelled"]:
            return None
        kept = jctx["kept"]
        why_raw = got.get("why") if isinstance(got.get("why"), dict) else {}
        why = {i: re.sub(r"\s+", " ", str(why_raw.get(i) or "")).strip()[:200] for i in kept}
        for i in kept:
            self._quest_done(chat_id, i, why.get(i, ""), uid)
        return {"done": kept, "why": why}

    def _quest_done(self, chat_id, qid, why, uid, xp=None, extra=None):
        """An active quest done: moved to done (with `extra` fields), XP (its "xp", or `xp`), quest_done, badges. The
        quest, or None when it is no longer active."""
        with self.store.lock:
            q = self._quests(chat_id)
            quest = next((x for x in q["active"] if x.get("id") == qid), None)
            if not quest:
                return None
            q["active"] = [x for x in q["active"] if x.get("id") != qid]
            quest = {**quest, "done_at": round(time.time(), 1), "why": why, "done_by": uid, **(extra or {})}
            q["done"].append(quest)
            self._save_quests(chat_id, q)
            stats = self.store.meta_get("learn_stats") or {}
            stats["quests"] = int(stats.get("quests") or 0) + 1
            self.store.meta_set("learn_stats", stats)
        if quest.get("reward"):
            self._add_note(chat_id, f"The player just reached a small goal ({quest['title']}). Let this happen in the story "
                                    f"now, naturally: {quest['reward']}", after=uid)
        self._gain(chat_id, quest.get("lang") or self._game_lang(chat_id),
                   float(quest.get("xp") or self.QUEST_XP) if xp is None else float(xp), "quest")
        self._plan_outcome(chat_id, quest.get("lang") or self._game_lang(chat_id), "done")
        self._event(chat_id, {"type": "quest_done", "quest": quest, "why": why})
        SIGNALS.add_many("quest_done", self._quest_items(quest), 1, chat_id, quest.get("lang") or "")
        self._badge(chat_id, "first_quest")
        if stats["quests"] >= 10:
            self._badge(chat_id, "quests_10")
        return quest

    # ---------- Rebuild (put a sentence of your own back in order) and talk XP ----------

    @classmethod
    def _rebuild_cut(cls, sentence, lang):
        """A sentence cut into 3-7 pieces in order: short function words (GLUE) stay with the word after them,
        punctuation with its word. None when that makes no puzzle (under 3 pieces, or all alike)."""
        glue = cls.GLUE.get(lang, set())
        units, stick = [], False
        for tok in sentence.split():
            if units and (stick or not re.search(r"\w", tok)):
                units[-1] += " " + tok
            else:
                units.append(tok)
            stick = bool(re.fullmatch(r"\w+", tok)) and tok.casefold() in glue
        lo, hi = cls.REBUILD_CHUNKS
        if len(units) < lo:
            return None
        k = min(hi, len(units))
        size, extra = divmod(len(units), k)
        out, i = [], 0
        for j in range(k):
            n = size + (1 if j < extra else 0)
            out.append(" ".join(units[i:i + n]))
            i += n
        return out if len(set(out)) > 1 else None

    def _rebuild_pool(self, lang):
        """The reader's own corrected sentences in `lang` (4-14 words), newest first: the corrections of recent player
        messages (the natural and the corrected version) and the mistakes deck. [{"text", "meaning"}]: the meaning
        (Indonesian, or English for German) when the correction has one for exactly this sentence."""
        lo, hi = self.REBUILD_WORDS
        out, seen = [], set()

        def add(text, meaning=""):
            for x in self.lang_sentences(text, lang):
                key = self.norm(x)
                n = len([t for t in x.split() if re.search(r"\w", t)])
                if lo <= n <= hi and key not in seen and self._rebuild_cut(x, lang):
                    seen.add(key)
                    out.append({"text": x, "meaning": meaning if key == self.norm(text) else ""})
        for r in self.store.q("SELECT meta FROM messages WHERE role = 'user' AND meta LIKE ? ORDER BY id DESC LIMIT 200",
                              ('%"correction"%',)):
            try:
                cor = (json.loads(r["meta"] or "{}") or {}).get("correction")
            except (TypeError, ValueError):
                continue
            if not isinstance(cor, dict):
                continue
            meaning = str(cor.get("natural_id") or "").strip() or \
                (str(cor.get("natural_tr") or "").strip() if lang != "en" else "")
            add(str(cor.get("natural") or ""), meaning)
            add(str(cor.get("corrected") or ""))
        for r in self.store.q("SELECT translation, example FROM vocab WHERE kind = 'mistake' ORDER BY created DESC "
                              "LIMIT 100"):
            add(r["example"] or "")
            add(r["translation"] or "")
        return out

    def rebuild_next(self, lang="en"):
        """Rebuild: a sentence of the reader's own to put back in order. {"id", "lang", "chunks": [pieces, shuffled so
        they are not in order], "meaning": Indonesian or English when known, else ""}. The answer stays here (meta
        learn_rebuild, the last 5 open). A friendly error when there is nothing to rebuild yet."""
        lang = self._lang_code(lang or "en")
        pool = self._rebuild_pool(lang)
        if not pool:
            raise self.Error(f"Write a few {Lang.LABEL.get(lang, lang)} sentences in the story first: they come back "
                             f"here to rebuild.")
        recent = set((self.store.meta_get("learn_rebuild") or {}).get("recent") or [])
        fresh = [x for x in pool if self.norm(x["text"]) not in recent] or pool
        pick = self._rng.choice(fresh[:30])
        right = self._rebuild_cut(pick["text"], lang)
        order = list(range(len(right)))
        while [right[i] for i in order] == right:
            self._rng.shuffle(order)
        chunks = [right[i] for i in order]
        rid, key = "r" + secrets.token_hex(4), self.norm(pick["text"])
        with self.store.lock:
            data = self.store.meta_get("learn_rebuild") or {}
            open_ = {k: v for k, v in (data.get("open") or {}).items() if isinstance(v, dict)}
            open_[rid] = {"lang": lang, "chunks": chunks, "right": right, "answer": pick["text"], "checked": False,
                          "created": round(time.time(), 3)}
            keep = sorted(open_, key=lambda k: open_[k].get("created") or 0)[-self.REBUILD_OPEN:]
            rec = [x for x in data.get("recent") or [] if x != key] + [key]
            self.store.meta_set("learn_rebuild", {"open": {k: open_[k] for k in keep},
                                                  "recent": rec[-self.REBUILD_RECENT:]})
        return {"id": rid, "lang": lang, "chunks": chunks, "meaning": pick["meaning"]}

    def rebuild_check(self, rid, order, chat_id=None):
        """Check a Rebuild: `order` lists the pieces' indexes as the reader put them. {"right", "answer", "xp"}. Right
        on the first check: +0.2 to that language when play in it counts in this chat (at most 2.0 a day). Two pieces
        that are alike may go either way. Wrong: the answer, no penalty."""
        with self.store.lock:
            data = self.store.meta_get("learn_rebuild") or {}
            r = (data.get("open") or {}).get(str(rid))
            if not isinstance(r, dict):
                raise self.Error("That sentence is gone. Tap Next for a new one.")
            try:
                order = [int(i) for i in order or []]
            except (TypeError, ValueError):
                order = []
            if sorted(order) != list(range(len(r["chunks"]))):
                raise self.Error("Put every piece in the line first.")
            right = [r["chunks"][i] for i in order] == list(r["right"])
            first = not r.get("checked")
            r["checked"] = True
            data["open"][str(rid)] = r
            self.store.meta_set("learn_rebuild", data)
        if first:
            SIGNALS.add_many("rebuild", self._rebuild_items(r["answer"], r["lang"]), int(right), chat_id, r["lang"])
        xp = 0.0
        if right and first and self._track_on(chat_id, r["lang"]):
            xp = self._day_gain(chat_id, r["lang"], "rebuild", self.REBUILD_XP)
        return {"right": right, "answer": r["answer"], "xp": xp}

    def _rebuild_items(self, text, lang):
        """A Rebuild sentence's signal items: the English sentence patterns it uses, or the German phrases (chunks)
        in it, else ""."""
        try:
            if lang == "en":
                items = [f"p:{x}" for x in self._patterns_used(text, "A0")]
            else:
                low = self.norm(text)
                items = [f"c:{cid}" for cid, rx in self._chunk_patterns(lang) if rx.search(low)]
        except Exception:
            items = []
        return items[:10] or [""]

    def talk(self, lang, score, chat_id=None):
        """Talk XP: a shadowing result of 60 or more gives +0.2 to the line's language when play in it counts in this
        chat (at most 2.0 a day per language). The points given."""
        lang = self._lang_code(lang)
        try:
            score = float(score)
        except (TypeError, ValueError):
            return 0.0
        if score < self.TALK_MIN or not self._track_on(chat_id, lang):
            return 0.0
        return self._day_gain(chat_id, lang, "talk", self.TALK_XP)

    # ---------- collection ----------

    def _new_word(self, chat_id, term, rarity):
        """A word card made from the story: rare and epic ones are celebrated; badges for the collection's size."""
        if rarity in ("rare", "epic"):
            self._event(chat_id, {"type": "new_word", "term": term, "rarity": rarity})
            self._badge(chat_id, "first_" + rarity)
        n = (self.store.one("SELECT COUNT(*) AS n FROM vocab WHERE kind = 'word'") or {}).get("n") or 0
        for k in (50, 100, 250):
            if n >= k:
                self._badge(chat_id, f"words_{k}")

    def collection(self, lang):
        """Word cards met in the story: {"total", "mastered" (interval of 21 days or more), "by_rarity", "words":
        [{"id", "term", "translation", "rarity", "reps", "interval", "met"}] newest first, up to 500}."""
        lang = self._lang_code(lang)
        rows = self.store.q("SELECT rarity, COUNT(*) AS n, SUM(CASE WHEN interval >= 21 THEN 1 ELSE 0 END) AS m "
                            "FROM vocab WHERE kind = 'word' AND lang = ? GROUP BY rarity", (lang,))
        by = {r: 0 for r in self.RARITIES + ("unknown",)}
        for r in rows:
            key = r["rarity"] if r["rarity"] in self.RARITIES else "unknown"
            by[key] += int(r["n"] or 0)
        words = [{"id": r["id"], "term": r["term"], "translation": r["translation"], "rarity": r["rarity"],
                  "reps": r["reps"], "interval": r["interval"], "met": r["created"]}
                 for r in self.store.q("SELECT * FROM vocab WHERE kind = 'word' AND lang = ? ORDER BY created DESC, id DESC "
                                       "LIMIT 500", (lang,))]
        return {"lang": lang, "total": sum(int(r["n"] or 0) for r in rows),
                "mastered": sum(int(r["m"] or 0) for r in rows), "by_rarity": by, "words": words}

    def _rarity_due(self):
        """Old word cards without a rarity, while a game-mode story is open (checked again only after a change)."""
        rev = getattr(self.store, "rev", None)
        if rev == self._rarity_rev:
            return False
        self._rarity_rev = rev
        if not self.game_on(self.engine.active_chat):
            return False
        return bool(self.store.one("SELECT id FROM vocab WHERE kind = 'word' AND rarity = '' LIMIT 1"))

    # the rarity gate: the frequency list decided instead of the model (counted; it never fails)
    RARITY_LIST = Gate("rarity_list", "rarity", lambda m, ctx: GateHit(fail=False, n=1) if m["out"] != m["model"] else None)

    def _rarity_merge(self, term, lang, model, counts=None):
        """A card's rarity from the model's word and the frequency list: the model's "epic" (idioms, slang, particles:
        no list knows those) wins; else the list's "common" or "uncommon"; else the model's word; else "rare" when the
        list is sure the word is beyond the 2000 most common; else "". A list decision is counted (gate rarity_list;
        into `counts`, {gate: n}, when given: the gate pipeline counts them)."""
        model = model if model in self.RARITIES else ""
        if model == "epic":
            return model
        listed, sure = Freq.rarity(term, lang)
        out = listed if listed in ("common", "uncommon") else model or ("rare" if sure else "")
        hit = self.RARITY_LIST({"out": out, "model": model}, None)
        if hit:
            if counts is None:
                self._gate(self.RARITY_LIST.name, hit.n)
            else:
                counts[self.RARITY_LIST.name] = int(counts.get(self.RARITY_LIST.name) or 0) + hit.n
        return out

    def fill_rarity(self, stop=None, limit=20):
        """Rarity for old word cards that have none (background, one request for up to `limit` cards of one language:
        epic needs the model), merged with the frequency list (_rarity_merge, a gate of the run). A card that still has
        none after two tries is given up. Returns how many got one."""
        stop = stop or self.halt
        rows = [r for r in self.store.q("SELECT id, term, lang FROM vocab WHERE kind = 'word' AND rarity = '' "
                                        "ORDER BY id DESC LIMIT 200") if self._rarity_tries.get(r["id"], 0) < 2]
        if not rows:
            return 0
        lang = rows[0]["lang"] or "de"
        rows = [r for r in rows if (r["lang"] or "de") == lang][:limit]

        def make(_why, _attempt):
            got = self._ask_json(self._ctx(None), GAME_RARITY.format(lang=Lang.LABEL.get(lang, lang), lines="\n".join(
                f"{k + 1}. {r['term']}" for k, r in enumerate(rows))), 150 + 25 * len(rows), stop, temperature=0.2)
            if self.dead or stop.is_set():
                raise GateStop()
            return got

        def merge(got, _ctx):  # the gate: each card's word merged with the list; the list's decisions counted
            raw = got.get("items") if isinstance(got.get("items"), list) else []
            items = [x for x in raw if isinstance(x, dict)]
            out, counts = [], {}
            for k, r in enumerate(rows):
                it = next((x for x in items if str(x.get("n")) == str(k + 1)), None)
                if it is None and len(items) == len(rows):
                    it = items[k]
                out.append(self._rarity_merge(r["term"], lang, str((it or {}).get("rarity") or "").strip().lower(), counts))
            return GateHit(fail=False, n=0, out=out, counts=counts)
        rars, rec = GATES.run("rarity", make, [Gate("rarity_merge", "rarity", merge, counted=False)], store=self.store,
                              tpl="GAME_RARITY")
        if rec["cancelled"]:
            return 0
        n = 0
        for r, rar in zip(rows, rars):
            if rar in self.RARITIES:
                self.store.x("UPDATE vocab SET rarity = ? WHERE id = ? AND rarity = ''", (rar, r["id"]))
                n += 1
            else:
                self._rarity_tries[r["id"]] = self._rarity_tries.get(r["id"], 0) + 1
        return n

    # ---------- the daily five ----------

    def daily(self, chat_id=None):
        """Up to 5 cards for today: due ones first, then the newest never reviewed. {"cards", "done_today"}."""
        rows = list(self.engine.vocab_due(5))
        if len(rows) < 5:
            have = {r["id"] for r in rows}
            more = self.store.q("SELECT * FROM vocab WHERE reps = 0 ORDER BY created DESC, id DESC LIMIT 10")
            rows += [r for r in more if r["id"] not in have][:5 - len(rows)]
        return {"cards": rows, "done_today": self._daily_done_today()}

    def _daily_done_today(self):
        return (self.store.meta_get("learn_daily") or {}).get("day") == self._today()

    def daily_done(self, chat_id=None, lang=None):
        """The daily five is done: +0.5 once a day. {"bonus": bool (given now), "done_today": True, "reader"}."""
        lang = self._lang_code(lang) if lang else (self._game_lang(self._story_chat(chat_id)) or "de")
        day = self._today()
        with self.store.lock:
            if (self.store.meta_get("learn_daily") or {}).get("day") == day:
                return {"bonus": False, "done_today": True, "reader": self.reader(lang)}
            self.store.meta_set("learn_daily", {"day": day})
        self._gain(chat_id, lang, self.DAILY_XP, "daily five")
        return {"bonus": True, "done_today": True, "reader": self.reader(lang)}

    # ---------- the boss: a full bar earns the fight for the next band ----------

    def boss_status(self, lang, now=None):
        """{"ready", "next_at" (when a failed try may be retried; None: no wait), "full", "stars", "band", "next_band"}.
        A band boss is ready when the bar is full and a day passed since a failed try; at the top band (no next band) it
        is practice, ready once a week."""
        lang = self._lang_code(lang)
        now = time.time() if now is None else now
        rd = self.reader(lang)
        b = (self.store.meta_get("learn_boss") or {}).get(lang) or {}
        at = float(b.get("retry_at") or 0)
        if rd["next_band"]:
            ready = rd["full"] and now >= at
        else:
            at = max(at, float(b["last"]) + self.BOSS_DAYS * 86400 if b.get("last") else 0.0)
            ready = now >= at
        return {"ready": bool(ready), "next_at": round(at, 1) if at > now else None, "full": rd["full"],
                "stars": rd["stars"], "band": rd["band"], "next_band": rd["next_band"]}

    def _boss_from(self, chat_id, c):
        chars = c["cards"].get("character") or []
        if not chars:
            return "a friend"
        try:
            st = self.engine.world.state(chat_id, self.store.path_ids(chat_id))
            here = self.prompt.present_characters(c, self._scene_text(chat_id), st["status"])
        except Exception:
            here = []
        return (here or chars)[0]["name"]

    @classmethod
    def _boss_words(cls, band, lang="de"):
        """Most words in a sentence of the voicemail at this band (BOSS_SIZE, for English BOSS_SIZE_EN: "a-b words",
        with slack), or None."""
        m = re.search(r"(\d+)-(\d+) words", (cls.BOSS_SIZE_EN if lang == "en" else cls.BOSS_SIZE).get(band, ""))
        return int(m.group(2)) + cls.BOSS_SLACK if m else None

    # ---------- sentence structures (GAME_PATTERNS["en"]): the English boss ----------

    @staticmethod
    def _pattern_of(pattern_id):
        """A sentence pattern of GAME_PATTERNS["en"] by its id (with or without "en_"), or None."""
        pid = str(pattern_id or "")
        pid = pid if pid.startswith("en_") else "en_" + pid
        return next((p for p in GAME_PATTERNS.get("en") or [] if p["id"] == pid), None)

    @classmethod
    def _pattern_hit(cls, text, pattern_id):
        """The first English sentence of `text` (lang_sentences: as written, translations in parentheses out) that has
        the sentence pattern `pattern_id` of GAME_PATTERNS["en"] (its regex, case-insensitive, after keyword typos are
        fixed: en_fix_keywords), or None. The builder judge's gates (length, copies) are not applied here."""
        pat = cls._pattern_of(pattern_id)
        if not pat:
            return None
        return next((s for s in cls.lang_sentences(text, "en") if re.search(pat["re"], en_fix_keywords(s), re.I)),
                    None)

    @classmethod
    def _patterns_used(cls, text, low="B1"):
        """The ids of the sentence patterns of band `low` or higher that the English sentences of `text` use."""
        lo = Reader.order(low)
        return [p["id"] for p in GAME_PATTERNS.get("en") or []
                if Reader.order(p["band"]) >= lo and cls._pattern_hit(text, p["id"])]

    @staticmethod
    def _pattern_cue(pat):
        """How a reply prompt names a pattern: the words its goal quotes ("'although' or 'even though'", "'had' + a
        past participle"), else its title in lower case ("the passive")."""
        goal = str(pat.get("goal") or "")
        qs = list(re.finditer(r"'(.+?)'(?=[\s,.:;)?!+]|$)", goal))
        if not qs:
            title = str(pat.get("title") or "")
            return title[:1].lower() + title[1:]
        span, end = goal[qs[0].start():qs[-1].end()], qs[-1].end()
        if "(" in span or len(span) > 45:
            span, end = qs[0].group(0), qs[0].end()
        more = re.match(r"\s*\+\s*[^.(:]+", goal[end:])
        return span + (" " + more.group(0).strip() if more else "")

    def _boss_structs(self, step):
        """The sentence structures an English boss is asked to use: up to five patterns from B1 up to the step band,
        two of them the step band's when it has two. [] below B1."""
        lo, hi = Reader.order("B1"), Reader.order(step)
        pats = [p for p in GAME_PATTERNS.get("en") or [] if lo <= Reader.order(p["band"]) <= hi]
        top, rest = [p for p in pats if p["band"] == step], [p for p in pats if p["band"] != step]
        for x in (top, rest):
            self._rng.shuffle(x)
        return (top[:2] + rest + top[2:])[:self.BOSS_STRUCTS]

    def _boss_reply_pattern(self, chat_id, step):
        """The sentence pattern an English boss's reply asks for: one at the reader's English band or the step band,
        not one of the chat's last five builder quests (unless those bands have no other)."""
        pats = GAME_PATTERNS.get("en") or []
        if not pats:
            return None
        bands = {self.reader("en")["band"], step}
        recent = set(self._quests(chat_id)["recent_en"]) if chat_id else set()
        lowest = min((p["band"] for p in pats), key=Reader.order)
        for pool in ([p for p in pats if p["band"] in bands and p["id"] not in recent],
                     [p for p in pats if p["band"] in bands],
                     [p for p in pats if p["band"] == lowest and p["id"] not in recent],
                     [p for p in pats if p["band"] == lowest]):
            if pool:
                return self._rng.choice(pool)
        return None

    # ---------- the word-match gate: a question that matching words answers is no comprehension check ----------

    @staticmethod
    def _stem(word):
        """A simple stem for the word-match gate: a final s, es, ed or ing goes when 3+ letters stay."""
        for end in ("ing", "es", "ed", "s"):
            if word.endswith(end) and len(word) - len(end) >= 3:
                return word[:-len(end)]
        return word

    @classmethod
    def _match_words(cls, text, skip=()):
        """The content words of a text for the word-match gate, stemmed: its words in lower case (Freq.tokens) without
        stopwords, very common words (Zipf 6.0 or more in a list), the story's names (`skip`) and single letters."""
        out = set()
        for w in Freq.tokens(text):
            if len(w) < 2 or w in TXT.ALL_STOP or w in skip or any(Freq.zipf(w, x) >= cls.MATCH_ZIPF for x in Freq.LANGS):
                continue
            out.add(cls._stem(w))
        return out

    @classmethod
    def _boss_match(cls, q, words, skip=()):
        """How a question is answered by matching words, without the model: the option that shares the most content
        words with the message (`words`: _match_words of the message). None when none shares one, or two share the
        most."""
        n = [len(cls._match_words(o, skip) & words) for o in q["options"]]
        top = max(n, default=0)
        return n.index(top) if top > 0 and n.count(top) == 1 else None

    # ---------- the boss: making the voicemail ----------

    def _boss_level(self, data, lang, step, names=(), structs=None):
        """The checks of a voicemail that need no model: in the language, sentences no longer than the band's (two
        words of slack; an English boss above B1 may have one longer sentence), 90% of its words among the band's most
        common ones up to B1 (names and the phrase kit aside), above B1 in English two sentence structures of band B1
        or higher (`structs`: the ones the prompt offered, named in the reason), and the translation (Indonesian for an
        English boss, else English). What is wrong, as rules for the next try ([] when it passes)."""
        why = []
        text = data["text"]
        if TXT.lang_of(text) != lang:
            why.append(f"the message only in {Lang.LABEL.get(lang, lang)}")
        high = lang == "en" and step in self.BOSS_EN_HIGH
        most = self._boss_words(step, lang)
        if most and sum(1 for s in TXT.sentences(text) if len(Freq.tokens(s)) > most) > (1 if high else 0):
            why.append(f"sentences of at most {most - self.BOSS_SLACK} words")
        top = self.BOSS_TOP.get(step)
        mine, unknown = PROFILE.known(lang, step)  # the reader's own evidence first, then the band's list
        if top and Freq.coverage(text, lang, top, skip=names, known=Reader.known(lang, step) | mine,
                                 unknown=unknown) < TUNE.value("boss_cover", lang, self.BOSS_COVER):
            why.append("only the most common everyday words")
        if high and len(self._patterns_used(text)) < self.BOSS_STRUCTS_NEED:
            why.append("at least two of these structures: " + ", ".join(p["title"] for p in structs or
                                                                         self._boss_structs(step)))
        if not data.get("tr"):
            why.append('"id": the message in Indonesian' if lang == "en" else '"en": the message in English')
        return why

    @staticmethod
    def _boss_qtext(qs):
        return "\n".join(f"{i + 1}. {q['q']}\n" + "\n".join(f"   {j}) {o}" for j, o in enumerate(q["options"]))
                         for i, q in enumerate(qs))

    def _boss_answers(self, c, prompt, n, stop):
        """The model's pick per question ([index or None] * n; temperature 0), or None when cancelled."""
        got = self._ask_json(c, prompt, 200 + 20 * n, stop, temperature=0)
        if self.dead or stop.is_set():
            return None
        raw = got.get("answers") if isinstance(got.get("answers"), list) else []
        out = []
        for i in range(n):
            try:
                a = int(raw[i])
            except (IndexError, TypeError, ValueError):
                a = None
            out.append(a if a is not None and 0 <= a < 4 else None)
        return out

    # Why a voicemail is written again after the question checks left fewer than BOSS_SHOW (the next try's rules).
    BOSS_WHY_MATCH = "questions and options in other words than the message, so matching words does not find the answer"
    BOSS_WHY_SOLVE = "questions the message answers clearly, each with exactly one right option"

    def _boss_gates(self, c, lang, stop, names, trace, ctx):
        """The boss's gates, in order (Gates.run): the parse (a usable voicemail, not counted), repeated options
        (boss_options: those questions dropped), the checks that need no model (boss_level, _boss_level), then the
        question checks. First without the model (the word-match gate, boss_match): a question whose right option is
        the one that shares the most words with the message is answered by matching words, and is dropped. Then two
        requests. With the voicemail but not the key (the blind solve, boss_wrong_key): a question answered otherwise
        has a wrong key or is unclear, and is dropped. Without the voicemail (the guess check, boss_guessable): one
        answered right anyway is guessable, used only to fill up; up to 3 are kept, in their order. Fewer than
        BOSS_SHOW left after the match or the solve: the try fails with the rules for the next one. ctx["seen"] (reset
        by each try) gets how many each question check took out: "match", "solve", "guess" (guessable); `trace` gets
        the sums once the question checks are over."""
        en = lang == "en"

        def parse(got, _ctx):
            data = self._boss_parse(got, "id" if en else "en")
            return GateHit(fail=not data, n=0, out=data)

        def options(data, _ctx):
            dropped = data.pop("dropped", 0)
            trace["options"] += dropped
            return GateHit(fail=False, n=dropped) if dropped else None

        def level(data, _ctx):
            why = self._boss_level(data, lang, ctx["step"], names, ctx["structs"])
            if why:
                trace["level"] += [w for w in why if w not in trace["level"]]
            return why

        def over(n):  # the question checks are over: their sums to `trace`; too few left fails the try
            seen = ctx["seen"]
            for k in ("match", "solve", "guess"):
                trace[k] += int(seen.get(k) or 0)
            if len(ctx["qs"]) >= self.BOSS_SHOW:
                return GateHit(fail=False, n=n) if n else None
            return GateHit(([self.BOSS_WHY_MATCH] if seen.get("match") else []) +
                           ([self.BOSS_WHY_SOLVE] if seen.get("solve") or not seen.get("match") else []), n=n)

        def match(data, _ctx):
            words = self._match_words(data["text"], names)
            ctx["qs"] = [q for q in data["questions"] if self._boss_match(q, words, names) != q["answer"]]
            ctx["seen"]["match"] = n = len(data["questions"]) - len(ctx["qs"])
            if len(ctx["qs"]) < self.BOSS_SHOW:
                return over(n)
            return GateHit(fail=False, n=n) if n else None

        def solve(data, _ctx):
            qs = ctx["qs"]
            with LLM_CLIENT.trace(by="solve"):
                solved = self._boss_answers(c, GAME_BOSS_SOLVE.format(lang=Lang.LABEL.get(lang, lang), text=data["text"],
                                                                      questions=self._boss_qtext(qs)), len(qs), stop)
            if solved is None:
                raise GateStop()
            wrong = sum(1 for q, a in zip(qs, solved) if a is not None and a != q["answer"])
            ctx["qs"] = [q for q, a in zip(qs, solved) if a == q["answer"]]
            ctx["seen"]["solve"] = len(qs) - len(ctx["qs"])
            if len(ctx["qs"]) < self.BOSS_SHOW:
                return over(wrong)
            return GateHit(fail=False, n=wrong) if wrong else None

        def guess(data, _ctx):
            kept = ctx["qs"]
            with LLM_CLIENT.trace(by="guess"):
                guessed = self._boss_answers(c, GAME_BOSS_GUESS.format(questions=self._boss_qtext(kept)), len(kept), stop)
            if guessed is None:
                raise GateStop()
            easy = [a == q["answer"] for q, a in zip(kept, guessed)]
            ctx["seen"]["guess"] = sum(easy)
            pick = sorted(range(len(kept)), key=lambda i: easy[i])[:self.BOSS_SHOW]  # stable: the hard ones first
            ctx["qs"] = [kept[i] for i in sorted(pick)]
            hit = over(sum(easy))
            if hit is None or not hit.fail:
                data["questions"] = ctx["qs"]
            return hit
        return [Gate("boss_parse", "boss", parse, counted=False), Gate("boss_options", "boss", options),
                Gate("boss_level", "boss", level), Gate("boss_match", "boss", match),
                Gate("boss_wrong_key", "boss", solve), Gate("boss_guessable", "boss", guess)]

    def _boss_make(self, sid, c, lang, stop, lane=None, trace=None):
        """A voicemail for the boss of `lang` from story chat `sid`, made and checked but not stored: {"from", "text",
        "tr" (the translation), "tr_lang" ("en", or "id" for an English boss), "en" (not for English), "questions",
        "reply_prompt"}, and for an English boss "reply_pattern" and "reply_example" (the structure its reply asks
        for). The model writes 5 questions; the voicemail must pass the boss's gates (_boss_gates: the checks that
        need no model, then the word-match gate, a blind solve and a guess check that keep 3 sound questions).
        Otherwise it is written again with the reasons (two tries at most, Gates.run), then a friendly error
        (boss_failed). None when cancelled. lane: the requests' priority (LLM.ASKED by default). trace (a dict) gets
        "tries", "level" (the level check's reasons) and per check how many questions it took out over all tries:
        "options", "match", "solve", "guess"."""
        trace = trace if isinstance(trace, dict) else {}
        for k in ("tries", "options", "match", "solve", "guess"):
            trace.setdefault(k, 0)
        trace.setdefault("level", [])
        en, label, rd = lang == "en", Lang.LABEL.get(lang, lang), self.reader(lang)
        step = rd["next_band"] or rd["band"]
        who = self._boss_from(sid, c)
        names = Reader.names(c["cards"])
        structs = self._boss_structs(step) if en else []
        extra = {"structures": "", "tr_style": "", "paraphrase": ""}
        if en:
            extra = {**GAME_BOSS_EN, "structures": GAME_BOSS_EN["structures"].format(
                structs="; ".join(f'{p["title"]} ("{p["example"]}")' for p in structs)) if structs else ""}
        pv = BANDIT.pick("boss")  # the prompt's version (PromptBandit): v1 GAME_BOSS, v2 GAME_BOSS_V2
        base = (GAME_BOSS_V2 if pv == "v2" else GAME_BOSS).format(
            who=who, lang=label, band=rd["band"], step=step,
            size=(self.BOSS_SIZE_EN if en else self.BOSS_SIZE).get(step, "sentences of 3-6 words"),
            scene=self._last_reply(sid)[-1200:] or "(the story is just starting)",
            tr="id" if en else "en", tr_lang="Indonesian" if en else "English", **extra)
        ctx = {"seen": {}, "qs": [], "step": step, "structs": structs}

        def make(why, attempt):
            prompt = base if attempt == 1 else (base + "\nThe last try did not work. " + (
                "Keep to this: " + "; ".join(why) + ". " if why else "")
                + f"Exactly {self.BOSS_ASK} questions, 4 different options each.")
            trace["tries"] = attempt
            got = self._ask_json(c, prompt, 2000, stop, temperature=0.7)
            if self.dead or stop.is_set():
                raise GateStop()
            ctx["seen"], ctx["qs"] = {}, []
            return got
        with LLM_CLIENT.lane(LLM.ASKED if lane is None else lane):
            data, _ = GATES.run("boss", make, self._boss_gates(c, lang, stop, names, trace, ctx), tries=self.BOSS_TRIES,
                                ctx=ctx, fail_gate="boss_failed", store=self.store,
                                error=self.Error("The boss could not be made well this time. Try again in a minute."),
                                tpl="GAME_BOSS+EN" if en else "GAME_BOSS", trace={"chat_id": sid}, version=pv)
        if data is None:
            return None
        out = {"from": who, **data}
        pat = self._boss_reply_pattern(sid, step) if en else None
        if pat:
            out.update(reply_pattern=pat["id"], reply_example=pat["example"],
                       reply_prompt=f"Answer {who} in English, with {self._pattern_cue(pat)}.")
        return out

    def boss(self, chat_id, stop=None, force=False, lang=None):
        """A short voicemail from a character of the story, one step above the reader's band, with 3 questions and a
        reply to write (boss_check scores it); _boss_make makes and checks it. lang: the story's language (None) or
        English with the English track. Stored as an open boss (meta learn_boss_open, the last 3). None when
        cancelled."""
        stop = stop or self.halt
        sid = self._story_chat(chat_id)
        if not sid:
            raise self.Error("The boss needs a story to come from.")
        c = self.prompt.ctx(sid)
        story = Lang.code(c["cards"]) or "de"
        lang = self._lang_code(lang) if lang else story
        if lang != story and not (lang == "en" and Reader.en_on(c)):
            raise self.Error("The English boss comes with the English track. Switch it on in Play first.")
        st = self.boss_status(lang)
        if not force and not st["ready"]:
            if st["next_at"]:
                left = st["next_at"] - time.time()  # a minute of slack: a day's wait reads "1 day", not "2 days"
                h, d = max(1, math.ceil((left - 60) / 3600)), max(1, math.ceil((left - 60) / 86400))
                when = f"in {h} hour{'s' if h != 1 else ''}" if h < 24 else f"in {d} day{'s' if d != 1 else ''}"
                raise self.Error(f"The boss isn't ready yet: it is back {when}.")
            raise self.Error("The boss isn't ready yet. Keep playing: it comes when your bar is full.")
        rd = self.reader(lang)
        data = self._boss_make(sid, c, lang, stop)
        if data is None:
            return None
        boss = {"id": "b" + secrets.token_hex(4), "lang": lang, "kind": "voicemail", **data}
        with self.store.lock:
            open_ = self.store.meta_get("learn_boss_open") or {}
            open_[boss["id"]] = {**boss, "chat_id": sid, "band": rd["band"], "created": round(time.time(), 1)}
            keep = sorted(open_, key=lambda k: open_[k].get("created") or 0)[-3:]
            self.store.meta_set("learn_boss_open", {k: open_[k] for k in keep})
        return boss

    @classmethod
    def _boss_parse(cls, got, tr="en"):
        """The voicemail in the model's answer with 3-5 sound questions (4 different options, a key in range; options
        shuffled), "tr" (the translation from the field `tr`: "en", or "id" for an English boss; also as "en" when it
        is English) and "tr_lang", "dropped": how many had repeated options. None when it is not usable."""
        text = re.sub(r"\s+", " ", str(got.get("text") or "")).strip()
        if not text:
            return None
        questions, dropped = [], 0
        for x in got.get("questions") or [] if isinstance(got.get("questions"), list) else []:
            if not isinstance(x, dict):
                continue
            opts = [re.sub(r"\s+", " ", str(o)).strip() for o in (x.get("options") or [])] \
                if isinstance(x.get("options"), list) else []
            try:
                ans = int(x.get("answer"))
            except (TypeError, ValueError):
                continue
            q = re.sub(r"\s+", " ", str(x.get("q") or "")).strip()
            if not q or len(opts) != 4 or not all(opts) or not 0 <= ans < 4:
                continue
            if len({cls.norm(o) for o in opts}) < 4:
                dropped += 1
                continue
            order = list(range(4))
            random.shuffle(order)  # the model tends to put the right one first
            questions.append({"q": q, "options": [opts[i] for i in order], "answer": order.index(ans)})
        if len(questions) < cls.BOSS_SHOW:
            return None
        trans = re.sub(r"\s+", " ", str(got.get(tr) or "")).strip()
        out = {"text": text, "tr": trans, "tr_lang": tr, "questions": questions[:cls.BOSS_ASK], "dropped": dropped,
               "reply_prompt": re.sub(r"\s+", " ", str(got.get("reply_prompt") or "")).strip()
               or "Answer in a few words (a short phrase is fine)."}
        if tr == "en":
            out["en"] = trans  # the name older pages and stored bosses use
        return out

    def _boss_pass(self, cid, lang, score, nxt):
        """What passing a boss does: the next band (`nxt`, the band above the one the reader had at the boss) is
        unlocked and the value goes to its start, then +5 inside it (level_up); at the top band (practice) just +5. The
        boss_passed event and its badge."""
        with self.store.lock:
            data = self.store.meta_get("learn_boss") or {}
            row = dict(data.get(lang) or {})
            row.update(last=round(time.time(), 1), retry_at=None)
            data[lang] = row
            self.store.meta_set("learn_boss", data)
        self._gain(cid, lang, self.BOSS_XP, "boss", earned=False, start=Reader.start_of(nxt) if nxt else None)
        self._event(cid, {"type": "boss_passed", "lang": lang, "score": score, "band": self.reader(lang)["band"]})
        self._badge(cid, "first_boss")

    def _boss_done_set(self, boss_id, record):
        """A finished boss (meta learn_boss_done, the last 3): what boss_dispute needs."""
        with self.store.lock:
            done = {k: v for k, v in (self.store.meta_get("learn_boss_done") or {}).items() if isinstance(v, dict)}
            done[str(boss_id)] = record
            keep = sorted(done, key=lambda k: done[k].get("at") or 0)[-3:]
            self.store.meta_set("learn_boss_done", {k: done[k] for k in keep})

    def boss_check(self, boss_id, answers, reply="", chat_id=None, stop=None, inserted=()):
        """Score a boss: the questions here (70 points), the reply through the correction (30: right 30, an attempt
        in the language 25, anything else 5), so three right answers pass, and two with an attempt at a reply. An
        English boss's reply asks for a structure (reply_pattern, _pattern_hit): used and right 30, used 25, English
        without it 20, anything else 5, so two right answers need the structure.
        {"score", "passed" (70 or more), "right": [bool], "reply_fix": the correction shape or None, "band_before",
        "band_after"} (+ "reply_hit": bool for a boss with a structure). Passed: the next band (_boss_pass); failed: no
        penalty, the value stays, ready again a day later. The result is kept for boss_dispute. None when cancelled."""
        stop = stop or self.halt
        b = (self.store.meta_get("learn_boss_open") or {}).get(str(boss_id))
        if not b:
            raise self.Error("That boss fight is over. Start a new one when it is ready.")
        lang = b["lang"]
        qs = b["questions"]
        answers = list(answers or [])
        right, picked = [], []
        for i, q in enumerate(qs):
            try:
                a = int(answers[i])
            except (IndexError, TypeError, ValueError):
                a = -1
            picked.append(a)
            right.append(a == int(q["answer"]))
        reply = str(reply or "").strip()[:500]
        fix, pts, hit = None, 0.0, None
        pid = b.get("reply_pattern") if lang == "en" else None
        if reply:
            with LLM_CLIENT.lane(LLM.ASKED):
                fix = self._check_text(b.get("chat_id") or chat_id, lang, reply, stop=stop)
            if self.dead or stop.is_set():
                return None
            in_lang = self.own_words(reply, lang) > 0
            if not in_lang and not pid and not self.free_writing(lang, b.get("band") or self.reader(lang)["band"]):
                in_lang = self._short_attempt(reply, lang, inserted)  # A0/A1: a phrase chip or a short phrase
            ok = bool(fix and fix["ok"])
            if pid:  # the English boss asked for a structure: used and right 30, used 25, English 20, else 5
                # the builder judge's gates: typos fixed, a real sentence, not the example or a line of the voicemail
                pat = self._pattern_of(pid)
                hit = in_lang and bool(pat) and bool(self.builder_match(reply, pat, story=[b.get("text") or ""])["hit"])
                R = self.BOSS_REPLY_EN
                pts = R[0] if hit and ok else R[1] if hit else R[2] if in_lang else R[3]
            else:
                pts = self.BOSS_REPLY[0] if in_lang and ok else self.BOSS_REPLY[1] if in_lang else self.BOSS_REPLY[2]
        elif pid:
            hit = False
        score = int(round(70.0 * sum(right) / max(1, len(qs)) + pts))
        passed = score >= self.BOSS_PASS
        before = self.reader(lang)
        cid = chat_id or b.get("chat_id")
        with self.store.lock:
            open_ = self.store.meta_get("learn_boss_open") or {}
            if str(boss_id) not in open_:
                raise self.Error("That boss fight is over. Start a new one when it is ready.")
            open_.pop(str(boss_id))
            self.store.meta_set("learn_boss_open", open_)
            data = self.store.meta_get("learn_boss") or {}
            row = dict(data.get(lang) or {})
            row["history"] = ((row.get("history") or []) + [{"id": str(boss_id), "at": round(time.time(), 1),
                                                             "score": score, "passed": passed}])[-20:]
            if not passed:
                row["retry_at"] = round(time.time() + self.BOSS_RETRY_DAYS * 86400, 1)
            data[lang] = row
            self.store.meta_set("learn_boss", data)
        if passed:
            self._boss_pass(cid, lang, score, before["next_band"])
        TUNE.outcome("boss_cover", lang, passed, self.BOSS_COVER)  # every 5 bosses: the voicemail's words may move
        res = {"score": score, "passed": passed, "right": right, "reply_fix": fix, "band_before": before["band"],
               "band_after": self.reader(lang)["band"]}
        if pid:
            res["reply_hit"] = bool(hit)
        SIGNALS.add_many("boss_answer", [(f"b:{boss_id}", int(x)) for x in right], 1, cid, lang)
        if pid:
            SIGNALS.add("boss_reply", f"p:{pid}", int(bool(hit)), cid, lang)
        elif reply:
            SIGNALS.add("boss_reply", "", int(bool(fix and fix["ok"])), cid, lang)
        self._boss_done_set(boss_id, {**res, "lang": lang, "questions": qs, "answers": picked, "reply_pts": pts,
                                      "next_before": before["next_band"], "chat_id": cid, "disputed": [],
                                      "at": round(time.time(), 3)})
        return res

    def _short_attempt(self, reply, lang, inserted=()):
        """A beginner's reply to a boss that is a full attempt: it uses a phrase of the kit (typed or as a chip), or it
        is a short phrase (4 words at most) with a word of the language."""
        if any(self._chip_used(reply, inserted, ch) for ch in GAME_CHUNKS.get(lang, [])):
            return True
        low = self.norm(reply)
        if any(rx.search(low) for _, rx in self._chunk_patterns(lang)):
            return True
        words = TXT.words(reply)
        return 1 <= len(words) <= 4 and (TXT.lang_of(reply) == lang or any(Freq.word_lang(w) == lang for w in words))

    def boss_dispute(self, boss_id, qi, chat_id=None):
        """The reader says an answer marked wrong is right ("This answer is right"): it counts as right (once per
        question), the boss is scored again, and when that passes it, it does what passing does in boss_check. The
        result in boss_check's shape plus "disputed": [question indexes]. For the last 3 finished bosses."""
        try:
            qi = int(qi)
        except (TypeError, ValueError):
            raise self.Error("That question is not in this boss.")
        with self.store.lock:
            r = (self.store.meta_get("learn_boss_done") or {}).get(str(boss_id))
            if not isinstance(r, dict):
                raise self.Error("That boss result is no longer there.")
            right = [bool(x) for x in r.get("right") or []]
            if not 0 <= qi < len(right):
                raise self.Error("That question is not in this boss.")
            if right[qi]:
                raise self.Error("That answer counts as right already.")
            right[qi] = True
            was = bool(r.get("passed"))
            score = int(round(70.0 * sum(right) / max(1, len(right)) + float(r.get("reply_pts") or 0)))
            r = {**r, "right": right, "score": score, "passed": was or score >= self.BOSS_PASS,
                 "disputed": list(r.get("disputed") or []) + [qi]}
            self._boss_done_set(boss_id, r)  # the store's lock is re-entrant
            data = self.store.meta_get("learn_boss") or {}
            for h in (data.get(r["lang"]) or {}).get("history") or []:
                if isinstance(h, dict) and h.get("id") == str(boss_id):
                    h.update(score=score, passed=r["passed"], disputed=True)
            self.store.meta_set("learn_boss", data)
        lang, cid = r["lang"], chat_id or r.get("chat_id")
        self._gate("boss_dispute")
        q = (r.get("questions") or [])[qi] if qi < len(r.get("questions") or []) else {}
        a = (r.get("answers") or [])[qi] if qi < len(r.get("answers") or []) else -1
        opts = q.get("options") or []
        self._remember_bad("boss_answer", f"{q.get('q', '')} {opts[a] if 0 <= a < len(opts) else ''}".strip())
        if r["passed"] and not was:
            self._boss_pass(cid, lang, score, r.get("next_before"))
            r = {**r, "band_after": self.reader(lang)["band"]}
            self._boss_done_set(boss_id, r)
        return {"score": r["score"], "passed": r["passed"], "right": r["right"], "reply_fix": r.get("reply_fix"),
                "band_before": r.get("band_before"), "band_after": r.get("band_after"), "disputed": r["disputed"]}

    # ---------- the quality test: one run measures the real model ----------

    def quality_test_state(self):
        """The last quality test (meta learn_quality_test, see quality_test), "running" true only while this pack runs
        it; None when none ran."""
        d = self.store.meta_get(self.QT_KEY)
        if not isinstance(d, dict):
            return None
        return {**d, "running": self._qt is not None}

    def _qt_save(self, **values):
        with self.store.lock:
            d = self.store.meta_get(self.QT_KEY)
            self.store.meta_set(self.QT_KEY, {**(d if isinstance(d, dict) else {}), **values})

    def quality_test_begin(self, chat_id, n=10, langs=None):
        """The start of a quality test, no model call: the checks (a story chat with a language, no other test
        running: a friendly error otherwise), the plan (n bosses per language and n quest rounds in the story's
        language, taken in turn), the result reset to "running". The plan for quality_test_run."""
        sid = chat_id if chat_id and (self.store.chat(chat_id) or {}).get("kind") in ("rp", "group") else None
        if not sid:
            raise self.Error("The quality test needs a story chat. Open one first.")
        c = self.prompt.ctx(sid)
        story = Lang.code(c["cards"])
        if not story:
            raise self.Error("This story has no language to learn (Style: target language).")
        try:
            n = max(1, min(self.QT_MAX, int(n)))
        except (TypeError, ValueError):
            raise self.Error("The number of rounds must be a number.")
        have = [story] + (["en"] if story != "en" and Reader.en_on(c) else [])
        langs = [x for x in dict.fromkeys(str(x).strip().lower() for x in langs) if x in have] if langs else have
        if not langs:
            raise self.Error("Those languages are not played in this story.")
        items = [it for _ in range(n) for it in [("boss", x) for x in langs] + [("quest", story)]]
        with self._qt_lock:
            if self._qt is not None:
                raise self.Error("A quality test is running already. Wait for it, or press Stop.")
            if getattr(self, "_bench", None) is not None:
                raise self.Error("The bench is running. Wait for it, or press Stop.")
            self._qt = run = {"stop": threading.Event(), "chat_id": sid}
        self.store.meta_set(self.QT_KEY, {"at": round(time.time(), 1), "n": n, "langs": langs, "chat_id": sid,
                                          "running": True, "stopped": False, "done": 0, "total": len(items), "rows": [],
                                          "summary": {}, "samples": []})
        self._event(sid, {"type": "quality_test", "done": 0, "total": len(items)})
        return {"chat_id": sid, "items": items, "run": run}

    def quality_test(self, chat_id, n=10, langs=None, stop=None):
        """Measure the real model in one go (one Molab session): n bosses per language (the story's, plus English with
        the English track; `langs` chooses among them) and n quest rounds in the story's language. Each is made in the
        background lane, one at a time, and thrown away: never an open boss, an active quest or XP, and its gates are
        counted apart from the reader's quality line. Before each one it waits for the background slot (never during a
        reply; a new turn cancels it and it runs again after that turn). stop, or quality_test_stop, ends it; what was
        done stays. Only one test at a time (a friendly error). Events quality_test {done, total} ({..., finished,
        stopped} at the end). The result, meta learn_quality_test: {"at", "n", "langs", "chat_id", "running",
        "stopped", "done", "total", "rows": [a boss: {"kind": "boss", "lang", "step", "made", "tries", "level"
        (reasons), "options", "match", "solve", "guess" (questions each check took out), "error", "seconds", "gates"};
        a quest round: {"kind": "quest", "lang", "made", "candidates", "picked", "template", "title", "reasons",
        "seconds", "gates"}], "summary": {lang: {"made", "failed", "avg_tries", "avg_seconds", "gates": {name: n},
        "quests": {"rounds", "picked", "template", "none", "avg_candidates", "avg_seconds", "gates"}}}, "samples": [up
        to 3 made bosses per language: {"lang", "from", "text", "tr", "tr_lang", "questions", "reply_prompt"}]}."""
        return self.quality_test_run(self.quality_test_begin(chat_id, n, langs), stop)

    def quality_test_run(self, plan, stop=None):
        """Run a quality test that quality_test_begin started (see quality_test). Returns quality_test_state()."""
        run, sid, total = plan["run"], plan["chat_id"], len(plan["items"])
        rows, samples = [], []
        try:
            for kind, lang in plan["items"]:
                if self.dead or run["stop"].is_set() or (stop is not None and stop.is_set()):
                    break
                row = self._qt_item(sid, kind, lang, run["stop"], stop)
                if row is None:
                    break
                sample = row.pop("sample", None)
                if sample and sum(1 for s in samples if s["lang"] == lang) < self.QT_SAMPLES:
                    samples.append(sample)
                rows.append(row)
                self._qt_save(rows=rows, samples=samples, done=len(rows), summary=self._qt_summary(rows))
                self._event(sid, {"type": "quality_test", "done": len(rows), "total": total})
        finally:
            stopped = len(rows) < total
            self._qt_save(running=False, stopped=stopped, finished=round(time.time(), 1))
            with self._qt_lock:
                self._qt = None
            self._event(sid, {"type": "quality_test", "done": len(rows), "total": total, "finished": True,
                              "stopped": stopped})
        return self.quality_test_state()

    def quality_test_stop(self):
        """Stop the running quality test: the request in flight is cancelled, what was done stays. The test's state
        (no error when none runs)."""
        run = self._qt
        if run:
            run["stop"].set()
        return self.quality_test_state()

    def _qt_item(self, sid, kind, lang, halt, stop=None, make=None, pin=None, test=True):
        """One boss or quest round of the quality test in the background slot, its gates counted apart (this thread's
        gate sink). Its row, or None when the test was stopped. The bench's items come here too: make(sid, c, lang,
        cancel) makes the row (then it gets "runs": the gate runs as [kind, outcome, prompt version]), pin the prompt
        version (BANDIT.pin; None: picked as in play), test the trace's mark ("bench")."""
        e = self.engine
        mine = (halt,) + ((stop,) if stop is not None else ())
        end = time.time() + self.WAIT_LIMIT
        while True:
            if self.dead or e.dead or any(x.is_set() for x in mine):
                return None
            if time.time() > end:
                return {"kind": kind, "lang": lang, "made": False, "error": "The model was busy for too long.",
                        "seconds": 0.0, "gates": {}}
            if e.busy or e.importing or not e.try_bg():
                time.sleep(0.5)
                continue
            cancel = AnyEvent(e.bg_cancel, self.halt, *mine)
            t0 = time.time()
            # this thread's gate counts go to the test, never to the reader's line; its requests are marked as the test's
            with GATES.sink() as sink, BANDIT.pin(pin), LLM_CLIENT.trace(chat_id=sid, test=test, turn=None, mid=None):
                try:
                    c = self.prompt.ctx(sid)
                    row = (make or (self._qt_boss if kind == "boss" else self._qt_quest))(sid, c, lang, cancel)
                except Exception as ex:
                    row = {"kind": kind, "lang": lang, "made": False,
                           "error": str(ex) if isinstance(ex, self.Error) else f"{type(ex).__name__}: {str(ex)[:200]}"}
                finally:
                    e.end_bg()
            if cancel.is_set():
                if self.dead or any(x.is_set() for x in mine):
                    return None
                time.sleep(0.5)  # a new turn took the slot: this one again after it
                continue
            row.update(seconds=round(time.time() - t0, 1), gates=dict(sink))
            if kind == "quest":
                row["reasons"] = sorted(sink)
            if make is not None:
                row["runs"] = [list(x) for x in sink.runs]
            return row

    def _qt_boss(self, sid, c, lang, stop):
        rd, trace = self.reader(lang), {}
        row = {"kind": "boss", "lang": lang, "step": rd["next_band"] or rd["band"]}
        try:
            data = self._boss_make(sid, c, lang, stop, lane=LLM.BACKGROUND, trace=trace)
        except self.Error as ex:
            data, row["error"] = None, str(ex)
        row.update(made=bool(data), **{k: trace.get(k, 0) for k in ("tries", "options", "match", "solve", "guess")},
                   level=list(trace.get("level") or []))
        if data:
            row["sample"] = {"lang": lang, **{k: data.get(k) for k in ("from", "text", "tr", "tr_lang", "questions",
                                                                         "reply_prompt")}}
        return row

    def _qt_quest(self, sid, c, lang, stop):
        info = {}
        fields = self._quest_make(sid, c, lang, stop, LLM.BACKGROUND, info)
        return {"kind": "quest", "lang": lang, "made": bool(fields), "candidates": int(info.get("candidates") or 0),
                "picked": bool(info.get("picked")), "template": bool(info.get("template")),
                "title": (fields or {}).get("title", "")}

    @staticmethod
    def _qt_summary(rows):
        """The quality test's rows per language: bosses made and failed, average tries and seconds, gates; quest rounds
        picked from the model, made from a phrase, none, average candidates and seconds, gates."""
        def avg(xs, nd=1):
            return round(sum(xs) / len(xs), nd) if xs else 0.0

        def gates(rs):
            out = {}
            for r in rs:
                for k, v in (r.get("gates") or {}).items():
                    out[k] = out.get(k, 0) + int(v or 0)
            return out
        out = {}
        for lang in dict.fromkeys(r["lang"] for r in rows):
            bs = [r for r in rows if r["lang"] == lang and r["kind"] == "boss"]
            qs = [r for r in rows if r["lang"] == lang and r["kind"] == "quest"]
            s = {"made": sum(1 for r in bs if r.get("made")), "failed": sum(1 for r in bs if not r.get("made")),
                 "avg_tries": avg([r.get("tries") or 0 for r in bs], 2), "avg_seconds": avg([r.get("seconds") or 0
                                                                                            for r in bs]),
                 "gates": gates(bs)}
            if qs:
                s["quests"] = {"rounds": len(qs), "picked": sum(1 for r in qs if r.get("picked")),
                               "template": sum(1 for r in qs if r.get("template")),
                               "none": sum(1 for r in qs if not r.get("made")),
                               "avg_candidates": avg([r.get("candidates") or 0 for r in qs]),
                               "avg_seconds": avg([r.get("seconds") or 0 for r in qs]), "gates": gates(qs)}
            out[lang] = s
        return out

    # ---------- badges and the whole picture ----------

    def _badge(self, chat_id, bid):
        """Award a badge once (badge event). False when it was there already."""
        row = next((b for b in GAME_BADGES if b[0] == bid), None)
        if not row:
            return False
        with self.store.lock:
            got = self.store.meta_get("learn_badges") or {}
            if bid in got:
                return False
            got[bid] = round(time.time(), 1)
            self.store.meta_set("learn_badges", got)
        self._event(chat_id, {"type": "badge", "id": bid, "title": row[1], "desc": row[2]})
        return True

    def badges(self):
        """Every badge in order: [{"id", "title", "desc", "at": ts or None (not earned yet)}]."""
        got = self.store.meta_get("learn_badges") or {}
        return [{"id": b, "title": t, "desc": d, "at": got.get(b)} for b, t, d in GAME_BADGES]

    def game_state(self, chat_id):
        """The page's game panel: {"chat_id", "on", "lang", "reader", "quests", "chunks", "boss": {"ready", "next_at",
        ...}, "badges", "daily": {"done_today", "due"}, "collection": {"total", "mastered"}, "quality": {gate: count}
        (what the quality gates caught), "bad": [{"kind", "text", "at"}] (what the reader marked bad, the last 20),
        "readers": {lang: reader}, "bosses": {lang: boss status}, "en_on": the English track, "quality_test": the last
        quality test or None, "misses": pattern_misses() (sentences the builder patterns missed), "plan": the reader's
        goals, tiredness and quiz switch (plan_state), "bench": bench_state(), "prompts": the prompt versions
        (BANDIT.view), "tuning": the tuned thresholds (TUNE.view)}. "reader" and "boss" are the story language's."""
        chat = self.store.chat(chat_id) if chat_id else None
        c = self.prompt.ctx(chat_id) if chat else None
        on = bool(c) and Reader.game_on(c)
        lang = (Lang.code(c["cards"]) if c else "") or "de"
        col = self.collection(lang)
        due = len(self.daily(chat_id)["cards"])
        langs = list(dict.fromkeys([lang, "de", "en"]))
        return {"chat_id": chat_id, "on": on, "lang": lang, "reader": self.reader(lang),
                "readers": {x: self.reader(x) for x in langs}, "bosses": {x: self.boss_status(x) for x in langs},
                "en_on": bool(c) and Reader.en_on(c),
                "quests": self.quests(chat_id) if chat else {"active": [], "done": [], "recent": [], "next_at": None,
                                                             "turns": 0},
                "chunks": self.chunks(chat_id) if on else [], "boss": self.boss_status(lang), "badges": self.badges(),
                "daily": {"done_today": self._daily_done_today(), "due": due},
                "collection": {"total": col["total"], "mastered": col["mastered"]}, "quality": self.quality(),
                "bad": [x for x in self.store.meta_get("learn_bad") or [] if isinstance(x, dict)][-self.BAD_KEEP:],
                "quality_test": self.quality_test_state(), "misses": self.pattern_misses(),
                "plan": self.plan_state(chat_id if chat else None), "bench": self.bench_state(),
                "prompts": BANDIT.view(), "tuning": self.tuning_view()}

    def tuning_view(self):
        """The tuned thresholds for Quality checks (TUNE.view with their starts)."""
        return TUNE.view({"boss_cover": self.BOSS_COVER, "story_cover": Reader.COVER})
