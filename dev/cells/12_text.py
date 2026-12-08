class TXT:
    """Text utilities: search queries, counting, similarity, and the RP quality checks."""

    MONTH_NAMES = {}
    for _i, _names in enumerate([
            "januari january januar jan", "februari february februar feb", "maret march märz maerz mar mär",
            "april apr", "mei may mai", "juni june jun", "juli july jul", "agustus august aug agu",
            "september sep sept", "oktober october okt oct", "november nov", "desember december dezember des dec dez"]):
        for _n in _names.split():
            MONTH_NAMES[_n] = _i + 1
    del _i, _names, _n

    @staticmethod
    def macros(text, char="", user=""):
        """SillyTavern {{char}} / {{user}} placeholders."""
        if not isinstance(text, str) or "{{" not in text:
            return text
        if char:
            text = re.sub(r"\{\{\s*char\s*\}\}", lambda _m: char, text, flags=re.I)
        if user:
            text = re.sub(r"\{\{\s*user\s*\}\}", lambda _m: user, text, flags=re.I)
        return text

    @staticmethod
    def parse_datetime(text):
        """A date and time from what models write: 2026-11-01 07:30, 2026-11-01T07:30, 01.11.2026 07:30,
        1 November 2026 pukul 07.30, 1. November 2026, um 7:30 Uhr. Returns None when there is no full date."""
        s = str(text or "").strip()
        for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
            try:
                return datetime.strptime(s, fmt)
            except ValueError:
                pass
        clock = r"(?:[ ,T]+(?:pukul|jam|um|at|kl\.?)?\s*(\d{1,2})[:.](\d{2}))?"
        found = None
        m = re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})" + clock, s)
        if m:
            found = (m.group(1), m.group(2), m.group(3), m.group(4), m.group(5))
        if not found:
            m = re.search(r"(\d{1,2})[./](\d{1,2})[./](\d{4})" + clock, s)
            if m:
                found = (m.group(3), m.group(2), m.group(1), m.group(4), m.group(5))
        if not found:
            m = re.search(r"(\d{1,2})\.?\s+([^\W\d_]+)\.?,?\s+(\d{4})" + clock, s)
            if m and m.group(2).lower() in TXT.MONTH_NAMES:
                found = (m.group(3), TXT.MONTH_NAMES[m.group(2).lower()], m.group(1), m.group(4), m.group(5))
        if not found:
            return None
        y, mo, d, h, mi = found
        try:
            return datetime(int(y), int(mo), int(d), int(h or 0), int(mi or 0))
        except ValueError:
            return None

    STOP = {
        "id": set("""yang dan di ke dari ini itu dengan untuk pada adalah dalam tidak akan juga sudah saya aku kamu dia
            mereka kami kita ada atau bisa jadi karena oleh seperti tapi tetapi lalu kemudian saat ketika masih hanya
            lebih sangat apa siapa bagaimana mengapa kenapa mana sini sana begitu begini pun lagi telah belum harus
            sebuah seorang para nya ya tak tidak bukan agar supaya setelah sebelum sambil sementara hingga sampai
            antara tentang terhadap bagi tanpa namun maka jika kalau kan dong sih deh nah oh wah mu ku""".split()),
        "de": set("""der die das den dem des ein eine einer einem einen eines und oder aber ist sind war waren bin bist
            sein hat haben hatte ich du er sie es wir ihr mich dich sich mir dir ihm ihn uns euch nicht kein keine
            auch noch schon nur so wie was wer wo wann warum mit von zu im in am an auf aus bei nach für über unter
            vor dass ob wenn als um ja nein doch mal dann denn hier da""".split()),
        "en": set("""the a an and or but is are was were be been being have has had do does did i you he she it we they
            me him her us them my your his its our their this that these those of to in on at by for with from as
            not no so if then than there here what who when where why how all any can could would should will
            just very into over under about""".split()),
    }
    ALL_STOP = set().union(*STOP.values())
    ABBREV = {"z.b.", "d.h.", "u.a.", "usw.", "bzw.", "dr.", "hr.", "fr.", "mr.", "mrs.", "st.", "dll.", "dsb.",
              "dkk.", "no.", "nr.", "vs.", "etc.", "ca.", "sog.", "prof.", "sgt.", "lt.", "kpt.", "jl."}

    @staticmethod
    def words(text):
        return re.findall(r"\w+", (text or "").lower())

    @staticmethod
    def content_words(text):
        return [w for w in TXT.words(text) if w not in TXT.ALL_STOP and len(w) > 1 and not w.isdigit()]

    @staticmethod
    def fts_query(text, limit=20):
        """FTS5 OR-query of quoted content words, so punctuation never breaks MATCH. '' when nothing is left."""
        seen, out = set(), []
        for w in TXT.content_words(text):
            if w not in seen:
                seen.add(w)
                out.append(f'"{w}"')
            if len(out) >= limit:
                break
        return " OR ".join(out)

    @staticmethod
    def overlap(text, other):
        """How many distinct content words two texts share."""
        return len(set(TXT.content_words(text)) & set(TXT.content_words(other)))

    @staticmethod
    def jaccard(a, b):
        sa, sb = set(TXT.content_words(a)), set(TXT.content_words(b))
        return len(sa & sb) / len(sa | sb) if sa and sb else 0.0

    # ---------- counting ----------

    @staticmethod
    def paragraphs(text):
        t = (text or "").strip()
        if not t:
            return []
        blocks = [b.strip() for b in re.split(r"\n\s*\n", t) if b.strip()]
        if len(blocks) == 1 and "\n" in t:
            blocks = [b.strip() for b in t.split("\n") if b.strip()]
        return blocks

    @staticmethod
    def sentences(text):
        """Split into sentences. Quotes stay with their sentence; abbreviations and decimals do not split."""
        t = re.sub(r"\s+", " ", (text or "").strip())
        if not t:
            return []
        out, start = [], 0
        # A translation in parentheses right after a quote belongs to the same sentence, so "(" never opens one.
        for m in re.finditer(r"[.!?…]+[\"'”’»)]*(?=\s+[\"'“„«]?[A-ZÄÖÜ0-9]|\s*$)", t):
            end = m.end()
            piece = t[start:end].strip()
            last = piece.split(" ")[-1].lower()
            # "1." / "12." are ordinals or dates ("1. November"); "1916." ends a sentence
            if last in TXT.ABBREV or re.search(r"(?<!\d)\d{1,2}\.\d*$", piece):
                continue
            if piece:
                out.append(piece)
            start = end
        rest = t[start:].strip()
        if rest:
            out.append(rest)
        return out

    @staticmethod
    def shape(text):
        """(paragraph count, sentences per paragraph) of a reply."""
        paras = TXT.paragraphs(text)
        return len(paras), [len(TXT.sentences(p)) for p in paras]

    # ---------- RP checks ----------

    @staticmethod
    def opening(text, n=5):
        """The first words of a reply, without a leading **Name** speaker tag."""
        t = re.sub(r"^\s*\*\*[^*\n]{1,60}\*\*\s*[:：]?", "", (text or "").strip())
        return TXT.words(t)[:n]

    @staticmethod
    def mentions(text, item, share=0.3):
        """The text tells this item: enough of its content words appear (two, or all of a short item)."""
        words = set(TXT.content_words(item))
        if not words:
            return True
        return len(words & set(TXT.content_words(text))) >= min(len(words), max(2, round(share * len(words))))

    @staticmethod
    def repeats_opening(mine, previous):
        """A reply starts like the recent ones: the same first three words as one of them or three content words shared
        with it, the same first two words as both of the last two, or the same first word as all of the last four."""
        if len(mine) < 3:
            return False
        for p in previous:
            if p[:3] == mine[:3] or len((set(p) & set(mine)) - TXT.ALL_STOP) >= 3:
                return True
        if len(previous) >= 2 and all(p[:2] == mine[:2] for p in previous[-2:]):
            return True
        return len(previous) >= 4 and all(p[:1] == mine[:1] for p in previous[-4:])

    @staticmethod
    def repeated_phrases(text, previous, n=5, min_hits=2, top=5):
        """Word n-grams of `text` that already appeared in the previous replies (min_hits times in total)."""
        def grams(s):
            w = TXT.words(s)
            return [" ".join(w[i:i + n]) for i in range(len(w) - n + 1)]
        counts = {}
        for p in previous:
            for g in set(grams(p)):
                counts[g] = counts.get(g, 0) + 1
        hits = []
        for g in dict.fromkeys(grams(text)):
            if counts.get(g, 0) + 1 >= min_hits and len(set(g.split()) - TXT.ALL_STOP) >= 2:
                hits.append(g)
        # keep the longest distinct phrases: drop grams contained in an already kept one
        kept = []
        for g in hits:
            if not any(g in k for k in kept):
                kept.append(g)
        return kept[:top]

    @staticmethod
    def _grams(text, n):
        w = TXT.words(text)
        return [tuple(w[i:i + n]) for i in range(len(w) - n + 1)]

    @staticmethod
    def rep_score(text, previous, n=4):
        """Code-only repetition of a reply: 'overlap' = share of its word 4-grams (with at least one content word) that
        the previous replies already used; 'self' = seq-rep-4 inside the reply (1 - unique/total 4-grams; human text is
        near 0.01, looping text 0.3+). Short replies score 0."""
        grams = [g for g in TXT._grams(text, n) if set(g) - TXT.ALL_STOP]
        if len(grams) < 12:
            return {"overlap": 0.0, "self": 0.0}
        prev = set()
        for p in previous or []:
            prev.update(TXT._grams(p, n))
        uniq = set(grams)
        return {"overlap": round(len(uniq & prev) / len(uniq), 3), "self": round(1 - len(uniq) / len(grams), 3)}

    @staticmethod
    def banned_hits(text, phrases):
        low = (text or "").lower()
        return [p for p in phrases if p and p.lower() in low]

    @staticmethod
    def dedupe_parens(text):
        """Drop a parenthetical that repeats the one right before it, e.g. "(Iya.) (Iya)" -> "(Iya.)"."""
        parts = re.split(r"(\([^()\n]{1,300}\))", text or "")
        out, last = [], None
        for p in parts:
            if p.startswith("(") and p.endswith(")"):
                norm = re.sub(r"[\s.!?,…]+", " ", p[1:-1]).strip().lower()
                if norm == last:
                    while out and not out[-1].strip():
                        out.pop()
                    continue
                last = norm
            elif p.strip():
                last = None
            out.append(p)
        return "".join(out)

    @staticmethod
    def narration_language(text, expected):
        """Share of stopwords per language outside quotes. Returns (dominant language, shares)."""
        outside = re.sub(r"[\"“„«][^\"”“»]*[\"”“»]", " ", text or "")  # „German“ quotes close with “
        outside = re.sub(r"\([^()]*\)", " ", outside)
        w = TXT.words(outside)
        shares = {lang: sum(1 for x in w if x in stop) for lang, stop in TXT.STOP.items()}
        total = sum(shares.values()) or 1
        shares = {k: v / total for k, v in shares.items()}
        dominant = max(shares, key=shares.get) if w else expected
        return dominant, shares

    # Tool-call syntax written as text: Gemma's <|"|> quote token and name:tool{ form, special tokens, tool-result JSON.
    LEAK = re.compile(r'<\|"\|>|<\|/?[a-z_]{2,30}\|>|<(?:start|end)_function|(?<![\w/])[a-z]{2,12}:[a-z_]{3,30}\{|'
                      r'"(?:success|odds|roll|saved|updated|ok)":\s*[\[\d"tf]')

    @staticmethod
    def gemma_args(body):
        """Gemma's argument syntax ({key:value} with <|"|> around strings) as a dict; raises ValueError if it is not."""
        strings = []

        def keep(m):
            strings.append(m.group(1))
            return f"\x00{len(strings) - 1}\x00"
        s = re.sub(r'<\|"\|>(.*?)<\|"\|>', keep, body, flags=re.S)
        s = re.sub(r'([{,\[]\s*)([A-Za-z_][\w\- ]*?)\s*:', lambda m: f'{m.group(1)}"{m.group(2).strip()}":', s)
        s = re.sub(r':\s*([A-Za-z_][\w\- ]*?)\s*(?=[,}\]])',  # bare words as values
                   lambda m: ":" + (m.group(1) if m.group(1) in ("true", "false", "null") else json.dumps(m.group(1))), s)
        s = re.sub(r"\x00(\d+)\x00", lambda m: json.dumps(strings[int(m.group(1))]), s)
        out = json.loads(s)
        if not isinstance(out, dict):
            raise ValueError("not an object")
        return out

    @staticmethod
    def gemma_calls(text, names):
        """Tool calls written as text in Gemma's format, [prefix:]name{key:value,...}, for the tools in `names`.
        Returns ([(name, args)], text without them). An echoed result (only value:<|"|>...<|"|>) is removed, not run."""
        found, spans, i = [], [], 0
        pat = re.compile(r"(?:(?<![\w])[a-z]{1,10}:|(?<![\w:]))([a-z_][a-z0-9_]{2,40})\{")
        while True:
            m = pat.search(text or "", i)
            if not m:
                break
            i = m.end()
            if m.group(1) not in names:
                continue
            depth, j, n, in_str = 0, m.end() - 1, len(text), False
            while j < n:
                if text.startswith('<|"|>', j):
                    in_str = not in_str
                    j += 5
                    continue
                if not in_str:
                    if text[j] == "{":
                        depth += 1
                    elif text[j] == "}":
                        depth -= 1
                        if depth == 0:
                            break
                j += 1
            end = j + 1 if j < n else n
            spans.append((m.start(), end))
            i = end
            try:
                args = TXT.gemma_args(text[m.end() - 1:end])
            except (ValueError, TypeError):
                continue  # cut off or garbled: removed from the narration, not run
            if set(args) == {"value"}:
                continue  # the model repeating a tool's result: not a call
            found.append((m.group(1), args))
        rest = text or ""
        for a, b in reversed(spans):
            rest = rest[:a] + rest[b:]
        return found, re.sub(r"\n{3,}", "\n\n", rest).strip()

    @staticmethod
    def leaked_tools(text):
        return bool(TXT.LEAK.search(text or ""))

    @staticmethod
    def strip_leaks(text):
        """The text without the lines that hold leaked tool syntax."""
        keep = [ln for ln in (text or "").split("\n") if not TXT.LEAK.search(ln)]
        return re.sub(r"\n{3,}", "\n\n", "\n".join(keep)).strip()

    @staticmethod
    def is_narration(text):
        """A finished piece of narration: at least two paragraphs and a few hundred characters."""
        return len((text or "").strip()) >= 300 and len(TXT.paragraphs(text)) >= 2

    @staticmethod
    def runaway(text, repeats=12):
        """The end of the text repeats itself: one word, or a short pattern (numbers aside), many times in a row."""
        tail = re.sub(r"\d+", "#", (text or "")[-4000:].lower())
        toks = re.findall(r"\w+|[^\w\s]", tail)
        if len(toks) < repeats * 2:
            return False
        for n in range(1, 9):
            unit = toks[-n:]
            if not any(re.match(r"\w", t) for t in unit):
                continue  # "......" or "!?!?" is punctuation, not a loop
            k = 1
            while len(toks) >= (k + 1) * n and toks[-(k + 1) * n:len(toks) - k * n] == unit:
                k += 1
            if k >= repeats:
                return True
        return False

    QUOTE = re.compile(r"[\"“„«]([^\"”“»\n]{1,500})[\"”“»]")

    @staticmethod
    def lang_of(text):
        """The language with the most stopwords in the text. When no stopword is seen, or two languages tie, each word
        votes for the language whose frequency list clearly has it (Freq.word_lang), so a short line like "Kaffee
        bitte!" is found too. '' when neither decides."""
        w = TXT.words(text)
        counts = {lang: sum(1 for x in w if x in stop) for lang, stop in TXT.STOP.items()}
        best = max(counts, key=counts.get) if w else ""
        top = counts.get(best) or 0
        tied = [lang for lang, n in counts.items() if n == top]
        if w and (not top or len(tied) > 1):
            votes = {}
            for x in w:
                lang = Freq.word_lang(x)
                if lang and (not top or lang in tied):
                    votes[lang] = votes.get(lang, 0) + 1
            if votes:
                most = max(votes.values())
                won = [lang for lang, n in votes.items() if n == most]
                if len(won) == 1:
                    return won[0]
        return best if top else ""

    @staticmethod
    def lines_in(text, lang):
        """The quoted lines in `lang`, as written inside their quotes."""
        return [m.group(1) for m in TXT.QUOTE.finditer(text or "") if TXT.lang_of(m.group(1)) == lang]

    @staticmethod
    def dialogue_lines(text, lang):
        """Quoted lines in `lang`: (word count, translated) each; translated = a parenthesis follows right after."""
        out = []
        for m in TXT.QUOTE.finditer(text or ""):
            if TXT.lang_of(m.group(1)) != lang:
                continue
            out.append((len(TXT.words(m.group(1))), bool(re.match(r"\s*\(", (text or "")[m.end():m.end() + 6]))))
        return out

    @staticmethod
    def split_dialogue(text):
        """Count quote fragments followed by a short translation: the "Das..." (Itu) "...ist..." pattern.
        A fragment has an ellipsis or at most two words; a whole short sentence does not count."""
        n = 0
        for m in re.finditer(r"[\"“„]([^\"”“]{0,40})[\"”]\s*\(([^()]{1,30})\)", text or ""):
            inner = m.group(1).strip()
            if "..." in inner or "…" in inner or len(inner.split()) <= 2:
                n += 1
        return n

    ACTS_FOR_USER = re.compile(
        r"\b(kamu|Kamu|anda|Anda)\s+(berkata|bilang|menjawab|bertanya|berteriak|berbisik|mengatakan|memutuskan|"
        r"setuju|tersenyum dan berkata)\b|\b(katamu|ucapmu|jawabmu|tanyamu|bisikmu|teriakmu)\b|"
        r"\byou (say|said|reply|replied|ask|asked|decide|decided|answer|answered|shout|shouted|whisper|whispered|"
        r"agree|agreed|promise|promised|tell|told)\b", re.I)

    @staticmethod
    def acts_for_user(text, persona_name=""):
        hits = [m.group(0) for m in TXT.ACTS_FOR_USER.finditer(text or "")]
        if persona_name:
            hits += re.findall(rf"\b{re.escape(persona_name)}\s+(?:berkata|menjawab|bertanya|says|said|replies|replied|asks|"
                               rf"asked|answers|answered)\b", text or "")
        return hits

    # ---------- user input ----------

    # English names next to the original ones (bab = chapter, ingat = remember, cek = check)
    SLASH = ("ooc", "note", "reroll", "continue", "bab", "chapter", "ingat", "remember", "impersonate", "studio", "cek", "check",
             "koreksi", "fix", "correct")

    @staticmethod
    def parse_input(text):
        """-> {"kind": "slash"|"ooc"|"text", "cmd", "arg", "text"}"""
        t = (text or "").strip()
        m = re.match(r"^/(\w+)\s*(.*)$", t, re.S)
        if m and m.group(1).lower() in TXT.SLASH:
            cmd = m.group(1).lower()
            if cmd == "ooc":
                return {"kind": "ooc", "text": m.group(2).strip()}
            return {"kind": "slash", "cmd": cmd, "arg": m.group(2).strip()}
        if t.startswith("((") and t.endswith("))"):
            return {"kind": "ooc", "text": t[2:-2].strip()}
        return {"kind": "text", "text": t}
