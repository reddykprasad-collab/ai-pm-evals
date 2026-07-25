# Reporting Eval Results Upward

Eval numbers do not survive contact with a leadership meeting on their own.
Here is how to carry them.

---

## The four questions to ask before you repeat a number

When an engineer hands you a quality figure, ask these. Not to be difficult:
because you are the one who will be quoted on it.

1. **Is that human labels or a judge score?**
2. **If a judge, what are its TPR and TNR, and on how many examples?**
3. **Is it bias-corrected?**
4. **What is the confidence interval?**

If questions 2 through 4 have no answers, the number is a signal, not a
measurement. Say "early signal" when you repeat it. Do not put it on a slide as
a percentage with a decimal point.

## What to say when the number is soft

Bad: "Quality is 87%."

Bad: "It's hard to say, there's a lot of uncertainty here."

Good: "Acceptance criteria pass around 87%, with a range of 81 to 94 on a
sample of 200. Our bar is 90, which sits inside that range, so we cannot
honestly say whether we clear it. Another 150 labeled examples would narrow it
enough to decide. That is two days."

The third version gives a number, states its limits, and names the cost of
resolving them. That is the register that gets believed.

## Never present a composite quality score

"Overall AI quality: 84%" invites exactly one question you cannot answer:
84% of what?

Report per failure mode. A feature that fabricates evidence 15% of the time and
leaks PII 4% of the time does not have one quality problem. It has two, with
different owners, different fixes, and wildly different consequences. Averaging
them produces a number that hides the one that matters.

## Frame the weights as your decision

When you present risk rankings, say out loud that the consequence weights are a
product judgment, not a measurement.

"Engineering measured the rates. I set the severity weights, using the DPA
exposure and what support tells me these cost. If you weight them differently,
the ranking changes, and I want to know if you do."

This does two things. It makes the reasoning auditable. And it puts the part of
the analysis that requires your judgment on the record as yours, which is worth
doing.

## Always name what you are accepting

Every ship decision accepts some failures. List them, with rates and mitigations.

"Shipping with a 15% fabricated-evidence rate. Mitigation is that every claim
now renders next to its source quote, so a reviewer can catch it. Re-measuring
in two weeks."

This is the sentence people skip because it sounds like admitting weakness. It
is the opposite. An accepted failure that was named in advance is a decision.
The same failure discovered later, unnamed, is a thing you missed.

## When someone wants a single number anyway

They will. Give them the one that is load-bearing, with its range, and say what
it excludes.

"The number I would use is 87% on acceptance criteria quality, plus or minus 6.
It does not cover the PII issue, which is a separate hold."

Do not invent a composite to satisfy the request. Do not refuse to give a number
either. Pick the one that governs the decision and say what it leaves out.
