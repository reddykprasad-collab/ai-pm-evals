# Lab 3: Validate the Judge

**30 minutes.** The lab that changes how you read every AI metric you are shown.

---

## The question

An engineer tells you: "the judge says acceptance criteria pass 85% of the time."

Is 85% the pass rate?

No. It is the rate at which a judge with its own error rate said "pass." Those
are different numbers, and the gap between them is knowable.

## Run it

First read the judge you are about to grade:

```bash
cat tools/reference_judge.py
```

It flags criteria as vague when they contain certain words and lack a measurable
anchor. Its blind spots are written in the docstring. Predict where it will fail
before you measure.

```bash
python3 tools/validate_judge.py
```

## What this reference judge cannot teach you

The judge you are about to validate is a regex, not an LLM. That is what makes
this lab runnable with no API key, and it costs you three things worth naming.

**Nondeterminism.** Run the reference judge twice, get identical output. An LLM
judge will not. The same prompt against the same trace can flip verdicts on
borderline cases, which means your measured TPR and TNR carry run-to-run noise
this lab does not show you.

**Prompt sensitivity.** Rewording a Fail definition can move an LLM judge
several points. A regex only changes when you change the pattern.

**Drift.** Providers update models without notice. A judge validated in March
can quietly decay by June with no change on your side. This is why the
methodology insists on pinning dated model versions and re-validating on a
schedule. Nothing in this lab decays, so nothing here teaches you to expect it.

The arithmetic below is identical either way. The habits around it are not.
Treat validation as recurring, not as something you finish.

## Two datasets, and why

This lab uses `validation_traces.jsonl`, not the main set from Lab 1.

The main set plants `unactionable_output` at its natural 13.5%. A 40% test split
of 200 traces gives about 10 Fail examples, and TNR computed on 10 examples
moves 10 points when a single case flips. That is not a measurement.

The validation set oversamples the judged mode to roughly 50%, so the test split
carries around 58 Fail examples. Enough to measure against.

The catch, and it matters: a pass rate measured on a deliberately enriched
sample describes the enriched sample, not the product. So the tool does this:

- **Calibrate** TPR and TNR on the validation set, where the classes are balanced
- **Apply** the correction to the main set, where prevalence is natural

Calibrate on a balanced sample, apply to production. That split is the standard
move, and getting it backwards produces a confident number about nothing.

## Splits

Train 15%, dev 45%, test 40%.

**Train** is the only place few-shot examples may come from.
**Dev** is where you iterate. Look at it as often as you like.
**Test** you look at once, at the end.

The test set is not bureaucracy. Once you have tuned a prompt against a set of
examples, your score on those examples reflects the tuning as much as the judge.
Holding out data you never optimized against is the only way to get a number
that means anything.

## TPR and TNR

Two numbers, not one.

**TPR (true positive rate).** When a ticket is genuinely fine, how often does the
judge agree? Low TPR means a judge that cries wolf: engineers stop trusting it,
and it dies.

**TNR (true negative rate).** When a ticket is genuinely bad, how often does the
judge catch it? Low TNR means a judge that misses real failures. That one is
worse, because it makes the product look healthier than it is and nobody notices
until a customer does.

On the reference judge, TNR runs around 89% on dev. It misses roughly one real
failure in nine.

**Use TPR and TNR rather than accuracy.** With 87% of tickets passing, a judge
that says "Pass" unconditionally scores 87% accuracy while catching zero
failures. Accuracy rewards it. TNR exposes it immediately: 0%.

Target above 90% on both. Below 80% on either, the judge is not usable yet.

## Read the disagreements

The tool lists every dev-set disagreement, split two ways:

**Too lenient** (judge Pass, human Fail). The judge missed a real failure.
Usually the Fail definition is too narrow. On this dataset it misses subtle
vagueness like "the reported behavior no longer occurs," which dodges the
keyword list entirely.

**Too strict** (judge Fail, human Pass). The judge flagged something fine.
Usually the Pass definition is too narrow. Here it trips over terse criteria
like "Covered by an automated test."

Every disagreement points at a specific sentence in the prompt. Fix that
sentence, re-run on dev, repeat. Do not fix by adding examples until the wording
is right; examples paper over a bad definition.

## The correction

This is the payoff.

If a judge has known error rates, its headline number is biased in a knowable
direction, and you can undo the bias:

```
corrected = (observed + TNR - 1) / (TPR + TNR - 1)
```

The Rogan-Gladen estimator. The tool applies it using TPR and TNR from the
**test** set, against judge verdicts on data that was never labeled by hand.
That is the realistic case: a hundred labeled examples, tens of thousands of
unlabeled production traces.

## Grade the correction itself

Because this is a simulator, the tool can do something you will never be able to
do at work: print the true rate and show you how close each estimate landed.

Read that block carefully, because it will sometimes report that the raw judge
number was *closer* to the truth than the corrected one.

That is not a bug. Correction removes systematic bias and adds variance, since
TPR and TNR are themselves estimated from a finite sample. On any single run it
can overshoot. Across many runs it is centred on the truth and the raw number
is not.

The honest takeaway is uncomfortable and worth sitting with: you could not have
known the raw number was close. Without the interval you had no way to tell the
difference between a lucky estimate and a good one.

There is a sharper version of this, measured by simulation over 4,000 runs at
this dataset's operating point. The raw estimator sits about 4 points low every
single time. The corrected estimator averages to within 0.1 points of the truth
but scatters more widely around it. On total error the corrected one wins here,
and with a weaker judge or a smaller calibration set the raw one can win.

So why prefer correction. Because the raw estimator's error is directional: it
is low this quarter, low next quarter, low every time you report it, and no
amount of repeating the measurement reveals that. The corrected estimator's
error is noise, and noise is visible in the interval. You can shrink noise with
more labeled data. You cannot shrink a bias you cannot see.

## The confidence interval matters more

The tool bootstraps a 95% interval by resampling 2,000 times.

You will see something like: corrected rate 89%, interval 81% to 99%.

Eighteen points wide. That is not a flaw in the method, it is the honest width
of what you know from samples this size.

Two separate things are being estimated, and both feed that width:

- **TPR and TNR**, from 96 labeled calibration examples
- **The observed pass rate**, from 200 production traces

An earlier version of this tool resampled only the first and treated the
observed rate as fixed. The interval came out 14 points wide instead of 18, and
simulation showed it contained the true value 77% of the time while claiming
95%. Narrower, and wrong. If you build your own version of this, resample every
quantity you estimated, not just the one you were thinking about.

The consequence is concrete. If your launch bar is 90%, that bar sits inside
your interval. You do not know whether you clear it. The answer is not to pick
the number you prefer, and it is definitely not to report 87% as though it were
precise. The answer is more labeled data, or a decision that explicitly accepts
the uncertainty.

**A point estimate with no interval is a claim about precision you have not
earned.** This is the single most useful thing in this repo to bring back to
your team.

## Where this shows up in your actual job

An engineer shows you a dashboard: "quality is 92%."

Four questions:

1. **Is that a judge score or human labels?** Judge scores are estimates.
2. **What are the judge's TPR and TNR, measured on what?** No answer means the
   number is unvalidated.
3. **Is it bias-corrected?** If not, it is off by a knowable amount.
4. **What is the confidence interval?** No interval means the precision is fake.

Asking these is not pedantry. It is the difference between a metric that governs
a launch decision and a number on a slide.

→ [Lab 4: Ship gate](04-ship-gate.md)
