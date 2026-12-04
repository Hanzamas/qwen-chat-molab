"""The English pattern judge on learner sentences labelled by meaning (tests/data/en_patterns_eval.json): for each
pattern, precision 0.95 and recall 0.90 or better. It measures GameMixin.builder_match, the function the builder judge
calls (keyword typo fixing, the regexes of GAME_PATTERNS["en"], the gates: short, copy of the example, copy of the
story). python dev/eval_patterns.py prints the same table, with the misses, for tuning by hand."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "dev"))
from eval_patterns import measure  # noqa: E402

DATA = ROOT / "tests" / "data" / "en_patterns_eval.json"
PRECISION, RECALL = 0.95, 0.90
POSITIVES, TRAPS = 6, 4  # at least, per pattern: sentences that have it, and hard negatives (near misses)


def _items():
    return json.loads(DATA.read_text(encoding="utf-8"))


def test_the_set_covers_every_pattern(nb):
    items = _items()
    keys = {p["id"][3:] for p in nb["GAME_PATTERNS"]["en"]}
    assert len(items) >= 400 and len({it["text"] for it in items}) == len(items)  # no sentence twice
    for it in items:
        assert set(it) <= {"text", "hits", "trap", "story"} and it["text"].strip(), it
        assert set(it["hits"]) <= keys and set(it.get("trap") or []) <= keys, it
        assert not set(it["hits"]) & set(it.get("trap") or []), it  # a hard negative of a pattern does not have it
    for k in sorted(keys):
        pos = sum(k in it["hits"] for it in items)
        traps = sum(k in (it.get("trap") or []) for it in items)
        assert pos >= POSITIVES and traps >= TRAPS, (k, pos, traps)


def test_every_pattern_meets_the_floors(nb):
    gm = nb["GameMixin"]
    rows = measure(lambda text, p, story: gm.builder_match(text, p, story=story)["hit"], nb["GAME_PATTERNS"]["en"],
                   _items())
    assert len(rows) == 38
    bad = [f"{k}: precision {r['precision']:.2f}, recall {r['recall']:.2f}; missed {r['missed']}; wrong {r['wrong']}"
           for k, r in rows.items() if r["precision"] < PRECISION or r["recall"] < RECALL]
    assert not bad, "\n".join(bad)
