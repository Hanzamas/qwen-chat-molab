FAME_SUGGEST = """Decide the fame (pamor) of each character below within their story's surroundings (a campus, for example):
how widely people know them.
Levels: "bintang" (everyone knows them; at most 5 of the {n} characters in this story), "terkenal" (widely known; at most
10), "dikenal di lingkungannya" (known in their class, department, or group), "biasa" (ordinary).
Base it on the role, position, achievements, appearance, and traits on the card; do not invent anything that is not on the card.
Answer ONLY JSON: {{"items": [{{"name": "the name exactly as on the card", "fame": "bintang|terkenal|dikenal di lingkungannya|biasa",
"fame_for": "what they are known for, at most 12 words", "reason": "short reason"}}]}}

{cards}"""

CHOICES_INSTRUCTION = """Make action choices for the player based on the situation at the end of the last answer. Answer ONLY JSON:
{{"problems": [{{"question": "...", "options": ["...", "..."]}}]}}
Rules: {np} problems, {no} options per problem. Each question is {ns} long sentences that explain the situation and its
tension with concrete detail. Each option is {ns} long sentences with an action and its intent or manner, without giving
away the outcome. The kinds of options must vary: social, physical/action, risky, using an item or ability, and one that
moves another character's agenda forward. Specific to the current situation; nothing generic. Language: {lang}. Write each
option as the player's own message, in the first person ("I ...").
Do not repeat or imitate these options:
{recent}"""

TICK_INSTRUCTION = """World time moves forward {span} (from {t0} to {t1}). {why}
Decide what other characters do off-screen during that time and which world events make sense (0-4 events, according to
the GM card; timeline events that fall due must happen). For each event call world_event with the right known_to ('player'
only if the player could know about it). Record changes in characters' location/plans with status_update; minor injuries
improve or heal and moods settle over time (status_update, injuries {{"remove": ...}}). Characters in the same place can
tell each other things or gossip: record it with tell (what they say can be off or a lie; truthful=false). Do not write
narration. When you are finished, answer "done"."""

STATE_CHECK = """State checker. Read the narration of the last answer. Record ONLY what happens in the narration but is not
recorded yet in this turn:
- the time that passed (world_advance), if it is not recorded yet or clearly too little;
- changes in the status of the player and the characters: eating/drinking/sleeping (stats), injuries, items changing hands,
  location, outfit, condition (keadaan) (status_update);
- what the characters present witnessed or heard, the player character included (knowledge_add), and what characters told
  each other (tell);
- new promises, appointments, debts, or mysteries (thread_open), and threads that are resolved (thread_close);
- moods, plans, or activities of characters that have changed or settled compared with the recorded status (status_update);
- changes in how characters feel about each other or about the player because of events in the narration (relationship;
  with kind when the bond itself starts or turns, e.g. they become friends, rivals, lovers);
- new durable facts worth keeping for later chapters: what the player reveals about themselves, a character's secret,
  past, or preference that comes out, an agreement or a decision that changes the story (memory_save; scope story, or
  card with the character's name for a fact about that character, or user for a fact about the player as a person;
  importance 0.9 for what must never be lost). Not passing details, not what the status already holds.
Use only the tools named above.
Already recorded in this turn:
{done}
The state recorded now (do not record it again; do not open threads that already exist):
{now}
Do not repeat what is already recorded and do not guess things that are not in the narration. If nothing needs recording,
answer "done" without calling a tool."""

CONTINUITY_CHECK = """Check the continuity of the last answer against the data below. Flag ONLY clear contradictions:
- knowledge: a character says or uses something that is not on their card, in their memories, or in the common knowledge
  of their place (and that they did not witness in this answer);
- location: a character appears or speaks where the player is while they are somewhere else, and their arrival is not told;
- state: a character who is dead, gone, unconscious, or held acts as if they were not;
- dice: the narration does not follow this turn's dice results;
- voice: a character's way of speaking is far from their example lines.
Do not flag things that are plausible or uncertain. severity: high = the story is now wrong (a dead character acts,
someone knows what they cannot, the dice are ignored); mid = a clear slip the next turns must not repeat; low = minor.
Answer ONLY JSON:
{{"issues": [{{"kind": "knowledge|location|state|dice|voice", "who": "name", "text": "what is wrong", "fix": "what it should be",
"evidence": "the words in the reply", "severity": "low|mid|high"}}]}}

{data}"""

CARD_PROPOSALS = """Compare the character cards in the system prompt with how the story has developed so far. Propose card
changes for things that have really changed and settled: relationships, shifted traits, appearance, goals, secrets that have
come out, age. Not momentary states (those are status). At most 6 proposals. Answer ONLY JSON:
{{"proposals": [{{"card": "character name", "field": "field key in the schema", "value": "the complete new content", "reason": "why"}}]}}
Character card schema: {fields}"""

NEXT_SPEAKER = """Which character would most naturally react next to this turn, given their agenda, position, and what they
know? Options: {names}. Already reacted in this turn: {spoken}. If the turn should go back to the player, answer null.
Answer ONLY JSON: {{"next": "name" or null}}"""

FACTCHECK_CLAIMS = """Check the last answer. List the specific factual claims {kind} in it (dates, numbers, names of
units, weapons, ranks, places, procedures), not the story's fiction. At most 6. Answer ONLY JSON: {{"claims": ["..."]}}"""

FACTCHECK_VERIFY = """Claim: "{claim}"
Source ({source}):
{text}

Is the claim true according to the source? Answer ONLY JSON:
{{"verdict": "true" | "false" | "uncertain", "correction": "short correction if false", "fact": "the correct fact, one sentence"}}"""

LEARN_INSTRUCTION = """Explain the sentence below for a learner of {lang}. Write everything in English. Answer ONLY JSON:
{{"translation": "English translation", "grammar": ["short grammar point in English", "..."],
"vocab": [{{"term": "...", "translation": "English", "note": "short note in English"}}]}}
Sentence: {text}"""

RECALL_QUESTIONS = """From the conversation excerpts below, write {n} questions about specific details (names, numbers, events,
lines) with their answers. Answer ONLY JSON: {{"qa": [{{"q": "...", "a": "..."}}]}}

{text}"""

RECALL_ANSWER = """Memory test (do not use tools; answer only from what you remember). Answer each question briefly; if you do
not know, write "don't know". Answer ONLY JSON: {{"answers": ["...", "..."]}}
{questions}"""


TIME_SKIP_NOTE = ("The player skips time: {label}. Narrate a short transition (1-3 paragraphs): what the player would "
                  "plausibly do during that time and what changes, then stop at the new situation. The system has already "
                  "moved the time forward; do not call world_advance again.")

CHARACTER_GUARD = """Character guard. Check the reply for these, and ONLY clear cases:
- voice: a character speaks far from their card and from how they have sounded so far (word choice, register, length,
  verbal habits). A different mood is not a different voice.
- acts_for_player: the narration decides the player character's words, thoughts, feelings or actions (beyond what the
  player wrote in their message). Describing the result of the player's stated action is fine.
- language: the narration is not in the narration language, or a character speaks a language they would not use.
- knowledge: a character says, hints at or acts on something they could not know: anything on their "does NOT know"
  list below (unless the reply shows them learning it right there), or what happened where they were not.
severity: high = a character is plainly someone else, the reply plays the player's part, or a character reveals or uses
a secret they do not know; mid = a clear slip; low = minor drift. Quote the words that show it in evidence. Answer ONLY JSON:
{"issues": [{"kind": "voice|acts_for_player|language|knowledge", "who": "name", "text": "what is wrong",
"evidence": "quoted words", "fix": "what to do from now on", "severity": "low|mid|high"}]}"""

SOURCE_CHECK = """Source check. This story keeps what is true in several places: the current state (where people are,
their condition, what they carry, how they feel about each other: the newest record), the story book, long-term
memories, and the cards (how the story started); the recent turns show what happened last. Compare them and list ONLY
clear contradictions (one source says X, another says not-X), never gaps or things one source simply leaves out.
When they disagree, this holds: the recent turns and the current state over the story book, the story book over
memories, memories over the cards. The player's stats are counted by the code (the "Player stats" line): they hold over
every other source, so a story book section or a status block in a reply with other numbers is an old copy: report it
once, severity low, fix "remove the numbers from the story book". Answer ONLY JSON:
{"conflicts": [{"who": "name or empty", "text": "what says what (name both sources)", "holds": "state|story book|memory|card|recent turns",
"fix": "what is true now", "severity": "low|mid|high"}]}
severity: high = the next reply would likely go wrong (a dead or absent person, a wrong place, a lost item); mid = a
clear clash; low = a detail."""

CORRECTION = """The player (the author of this story) corrects the story's record, outside the story:
"{text}"
Make the record match it, with the tools, and nothing else: status_update (location, condition, items, outfit, mood,
plans), knowledge_add or tell (who knows what), relationship, thread_open or thread_close, canon_set (the story book),
memory_update or memory_forget (a memory that says otherwise), world_advance only when the correction is about time.
The current record:
{now}
Do not write narration. When the record matches, answer "done"."""

GM_BRIEF = """You plan the next reply for the narrator (the examiner and navigator of a game master). Read the player's
message at the end and the scene. Answer ONLY JSON, short, in English:
{"verdict": "allowed|conditional|not_possible", "why": "one sentence", "steer": "none|consequences|npc|information",
"dice": "what to roll and why, or none", "npcs": ["who reacts"], "beat": "where the scene moves next, one sentence",
"threads": ["#id of an open thread this turn can touch"]}
Never block the player flatly. When the action cannot work as the player intends, steer instead: show its consequences
(the default), let an NPC who is present influence it, or give more information (puzzles, unclear situations). Never
decide the player character's words, thoughts or actions."""

AFK_NOTE = ("The player is away (AFK). Characters in the same scene as the player stay where they are and wait, unless the "
            "time is very long.")


class ContextFull(RuntimeError):
    """The request cannot fit in the context window even after compaction; the message is the turn's error."""


class AnyEvent:
    """Set when any of the given events is set: a stop for one request that the global Stop also ends."""

    def __init__(self, *events):
        self.events = events

    def is_set(self):
        return any(e.is_set() for e in self.events)


