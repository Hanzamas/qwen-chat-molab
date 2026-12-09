TRANSLATE_ID = """Translate the roleplay passage below into Indonesian for a reader who follows the story in English.
Return ONLY JSON: {{"paras": ["...", "..."]}} with exactly {n} items, one per numbered paragraph, in the same order.

How it must sound:
- Narration: Indonesian novel prose. Fluid, vivid and idiomatic, the way a good Indonesian novelist writes. Rebuild each
  sentence the way an Indonesian writer would put it; never translate word for word.
- Dialogue: street Indonesian, the way people really talk. {register} Use nggak, udah, gimana, aja, banget, gitu, kayak,
  cuma, lagi, kasih, bilang, sama, and the particles kok, sih, dong, deh, kan, tuh, nih, ya where a speaker would. Drop
  pronouns where speech drops them. Formal speakers (a lecturer to a student, officials, polite strangers) say
  Anda/Bapak/Ibu and fuller words, still natural.
- German lines: translate from the German itself, not from the English in parentheses, and leave that English out.
- Keep names, places and local terms as they are (Saal 2, WG, Mensa, Hauptbahnhof, Frau, Herr). Keep **Name** speaker
  tags. Keep the meaning, the tone and every detail; add nothing.
- Never write: tersebut, merupakan, "adalah" as filler, "di mana" as a relative word, sebuah/seorang where speech drops
  them, "melakukan" + noun, "oleh karena itu", "namun demikian", "Anda" between friends, stiff passives, em dashes.
{style}
Stiff vs natural, for the feel:
- Stiff: "Kita membutuhkan seorang partner. Sepertinya Anda adalah satu-satunya yang tidak dikalahkan oleh Weber."
  Natural: "Kita butuh partner. Kayaknya cuma lo yang nggak dibantai Weber."
- Stiff: "Udara di dalam ruangan tersebut terasa berat dengan aroma kayu tua dan kopi pahit."
  Natural: "Udara di Saal 2 terasa berat oleh bau kayu tua dan kopi pahit."
- Stiff: "Dia melakukan pengecekan terhadap jam tangannya dan kemudian berjalan pergi."
  Natural: "Dia melirik jam tangannya, lalu pergi."
{voices}
Paragraphs:
{paras}"""

TRANSLATE_FIX = """These Indonesian paragraphs still read stiff or translated. Rewrite each one as natural Indonesian: novel
prose for narration, street speech for dialogue (formal speakers stay polite). Same meaning, same names, nothing added.
Avoid: tersebut, merupakan, melakukan + noun, "di mana" as a relative word, "Anda" between friends, em dashes.
Return ONLY JSON {{"paras": [...]}} with exactly {n} items.
{paras}"""

WORD_ORDER = """Break this {lang} sentence into chunks for a learner and map them to natural English and to natural,
casual Indonesian. Return ONLY JSON:
{{"chunks": [{{"text": "chunk in {lang}", "role": "verb|subject|object|place|time|negation|connector|other",
"gloss": "literal English", "gender": "m|f|n", "article": "der|die|das"}}],
"en": [{{"text": "natural English piece", "chunk": 1}}],
"id": [{{"text": "natural Indonesian piece", "chunk": 1}}]}}
Chunk numbers start at 1 and point into "chunks". "en" and "id" follow the natural word order of those languages, so the
numbers show how the order moves. Every chunk appears in "en" and in "id" (one chunk may become two pieces with the same
number; a piece that has no chunk of its own uses the number of the chunk it belongs to).
A German chunk built around a noun also has "gender" (m, f or n) and "article" (the noun's dictionary article: der, die
or das); leave both out for every other chunk.
Sentence: {text}"""

# Words that make Indonesian read translated: when a translation is full of them it is written again, once.
STIFF_ID = re.compile(r"\b(tersebut|merupakan|melakukan|oleh karena itu|namun demikian|yang mana|terhadap|sebuah|seorang)\b",
                      re.I)
ROLES = ("verb", "subject", "object", "place", "time", "negation", "connector", "other")


