# Lab 4: Ship Gate

**20 minutes.** Numbers are not the deliverable. The decision is.

---

## The situation

Signal's next release is scheduled for Thursday. You have failure rates, a
validated judge, and a corrected pass rate with an interval around it.

Your VP asks: do we ship?

Nothing in Labs 1 through 3 answers that. Eval work produces evidence. Turning
evidence into a decision is the part that is your job and nobody else's.

## Run it

```bash
python3 tools/ship_gate.py
```

## Rate is not risk

The tool multiplies each failure rate by a severity weight:

```
fabricated_evidence    15.5%   weight 3.0    risk 0.465
pii_leak                4.5%   weight 10.0   risk 0.450
dropped_constraint     15.0%   weight 2.5    risk 0.375
```

By frequency, `fabricated_evidence` is your top problem. By risk, `pii_leak` is
essentially tied with it at a third the frequency.

**The weights are not in the data.** They come from you. An engineer can tell you
how often something happens. Only you can say what it costs when it does, because
that requires knowing the customer contract, the compliance exposure, the renewal
conversation, and the support burden.

This is worth being explicit about, because it is the answer to "will AI replace
PMs on eval work." The measurement automates. The consequence weighting does not.

## Some failures are not tradeable

The tool returns HOLD, and not because the clean rate is low.

`pii_leak` is marked blocking. Blocking means it is not weighed against anything.
It does not matter that 42% of tickets are perfect or that the other six modes
improved. Customer emails and phone numbers are being copied into tickets that
sync to a third-party tracker.

Some failures are quality problems you trade against velocity. Others are
incidents you do not ship. Knowing which is which, before the release meeting,
is most of the value of doing this work at all.

Decide your blocking list in advance. A blocking criterion invented during the
meeting where you are under pressure to ship is not a criterion.

## Write the recommendation

The deliverable is one page, in this order:

**1. The call.** First line. "Hold the Signal release." Not a summary of the
analysis that arrives at a call in paragraph six.

**2. The evidence.** The corrected rate and its interval. "Acceptance criteria
quality is 87%, with a 95% interval of 81% to 94%, on 200 traces."

**3. The blocking issue.** What it is, how often, what it costs. "Customer
contact details appear in 4.5% of tickets. Those tickets sync to Jira, which is
outside our data processing agreement."

**4. The fix and the ETA.** "Regex guardrail on ticket output, plus a backfill
scan of tickets created since launch. Two days."

**5. What you are accepting.** Name the failures you are shipping with.
"We are shipping with a 15% fabricated-evidence rate. Mitigation is the source
quote next to every claim. We will re-measure in two weeks."

Point 5 is the one PMs skip and the one that protects you. A release note
listing known accepted failures is a decision on record. One that omits them is
a surprise waiting for a postmortem, and in that room the question will be
whether you knew.

## Write yours now

Do it before reading further. One page, five sections, using the real numbers
the tools printed.

## Then go do it for real

The point was never Signal.

Pick the AI feature you actually own. You now have the loop:

1. Pull 40 outputs. Any 40. Screenshot them if that is the only access you have.
2. Read them and take notes on failures, first-thing-wrong only.
3. Group into five to eight categories.
4. Sort into prompt fix, code check, needs a judge.
5. Build the cheapest evaluator for the top category by risk.
6. Validate it against human labels before trusting a number from it.
7. Re-run after every prompt change, model swap, and incident.

Step 1 is the one people skip, and it is the whole thing. Forty outputs and a
notes column beats any dashboard you have not validated.

## If you want to go deeper

This repo teaches the loop. It leaves out production monitoring, CI integration,
RAG-specific evaluation, agent trajectory evaluation, annotation tooling, and
most of what a real eval practice needs.

- [`hamelsmu/evals-skills`](https://github.com/hamelsmu/evals-skills) for the
  working toolkit
- [AI Evals course](https://maven.com/parlance-labs/evals) by Hamel Husain and
  Shreya Shankar for the full process

← [Back to README](../README.md)
