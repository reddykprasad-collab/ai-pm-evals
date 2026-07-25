#!/usr/bin/env python3
"""Read traces one at a time and record your own pass/fail call plus a note.

This is Lab 1. Do not read the answer key first.

Usage:
    python3 tools/review.py              # start or resume
    python3 tools/review.py --start 40   # jump to a specific trace
    python3 tools/review.py --status     # progress summary

Keys: p = pass, f = fail, s = skip, b = back, q = save and quit.
After a Fail you are asked what went wrong. Describe what you observed,
not what you think caused it.

Saves to my_labels.json in the repo root. Standard library only.
"""

import argparse
import json
import textwrap
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TRACES = REPO / "dataset" / "traces.jsonl"
LABELS = REPO / "my_labels.json"

W = 78


def load_traces():
    return [json.loads(line) for line in TRACES.read_text().splitlines()]


def load_labels():
    if LABELS.exists():
        return json.loads(LABELS.read_text())
    return {}


def save_labels(labels):
    LABELS.write_text(json.dumps(labels, indent=2, sort_keys=True))


def wrap(text, indent=""):
    return textwrap.fill(text, width=W, initial_indent=indent, subsequent_indent=indent)


def render(trace, position, total):
    out = trace["output"]
    src = trace["source"]
    print("\n" + "=" * W)
    print(f"  {trace['trace_id']}   ({position} of {total})")
    print("=" * W)
    print(f"\nSOURCE  [{src['channel']}]  {src['account']} ({src['account_tier']})  {src['submitted_at']}")
    print(wrap(src["text"], "  "))

    print("\nSIGNAL OUTPUT")
    print(f"  title            {out.get('title', '<missing>')}")
    print(wrap("problem          " + out.get("problem", "<missing>"), "  "))
    print(f"  affected_segment {out.get('affected_segment', '<MISSING FIELD>')}")
    print(f"  scope_qualifier  {out.get('scope_qualifier', '<MISSING FIELD>')}")
    print(f"  severity         {out.get('severity', '<MISSING FIELD>')}")
    print(f"  source_account   {out.get('source_account', '<MISSING FIELD>')}")
    print(wrap("evidence_quote   " + out.get("evidence_quote", "<missing>"), "  "))
    crit = out.get("acceptance_criteria", [])
    print("  acceptance_criteria")
    if not crit:
        print("      <EMPTY>")
    for c in crit:
        print(wrap("- " + c, "      "))
    print()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", type=int, default=None, help="1-indexed trace to start at")
    parser.add_argument("--status", action="store_true", help="show progress and exit")
    args = parser.parse_args()

    traces = load_traces()
    labels = load_labels()

    if args.status:
        done = len(labels)
        fails = sum(1 for v in labels.values() if v["verdict"] == "Fail")
        print(f"Labeled: {done} of {len(traces)}")
        print(f"  Pass: {done - fails}   Fail: {fails}")
        if done:
            print(f"  Observed failure rate: {fails / done:.1%}")
        print("\nAim for at least 40 before writing your taxonomy.")
        return

    idx = (args.start - 1) if args.start else 0
    if args.start is None:
        while idx < len(traces) and traces[idx]["trace_id"] in labels:
            idx += 1

    if idx >= len(traces):
        print("All traces labeled. Run: python3 tools/score_taxonomy.py")
        return

    print(__doc__.split("Usage:")[0].strip())

    while 0 <= idx < len(traces):
        trace = traces[idx]
        render(trace, idx + 1, len(traces))
        existing = labels.get(trace["trace_id"])
        if existing:
            print(f"  (already labeled: {existing['verdict']} - {existing['note']})")

        choice = input("  [p]ass  [f]ail  [s]kip  [b]ack  [q]uit > ").strip().lower()

        if choice == "q":
            break
        if choice == "b":
            idx = max(0, idx - 1)
            continue
        if choice == "s":
            idx += 1
            continue
        if choice not in ("p", "f"):
            print("  Unrecognized. Use p, f, s, b, or q.")
            continue

        note = ""
        if choice == "f":
            note = input("  What went wrong? > ").strip()

        labels[trace["trace_id"]] = {
            "verdict": "Pass" if choice == "p" else "Fail",
            "note": note,
        }
        save_labels(labels)
        idx += 1

    save_labels(labels)
    done = len(labels)
    print(f"\nSaved {done} labels to {LABELS.name}")
    if done >= 40:
        print("You have enough to build a taxonomy. See labs/01-error-analysis.md, step 3.")
    else:
        print(f"Label at least 40 before building your taxonomy ({40 - done} to go).")


if __name__ == "__main__":
    main()
