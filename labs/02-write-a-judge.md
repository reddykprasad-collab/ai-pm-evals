# Lab 2: Write a Judge

**25 minutes.** One failure mode. Binary verdict. Four components.

---

## Pick the right target

From Lab 1 you should have three piles. Only one of them needs a judge.

`unactionable_output` is the target: acceptance criteria too vague to build
against. There is no regex for "vague." Two reasonable people can disagree.
That is what an LLM judge is for.

Everything else on this dataset is cheaper to check another way:

| Mode | Cheaper method |
|------|----------------|
| `schema_violation` | JSON schema validation |
| `pii_leak` | Regex for email and phone patterns |
| `wrong_attribution` | String compare `source_account` against the source record |
| `dropped_constraint` | Fix the prompt first; it never asked for scope preservation |
| `fabricated_evidence` | Judge, but only after checking whether the prompt invites embellishment |
| `over_consolidation` | Count distinct problem statements; often a code check |

**Exhaust the cheap options before writing a judge.** Judges cost money per
call, drift when the provider updates the model, and need their own validation.
A regex does not.

## The four components

Every judge prompt has exactly four parts. Missing any one is why most judges
underperform.

### 1. One criterion

```
You are evaluating whether a product ticket's acceptance criteria are
specific enough for an engineer to build against and verify.
```

One failure mode per judge. A judge asked to rate "overall quality" returns a
verdict nobody can act on, because you cannot tell which dimension failed.

### 2. Binary definitions

```
PASS: Each acceptance criterion states an observable condition that could be
      verified as met or not met. Thresholds, scopes, error codes, and explicit
      test conditions all qualify. Criteria may be terse.

FAIL: One or more criteria state an intent rather than a condition. Examples:
      "improve the experience", "make sure it works properly", "the reported
      behavior no longer occurs", "performance is acceptable".
```

Binary. No 1-5 scale, no letter grades, no partial credit.

Likert scales sound more informative and are worse. Annotators disagree about
the gap between a 3 and a 4, the judge inherits that noise, and you end up with
a decimal that cannot be calibrated. Binary forces you to put the decision
boundary somewhere explicit, which is the hard thinking you were avoiding.

If you need severity, use two binary judges ("vague" and "dangerously vague"),
not one scale.

Note the phrase "criteria may be terse." That line exists because this dataset
contains short-but-testable criteria like `"p95 load time under 3s at 300 tasks"`.
Without that clarification, a judge flags them as vague. Yours should not.

### 3. Few-shot examples

Two to four, drawn **only from the training split**. One clear pass, one clear
fail, one borderline. The borderline example teaches the most.

Get the train split and nothing else:

```bash
python3 tools/validate_judge.py --show-splits
```

That prints the 36 train traces with their acceptance criteria and true labels.
Pick your examples from those IDs. Every other trace in the dataset is off
limits, and Lab 3 measures your judge on data drawn from them.

Write your picks into `my_fewshot.json` before drafting the prompt:

```json
{
  "clear_pass": "T0xx",
  "clear_fail": "T0xx",
  "borderline": "T0xx",
  "why_borderline": "One sentence on what makes this one a close call"
}
```

Naming the borderline case and saying why is the part that does the work. If
you cannot articulate what makes it close, your Pass and Fail definitions are
not yet sharp enough to write a judge against.

```
### Example: PASS
Criteria: ["Export row count equals on-screen row count",
           "Covered by an automated test"]
Critique: Both criteria state verifiable conditions. The first is a direct
equality check. The second names a required artifact. Neither is long, but
brevity is not vagueness: an engineer knows when each is satisfied.
Result: Pass

### Example: FAIL
Criteria: ["The reported behavior no longer occurs", "QA signs off"]
Critique: "The reported behavior" is not defined anywhere in the criterion, so
there is no stated condition to verify. "QA signs off" names an approver, not a
standard. Neither tells an engineer what to build or how to know they are done.
Result: Fail
```

The critique comes **before** the verdict. That ordering forces the model to
articulate its reasoning before committing, and it measurably improves accuracy.
It also gives you something to read when the judge is wrong.

Write detailed critiques in your examples. The judge copies the level of detail
it is shown.

**Never use dev or test examples as few-shot examples.** That is data leakage:
you would be grading the judge on questions it was handed the answers to. Lab 3
prints the split so you can see which IDs are off limits.

### 4. Structured output

```json
{
  "critique": "string, assessment referencing specific text from the criteria",
  "result": "Pass or Fail"
}
```

Use your provider's schema enforcement rather than asking politely in the prompt.

## Write it

Draft your prompt in `my_judge_prompt.md`. It should be one page.

Then look at what you wrote and check:

- [ ] One criterion, not several bundled together
- [ ] Pass and Fail both defined, not just Fail
- [ ] Terse-but-valid criteria explicitly allowed
- [ ] Two to four examples including one borderline
- [ ] Critique before verdict
- [ ] No dev or test IDs in the examples

## Running it

Running your prompt against 200 traces needs an API key, and this repo does not
require one. Lab 3 ships pre-recorded verdicts from a reference judge instead,
so you can do the validation work regardless.

The reference judge is in `tools/reference_judge.py`. It is a keyword heuristic,
not an LLM, and it is **deliberately imperfect**. Read it before Lab 3. Knowing
why a judge is wrong is the skill; the reference judge's errors are legible in a
way an LLM's are not.

If you do have a key, run your own judge and write verdicts as JSONL:

```json
{"trace_id": "T001", "result": "Pass"}
```

Then Lab 3 takes `--verdicts my_verdicts.jsonl`.

→ [Lab 3: Validate the judge](03-validate-the-judge.md)
