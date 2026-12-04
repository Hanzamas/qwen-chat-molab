"""The English pattern judge on learner sentences labelled by meaning. It measures GameMixin.builder_match, the function
the builder judge calls (keyword typo fixing, the regexes of GAME_PATTERNS["en"], the gates: short, copy of the example,
copy of the story). python dev/eval_patterns.py prints the same table, with the misses, for tuning by hand.

- tests/data/en_patterns_eval.json, the tuning set: the regexes were tuned on it, so for each pattern precision 0.95 and
  recall 0.90 or better.
- tests/data/en_patterns_holdout.json, the held-out set (python dev/eval_patterns.py --holdout): written without
  looking at the regexes or the tuning set, for an honest number. Before any fix the judge scored micro precision
  0.964 and recall 0.894 on it; the general gaps it showed were then fixed, so it is no longer blind: a new set is
  needed for the next honest number. Floors: micro precision 0.93 and recall 0.90 over all patterns, and for each
  pattern precision 0.80 and recall 0.75 (5 to 16 positives a pattern: one miss moves a pattern by 0.06 to 0.20)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "dev"))
from eval_patterns import measure  # noqa: E402

DATA = ROOT / "tests" / "data" / "en_patterns_eval.json"
HOLDOUT = ROOT / "tests" / "data" / "en_patterns_holdout.json"
PRECISION, RECALL = 0.95, 0.90
POSITIVES, TRAPS = 6, 4  # at least, per pattern: sentences that have it, and hard negatives (near misses)
HOLD_MICRO_PRECISION, HOLD_MICRO_RECALL = 0.93, 0.90
HOLD_PRECISION, HOLD_RECALL = 0.80, 0.75
HOLD_POSITIVES, HOLD_TRAPS = 4, 2


def _items(path=DATA):
    return json.loads(path.read_text(encoding="utf-8"))


def _check_set(nb, items, size, positives, traps):
    keys = {p["id"][3:] for p in nb["GAME_PATTERNS"]["en"]}
    assert len(items) >= size and len({it["text"] for it in items}) == len(items)  # no sentence twice
    for it in items:
        assert set(it) <= {"text", "hits", "trap", "story"} and it["text"].strip(), it
        assert set(it["hits"]) <= keys and set(it.get("trap") or []) <= keys, it
        assert not set(it["hits"]) & set(it.get("trap") or []), it  # a hard negative of a pattern does not have it
    for k in sorted(keys):
        pos = sum(k in it["hits"] for it in items)
        trap = sum(k in (it.get("trap") or []) for it in items)
        assert pos >= positives and trap >= traps, (k, pos, trap)


def _rows(nb, items):
    gm = nb["GameMixin"]
    rows = measure(lambda text, p, story: gm.builder_match(text, p, story=story)["hit"], nb["GAME_PATTERNS"]["en"],
                   items)
    assert len(rows) == 38
    return rows


def _bad(rows, precision, recall):
    return [f"{k}: precision {r['precision']:.2f}, recall {r['recall']:.2f}; missed {r['missed']}; wrong {r['wrong']}"
            for k, r in rows.items() if r["precision"] < precision or r["recall"] < recall]


def test_the_set_covers_every_pattern(nb):
    _check_set(nb, _items(), 400, POSITIVES, TRAPS)


def test_every_pattern_meets_the_floors(nb):
    bad = _bad(_rows(nb, _items()), PRECISION, RECALL)
    assert not bad, "\n".join(bad)


def test_the_held_out_set_covers_every_pattern_with_new_sentences(nb):
    items = _items(HOLDOUT)
    _check_set(nb, items, 250, HOLD_POSITIVES, HOLD_TRAPS)
    tuning = {it["text"].strip().lower() for it in _items()}
    assert not [it["text"] for it in items if it["text"].strip().lower() in tuning]  # none of the tuning sentences


def test_the_held_out_set_meets_the_floors(nb):
    rows = _rows(nb, _items(HOLDOUT))
    tp, fp, fn = (sum(r[k] for r in rows.values()) for k in ("tp", "fp", "fn"))
    assert tp / (tp + fp) >= HOLD_MICRO_PRECISION and tp / (tp + fn) >= HOLD_MICRO_RECALL, (tp, fp, fn)
    bad = _bad(rows, HOLD_PRECISION, HOLD_RECALL)
    assert not bad, "\n".join(bad)
