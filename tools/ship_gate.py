#!/usr/bin/env python3
"""Turn eval results into a release decision.

This is Lab 4, and it is the reason the other three labs exist. Eval numbers
are not the deliverable. The deliverable is a defensible ship-or-hold call
that survives being questioned.

Usage:
    python3 tools/ship_gate.py                    # default thresholds
    python3 tools/ship_gate.py --threshold 0.90   # stricter overall bar

Standard library only.
"""

import argparse
import json
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
KEY = REPO / "dataset" / "answer_key.jsonl"
W = 78

# Consequence weight per failure, set by product judgment, not by the data.
# This is the number a PM owns and engineering cannot supply.
SEVERITY = {
    "pii_leak": 10.0,
    "wrong_attribution": 4.0,
    "fabricated_evidence": 3.0,
    "dropped_constraint": 2.5,
    "over_consolidation": 1.5,
    "unactionable_output": 1.5,
    "schema_violation": 1.0,
}

BLOCKING = {"pii_leak"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--threshold", type=float, default=0.85,
                        help="minimum acceptable overall clean rate")
    args = parser.parse_args()

    key = [json.loads(l) for l in KEY.read_text().splitlines()]
    total = len(key)
    counts = {}
    for mode in SEVERITY:
        counts[mode] = sum(1 for k in key if mode in k["failures"])
    clean = sum(1 for k in key if not k["failures"]) / total

    print("=" * W)
    print("  RELEASE DECISION")
    print("=" * W)
    print(f"\n  Traces evaluated: {total}")
    print(f"  Clean rate: {clean:.1%}   Threshold: {args.threshold:.0%}\n")

    print(f"  {'failure mode':24s} {'rate':>7s} {'weight':>7s} {'risk':>8s}")
    print("  " + "-" * (W - 4))
    ranked = sorted(SEVERITY, key=lambda m: -(counts[m] / total) * SEVERITY[m])
    for mode in ranked:
        rate = counts[mode] / total
        risk = rate * SEVERITY[mode]
        flag = "  <-- blocking" if mode in BLOCKING and counts[mode] else ""
        print(f"  {mode:24s} {rate:6.1%} {SEVERITY[mode]:7.1f} {risk:8.3f}{flag}")

    print("\n  Risk = rate x weight. This ordering, not the raw rate ordering,")
    print("  is what should drive the roadmap.")

    freq_order = sorted(SEVERITY, key=lambda m: -counts[m])
    if freq_order[0] != ranked[0]:
        print(f"\n  Note: by raw frequency you would fix `{freq_order[0]}` first.")
        print(f"  By risk you should fix `{ranked[0]}` first.")

    blockers = [m for m in BLOCKING if counts[m] > 0]
    print("\n" + "-" * W)
    if blockers:
        print("  DECISION: HOLD")
        print("-" * W)
        for m in blockers:
            print(f"\n  `{m}` is present in {counts[m]} of {total} traces ({counts[m] / total:.1%}).")
        print("\n  A blocking failure is not traded against a clean rate. It does not")
        print("  matter that 41% of tickets are perfect. Customer contact details are")
        print("  leaving the product and landing in a third-party tracker.")
        print("\n  Hold the release. Fix the leak. Add a code-based guardrail that")
        print("  fails the build on any contact pattern in ticket output, then re-run.")
    elif clean < args.threshold:
        print("  DECISION: HOLD")
        print("-" * W)
        print(f"\n  Clean rate {clean:.1%} is below the {args.threshold:.0%} threshold.")
    else:
        print("  DECISION: SHIP")
        print("-" * W)
        print(f"\n  Clean rate {clean:.1%} clears the {args.threshold:.0%} threshold and no")
        print("  blocking failures are present.")

    print("\n" + "=" * W)
    print("  WRITE THIS UP")
    print("=" * W)
    print("""
  Your deliverable is one page, in this order:

    1. The call.            Ship or hold. First line, no preamble.
    2. The evidence.        Corrected rate with its confidence interval.
    3. The blocking issue.  What it is, how often, what it costs.
    4. The fix and the ETA.
    5. What you are accepting. Name the failures you are shipping with.

  Point 5 is the one PMs skip and the one that protects you later. A release
  note that lists known accepted failures is a decision. One that omits them
  is a surprise waiting to happen.
""")


if __name__ == "__main__":
    main()
