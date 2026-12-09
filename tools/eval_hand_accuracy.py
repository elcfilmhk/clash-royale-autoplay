"""Slot-level accuracy for the hand decoder, against the only labelled frames that exist.

The 2026-12-08 review's central complaint was that "53/54 slot accuracy" was quoted while no labelled fixture
existed in git and `eval_hand_reader.py` says accuracy is not measured. This measures it, over 16 labelled slots.

16 is not 54. It is what we have; the number is printed with its denominator so it can never be quoted bare again.

Usage:
    python3 tools/eval_hand_accuracy.py            # human table
    python3 tools/eval_hand_accuracy.py --json     # machine
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

EVIDENCE = os.path.join(ROOT, "docs", "evidence", "hand_decoder")
LABELS = os.path.join(EVIDENCE, "labels.json")


def evaluate(labels_path=LABELS, evidence=EVIDENCE):
    from autoplay.senses import Senses

    labels = json.load(open(labels_path))["frames"]
    senses = Senses()
    rows, correct, total = [], 0, 0
    for frame, expected in labels.items():
        img = np.asarray(Image.open(os.path.join(evidence, frame)).convert("RGB"))
        st = senses.read(img)
        got = [c["name"] for c in st["hand"]]
        for i, exp in enumerate(expected):
            g = got[i] if i < len(got) else None
            ok = g == exp
            correct += ok
            total += 1
            card = st["hand"][i] if i < len(st["hand"]) else {}
            rows.append({"frame": frame, "slot": i, "expected": exp, "got": g,
                         "ok": ok, "margin": card.get("margin"), "amb": card.get("amb")})
    return {"correct": correct, "total": total, "accuracy": correct / total if total else None,
            "gap_mode": getattr(senses, "hand_gap", None), "slots": rows}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--labels", default=LABELS)
    a = ap.parse_args()
    r = evaluate(a.labels)
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return
    for row in r["slots"]:
        flag = "ok " if row["ok"] else "MISS"
        m = f"{row['margin']:.3f}" if isinstance(row["margin"], (int, float)) else "  -  "
        print(f"  {flag} {row['frame'][:20]:22} slot{row['slot']}  want {row['expected']:<14} got {str(row['got']):<14} margin {m}")
    print(f"\nslot accuracy {r['correct']}/{r['total']} = {100 * r['accuracy']:.1f}%  "
          f"(denominator is 16 labelled slots, not the 54 the review asked for)")


if __name__ == "__main__":
    main()
