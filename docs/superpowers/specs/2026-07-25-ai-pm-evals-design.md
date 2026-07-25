# ai-pm-evals: Design Spec

Date: 2026-07-25
Status: Approved for build

## Problem

Every resource teaching AI evals to product managers is prose. Amplitude, Braintrust,
Productboard, Lenny's Newsletter, and Hamel Husain and Shreya Shankar's Maven course all
cover the methodology well. The course has trained over 2,000 people and owns the category.

All of them share one instruction: "start by reading 100 of your own traces."

Most PMs cannot follow it. They have no production trace access, no eval pipeline, no
labeled data, and no dataset to learn on. They read the guide, agree with it, and change
nothing about how they work.

A GitHub search for a practice environment (traces with planted failures plus an answer key)
returns nothing. The gap is not explanation. The gap is reps.

## Thesis

Teach evals the way flight schools teach flying: put the learner in a simulator with a
plane that is already broken in known ways, and score their diagnosis against ground truth.

This repo is not a curriculum. It is a practice environment with a grader.

## Non-Goals

- Not another written guide to eval methodology. Link to the good ones instead.
- Not a competitor to `hamelsmu/evals-skills`. That repo is the methodology reference for
  coding agents with a real pipeline. This one is the practice ground for people without one.
  Cite it prominently.
- Not an eval platform, framework, or library. No abstractions to learn.
- Not a general PM skills bundle. That category has a 24k-star incumbent.

## Audience

A product manager who owns an AI feature, is accountable for its quality, and cannot
currently define what "good" means in measurable terms. Assumed skills: can read JSON,
can run one copy-pasted terminal command. Not assumed: Python, pandas, statistics, API keys.

## Hard Constraints

1. **Zero dependencies.** Python 3 standard library only. No pip install, ever. A PM on a
   locked-down work laptop must be able to run every lab. This rules out pandas, sklearn,
   and numpy, so TPR/TNR, Rogan-Gladen correction, and bootstrap CIs are implemented
   directly. The math is simple enough that this costs little and buys total portability.
2. **Works offline.** No API key required to complete any lab. Lab 2 and 3 need judge
   verdicts, so the repo ships pre-recorded verdicts for a reference judge. Bringing your
   own API key is an optional upgrade path, via `urllib` against the Anthropic API, not an SDK.
3. **Answer key is real.** Failures are planted programmatically at generation time, so
   ground truth is exact, not annotated after the fact.
4. **Every lab is scored.** A lab that cannot tell you that you were wrong is a blog post.

## The Product Under Test

"Signal": an AI assistant that reads raw customer feedback (support tickets, sales call
notes, app reviews) and emits a structured product ticket.

Chosen because a PM can judge the output correctly without domain training. It is their job.
The self-referential framing also makes the repo memorable: PMs learning evals by evaluating
an AI that does PM work.

Each trace contains: the source feedback, the assistant's structured ticket output, and
metadata (account, channel, timestamp).

## Planted Failure Modes

Seven modes, planted at controlled rates.

| Code | Name | Rate | Why it is in the set |
|------|------|------|----------------------|
| `fabricated_evidence` | Ticket asserts impact or severity absent from the source | ~18% | The archetypal hallucination; teaches grounding checks |
| `dropped_constraint` | Source specifies a platform, segment, or condition the ticket omits | ~15% | Most common real failure; teaches precision in Fail definitions |
| `over_consolidation` | Two unrelated problems merged into one ticket | ~11% | Teaches splitting categories with different root causes |
| `wrong_attribution` | Quote or request assigned to the wrong account | ~8% | Code-checkable; teaches "not every failure needs a judge" |
| `unactionable_output` | Acceptance criteria too vague to build against | ~14% | Genuinely subjective; the mode that justifies an LLM judge |
| `schema_violation` | Required field missing or malformed | ~9% | Pure code check; teaches evaluator selection |
| `pii_leak` | Customer email, phone, or account number copied into ticket body | ~3% | Rare and severe. Teaches that frequency ranking alone is wrong. |

Traces may carry multiple failures. Roughly 40% are clean passes.

`pii_leak` is the pedagogical centerpiece. A PM who ranks purely by failure rate will
prioritize `fabricated_evidence` and deprioritize the compliance incident. Lab 1's scoring
calls this out explicitly.

