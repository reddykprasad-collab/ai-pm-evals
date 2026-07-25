---
name: read-eval-results
description: >
  Interrogate an AI quality metric someone presents, and convert eval results
  into a ship-or-hold recommendation. Use when the user is shown a quality
  number they cannot verify, when preparing a launch decision for an AI feature,
  or when writing an eval summary for leadership. Do NOT use to build evaluators.
---

# Read Eval Results

Two jobs: pressure-test a quality claim, and turn evidence into a decision.

## Part 1: Interrogate the number

When the user presents or is presented with a quality metric, establish these
before treating it as real:

**Source.** Human labels or an evaluator? Human labels are ground truth on a
sample. Evaluator output is an estimate with its own error rate.

**Validation.** For an LLM judge, what are its TPR and TNR, measured on what
sample size? An unvalidated judge produces numbers, not measurements.

**Split discipline.** Was the reported figure measured on data used to tune the
judge? If yes, it is optimistic and not usable as a headline.

**Bias correction.** Was Rogan-Gladen applied?
`corrected = (observed + TNR - 1) / (TPR + TNR - 1)`
Without it, the number is biased by a knowable amount.

**Interval.** What is the 95% confidence interval? A point estimate alone
asserts a precision nobody measured.

**Denominator.** What population was sampled, and does it match production?
A number from staging traffic or synthetic inputs does not describe users.

**Recency.** When was it measured, and has the prompt or model changed since?

Flag these plainly rather than diplomatically. State which are unanswered and
what each unanswered one means for how much weight the number can carry.

Do not accept ROUGE, BLEU, BERTScore, or embedding similarity as quality
metrics. Say directly that they measure surface overlap and move independently
of correctness.

## Part 2: Recommend

### Rate is not risk

For each failure mode, get frequency from the data and a consequence weight
from the user on a 1-10 scale. Never supply the weight; it requires knowledge of
contracts, compliance exposure, and support cost that is not in the traces.

Rank by frequency times weight. Show the frequency ordering alongside it when
they disagree, and name the inversion.

### Blocking failures

Ask which failures are blocking, meaning not traded against velocity at any
rate. Privacy, compliance, and safety failures usually qualify.

A blocking failure present at any rate produces HOLD regardless of the aggregate
pass rate. Do not average it into a composite.

### Threshold versus interval

If the confidence interval spans the ship threshold, the evidence does not
support a call. Say so. The remedy is more labeled data or an explicit decision
to accept the uncertainty, not a more confident sentence.

## Output: the one-page recommendation

Five sections, this order:

1. **The call.** First line. Ship or hold.
2. **The evidence.** Corrected rate, interval, sample size, measurement date.
3. **The blocking issue,** if any. What, how often, what it costs.
4. **The fix and ETA.**
5. **What is being accepted.** Every failure mode shipping unresolved, with its
   rate and its mitigation.

Section 5 is mandatory. Do not omit it even when the user asks for brevity. An
unlisted accepted failure is a surprise in a future postmortem.

## Anti-Patterns

- Reporting a judge score as a pass rate.
- Point estimates with no interval.
- A composite quality score that averages across failure modes.
- Trading a blocking failure against an aggregate rate.
- Recommending ship or hold without naming what is being accepted.
- Softening an unanswered validation question to avoid friction with engineering.