class Engine(EngineView):
    IDLE_COMPACT_AT = 0.75
    def __init__(self, emit=None):
        self.store, self.prompt, self.llm, self.tools = STORE, PROMPT, LLM_CLIENT, TOOLS
        self.compactor = Compactor(STORE, PROMPT, LLM_CLIENT, MEM)
        self.mem, self.world, self.cards, self.stories, self.servers = MEM, WORLD, CARDS, STORIES, SERVERS
        self.emit = emit or (lambda kind, payload=None: None)
        self.lock = threading.RLock()
        self.busy = False
        self.stop = threading.Event()
        self.bg_cancel = threading.Event()
        self.queue = []  # (fn, args, queue_text, chat id)
        self.job_chat = 0  # the chat the running job works on (0: none or not chat-bound)
        self.last_used = {}
        self.active_chat = 0
        self.last_activity = time.time()
        self.bg_busy = False
        self.fact_jobs = []
        self.continuity_jobs = []
        self.guard_jobs = []  # (chat id, message id): the character guard's background checks
        self.dedup_at = 0.0   # the last idle memory merge
        self.offscreen_jobs = []  # chats whose off-screen world is due to move (world time passed in play)
        self.compact_backoff = {}  # chat id -> time before which idle compaction is not retried
        self.afk_lock = threading.Lock()
        self.backfilled = False
        self.dead = False
        self.importing = False
        self.player_hooks = []  # fn(chat_id, message_id, typed text) after each player message in a story
        self._reply_end = {}    # story chat id -> when its last reply was written (the answer_ms signal)
        # Re-running a cell makes a new Engine; the old one's idle loop and hooks must not keep working on the
        # same database next to it. The registry lives in sys.modules, which survives cell re-runs.
        reg = sys.modules.setdefault("_qchat_runtime", SimpleNamespace(engines=[]))
        for old in list(reg.engines):
            old.shutdown()
        reg.engines = [self]
        self.store.import_guards.append(self._import_guard)
        self.store.import_hooks.append(self._after_import)
        # QCHAT_IDLE=0 turns the background loop off (tests run several engines against one fake server).
        if os.environ.get("QCHAT_IDLE", "1") != "0":
            self.idle_thread = threading.Thread(target=self._idle_loop, daemon=True)
            self.idle_thread.start()

    # ---------- job runner ----------

    def run(self, fn, *args, queue_text=None, chat=None):
        """Run fn in a worker thread, one job at a time. A send while busy is queued. chat: the chat the job works
        on (default: the first argument when it is a chat id), so deleting that chat can stop and drop its work."""
        if chat is None:
            chat = args[0] if args and isinstance(args[0], int) and not isinstance(args[0], bool) else 0
        with self.lock:
            if self.busy:
                if queue_text is not None:
                    self.queue.append((fn, args, queue_text, chat))
                    self.emit("toast", {"text": f"Queued ({len(self.queue)})."})
                    self.emit("queue", len(self.queue))
                else:
                    self.emit("toast", {"text": "Wait for the reply to finish or click Stop first.", "kind": "warn"})
                return False
            self.busy = True
            self.job_chat = chat
            self.bg_cancel.set()  # inside the lock: a background job claiming its slot now sees the cancel
        self.compactor.cancel.set()
        self.stop.clear()
        threading.Thread(target=self._job, args=(fn, args, chat), daemon=True).start()
        return True

    def _job(self, fn, args, chat=0):
        self.job_chat = chat
        self.emit("busy", True)
        try:
            fn(*args)
        except urllib.error.HTTPError as e:  # side jobs (draft, studio, ...): say why the server refused
            self.emit("toast", {"text": f"The server rejected the request (HTTP {e.code}): "
                                        f"{e.read().decode('utf-8', 'replace')[:400]}", "kind": "error"})
        except Exception as e:
            self.emit("toast", {"text": f"{type(e).__name__}: {e}", "kind": "error"})
        finally:
            self.last_activity = time.time()
            nxt, dropped = None, []
            with self.lock:
                if self.queue and not self.stop.is_set():
                    nxt = self.queue.pop(0)
                else:
                    dropped = [q[2] for q in self.queue if q[2]]
                    self.queue.clear()
                    self.busy = False
                    self.job_chat = 0
            self.emit("queue", len(self.queue))
            if dropped:  # Stop cancels the queue, but the typed text goes back to the composer
                self.emit("compose", "\n\n".join(dropped))
                self.emit("toast", {"text": f"{len(dropped)} queued message(s) cancelled; the text is back in the message box.",
                                    "kind": "warn"})
            if nxt:
                self._job(nxt[0], nxt[1], nxt[3])
            else:
                self.emit("busy", False)

    def cancel_chat(self, chat_id, wait=5.0):
        """A chat is being deleted: drop its queued messages and stop its running job, whichever chat is open.
        Returns False when that job did not end within wait seconds."""
        chat_id = int(chat_id)
        with self.lock:
            before = len(self.queue)
            self.queue[:] = [q for q in self.queue if q[3] != chat_id]
            changed = len(self.queue) != before
        if changed:
            self.emit("queue", len(self.queue))
        if not (self.busy and self.job_chat == chat_id):
            return True
        self.stop_now()
        end = time.time() + wait
        while time.time() < end:
            if not (self.busy and self.job_chat == chat_id):
                return True
            time.sleep(0.05)
        return False

    def try_bg(self):
        """Claim the background slot atomically: one background model job at a time, never during a reply, an
        import or after shutdown. The caller must call end_bg() when done (in a finally)."""
        with self.lock:
            if self.busy or self.bg_busy or self.importing or self.dead:
                return False
            self.bg_busy = True
            self.bg_cancel.clear()
        return True

    def end_bg(self):
        self.bg_busy = False

    def forget_chat(self, chat_id):
        """A chat is being deleted: stop background work and drop everything queued for it. Returns False when
        background work did not stop in time."""
        self.bg_cancel.set()
        self.compactor.cancel.set()
        for _ in range(150):
            if not self.bg_busy:
                break
            time.sleep(0.1)
        self.fact_jobs[:] = [j for j in self.fact_jobs if j[0] != chat_id]
        self.continuity_jobs[:] = [j for j in self.continuity_jobs if j[0] != chat_id]
        self.guard_jobs[:] = [j for j in self.guard_jobs if j[0] != chat_id]
        self.offscreen_jobs[:] = [j for j in self.offscreen_jobs if j != chat_id]
        for d in (self.compact_backoff, self.last_used):
            d.pop(chat_id, None)
        if self.active_chat == chat_id:
            self.active_chat = 0
        return not self.bg_busy

    def stop_now(self):
        self.stop.set()
        self.compactor.cancel.set()
        self.bg_cancel.set()

    def shutdown(self):
        """Retire this engine (a newer one took over): stop its work and its background loop."""
        self.dead = True
        self.stop_now()
        for lst, fn in ((self.store.import_guards, self._import_guard), (self.store.import_hooks, self._after_import)):
            if fn in lst:
                lst.remove(fn)

    def _import_guard(self):
        """Loading or restoring a database while a reply is written would put it into another chat of the new file."""
        if self.busy:
            raise RuntimeError("Wait for the reply to finish (or click Stop) before loading a database.")
        self.importing = True
        self.bg_cancel.set()
        self.compactor.cancel.set()
        for _ in range(150):
            if not self.bg_busy:
                return
            time.sleep(0.1)
        self.importing = False
        raise RuntimeError("A background task is still running. Try again in a moment.")

    def _after_import(self, ok):
        if ok:
            with self.lock:
                self.queue.clear()
            self.fact_jobs.clear()
            self.continuity_jobs.clear()
            self.guard_jobs.clear()
            self.last_used.clear()
            self.active_chat = 0
            EMB.reset()
            EMB._model = None      # the loaded database may have been embedded by another model
            self.backfilled = False  # and its rows have no vectors yet: backfill on the next idle tick
        self.importing = False

    # ---------- chats and stories ----------

    def new_chat(self, kind="chat", title=None, story_id=None, settings=None):
        defaults = {"thinking": None, "length": None, "fact_mode": "latar", "group_mode": "narrator"}
        cid = self.store.new_chat(title or {"studio": "Studio", "rp": "New story", "group": "New group"}.get(kind, "New chat"),
                                  kind, story_id, {**defaults, **(settings or {})})
        self.emit("chats")
        return cid

    def start_story(self, card_ids, title=None, greeting_index=0, from_chat=None):  # noqa: C901
        """New story + RP chat from cards, with the chosen opening as the first message."""
        sc = self.cards.get(card_ids.get("scenario")) if card_ids.get("scenario") else None
        chars = card_ids.get("character") or []
        first_char = self.cards.get(chars[0]) if chars else None
        title = title or (sc["name"] if sc else (first_char["name"] if first_char else "New story"))
        for role in ("style", "gm"):
            if not card_ids.get(role):
                row = self.store.one("SELECT id FROM cards WHERE type = ? ORDER BY id LIMIT 1", (role,))
                card_ids[role] = row["id"] if row else None
        sid = self.stories.create(title, card_ids)
        kind = "group" if len(chars) > 1 else "rp"
        chat_id = self.new_chat(kind, title, sid)
        self.store.chat_settings(chat_id, world_sync=time.time())
        if sc and str(sc["data"].get("start_location") or "").strip():
            self.world.add_event(chat_id, None, "player", "location", sc["data"]["start_location"].strip(), "set", "awal skenario")
        opening = ""
        if sc and sc["data"].get("opening"):
            opening = sc["data"]["opening"]
        elif first_char:
            greet = first_char["data"].get("greetings") or []
            if greet:
                opening = greet[min(greeting_index, len(greet) - 1)]
        if opening:
            persona = self.cards.get(card_ids["persona"]) if card_ids.get("persona") else None
            opening = TXT.macros(opening, char=(first_char or {}).get("name", ""), user=(persona or {}).get("name") or "you")
            self.store.add_message(chat_id, None, "assistant", opening, meta={"opening": True})
        self.emit("chats")
        return chat_id

    def continue_in_new_chat(self, chat_id):
        """Same story, fresh chat: chronicle + last turns carried over, status replayed as the new base."""
        old = self.store.chat(chat_id)
        path = self.store.path(chat_id)
        ids = [m["id"] for m in path]
        st = self.world.state(chat_id, ids)
        keep = {k: v for k, v in old["settings"].items() if k not in ("source_turn", "bench")}  # its own counters, fresh
        new = self.new_chat(old["kind"], f"{old['title']} (continued)", old.get("story_id"),
                            {**keep, "continued_from": chat_id, "continued_head": old["head_id"]})
        for s in self.prompt.summaries_on_path(chat_id, ids):
            self.store.x("INSERT INTO summaries (chat_id, node_id, from_id, level, text, core, created) VALUES (?, 0, 0, ?, ?, ?, ?)",
                         (new, s["level"], s["text"], s["core"], time.time()))
        users = [i for i, m in enumerate(path) if m["role"] == "user" and not m["ooc"]]
        start = users[-3] if len(users) >= 3 else 0
        recap = []
        for m in path[start:]:
            if m["role"] in ("user", "assistant") and m["content"].strip():
                recap.append(("Player" if m["role"] == "user" else "Narrator") + ": " + m["content"])
        intro = ("Last scene from the previous chat:\n\n" + "\n\n".join(recap))[:60000]
        # The chronicle hangs on a root node; the recap follows it, so the recap stays in the history.
        root = self.store.add_message(new, None, "assistant", f"(Continued from the chat \"{old['title']}\".)",
                                      meta={"carry_over": True})
        self.store.x("UPDATE summaries SET node_id = ?, from_id = ? WHERE chat_id = ? AND node_id = 0", (root, root, new))
        last = self.store.add_message(new, root, "assistant", intro, meta={"carry_over": True})
        self._carry_state(chat_id, new, root, set(ids), old.get("story_id"))
        NOTES.carry(chat_id, path, new, last)  # what the checkers asked of the next turns still holds there
        self.world.add_event(new, None, "world", "time", st["time"].strftime("%Y-%m-%d %H:%M"), "set", "lanjutan")
        for s in st["stats"]:
            self.world.add_event(new, None, "player", s["key"], s["value"], "set", "lanjutan")
        for subject, fields in st["status"].items():
            for k, v in fields.items():
                self.world.add_event(new, None, subject, k, v, "set", "lanjutan")
        self.emit("chats")
        return new

    def _carry_state(self, old_id, new_id, root, vis, story_id):
        """Copy the old chat's state onto the new chat's root message: story book changes, what the characters know,
        open threads, relationships, memories made in that chat. The new chat then no longer depends on the old one
        (deleting or rerolling it changes nothing here)."""
        s, now = self.store, time.time()
        story = self.stories.get(story_id) if story_id else None
        if story:
            base = story["data"]["canon"]
            cur = self.stories.canon(story_id, vis, old_id)
            for sec in set(base) | set(cur):
                if base.get(sec) != cur.get(sec):
                    s.x("INSERT INTO canon_log (story_id, chat_id, message_id, section, text, created) VALUES (?, ?, ?, ?, ?, ?)",
                        (story_id, new_id, root, sec, cur.get(sec, ""), now))
        for r in KNOW._rows(old_id):
            kid = s.x("INSERT INTO knowledge (chat_id, message_id, holder, text, kind, source, source_who, truth, importance, "
                      "world_time, created) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                      (new_id, root, r["holder"], r["text"], r["kind"], r["source"], r["source_who"], r["truth"],
                       r["importance"], r["world_time"], r["created"]))
            EMB.enqueue("know", kid, r["text"])
        for t in THREADS.list(old_id):
            s.x("INSERT INTO threads (story_id, chat_id, message_id, kind, title, text, who, due, opened_at, created) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (t["story_id"], new_id, root, t["kind"], t["title"], t["text"], t["who"],
                                                          t["due"], t["opened_at"], t["created"]))
        for (a, b), v in RELATIONS.scores(old_id).items():
            if v["score"] or v.get("kind"):
                s.x("INSERT INTO relations_log (chat_id, message_id, a, b, delta, reason, world_time, created, kind) "
                    "VALUES (?, ?, ?, ?, ?, ?, '', ?, ?)", (new_id, root, a, b, v["score"], v["last"], now, v.get("kind") or ""))
        ctx = {"visible": vis, "chat_id": old_id, "story_id": story_id}
        rows = s.q("SELECT * FROM memories WHERE kind != 'summary_core' AND ((scope = 'story' AND story_id = ?) "
                   "OR (scope = 'chat' AND chat_id = ?))", (story_id or -1, old_id))
        shown = {r["id"] for r in self.mem._resolve(rows, ctx)}
        for r in self.mem._resolve(rows, ctx):
            if r["scope"] == "story" and not r["message_id"]:
                continue  # made outside any turn: already counts in every chat of the story
            mid = s.x("INSERT INTO memories (scope, card_id, story_id, chat_id, kind, text, created, updated, message_id, importance) "
                      "VALUES (?, NULL, ?, ?, ?, ?, ?, ?, ?, ?)",
                      (r["scope"], r["story_id"], new_id if r["scope"] == "chat" else None, r["kind"], r["text"], r["created"],
                       now, root, r.get("importance", 0.5)))
            self.mem.emb.enqueue("mem", mid, r["text"])
        for r in rows:  # story memories the old chat forgot stay forgotten here
            if r["scope"] == "story" and not r["message_id"] and r["id"] not in shown:
                s.x("INSERT INTO memory_log (memory_id, action, before, chat_id, created, message_id) VALUES (?, 'hide', ?, ?, ?, ?)",
                    (r["id"], json.dumps(dict(r)), new_id, now, root))
                s.x("UPDATE memories SET forgotten_at = ? WHERE id = ? AND forgotten_at IS NULL", (root, r["id"]))

    # ---------- sending ----------

    def send(self, chat_id, text, files=None, kind=None, inserted=None):
        """inserted: text the reader put in from suggestions or phrase chips (kept in the message's meta; the learning
        pack does not count those words as the reader's own)."""
        parsed = TXT.parse_input(text)
        if not chat_id or not self.store.chat(chat_id):
            chat_id = self.new_chat(kind or "chat", (text or "New chat")[:60])
            self.emit("select", chat_id)
        self.active_chat = chat_id
        if parsed["kind"] == "slash":
            return self.slash(chat_id, parsed["cmd"], parsed["arg"])
        m = re.match(r"^\s*ubah\s*:\s*(.+)$", parsed.get("text", ""), re.S | re.I)
        if parsed["kind"] == "ooc" and m and (self.store.chat(chat_id) or {}).get("kind") in ("rp", "group"):
            return self.slash(chat_id, "studio", m.group(1).strip())
        ins = [re.sub(r"\s+", " ", str(x)).strip()[:500] for x in (inserted or []) if isinstance(x, str) and x.strip()][:20]
        end = self._reply_end.pop(chat_id, None)  # the reader answers the last reply: how long they took (a signal)
        if end is not None and parsed["kind"] != "ooc":
            parsed["answer_ms"] = max(0, round((time.time() - end) * 1000))
        return self.run(self._send, chat_id, parsed, files or [], ins, queue_text=text)

    def slash(self, chat_id, cmd, arg):
        head = (self.store.chat(chat_id) or {}).get("head_id")
        if cmd == "note":
            self.store.chat_settings(chat_id, note=arg)
            self.emit("toast", {"text": "Author's note saved." if arg else "Author's note removed."})
            self.emit("settings", chat_id)
        elif cmd == "reroll" and head:
            self.reroll(chat_id, head)
        elif cmd == "continue" and head:
            self.continue_msg(chat_id, head)
        elif cmd in ("bab", "chapter"):
            if head:
                self.store.x("INSERT INTO chapters (chat_id, message_id, title, created) VALUES (?, ?, ?, ?)",
                             (chat_id, head, arg or "New chapter", time.time()))
                self.emit("history", chat_id)
        elif cmd in ("ingat", "remember"):
            rows = self.mem.search(arg, self.mem.ctx_of(chat_id), limit=10, kinds=("fact", "summary_core"))
            self.emit("toast", {"text": "\n".join(f"#{r['id']} {r['text'][:160]}" for r in rows) or "No matching memory.",
                                "long": True})
        elif cmd == "impersonate":
            self.run(self._impersonate, chat_id, arg)
        elif cmd == "studio":
            self.run(self._studio_change, chat_id, arg)
        elif cmd in ("cek", "check") and head:
            self.run(self._fact_check, chat_id, head, True)
        elif cmd in ("koreksi", "fix", "correct"):
            if not arg:
                self.emit("toast", {"text": "Write what is true after /koreksi, e.g. /koreksi Lotte still has the key.",
                                    "kind": "warn"})
            elif (self.store.chat(chat_id) or {}).get("kind") not in ("rp", "group"):
                self.emit("toast", {"text": "Corrections are for story chats.", "kind": "warn"})
            else:
                self.run(self._correct_world, chat_id, arg)
        return chat_id

    @traced("player_fix")
    def _correct_world(self, chat_id, text):
        """/koreksi: the player says what is true. It holds on this branch from the last turn on: a note every narrator
        turn reads for a while (high, ttl 8) and a memory recall finds later, both on the turn's player message (so a
        reroll of the wrong reply still reads them), and the record (status, who knows what, threads, story book,
        memories) brought in line on the reply by a small tool request (after the reply's own changes, so it wins
        there; a reroll drops it with the reply and the note tells the new one). Returns what was recorded."""
        c = self.prompt.ctx(chat_id)
        path = self.store.path(chat_id)
        anchor = next((m["id"] for m in reversed(path) if m["role"] == "assistant"), None)
        if not anchor:
            self.emit("toast", {"text": "There is no reply to correct yet.", "kind": "warn"})
            return []
        text = " ".join(str(text).split())[:600]
        turn = (self._turn_user(chat_id, anchor) or {}).get("id") or anchor  # the opening reply has no player message
        hits = self.mem.search(text, self.mem.ctx_of(chat_id), limit=6)  # before saving: the correction is no clash
        NOTES.add(chat_id, turn, "user", "correction", f"The player corrected the story: {text}", "high", "", "",
                  "This is true now; the story follows it.", ttl=8)
        self.mem.save(f"Player's correction: {text}", "chat", self.mem.ctx_of(chat_id), message_id=turn, importance=0.9)
        ids = [m["id"] for m in self.store.path(chat_id, head=anchor)]
        st = self.world.state(chat_id, ids)
        now = [f"Time {st['time_text']}"]
        if st["status"]:
            now.append("Status: " + json.dumps(st["status"], ensure_ascii=False)[:3000])
        rel = [f"{a} -> {b}: {Relations.word(v['score'])}{' [' + v['kind'] + ']' if v.get('kind') else ''}"
               for (a, b), v in RELATIONS.scores(chat_id).items()]
        if rel:
            now.append("Relationships: " + "; ".join(rel[:20]))
        threads = THREADS.list(chat_id, now=st["time"])
        if threads:
            now.append("Open threads:\n" + "\n".join(THREADS.line(r) for r in threads[:12]))
        if hits:
            now.append("Memories that may disagree:\n" + "\n".join(f"- (#{r['id']}) {r['text'][:300]}" for r in hits))
        names = {"world_advance", "status_update", "knowledge_add", "tell", "thread_open", "thread_close", "relationship",
                 "canon_set", "memory_update", "memory_forget"}
        msgs = self.prompt.side(chat_id, CORRECTION.format(text=text, now="\n".join(now)),
                                path=self.store.path(chat_id, head=anchor))
        tools, kw, recorded = self.tools.specs(c), self.prompt.side_kwargs(c), []
        retried, extra_room = False, 0
        self.emit("live", {"active": True, "content": "", "phase": "Correcting the record…", "reasoning": "", "tools": [],
                           "chat_id": chat_id})
        try:
            for _ in range(3):
                acc = self.llm.chat(msgs, tools=tools, kwargs=kw, sampling={"temperature": 0.2},
                                    max_tokens=3000 + self.prompt.think_budget(c, kw) + extra_room, stop=self.stop)
                got = [v for _, v in sorted(acc["calls"].items())]
                if not got and acc["finish"] == "length" and kw.get("enable_thinking", True) and not retried:
                    retried = True  # thinking used up the budget: once more, same thinking, more room
                    extra_room += self.prompt.think_budget(c, kw)
                    continue
                if not got or self.stop.is_set() or acc["finish"] == "stopped":
                    break
                msgs.append({"role": "assistant", "content": acc["content"], "tool_calls": [
                    {"id": cl["id"] or f"k{i}", "type": "function", "function": {"name": cl["name"], "arguments": cl["arguments"] or "{}"}}
                    for i, cl in enumerate(got)]})
                for i, cl in enumerate(got):
                    res, failed, _ = self.tools.call(chat_id, anchor, cl["name"], cl["arguments"], allowed=names)
                    msgs.append({"role": "tool", "tool_call_id": cl["id"] or f"k{i}", "content": res})
                    if not failed:
                        recorded.append(f"{cl['name']}: {(cl['arguments'] or '')[:200]}")
        finally:
            self.emit("live", {})
        self.store.side_log("correction", {"text": text, "recorded": recorded,
                                           "transcript": [x for x in msgs if x["role"] in ("assistant", "tool")]}, chat_id, anchor)
        self.emit("history", chat_id)
        self.emit("toast", {"text": f"Correction saved ({len(recorded)} record change(s)). The next turns follow it."})
        return recorded

    SOURCE_EVERY = 10  # player turns between two source checks of a chat (idle time only)

    @traced("sources")
    def _source_check(self, chat_id, announce=False, stop=None):
        """The archivist compares the story's sources of truth (current state, story book, memories, cards, recent
        turns) and puts the clashes on the board as source_conflict notes, each saying which source holds (the order
        the narrator is told too). Runs in idle time every SOURCE_EVERY player turns, or now from the board (announce:
        a toast with the result). Returns the conflicts."""
        stop = stop or (self.stop if announce else self.bg_cancel)
        c = self.prompt.ctx(chat_id)
        if c["kind"] not in ("rp", "group"):
            return []
        path = self.store.path(chat_id)
        last = next((m for m in reversed(path) if m["role"] == "assistant" and (m["content"] or "").strip()
                     and not m.get("ooc")), None)
        if not last:
            return []
        ids = [m["id"] for m in path]
        st = self.world.state(chat_id, ids)
        data = [f"Current state (time {st['time_text']}): " + json.dumps(st["status"], ensure_ascii=False)[:4000]]
        if st["stats"]:
            data.append("Player stats: " + ", ".join(f"{s['label']} {s['value']:g}" for s in st["stats"]))
        rel = [f"{a} -> {b}: {Relations.word(v['score'])}{' [' + v['kind'] + ']' if v.get('kind') else ''}"
               for (a, b), v in RELATIONS.scores(chat_id).items()]
        if rel:
            data.append("Relationships now: " + "; ".join(rel[:20]))
        sid = (c["story"] or {}).get("id")
        if sid:
            canon = self.stories.canon(sid, set(ids), chat_id)
            if canon:
                data.append("Story book:\n" + "\n".join(f"- {k}: {str(v)[:500]}" for k, v in list(canon.items())[:20]))
        mems = self.mem.search(last["content"][-2000:], self.mem.ctx_of(chat_id), limit=12, kinds=("fact",))
        if mems:
            data.append("Memories:\n" + "\n".join(f"- (#{r['id']}) {r['text'][:300]}" for r in mems))
        msgs = self.prompt.audit_msgs(chat_id, SOURCE_CHECK, path, reply=last["content"], data="\n\n".join(data),
                                      label="The scene now (the last reply)")
        got, acc = None, None
        for attempt in range(2):
            kw = self.prompt.side_kwargs(c, retry=attempt > 0)
            acc = self.llm.complete(msgs, kwargs=kw, sampling={"temperature": 0.2},
                                    max_tokens=3000 + self.prompt.think_budget(c, kw), stop=stop)
            if acc["finish"] == "stopped" or stop.is_set():
                return []
            got = self._json(acc["content"])
            if got is not None:
                break
        out = []
        for i in (got or {}).get("conflicts") or []:
            if not isinstance(i, dict) or not str(i.get("text", "")).strip():
                continue
            holds = str(i.get("holds") or "").strip()[:40]
            item = {"who": str(i.get("who") or "")[:80], "text": str(i["text"])[:400], "holds": holds,
                    "fix": str(i.get("fix") or "")[:300], "severity": Notes.severity(i.get("severity"), "mid")}
            if self.store.msg(last["id"]):
                NOTES.add(chat_id, last["id"], "archivist", "source_conflict", item["text"], item["severity"], item["who"],
                          "", (item["fix"] + (f" ({holds} holds)" if holds else "")).strip(), ttl=6)
            out.append(item)
        self.store.side_log("sources", {"conflicts": out}, chat_id, last["id"])
        self.emit("history", chat_id)
        if announce:
            self.emit("toast", {"text": f"Source check: {len(out)} clash(es), on the story board." if out else
                                "Source check: the sources agree."})
        return out

    def _player_turns(self, path):
        return sum(1 for m in path if m["role"] == "user" and not m.get("ooc"))

    def _player_turn_count(self, chat_id):
        """Player turns on the chat's path, counted in the database (the idle loop asks every half minute)."""
        ids, n = self.store.path_ids(chat_id), 0
        for i in range(0, len(ids), 500):
            part = ids[i:i + 500]
            n += self.store.one(f"SELECT COUNT(*) AS n FROM messages WHERE id IN ({','.join('?' * len(part))}) "
                                "AND role = 'user' AND ooc = 0", part)["n"]
        return n

    def _send(self, chat_id, parsed, files, inserted=None):
        blocks, media, notes = Files.process(files)
        text = parsed["text"]
        full = "\n\n".join([text] + blocks).strip()
        chat = self.store.chat(chat_id)
        meta = {"typed": text, "notes": notes,
                "attachments": [{"name": a["name"], "kind": a["kind"]} for a in media]}
        if inserted:
            meta["inserted"] = list(inserted)
        mention = re.match(r"^@(\S+)\s", text or "")
        if mention and chat["kind"] == "group":
            self.store.chat_settings(chat_id, speaker=mention.group(1))
        uid = self.store.add_message(chat_id, chat["head_id"], "user", full, meta=meta, ooc=parsed["kind"] == "ooc", media=media)
        if parsed.get("answer_ms") is not None and chat["kind"] in ("rp", "group"):
            self._signal(lambda: SIGNALS.add("answer_ms", f"m:{uid}", parsed["answer_ms"], chat_id, TXT.lang_of(text)))
        self.emit("history", chat_id)
        extra = []
        if chat["kind"] in ("rp", "group") and parsed["kind"] != "ooc":
            if not chat["settings"].get("bench"):  # a test chat's scripted lines are not the reader's writing
                self._player_wrote(chat_id, uid, text)
            extra += self._catch_up(chat_id, uid)
            if self.stop.is_set():
                return
        pending = len(full) // 3 + 1500 * len(media)
        if chat["settings"].get("bench"):  # a test chat: its gates count in a sink, its requests are traced as a test
            with GATES.sink(), LLM_CLIENT.trace(test="bench"):
                self._respond(chat_id, extra=extra, pending_estimate=pending)
            return
        self._respond(chat_id, extra=extra, pending_estimate=pending)

    def _player_wrote(self, chat_id, uid, text):
        """A player message in a story: the hooks (the learning pack's corrections) look at it in their own threads."""
        for fn in list(self.player_hooks):
            try:
                fn(chat_id, uid, text)
            except Exception:
                pass

    def _catch_up(self, chat_id, uid):
        """AFK: advance the world clock by the real time that passed (GM scale) and let the world act."""
        c = self.prompt.ctx(chat_id)
        gm = self.prompt.gm(c)
        try:
            scale = float(gm.get("afk_scale") or 0)
        except ValueError:
            scale = 0
        with self.afk_lock:  # the idle tick advances AFK time too: one of them takes each span
            sync = (self.store.chat(chat_id) or {}).get("settings", {}).get("world_sync") or time.time()
            minutes = int((time.time() - sync) / 60 * scale)
            self.store.chat_settings(chat_id, world_sync=time.time())
            if minutes < 30:
                return []
            minutes = min(minutes, 60 * 24 * 30)
            ids = self.store.path_ids(chat_id)
            t0 = self.world.state(chat_id, ids)["time"]
            before = self.world.last_event_id(chat_id)
            self.world.advance(chat_id, uid, minutes, "AFK")
        self._tick(chat_id, t0, minutes, AFK_NOTE, head=uid, stop=self.stop)
        self._offscreen_done(chat_id, t0 + timedelta(minutes=minutes))
        self._away_notice(chat_id, before, minutes)
        return [f"The player is back after {World.fmt_span(minutes)} of world time. What happened meanwhile is above."]

    def _away_notice(self, chat_id, before_id, minutes):
        events = self.world.events_after(chat_id, before_id)
        text = f"While you were away ({World.fmt_span(minutes)} of world time): " + (
            " · ".join(e["text"] for e in events[:6]) if events else "no news reached you.")
        self.emit("notice", {"chat_id": chat_id, "text": text})

    # ---------- the turn ----------

    # Calls that only record what the narration already says: after them the turn needs no further round.
    RECORDING_TOOLS = {"world_advance", "status_update", "knowledge_add", "tell", "relationship", "thread_open", "thread_close",
                       "canon_set", "memory_save", "memory_update", "memory_forget", "world_event", "fact_save"}
    MAX_CALLS_ROUND, MAX_CALLS_TURN = 10, 20
    GARBLED = {"runaway": "text repeating itself", "leak": "tool calls written as text", "tools": "too many tool calls"}

    def _turn(self, chat_id, *args, **kw):
        """One reply (_turn_body), traced: every model request made for it carries the chat, the turn's id and its try
        (a second try after a broken or empty reply, or a rewrite, is a later try of the same turn), and the reply's
        message id once it is known. Returns the error, if any."""
        cur = self.llm.trace_now() if hasattr(self.llm, "trace_now") else {}
        nested = bool(cur.get("turn")) and cur.get("chat_id") == chat_id
        turn = cur["turn"] if nested else "t" + secrets.token_hex(5)
        attempt = int(cur.get("try") or 1) + 1 if nested else 1
        if not nested:
            self._reply_end.pop(chat_id, None)  # a new reply is on its way: the reader no longer answers the last one
        if not hasattr(self.llm, "trace"):
            return self._turn_body(chat_id, *args, **kw)
        with self.llm.trace(kind=None, chat_id=chat_id, mid=None, turn=turn, try_=attempt, run=None, by=None):
            return self._turn_body(chat_id, *args, **kw)

    def _trace_turn(self, gates=None, reasons=(), mid=None, **more):
        """The trace of this try of the turn: its story requests get what the checks found (gates, reasons, ok, ...);
        mid: the reply's message id, on the turn's requests and on those still to come. Never raises."""
        try:
            fr = self.llm.trace_frame()
            if fr is None:
                return
            f = self.llm.trace_now()
            if mid:
                fr.set(mid=mid)
                TRACE.set_turn_mid(f.get("turn"), mid)
            if gates is not None:
                rids = fr.ids(("story", "chat"), int(f.get("try") or 1))
                TRACE.annotate(rids, gates=list(gates), reasons=list(reasons), **more)
        except Exception:
            pass

    def _turn_body(self, chat_id, extra=None, pending_estimate=0, length_override=None, group_note=True, also=None,
                   seg_after=False, speaker=None, no_time=False, safe=False, focus=None, think_off=False):
        """One reply. also: lines for every round of this turn, not stored (a group speaker, a correction).
        seg_after: a group round's later speaker; its checks cover only its own part. focus: the @Name a group turn
        centres on, once taken from the chat settings (None: take it now). think_off: the second try after an empty
        reply; thinking stays at the chat's level, the reply gets another thinking budget of room. Returns the error,
        if any."""
        if not self.servers.ready():
            raise RuntimeError("The model server is not READY yet. Click Start and wait for READY.")
        c = self.prompt.ctx(chat_id)
        tools = self.tools.specs(c)
        allowed = {t["function"]["name"] for t in tools}
        # The turn writes under its own head. Re-reading chats.head_id would follow the UI to another branch.
        turn = {"head": (self.store.chat(chat_id) or {}).get("head_id"), "ooc": False, "replies": []}
        seg = turn["head"] if seg_after else None
        start_head, extra_in, also_in = turn["head"], list(extra or []), list(also or [])  # for a rollback
        hm = self.store.msg(turn["head"]) if turn["head"] else None
        if hm and hm["role"] == "user":
            turn["ooc"] = bool(hm["ooc"]) and c["kind"] in ("rp", "group")
            skip = (hm["meta"] or {}).get("time_skip")
            if skip:  # also on a reroll of a time skip
                also = list(also or []) + [TIME_SKIP_NOTE.format(label=skip)]
                length_override, no_time = False, True
        live = {"active": True, "content": "", "reasoning": "", "tools": [], "phase": "", "chat_id": chat_id,
                "thinking": False}
        self.emit("live", live)

        def phase(msg):
            live["phase"] = msg
            self.emit("live", live)

        def add(role, *args, **kw):
            if role == "assistant" and turn["ooc"]:
                kw.setdefault("ooc", True)  # an OOC answer is never read back as narration
            mid = self.store.add_message(chat_id, turn["head"], role, *args, **kw)
            turn["head"] = mid
            if role == "assistant":
                turn["replies"].append(mid)
            return mid

        t0 = time.time()
        totals = {"tokens": 0, "think_s": 0.0, "tools": 0, "gen_s": 0.0}
        usage, final_id, used_info = {}, None, {}
        extra = list(extra or [])
        if c["kind"] == "group" and group_note and not turn["ooc"]:
            if focus is None:  # taken once: a retry or a rewrite of this turn gets it passed along
                focus = self._take_speaker(chat_id, c)
            extra.append(self._group_note(c, focus))
        # Thinking is never turned off, not even for the retry after an empty reply (the player's rule).
        kw_main = self.prompt.kwargs(c)
        avoid = c["settings"].get("avoid") or []
        if avoid and not turn["ooc"]:
            extra.append("Avoid these phrases that keep coming back: " + "; ".join(f'"{p}"' for p in avoid[:8]))
        fix = c["settings"].get("lang_fix") or {}
        if fix.get("text") and not turn["ooc"]:
            extra.append(fix["text"])
        openers = c["settings"].get("openers") or []
        if openers and not turn["ooc"]:
            extra.append("Vary how replies open. The last replies started with the same pattern as before ("
                         + ", ".join(f'"{o["text"]}…"' for o in openers[-3:]) + "). Start this turn a different way.")
        head_msg = self.store.msg(turn["head"]) if turn["head"] else None
        if not turn["ooc"] and c["kind"] in ("rp", "group") and not seg_after and (head_msg or {}).get("role") == "user":
            # (a later speaker of a group round, or Continue after a tool call, resends the block this turn stored
            # with the player's message, which holds the notes and the plan already)
            board = NOTES.open(chat_id, self.store.path(chat_id, head=turn["head"]))
            if board:
                # the checkers' findings about the last replies: followed from now on, not a rewrite (redirect)
                extra.append("Notes from the story checkers about the last replies (follow them from now on; never mention "
                             "them in the story):\n" + "\n".join(NOTES.line(r) for r in board))
            plan = self._turn_plan(chat_id, c, turn["head"], reuse=getattr(self, "_rewriting", False) or safe or think_off)
            if plan:
                extra.append(plan)
        error, state, acc = None, None, None
        seen_calls, fails_in_row = {}, 0
        garbled, prev_round = None, None
        sampling = self.prompt.sampling(c)
        boost = c["settings"].get("rep_boost") or {}
        if boost.get("left", 0) > 0 and not turn["ooc"] and not safe:
            # the last replies repeated themselves (code-measured): for a turn or two, sequences already in the context
            # cost more. llama.cpp has DRY for that (it leaves single words alone, so no language mixing); vLLM gets a
            # small presence penalty on top.
            if (c["preset"] or {}).get("backend") == "llama":
                sampling = {**sampling, "dry_multiplier": 0.8, "dry_base": 1.75, "dry_allowed_length": 2}
            else:
                sampling = {**sampling, "presence_penalty": min(0.8, float(sampling.get("presence_penalty") or 0) + 0.2)}
        if safe:  # the second try after a broken reply: calmer sampling, repetition discouraged
            sampling = {**sampling, "temperature": min(float(sampling.get("temperature") or 1.0), 0.7), "frequency_penalty": 0.4}
        try:
            want = c["settings"].get("max_tokens") or self._default_max_tokens(c)
            if think_off:  # the retry after an empty reply: the same thinking, with room for it and the answer
                want += self.prompt.think_budget(c, kw_main)
            _round = -1
            while True:
                _round += 1

                def build_round(_round=_round):
                    path = self.store.path(chat_id, head=turn["head"])
                    msgs, used_round = self.prompt.build(chat_id, path, extra=extra if _round == 0 else None, also=also,
                                                         length=length_override)
                    if _round == 0 and used_round.get("note") and path and path[-1]["role"] == "user":
                        # keep the exact temporary block of this turn with the user message (later rounds resend it)
                        with self.store.lock:  # read again: a correction may have been stored on it meanwhile
                            um = self.store.msg(path[-1]["id"]) or path[-1]
                            self.store.update_message(um["id"], meta={**um["meta"], "ephemeral": used_round["note"]})
                    return msgs, used_round

                msgs, used_round = build_round()
                # Round 0's note is new; later rounds resend the stored one, which the compactor's measure counts.
                added = "\n\n".join(([used_round.get("note") or ""] if _round == 0 else []) + list(also or []))
                # Many rounds of tool results can fill the context: every round is measured and compacted if needed.
                msgs, max_tokens, rebuilt = self._fit(chat_id, c, tools, kw_main, msgs, build_round, want, phase, added,
                                                      pending_estimate if _round == 0 else 0)
                if rebuilt:
                    msgs, used_round = rebuilt
                if _round == 0:
                    used_info = {**used_round, "no_time": no_time}
                base_c, base_r = live["content"], live["reasoning"]
                state = {"mid": None, "saved": 0.0, "checked": 0.0}
                round_stop = threading.Event()

                def on_delta(acc, base_c=base_c, base_r=base_r, state=state, round_stop=round_stop):
                    live["content"] = base_c + ("\n\n" if base_c and acc["content"] else "") + acc["content"]
                    live["reasoning"] = base_r + ("\n\n" if base_r and acc["reasoning"] else "") + acc["reasoning"]
                    live["thinking"] = bool(acc["reasoning"]) and not acc["content"] and not acc["calls"]
                    self.emit("live", live)
                    now = time.time()
                    if now - state["checked"] > 1.0:  # a reply that loops is cut off at once, not after thousands of tokens
                        state["checked"] = now
                        if TXT.runaway(acc["content"]) or TXT.runaway(acc["reasoning"]):
                            state["bad"] = "runaway"
                            round_stop.set()
                    if now - state["saved"] > 3:
                        state["saved"] = now
                        if state["mid"] is None:
                            state["mid"] = add("assistant", acc["content"], acc["reasoning"], status="partial")
                        else:
                            self.store.update_message(state["mid"], content=acc["content"], reasoning=acc["reasoning"])

                # After many failed tool calls in a row the model must answer with what it has.
                force_answer = fails_in_row >= 6
                with self.llm.trace(kind="story" if c["kind"] in ("rp", "group") else "chat"):
                    acc = self.llm.chat(msgs, tools=tools, kwargs=kw_main, sampling=sampling, max_tokens=max_tokens,
                                        on_delta=on_delta, stop=AnyEvent(self.stop, round_stop),
                                        tool_choice="none" if force_answer else None)
                live["thinking"] = False
                usage = acc["usage"] or usage
                if acc["usage"]:
                    self.last_used[chat_id] = acc["usage"].get("total_tokens") or self.last_used.get(chat_id, 0)
                totals["tokens"] += (acc["usage"] or {}).get("completion_tokens") or 0
                start = acc["t_think"] or acc["t_answer"]
                if start:
                    totals["gen_s"] += time.time() - start
                if acc["t_think"]:
                    totals["think_s"] += (acc["t_answer"] or time.time()) - acc["t_think"]
                if not state.get("bad") and (TXT.runaway(acc["content"]) or TXT.runaway(acc["reasoning"])):
                    state["bad"] = "runaway"
                if state.get("bad"):
                    garbled = state["bad"]
                    if state["mid"] is None:
                        state["mid"] = add("assistant", acc["content"][:4000], acc["reasoning"][:4000], status="partial")
                    else:
                        self.store.update_message(state["mid"], content=acc["content"][:4000], status="partial")
                    final_id = state["mid"]
                    break
                calls = [] if self.stop.is_set() or force_answer else [
                    {"id": cl["id"] or f"call_{int(time.time())}_{i}", "type": "function",
                     "function": {"name": cl["name"], "arguments": cl["arguments"] or "{}"}}
                    for i, cl in sorted(acc["calls"].items())]
                if force_answer:
                    fails_in_row = 0
                content = TXT.dedupe_parens(acc["content"]) if c["kind"] in ("rp", "group") else acc["content"]
                salvaged = 0
                if c["kind"] in ("rp", "group") and "{" in content and not force_answer and not self.stop.is_set():
                    # Calls Gemma wrote as text in its own format (the parser missed them): run them as real calls.
                    props = {t["function"]["name"]: set((t["function"].get("parameters") or {}).get("properties") or {})
                             for t in tools}
                    found, rest = TXT.gemma_calls(content, allowed)
                    if found or rest != content.strip():
                        content = rest
                    for i, (name, args) in enumerate(found):
                        args = {k: v for k, v in args.items() if not props.get(name) or k in props[name]}
                        calls.append({"id": f"call_text_{int(time.time())}_{i}", "type": "function",
                                      "function": {"name": name, "arguments": json.dumps(args, ensure_ascii=False)}})
                        salvaged += 1
                if c["kind"] in ("rp", "group") and TXT.leaked_tools(content):
                    clean = TXT.strip_leaks(content)
                    if len(clean) >= 200 or salvaged:
                        content = clean  # leaked tool text around a whole narration: keep the narration
                    else:
                        garbled, calls = "leak", []
                cap = None
                if len(calls) > self.MAX_CALLS_ROUND or totals["tools"] + len(calls) > self.MAX_CALLS_TURN:
                    if TXT.is_narration(content):
                        # A finished narration with many recording calls (a big group scene) is a good reply: the
                        # calls within the cap run, the rest get an error result (every call needs one).
                        cap = max(0, min(self.MAX_CALLS_ROUND, self.MAX_CALLS_TURN - totals["tools"]))
                    else:  # a flood of calls with nothing written: the model is looping
                        garbled, calls = "tools", []
                status = "partial" if acc["finish"] in ("stopped", "length") and not calls else "final"
                if state["mid"] is None:
                    if content or acc["reasoning"] or calls:
                        state["mid"] = add("assistant", content, acc["reasoning"], calls or None, status=status)
                else:
                    self.store.update_message(state["mid"], content=content, reasoning=acc["reasoning"],
                                              tool_calls=calls or None, status=status)
                final_id = state["mid"] or final_id
                if prev_round and prev_round[0] and content and TXT.jaccard(content, prev_round[1]) >= 0.6:
                    self.store.update_message(prev_round[0], content="")  # the same narration written again: keep one
                if garbled or not calls:
                    break
                for k, tc in enumerate(calls):
                    name, args = tc["function"]["name"], tc["function"]["arguments"]
                    if self.stop.is_set():
                        # every tool call needs a result, or the next request has an unanswered call
                        res, failed, media = json.dumps({"error": "cancelled (Stop)"}), True, []
                    elif cap is not None and k >= cap:
                        res = json.dumps({"error": f"Not run: too many tool calls at once (only {cap} ran in this round). "
                                                   f"Record only what matters, in fewer calls."})
                        failed, media = True, []
                    else:
                        key = (name, re.sub(r"\s+", "", args or ""))
                        seen_calls[key] = seen_calls.get(key, 0) + 1
                        entry = {"name": name, "args": args, "result": "", "running": True}
                        live["tools"].append(entry)
                        self.emit("live", live)
                        if seen_calls[key] > 2:
                            res, failed, media = json.dumps({"error": "This call was already made 2 times with the same "
                                                                      "arguments. Do not repeat it; use the earlier result and "
                                                                      "go on."}), True, []
                        else:
                            res, failed, media = self.tools.call(chat_id, state["mid"], name, args, allowed=allowed)
                        entry.update(result=res[:4000], running=False, error=failed)
                        totals["tools"] += 1
                        self.emit("live", live)
                        fails_in_row = fails_in_row + 1 if failed else 0
                    add("tool", res, tool_call_id=tc["id"], meta={"error": failed}, media=media)
                    if self.last_used.get(chat_id):
                        self.last_used[chat_id] += len(res) // 3 + 1500 * len(media)
                if self.stop.is_set():
                    break
                prev_round = (state["mid"], content)
                if c["kind"] in ("rp", "group") and {tc["function"]["name"] for tc in calls} <= self.RECORDING_TOOLS \
                        and TXT.is_narration(content):
                    break  # the narration is written and these calls only recorded it: asking again would repeat it
        except ContextFull as e:
            error = str(e)
        except urllib.error.HTTPError as e:
            error = f"The server rejected the request (HTTP {e.code}): {e.read().decode('utf-8', 'replace')[:400]}"
        except Exception as e:
            error = f"{type(e).__name__}: {e}"
        again = dict(extra=extra_in, pending_estimate=pending_estimate, length_override=length_override, group_note=group_note,
                     seg_after=seg_after, speaker=speaker, no_time=no_time, focus=focus)
        if garbled and not error and not self.stop.is_set():
            # Roll back: the broken reply becomes a side branch, and the time, status, dice, memories and feelings its
            # tool calls recorded leave the active branch with it. Then one calmer try; a second break stops here.
            label = self.GARBLED.get(garbled, garbled)
            self._trace_turn(["story_garbled"], [label], ok=False)
            self.store.set_head(chat_id, start_head)
            turn["head"] = start_head
            self.store.side_log("garbled", {"why": garbled, "safe": safe}, chat_id, start_head)
            if not safe:
                self.emit("live", {})
                self.emit("toast", {"text": f"The reply broke ({label}); it was set aside and is being written again.",
                                    "kind": "warn"})
                note = ("The previous reply broke (" + {"runaway": "text looping and repeating itself",
                                                        "leak": "tool calls written as text",
                                                        "tools": "too many tool calls"}[garbled]
                        + "). Write normal narration. Never write tool calls or tool results as text; call tools only "
                          "through functions, and only the ones really needed.")
                return self._turn(chat_id, also=also_in + [note], safe=True, think_off=think_off, **again)
            final_id, state = None, None
            error = f"The reply broke twice ({label}) and was set aside. Use Retry."
        if not error and not garbled and not self.stop.is_set() and not any(
                ((self.store.msg(i) or {}).get("content") or "").strip() for i in turn["replies"]):
            # Nothing written in the whole turn: thinking used up the budget (finish=length), or the model stopped
            # after its tool calls. Set it aside like a broken reply and ask once more, thinking on, with more room.
            self.store.side_log("empty_reply", {"finish": (acc or {}).get("finish"), "think_off": think_off}, chat_id,
                                start_head)
            self._trace_turn(["story_empty"], ["no reply text"], ok=False)
            if not think_off:
                self.store.set_head(chat_id, start_head)
                turn["head"] = start_head
                self.emit("live", {})
                self.emit("toast", {"text": "The reply came back empty; it is being written again with more room.",
                                    "kind": "warn"})
                note = "The previous try ended without any reply text. Write the reply now."
                return self._turn(chat_id, also=also_in + [note], safe=safe, think_off=True, **again)
            error = ("The model returned an empty reply twice (the second time with more room). Use Retry; if it keeps "
                     "happening, raise max tokens.")
        if final_id is None and state and state.get("mid"):
            final_id = state["mid"]  # the error came mid-stream: keep what was written as one cut-off reply
            self.store.update_message(final_id, status="partial")
        stats = {"tokens": totals["tokens"], "tps": totals["tokens"] / totals["gen_s"] if totals["tokens"] and totals["gen_s"] else None,
                 "think_s": totals["think_s"] or None, "tools": totals["tools"] or None, "total_s": time.time() - t0,
                 "stopped": self.stop.is_set(), "model": self.servers.state.get("preset"), "ctx": self.servers.state.get("ctx"),
                 "quant": quant_of(c["preset"]), "yarn": bool((self.servers.state.get("ctx") or 0) > c["preset"]["max_ctx"]),
                 "seed": (c["settings"].get("sampling") or {}).get("seed"),
                 "sampling": self.prompt.sampling(c), "thinking": kw_main, "mtp": self.servers.state.get("mtp")}
        live["active"] = False
        self.emit("live", {})
        if final_id is None:
            final_id = add("assistant", "", meta={"stats": stats, "error": error, **({"focus": focus} if focus else {})})
        else:
            m = self.store.msg(final_id)
            meta = {**m["meta"], "stats": stats}
            if error:
                meta["error"] = error
            if seg:
                meta["seg_after"] = seg
            if speaker:
                meta["speaker"] = speaker
            if focus:
                meta["focus"] = focus  # a strict-mode rewrite of this turn keeps the @Name it centred on
            self.store.update_message(final_id, meta=meta)
        self._trace_turn(mid=final_id)
        if not error and c["kind"] in ("rp", "group"):
            self._reply_end[chat_id] = time.time()
        if not error and not self.stop.is_set() and c["kind"] in ("rp", "group") and not turn["ooc"]:
            try:
                self._after_turn(chat_id, final_id, c, used_info)
            except Exception as e:
                self.emit("live", {})
                self.emit("toast", {"text": f"Post-turn checks failed: {type(e).__name__}: {e}", "kind": "warn"})
            try:
                self._queue_offscreen(chat_id, c)
            except Exception:
                pass
        # What the next request will hold: the server's total also counted the thinking just written, which the next
        # prompt drops; the screen and the compaction trigger use the same number.
        try:
            self.last_used[chat_id] = self.compactor.measure(chat_id, tools)
        except Exception:
            pass
        self.emit("history", chat_id)
        self.emit("panels", chat_id)
        self.emit("ctx", {"used": self.last_used.get(chat_id, 0), "max": self.llm.max_context(),
                          "reserve": self._default_max_tokens(c), "at": self.compactor.COMPACT_AT})
        return error

    def _lang_points(self, chat_id, mid, c, lv):
        """Points for the target language: the player wrote in it this turn (+1, once per player message). A level-up
        (from points, rolls or weeks of world time) is announced once."""
        m = self.store.msg(mid) or {}
        if not (m.get("meta") or {}).get("seg_after"):  # a group round: only the first reply to the message counts
            u = self._turn_user(chat_id, mid) or {}
            text = u.get("content") or ""
            mine = TXT.dialogue_lines(text, lv["code"])
            if any(n >= 3 for n, _ in mine) or (TXT.lang_of(text) == lv["code"] and len(TXT.words(text)) >= 4):
                Lang.gain(self.world, chat_id, mid, self.world.state(chat_id, self.store.path_ids(chat_id)), 1,
                          "menulis bahasa target")
        st = self.world.state(chat_id, self.store.path_ids(chat_id))
        now = Lang.of(c["cards"], st, self.world.start_time(c["cards"]))
        before = (self.store.chat(chat_id) or {}).get("settings", {}).get("lang_band") or lv["band"]  # lv: this turn's start
        if now and before != now["band"]:
            self.store.chat_settings(chat_id, lang_band=now["band"])
            order = [b[1] for b in Lang.BANDS]
            if before in order and order.index(now["band"]) > order.index(before):
                self.emit("notice", {"chat_id": chat_id, "text": f"Your {now['label']} improved to {now['band']} "
                                                                 f"({now['value']}/100)."})

    def _compaction_note(self, chat_id):
        """Say once why compaction could not run (instead of a full context with no word)."""
        note = getattr(self.compactor, "last_note", "")
        seen = getattr(self, "_compact_notes", {})
        self._compact_notes = seen
        if note and seen.get(chat_id) != note:
            self.emit("toast", {"text": note, "kind": "warn", "long": True})
        seen[chat_id] = note

    def _default_max_tokens(self, c):
        """Room for the answer plus the thinking budget of the chat's level (max_tokens covers both)."""
        length = c["settings"].get("length") or "panjang"
        content = {"pendek": 2000, "sedang": 4000}.get(length, 8000)
        kw = self.prompt.kwargs(c)
        if not kw.get("enable_thinking", True):
            return content
        return content + {"low": 4000, "medium": 8000, "high": 16000, "xhigh": 32000, "max": 32000}.get(
            kw.get("reasoning_effort"), 16000)

    MIN_REPLY = 1024  # the least room a reply gets next to the prompt; with less, the request is not sent

    def _fit(self, chat_id, c, tools, kw, msgs, rebuild, want, phase, added="", pending_estimate=0):
        """Fit one request into the context window. What is measured is what is sent, this turn's system note included;
        compaction runs when that passes the threshold or leaves the reply too little room, and max_tokens is cut to
        the room that is left (prompt + max_tokens over the window is an HTTP 400 on every turn). rebuild() builds the
        request again after a compaction. Returns (msgs, max_tokens, what rebuild returned or None). Raises
        ContextFull when even a compacted request leaves no room for a reply."""
        maxc = self.llm.max_context()
        if not maxc:
            return msgs, want, None
        cp = self.compactor
        extra = self.llm.estimate([{"content": added}]) if added else 0
        last = self.last_used.get(chat_id, 0)
        # Tokenizing a long history costs time: skip it while the last count plus what this request adds is well below.
        if last and last + pending_estimate + extra + want < min(0.7, cp.COMPACT_AT - 0.05) * maxc:
            return msgs, want, None
        margin = min(1024, max(64, maxc // 100))  # the server's count can differ a little from /tokenize
        floor = min(want, self.MIN_REPLY, maxc // 8)

        def mark():  # what a compaction changes: the stripping point and the epoch (new summaries)
            ch = self.store.chat(chat_id) or {}
            return ch.get("strip_node"), ch.get("epoch")

        rebuilt, failure = None, ""
        used = self.llm.tokenize(msgs, tools, kw)
        for force in (False, True):
            fits = used + floor + margin <= maxc
            due = used >= cp.COMPACT_AT * maxc or used + want > cp.FULL_AT * maxc
            if fits and (force or not due):
                break
            if fits and time.time() < self.compact_backoff.get(chat_id, 0):
                break  # compaction failed a moment ago: go on uncompacted while the request still fits
            before = mark()
            try:
                cp.maybe(chat_id, tools, self.tools, phase, force=force, measured=used, extra=extra, reserve=want,
                         clear_cancel=not self.stop.is_set())
                self._compaction_note(chat_id)
            except Exception as e:
                failure = self._compaction_failed(chat_id, e)
            finally:
                phase("")
            if mark() != before:  # summaries or stripping changed the history: build and measure again
                rebuilt = rebuild()
                msgs = rebuilt[0]
                used = self.llm.tokenize(msgs, tools, kw)
            if failure or self.stop.is_set():
                break
        self.last_used[chat_id] = used
        room = maxc - used - margin
        if room < floor and not self.stop.is_set():
            raise ContextFull(self._too_long(chat_id, used, maxc, floor, failure))
        return msgs, max(1, min(want, room)), rebuilt

    def _compaction_failed(self, chat_id, e):
        """A compaction that raised: logged, retried only after a pause, and the turn goes on without it."""
        text = f"{type(e).__name__}: {str(e)[:300]}"
        self.compact_backoff[chat_id] = time.time() + 15 * 60
        self.store.side_log("compaction_error", {"error": text}, chat_id)
        self.emit("toast", {"text": f"Compaction failed: {text}. The reply goes on without it; compaction is retried in "
                                    f"15 minutes (or click Compact).", "kind": "warn", "long": True})
        return text

    def _too_long(self, chat_id, used, maxc, floor, failure=""):
        """The error for a request that cannot fit: says whether the last message itself is the problem."""
        text = (f"This request does not fit in the model's context window: the prompt is about {used:,} tokens of "
                f"{maxc:,}, and the reply needs at least {floor:,} more.")
        if failure:
            text += f" Compaction failed ({failure})."
        last = next((m for m in reversed(self.store.path(chat_id)) if m["role"] == "user"), None)
        size = 0
        if last:  # images and videos count about 1500 tokens each, as in the estimate before sending
            size = self.llm.estimate([{"content": last["content"]}])                 + 1500 * len(self.store.attachments([last["id"]]).get(last["id"], []))
        if size > maxc // 4:
            text += (f" The last message alone is about {size:,} tokens: shorten it or remove an attachment (edit the "
                     f"message), then send it again.")
        else:
            text += " Shorten or delete long messages, or carry the story over to a new chat."
        return text

    def _take_speaker(self, chat_id, c):
        """The @Name the player addressed in a group chat: read once and cleared, so the next turn is open again."""
        speaker = c["settings"].get("speaker") or ""
        if speaker:
            self.store.chat_settings(chat_id, speaker=None)
        return speaker

    def _group_note(self, c, speaker=""):
        if speaker:
            return f"Who reacts/speaks this turn: {speaker}. Mark each character's part with **Name** at the start of the paragraph."
        if c["settings"].get("group_mode") == "single":
            names = [ch["name"] for ch in c["cards"]["character"]]
            return (f"Single-character mode: write the reply as only ONE character, the one who would most naturally react "
                    f"now ({', '.join(names)}); start with **Name**.")
        return ("GM narrator mode: several characters may react in one reply, each according to their own agenda and knowledge. "
                "Mark each character's part with **Name** at the start of the paragraph.")

    # ---------- after the turn ----------

    @staticmethod
    def _turn_start(path, mid):
        """(start, end) indexes of the turn that ends at mid: after the user message, or in a group round after the
        previous speaker's reply (meta seg_after)."""
        ids = [x["id"] for x in path]
        end = ids.index(mid) if mid in ids else len(path) - 1
        after = ((path[end].get("meta") or {}).get("seg_after")) if path else None
        start = end
        while start > 0 and path[start - 1]["role"] != "user" and path[start - 1]["id"] != after:
            start -= 1
        return start, end

    @staticmethod
    def _openings(path, start, k=4):
        """First words of the last k turns before `start`: each turn's first narration (a group round counts each
        speaker's reply as a turn), OOC answers left out."""
        out, fresh = [], True  # the story opening counts as a turn
        for x in path[:start]:
            if x["role"] == "user":
                fresh = True
                continue
            if fresh and x["role"] == "assistant" and not x.get("ooc") and (x["content"] or "").strip():
                out.append(TXT.opening(x["content"]))
                fresh = False
            if (x.get("meta") or {}).get("speaker"):
                fresh = True
        return out[-k:]

    @classmethod
    def _turn_text(cls, path, mid):
        """All narration of the turn that ends at mid (rounds before and after tool calls), and the earlier replies."""
        start, end = cls._turn_start(path, mid)
        text = "\n\n".join(x["content"] for x in path[start:end + 1] if x["role"] == "assistant" and x["content"].strip())
        before = [x["content"] for x in path[:start] if x["role"] == "assistant" and x["content"]]
        return text, before

    def _after_turn(self, chat_id, mid, c, used):
        m = self.store.msg(mid)
        path = self.store.path(chat_id, head=mid)
        full, before = self._turn_text(path, mid)
        if not m or not full.strip():
            return
        # world: mark events the player has now been told about (by this reply), fire due timeline entries
        # News the note offered counts as told only when the reply tells it (or after three offers), else the player
        # never learns it. A timeline entry that fired but was not narrated waits as news the same way.
        offered = {}
        if used.get("events"):
            prev = (self.store.chat(chat_id) or {}).get("settings", {}).get("offered") or {}
            told = []
            for r in self.store.q(f"SELECT id, text FROM world_events WHERE id IN ({','.join('?' * len(used['events']))})",
                                  list(used["events"])):
                n = int(prev.get(str(r["id"]), 0)) + 1
                if TXT.mentions(full, r["text"]) or n >= 3:
                    told.append(r["id"])
                else:
                    offered[str(r["id"])] = n
            self.world.mark_shown(told, mid)
        self.store.chat_settings(chat_id, offered=offered)
        for e in used.get("timeline") or []:
            text = f"{e['title']}. {e['text']}"
            eid = self.world.add_world_event(chat_id, mid, e["at"], text, ["player"], True, f"timeline:{e['id']}")
            if TXT.mentions(full, text):
                self.world.mark_shown([eid], mid)
        flags = []
        # length: continue once if clearly short
        tgt = used.get("length")
        if tgt:
            paras, sents = TXT.shape(full)
            # A reply that hands over (a question, or a character speaking last and waiting) is complete: more text would
            # run past that point. Only a clearly short reply (under half the target's sentences) is continued.
            last = full.rstrip().split("\n\n")[-1]
            handed_over = re.search(r"\?\s*[\"”“»«']?\s*$", last) or re.search(r"[\"“”„«»]", last)
            short = paras < tgt["paragraphs"] - 1 and sum(sents) * 2 < tgt["paragraphs"] * tgt["sent_lo"]
            if short and not self.stop.is_set() and not handed_over:
                add = max(1, tgt["paragraphs"] - paras)
                self.emit("live", {"active": True, "content": m["content"], "phase": "Adding paragraphs…", "reasoning": "",
                                   "tools": [], "chat_id": chat_id})
                instr = (f"Continue the narration exactly from the end of the last answer with {add} more paragraph(s) "
                         f"({tgt['sent_lo']}-{tgt['sent_hi']} sentences per paragraph). Do not repeat what is already there, do "
                         f"not write the player's speech or decisions, do not write a lead-in. Go straight to the next paragraph.")
                with self.llm.trace(kind="story", by="more"):
                    acc = self.llm.complete(self.prompt.side(chat_id, instr), kwargs=self.prompt.kwargs(c),
                                            sampling=self.prompt.sampling(c), max_tokens=self._default_max_tokens(c),
                                            tools=self.tools.specs(c), stop=self.stop)
                more = TXT.dedupe_parens((acc["content"] or "").strip())
                if more:
                    self.store.update_message(mid, content=m["content"].rstrip() + "\n\n" + more)
                    m = self.store.msg(mid)
                    full = full.rstrip() + "\n\n" + more
                self.emit("live", {})
            paras, sents = TXT.shape(full)
            m["meta"]["shape"] = {"target": tgt, "paragraphs": paras, "sentences": sents}
        # state: fill in what the model forgot to record (time, status, who saw what)
        if (self.prompt.gm(c).get("state_check") or "ya") == "ya" and os.environ.get("QCHAT_STATE_CHECK", "1") != "0" \
                and not self.stop.is_set():
            self.emit("live", {"active": True, "content": m["content"], "phase": "Checking state…", "reasoning": "",
                               "tools": [], "chat_id": chat_id})
            try:
                m["meta"]["state_check"] = self._state_check(chat_id, mid, c, self.store.path(chat_id, head=mid), full,
                                                             auto_time=not used.get("no_time"), unmet=used.get("unmet"))
            finally:
                self.emit("live", {})
        # the world's rules the code can check for certain (Invariants), after the state check recorded the turn:
        # notes for the next turns and flags on the reply, never a rewrite
        if c["kind"] in ("rp", "group") and os.environ.get("QCHAT_INVARIANTS", "1") != "0":
            try:
                p_now = self.store.path(chat_id, head=mid)
                s0, e0 = self._turn_start(p_now, mid)
                found = Invariants(self.world, self.store).check(chat_id, c["cards"], p_now, s0, e0,
                                                                 c["mem"].get("card_ids") or [])[:6]
                for f in found:
                    NOTES.add(chat_id, mid, "code", f["kind"], f["text"], f["severity"], f["who"], f["evidence"], f["fix"],
                              ttl=5 if f["severity"] == "high" else 3)
                    flags.append({"kind": "world", "text": f["text"]})
                if found:
                    m["meta"]["invariants"] = found
            except Exception as e:
                self.store.side_log("invariants", {"error": f"{type(e).__name__}: {e}"[:300]}, chat_id, mid)
        # quality checks over the whole turn
        prev = before[-4:]
        score = TXT.rep_score(full, before[-8:])
        m["meta"]["rep_score"] = score
        boost = (self.store.chat(chat_id) or {}).get("settings", {}).get("rep_boost") or {}
        turn_user = (self._turn_user(chat_id, mid) or {}).get("id")
        if score["overlap"] >= 0.15 or score["self"] >= 0.08:
            self.store.chat_settings(chat_id, rep_boost={"left": 2, "score": score, "at": turn_user})
            NOTES.add(chat_id, mid, "code", "repetition",
                      f"The reply reused {score['overlap']:.0%} of its phrases from the recent replies"
                      + (f" and repeated itself ({score['self']:.0%})" if score["self"] >= 0.08 else "") + ".",
                      "mid" if score["overlap"] >= 0.25 or score["self"] >= 0.15 else "low",
                      fix="New images, new sentence shapes, move the scene forward; do not restate what was said.", ttl=2)
        elif boost.get("left", 0) > 0 and boost.get("at") != turn_user:  # once per player turn
            self.store.chat_settings(chat_id, rep_boost={**boost, "left": boost["left"] - 1, "at": turn_user}
                                     if boost["left"] > 1 else None)
        rep = TXT.repeated_phrases(full, prev)
        # catchphrases from the cards are meant to come back
        samples = " ".join(str(x) for ch in c["cards"]["character"] for x in (ch["data"].get("speech_samples") or [])).lower()
        rep = [p for p in rep if p.lower() not in samples]
        old = [p for p in (self.store.chat(chat_id) or {}).get("settings", {}).get("avoid") or [] if p not in rep]
        self.store.chat_settings(chat_id, avoid=(rep + old)[:8])  # rolling: a phrase stays avoided for a while
        if rep:
            flags.append({"kind": "repeat", "text": "Repeated phrases: " + "; ".join(rep[:4])})
        # openings: a reply that starts like the recent ones; the next turns are told to start differently (3 turns)
        mine = TXT.opening(full)
        openers = [dict(o, left=o["left"] - 1) for o in (self.store.chat(chat_id) or {}).get("settings", {}).get("openers") or []
                   if o.get("left", 0) > 1]
        if TXT.repeats_opening(mine, self._openings(path, self._turn_start(path, mid)[0])):
            text = " ".join(mine[:4])
            openers = [o for o in openers if o["text"] != text] + [{"text": text, "left": 3}]
            flags.append({"kind": "opening", "text": f"Opening like the earlier replies: \"{text}…\""})
        self.store.chat_settings(chat_id, openers=openers[-4:])
        banned = TXT.banned_hits(full, self.prompt.style(c).get("banned") or [])
        if banned:
            flags.append({"kind": "banned", "text": "Banned phrases: " + ", ".join(banned)})
        narr = self.prompt.narration_lang(c) or "Indonesia"
        lang = narr.lower()
        expected = "id" if lang.startswith(("indo", "id")) else "de" if lang.startswith(("jer", "deu", "ger", "de")) else "en"
        lv = used.get("lang")
        # the story's gates (STORY_GATES, no model call): the narration's language; in game mode for a beginner reader
        # how much of the target language the reply shows them (counted: story_too_much_german) and whether it is far
        # too much; machine-made prose in English
        sg = {"expected": expected, "lv": lv, "cards": c["cards"]}
        _, story_step = GATES.check("story", full, STORY_GATES, sg, store=self.store)
        dom, shares, much, way_over = sg["dom"], sg["shares"], sg["much"], sg["way_over"]
        rewrite_lang = None
        fixes = []
        wrong_lang = dom != expected and shares.get(dom, 0) > 0.5
        lang_fails = int((self.store.chat(chat_id) or {}).get("settings", {}).get("lang_fail") or 0)
        if getattr(self, "_rewriting", False):  # this reply is itself a rewrite: count whether it fixed the language
            self.store.chat_settings(chat_id, lang_fail=lang_fails + 1 if wrong_lang or way_over else 0)
        elif not (wrong_lang or way_over) and lang_fails:
            self.store.chat_settings(chat_id, lang_fail=0)
        if wrong_lang:
            flags.append({"kind": "language", "text": f"Narration seems to be in {dom}, not {expected}."})
            fixes.append(f"The previous turn's narration was not in {narr}. Write the narration in {narr}.")
            counted = sum(1 for x in TXT.words(full) if any(x in s for s in TXT.STOP.values()))
            if counted >= 15 and lang_fails < 2:  # two rewrites in a row did not help: flag only, save the time
                rewrite_lang = (f"The previous answer was not written in {narr}. Write this turn again: the narration in "
                                f"{narr}; characters' lines in a foreign language stay in that language, with a {narr} "
                                f"translation.")
        german_rewrite = False
        if much:
            band = lv["reader_band"]
            flags.append({"kind": "lang_much", "text": f"Too much {lv['label']} for a reader at {band}: "
                                                       + ", ".join(much["why"]) + "."})
            fixes.append(Reader.amount_fix(band, lv["label"], narr))
            if way_over and lang_fails < 2:  # far too much: written again once (same guard as the language rewrite)
                again = (f"The previous answer had far too much {lv['label']} for the reader, who is at {band}. Write "
                         f"this turn again: " + Reader.rule(band, lv["label"], narr, lv["code"]))
                german_rewrite = not rewrite_lang
                rewrite_lang = f"{rewrite_lang}\n{again}" if rewrite_lang else again
        if lv:
            lines_ = TXT.dialogue_lines(full, lv["code"])
            if len(lines_) >= 2 and sum(n for n, _ in lines_) / len(lines_) < lv["lo"] * 0.8:
                avg = sum(n for n, _ in lines_) / len(lines_)
                band = lv.get("reader_band") or lv["band"]  # game mode: sized for the reader, not the character
                flags.append({"kind": "lang_short", "text": f"{lv['label']} dialogue too short for {band} "
                                                            f"(average {avg:.0f} words, target {lv['lo']}-{lv['hi']})."})
                fixes.append(f"The previous turn's {lv['label']} lines were too short for level {band}: their "
                             f"sentences must be {lv['lo']}-{lv['hi']} words.")
            missing = sum(1 for _, tr in lines_ if not tr)
            if missing:
                flags.append({"kind": "lang_untranslated", "text": f"{missing} {lv['label']} sentence(s) without a translation."})
                fixes.append(f"The previous turn had {lv['label']} sentences without a translation: translate EVERY sentence.")
            self._lang_points(chat_id, mid, c, lv)
        if expected == "en":
            slop = sg["slop"]
            if slop:
                flags.append({"kind": "slop", "text": "Machine-made prose: " + "; ".join(slop)})
                fixes.append("The previous reply read machine-made (" + "; ".join(slop) + "). Write this one plainer and "
                             "more varied, with none of those.")
        prev_fix = (self.store.chat(chat_id) or {}).get("settings", {}).get("lang_fix") or {}
        if fixes:
            self.store.chat_settings(chat_id, lang_fix={"text": " ".join(fixes), "left": 3})
        elif prev_fix.get("left", 0) > 1:
            self.store.chat_settings(chat_id, lang_fix={**prev_fix, "left": prev_fix["left"] - 1})
        elif prev_fix:
            self.store.chat_settings(chat_id, lang_fix=None)
        if TXT.split_dialogue(full) >= 3:
            flags.append({"kind": "split", "text": "Dialogue looks split word by word with short translations."})
        persona = (c["cards"].get("persona") or {}).get("name", "")
        acts = TXT.acts_for_user(full, persona)
        if acts:
            flags.append({"kind": "acts_for_user", "text": "Narration seems to decide the player's words or actions: "
                                                           + "; ".join(acts[:3])})
            NOTES.add(chat_id, mid, "code", "acts_for_player", "The narration decided the player's words or actions.", "mid",
                      persona, "; ".join(acts[:2]), "Stop where the player has to act; describe only the results of what "
                                                     "the player wrote.")
        if banned:
            NOTES.add(chat_id, mid, "code", "banned", "Banned phrases used: " + ", ".join(banned[:5]), "low",
                      fix="Never use these phrases.", ttl=4)
        try:  # recalled memories the reply used: a small, capped boost on this branch (Memory.mark_used)
            note = ((self._turn_user(chat_id, mid) or {}).get("meta") or {}).get("ephemeral") or ""
            self.mem.mark_used(chat_id, mid, note, full)
        except Exception as e:
            self.store.side_log("memory_hits", {"error": f"{type(e).__name__}: {e}"[:300]}, chat_id, mid)
        m["meta"]["flags"] = flags
        self.store.update_message(mid, meta=m["meta"])
        again = bool(rewrite_lang and not getattr(self, "_rewriting", False) and not self.stop.is_set()
                     and os.environ.get("QCHAT_LANG_REWRITE", "1") != "0")
        self._story_outcome(story_step, again)
        self._trace_turn(story_step["gates"], story_step["reasons"], checked=story_step["checked"],
                         ok=story_step["ok"], fallback=bool(story_step["gates"]) and not again)
        if again:
            self.emit("toast", {"text": (f"Too much {lv['label']} for your level; the turn was rewritten. Swipe to see the "
                                         f"old version.") if german_rewrite else
                                f"Narration is not in {narr}; the turn was rewritten. Swipe to see the old version.",
                                "kind": "warn"})
            self._story_retry = True  # the rewrite's own checks give this run's outcome
            try:
                self._rewrite(chat_id, mid, rewrite_lang)
            finally:
                self._story_retry = False
            return
        # choices (game format)
        gm = self.prompt.gm(c)
        if gm.get("format") == "game" and gm.get("choices", "kadang") != "tidak" and not self.stop.is_set():
            if gm.get("choices") == "selalu" or random.random() < 0.6:
                self.emit("live", {"active": True, "content": m["content"], "phase": "Making choices…", "reasoning": "",
                                   "tools": [], "chat_id": chat_id})
                try:
                    choices = self._choices(chat_id, c, path)
                    if choices:
                        m = self.store.msg(mid)
                        m["meta"]["choices"] = choices
                        self.store.update_message(mid, meta=m["meta"])
                except Exception as e:
                    self.emit("toast", {"text": f"Could not make choices: {e}", "kind": "warn"})
                self.emit("live", {})
        # fact check
        mode = c["settings"].get("fact_mode") or "latar"
        if mode == "ketat" and not getattr(self, "_rewriting", False):
            self.emit("live", {"active": True, "content": m["content"], "phase": "Checking facts…", "reasoning": "",
                               "tools": [], "chat_id": chat_id})
            warnings = self._fact_check(chat_id, mid, False, stop=self.stop)
            self.emit("live", {})
            if warnings and not self.stop.is_set():
                # Strict mode: write the turn again with the corrections; the wrong version stays as a sibling.
                note = "Fact corrections for this turn (the previous answer was wrong):\n" + "\n".join(
                    f"- {w['claim']} -> {w['correction']} ({w['source']})" for w in warnings)
                self.emit("toast", {"text": f"{len(warnings)} wrong fact(s); the reply was rewritten. Swipe to see the old version.",
                                    "kind": "warn"})
                self._rewrite(chat_id, mid, note)
                return  # the new version ran its own checks
        elif mode == "latar":
            self.fact_jobs.append((chat_id, mid))
        # continuity (archivist) and the character guard: strict ones run now, side by side in the background slots;
        # only a severe finding gets the reply rewritten (once); everything else is a note for the next turns
        cmode = self.prompt.gm(c).get("continuity_check") or "latar"
        gmode = self.prompt.gm(c).get("character_guard") or "latar"
        if os.environ.get("QCHAT_GUARD", "1") == "0":
            gmode = "mati"
        strict = [] if getattr(self, "_rewriting", False) or self.stop.is_set() else \
            [k for k, mode in (("continuity", cmode), ("guard", gmode)) if mode == "ketat"]
        if strict:
            self.emit("live", {"active": True, "content": m["content"], "phase": "Checking the reply…", "reasoning": "",
                               "tools": [], "chat_id": chat_id})
            fns = {"continuity": lambda: self._continuity_check(chat_id, mid, True, stop=self.stop),
                   "guard": lambda: self._character_guard(chat_id, mid, True, stop=self.stop)}
            try:
                found = dict(zip(strict, self._parallel([fns[k] for k in strict])))
            finally:
                self.emit("live", {})
            # an issue without a severity (an older model answer) counts as severe, as strict mode always did
            severe = [(k, i) for k in strict for i in (found.get(k) or []) if i.get("severity") == "high"]
            if severe and not self.stop.is_set():
                note = "Corrections for this turn (the previous answer got these wrong):\n" + "\n".join(
                    f"- {i.get('who', '')}: {i.get('text', '')} -> {i.get('fix', '')}" for _, i in severe)
                self.emit("toast", {"text": f"{len(severe)} severe issue(s); the reply was rewritten once. Swipe to see the "
                                            f"old version.", "kind": "warn"})
                self._rewrite(chat_id, mid, note)
                return
        # a strict mode's rewritten reply is not rewritten again: it is still checked, in the background
        again = getattr(self, "_rewriting", False)
        if cmode == "latar" or (cmode == "ketat" and again):
            self.continuity_jobs.append((chat_id, mid))
        if (gmode == "latar" or (gmode == "ketat" and again)) and c["kind"] in ("rp", "group"):
            self.guard_jobs.append((chat_id, mid))

    def _story_outcome(self, step, again):
        """The story run's outcome per kind (Gates.tally "story"): a reply no gate fired on passed first time; one the
        language rewrite writes again gets its outcome from the rewrite's own checks (retries when it passes, else
        fallbacks); one kept with its flags is a fallback. A rewrite for another reason (facts, continuity) is not a
        new run."""
        fired = bool(step["gates"])
        if getattr(self, "_rewriting", False):
            if getattr(self, "_story_retry", False):
                GATES.tally("story", "fallbacks" if fired else "retries", self.store)
        elif not (fired and again):
            GATES.tally("story", "fallbacks" if fired else "first_try", self.store)

    def _rewrite(self, chat_id, mid, note):
        """Strict mode: write the turn again (in a group round only this speaker's part) with a correction; the wrong
        version stays as a sibling. Dice already rolled stay: the new version follows them instead of rolling again."""
        m = self.store.msg(mid)
        meta = (m or {}).get("meta") or {}
        seg, speaker = meta.get("seg_after"), meta.get("speaker")
        start = seg or (self._turn_user(chat_id, mid) or {}).get("id")
        if not start:
            return
        path = self.store.path(chat_id, head=mid)
        a, b = self._turn_start(path, mid)
        dice = [d for x in path[a:b + 1] for d in self.world.dice_for([x["id"]]).get(x["id"], [])]
        if dice:
            note += "\nThis turn's dice results still stand (do not roll again):\n" + "\n".join(
                f"- {d['event']}: {'SUCCESS' if d['success'] else 'FAILURE'}" for d in dice)
        also = [note] + ([self._speaker_note(speaker)] if speaker else [])
        self.store.set_head(chat_id, start)
        # the old version leaves the path: background checks queued for it would check an abandoned reply
        for jobs in (self.fact_jobs, self.continuity_jobs, self.guard_jobs):
            jobs[:] = [j for j in jobs if j != (chat_id, mid)]
        self._rewriting = True
        try:
            # focus: the @Name the original turn centred on (its setting was cleared when that turn took it)
            self._turn(chat_id, also=also, group_note=not speaker, seg_after=bool(seg), speaker=speaker,
                       length_override=False if speaker else None, focus=meta.get("focus") or "")
        finally:
            self._rewriting = False
        # the checkers' findings that were not the reason for the rewrite follow the new version, if this rewrite
        # made one (the head may have moved meanwhile: a swipe, an error)
        head = (self.store.chat(chat_id) or {}).get("head_id")
        ids = self.store.path_ids(chat_id, head) if head else []
        old = set(self.store.path_ids(chat_id, mid))
        new = None
        if start in ids:  # the newest narration after the turn's start, on the new branch (a tool call may follow it)
            for i in reversed(ids[ids.index(start) + 1:]):
                nm = self.store.msg(i)
                if i not in old and nm and nm["role"] == "assistant" and (nm["content"] or "").strip():
                    new = i
                    break
        if new:
            NOTES.move(mid, new)
        return new

    @traced("state", ids=True)
    def _state_check(self, chat_id, mid, c, path, full, auto_time=True, unmet=None):
        """Side task after a turn: record what the narration shows but no tool recorded. If time still did not move
        (and the turn is not a time skip), it moves by an estimate from the length of the scene."""
        ids = [x["id"] for x in path]
        start, _ = self._turn_start(path, mid)
        done_lines, advanced = [], not auto_time
        for x in path[start:]:
            if x["role"] == "assistant" and x["tool_calls"]:
                for tc in json.loads(x["tool_calls"]):
                    fn = tc.get("function") or {}
                    done_lines.append(f"- {fn.get('name')}: {(fn.get('arguments') or '')[:300]}")
                    advanced = advanced or fn.get("name") == "world_advance"
        names = {"world_advance", "status_update", "knowledge_add", "tell", "world_event", "thread_open", "thread_close",
                 "relationship", "memory_save"}
        tools = self.tools.specs(c)  # the chat's full list: same prompt prefix as the turn (cache); names limits what runs
        kw = self.prompt.side_kwargs(c)
        st = self.world.state(chat_id, ids)
        now = [f"Time {st['time_text']}"]
        if st["stats"]:
            now.append("Player stats: " + ", ".join(f"{s['label']} {s['value']:g}" for s in st["stats"]))
        if st["status"]:
            now.append("Status: " + json.dumps(st["status"], ensure_ascii=False)[:3000])
        threads = THREADS.list(chat_id, now=st["time"])
        if threads:
            now.append("Open threads:\n" + "\n".join(THREADS.line(r) for r in threads[:12]))
        instr = STATE_CHECK.format(done="\n".join(done_lines) or "- (nothing yet)", now="\n".join(now))
        if self.prompt.narration_lang(c):
            instr += f"\nWrite the notes in {self.prompt.narration_lang(c)}."
        behind = self._left_behind(c, st)
        if behind:
            instr += (f"\nStill recorded with the player at a place the player is not at now: {'; '.join(behind)}. Unless "
                      "the narration has them with the player, record with status_update where each is now and what they "
                      "do (their own plans, schedule, or home), so the record stops placing them with the player.")
        if unmet:
            instr += (f"\nA first meeting with the player may happen in this turn: {', '.join(unmet)}. For each character who "
                      "really meets or interacts with the player in the narration, record knowledge_add kind 'kenalan' (who: "
                      "that character): whether they know the player's name, their first impression, and how they met (or "
                      "'already knew each other' if that is the case). Record relationship if there is a first feeling.")
        msgs = self.prompt.side(chat_id, instr, path=path)
        recorded, retried, extra_room = [], False, 0
        for _ in range(3):
            acc = self.llm.chat(msgs, tools=tools, kwargs=kw, sampling={"temperature": 0.3},
                                max_tokens=3000 + self.prompt.think_budget(c, kw) + extra_room, stop=self.stop)
            got = [v for _, v in sorted(acc["calls"].items())]
            if not got and acc["finish"] == "length" and kw.get("enable_thinking", True) and not retried:
                retried = True  # thinking used up the budget: once more, same thinking, more room
                extra_room += self.prompt.think_budget(c, kw)
                continue
            if not got or self.stop.is_set() or acc["finish"] == "stopped":
                break
            msgs.append({"role": "assistant", "content": acc["content"], "tool_calls": [
                {"id": cl["id"] or f"k{i}", "type": "function", "function": {"name": cl["name"], "arguments": cl["arguments"] or "{}"}}
                for i, cl in enumerate(got)]})
            for i, cl in enumerate(got):
                res, failed, _ = self.tools.call(chat_id, mid, cl["name"], cl["arguments"], allowed=names)
                msgs.append({"role": "tool", "tool_call_id": cl["id"] or f"k{i}", "content": res})
                if not failed:
                    recorded.append(f"{cl['name']}: {(cl['arguments'] or '')[:200]}")
                    advanced = advanced or cl["name"] == "world_advance"
        if not advanced and not self.stop.is_set():
            minutes = max(2, min(30, round(len(full.split()) / 90)))
            reason = "perkiraan dari panjang adegan (world_advance tidak dipanggil)"
            before = (self.world.state(chat_id, ids[:start]).get("status", {}).get("player") or {}).get("location")
            after = (self.world.state(chat_id, self.store.path_ids(chat_id, head=mid)).get("status", {}).get("player") or {}).get("location")
            trip = self.world.travel_minutes(c["cards"], before, after) if before and after else None
            if trip:
                minutes, reason = trip + max(0, minutes // 2), f"perjalanan {before} → {after} ({trip} menit) dan adegan"
            self.world.advance(chat_id, mid, minutes, reason)
            recorded.append(f"world_advance: {reason}, {minutes} menit")
        self.store.side_log("state_check", {"recorded": recorded,
                                            "transcript": [x for x in msgs if x["role"] in ("assistant", "tool")]}, chat_id, mid)
        return recorded

    def _left_behind(self, c, st):
        """Characters whose record still has them with the player (the player's name in their activity, mood or plans)
        at another place than the player's: "Emma (Kafe deket kampus: lunch bareng Hanz)". Stale since the player left."""
        persona = ((c["cards"].get("persona") or {}).get("name") or "").strip()
        status = st.get("status") or {}
        here = (status.get("player") or {}).get("location")
        if not persona or not isinstance(here, str) or not here.strip():
            return []
        names = {persona.lower(), persona.split()[0].lower()}
        out = []
        for who, s in status.items():
            if who == "player" or not isinstance(s, dict):
                continue
            loc = s.get("location")
            if not isinstance(loc, str) or not loc.strip() or Invariants.same_place(loc, here):
                continue
            for key, val in s.items():
                if key == "location" or not isinstance(val, str):
                    continue
                if any(re.search(r"(?i)(?<!\w)" + re.escape(n) + r"(?!\w)", val) for n in names):
                    out.append(f"{who} ({loc}: {key} '{val[:80]}')")
                    break
        return out[:8]

    @staticmethod
    def _range(text, default):
        m = re.match(r"\s*(\d+)\s*-\s*(\d+)", str(text or ""))
        return tuple(sorted((int(m.group(1)), int(m.group(2))))) if m else default

    def _json(self, text):
        """The first JSON object in a model answer, or None (never raises on bad JSON)."""
        t = (text or "").strip()
        t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
        dec = json.JSONDecoder()
        for n, mt in enumerate(re.finditer(r"\{", t)):
            if n >= 50:
                break
            try:
                obj, _ = dec.raw_decode(t[mt.start():])
            except ValueError:
                continue
            if isinstance(obj, dict):
                return obj
        return None

    @traced("choices")
    def _choices(self, chat_id, c, path):
        gm = self.prompt.gm(c)
        np_ = self._range(gm.get("choice_problems"), (1, 3))
        no = self._range(gm.get("choice_options"), (3, 5))
        ns = self._range(gm.get("choice_sentences"), (1, 2))
        recent = []
        for x in path[::-1]:
            for p in (x["meta"].get("choices") or {}).get("problems", []):
                recent += p.get("options", [])
            if len(recent) >= 25:
                break
        lang = self.prompt.style(c).get("narration_lang") or "Indonesia"
        instr = CHOICES_INSTRUCTION.format(np=f"{np_[0]}-{np_[1]}", no=f"{no[0]}-{no[1]}", ns=f"{ns[0]}-{ns[1]}", lang=lang,
                                           recent="\n".join(f"- {o}" for o in recent[:25]) or "-")
        for attempt in range(2):
            kw = self.prompt.side_kwargs(c, retry=attempt > 0)
            acc = self.llm.complete(self.prompt.side(chat_id, instr), kwargs=kw,
                                    sampling={**self.prompt.sampling(c), "temperature": 1.1},
                                    max_tokens=3000 + self.prompt.think_budget(c, kw), tools=self.tools.specs(c), stop=self.stop)
            data = self._json(acc["content"])
            if not data:
                continue
            problems = []
            for p in data.get("problems", [])[:np_[1]]:
                q = str(p.get("question", "")).strip()
                opts = []
                for o in p.get("options", []):
                    o = str(o).strip()
                    n = len(TXT.sentences(o))
                    if not o or n > ns[1] + 1:
                        continue
                    if any(TXT.jaccard(o, r) > 0.5 for r in recent + opts):
                        continue
                    opts.append(o)
                if q and len(opts) >= 2:
                    problems.append({"question": q, "options": opts[:no[1]]})
            if problems:
                return {"problems": problems}
        return None

    # ---------- fact check ----------

    @traced("fact", ids=True)
    def _fact_check(self, chat_id, mid, announce, stop=None):
        # foreground (announce / strict) stops with Stop; background checks stop when the user sends something
        stop = stop or (self.stop if announce else self.bg_cancel)
        c = self.prompt.ctx(chat_id)
        world = c["cards"].get("world")
        real = not world or (world["data"].get("realworld") or "ya") == "ya"
        m = self.store.msg(mid)
        if not m or not m["content"].strip():
            return
        path = self.store.path(chat_id, head=mid)
        claims_task = FACTCHECK_CLAIMS.format(kind="about the real world" if real else "about the story world")
        if self.prompt.checker_full(c):
            msgs, tools = self.prompt.side(chat_id, claims_task, path=path), self.tools.specs(c)
        else:
            msgs, tools = self.prompt.audit_msgs(chat_id, claims_task, path, reply=self._turn_text(path, mid)[0],
                                                 budget=12000), None
        acc = self.llm.complete(msgs, kwargs=self.prompt.side_kwargs(c), sampling={"temperature": 0.3},
                                max_tokens=3000 + self.prompt.think_budget(c), tools=tools, stop=stop)
        if acc["finish"] == "stopped" or stop.is_set():
            if not announce:
                self.fact_jobs.insert(0, (chat_id, mid))  # interrupted by a new message: check it again later
            return []
        data = self._json(acc["content"]) or {}
        warnings = []
        for claim in (data.get("claims") or [])[:6]:
            if stop.is_set():
                if not announce:
                    self.fact_jobs.insert(0, (chat_id, mid))
                return []
            known = self.mem.fact_lookup(claim, world["id"] if world else None, limit=3)
            if any(TXT.jaccard(claim, k["claim"]) >= 0.5 for k in known):
                continue
            if real:
                found = json.loads(WEB.wiki_search(claim, [x.strip() for x in ((world or {}).get("data", {}).get("wiki_lang") or "en").split(",")], 3))
                if not found.get("results"):
                    continue
                top = found["results"][0]
                page = json.loads(WEB.wiki_read(top["title"], top["lang"], 8000))
                source, text = page.get("url", top["url"]), page.get("text", "")
            else:
                source = "lore and story book"
                text = self.stories.canon_text(c["story"]["id"], visible=self.store.visible_ids(chat_id), chat_id=chat_id) if c["story"] else ""
                text += "\n" + "\n".join(f"{e['title']}: {e['text']}" for e in self.mem.lore_triggered(c["mem"]["card_ids"], claim))
            if not text.strip():
                continue
            v = self.llm.complete(self.prompt.side(chat_id, FACTCHECK_VERIFY.format(claim=claim, source=source, text=text[:8000]),
                                                   path=path),
                                  kwargs=self.prompt.side_kwargs(c), sampling={"temperature": 0.2},
                                  max_tokens=2000 + self.prompt.think_budget(c), tools=self.tools.specs(c), stop=stop)
            verdict = self._json(v["content"]) or {}
            said = verdict.get("verdict")
            said = ("true" if said else "false") if isinstance(said, bool) else str(said or "").strip().lower()
            # "true"/"false" from the English prompt; "benar"/"salah" from a model still answering the old one
            if said in ("false", "salah"):
                warnings.append({"claim": claim, "correction": verdict.get("correction", ""), "source": source})
            if real and verdict.get("fact") and said in ("true", "false", "benar", "salah"):
                self.mem.fact_save(verdict["fact"], source, "", world["id"] if world else None, 0.8)
        self.store.side_log("fact_check", {"claims": data.get("claims") or [], "warnings": warnings}, chat_id, mid)
        m = self.store.msg(mid)
        if not m:
            return warnings  # deleted while it was being checked
        for w in warnings:
            NOTES.add(chat_id, mid, "archivist", "fact", f"Wrong fact: {w['claim']}", "high",
                      evidence=str(w.get("source", ""))[:200], fix=w.get("correction", ""), ttl=5)
        self.store.patch_meta(mid, fact_warnings=warnings, fact_checked=True)
        self.emit("history", chat_id)
        if announce:
            self.emit("toast", {"text": f"Fact check: {len(warnings)} wrong claim(s)." if warnings else "Fact check: nothing wrong."})
        return warnings

    # ---------- card change proposals ----------

    def propose_cards(self, chat_id, stop=None):
        """Ask the model which character cards should change after what happened; you approve each in the Story tab."""
        c = self.prompt.ctx(chat_id)
        if c["kind"] not in ("rp", "group") or not c["cards"]["character"]:
            return []
        fields = ", ".join(f["key"] for f in self.cards.schema("character")["fields"] if f.get("visibility") != "ui")
        acc = self.llm.complete(self.prompt.side(chat_id, CARD_PROPOSALS.format(fields=fields)), kwargs=self.prompt.side_kwargs(c),
                                sampling={"temperature": 0.4}, max_tokens=6000 + self.prompt.think_budget(c),
                                tools=self.tools.specs(c), stop=stop or self.stop)
        if acc["finish"] == "stopped":
            return []
        by_name = {}
        for ch in c["cards"]["character"]:
            for n in [ch["name"]] + list(ch["data"].get("aliases") or []):
                by_name[str(n).lower()] = ch
        keys = {f["key"] for f in self.cards.schema("character")["fields"]}
        out = []
        for p in ((self._json(acc["content"]) or {}).get("proposals") or [])[:6]:
            if not isinstance(p, dict):
                continue
            ch = by_name.get(str(p.get("card", "")).lower())
            field = str(p.get("field", ""))
            if not ch or field not in keys or p.get("value") in (None, ""):
                continue
            pid = self.store.x("INSERT INTO card_proposals (chat_id, card_id, field, value, reason, created) VALUES (?, ?, ?, ?, ?, ?)",
                               (chat_id, ch["id"], field, json.dumps(p["value"], ensure_ascii=False), str(p.get("reason", ""))[:500],
                                time.time()))
            out.append(pid)
        if out:
            self.emit("toast", {"text": f"{len(out)} card change proposal(s) await your approval (Story tab)."})
        self.store.side_log("card_proposals", {"answer": acc["content"], "saved": out}, chat_id)
        return out

    def proposals(self, chat_id):
        rows = self.store.q("SELECT p.*, c.name AS card_name FROM card_proposals p JOIN cards c ON c.id = p.card_id "
                            "WHERE p.chat_id = ? ORDER BY p.id DESC LIMIT 50", (chat_id,))
        for r in rows:
            r["value"] = json.loads(r["value"])
        return rows

    def decide_proposal(self, chat_id, pid, accept):
        p = self.store.one("SELECT * FROM card_proposals WHERE id = ? AND status = 'menunggu'", (int(pid),))
        if not p:
            return False
        if accept and not self.cards.get(p["card_id"]):
            self.store.x("UPDATE card_proposals SET status = 'ditolak' WHERE id = ?", (p["id"],))
            return False
        if accept:
            self.cards.set_field(p["card_id"], p["field"], json.loads(p["value"]))
            sid = (self.store.chat(chat_id) or {}).get("story_id")
            card = self.cards.get(p["card_id"])
            if sid and card:
                self.stories.pending(sid, chat_id, f"Card {card['name']} · {p['field']}: {json.loads(p['value'])}"[:600])
        self.store.x("UPDATE card_proposals SET status = ? WHERE id = ?", ("diterima" if accept else "ditolak", p["id"]))
        return True

    # ---------- continuity ----------

    def continuity_data(self, chat_id, mid):
        """What the check compares the reply with: who is where and in what state, what the named people know,
        the dice of this turn, and how each speaks."""
        c = self.prompt.ctx(chat_id)
        path = self.store.path(chat_id, head=mid)
        ids = [x["id"] for x in path]
        full, _ = self._turn_text(path, mid)
        st = self.world.state(chat_id, ids)
        status = self.world.with_schedule(st, c["cards"])
        here = (status.get("player") or {}).get("location") or "?"
        low = full.lower()
        lines = [f"Player location: {here}"]
        for ch in c["cards"]["character"]:
            s = status.get(ch["name"]) or {}
            names = [ch["name"]] + list(ch["data"].get("aliases") or [])
            named = any(n and n.lower() in low for n in names)
            guess = " (estimated from the schedule)" if s.get("location_from") == "jadwal" else ""
            lines.append(f"- {ch['name']}: location {s.get('location') or '?'}{guess}, condition {s.get('keadaan') or 'hidup'}"
                         + ("" if named else " (not mentioned in this answer)"))
            if named:
                core = self.cards.render(ch, mode="all", limit=1500)
                if core:
                    lines.append("  card (what they know themselves):\n  " + core.replace("\n", "\n  "))
                heads = KNOW.relevant(chat_id, ch["name"], full, limit=12, upto=ids)
                if heads:
                    lines.append("  memories:\n" + "\n".join("  " + KNOW.line(r) for r in heads))
                samples = ch["data"].get("speech_samples") or []
                if samples:
                    lines.append("  example lines: " + " / ".join(f'"{x}"' for x in samples[:5]))
        start, end = self._turn_start(path, mid)
        dice = [d for i in ids[start:end + 1] for d in self.world.dice_for([i]).get(i, [])]
        if dice:
            lines.append("This turn's dice results:\n" + "\n".join(
                f"- {d['event']}: {'SUCCESS' if d['success'] else 'FAILURE'} ({d['odds']:.0%})" for d in dice))
        return "\n".join(lines), full

    @traced("continuity", ids=True)
    def _continuity_check(self, chat_id, mid, announce=False, stop=None):
        stop = stop or (self.stop if announce else self.bg_cancel)
        c = self.prompt.ctx(chat_id)
        m = self.store.msg(mid)
        if not m or c["kind"] not in ("rp", "group"):
            return []
        data, full = self.continuity_data(chat_id, mid)
        if not full.strip():
            return []
        path = self.store.path(chat_id, head=mid)
        if self.prompt.checker_full(c):
            msgs = self.prompt.side(chat_id, CONTINUITY_CHECK.format(data=data), path=path)
        else:
            msgs = self.prompt.audit_msgs(chat_id, CONTINUITY_CHECK.format(data=data), path, reply=full, cards=False)
        tools = self.tools.specs(c) if self.prompt.checker_full(c) else None  # the story's prefix (cache) or none
        data_json = None
        for attempt in range(2):
            kw = self.prompt.side_kwargs(c, retry=attempt > 0)
            acc = self.llm.complete(msgs, kwargs=kw, sampling={"temperature": 0.2},
                                    max_tokens=4000 + self.prompt.think_budget(c, kw), tools=tools, stop=stop)
            if acc["finish"] == "stopped" or stop.is_set():
                if not announce:
                    self.continuity_jobs.insert(0, (chat_id, mid))
                return []
            data_json = self._json(acc["content"])
            if data_json is not None:
                break
        if data_json is None:  # empty or cut off: that is a failed check, not a clean one
            self.store.patch_meta(mid, continuity_error=f"empty or cut-off answer (finish={acc['finish']})")
            if announce:
                self.emit("toast", {"text": "Continuity check failed: the model's answer was empty or cut off.", "kind": "warn"})
            return []
        issues = []
        for i in (data_json.get("issues") or []) if isinstance(data_json, dict) else []:
            if isinstance(i, dict) and str(i.get("text", "")).strip():
                issue = {k: str(i.get(k, ""))[:400] for k in ("kind", "who", "text", "fix", "evidence")
                         if k in ("kind", "who", "text", "fix") or i.get(k)}
                issue["severity"] = Notes.severity(i.get("severity"), "high")
                issues.append(issue)
        if not self.store.msg(mid):
            return []  # deleted while it was being checked
        for i in issues[:8]:
            NOTES.add(chat_id, mid, "archivist", i.get("kind") or "continuity", i["text"], i.get("severity") or "mid",
                      i.get("who", ""), i.get("evidence", ""), i.get("fix", ""), ttl=5 if i.get("severity") == "high" else 3)
        self.store.patch_meta(mid, continuity=issues[:8], continuity_checked=True)
        self.store.side_log("continuity", {"issues": issues, "data": data}, chat_id, mid)
        self.emit("history", chat_id)
        if announce:
            self.emit("toast", {"text": f"Continuity check: {len(issues)} issue(s)." if issues else "Continuity check: all clear."})
        return issues

    @traced("guard", ids=True)
    def _character_guard(self, chat_id, mid, announce=False, stop=None):
        """The character guard: voice (against the card and the voice bank: lines the character really said in this
        story), the narrator playing the player's part, the language, knowledge in the scene. Small context; findings
        go on the board (and in the reply's meta for the UI)."""
        stop = stop or (self.stop if announce else self.bg_cancel)
        c = self.prompt.ctx(chat_id)
        m = self.store.msg(mid)
        if not m or c["kind"] not in ("rp", "group"):
            return []
        path = self.store.path(chat_id, head=mid)
        full, _ = self._turn_text(path, mid)
        if not full.strip():
            return []
        start, _ = self._turn_start(path, mid)
        user = (self._turn_user(chat_id, mid) or {}).get("content") or ""
        got = self._guard_ask(chat_id, c, path, path[:start], full, user, stop)
        if got is None:  # interrupted: checked again later
            if not announce:
                self.guard_jobs.insert(0, (chat_id, mid))
            return []
        issues, err = got
        if not self.store.msg(mid):
            return []
        if err:
            self.store.patch_meta(mid, guard_error=err)
            return []
        for i in issues[:8]:
            NOTES.add(chat_id, mid, "guard", i["kind"], i["text"], i["severity"], i["who"], i["evidence"], i["fix"],
                      ttl=5 if i["severity"] == "high" else 3)
        self.store.patch_meta(mid, guard=issues[:8], guard_checked=True)
        self.store.side_log("guard", {"issues": issues}, chat_id, mid)
        self.emit("history", chat_id)
        if announce:
            self.emit("toast", {"text": f"Character guard: {len(issues)} issue(s)." if issues else "Character guard: all clear."})
        return issues

    def _guard_ask(self, chat_id, c, path, before, full, user, stop):
        """The guard's request and its validated findings: (issues, error) or None when it was stopped. before: the
        path up to the turn (the voice bank reads only what was said before this reply)."""
        persona = (c["cards"].get("persona") or {}).get("name") or "the player"
        lines = [f"Player character: {persona}", f"Narration language: {self.prompt.narration_lang(c) or 'English'}"]
        low = full.lower()
        if user:
            lines.append("What the player wrote this turn (the reply may show its results, nothing more):\n" + user[:1500])
        for ch in c["cards"]["character"]:
            names = [ch["name"]] + list(ch["data"].get("aliases") or [])
            if not any(n and n.lower() in low for n in names):
                continue
            bits = [f"- {ch['name']}"]
            samples = [str(x) for x in (ch["data"].get("speech_samples") or [])][:4]
            if samples:
                bits.append("  card example lines: " + " / ".join(f'"{s}"' for s in samples))
            voice = self.prompt.voice_lines(c, before, ch, full, k=4)
            if voice:
                bits.append("  lines they said earlier in this story: " + " / ".join(f'"{v}"' for v in voice))
            ids = [x["id"] for x in before]
            upto = [x["id"] for x in path]  # knowledge as it stood at this reply (it may be swiped away by now)
            heads = KNOW.relevant(chat_id, ch["name"], full, limit=5, upto=upto)
            if heads:
                bits.append("  knows or believes: " + " / ".join(r["text"][:200] for r in heads))
            hidden = KNOW.secrets_from(chat_id, ch["name"], ids, c["mem"].get("card_ids") or [], upto=upto)
            if hidden:
                bits.append("  does NOT know: " + " / ".join(hidden))
            lines.append("\n".join(bits))
        data = "\n".join(lines)
        full_mode = self.prompt.checker_full(c)
        msgs = self.prompt.side(chat_id, CHARACTER_GUARD + "\n\n" + data, path=path) if full_mode else \
            self.prompt.audit_msgs(chat_id, CHARACTER_GUARD, path, reply=full, data=data)
        tools = self.tools.specs(c) if full_mode else None
        got, acc = None, None
        for attempt in range(2):
            kw = self.prompt.side_kwargs(c, retry=attempt > 0)
            acc = self.llm.complete(msgs, kwargs=kw, sampling={"temperature": 0.2},
                                    max_tokens=3000 + self.prompt.think_budget(c, kw), tools=tools, stop=stop)
            if acc["finish"] == "stopped" or (stop is not None and stop.is_set()):
                return None
            got = self._json(acc["content"])
            if got is not None:
                break
        if not isinstance(got, dict):
            return [], f"empty or cut-off answer (finish={(acc or {}).get('finish')})"
        issues = []
        for i in got.get("issues") or []:
            if not isinstance(i, dict) or not str(i.get("text", "")).strip():
                continue
            kind = str(i.get("kind") or "voice").lower()
            if kind not in ("voice", "acts_for_player", "language", "knowledge"):
                kind = "voice"
            issue = {"kind": kind, **{k: str(i.get(k, ""))[:400] for k in ("who", "text", "evidence", "fix")},
                     "severity": Notes.severity(i.get("severity"), "mid")}
            # a quote that is not in the reply is not evidence: the finding is kept, at most as a minor one
            ev = issue["evidence"].strip().strip('"“”')
            if ev and ev[:40].lower() not in full.lower() and issue["severity"] == "high":
                issue["severity"] = "mid"
            issues.append(issue)
        return issues, ""

    GM_BRIEF_TIMEOUT = 600  # seconds: it thinks at the chat's level first; a busy asked slot still gives up at last

    def _turn_plan(self, chat_id, c, head, reuse=False):
        """The GM plan of this player turn: asked once and kept on the player's message (meta gm_plan, \"\" for no plan),
        so a strict or language rewrite and a retry after a broken reply follow the same verdict and dice plan.
        A reroll (a new version the player asked for) asks again."""
        path = self.store.path(chat_id, head=head)
        if not path or path[-1]["role"] != "user" or path[-1].get("ooc"):
            return None
        if (self.prompt.gm(c).get("gm_brief") or "tidak") != "ya" or os.environ.get("QCHAT_GM_BRIEF") == "0":
            return None
        um = path[-1]
        if reuse and "gm_plan" in um["meta"]:
            return um["meta"]["gm_plan"] or None
        if reuse:
            return None  # a rewrite of a turn that ran without a plan stays without one
        plan = self._gm_brief(chat_id, c, path) or ""
        self.store.patch_meta(um["id"], gm_plan=plan)
        return plan or None

    @traced("gm_brief")
    def _gm_brief(self, chat_id, c, path):
        """The GM plan before a reply (GM setting gm_brief = ya): examiner + navigator in one small request (SENNA):
        can the player's action work, how to steer if not (consequences, an NPC, more information; never a flat no),
        dice, who reacts, where the scene goes. A failure costs nothing but the plan."""
        if (self.prompt.gm(c).get("gm_brief") or "tidak") != "ya" or os.environ.get("QCHAT_GM_BRIEF") == "0":
            return None
        if not path or path[-1]["role"] != "user" or path[-1].get("ooc"):
            return None
        st = self.world.state(chat_id, [m["id"] for m in path])
        data = [f"World time: {st['time_text']}"]
        threads = THREADS.list(chat_id, now=st["time"])
        if threads:
            data.append("Open threads:\n" + "\n".join(THREADS.line(r) for r in threads[:10]))
        gm = self.prompt.gm(c)
        for k in ("consequences", "npc_behavior", "dice", "lethality", "realism"):
            if gm.get(k):
                data.append(f"GM {k}: {str(gm[k])[:400]}")
        scen = (c["cards"].get("scenario") or {}).get("data") or {}
        for k, v in scen.items():
            if v and isinstance(v, (str, list)) and k not in ("greetings",):
                data.append(f"Scenario {k}: {str(v)[:400]}")
        typed = (path[-1].get("meta") or {}).get("typed") or path[-1]["content"] or ""
        msgs = self.prompt.audit_msgs(chat_id, GM_BRIEF, path[:-1], reply=typed[:3000], data="\n".join(data)[:6000],
                                      budget=16000, label="The player's message")
        try:
            with LLM_CLIENT.lane(LLM.ASKED):
                kw = self.prompt.side_kwargs(c)
                acc = self.llm.complete(msgs, kwargs=kw, sampling={"temperature": 0.4},
                                        max_tokens=700 + self.prompt.think_budget(c, kw), stop=self.stop,
                                        timeout=self.GM_BRIEF_TIMEOUT)
        except Exception as e:
            self.store.side_log("gm_brief", {"error": f"{type(e).__name__}: {e}"[:300]}, chat_id)
            return None
        got = self._json(acc.get("content") or "")
        if not isinstance(got, dict):
            return None
        bits = []
        verdict = str(got.get("verdict") or "").strip()
        if verdict:
            bits.append(f"the action is {verdict.replace('_', ' ')}" + (f" ({got.get('why')})" if got.get("why") else ""))
        steer = str(got.get("steer") or "none")
        if steer in ("consequences", "npc", "information"):
            bits.append({"consequences": "steer by showing its consequences", "npc": "steer through an NPC who is present",
                         "information": "steer by giving more information"}[steer])
        for k, label in (("dice", "dice"), ("beat", "next beat")):
            v = str(got.get(k) or "").strip()
            if v and v.lower() != "none":
                bits.append(f"{label}: {v}")
        def as_list(v):  # a model may answer "Rina" instead of ["Rina"]
            return v if isinstance(v, list) else [v] if isinstance(v, str) and v.strip() else []
        npcs = [str(x) for x in as_list(got.get("npcs")) if x and str(x).lower() != "none"][:4]
        if npcs:
            bits.append("reacting: " + ", ".join(npcs))
        th = [str(x) for x in as_list(got.get("threads")) if x and str(x).lower() != "none"][:2]
        if th:
            bits.append("threads to touch if natural: " + ", ".join(th))
        if not bits:
            return None
        self.store.side_log("gm_brief", {"plan": got}, chat_id)
        return (Prompt.GM_PLAN_HEAD + " (the GM's plan; follow it, never mention it; the player's own words and choices "
                "always win): " + "; ".join(bits) + ".")[:1200]

    def _parallel(self, fns):
        """Run checkers side by side, each in its own thread in the background lane (llama.cpp slots 2-3, vLLM low
        priority). Returns their results in order; one that fails gives None (logged) and never breaks the others."""
        out = [None] * len(fns)

        def run(i, fn):
            try:
                with LLM_CLIENT.lane(LLM.BACKGROUND):
                    out[i] = fn()
            except Exception as e:
                self.store.side_log("checker_error", {"error": f"{type(e).__name__}: {e}"[:500]}, None)
        if len(fns) == 1:
            run(0, fns[0])
            return out
        ts = [threading.Thread(target=run, args=(i, fn), daemon=True) for i, fn in enumerate(fns)]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        return out

    # ---------- tree operations ----------

    def _turn_user(self, chat_id, mid):
        """The user message a bot message answers."""
        cur = self.store.msg(mid)
        while cur and cur["role"] != "user":
            cur = self.store.msg(cur["parent_id"]) if cur["parent_id"] else None
        return cur

    def reroll(self, chat_id, mid):
        u = self._turn_user(chat_id, mid)
        if u is None:
            self.emit("toast", {"text": "No user message to answer again.", "kind": "warn"})
            return
        self.run(self._turn_from, chat_id, u["id"])

    def _turn_from(self, chat_id, head):
        """Answer from a given message (reroll, a stopped turn, a failed turn)."""
        self.store.set_head(chat_id, head)
        self.emit("history", chat_id)
        self._respond(chat_id)

    def _respond(self, chat_id, extra=None, pending_estimate=0):
        chat = self.store.chat(chat_id) or {}
        head = self.store.msg(chat.get("head_id")) if chat.get("head_id") else None
        ooc = bool(head and head["role"] == "user" and head["ooc"])
        if chat.get("kind") == "group" and (chat.get("settings") or {}).get("group_mode") == "single" and not ooc:
            return self._group_round(chat_id, extra, pending_estimate)
        return self._turn(chat_id, extra=extra, pending_estimate=pending_estimate)

    MAX_SPEAKERS = 3

    def _group_round(self, chat_id, extra=None, pending_estimate=0):
        """One character per reply: the model picks who reacts next, that character's reply is generated on its own;
        up to MAX_SPEAKERS per turn, or until it hands the turn back to the player."""
        c = self.prompt.ctx(chat_id)
        names = self._speakers(chat_id, c)
        forced = c["settings"].get("speaker")
        spoken = []
        for k in range(min(self.MAX_SPEAKERS, max(1, len(names)))):
            if self.stop.is_set():
                break
            if k == 0 and forced:
                who = self.tools._holder(chat_id, forced)
                who = who if who and who != "player" else forced
                self.store.chat_settings(chat_id, speaker=None)
            else:
                who = self._next_speaker(chat_id, c, names, spoken, first=k == 0)
                if not who:
                    break
            # Each speaker writes after the previous one: its instruction rides along every round of its own turn
            # (not stored with the player's message), it writes a short part, and its checks cover only that part.
            err = self._turn(chat_id, extra=list(extra or []) if k == 0 else None, also=[self._speaker_note(who)],
                             pending_estimate=pending_estimate if k == 0 else 0, group_note=False, seg_after=k > 0,
                             speaker=who, length_override=False)
            spoken.append(who)
            if err:
                break

    @staticmethod
    def _speaker_note(who):
        return (f"This turn only {who} speaks and acts, 1-3 paragraphs. Start with **{who}**. Do not write other "
                f"characters or the player's actions.")

    def _speakers(self, chat_id, c):
        """Characters who can speak now: not dead, gone, held, or unconscious; those in the scene when anyone is."""
        ids = self.store.path_ids(chat_id)
        st = self.world.state(chat_id, ids)
        where = self.world.with_schedule(st, c["cards"])
        path = self.store.path(chat_id, ids=ids[-3:]) if ids else []
        recent = "\n".join(m["content"] for m in path)
        able = [ch for ch in c["cards"]["character"]
                if str((where.get(ch["name"]) or {}).get("keadaan") or "").lower() not in
                ("mati", "pergi", "tewas", "meninggal", "ditahan", "pingsan")]
        if (where.get("player") or {}).get("location"):  # a known place: only those there (or named) can answer
            here = {ch["name"] for ch in self.prompt.present_characters(c, recent, where)}
            names = [ch["name"] for ch in able if ch["name"] in here] or [ch["name"] for ch in able]
        else:  # nobody's place is known: the whole group is in the scene
            names = [ch["name"] for ch in able]
        return names or [ch["name"] for ch in c["cards"]["character"]]

    @traced("speaker")
    def _next_speaker(self, chat_id, c, names, spoken, first=False):
        msgs = self.prompt.side(chat_id, NEXT_SPEAKER.format(names=", ".join(names), spoken=", ".join(spoken) or "-"))
        data = None
        for attempt in range(2):
            kw = self.prompt.side_kwargs(c, retry=attempt > 0)
            acc = self.llm.complete(msgs, kwargs=kw, sampling={"temperature": 0.4}, max_tokens=300 + self.prompt.think_budget(c, kw),
                                    tools=self.tools.specs(c), stop=self.stop)
            data = self._json(acc["content"])
            if data is not None or self.stop.is_set():
                break
        left = [n for n in names if n not in spoken]
        who = (data or {}).get("next")
        if who:
            name = self.tools._holder(chat_id, who)
            if name in left:
                return name
        # the first speaker of a round is never skipped: the player is waiting for someone to answer
        return left[0] if first and left else None

    def swipe(self, chat_id, mid, direction):
        m = self.store.msg(mid)
        if m["role"] == "user":
            sib = [k for k in self.store.children(chat_id, m["parent_id"]) if self.store.msg(k)["role"] == "user"]
            cur = mid
        else:
            u = self._turn_user(chat_id, mid)
            parent = u["id"] if u else None
            sib = [k for k in self.store.children(chat_id, parent) if self.store.msg(k)["role"] == "assistant"]
            path_ids = set(self.store.path_ids(chat_id))
            cur = next((k for k in sib if k in path_ids), sib[0] if sib else mid)
        if len(sib) < 2:
            if m["role"] != "user" and direction > 0:
                self.reroll(chat_id, mid)
            return
        i = (sib.index(cur) + direction) % len(sib)
        self.store.set_head(chat_id, self.store.deepest(chat_id, sib[i]))
        self.emit("history", chat_id)
        self.emit("panels", chat_id)

    def edit(self, chat_id, mid, text):
        m = self.store.msg(mid)
        if not m:
            return None
        if m["role"] == "user":
            self.run(self._edit_user, chat_id, mid, text)
            return None
        if m["role"] != "assistant":
            self.emit("toast", {"text": "Tool results cannot be edited.", "kind": "warn"})
            return None
        # the edited text is a plain answer: a copied tool call without its results would be cut from the prompt
        nid = self.store.add_message(chat_id, m["parent_id"], "assistant", text, m["reasoning"], meta={"edited": True})
        # The edit replaces the reply on the active branch, so what the reply recorded (time, status, what characters
        # learned, threads, feelings, fired timeline events, language points) comes along, as with Continue.
        self._carry_effects(mid, nid)
        self.emit("history", chat_id)
        self.emit("panels", chat_id)
        return nid

    def _carry_effects(self, old_mid, new_mid):
        """A copy of a reply that takes the original's place gets the original's recorded effects."""
        self.store.clone_effects(old_mid, new_mid)
        for r in self.store.q("SELECT id, text FROM memories WHERE message_id = ?", (new_mid,)):
            self.mem.emb.enqueue("mem", r["id"], r["text"])
        for r in self.store.q("SELECT id, text FROM knowledge WHERE message_id = ?", (new_mid,)):
            EMB.enqueue("know", r["id"], r["text"])

    def _edit_user(self, chat_id, mid, text):
        m = self.store.msg(mid)
        typed = m["meta"].get("typed", m["content"])
        # keep what the attachments added: their text blocks after the typed text, and the images/videos
        tail = m["content"][len(typed):] if m["content"].startswith(typed) else ""
        media = [{k: a[k] for k in ("kind", "mime", "name", "data")} for a in self.store.attachments([mid]).get(mid, [])]
        meta = {k: v for k, v in m["meta"].items() if k not in ("ephemeral", "correction", "gm_plan")}
        meta["typed"] = text
        uid = self.store.add_message(chat_id, m["parent_id"], "user", text + tail, meta=meta, ooc=bool(m["ooc"]), media=media)
        self.emit("history", chat_id)
        if (self.store.chat(chat_id) or {}).get("kind") in ("rp", "group") and not m["ooc"]:
            self._player_wrote(chat_id, uid, text)
        self._respond(chat_id)

    def continue_msg(self, chat_id, mid):
        m = self.store.msg(mid)
        if not m:
            return
        if m["role"] in ("user", "tool"):
            # Nothing to continue yet: answer from here. A turn stopped after a tool call goes on with its tool loop.
            self.run(self._turn_from, chat_id, mid)
            return
        self.run(self._continue, chat_id, mid)

    def _continue(self, chat_id, mid):
        try:
            self._continue_inner(chat_id, mid)
        finally:
            self.emit("live", {})
            self.emit("history", chat_id)

    def _continue_inner(self, chat_id, mid):
        c = self.prompt.ctx(chat_id)
        m = self.store.msg(mid)
        if self.store.children(chat_id, mid):
            # Later turns hang on this reply: writing into it would change their history. Continue a copy instead,
            # as a new branch; the old branch keeps its turns.
            old_mid = mid
            mid = self.store.add_message(chat_id, m["parent_id"], "assistant", m["content"], m["reasoning"],
                                         meta={**m["meta"], "continued_from": mid}, status=m["status"])
            self._carry_effects(old_mid, mid)
            m = self.store.msg(mid)
        self.store.set_head(chat_id, mid)
        live = {"active": True, "content": m["content"], "reasoning": "", "tools": [], "phase": "Continuing…", "chat_id": chat_id}
        self.emit("live", live)
        instr = ("Continue your last answer exactly from its last word, without repeating and without a lead-in. "
                 "Do not write the player's speech or decisions.")
        base = m["content"].rstrip()

        def on_delta(acc):
            live["content"] = base + ("\n\n" if acc["content"][:1] == "\n" else " ") + acc["content"]
            live["phase"] = ""
            self.emit("live", live)
        acc = self.llm.chat(self.prompt.side(chat_id, instr, path=self.store.path(chat_id, head=mid)), tools=self.tools.specs(c),
                            kwargs=self.prompt.kwargs(c), sampling=self.prompt.sampling(c),
                            max_tokens=self._default_max_tokens(c), on_delta=on_delta, stop=self.stop, tool_choice="none")
        more = (acc["content"] or "").strip()
        if more:
            joiner = "\n\n" if acc["content"].startswith("\n") or base.endswith((".", "!", "?", "”", '"', "»")) else " "
            self.store.update_message(mid, content=TXT.dedupe_parens(base + joiner + more), status="final")

    def delete_msg(self, chat_id, mid):
        m = self.store.msg(mid)
        if not m:
            return
        sub, frontier = [], [mid]
        while frontier:
            cur = frontier.pop()
            sub.append(cur)
            frontier += self.store.children(chat_id, cur)
        with self.store.lock:
            self.store.purge_messages(sub)
            for i in range(0, len(sub), 500):
                part = sub[i:i + 500]
                marks = ",".join("?" * len(part))
                for t, col in (("attachments", "message_id"), ("status_events", "message_id"), ("world_events", "message_id"),
                               ("dice_log", "message_id"), ("chapters", "message_id"), ("summaries", "node_id"), ("messages", "id")):
                    self.store.conn.execute(f"DELETE FROM {t} WHERE {col} IN ({marks})", part)
                for m_id in part:
                    self.store.conn.execute("DELETE FROM vectors WHERE kind = 'msg' AND ref_id BETWEEN ? AND ?",
                                            (m_id * 100, m_id * 100 + 99))
            self.store.conn.commit()
        head = (self.store.chat(chat_id) or {}).get("head_id")
        if head in sub or head is None:
            self.store.set_head(chat_id, m["parent_id"])
        self.store._changed()
        self.emit("history", chat_id)
        self.emit("panels", chat_id)

    def branch_here(self, chat_id, mid):
        self.store.set_head(chat_id, mid)
        self.emit("history", chat_id)
        self.emit("toast", {"text": "New branch: the next message branches from here."})

    def pin(self, mid, on):
        self.store.update_message(mid, pinned=int(bool(on)))

    def choose(self, chat_id, text):
        return self.send(chat_id, text)

    # ---------- time skip and world tick ----------

    def time_skip(self, chat_id, label):
        minutes = World.minutes(label)
        if minutes <= 0:
            return
        if minutes > self.tools.MAX_ADVANCE:  # years of world time in one step break the clock's date arithmetic
            self.emit("toast", {"text": f"A time skip can be at most {World.fmt_span(self.tools.MAX_ADVANCE)}.",
                                "kind": "warn"})
            return
        self.run(self._time_skip, chat_id, label, minutes, queue_text=label)

    def _time_skip(self, chat_id, label, minutes):
        chat = self.store.chat(chat_id)
        uid = self.store.add_message(chat_id, chat["head_id"], "user", f"(Time skip: {label})", meta={"time_skip": label,
                                                                                                         "typed": f"Time skip {label}"})
        ids = self.store.path_ids(chat_id)
        t0 = self.world.state(chat_id, ids)["time"]
        self.world.advance(chat_id, uid, minutes, f"lompat {label}")
        self.emit("history", chat_id)
        self._tick(chat_id, t0, minutes, f"The player skips time ({label}) and goes about a normal routine.", head=uid)
        self._offscreen_done(chat_id, t0 + timedelta(minutes=minutes))
        if self.stop.is_set():
            return  # stopped during the world tick: no empty reply (Continue on the skip writes it later), as in _send
        self._turn(chat_id)  # the time skip note comes from the user message (a reroll gets it too)

    def suggest_fame(self, chat_id, stop=None):
        """Pamor suggestions for the story's characters (latest card versions), ten cards per request. Rows for the UI
        table; nothing is saved here."""
        stop = stop or self.stop
        c = self.prompt.ctx(chat_id)
        sid = (c["story"] or {}).get("id")
        chars = self.prompt.stories.cards_of(sid, latest=True)["character"] if sid else []
        kw = self.prompt.side_kwargs(c)
        rows = []
        try:
            for i in range(0, len(chars), 10):
                if stop.is_set():
                    break
                part = chars[i:i + 10]
                self.emit("status", f"Drafting fame suggestions {min(i + 10, len(chars))}/{len(chars)}…")
                text = "\n\n".join(self.prompt.cards.render(ch, mode="all", limit=900) for ch in part)
                msgs = [{"role": "system", "content": "You help put a story together. Answer only JSON."},
                        {"role": "user", "content": FAME_SUGGEST.format(n=len(chars), cards=text)}]
                try:
                    acc = self.llm.complete(msgs, kwargs=kw, sampling={"temperature": 0.3},
                                            max_tokens=3000 + self.prompt.think_budget(c, kw), stop=stop)
                    items = (self._json(acc["content"]) or {}).get("items") or []
                except Exception:
                    items = []
                got = {str(x.get("name", "")).strip().lower(): x for x in items if isinstance(x, dict)}
                for ch in part:
                    x = got.get(ch["name"].strip().lower()) or {}
                    fame = fame_level(x.get("fame"))
                    now = self.prompt.fame(ch)
                    rows.append({"card_id": ch["id"], "name": ch["name"], "current": now,
                                 "fame": fame or now,
                                 "fame_for": str(x.get("fame_for") or ch["data"].get("fame_for") or "")[:200],
                                 "reason": str(x.get("reason") or "")[:300]})
        finally:
            self.emit("status", "")
        return rows

    OFFSCREEN_HOURS = 4

    def _offscreen_span(self, chat_id, c=None):
        """(world time of the last off-screen move, now, minutes since) on the active branch when it is due, else None."""
        if not self.store.chat(chat_id):
            return None
        c = c or self.prompt.ctx(chat_id)
        try:
            hours = float(self.prompt.gm(c).get("offscreen_hours", self.OFFSCREEN_HOURS) or 0)
        except (TypeError, ValueError):
            hours = self.OFFSCREEN_HOURS
        if hours <= 0:
            return None
        now = self.world.state(chat_id, self.store.path_ids(chat_id))["time"]
        sync = TXT.parse_datetime((self.store.chat(chat_id) or {}).get("settings", {}).get("offscreen_sync") or "")
        if not sync or sync > now:  # the first time, or the branch went back in time: count from here
            self._offscreen_done(chat_id, now)
            return None
        minutes = int((now - sync).total_seconds() // 60)
        return (sync, now, minutes) if minutes >= hours * 60 else None

    def _offscreen_done(self, chat_id, t):
        self.store.chat_settings(chat_id, offscreen_sync=t.strftime("%Y-%m-%d %H:%M"))

    def _queue_offscreen(self, chat_id, c=None):
        if chat_id not in self.offscreen_jobs and self._offscreen_span(chat_id, c):
            self.offscreen_jobs.append(chat_id)

    def _offscreen(self, chat_id, stop=None):
        """Characters away from the player's scene follow their agendas for the world time that passed in play (runs in
        the background; a new message stops it and it runs again later)."""
        span = self._offscreen_span(chat_id)
        if not span:
            return
        sync, now, minutes = span
        stop = stop or self.stop
        self.emit("status", "The off-screen world moves…")
        try:
            ran = self._tick(chat_id, sync, minutes, "That time passed during the player's scene. Move only the characters and "
                                                     "parties who are NOT in the same scene as the player; do not change the "
                                                     "characters in the player's scene.", stop=stop)
        finally:
            self.emit("status", "")
        # Cut short by a new message after some calls ran: what they recorded stays, so the span counts as moved. Running
        # it again would move the same hours twice (the same events, twice the travel).
        if not stop.is_set() or ran:
            self._offscreen_done(chat_id, now)
            self.emit("panels", chat_id)

    def _tick(self, chat_id, t0, minutes, why, head=None, stop=None):
        """The world acts over a span of world time (tool calls only). Returns how many calls ran; a stop is checked
        between calls, and the calls not run yet are left undone."""
        stop = stop or self.stop
        c = self.prompt.ctx(chat_id)
        allowed = {"world_event", "status_update", "roll", "tell", "knowledge_add", "thread_close", "thread_open"}
        tools = self.tools.specs(c)  # the chat's full list: same prompt prefix as the turns (cache); allowed limits what runs
        t1 = t0 + timedelta(minutes=minutes)
        instr = TICK_INSTRUCTION.format(span=World.fmt_span(minutes), t0=World.fmt_time(t0), t1=World.fmt_time(t1), why=why)
        instr += "\nUse only world_event, status_update, tell, knowledge_add, roll, thread_open, and thread_close."
        if self.prompt.narration_lang(c):
            instr += f" Write event texts and notes in {self.prompt.narration_lang(c)}."
        top = [ch["name"] for ch in c["cards"]["character"] if self.prompt.fame(ch) in TOP_FAME]
        if top:
            instr += ("\nBest-known characters: " + ", ".join(top[:15]) + ". Their agendas come first, and other characters "
                      "often talk or gossip about them (tell).")
        due = [r for r in THREADS.list(chat_id, now=t1) if r["overdue"]]
        if due:
            instr += ("\nStory threads that went overdue during that time (decide the consequences with world_event; "
                      "thread_close when they are over):\n" + "\n".join(THREADS.line(r) for r in due[:8]))
        msgs = self.prompt.side(chat_id, instr)
        head = head or self.store.chat(chat_id)["head_id"]
        ran = 0
        for _ in range(3):
            acc = self.llm.chat(msgs, tools=tools, kwargs=self.prompt.kwargs(c), sampling=self.prompt.sampling(c),
                                max_tokens=12000, stop=stop)
            calls = [v for _, v in sorted(acc["calls"].items())]
            if not calls or stop.is_set() or acc["finish"] == "stopped":
                break
            msgs.append({"role": "assistant", "content": acc["content"], "tool_calls": [
                {"id": cl["id"] or f"t{i}", "type": "function", "function": {"name": cl["name"], "arguments": cl["arguments"] or "{}"}}
                for i, cl in enumerate(calls)]})
            for i, cl in enumerate(calls):
                if stop.is_set():  # a new message: the rest of this tick waits (the log shows what was left)
                    res = json.dumps({"error": "cancelled (a new message arrived)"})
                else:
                    res, _, _ = self.tools.call(chat_id, head, cl["name"], cl["arguments"], allowed=allowed)
                    ran += 1
                msgs.append({"role": "tool", "tool_call_id": cl["id"] or f"t{i}", "content": res})
            if stop.is_set():
                break
        self.store.side_log("world_tick", {"why": why, "from": str(t0), "minutes": minutes, "calls": ran,
                                           "stopped": stop.is_set(),
                                           "transcript": [m for m in msgs if m["role"] in ("assistant", "tool")]},
                            chat_id, head)
        return ran

    def _idle_loop(self):
        while not self.dead:
            time.sleep(30)
            try:
                self._idle_once()
            except Exception:
                pass

    def _idle_once(self):
        # checks, compaction, the AFK and off-screen ticks: behind the story and what the reader asked for
        with LLM_CLIENT.lane(LLM.BACKGROUND):
            self._idle_work()

    def _idle_work(self):
        if self.dead or self.importing or self.busy or self.bg_busy or not self.servers.ready():
            return
        # Claim the slot atomically, then look again: a Load sets its flag outside the engine lock.
        if not self.try_bg():
            return
        if self.importing or self.busy or self.dead:
            self.end_bg()
            return
        # Embed whatever is new (messages, summaries, lore, events...) every few minutes while idle.
        if EMB.ready() and time.time() - (self.backfilled or 0) > 300:
            self.backfilled = time.time()
            threading.Thread(target=EMB.backfill, daemon=True).start()
        try:
            while self.fact_jobs and not self.busy and not self.bg_cancel.is_set():
                chat_id, mid = self.fact_jobs.pop(0)
                self._fact_check(chat_id, mid, False)
            while (self.continuity_jobs or self.guard_jobs) and not self.busy and not self.bg_cancel.is_set():
                # the archivist and the guard read the same reply side by side (two background slots)
                fns = []
                if self.continuity_jobs:
                    chat_id, mid = self.continuity_jobs.pop(0)
                    if self.store.msg(mid):
                        fns.append(lambda chat_id=chat_id, mid=mid: self._continuity_check(chat_id, mid, False))
                if self.guard_jobs:
                    gchat, gmid = self.guard_jobs.pop(0)
                    if self.store.msg(gmid):
                        fns.append(lambda gchat=gchat, gmid=gmid: self._character_guard(gchat, gmid, False))
                if fns:
                    self._parallel(fns)
            while self.offscreen_jobs and not self.busy and not self.bg_cancel.is_set():
                self._offscreen(self.offscreen_jobs.pop(0), stop=self.bg_cancel)
            chat_id = self.active_chat
            chat = self.store.chat(chat_id) if chat_id else None
            if not chat:
                return
            if chat["kind"] in ("rp", "group") and os.environ.get("QCHAT_SOURCE_CHECK", "1") != "0" \
                    and not self.busy and not self.bg_cancel.is_set():
                turns = self._player_turn_count(chat_id)
                if turns - int(chat["settings"].get("source_turn") or 0) >= self.SOURCE_EVERY:
                    self.store.chat_settings(chat_id, source_turn=turns)  # first: a failing check is not retried in a loop
                    try:
                        self._source_check(chat_id, stop=self.bg_cancel)
                    except Exception as e:
                        self.store.side_log("sources", {"error": f"{type(e).__name__}: {e}"[:300]}, chat_id)
            idle = time.time() - self.last_activity
            if idle > 120 and time.time() - self.dedup_at > 1800 and not self.busy and not self.bg_cancel.is_set():
                # memory housekeeping: near copies merged (reranker-confirmed, undoable), stale notes closed
                self.dedup_at = time.time()
                try:
                    merged = self.mem.dedup(stop=self.bg_cancel)
                    if merged:
                        self.store.side_log("memory_dedup", {"merged": merged}, chat_id)
                    NOTES.clean(chat_id, None)
                except Exception as e:
                    self.store.side_log("memory_dedup", {"error": f"{type(e).__name__}: {e}"[:300]}, chat_id)
            maxc = self.llm.max_context()
            used = self.last_used.get(chat_id, 0)
            if maxc and used > self.IDLE_COMPACT_AT * maxc and idle > 60 and not self.busy:
                # Runs while the player is away, so a turn rarely has to wait for it (a turn compacts at 90%).
                # Sending a message cancels it; finished pieces stay, the rest is done later.
                note = " (send a message to cancel; finished parts are kept)"
                # run() marks the engine busy before it sets the cancel flag: clear first, then look at busy.
                if self.bg_cancel.is_set() or self.importing:
                    return
                self.compactor.cancel.clear()
                if self.busy or self.bg_cancel.is_set() or self.importing:
                    return
                if time.time() < self.compact_backoff.get(chat_id, 0):
                    return  # it failed recently: wait instead of retrying every 30 s
                self.emit("status", "Idle compaction…" + note)
                c = self.prompt.ctx(chat_id)
                try:
                    self.last_used[chat_id] = self.compactor.maybe(chat_id, self.tools.specs(c), self.tools,
                                                                   lambda m: self.emit("status", m + note), force=False,
                                                                   threshold=self.IDLE_COMPACT_AT, clear_cancel=False,
                                                                   reserve=self._default_max_tokens(c))
                    self._compaction_note(chat_id)
                except Exception as e:
                    self.compact_backoff[chat_id] = time.time() + 15 * 60
                    self.store.side_log("compaction_error", {"error": f"{type(e).__name__}: {e}"}, chat_id)
                    self.emit("toast", {"text": f"Idle compaction failed: {type(e).__name__}: {str(e)[:300]}. "
                                                f"Retrying in 15 minutes (or click Compact).", "kind": "error", "long": True})
                    return
                finally:
                    self.emit("status", "")
                if self.last_used[chat_id] > self.IDLE_COMPACT_AT * maxc and not self.compactor.cancel.is_set():
                    self.compact_backoff[chat_id] = time.time() + 10 * 60  # nothing left it could shrink: wait
                self.emit("history", chat_id)
                # only after a real compaction (new epoch), not every time the loop finds the context full
                if chat["kind"] in ("rp", "group") and not self.busy and not self.bg_cancel.is_set() \
                        and (self.store.chat(chat_id) or {}).get("epoch") != chat.get("epoch"):
                    self.emit("status", "Drafting card change proposals…")
                    try:
                        self.propose_cards(chat_id, stop=self.bg_cancel)
                    finally:
                        self.emit("status", "")
            if chat["kind"] in ("rp", "group"):
                c = self.prompt.ctx(chat_id)
                gm = self.prompt.gm(c)
                try:
                    every, scale = float(gm.get("tick_minutes") or 0), float(gm.get("afk_scale") or 0)
                except ValueError:
                    every, scale = 0, 0
                if not every or not scale:
                    return
                with self.afk_lock:  # the player's next message advances AFK time too: one of them takes each span
                    now_chat = self.store.chat(chat_id) or {}
                    # The checks above can take minutes: a branch switched meanwhile must not get the AFK time on the
                    # branch it left. The next idle tick takes the span on the new branch.
                    if now_chat.get("head_id") != chat["head_id"]:
                        return
                    sync = now_chat.get("settings", {}).get("world_sync") or time.time()
                    if not (idle > every * 60 and time.time() - sync > every * 60 and not self.busy):
                        return
                    minutes = min(int((time.time() - sync) / 60 * scale), 60 * 24 * 30)  # as in _catch_up
                    ids = self.store.path_ids(chat_id)
                    head = now_chat["head_id"]
                    t0 = self.world.state(chat_id, ids)["time"]
                    before = self.world.last_event_id(chat_id)
                    self.world.advance(chat_id, head, minutes, "AFK")
                    self.store.chat_settings(chat_id, world_sync=time.time())
                self.emit("status", "The world moves on…")
                self._tick(chat_id, t0, minutes, AFK_NOTE, head=head, stop=self.bg_cancel)
                self._offscreen_done(chat_id, t0 + timedelta(minutes=minutes))
                self._away_notice(chat_id, before, minutes)
                self.emit("status", "")
                self.emit("panels", chat_id)
        finally:
            self.bg_busy = False

    # ---------- side features ----------

    def _impersonate(self, chat_id, hint):
        c = self.prompt.ctx(chat_id)
        persona = (c["cards"].get("persona") or {}).get("name")
        instr = (f"Write a draft of the next message for the player{f' ({persona})' if persona else ''}, in the same style as "
                 f"the player's earlier messages. One to three sentences, from the player's point of view, with no narration "
                 f"of other characters. {('Direction: ' + hint) if hint else ''} Write only the draft.")
        acc = self.llm.complete(self.prompt.side(chat_id, instr), kwargs=self.prompt.kwargs(c), sampling=self.prompt.sampling(c),
                                max_tokens=6000, tools=self.tools.specs(c), stop=self.stop)
        draft = (acc["content"] or "").strip()
        self.store.side_log("impersonate", {"hint": hint, "draft": draft}, chat_id)
        self.emit("compose", draft)

    def _studio_change(self, chat_id, request):
        """'/studio ...' or '((ubah: ...))' during RP: the model edits cards or the story book through tools."""
        c = self.prompt.ctx(chat_id)
        allowed = {"canon_set", "status_update", "memory_save", "memory_update"}
        tools = [t for t in self.tools.specs(c) if t["function"]["name"] in allowed] + TOOL_CARD_EDIT
        msgs = self.prompt.side(chat_id, f"Change request from the player (outside the story): {request}\n"
                                         f"If what changes is a lasting trait of a character, the world, or the style, use "
                                         f"card_update (cards). If what changes is the state of the story, use canon_set / "
                                         f"status_update / memory_save. Answer briefly with what was changed.")
        head = self.store.chat(chat_id)["head_id"]
        names = {t["function"]["name"] for t in tools}
        answered = False
        for _ in range(3):
            acc = self.llm.chat(msgs, tools=tools, kwargs=self.prompt.kwargs(c), sampling=self.prompt.sampling(c), max_tokens=8000,
                                stop=self.stop)
            calls = [v for _, v in sorted(acc["calls"].items())]
            if self.stop.is_set():
                break
            if not calls:
                answered = True
                self.store.side_log("studio_change", {"request": request, "answer": acc["content"],
                                                      "transcript": [m for m in msgs if m["role"] in ("assistant", "tool")]},
                                    chat_id, head)
                self.emit("toast", {"text": (acc["content"] or "Done.").strip()[:600], "long": True})
                break
            msgs.append({"role": "assistant", "content": acc["content"], "tool_calls": [
                {"id": cl["id"] or f"s{i}", "type": "function", "function": {"name": cl["name"], "arguments": cl["arguments"] or "{}"}}
                for i, cl in enumerate(calls)]})
            for i, cl in enumerate(calls):
                res, _, _ = self.tools.call(chat_id, head, cl["name"], cl["arguments"], allowed=names)
                msgs.append({"role": "tool", "tool_call_id": cl["id"] or f"s{i}", "content": res})
        if not answered:
            done = [m["tool_calls"][0]["function"]["name"] for m in msgs if m.get("tool_calls")]
            self.store.side_log("studio_change", {"request": request, "answer": "",
                                                  "transcript": [m for m in msgs if m["role"] in ("assistant", "tool")]},
                                chat_id, head)
            self.emit("toast", {"text": "Changes processed" + (f" ({', '.join(done)})" if done else "") + ". Check the cards and the story book.",
                                "long": True})
        self.emit("panels", chat_id)

    def variations(self, chat_id, card_id, field):
        self.run(self._variations, chat_id, card_id, field)

    def _variations(self, chat_id, card_id, field):
        card = self.cards.get(card_id)
        f = next((x for x in self.cards.visible_fields(card) if x["key"] == field), {"label": field, "type": "text"})
        c = self.prompt.ctx(chat_id)
        shape = "array" if f["type"] in ("list", "tags", "table") else "string"
        instr = (f"Give 3 clearly different alternatives for the field '{f['label']}' ({f['type']}) on card #{card_id} "
                 f"({card['name']}), consistent with the other cards. Current value: "
                 f"{json.dumps(card['data'].get(field), ensure_ascii=False)}\n"
                 f'Answer ONLY JSON: {{"options": [<{shape}>, <{shape}>, <{shape}>]}}')
        acc = self.llm.complete(self.prompt.side(chat_id, instr), kwargs=self.prompt.kwargs(c),
                                sampling={**self.prompt.sampling(c), "temperature": 1.1}, max_tokens=12000,
                                tools=self.tools.specs(c), stop=self.stop)
        data = self._json(acc["content"]) or {}
        options = (data.get("options") or [])[:3]
        self.store.side_log("variations", {"card_id": card_id, "field": field, "options": options}, chat_id)
        self.emit("variations", {"card_id": card_id, "field": field, "label": f["label"], "options": options})

    def compare(self, chat_id, a, b):
        """Two branches side by side, from the message where they split."""
        pa, pb = self.store.path_ids(chat_id, a), self.store.path_ids(chat_id, b)
        k = 0
        while k < min(len(pa), len(pb)) and pa[k] == pb[k]:
            k += 1

        def side(ids):
            return [{"id": m["id"], "role": m["role"], "content": m["content"][:4000]}
                    for m in self.store.path(chat_id, ids=ids[k:k + 16]) if m["role"] in ("user", "assistant") and m["content"]]
        return {"split_at": k, "a": side(pa), "b": side(pb), "a_id": a, "b_id": b}

    def learn(self, chat_id, text):
        self.run(self._learn, chat_id, text)

    def _learn(self, chat_id, text):
        c = self.prompt.ctx(chat_id)
        code = Lang.code(c["cards"])
        lang = Lang.LABEL.get(code) or self.prompt.style(c).get("target_lang") or "a foreign language"
        acc = self.llm.complete(self.prompt.side(chat_id, LEARN_INSTRUCTION.format(lang=lang, text=text)),
                                kwargs=self.prompt.kwargs(c), sampling={"temperature": 0.3}, max_tokens=6000,
                                tools=self.tools.specs(c), stop=self.stop)
        data = self._json(acc["content"]) or {"translation": acc["content"]}
        self.store.side_log("learn", {"text": text, "lang": lang, **data}, chat_id)
        self.emit("learn", {"text": text, "lang": lang, **data})

    def vocab_add(self, term, translation="", note="", example="", lang="", kind="word", rarity=""):
        """A card for the review deck (kind: word, sentence or mistake). False when the term is already there.
        rarity (word cards): common, uncommon, rare, epic, or "" (filled in later)."""
        now = time.time()
        if self.store.one("SELECT id FROM vocab WHERE lower(term) = lower(?)", (term,)):
            return False
        self.store.x("INSERT INTO vocab (term, lang, translation, note, example, due, created, kind, rarity) "
                     "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (term, lang, translation, note, example, now, now, kind,
                                                            str(rarity or "")))
        return True

    def vocab_due(self, limit=20):
        return self.store.q("SELECT * FROM vocab WHERE due <= ? ORDER BY due LIMIT ?", (time.time(), limit))

    def vocab_review(self, vid, grade):
        """SM-2 style: grade 0 (lupa) .. 3 (mudah). Only a due card is graded: every review moves the card at least ten
        minutes ahead, so a double click (or the same review sent twice) finds it not due and counts once. Returns
        whether the review counted."""
        grade = max(0, min(3, int(grade)))
        with self.store.lock:  # read and write together: two clicks handled side by side still count once
            v = self.store.one("SELECT * FROM vocab WHERE id = ?", (vid,))
            now = time.time()
            if not v or v["due"] > now:
                return False
            ease = max(1.3, v["ease"] + (0.1 - (3 - grade) * (0.08 + (3 - grade) * 0.02)))
            if grade == 0:
                interval, reps = 0.0, 0
            else:
                reps = v["reps"] + 1
                interval = 1.0 if reps == 1 else 3.0 if reps == 2 else v["interval"] * ease
            self.store.x("UPDATE vocab SET ease = ?, interval = ?, reps = ?, due = ? WHERE id = ?",
                         (ease, interval, reps, now + interval * 86400 + (600 if grade == 0 else 0), vid))
        self._signal(lambda: self._card_signal(v, grade))
        return True

    def _card_signal(self, v, grade):
        """A card review as a signal: a word card by its word, any other card by its id."""
        lang, words = str(v.get("lang") or ""), TXT.words(v.get("term") or "")
        one = v.get("kind") == "word" and len(words) == 1 and SignalLog.item(f"w:{lang}:{words[0]}")
        SIGNALS.add("card", one or f"v:{v['id']}", grade, self.active_chat or None, lang)

    @staticmethod
    def _signal(fn):
        """Record a learning signal; whatever goes wrong there never reaches the turn."""
        try:
            fn()
        except Exception:
            pass

    def recall_test(self, chat_id, n=5):
        self.run(self._recall_test, chat_id, n)

    def _recall_test(self, chat_id, n):
        c = self.prompt.ctx(chat_id)
        path = self.store.path(chat_id)
        sums = self.prompt.summaries_on_path(chat_id, [m["id"] for m in path])
        cut = max(([m["id"] for m in path].index(s["node_id"]) for s in sums if s["level"] == "chunk"), default=len(path) // 2)
        early = [m for m in path[:cut + 1] if m["role"] in ("user", "assistant") and len(m["content"]) > 200]
        if len(early) < 3:
            self.emit("recall", {"error": "Not enough older history to test yet."})
            return
        sample = random.sample(early, min(len(early), 6))
        text = "\n\n".join(f"[{m['role']}] {m['content'][:2500]}" for m in sample)
        qa = self._json(self.llm.complete(self.prompt.side(chat_id, RECALL_QUESTIONS.format(n=n, text=text)),
                                          kwargs=self.prompt.kwargs(c), sampling={"temperature": 0.4}, max_tokens=8000,
                                          tools=self.tools.specs(c))["content"]) or {}
        items = (qa.get("qa") or [])[:n]
        if not items:
            self.emit("recall", {"error": "Could not make the questions."})
            return
        ans = self._json(self.llm.complete(self.prompt.side(chat_id, RECALL_ANSWER.format(
            questions="\n".join(f"{i + 1}. {x['q']}" for i, x in enumerate(items)))),
            kwargs=self.prompt.kwargs(c), sampling={"temperature": 0.2}, max_tokens=8000, tools=self.tools.specs(c))["content"]) or {}
        answers = ans.get("answers") or []
        report = []
        for i, x in enumerate(items):
            got = answers[i] if i < len(answers) else ""
            score = TXT.jaccard(got, x["a"])
            ok = score >= 0.35 or (x["a"].strip().lower() in got.lower() and len(x["a"]) > 2)
            report.append({"q": x["q"], "expected": x["a"], "got": got, "ok": ok})
        result = {"items": report, "score": sum(r["ok"] for r in report), "total": len(report)}
        self.store.side_log("recall_test", result, chat_id)
        self.emit("recall", result)

    def switch_model(self, preset, ctx, mtp=True, embed=True, embed_model=None):
        def job():
            def log(title, text, code):
                self.emit("status", f"{title}: {'done' if code == 0 else 'failed' if code else 'running…'}")
            try:
                SERVERS.start(preset, ctx, mtp=mtp, embed=embed, log=log, embed_model=embed_model)
                self.store.meta_set("server", {"preset": preset, "ctx": ctx, "mtp": mtp, "embed": embed,
                                               "embed_model": embed_model or SERVERS.state.get("embed_model") or EMBED_DEFAULT})
                self.emit("toast", {"text": f"{preset} is starting. Wait for READY in the top bar."})
            except Exception as e:
                self.emit("toast", {"text": f"Model switch failed: {e}", "kind": "error"})
            finally:
                self.emit("status", "")
                self.emit("model", None)
        if self.busy:
            self.emit("toast", {"text": "Wait for the reply to finish first.", "kind": "warn"})
            return
        threading.Thread(target=job, daemon=True).start()
