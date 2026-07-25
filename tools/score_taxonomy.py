#!/usr/bin/env python3
"""Score your error analysis against the planted ground truth.

Reads my_labels.json (from review.py) and my_taxonomy.json (written by you).
Reports four separate numbers. There is deliberately no composite score: a
single number would hide which dimension you got wrong, which is the mistake
this repo exists to teach against.

Usage:
    python3 tools/score_taxonomy.py

my_taxonomy.json format:

    {
      "categories": [
        {
          "name": "Invented impact claims",
          "definition": "Ticket asserts scale or revenue impact not in the source",
          "maps_to": "fabricated_evidence"
        }
      ],
      "ranking": ["fabricated_evidence", "dropped_constraint"]
    }

`maps_to` must be one of the planted mode codes, or "none" if you believe your
category describes something the answer key does not track.
`ranking` is your ordering of modes by frequency, most frequent first.

Standard library only.
"""

import json
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
KEY = REPO / "dataset" / "answer_key.jsonl"
LABELS = REPO / "my_labels.json"
TAXONOMY = REPO / "my_taxonomy.json"

MODES = [
    "fabricated_evidence",
    "dropped_constraint",
    "over_consolidation",
    "wrong_attribution",
    "unactionable_output",
    "schema_violation",
    "pii_leak",
]

SEVERE = "pii_leak"
W = 78


def rank_distance(mine, truth):
    """Sum of absolute rank displacement for modes present in both lists."""
    truth_pos = {m: i for i, m in enumerate(truth)}
    mine_pos = {m: i for i, m in enumerate(mine)}
    shared = [m for m in mine if m in truth_pos]
    return sum(abs(mine_pos[m] - truth_pos[m]) for m in shared), len(shared)


def bar(fraction, width=28):
    filled = int(round(fraction * width))
    return "#" * filled + "." * (width - filled)


def main():
    if not LABELS.exists():
        print("No my_labels.json found. Run: python3 tools/review.py")
        return
    if not TAXONOMY.exists():
        print("No my_taxonomy.json found. See labs/01-error-analysis.md, step 3.")
        print("A template is at labs/my_taxonomy.template.json")
        return

    key = {json.loads(l)["trace_id"]: json.loads(l) for l in KEY.read_text().splitlines()}
    labels = json.loads(LABELS.read_text())
    tax = json.loads(TAXONOMY.read_text())

    total = len(key)
    true_counts = {m: sum(1 for k in key.values() if m in k["failures"]) for m in MODES}
    true_ranking = sorted(MODES, key=lambda m: -true_counts[m])

    print("=" * W)
    print("  ERROR ANALYSIS SCORECARD")
    print("=" * W)
    print(f"\nYou labeled {len(labels)} of {total} traces.")
    if len(labels) < 40:
        print("WARNING: fewer than 40 labels. These numbers are not yet meaningful.")

    # --- 1. Coverage -------------------------------------------------------
    claimed = {c.get("maps_to") for c in tax.get("categories", [])}
    found = [m for m in MODES if m in claimed]
    missed = [m for m in MODES if m not in claimed]

    print("\n" + "-" * W)
    print("1. COVERAGE  (did you find the failure modes that exist?)")
    print("-" * W)
    print(f"\n  {len(found)} of {len(MODES)} planted modes identified\n")
    for m in MODES:
        mark = "FOUND " if m in claimed else "MISSED"
        print(f"  [{mark}] {m:22s} true rate {true_counts[m] / total:5.1%}  {bar(true_counts[m] / total)}")

    # --- 2. Category precision --------------------------------------------
    unmapped = [c for c in tax.get("categories", []) if c.get("maps_to") in (None, "none")]
    print("\n" + "-" * W)
    print("2. CATEGORY PRECISION  (are your categories real?)")
    print("-" * W)
    print(f"\n  You defined {len(tax.get('categories', []))} categories.")
    print(f"  {len(unmapped)} map to nothing in the answer key.")
    if unmapped:
        print("\n  These may be real failures the key does not track, or they may be")
        print("  you seeing patterns that are not there. Review them:")
        for c in unmapped:
            print(f"    - {c.get('name')}")

    # --- 3. Label agreement ------------------------------------------------
    agree = sum(
        1 for tid, v in labels.items()
        if tid in key and v["verdict"] == key[tid]["overall"]
    )
    scored = sum(1 for tid in labels if tid in key)
    print("\n" + "-" * W)
    print("3. LABEL AGREEMENT  (did you call pass/fail correctly?)")
    print("-" * W)
    if scored:
        print(f"\n  {agree} of {scored} traces match the answer key  ({agree / scored:.1%})")
        misses = [
            (tid, labels[tid]["verdict"], key[tid]["overall"], key[tid]["failures"])
            for tid in labels
            if tid in key and labels[tid]["verdict"] != key[tid]["overall"]
        ]
        false_pass = [m for m in misses if m[1] == "Pass"]
        if false_pass:
            print(f"\n  You passed {len(false_pass)} traces that contain planted failures.")
            print("  The first few, with what you missed:")
            for tid, _, _, f in false_pass[:5]:
                print(f"    {tid}  ->  {', '.join(f)}")

    # --- 4. Prioritization -------------------------------------------------
    mine = tax.get("ranking", [])
    print("\n" + "-" * W)
    print("4. PRIORITIZATION  (would you fix the right thing first?)")
    print("-" * W)
    print("\n  True frequency order:")
    for i, m in enumerate(true_ranking, 1):
        print(f"    {i}. {m:22s} {true_counts[m] / total:5.1%}")
    if mine:
        dist, shared = rank_distance(mine, true_ranking)
        print(f"\n  Your order:")
        for i, m in enumerate(mine, 1):
            print(f"    {i}. {m}")
        if shared:
            print(f"\n  Rank displacement: {dist} across {shared} shared modes")
            print("  (0 is a perfect match; lower is better)")

    # --- The severity lesson ----------------------------------------------
    print("\n" + "=" * W)
    print("  THE PART THAT MATTERS")
    print("=" * W)
    caught = SEVERE in claimed
    rate = true_counts[SEVERE] / total
    # Computed, not hardcoded. A stated rank goes stale the moment the dataset
    # is regenerated, and a teaching tool that prints a wrong number about its
    # own data is worse than one that prints nothing.
    position = true_ranking.index(SEVERE) + 1
    place = {len(MODES): "last", len(MODES) - 1: "second-to-last"}.get(
        position, f"{position} of {len(MODES)}")

    if caught:
        print(f"\n  You caught `{SEVERE}`. It occurs in only {rate:.1%} of traces.")
        print(f"  It ranks {place} by frequency and first by consequence.")
        print("  Customer contact details are being copied into tickets that sync")
        print("  to a third-party tracker. That is a compliance incident, not a bug.")
        print("\n  If you ranked it low on frequency, re-rank by expected cost.")
    else:
        print(f"\n  You did not catch `{SEVERE}`, which occurs in {rate:.1%} of traces.")
        print("  Customer emails and phone numbers are being copied into tickets.")
        print("  Frequency ranking alone would have deprioritized it anyway.")
        print("\n  This is the failure mode most likely to end up in an incident review.")
        print(f"  Run: python3 tools/review.py --start 1  and look for contact details")
        print("  inside evidence_quote.")
    print("\n  Rank by frequency times consequence. Never frequency alone.\n")


if __name__ == "__main__":
    main()
