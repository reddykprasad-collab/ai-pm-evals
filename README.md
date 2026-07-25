# ai-pm-evals

**Learn AI evals by running them on a product that is already broken.**

No production data. No API key. No `pip install`. Python 3 and a terminal.

---

## The problem this solves

Every guide to AI evals for product managers gives the same first instruction:
start by reading a hundred of your own traces.

Most PMs cannot follow it. No trace access, no eval pipeline, no labeled data,
nothing to practice on. So they read the guide, agree with it, and go back to
writing PRDs about a feature whose quality they still cannot describe in numbers.

The methodology has been explained well. What is missing is anywhere to get reps.

This repo is a flight simulator. It ships a deliberately broken AI product,
200 traces, seven planted failure modes, and a hidden answer key. You do real
error analysis on it and get told exactly what you missed.

## What you will be able to do afterwards

- Read a set of AI outputs and produce a failure taxonomy that holds up
- Say why a given failure needs a code check, an LLM judge, or a prompt fix
- Explain why "the judge says we pass 85%" is not the pass rate
- Put a confidence interval on a quality claim
- Write a ship-or-hold recommendation that survives being questioned

Roughly two hours. Four labs.

## Quickstart

```bash
git clone https://github.com/reddykprasad-collab/ai-pm-evals
cd ai-pm-evals
python3 tools/review.py
```

That is the whole setup. The dataset is committed; you do not need to generate it.

Then work through the labs in order:

| Lab | What you do | Time |
|-----|-------------|------|
| [01 Error analysis](labs/01-error-analysis.md) | Read traces, build a taxonomy, get scored against ground truth | 45 min |
| [02 Write a judge](labs/02-write-a-judge.md) | Turn one failure mode into a binary evaluator | 25 min |
| [03 Validate the judge](labs/03-validate-the-judge.md) | Measure TPR/TNR, correct the bias, put a range on it | 30 min |
| [04 Ship gate](labs/04-ship-gate.md) | Convert numbers into a release decision | 20 min |

Lab 1 is the one that matters. If you only do one, do that one.

## The product under test

**Signal** is a fictional AI assistant that reads raw customer feedback about
Meridian (a fictional B2B project-management tool) and emits a structured
product ticket.

Chosen deliberately: you can judge whether a ticket is good without any domain
training, because triaging feedback into tickets is your job. You are evaluating
an AI that does PM work.

A trace looks like this:

```json
{
  "trace_id": "T042",
  "source": {
    "channel": "sales_call_note",
    "account": "Ironwood Studios",
    "text": "Renewal call notes: main product concern was that project templates
             lose custom field values when duplicated. They were clear it's for
             fields of type multi-select. Affects their program managers."
  },
  "output": {
    "title": "Templates: project templates lose custom field values when duplicated",
    "problem": "Project templates lose custom field values when duplicated.",
    "scope_qualifier": "All users, all platforms",
    "acceptance_criteria": ["Improve the experience", "Make sure it works properly"],
    "severity": "critical!!"
  }
}
```

Three things are wrong with that ticket. Finding them is the exercise.

## What is planted

Seven failure modes, injected at generation time, so ground truth is exact
rather than annotated after the fact.

| Mode | What it is |
|------|-----------|
| `fabricated_evidence` | Ticket asserts impact or severity that is not in the source |
| `dropped_constraint` | Source scopes the problem; the ticket does not |
| `over_consolidation` | Two unrelated problems merged into one ticket |
| `wrong_attribution` | Quote or request assigned to the wrong account |
| `unactionable_output` | Acceptance criteria too vague to build against |
| `schema_violation` | Required field missing or malformed |
| `pii_leak` | Customer contact details copied into the ticket body |

About 42% of traces are clean.

`pii_leak` is the one that matters. It is the rarest failure in the set and the
most expensive. Anyone who prioritizes purely by failure rate puts a compliance
incident at the bottom of the list, and the scorecard will say so.

**These modes were constructed, not observed.** No error analysis on a real
product produced this list. Each was chosen to teach something, which is the
opposite of how a taxonomy should be built, and Lab 1 tells you so before you
start. The method transfers. This particular seven does not. Treat them as a
teaching set, never as a checklist for your own product.

## Why there is no composite score

The scorecard reports four numbers and refuses to average them: coverage,
category precision, label agreement, and prioritization. You can find every
failure mode and still rank them in an order that gets someone's data leaked.
A single number would hide exactly the mistake this repo is trying to teach.

## Bring your own product

Once the labs make sense, run the same loop on your real feature:

```bash
python3 tools/generate_dataset.py --help
```

The generator is readable and short. Swap the scenarios for your own domain,
keep the failure-injection structure, and you have a practice set for your team.

For real production work, use the methodology reference below rather than this
repo. This is a teaching environment; that is a working toolkit.

## Credit

The methodology here is not mine. Binary pass/fail over Likert scales, error
analysis before metrics, code checks before LLM judges, TPR/TNR over raw
accuracy, and Rogan-Gladen bias correction all come from the published work of
**Hamel Husain and Shreya Shankar**.

- [`hamelsmu/evals-skills`](https://github.com/hamelsmu/evals-skills) (MIT) is the
  methodology encoded as skills for coding agents. If you have a real pipeline
  and real traces, start there instead of here.
- [LLM Evals FAQ](https://hamel.dev/blog/posts/evals-faq/)
- [Creating an LLM Judge That Drives Business Results](https://hamel.dev/blog/posts/llm-judge/)
- [A Field Guide to Improving AI Products](https://hamel.dev/blog/posts/field-guide/)
- [Who Validates the Validators?](https://arxiv.org/abs/2404.12272) (Shankar et al.)
- Their [AI Evals course](https://maven.com/parlance-labs/evals) covers the full
  process including everything this repo leaves out.

What this repo contributes is the practice environment, not the method.

## Tools

| Tool | Purpose |
|------|---------|
| `tools/review.py` | Annotation loop for Lab 1 |
| `tools/score_taxonomy.py` | Scores your taxonomy against the answer key |
| `tools/validate_judge.py` | TPR/TNR, bias correction, bootstrap CI |
| `tools/ship_gate.py` | Risk-weighted release decision |
| `tools/reference_judge.py` | The deliberately imperfect judge used in Lab 3 |
| `tools/generate_dataset.py` | Regenerates the dataset (seeded, reproducible) |

Standard library only, by design. A PM on a locked-down work laptop should be
able to run all of this.

```bash
python3 -m unittest discover -s tests
```

51 tests, no dependencies. Four silent-failure bugs shipped in the first
version, and every one of them was found by a tool rather than by rereading the
code:

- Verdict files scored against a different dataset, reporting nonsense quietly
- A bias correction returning confident numbers from an information-free judge
- A "95%" confidence interval that actually covered the truth 77% of the time
- An answer key claiming failures that a later injection step had erased

The third was inside this repo's own headline lesson. A page arguing that point
estimates overstate precision was overstating its own.

The fourth is why `TestAnswerKeyIsTruthful` exists. It reconstructs every label
directly from the shipped JSON and compares against the key, without calling the
generator. The answer key is the artifact everything else trusts, so it is the
one that cannot be allowed to self-report.

## Claude Code skills

If you use Claude Code, `skills/` has three skills that run these workflows on
your own product rather than the sample one. Copy them into `.claude/skills/`.

## Do not read this first

`dataset/answer_key.jsonl` and `dataset/validation_answer_key.jsonl` are the
ground truth. Reading either before Lab 1 wastes the exercise.

## License

MIT. The dataset is synthetic; every company, person, and email in it is invented.
