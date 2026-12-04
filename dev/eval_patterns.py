"""Measure the English pattern judge (GameMixin.builder_match: keyword typo fixing, the regexes of GAME_PATTERNS["en"]
and the gates) on tests/data/en_patterns_eval.json (the tuning set) or tests/data/en_patterns_holdout.json (the held-out
set, written without looking at the regexes): per pattern the positives, precision, recall and the misses. For tuning
by hand; tests/test_pattern_eval.py asserts the floors on the built notebook.

    python dev/eval_patterns.py              the table, and the misses of patterns below the floors
    python dev/eval_patterns.py -v           the table and every miss
    python dev/eval_patterns.py because so   only these patterns, with their misses
    python dev/eval_patterns.py --holdout    the same on the held-out set (with -v or pattern names too)

Runs the cell sources directly (no build needed): the imports, text, frequency, kit and game cells.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CELLS = ROOT / "dev" / "cells"
DATA = ROOT / "tests" / "data" / "en_patterns_eval.json"
HOLDOUT = ROOT / "tests" / "data" / "en_patterns_holdout.json"
PRECISION, RECALL = 0.98, 0.95  # the floors the test asserts are lower (0.95, 0.90): these are the tuning targets


def load():
    # the gate cell defines Gate (the game cell's class attributes use it); its store, model and trace stay None here
    ns = {"__name__": "eval_patterns", "STORE": None, "LLM_CLIENT": None, "TRACE": None, "BANDIT": None}
    for name in ("01_imports.py", "12_text.py", "12c_freq_data.py", "12c_freq.py", "12d_kit.py", "19b_gates.py",
                 "26v_game.py"):
        exec(compile((CELLS / name).read_text(encoding="utf-8"), name, "exec"), ns)
    return ns


def measure(match, patterns, items):
    """{pattern id without "en_": {"pos", "tp", "fp", "fn", "precision", "recall", "missed": [text], "wrong": [text]}}
    where match(text, pattern, story) is the judge's hit (a sentence or None)."""
    out = {}
    for p in patterns:
        key = p["id"][3:]
        row = {"pos": 0, "tp": 0, "fp": 0, "fn": 0, "missed": [], "wrong": []}
        for it in items:
            want = key in it["hits"]
            got = match(it["text"], p, it.get("story") or ()) is not None
            row["pos"] += want
            if want and got:
                row["tp"] += 1
            elif want:
                row["fn"] += 1
                row["missed"].append(it["text"])
            elif got:
                row["fp"] += 1
                row["wrong"].append(it["text"])
        row["precision"] = row["tp"] / (row["tp"] + row["fp"]) if row["tp"] + row["fp"] else 1.0
        row["recall"] = row["tp"] / row["pos"] if row["pos"] else 1.0
        out[key] = row
    return out


def main(argv):
    ns = load()
    gm = ns["GameMixin"]
    data = HOLDOUT if "--holdout" in argv else DATA
    items = json.loads(data.read_text(encoding="utf-8"))
    pats = ns["GAME_PATTERNS"]["en"]
    only = [a for a in argv if not a.startswith("-")]
    if only:
        pats = [p for p in pats if p["id"][3:] in only]
    rows = measure(lambda text, p, story: gm.builder_match(text, p, story=story)["hit"], pats, items)
    print(f"{data.name}: {len(items)} sentences, {len(pats)} patterns")
    print(f"{'pattern':16} {'pos':>4} {'tp':>4} {'fp':>4} {'fn':>4} {'prec':>6} {'rec':>6}")
    low = []
    for key, r in rows.items():
        flag = r["precision"] < PRECISION or r["recall"] < RECALL
        low += [key] if flag else []
        print(f"{key:16} {r['pos']:4} {r['tp']:4} {r['fp']:4} {r['fn']:4} {r['precision']:6.3f} {r['recall']:6.3f}"
              f"{'  <<<' if flag else ''}")
    tp, fp, fn = (sum(r[k] for r in rows.values()) for k in ("tp", "fp", "fn"))
    print(f"{'all':16} {tp + fn:4} {tp:4} {fp:4} {fn:4} {tp / max(1, tp + fp):6.3f} {tp / max(1, tp + fn):6.3f}")
    show = list(rows) if ("-v" in argv or only) else low
    for key in show:
        r = rows[key]
        if r["missed"] or r["wrong"]:
            print(f"\n{key}:")
            for t in r["missed"]:
                print(f"  missed: {t}")
            for t in r["wrong"]:
                print(f"  wrong:  {t}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
