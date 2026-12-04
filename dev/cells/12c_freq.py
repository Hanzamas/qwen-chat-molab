class Freq:
    """How common words are in German, English and Indonesian (FREQ_DATA: wordfreq's lists, Zipf 4.0 and up, about 7,000
    words each): a word's Zipf value and rank, which language a lone word belongs to, how much of a text the most common
    words cover, and how rare a word is for a learner. The lists are decoded once, on first use, under a lock.
    Self-contained: it uses no other helper of the notebook, so any cell may use it."""

    LANGS = ("de", "en", "id")
    COMMON, UNCOMMON = 500, 2000  # ranks: "common" up to 500, "uncommon" up to 2000, "rare" beyond
    FUNCTION = 100                # in a multiword term, words this common (articles, pronouns) do not decide its rarity
    MIN_ZIPF, MARGIN = 4.0, 0.5   # word_lang: at least this common, and this much more common than in any other list
    TOKEN = re.compile(r"[^\W\d_]+(?:['’\-][^\W\d_]+)*")
    _lock = threading.Lock()
    _data = None  # {lang: ({word: zipf}, {word: rank})}

    @classmethod
    def _lists(cls, lang):
        if cls._data is None:
            with cls._lock:
                if cls._data is None:
                    data = {}
                    for code, blob in FREQ_DATA.items():
                        zipf, rank = {}, {}
                        for line in zlib.decompress(base64.b85decode(blob)).decode("utf-8").split("\n"):
                            head, _, words = line.partition("|")
                            for w in words.split():
                                if w not in zipf:
                                    zipf[w] = int(head) / 10
                                    rank[w] = len(rank) + 1
                        data[code] = (zipf, rank)
                    cls._data = data
        return cls._data.get(lang) or ({}, {})

    @staticmethod
    def norm(word):
        """A word as the lists spell it: lowercase, ’ as '."""
        return str(word or "").strip().lower().replace("’", "'").strip("'-")

    @classmethod
    def tokens(cls, text):
        """The words of a text (letters only: numbers and punctuation are left out), as the lists spell them."""
        return [cls.norm(t) for t in cls.TOKEN.findall(str(text or ""))]

    @classmethod
    def zipf(cls, word, lang):
        """The word's Zipf frequency (7: the most common words, 4: about ten per million words); 0.0 when it is not in
        the list (rarer than that)."""
        return cls._lists(lang)[0].get(cls.norm(word), 0.0)

    @classmethod
    def rank(cls, word, lang):
        """1 for the most common word of the language; None when it is not in the list. A word with ' or - that the
        list does not have takes the rank of its rarest part ("geht's", "E-Mail")."""
        ranks = cls._lists(lang)[1]
        w = cls.norm(word)
        if w in ranks:
            return ranks[w]
        parts = [p for p in re.split(r"['\-]", w) if len(p) > 1]
        if len(parts) > 1 or (parts and parts[0] != w):
            got = [ranks.get(p) for p in parts]
            return max(got) if got and None not in got else None
        return None

    @classmethod
    def word_lang(cls, word):
        """The language a lone word belongs to: the one where it is common (Zipf 4.0 or more) and clearly more common
        than in the others (by 0.5); "" when that is not clear ("okay", "in", names)."""
        z = {code: cls.zipf(word, code) for code in cls.LANGS}
        best = max(z, key=z.get)
        if z[best] >= cls.MIN_ZIPF and all(z[best] - v >= cls.MARGIN for code, v in z.items() if code != best):
            return best
        return ""

    @classmethod
    def coverage(cls, text_or_words, lang, top, skip=(), known=(), unknown=()):
        """The share of the words (a text, or a list of words) among the `top` most common words of the language. Words
        in `skip` (names) are left out; words in `known` (ones the reader is known to have met) count as common; words
        in `unknown` (the reader's profile says they are not known yet) never do. 1.0 when no word is left."""
        words = cls.tokens(text_or_words) if isinstance(text_or_words, str) else \
            [t for w in text_or_words for t in cls.tokens(w)]
        skip = {t for s in skip or () for t in cls.tokens(s)}
        known = {t for s in known or () for t in cls.tokens(s)}
        unknown = {t for s in unknown or () for t in cls.tokens(s)}
        words = [w for w in words if w and w not in skip]
        if not words:
            return 1.0
        hit = 0
        for w in words:
            if w in unknown:
                continue
            r = cls.rank(w, lang)
            hit += w in known or (r is not None and r <= top)
        return hit / len(words)

    @classmethod
    def rarity(cls, term, lang):
        """How rare a word or phrase is for a learner: ("common" | "uncommon" | "rare", sure). A phrase goes by its
        rarest word (articles and other very common words aside). Not sure when that word is not in the list: compounds
        and separable verbs ("aufstehen") are often rarer there than they are for a learner."""
        ranks = [cls.rank(t, lang) for t in cls.tokens(term)]
        if not ranks:
            return "rare", False
        content = [r for r in ranks if r is None or r > cls.FUNCTION] or ranks
        if None in content:
            return "rare", False
        r = max(content)
        return ("common" if r <= cls.COMMON else "uncommon" if r <= cls.UNCOMMON else "rare"), True
