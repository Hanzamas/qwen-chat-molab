"""Propose changes to the English sentence patterns (GAME_PATTERNS["en"] in dev/cells/12d_kit.py) from the sentences
they missed in play, and test each proposal on the eval sets. It never changes a pattern: a human reads the proposals
and applies one by hand (then runs dev/eval_patterns.py and tests/test_pattern_eval.py).

The misses come from the app: Quality checks, "Copy misses" (JSON lines {"pattern", "sentence", "at"}), saved to a
file. For each pattern with misses it tries a few additions to the regex, each an alternative next to the current one:
the words around the pattern's keyword in the missed sentence as written, the same with the other words left open,
and the keyword alone. Each is measured on the tuning set (tests/data/en_patterns_eval.json) and the held-out set
(tests/data/en_patterns_holdout.json): precision and recall of that pattern before and after, and how many of the
misses it now catches. A proposal is marked "safe" when it catches a miss and keeps both sets at or above the floors
(PRECISION, RECALL of dev/eval_patterns.py) without losing recall.

    python dev/suggest_patterns.py misses.jsonl          the proposals, best first per pattern
    python dev/suggest_patterns.py misses.jsonl --json   the same as JSON
    python dev/suggest_patterns.py - < misses.jsonl      the misses from stdin

Runs the cell sources directly (no build needed), like dev/eval_patterns.py.
"""

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eval_patterns as ev  # noqa: E402

# Words that never make a pattern's keyword on their own (a regex built on them would match nearly everything).
STOP = frozenset("a an the i you he she we they it is are was were be been am do does did to of in on at for and or "
                 "but my your his her our their me him us them this that there here not no so if as with by from "
                 "have has had will would can could".split())


def read_misses(lines):
    """[{"pattern": "en_<id>", "sentence"}] from JSON lines (or one JSON list); what cannot be read is skipped."""
    text = "".join(lines).strip()
    rows = []
    if text.startswith("["):
        try:
            rows = json.loads(text)
        except ValueError:
            rows = []
    else:
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except ValueError:
                continue
    out = []
    for r in rows:
        if not isinstance(r, dict) or not str(r.get("sentence") or "").strip() or not r.get("pattern"):
            continue
        pid = str(r["pattern"]).strip()
        out.append({"pattern": pid if pid.startswith("en_") else "en_" + pid, "sentence": str(r["sentence"]).strip()})
    return out


def keywords(pat):
    """The words the pattern is about: the literal words of its regex (escapes like \\b and \\s taken out) and of its
    title, minus STOP."""
    src = re.sub(r"\\[A-Za-z]", " ", pat["re"]) + " " + (pat.get("title") or "").lower()
    return {w for w in re.findall(r"[a-z]{3,}", src) if w not in STOP}


def candidates(pat, sentence, fix):
    """Regex additions for one missed sentence: [(kind, addition)]."""
    toks = re.findall(r"[a-z']+", fix(sentence).lower())
    keys = [i for i, t in enumerate(toks) if t in keywords(pat)]
    out = []
    for i in keys[:2]:
        lo, hi = max(0, i - 2), min(len(toks), i + 3)
        words = toks[lo:hi]
        out.append(("words", r"\b" + r"\s+".join(re.escape(w) for w in words) + r"\b"))
        opened = [re.escape(w) if lo + j == i else r"[\w'’]+" for j, w in enumerate(words)]
        out.append(("open", r"\b" + r"\s+".join(opened) + r"\b"))
        out.append(("keyword", r"\b" + re.escape(toks[i]) + r"\b"))
    if not keys and len(toks) >= 3:  # no keyword: the sentence's own first words, as written (a narrow addition)
        out.append(("words", r"^\W*" + r"\s+".join(re.escape(w) for w in toks[:4]) + r"\b"))
    seen, uniq = set(), []
    for kind, add in out:
        if add not in seen:
            seen.add(add)
            uniq.append((kind, add))
    return uniq


def score(rows, key):
    r = rows[key]
    return {"precision": round(r["precision"], 3), "recall": round(r["recall"], 3), "tp": r["tp"], "fp": r["fp"],
            "fn": r["fn"], "wrong": r["wrong"][:5]}


