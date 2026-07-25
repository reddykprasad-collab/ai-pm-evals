# Dataset

Synthetic. Every company, person, email, and phone number is invented.

**Do not read `answer_key.jsonl` before Lab 1.**

## Files

| File | Contents |
|------|----------|
| `traces.jsonl` | 200 traces: source feedback plus Signal's ticket output |
| `answer_key.jsonl` | Ground-truth planted failures per trace |
| `judge_verdicts.jsonl` | Reference judge output for `unactionable_output` |

## Trace schema

```json
{
  "trace_id": "T001",
  "source": {
    "channel": "support_ticket | sales_call_note | app_review | csm_email",
    "account": "string",
    "account_tier": "Enterprise | Mid-Market | SMB",
    "submitted_at": "YYYY-MM-DD",
    "text": "string"
  },
  "output": {
    "title": "string",
    "problem": "string",
    "affected_segment": "string",
    "scope_qualifier": "string",
    "evidence_quote": "string",
    "acceptance_criteria": ["string"],
    "severity": "P0 | P1 | P2",
    "source_account": "string"
  }
}
```

Fields in `output` may be missing or malformed. That is `schema_violation`.

## Answer key schema

```json
{"trace_id": "T001", "failures": ["dropped_constraint"], "overall": "Fail"}
```

Empty `failures` means a clean trace.

## How ground truth is exact

Failures are injected programmatically in `tools/generate_dataset.py` at
generation time. The key records what was injected. It is not a post-hoc
annotation, so there is no annotator disagreement in the ground truth.

This is the one way the dataset is unlike real life, and it is a deliberate
trade. Real error analysis includes arguing about edge cases. You cannot be
scored against a moving target while learning the loop.

## Regenerating

```bash
python3 tools/generate_dataset.py --n 200 --seed 7
python3 tools/reference_judge.py
```

Seeded and deterministic. A different `--seed` produces a different dataset with
the same failure-rate targets, which is how you get a fresh set after you have
memorized this one.

## The reference judge

`judge_verdicts.jsonl` comes from `tools/reference_judge.py`, a keyword
heuristic that is **deliberately imperfect**: roughly 96% TPR and 89% TNR.

It exists so Lab 3 runs with no API key. Its errors are legible, which an LLM's
are not, so you can read the source and understand exactly why each disagreement
happened.
