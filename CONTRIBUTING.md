# Contributing

Useful contributions, roughly in order of value:

## New failure modes

The seven planted modes cover common ground. Missing ones that would teach
something distinct are welcome. A new mode needs:

- A name that describes the observation, not a diagnosis
- Injection logic in `tools/generate_dataset.py`
- A target rate, and a reason for that rate
- A note on which evaluator type it should route to

Modes that teach a *judgment* lesson are more valuable than modes that add
variety. `pii_leak` exists to break frequency ranking, not to add a seventh item.

## New domains

The Signal dataset is B2B SaaS feedback triage. Parallel datasets for other
domains would extend reach, especially:

- Support-agent replies
- Clinical or regulated summarization, where the consequence weighting is sharper
- Code-assistant output

Follow the same shape: realistic source material, a clean derivation, planted
failures with exact ground truth.

## Run the tests

```bash
python3 -m unittest discover -s tests
```

Green before you open a PR. If you change the correction math, the split logic,
or the generator, add a test. Two silent-failure bugs shipped in v1 and both
were three lines of assertion away from being caught.

## Keep the constraints

Two rules that are not up for negotiation, because they are what makes this
usable by the intended audience:

1. **Standard library only.** No pandas, no numpy, no sklearn, no requests, and
   no pytest. A PM on a locked-down laptop must be able to run everything,
   tests included. Tests that need a dependency the tools claim not to need
   leave the claim untested.
2. **No API key required.** Every lab completes offline. Bring-your-own-key is an
   optional path, never a prerequisite.

## Prose

The labs are written to be read once, under time pressure, by someone skeptical
that this is worth their afternoon. Cuts are usually improvements. Additions
need to earn their length.

## What will be declined

- Turning this into a framework or a package
- Web UI
- A composite score in the scorecard
- Dependencies

Open an issue before large changes.
