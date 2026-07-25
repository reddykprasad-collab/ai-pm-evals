# Glossary

Terms you will hit in an engineering conversation about AI quality, defined so
you can push back rather than nod.

---

**Trace.** The full record of one run: input, every intermediate model call,
tool use, retrieved documents, and final output. Judging quality from the final
output alone hides where things broke.

**Error analysis.** Reading traces and cataloguing how the system actually
fails, before building any metric. The step everyone skips and the one that
determines whether the rest is useful.

**Failure mode.** One specific way the system goes wrong, named precisely enough
that two people would label the same trace the same way. "Hallucination" is not
a failure mode. "Asserts user counts absent from the source" is.

**Evaluator.** Anything that returns a verdict on an output. Code check, LLM
judge, or human.

**LLM-as-judge.** Using a model to grade another model's output against a
written criterion. Needs validation against human labels before its numbers
mean anything.

**Binary pass/fail.** One criterion, two outcomes. Preferred over 1-5 scales,
which produce decimals that look precise and cannot be calibrated because
annotators disagree about the boundaries between levels.

**Golden set / eval set.** A fixed set of inputs with known-good expectations,
run on every change to catch regressions.

**TPR (true positive rate).** Of outputs that are genuinely fine, the share the
evaluator agrees are fine. Low TPR means false alarms and lost trust.

**TNR (true negative rate).** Of outputs that are genuinely bad, the share the
evaluator catches. Low TNR means the product looks healthier than it is.

**Why not accuracy.** If 90% of outputs pass, an evaluator that says "pass" to
everything scores 90% accuracy and catches nothing. Accuracy hides class
imbalance. TPR and TNR do not.

**Train / dev / test split.** Train supplies few-shot examples for a judge
prompt. Dev is for iteration. Test is looked at once, at the end, for an
unbiased number.

**Data leakage.** Using dev or test examples inside the judge prompt. The judge
then scores well on questions it was handed answers to, and the number is
meaningless.

**Rogan-Gladen correction.** Formula that converts an observed judge pass rate
into an estimate of the true rate, given the judge's TPR and TNR:
`(observed + TNR - 1) / (TPR + TNR - 1)`. Without it, a judge's headline number
is biased by a knowable amount.

**Confidence interval.** The range the true value plausibly sits in. A quality
claim with no interval is asserting a precision nobody measured.

**Bootstrap.** Estimating an interval by resampling your labeled data thousands
of times and observing the spread. Needs no distributional assumptions.

**Guardrail.** A check that runs in production and blocks or flags an output
before a user sees it, as opposed to an eval that measures after the fact.

**Regression gate.** A quality bar wired into CI. Below it, the change does not
merge.

**Drift.** Quality moving over time without a code change. Causes include
provider model updates, changing user behavior, and stale retrieved content.
The reason evals are recurring rather than one-time.

**Pinning.** Specifying an exact dated model version rather than a floating
alias, so a silent provider update does not change your results underneath you.

**Synthetic data.** Generated test inputs, used when real examples are scarce.
Useful for coverage of rare cases. Not a substitute for real traces, because it
reflects what you imagined rather than what users do.
