# Dataset

Synthetic. Every company, person, email, and phone number is invented.

**Do not read `answer_key.jsonl` before Lab 1.**

## Files

**Main set** (Labs 1 and 4). Natural failure prevalence.

| File | Contents |
|------|----------|
| `traces.jsonl` | 200 traces: source feedback plus Signal's ticket output |
| `answer_key.jsonl` | Ground-truth planted failures per trace |
| `judge_verdicts.jsonl` | Reference judge output |

**Validation set** (Lab 3). Class-balanced on the judged mode.

| File | Contents |
|------|----------|
| `validation_traces.jsonl` | 240 traces, `unactionable_output` at ~50% |
| `validation_answer_key.jsonl` | Ground truth |
| `validation_judge_verdicts.jsonl` | Reference judge output |

Two sets exist because one cannot do both jobs. At natural prevalence the test
split holds about 10 Fail examples, and a TNR resting on 10 examples swings 10
points per case. The validation set oversamples so TNR is measurable. That same
oversampling makes its pass rate meaningless as a product number, so Lab 3
calibrates on the validation set and applies the correction to the main set.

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

## Where the failure modes came from

They were constructed, not observed. No error analysis on a real product
produced this list; each mode was chosen to teach something.

This is the dataset's main limitation and Lab 1 states it up front, because the
lab's own advice is to never start from a pre-defined list. Treat the seven as
a teaching set, not a taxonomy to reuse.

`pii_leak` in particular is sized for prioritization practice, not detector
building. It appears in roughly 9 of 200 traces, which is enough to teach that
frequency ranking misleads and nowhere near enough to validate a PII detector
against. If you want to build one, generate a larger set first.

## How ground truth is exact

Failures are injected programmatically in `tools/generate_dataset.py` at
generation time. The key records what was injected. It is not a post-hoc
annotation, so there is no annotator disagreement in the ground truth.

This is the one way the dataset is unlike real life, and it is a deliberate
trade. Real error analysis includes arguing about edge cases. You cannot be
scored against a moving target while learning the loop.

## Regenerating

```bash
python3 tools/generate_dataset.py                      # main set
python3 tools/generate_dataset.py --validation-set     # balanced set
python3 tools/reference_judge.py --set main
python3 tools/reference_judge.py --set validation
```

Regenerate traces without rerunning the judge and the verdict files go stale.
`reference_judge.py` stamps a hash of the traces it read, and
`validate_judge.py` refuses to score a mismatch rather than reporting numbers
built from two different datasets.

Seeded and deterministic. A different `--seed` produces a different dataset with
the same failure-rate targets, which is how you get a fresh set after you have
memorized this one.

## The reference judge

`judge_verdicts.jsonl` comes from `tools/reference_judge.py`, a keyword
heuristic that is **deliberately imperfect**: roughly 96% TPR and 89% TNR.

It exists so Lab 3 runs with no API key. Its errors are legible, which an LLM's
are not, so you can read the source and understand exactly why each disagreement
happened.
