"""Write dev/cells/12c_freq_data.py: compact word-frequency lists (German, English, Indonesian) for the notebook.

Run once on a dev machine with wordfreq installed (pip install wordfreq==3.1.1); the notebook itself never needs
wordfreq. Each list keeps the words with a Zipf frequency of MIN_ZIPF or more (7: the most common words, 3: about once
per million words), grouped by Zipf rounded to a tenth, most frequent first, zlib-compressed and base85-encoded.

    python dev/make_freq.py
"""
import base64
import re
import sys
import zlib
from pathlib import Path

import wordfreq

LANGS = ("de", "en", "id")
MIN_ZIPF = 4.0
OK = re.compile(r"^[^\W\d_]+(?:['\-][^\W\d_]+)*$")
OUT = Path(__file__).resolve().parent / "cells" / "12c_freq_data.py"

HEAD = '''# Word frequencies for German, English and Indonesian (written by dev/make_freq.py; do not edit by hand).
# Derived from wordfreq {ver} by Robyn Speer (https://github.com/rspeer/wordfreq), whose data is shared under CC BY-SA 4.0
# and includes SUBTLEX (Brysbaert et al.), OpenSubtitles 2018 (Lison and Tiedemann), Wikipedia, NewsCrawl and other
# sources. This derived list is shared under CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/).
# Per language: words with a Zipf frequency of {minz} or more, as "zipf*10|word word ..." lines (most frequent first),
# zlib-compressed and base85-encoded.
FREQ_DATA = {{
'''


def pack(lang):
    groups = {}
    n = 0
    for word in wordfreq.iter_wordlist(lang, "best"):
        z = wordfreq.zipf_frequency(word, lang, wordlist="best")
        if z < MIN_ZIPF:
            break
        if OK.match(word):
            groups.setdefault(int(round(z * 10)), []).append(word)
            n += 1
    raw = "\n".join(f"{k}|{' '.join(v)}" for k, v in sorted(groups.items(), reverse=True)).encode("utf-8")
    return base64.b85encode(zlib.compress(raw, 9)).decode("ascii"), n


def main():
    ver = getattr(wordfreq, "__version__", None)
    if ver is None:
        from importlib.metadata import version
        ver = version("wordfreq")
    parts = [HEAD.format(ver=ver, minz=MIN_ZIPF)]
    for lang in LANGS:
        data, n = pack(lang)
        lines = [data[i:i + 110] for i in range(0, len(data), 110)]
        parts.append(f'    "{lang}": (  # {n} words\n' + "\n".join(f'        "{x}"' for x in lines) + "\n    ),\n")
    parts.append("}\n")
    OUT.write_text("".join(parts), encoding="utf-8", newline="\n")  # the same bytes on every OS
    print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KB)", file=sys.stderr)


if __name__ == "__main__":
    main()
