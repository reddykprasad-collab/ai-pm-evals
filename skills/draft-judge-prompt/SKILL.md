---
name: draft-judge-prompt
description: >
  Draft a binary LLM-as-judge prompt for one named failure mode, with the four
  required components and a split-discipline check. Use after error analysis has
  named a failure mode that genuinely requires interpretation. Do NOT use for
  failure modes a code check can decide, and do NOT use to validate a judge.
  That is read-eval-results.
---

# Draft Judge Prompt

Produce a judge prompt for exactly one failure mode.

## Prerequisites

- The failure mode is named and came from reading real outputs
- At least 20 clear Pass and 20 clear Fail examples exist, labeled by hand
- A code-based check has been ruled out

Before drafting, ask the user to state what makes this decision ambiguous. If
the answer describes a rule (a required field, a forbidden pattern, a value
range), write the code check instead and stop.

## Core Instructions

### Split the labeled data first

Train 10-20%, dev 40-45%, test 40-45%. Tell the user which IDs are in train.

Only train examples may appear in the prompt. Using dev or test examples is
leakage and invalidates every number produced later.

### The four components

**1. Task and criterion.** One failure mode. Name the artifact and the single
question being asked about it.

**2. Pass and Fail definitions.** Both, explicitly. Binary only.

Define Pass as carefully as Fail. Most judges fail because Pass was left
implicit, so the judge flags acceptable edge cases.

Include any legitimate variation that could be mistaken for failure. If terse
outputs are acceptable, say so in the Pass definition.

Refuse Likert scales. If the user wants severity, write two binary judges.

**3. Few-shot examples.** Two to four from train only: one clear Pass, one clear
Fail, one borderline. The borderline case carries the most signal.

Each example carries a detailed critique before its verdict. The judge copies
the detail level it is shown.

**4. Structured output.** Critique first, verdict second:

```json
{"critique": "string", "result": "Pass or Fail"}
```

Use provider schema enforcement rather than prompt instructions.

### Decide what the judge sees

Pass only what the decision requires. Faithfulness needs the source and the
output. Tone needs the persona and the output. Do not pass whole documents when
a snippet decides it.

### Pin the model

Specify a dated model version, not a floating alias. Record it beside the prompt.

## Output

The complete prompt, the train IDs used, the dev and test IDs held out, and the
pinned model version.

Close by directing the user to validate before trusting any number from it.

## Anti-Patterns

- More than one criterion per judge.
- Fail defined and Pass left implicit.
- Likert scales or 1-5 ratings.
- Few-shot examples drawn from dev or test.
- Verdict before critique.
- Shipping a judge without validating it against human labels.