class Translator:
    """Indonesian versions of English story replies, shown when the reader hovers a paragraph. Made in the background
    while the reader reads (newest replies of the open chat first; a reply the reader points at jumps the queue), and
    word-order breakdowns of foreign lines, made on request and kept."""

    DEFAULT_REGISTER = "Between friends and peers: gue/lo, or aku/kamu when the moment is tender."
    AUTO_DEPTH = 3  # how many of the newest replies are translated without being asked
    # A reply that cannot be translated (the model keeps answering something unusable) is tried again later, less and
    # less often, and then left alone; the other replies go on meanwhile. Asking for it by hand starts afresh.
    MAX_TRIES = 3
    BACKOFF = (60, 300)  # seconds before the 2nd and the 3rd try

    def __init__(self, engine):
        self.engine = engine
        self.store, self.prompt, self.llm = engine.store, engine.prompt, engine.llm
        self.queue = []
        self.dead = False
        self.halt = threading.Event()  # set only when this translator is retired (the reader's Stop is for the reply)
        self._seen = None  # (chat, head, rev) last looked at for work
        self._wake = float("inf")  # when a reply that is waiting out its back-off may be tried again
        self._tries = {}  # root -> {"h": text hash, "n": failed tries, "next": not before}
        self._asked = {}  # (chat, root) -> the page's request id, for replies the reader asked for
        if os.environ.get("QCHAT_IDLE", "1") != "0":  # same switch as the engine's idle loop (tests run without it)
            threading.Thread(target=self._loop, daemon=True).start()

    def retire(self):
        self.dead = True
        self.halt.set()

    # ---------- what and when ----------

    @staticmethod
    def paras(text):
        return [p.strip() for p in re.split(r"\n\s*\n", text or "") if p.strip()]

    @staticmethod
    def digest(text):
        return hashlib.sha1((text or "").encode("utf-8")).hexdigest()[:16]

    def mode(self, chat):
        return ((chat or {}).get("settings") or {}).get("tr_id") or "auto"

    def wanted(self, chat_id):
        chat = self.store.chat(chat_id) if chat_id else None
        if not chat or chat["kind"] not in ("rp", "group") or self.mode(chat) == "off":
            return False
        narr = self.prompt.narration_lang(self.prompt.ctx(chat_id)).lower()
        return bool(narr) and not narr.startswith(("indo", "id"))

    def ask(self, chat_id, root, req=None):
        """The reader points at a reply: it goes first. req: the page's request id, answered when it fails."""
        job = (int(chat_id), int(root))
        self._tries.pop(job[1], None)  # asked by hand: earlier failures do not hold it back
        self._asked[job] = req
        if job in self.queue:
            self.queue.remove(job)
        self.queue.insert(0, job)

    def _todo(self, chat_id, depth):
        items = [it for it in self.engine.display(chat_id, 40)["items"] if it["kind"] == "bot" and not it.get("ooc")
                 and it.get("content", "").strip() and not it.get("tr_id") and not it.get("partial")]
        now, out = time.time(), []
        for it in reversed(items[-depth:]):
            t = self._tries.get(it["root"])
            if t and t["h"] == self.digest(it["content"]):  # an edit or a reroll is a new text: tried afresh
                if t["n"] >= self.MAX_TRIES:
                    continue
                if now < t["next"]:
                    self._wake = min(self._wake, t["next"])
                    continue
            out.append((chat_id, it["root"]))
        return out

    def _failed(self, chat_id, root):
        """One more failed try for this reply's text; the next one waits longer."""
        item = next((it for it in self.engine.display(chat_id, 200)["items"] if it["kind"] == "bot" and it["root"] == root),
                    None)
        h = self.digest((item or {}).get("content") or "")
        t = self._tries.get(root)
        n = (t["n"] if t and t["h"] == h else 0) + 1
        wait = self.BACKOFF[min(n, len(self.BACKOFF)) - 1]
        self._tries[root] = {"h": h, "n": n, "next": time.time() + wait}
        if len(self._tries) > 500:  # old replies are never looked at again
            for k in list(self._tries)[:250]:
                self._tries.pop(k, None)

    def _next_auto(self):
        chat_id = self.engine.active_chat
        chat = self.store.chat(chat_id) if chat_id else None
        if not chat or self.mode(chat) != "auto":
            return None
        key = (chat_id, chat.get("head_id"), getattr(self.store, "rev", None))
        if key == self._seen and time.time() < self._wake:
            return None
        self._seen, self._wake = key, float("inf")
        if not self.wanted(chat_id):
            return None
        todo = self._todo(chat_id, self.AUTO_DEPTH)
        if todo:
            self._seen = None  # more may be left after this one
        return todo[0] if todo else None

    def _loop(self):
        while not self.dead and not self.engine.dead:
            time.sleep(2)
            try:
                self._once()
            except Exception:
                pass

    def _once(self):
        e = self.engine
        if self.dead or e.busy or e.bg_busy or e.importing or e.dead or not e.servers.ready():
            return
        if not e.try_bg():  # claim first: finding the next job reads the database for a while
            return
        try:
            job = self.queue.pop(0) if self.queue else self._next_auto()
        except Exception:
            e.end_bg()
            raise
        if not job:
            e.end_bg()
            return
        try:
            if e.busy:
                self.queue.insert(0, job)
                return
            error = ""
            try:
                # a reply the reader asked for goes before background work, never before the story
                with LLM_CLIENT.lane(LLM.ASKED if job in self._asked else LLM.BACKGROUND):
                    ok = self.translate(*job, stop=e.bg_cancel)
            except Exception as ex:  # the server failed: a failed try like an unusable answer
                ok, error = False, f"{type(ex).__name__}: {str(ex)[:200]}"
            if ok:
                self._tries.pop(job[1], None)
                self._asked.pop(job, None)
            elif e.bg_cancel.is_set() and not self.dead:
                self.queue.insert(0, job)  # a message was sent meanwhile: do it after that turn
            else:
                # given up for now: the next reply's turn (never the same one again at once, every tick)
                self._failed(*job)
                if job in self._asked:
                    self._answer_failure(job, self._asked.pop(job), error)
        finally:
            e.end_bg()

    def _answer_failure(self, job, req, error=""):
        """A reply the reader asked for could not be translated: the page stops waiting for it."""
        chat_id, root = job
        if not error:
            error = ("Indonesian versions are only made for story chats with English narration."
                     if not self.wanted(chat_id) else "Couldn't translate this reply. Try again in a moment.")
        self.engine.emit("translate", {"chat_id": chat_id, "root": root, "req": req, "error": error})

    # ---------- the work ----------

    def _ask_json(self, c, text, max_tokens, stop, temperature=0.6):
        msgs = [{"role": "system", "content": "You translate fiction. Answer only with JSON."},
                {"role": "user", "content": text}]
        kw = self.prompt.side_kwargs(c)  # the chat's thinking level: nothing here turns it down
        acc = self.llm.complete(msgs, kwargs=kw, sampling={"temperature": temperature, "top_p": 0.95},
                                max_tokens=max_tokens + self.prompt.think_budget(c, kw), stop=stop or self.halt)
        return self.engine._json(acc["content"]) or {}

    @traced("translate", ids=True)
    def translate(self, chat_id, root, stop=None):
        """Translate one reply (a bot turn, keyed by its first message) and keep it with that message. True when done."""
        stop = stop or self.halt
        if not self.wanted(chat_id):
            return False
        item = next((it for it in self.engine.display(chat_id, 200)["items"] if it["kind"] == "bot" and it["root"] == root), None)
        if not item or not item.get("content", "").strip():
            return False
        src = self.paras(item["content"])
        c = self.prompt.ctx(chat_id)
        style = (self.prompt.style(c).get("id_style") or "").strip()
        low = item["content"].lower()
        voices = []
        for ch in c["cards"]["character"]:
            names = [ch["name"]] + list(ch["data"].get("aliases") or [])
            if any(n and str(n).lower() in low for n in names):
                how = str(ch["data"].get("speech_style") or ch["data"].get("role") or "").strip().replace("\n", " ")[:160]
                voices.append(f"- {ch['name']}: {how}" if how else f"- {ch['name']}")
        prompt = TRANSLATE_ID.format(
            n=len(src), register=self.DEFAULT_REGISTER if not style else "",
            style=f"The reader wants this flavor: {style}" if style else "",
            voices=("How the characters in it speak:\n" + "\n".join(voices)) if voices else "",
            paras="\n\n".join(f"{i + 1}. {p}" for i, p in enumerate(src)))
        budget = len(item["content"]) // 2 + 1500
        out = None
        for attempt in range(2):
            if stop.is_set():
                return False
            got = self._ask_json(c, prompt + ("" if not attempt else f"\n\nExactly {len(src)} items, one per paragraph."),
                                 budget, stop)
            paras = [str(x).strip() for x in (got.get("paras") or []) if str(x).strip()]
            if len(paras) == len(src):
                out = paras
                break
        if not out:
            return False
        words = sum(len(p.split()) for p in out)
        if len(STIFF_ID.findall(" ".join(out))) >= max(3, words // 120) and not stop.is_set():
            fixed = self._ask_json(c, TRANSLATE_FIX.format(n=len(out), paras="\n\n".join(f"{i + 1}. {p}" for i, p in enumerate(out))),
                                   budget, stop, temperature=0.7)
            fixed = [str(x).strip() for x in (fixed.get("paras") or []) if str(x).strip()]
            if len(fixed) == len(out):
                out = fixed
        with self.store.lock:  # read and write at once: the learning pack writes into the same meta
            m = self.store.msg(root)
            if not m:
                return False
            self.store.update_message(root, meta={**(m.get("meta") or {}), "tr_id": {"h": self.digest(item["content"]),
                                                                                       "paras": out}})
        self.engine.emit("history", chat_id)
        return True

    QUOTES_OPEN, QUOTES_CLOSE = "\"“„«", "\"”“»"

    @classmethod
    def wo_key(cls, text):
        """(the sentence as kept, its cache key). Spaces and quote marks around the whole sentence do not count, so
        the background breakdown and a click on the same line meet in one entry."""
        text = re.sub(r"\s+", " ", str(text or "")).strip()
        if len(text) > 2 and text[0] in cls.QUOTES_OPEN and text[-1] in cls.QUOTES_CLOSE:
            text = text[1:-1].strip()
        text = text[:400]
        return text, "wo:" + cls.digest(text)

    @staticmethod
    def wo_parse(text, got):
        """A breakdown from a model answer ({chunks, en, id}), checked; None when it has no chunks."""
        chunks = []
        for x in (got or {}).get("chunks") or []:
            if not isinstance(x, dict) or not x.get("text"):
                continue
            ch = {"text": str(x.get("text", "")), "role": x.get("role") if x.get("role") in ROLES else "other",
                  "gloss": str(x.get("gloss", ""))}
            gender = str(x.get("gender") or "").strip().lower()[:1]
            if gender in ("m", "f", "n"):  # a noun chunk: its gender and dictionary article
                ch["gender"] = gender
                art = str(x.get("article") or "").strip().lower()
                ch["article"] = art if art in ("der", "die", "das") else {"m": "der", "f": "die", "n": "das"}[gender]
            chunks.append(ch)
        if not chunks:
            return None

        def side(name):
            out = []
            for x in got.get(name) or []:
                try:
                    k = int(x.get("chunk"))
                except (TypeError, ValueError, AttributeError):
                    continue
                if 1 <= k <= len(chunks) and str(x.get("text", "")).strip():
                    out.append({"text": str(x["text"]), "chunk": k})
            return out
        return {"text": text, "chunks": chunks, "en": side("en"), "id": side("id")}

    @traced("word_order")
    def word_order(self, chat_id, text, lang_label="German", stop=None):
        """Chunks of a foreign line with roles and a literal gloss, and their order in natural English and Indonesian.
        Kept per sentence: asking again costs nothing (the background breakdown fills the same entries).
        stop: this request's own (the reader's Stop is for the reply and stays set until the next one starts)."""
        text, key = self.wo_key(text)
        if not text:
            return None
        cached = self.store.meta_get(key)
        if cached:
            return cached
        c = self.prompt.ctx(chat_id)
        got = self._ask_json(c, WORD_ORDER.format(lang=lang_label, text=text), 2500, stop or self.halt, temperature=0.3)
        data = self.wo_parse(text, got)
        if not data:
            return None
        self.store.meta_set(key, data)
        return data