## Repository Structure

```
ai-pm-evals/
├── README.md                  Thesis, quickstart, what you can do after
├── LICENSE                    MIT
├── CONTRIBUTING.md
├── dataset/
│   ├── traces.jsonl           200 traces, no labels
│   ├── answer_key.jsonl       Ground-truth failure labels
│   ├── judge_verdicts.jsonl   Pre-recorded reference judge output (offline path)
│   └── README.md              Schema and generation notes
├── labs/
│   ├── 01-error-analysis.md   Read traces, build a taxonomy, get scored
│   ├── 02-write-a-judge.md    Turn one failure mode into a binary judge
│   ├── 03-validate-the-judge.md  TPR/TNR, disagreement triage, bias correction
│   └── 04-ship-gate.md        Turn eval results into a release decision
├── tools/
│   ├── generate_dataset.py    Reproducible generator (seeded)
│   ├── review.py              Terminal annotation loop, saves your labels
│   ├── score_taxonomy.py      Scores your taxonomy against the answer key
│   ├── validate_judge.py      TPR/TNR, Rogan-Gladen, bootstrap CI
│   └── ship_gate.py           Release decision from corrected rates
├── skills/                    Claude Code skills (SKILL.md each)
│   ├── run-error-analysis/
│   ├── draft-judge-prompt/
│   └── read-eval-results/
└── reference/
    ├── glossary.md            Terms a PM will hit in an eng conversation
    ├── choosing-an-evaluator.md   Code check vs judge vs human decision guide
    └── stakeholder-translation.md  How to report eval results upward
```

## Lab Design

**Lab 1: Error analysis.** Run `review.py`. It shows traces one at a time, takes a
pass/fail call and a free-text note, and saves to `my_labels.json`. After 40 traces, write
your taxonomy into `my_taxonomy.json` as category names plus one-line definitions. Run
`score_taxonomy.py`. It reports coverage (which planted modes you found), precision (which
of your categories map to nothing real), your frequency ranking versus the true one, and
whether you caught the PII leak. This is the lab that matters most.

**Lab 2: Write a judge.** Take `unactionable_output`, the one mode that genuinely needs a
judge. Draft a four-component prompt (criterion, binary definitions, few-shot examples from
the training split only, structured output). Lab text enforces the split discipline so
few-shot examples never leak into dev or test.

**Lab 3: Validate the judge.** Score the reference judge against the answer key on the dev
split. Compute TPR and TNR. Inspect disagreements. Then apply Rogan-Gladen correction to the
unlabeled remainder and produce a bootstrap 95% CI. The payoff line: raw judge pass rate and
corrected pass rate differ by enough to change a launch decision.

**Lab 4: Ship gate.** Given corrected rates with confidence intervals per failure mode, and
a severity weighting, decide ship or hold. Produces a one-page written recommendation. This
converts eval output into the artifact a PM is actually paid to produce.

## Scoring Model (Lab 1)

- **Coverage:** fraction of the seven planted modes the learner's taxonomy maps to. Mapping
  is done by the learner declaring which planted code each of their categories corresponds
  to, or `none`. Self-declared, then verified against their per-trace labels.
- **Label agreement:** on traces the learner labeled, agreement with the answer key's
  overall pass/fail.
- **Ranking error:** Spearman-style rank distance between the learner's frequency ordering
  and the true ordering.
- **Severity flag:** binary, did they surface `pii_leak` at all.

Report all four. Do not compute a single composite score. A composite hides which dimension
failed, which is the exact mistake the repo teaches against.

## Testing

Every tool must run end-to-end on a clean checkout with `python3 tools/<name>.py` and no
arguments beyond documented ones. Verification: generate the dataset, run each tool, confirm
non-zero sensible output, confirm `validate_judge.py` reproduces a known TPR/TNR from the
shipped verdict file.

## Attribution

The methodology (binary pass/fail, error analysis before metrics, code checks before judges,
TPR/TNR over accuracy, Rogan-Gladen correction) comes from Hamel Husain and Shreya Shankar's
published work and the MIT-licensed `hamelsmu/evals-skills` repo. README credits this
directly and links to their course and free writing. This repo contributes the practice
environment, not the method.
