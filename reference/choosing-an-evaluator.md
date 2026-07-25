# Choosing an Evaluator

A decision guide. Work top to bottom and stop at the first match.

---

## 1. Did the prompt ever ask for this behavior?

If not, you do not have an eval problem. You have a missing instruction.

Signal drops scope qualifiers because nothing in its prompt says to preserve
them. Building a judge to detect that would be measuring your own omission on a
schedule.

**Fix the prompt. Re-measure. Then decide whether anything is left.**

Exception: for safety and compliance requirements, add the instruction *and*
keep an evaluator as a regression guard. Prompts get edited by people who do not
know what the line was for.

## 2. Can code check it?

If a deterministic function can decide it, write the function.

| Failure | Check |
|---------|-------|
| Missing or malformed field | JSON schema validation |
| PII in output | Regex for email, phone, account patterns |
| Wrong account attribution | String compare against the source record |
| Output too long | Length check |
| Invalid enum value | Set membership |
| Broken JSON | Parse it |
| Missing required citation | Substring search against retrieved context |

Code checks are free per call, instant, deterministic, and never drift when a
provider updates a model. They are strictly better wherever they apply.

**People reach for LLM judges on problems a regex solves.** Before writing a
judge, say out loud what makes the decision genuinely ambiguous. If you cannot,
it probably is not.

Some failures that sound subjective are not. "Does the response suggest general
rather than specific questions" sounds semantic; a keyword check for "usually,"
"typically," and "normally" gets most of it.

## 3. Does it need judgment?

Only now consider an LLM judge. Signs you are in the right place:

- Two careful reviewers could reasonably disagree
- The decision depends on meaning, not form
- You cannot write the rule as a list of conditions after genuinely trying

Examples: tone appropriateness, faithfulness to source, whether an explanation
actually explains, whether acceptance criteria are specific enough.

Requirements before you start:

- Error analysis is done and this specific mode is named
- At least 20 clear Pass and 20 clear Fail examples labeled by hand
- Willingness to validate it (Lab 3), because an unvalidated judge is a number
  generator, not a measurement

## 4. Does it need a human?

Some things do not reduce to an automated check at any quality level:

- Whether the output is *useful*, as opposed to correct
- Brand voice on high-visibility surfaces
- Novel failure modes you have not seen yet
- Anything where being wrong is catastrophic and volume is low

Sample and review on a schedule. Human review is also the only way to discover
failure modes your evaluators do not cover, which is why error analysis is
recurring work rather than a one-time project.

---

## Cost ordering

Cheapest and most reliable first:

1. Fix the prompt
2. Code check
3. LLM judge
4. Human review

Most teams invert this and start at 3. It is the most expensive option, the
least reliable, and the only one that needs its own eval.

## A note on scores

Do not use ROUGE, BLEU, BERTScore, or embedding cosine similarity as primary
quality metrics. They measure surface overlap with a reference text. They move
when the wording changes and sit still when the meaning breaks, which is exactly
backwards from what you need.

If you are handed a dashboard built on them, the number is not measuring quality.
