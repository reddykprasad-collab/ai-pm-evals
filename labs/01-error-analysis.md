# Lab 1: Error Analysis

**45 minutes.** The most important lab here. Everything else depends on it.

Do not open `dataset/answer_key.jsonl`.

---

## What you are doing

You own Signal, an AI assistant that turns customer feedback into product
tickets. It shipped six weeks ago. Support is complaining, an engineer says
"it works fine in my testing," and your VP wants to know whether to keep
investing in it.

You have 200 traces. You have no idea what is wrong.

That is the actual starting position of AI product work, and the instinct most
people have is to guess at a list of problems and go looking for them. Do not.
The list you write before reading traces is a list of what you already believe.

## One thing to know before you start

The seven failure modes in this dataset were constructed, not observed. Nobody
ran error analysis on a real feedback-triage tool and found them. They were
chosen because each teaches something specific.

That is a real limitation and it cuts against the advice below. This lab tells
you never to start from a pre-defined list of failures, and the dataset you are
practicing on was built from exactly such a list.

Two consequences. The modes here are plausible, not representative, so do not
carry them to your own product as a checklist. And the exercise is easier than
real error analysis, because every failure was planted to be findable. Real
traces contain ambiguity, disagreement, and failures nobody has a name for.

What transfers is the method: read first, describe what you see, group by root
cause, rank by consequence. What does not transfer is this particular seven.

## Step 1: Read traces (25 min)

```bash
python3 tools/review.py
```

One trace at a time: the source feedback on top, Signal's ticket underneath.
Call it Pass or Fail. On a Fail, say what went wrong in one line.

Three rules for the notes:

**Write what you saw, not what you think caused it.**
Good: "Ticket says all platforms, source said iOS only."
Bad: "The model probably has a context window problem."

**Note the first thing that is wrong, not everything.**
Failures cascade. If the ticket dropped the scope qualifier and then wrote
acceptance criteria for the wrong scope, the second problem disappears when the
first is fixed. Chasing both inflates your counts and splits one root cause into two.

**Do not name categories yet.** Just describe. Naming too early makes every
later trace get squeezed into a bucket you invented on trace 4.

Stop at 40. You can do all 200 later; 40 is enough to build a taxonomy.

Check progress any time:

```bash
python3 tools/review.py --status
```

## Step 2: Group your notes (10 min)

Open `my_labels.json` and read your own notes end to end.

Group similar ones. Then do the harder half: **split notes that look alike but
have different causes.**

Merge these, same root cause:
- "missed the iOS-only bit"
- "missed the >500 rows condition"
- "dropped the multi-select detail"

Split these, different root causes:
- "invented a 40% figure" (fabricates an external fact)
- "assigned Acme's quote to Cobalt" (fabricates who said it)

Both look like "made something up." One is a grounding failure in the summary,
the other is a record-linking bug. They get fixed by different people in
different sprints. One category would hide that.

Aim for five to eight categories. Each one needs a name and a one-line
definition specific enough that a colleague applying it to the same traces
would land on the same answer.

## Step 3: Write your taxonomy (5 min)

Copy the template and fill it in:

```bash
cp labs/my_taxonomy.template.json my_taxonomy.json
```

```json
{
  "categories": [
    {
      "name": "Invented impact claims",
      "definition": "Ticket states user counts, revenue, or churn risk absent from the source",
      "maps_to": "fabricated_evidence"
    }
  ],
  "ranking": ["fabricated_evidence", "dropped_constraint"]
}
```

`maps_to` is you declaring which planted mode your category corresponds to.
The valid codes are in the README table. Use `"none"` if you think you found
something the answer key does not track. Sometimes you will be right.

`ranking` is your ordering by frequency, most common first.

Guess the mapping honestly. Editing your taxonomy to match codes you skimmed
from the README produces a good score and teaches you nothing.

## Step 4: Get scored (5 min)

```bash
python3 tools/score_taxonomy.py
```

Four numbers, deliberately not averaged:

**Coverage.** Which planted modes did you find. Missing one means a whole class
of failure is invisible to you, and would stay invisible in production.

**Category precision.** Categories of yours that map to nothing. Could be a real
failure the key does not track. Could be you pattern-matching on noise. Look at
the traces again and decide which.

**Label agreement.** Where your pass/fail call disagreed with ground truth. The
report lists traces you passed that contain planted failures. Go read those.
They are the shape of what you are blind to.

**Prioritization.** Your frequency ranking against the true one.

## What to actually take from this

The scorecard ends with the PII leak, and that ending is the lab.

`pii_leak` sits near the bottom on frequency. If you ranked by rate, you put a
compliance incident below a formatting problem. Customer emails and phone
numbers are being copied into tickets that sync to a third-party tracker.

Rank by frequency times consequence. The frequency half comes from your traces.
The consequence half comes from you, and no eval tool will ever supply it.
That judgment is the part of this job that does not automate.

## Before moving on

Look at your categories and sort them into three piles:

- **Just fix it.** The prompt never asked for the behavior. No evaluator needed;
  change the prompt. Most `dropped_constraint` failures are this.
- **Code check.** Objectively verifiable. `schema_violation` is a schema
  validator. `pii_leak` is a regex. `wrong_attribution` is a string comparison
  against the source record. None of these need an LLM.
- **Needs a judge.** Genuinely requires interpretation. On this dataset, that is
  `unactionable_output` and little else.

Most people reach for an LLM judge first. It is the slowest, most expensive, and
least reliable of the three options. Use it only where nothing cheaper works.

That last pile is Lab 2.

→ [Lab 2: Write a judge](02-write-a-judge.md)
