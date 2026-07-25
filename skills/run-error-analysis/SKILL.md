---
name: run-error-analysis
description: >
  Guide a product manager through error analysis on their own AI feature's
  outputs, producing a failure taxonomy with frequency and risk ranking. Use
  when the user owns an AI feature and cannot describe its quality in numbers,
  after quality complaints, or before setting a launch bar. Do NOT use when the
  user already has a validated failure taxonomy. Use draft-judge-prompt instead.
---

# Run Error Analysis

Produce a failure taxonomy from the user's own AI outputs.

## Overview

1. Get 40+ outputs from the user, in whatever form they can access
2. Present them one at a time for pass/fail plus a note
3. Group notes into 5-8 categories after 30
4. Rank by frequency times consequence
5. Sort each category into prompt fix, code check, or judge

## Prerequisites

The user must supply real outputs. If they have none, do not proceed to
categories from imagination. Options in order: export from the product's admin
view, ask an engineer for a query against the logs, screenshot 40 outputs by
hand, or run 40 inputs through the feature manually.

## Core Instructions

### Step 1: Collect

Ask what access the user has. Accept screenshots, CSV, JSON, or pasted text.

Capture the input alongside the output. A summary cannot be judged without the
source it summarized.

Target 40 to start. Stop at ~100 or when 20 consecutive outputs reveal no new
kind of failure.

### Step 2: Review

Present one output at a time with its input. Ask for Pass or Fail and a
one-line note on failures.

Enforce three rules:
- Observations, not diagnoses. "Dropped the iOS-only scope" not "context window issue."
- First thing wrong only. Downstream symptoms disappear when the root cause is fixed.
- No category names yet.

If the user says something feels wrong but cannot articulate it, prompt with:
made-up facts, dropped requirements, wrong tone, merged distinct items, missing
fields, wrong attribution, unusable specificity.

### Step 3: Group

After 30 reviews, group the notes.

Split notes with different root causes even when they look similar. Fabricating
an external fact and misattributing a real quote are different bugs fixed by
different people.

Merge notes with the same root cause even when the surface differs. Three
different dropped qualifiers are one category.

Produce 5-8 categories, each with a name and a one-line definition specific
enough that a second reviewer would apply it identically.

Never present a category the user has not seen evidence for in their own data.

### Step 4: Rank

Compute frequency per category from the labeled set.

Then ask the user for a consequence weight per category on a 1-10 scale.
Do not supply these weights. Ask what it costs when this failure reaches a
customer: support load, contract exposure, trust, revenue.

Rank by frequency times weight. Show both orderings when they differ, and say
so explicitly.

Ask directly whether any category is blocking, meaning it is not traded against
velocity at any rate. Compliance, privacy, and safety failures usually are.

### Step 5: Route

Sort each category:

- **Prompt fix.** The prompt never asked for the behavior. Most common outcome.
- **Code check.** Deterministically verifiable. Schema, regex, string compare.
- **Judge.** Genuinely requires interpretation.
- **Human review.** Cannot be automated at acceptable quality.

Recommend the cheapest option that works. Reach for a judge only after stating
what makes the decision genuinely ambiguous.

## Output

A markdown table: category, definition, count, rate, weight, risk, routing.
Then the top three actions in risk order, and a named blocking list.

## Anti-Patterns

- Proposing failure categories before the user has read outputs.
- Accepting "hallucination" or "quality" as a category name.
- Supplying consequence weights instead of eliciting them.
- Recommending an LLM judge for anything a regex decides.
- Ranking by frequency alone.
- Treating this as one-time work rather than repeating after prompt changes,
  model swaps, and incidents.