def suggest(misses, ns=None):
    """{pattern id: {"misses": [...], "now": [sentences the pattern matches already], "before": {"tuning", "held_out"},
    "proposals": [{"kind", "addition", "regex", "caught", "tuning", "held_out", "safe"}] best first}}. Changes
    nothing."""
    ns = ns or ev.load()
    gm, fix = ns["GameMixin"], ns["en_fix_keywords"]
    pats = {p["id"]: p for p in ns["GAME_PATTERNS"]["en"]}
    tuning = json.loads(ev.DATA.read_text(encoding="utf-8"))
    held = json.loads(ev.HOLDOUT.read_text(encoding="utf-8"))

    def match(text, p, story=()):
        return gm.builder_match(text, p, story=story)["hit"]
    out = {}
    for pid in dict.fromkeys(m["pattern"] for m in misses):
        if pid not in pats:
            out[pid] = {"error": "no such pattern"}
            continue
        pat, key = pats[pid], pid[3:]
        mine = [m["sentence"] for m in misses if m["pattern"] == pid]
        now = [s for s in mine if match(s, pat) is not None]
        todo = [s for s in mine if s not in now]
        before = {"tuning": score(ev.measure(match, [pat], tuning), key),
                  "held_out": score(ev.measure(match, [pat], held), key)}
        props = []
        for kind, add in dict.fromkeys(c for s in todo for c in candidates(pat, s, fix)):
            new = {**pat, "re": f"(?:{pat['re']})|(?:{add})"}
            try:
                re.compile(new["re"], re.I)
            except re.error:
                continue
            caught = [s for s in todo if match(s, new) is not None]
            if not caught:
                continue
            after = {"tuning": score(ev.measure(match, [new], tuning), key),
                     "held_out": score(ev.measure(match, [new], held), key)}
            safe = all(after[k]["precision"] >= ev.PRECISION and after[k]["recall"] >= before[k]["recall"]
                       and after[k]["recall"] >= min(ev.RECALL, before[k]["recall"]) for k in after)
            props.append({"kind": kind, "addition": add, "regex": new["re"], "caught": caught, **after, "safe": safe})
        props.sort(key=lambda p: (not p["safe"], -len(p["caught"]), -p["tuning"]["precision"],
                                  -p["held_out"]["precision"], len(p["addition"])))
        out[pid] = {"misses": mine, "now": now, "before": before, "proposals": props[:6]}
    return out


def report(res):
    lines = []
    for pid, r in res.items():
        lines.append(f"{pid}:")
        if r.get("error"):
            lines.append(f"  {r['error']}")
            continue
        b = r["before"]
        lines.append(f"  {len(r['misses'])} missed; now matched already: {len(r['now'])}")
        lines.append(f"  before: tuning p {b['tuning']['precision']:.3f} r {b['tuning']['recall']:.3f}, held-out p "
                     f"{b['held_out']['precision']:.3f} r {b['held_out']['recall']:.3f}")
        if len(r["now"]) == len(r["misses"]):
            lines.append("  every one matches now (the typo fixing or a later change caught it): nothing to do")
        elif not r["proposals"]:
            lines.append("  no addition catches these; write one by hand")
        for i, p in enumerate(r["proposals"], 1):
            lines.append(f"  {i}. {'SAFE ' if p['safe'] else ''}add ({p['kind']}): {p['addition']}")
            lines.append(f"     catches {len(p['caught'])} of {len(r['misses']) - len(r['now'])}; tuning p "
                         f"{p['tuning']['precision']:.3f} r {p['tuning']['recall']:.3f}, held-out p "
                         f"{p['held_out']['precision']:.3f} r {p['held_out']['recall']:.3f}")
            for w in (p["tuning"]["wrong"] + p["held_out"]["wrong"])[:3]:
                lines.append(f"     would also match: {w}")
    lines.append("Nothing was changed. Apply a proposal by hand in dev/cells/12d_kit.py, then run dev/eval_patterns.py.")
    return "\n".join(lines)


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    if not args:
        print(__doc__)
        return 2
    src = sys.stdin.read() if args[0] == "-" else Path(args[0]).read_text(encoding="utf-8")
    misses = read_misses(src.splitlines(keepends=True))
    if not misses:
        print("No misses in the input (JSON lines with \"pattern\" and \"sentence\").")
        return 1
    res = suggest(misses)
    print(json.dumps(res, ensure_ascii=False, indent=1) if "--json" in argv else report(res))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
