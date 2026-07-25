#!/usr/bin/env python3
"""A deliberately imperfect reference judge for the `unactionable_output` mode.

This exists so Lab 3 works with no API key and no network. It is a keyword
heuristic, not an LLM, and it is wrong often enough to be worth studying. Read
the source before Lab 3: its blind spots are the lesson.

What it does: flags acceptance criteria as unactionable when they contain vague
verbs and lack any measurable anchor (a number, unit, threshold, or status code).

Where it is wrong:
  - Misses subtly vague criteria that avoid the keyword list
    ("The reported behavior no longer occurs").
  - Falsely flags terse but testable criteria that read informally
    ("Covered by an automated test").

Usage:
    python3 tools/reference_judge.py

Writes dataset/judge_verdicts.jsonl.
Standard library only.
"""

import argparse
import hashlib
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DATASET = REPO / "dataset"


def traces_fingerprint(path):
    """Short hash of the traces file, so stale verdicts can be detected."""
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12]

VAGUE_MARKERS = [
    "improve", "properly", "better", "as expected", "reduce",
    "address", "ensure a", "make sure", "underlying issue", "frustration",
    "acceptable", "consistently", "edge cases", "signs off", "confirms",
]

MEASURABLE = re.compile(
    r"\b(\d+|p\d{2}|under|within|exactly|equals|matches|at least|"
    r"no more than|40[0-9]|50[0-9]|WCAG|seconds?|ms|MB|%)\b",
    re.IGNORECASE,
)


def judge(criteria):
    """Return (verdict, critique) for one ticket's acceptance criteria."""
    if not criteria:
        return "Fail", "No acceptance criteria present."

    blob = " ".join(criteria).lower()
    hits = [m for m in VAGUE_MARKERS if m in blob]
    measurable = bool(MEASURABLE.search(" ".join(criteria)))

    if hits and not measurable:
        return "Fail", f"Vague language ({', '.join(hits[:3])}) with no measurable anchor."
    if hits and measurable:
        return "Pass", f"Contains vague phrasing ({hits[0]}) but includes a measurable anchor."
    if not measurable and len(blob) < 90:
        return "Fail", "Criteria are short and contain no measurable anchor."
    return "Pass", "Criteria state a verifiable condition."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--set", dest="which", choices=["main", "validation"],
                        default="validation",
                        help="which dataset to judge (default: validation, used by Lab 3)")
    args = parser.parse_args()

    prefix = "validation_" if args.which == "validation" else ""
    traces_path = DATASET / f"{prefix}traces.jsonl"
    if not traces_path.exists():
        print(f"No {traces_path.name}. Generate it first:")
        flag = " --validation-set" if args.which == "validation" else ""
        print(f"    python3 tools/generate_dataset.py{flag}")
        raise SystemExit(1)

    traces = [json.loads(line) for line in traces_path.read_text().splitlines()]
    out = DATASET / f"{prefix}judge_verdicts.jsonl"
    with out.open("w") as f:
        f.write(json.dumps({"_meta": {"source_sha": traces_fingerprint(traces_path)}}) + "\n")
        for t in traces:
            verdict, critique = judge(t["output"].get("acceptance_criteria", []))
            f.write(json.dumps({
                "trace_id": t["trace_id"],
                "failure_mode": "unactionable_output",
                "critique": critique,
                "result": verdict,
            }) + "\n")
    print(f"Wrote {len(traces)} verdicts to {out}")


if __name__ == "__main__":
    main()
