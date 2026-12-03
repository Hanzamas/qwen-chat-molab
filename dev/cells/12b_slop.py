class SLOP:
    """Tells of machine-made English prose in story narration: worn words and phrases, "not X but Y" reveals, em dashes,
    staccato fragment runs, stacked three-item lists, and sentences all of one length. Lists adapted for fiction from
    avoid-ai-writing (MIT, Conor Bronsdon), humanizer (MIT, Siqi Chen), stop-slop (MIT, Hardik Pandya) and antislop
    (MIT, Miqdad Badjuber)."""

    WORDS = ("delve", "tapestry", "testament", "palpable", "intricate", "vibrant", "realm", "beacon", "symphony",
             "bustling", "enduring", "interplay", "pivotal", "meticulous", "meticulously", "myriad", "plethora",
             "multifaceted", "nestled", "breathtaking", "kaleidoscope", "ministrations", "unspoken", "visceral",
             "electrifying", "undeniable", "unwavering", "resolute", "camaraderie")
    PHRASES = (r"a mix of \w+ and \w+", r"barely above a whisper", r"shivers? (?:ran |went )?down (?:his|her|their|your) spine",
               r"sent a shiver", r"the weight of (?:it|his|her|their|your|the moment|everything)", r"something shifted",
               r"time (?:seemed to )?(?:stood|stand|slowed) still", r"hung (?:heavy )?in the air", r"the air (?:was )?thick with",
               r"couldn'?t help but", r"a breath (?:she|he|you|they) didn'?t know", r"for what felt like (?:an eternity|hours)",
               r"in that moment", r"(?:eyes|gaze) (?:sparkling|glinting|twinkling) with", r"a smile tugg(?:ed|ing) at",
               r"maybe,? just maybe", r"(?:the )?world (?:seemed to )?(?:narrow|narrowed|fade|faded) (?:away|to)",
               r"a dance (?:as old as|of)", r"let out a (?:breath|sigh) (?:she|he|you|they) didn'?t", r"it was as if",
               r"little did (?:he|she|they|you) know", r"(?:a|the) testament to")
    NOT_BUT = (re.compile(r"\bnot (?:just |merely |only |simply )?[^.!?\n]{1,60}?,\s*but\b", re.I),
               re.compile(r"\b(?:wasn'?t|isn'?t|weren'?t|aren'?t)\s+(?:just |merely |only )?[^.!?\n]{1,50}\.\s+(?:It|He|She|They|This|That)\s+(?:was|is|were|are)\b"),
               re.compile(r"\bIt'?s not [^.!?\n]{1,50}\.\s+It'?s\b"))
    TRIAD = re.compile(r"\b\w+(?: \w+)?, \w+(?: \w+)?,? and \w+", re.I)

    @classmethod
    def tells(cls, text):
        """Short labels for what the text shows; [] when it reads clean. Dialogue in quotes is left out of the checks
        (people talk in clichés), the narration is what counts."""
        prose = re.sub(r"[\"“„«][^\"”“»\n]{0,600}[\"”“»]", " ", text or "")
        prose = re.sub(r"\([^()\n]{0,400}\)", " ", prose)
        low = prose.lower()
        out = []
        words = sorted({w for w in cls.WORDS if re.search(r"\b" + w + r"\b", low)})
        phrases = [m.group(0) for p in cls.PHRASES for m in [re.search(p, low)] if m]
        if words:
            out.append("worn words: " + ", ".join(words[:5]))
        if phrases:
            out.append("stock phrases: " + "; ".join(f'"{p}"' for p in phrases[:4]))
        nb = sum(len(r.findall(prose)) for r in cls.NOT_BUT)
        if nb:
            out.append(f"'not X but Y' reveals ×{nb}")
        dashes = prose.count("—") + prose.count(" – ")
        if dashes:
            out.append(f"em dashes ×{dashes}")
        sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", prose) if s.strip()]
        lens = [len(s.split()) for s in sents]
        run = best = 0
        for n in lens:
            run = run + 1 if n <= 4 else 0
            best = max(best, run)
        if best >= 3:
            out.append("staccato fragment run")
        triads = len(cls.TRIAD.findall(prose))
        if triads >= 3:
            out.append(f"three-item lists ×{triads}")
        if len(lens) >= 10:
            mean = sum(lens) / len(lens)
            var = sum((n - mean) ** 2 for n in lens) / len(lens)
            if mean and (var ** 0.5) / mean < 0.35:
                out.append("sentences all about the same length")
        return out
