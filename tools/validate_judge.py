#!/usr/bin/env python3
"""Validate a judge against human labels, then correct its bias.

This is Lab 3. It answers the question a PM actually gets asked:
"the judge says we pass 84% of the time, is that the real number?"

Almost never. This tool computes what the real number is, and how wide the
uncertainty band around it is.

Usage:
    python3 tools/validate_judge.py                 # use the reference judge
    python3 tools/validate_judge.py --verdicts my_verdicts.jsonl

Verdict file format, one JSON object per line:
    {"trace_id": "T001", "result": "Pass"}

Statistics implemented directly so this runs with no pip install.
"""

import argparse
import hashlib
import json
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DATASET = REPO / "dataset"

MODE = "unactionable_output"
W = 78


def split_ids(ids, seed=42):
    """Train 15% / dev 45% / test 40%, stratification handled by shuffling.

    Train examples are the only ones allowed inside a judge prompt. Dev is for
    iteration. Test is looked at once, at the end.
    """
    ids = sorted(ids)
    random.Random(seed).shuffle(ids)
    n = len(ids)
    n_train = int(n * 0.15)
    n_dev = int(n * 0.45)
    return ids[:n_train], ids[n_train:n_train + n_dev], ids[n_train + n_dev:]


def confusion(pairs):
    """pairs: list of (human, judge). Returns tp, fn, tn, fp with Pass positive."""
    tp = sum(1 for h, j in pairs if h == "Pass" and j == "Pass")
    fn = sum(1 for h, j in pairs if h == "Pass" and j == "Fail")
    tn = sum(1 for h, j in pairs if h == "Fail" and j == "Fail")
    fp = sum(1 for h, j in pairs if h == "Fail" and j == "Pass")
    return tp, fn, tn, fp


def rates(pairs):
    tp, fn, tn, fp = confusion(pairs)
    tpr = tp / (tp + fn) if (tp + fn) else 0.0
    tnr = tn / (tn + fp) if (tn + fp) else 0.0
    return tpr, tnr, (tp, fn, tn, fp)


def rogan_gladen(p_obs, tpr, tnr):
    """Correct an observed pass rate for known judge error.

    theta = (p_obs + TNR - 1) / (TPR + TNR - 1)

    Returns None when TPR + TNR <= 1, meaning the judge carries no information
    (at 1 it is a coin flip; below 1 it is anti-correlated with truth). The
    formula still yields a number in that regime, and clipping makes the number
    look plausible, which is how a broken judge gets reported as a result.
    """
    denom = tpr + tnr - 1
    if denom <= 1e-6:
        return None
    return min(1.0, max(0.0, (p_obs + tnr - 1) / denom))


def bootstrap_ci(pairs, prod_verdicts, n_boot=2000, seed=1):
    """95% interval for the corrected rate.

    Two independent things are estimated, and both must be resampled:

      1. TPR and TNR, from the finite labeled calibration set (`pairs`)
      2. The observed pass rate, from the finite production sample
         (`prod_verdicts`, a list of "Pass"/"Fail")

    Holding the observed rate fixed and resampling only the calibration set
    produces an interval that is roughly a third too narrow. Measured by
    simulation, that version covered the true value 77% of the time while
    claiming 95%. Resampling both sources brings coverage to about 94%.
    """
    rng = random.Random(seed)
    n_cal = len(pairs)
    n_prod = len(prod_verdicts)
    estimates = []
    for _ in range(n_boot):
        sample = [pairs[rng.randrange(n_cal)] for _ in range(n_cal)]
        tpr, tnr, _ = rates(sample)
        passes = sum(
            1 for _ in range(n_prod)
            if prod_verdicts[rng.randrange(n_prod)] == "Pass"
        )
        theta = rogan_gladen(passes / n_prod, tpr, tnr)
        if theta is not None:
            estimates.append(theta)
    if not estimates:
        return None, None
    estimates.sort()
    lo = estimates[int(0.025 * len(estimates))]
    hi = estimates[int(0.975 * len(estimates)) - 1]
    return lo, hi


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verdicts", default=None)
    parser.add_argument("--set", dest="which", choices=["main", "validation"],
                        default="validation",
                        help="dataset to validate against (default: validation)")
    parser.add_argument("--show-splits", action="store_true",
                        help="print the train split so you can pick few-shot examples")
    args = parser.parse_args()

    prefix = "validation_" if args.which == "validation" else ""
    TRACES = DATASET / f"{prefix}traces.jsonl"
    KEY = DATASET / f"{prefix}answer_key.jsonl"

    if not TRACES.exists():
        flag = " --validation-set" if args.which == "validation" else ""
        print(f"No {TRACES.name}. Generate it first:")
        print(f"    python3 tools/generate_dataset.py{flag}")
        return

    vpath = Path(args.verdicts) if args.verdicts else DATASET / f"{prefix}judge_verdicts.jsonl"
    if not vpath.is_absolute():
        vpath = REPO / vpath
    if not vpath.exists():
        print(f"No verdict file at {vpath}")
        print(f"Generate the reference judge with: "
              f"python3 tools/reference_judge.py --set {args.which}")
        return

    key = {json.loads(l)["trace_id"]: json.loads(l) for l in KEY.read_text().splitlines()}

    verdicts = {}
    meta = None
    for line in vpath.read_text().splitlines():
        rec = json.loads(line)
        if "_meta" in rec:
            meta = rec["_meta"]
            continue
        verdicts[rec["trace_id"]] = rec["result"]

    # A verdict file generated against a different dataset produces numbers that
    # look real and mean nothing. Refuse rather than report them.
    current_sha = hashlib.sha256(TRACES.read_bytes()).hexdigest()[:12]
    if meta and meta.get("source_sha") != current_sha:
        print("STALE VERDICT FILE\n")
        print(f"  {vpath.name} was generated against a different traces.jsonl.")
        print(f"  verdicts built from: {meta.get('source_sha')}")
        print(f"  current traces:      {current_sha}")
        print("\n  Scoring these against the current answer key would produce")
        print("  confident nonsense. Regenerate with:\n")
        print("      python3 tools/reference_judge.py")
        sys.exit(1)

    missing = [t for t in key if t not in verdicts]
    if missing and not meta:
        coverage = 1 - len(missing) / len(key)
        print(f"WARNING: verdicts cover {coverage:.0%} of traces "
              f"({len(missing)} missing). Metrics use the overlap only.\n")

    # Human label for this mode: Pass means the failure is absent.
    human = {tid: ("Fail" if MODE in k["failures"] else "Pass") for tid, k in key.items()}
    ids = [t for t in human if t in verdicts]
    train, dev, test = split_ids(ids)

    print("=" * W)
    print(f"  JUDGE VALIDATION  ({MODE})")
    print("=" * W)
    print(f"\n  Verdicts: {vpath.name}")
    print(f"  Splits    train {len(train)}   dev {len(dev)}   test {len(test)}")
    print("\n  Train examples are the only ones you may put in a judge prompt.")
    print("  Putting dev or test examples in the prompt is data leakage: the")
    print("  judge would be graded on examples it was shown the answers to.")

    if args.show_splits:
        traces = {json.loads(l)["trace_id"]: json.loads(l) for l in TRACES.read_text().splitlines()}
        print("\n" + "-" * W)
        print("TRAIN SPLIT  (the only IDs you may quote in a judge prompt)")
        print("-" * W)
        for tid in sorted(train):
            crit = traces[tid]["output"].get("acceptance_criteria", [])
            print(f"\n  {tid}   true label: {human[tid]}")
            if not crit:
                print("    <no acceptance criteria>")
            for c in crit:
                print(f"    - {c}")
        n_fail = sum(1 for t in train if human[t] == "Fail")
        print(f"\n  {n_fail} Fail / {len(train) - n_fail} Pass available as few-shot examples.")
        print("  Pick one clear Pass, one clear Fail, and one borderline case.")
        print(f"\n  Every other ID in this dataset is off limits for your prompt.")
        return

    for label, subset in (("DEV", dev), ("TEST", test)):
        pairs = [(human[t], verdicts[t]) for t in subset]
        tpr, tnr, (tp, fn, tn, fp) = rates(pairs)
        print("\n" + "-" * W)
        print(f"{label} SET  (n={len(subset)})")
        print("-" * W)
        print(f"\n              judge Pass   judge Fail")
        print(f"  human Pass  {tp:>10}   {fn:>10}")
        print(f"  human Fail  {fp:>10}   {tn:>10}")
        print(f"\n  TPR  {tpr:.1%}   when a ticket is genuinely fine, judge agrees this often")
        print(f"  TNR  {tnr:.1%}   when a ticket is genuinely bad, judge catches it this often")
        status = "OK" if (tpr > 0.9 and tnr > 0.9) else "NEEDS WORK"
        print(f"\n  Target is above 90% on both.  Status: {status}")
        if tnr <= 0.9:
            print(f"  TNR is the weak side. The judge misses {1 - tnr:.0%} of real failures.")
            print("  A judge that misses failures makes a product look healthier than it is.")

    # Disagreements on dev, which is where you are allowed to iterate.
    print("\n" + "-" * W)
    print("DISAGREEMENTS ON DEV  (this is where judge improvement comes from)")
    print("-" * W)
    misses = [(t, human[t], verdicts[t]) for t in dev if human[t] != verdicts[t]]
    if not misses:
        print("\n  None.")
    for t, h, j in misses[:8]:
        kind = "too lenient (missed a real failure)" if j == "Pass" else "too strict (flagged a fine ticket)"
        print(f"  {t}  human={h:4s} judge={j:4s}  {kind}")
    if len(misses) > 8:
        print(f"  ... and {len(misses) - 8} more")

    # The payoff. Calibrate on this set, then apply the correction to the set
    # that has the product's natural failure prevalence.
    #
    # The validation set deliberately oversamples the judged mode so TNR rests
    # on enough Fail examples. That same oversampling makes its own pass rate
    # meaningless as a product number. Correcting a rate measured on an
    # enriched sample estimates the enriched sample, not the product.
    test_pairs = [(human[t], verdicts[t]) for t in test]
    tpr_t, tnr_t, _ = rates(test_pairs)

    main_traces = DATASET / "traces.jsonl"
    main_verdicts_path = DATASET / "judge_verdicts.jsonl"
    main_key_path = DATASET / "answer_key.jsonl"
    if not (main_verdicts_path.exists() and main_key_path.exists()):
        print("\n  Main-set verdicts missing. Generate them to see the correction:")
        print("      python3 tools/reference_judge.py --set main")
        return

    main_verdicts = {}
    for line in main_verdicts_path.read_text().splitlines():
        rec = json.loads(line)
        if "_meta" not in rec:
            main_verdicts[rec["trace_id"]] = rec["result"]
    main_key = {json.loads(l)["trace_id"]: json.loads(l) for l in main_key_path.read_text().splitlines()}

    prod_verdicts = list(main_verdicts.values())
    p_obs = sum(1 for r in prod_verdicts if r == "Pass") / len(prod_verdicts)
    theta = rogan_gladen(p_obs, tpr_t, tnr_t)
    lo, hi = bootstrap_ci(test_pairs, prod_verdicts)

    # Only knowable because this is a simulator. In production you would never
    # have this number, which is the entire reason the correction exists.
    actual = sum(1 for k in main_key.values()
                 if MODE not in k["failures"]) / len(main_key)

    print("\n" + "=" * W)
    print("  WHAT YOU REPORT TO YOUR TEAM")
    print("=" * W)
    print(f"\n  Calibrated on: {len(test)} held-out examples from the validation set")
    print(f"  Applied to:    {len(main_verdicts)} traces at natural prevalence")
    print(f"\n  Raw judge pass rate:        {p_obs:.1%}")
    if theta is not None:
        print(f"  Bias-corrected true rate:   {theta:.1%}")
        if lo is not None:
            print(f"  95% confidence interval:    {lo:.1%} to {hi:.1%}")
        delta = (theta - p_obs) * 100
        print(f"\n  The raw number is biased by {abs(delta):.1f} points, because the judge")
        print("  has known error rates. Correcting for TPR and TNR removes that bias.")
        if lo is not None:
            width = (hi - lo) * 100
            print(f"\n  The larger point is the width: {width:.0f} percentage points.")
            print(f"  On this sample size, 'we pass {theta:.0%}' really means 'somewhere")
            print(f"  between {lo:.0%} and {hi:.0%}'. If your ship threshold sits inside")
            print("  that band, you do not have the evidence to make the call yet.")
            print("  The fix is more labeled data, not a more confident sentence.")

        # Grade the correction itself. Only possible in a simulator.
        print("\n" + "-" * W)
        print(f"  Ground truth (this dataset only): {actual:.1%}")
        raw_err = abs(p_obs - actual) * 100
        cor_err = abs(theta - actual) * 100
        print(f"    raw judge number was off by       {raw_err:5.1f} points")
        print(f"    bias-corrected number was off by  {cor_err:5.1f} points")
        inside = lo is not None and lo <= actual <= hi
        print(f"    truth inside the 95% interval:    {'yes' if inside else 'no'}")

        if cor_err > raw_err:
            print("\n  Note: the correction landed further from truth than the raw")
            print("  number on this run. That is expected behaviour, not a bug.")
            print("  Correcting removes systematic bias but adds variance, because")
            print("  TPR and TNR are themselves estimated from a finite sample. On")
            print("  any single run it can overshoot. Across many runs it is")
            print("  centred on the truth, while the raw number is not.")
            print("\n  You could not have known the raw number was close. That is")
            print("  the point: without the interval you had no way to tell.")
        else:
            print("\n  The correction moved the estimate toward the truth. It will not")
            print("  always, since TPR and TNR are themselves estimates, but it is")
            print("  centred on the truth across runs where the raw number is not.")

        print("\n  In production this block does not exist. You never learn the true")
        print("  rate, which is why a calibrated judge and an interval are the")
        print("  closest thing to knowing that you get. The interval is the")
        print("  deliverable. The point estimate on its own is decoration.")
    else:
        print("  Correction invalid: this judge carries no information.")
        print("  TPR + TNR is at or below 1, so the formula cannot be inverted.")
        print("  Fix the judge before reporting any number from it.")

    print("\n  Next: labs/04-ship-gate.md turns this into a release decision.\n")


if __name__ == "__main__":
    main()
