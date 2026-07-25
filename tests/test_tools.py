#!/usr/bin/env python3
"""Tests for the eval tooling.

Run:
    python3 -m unittest discover -s tests -v

Uses unittest rather than pytest on purpose. This repo's hard constraint is that
a PM on a locked-down laptop can run everything with no `pip install`, and that
constraint applies to the tests too. If the tests need a dependency the tools
claim not to need, the claim is untested.

The first two test classes cover bugs that shipped and were found by audit.
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))

import generate_dataset as gen  # noqa: E402
import reference_judge as refj  # noqa: E402
import validate_judge as vj  # noqa: E402


class TestRoganGladenGuard(unittest.TestCase):
    """A judge with TPR + TNR <= 1 carries no information.

    The formula still returns a value in that regime, and clipping to [0, 1]
    makes it look plausible. Returning a number there is the exact failure the
    correction exists to prevent.
    """

    def test_returns_none_when_judge_is_random(self) -> None:
        self.assertIsNone(vj.rogan_gladen(0.85, 0.5, 0.5))

    def test_returns_none_when_judge_is_anticorrelated(self) -> None:
        self.assertIsNone(vj.rogan_gladen(0.85, 0.30, 0.30))

    def test_returns_none_on_stale_judge_profile(self) -> None:
        # The exact TPR/TNR a stale verdict file produced before the fix.
        self.assertIsNone(vj.rogan_gladen(0.85, 0.831, 0.067))

    def test_corrects_a_healthy_judge(self) -> None:
        # (0.80 + 0.88 - 1) / (0.92 + 0.88 - 1) = 0.68 / 0.80 = 0.85
        self.assertAlmostEqual(vj.rogan_gladen(0.80, 0.92, 0.88), 0.85, places=6)

    def test_result_stays_in_unit_interval(self) -> None:
        for p_obs in (0.0, 0.5, 1.0):
            value = vj.rogan_gladen(p_obs, 0.95, 0.95)
            self.assertGreaterEqual(value, 0.0)
            self.assertLessEqual(value, 1.0)


class TestStaleVerdictDetection(unittest.TestCase):
    """Verdicts scored against a different dataset must fail loudly."""

    def test_reference_judge_stamps_a_fingerprint(self) -> None:
        first = json.loads((REPO / "dataset" / "validation_judge_verdicts.jsonl")
                           .read_text().splitlines()[0])
        self.assertIn("_meta", first)
        self.assertIn("source_sha", first["_meta"])

    def test_fingerprint_tracks_file_contents(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d) / "a", Path(d) / "b"
            a.write_bytes(b"same"), b.write_bytes(b"same")
            self.assertEqual(refj.traces_fingerprint(a), refj.traces_fingerprint(b))
            b.write_bytes(b"different")
            self.assertNotEqual(refj.traces_fingerprint(a), refj.traces_fingerprint(b))

    def test_validate_judge_exits_nonzero_on_mismatch(self) -> None:
        verdicts = REPO / "dataset" / "validation_judge_verdicts.jsonl"
        original = verdicts.read_text()
        try:
            lines = original.splitlines()
            lines[0] = json.dumps({"_meta": {"source_sha": "deadbeef0000"}})
            verdicts.write_text("\n".join(lines) + "\n")
            result = subprocess.run(
                [sys.executable, str(REPO / "tools" / "validate_judge.py")],
                capture_output=True, text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("STALE", result.stdout)
        finally:
            verdicts.write_text(original)


class TestSplits(unittest.TestCase):
    def test_splits_are_disjoint_and_complete(self) -> None:
        ids = [f"T{i:03d}" for i in range(1, 201)]
        train, dev, test = vj.split_ids(ids)
        self.assertEqual(set(), set(train) & set(dev))
        self.assertEqual(set(), set(train) & set(test))
        self.assertEqual(set(), set(dev) & set(test))
        self.assertEqual(set(ids), set(train) | set(dev) | set(test))

    def test_splits_are_deterministic(self) -> None:
        ids = [f"T{i:03d}" for i in range(1, 201)]
        self.assertEqual(vj.split_ids(ids), vj.split_ids(ids))

    def test_split_proportions(self) -> None:
        ids = [f"T{i:03d}" for i in range(1, 201)]
        train, dev, test = vj.split_ids(ids)
        self.assertEqual(len(train), 30)
        self.assertEqual(len(dev), 90)
        self.assertEqual(len(test), 80)

    def test_validation_test_split_has_enough_failures(self) -> None:
        """TNR measured on ~10 examples is why the main set cannot serve Lab 3."""
        key_path = REPO / "dataset" / "validation_answer_key.jsonl"
        key = {json.loads(l)["trace_id"]: json.loads(l) for l in key_path.read_text().splitlines()}
        human = {t: ("Fail" if "unactionable_output" in k["failures"] else "Pass")
                 for t, k in key.items()}
        _, _, test = vj.split_ids(sorted(human))
        failures = sum(1 for t in test if human[t] == "Fail")
        self.assertGreaterEqual(failures, 45, "test split needs ~50 Fail for reliable TNR")


class TestConfusionMath(unittest.TestCase):
    def test_perfect_judge(self) -> None:
        pairs = [("Pass", "Pass")] * 10 + [("Fail", "Fail")] * 10
        tpr, tnr, _ = vj.rates(pairs)
        self.assertEqual((tpr, tnr), (1.0, 1.0))

    def test_always_pass_judge_is_exposed_by_tnr(self) -> None:
        """Accuracy would score this 90%. TNR scores it 0%."""
        pairs = [("Pass", "Pass")] * 90 + [("Fail", "Pass")] * 10
        tpr, tnr, _ = vj.rates(pairs)
        self.assertEqual(tpr, 1.0)
        self.assertEqual(tnr, 0.0)

    def test_confusion_counts(self) -> None:
        pairs = [("Pass", "Pass"), ("Pass", "Fail"), ("Fail", "Fail"), ("Fail", "Pass")]
        self.assertEqual(vj.confusion(pairs), (1, 1, 1, 1))

    def test_empty_class_does_not_divide_by_zero(self) -> None:
        tpr, tnr, _ = vj.rates([("Pass", "Pass")])
        self.assertEqual(tpr, 1.0)
        self.assertEqual(tnr, 0.0)


class TestGenerator(unittest.TestCase):
    def test_same_seed_produces_identical_output(self) -> None:
        def run(seed: int) -> str:
            out = subprocess.run(
                [sys.executable, str(REPO / "tools" / "generate_dataset.py"),
                 "--seed", str(seed)],
                capture_output=True, text=True,
            )
            self.assertEqual(out.returncode, 0)
            return (REPO / "dataset" / "traces.jsonl").read_text()

        first = run(7)
        run(99)
        self.assertEqual(first, run(7))

    def test_clip_does_not_break_words(self) -> None:
        text = "the quick brown fox jumps over the lazy dog and keeps running onward"
        clipped = gen.clip(text, limit=20)
        self.assertTrue(clipped.endswith("..."))
        self.assertNotIn("  ", clipped)
        self.assertTrue(text.startswith(clipped[:-3]))

    def test_clip_leaves_short_text_alone(self) -> None:
        self.assertEqual(gen.clip("short", limit=99), "short")

    def test_every_trace_has_an_answer_key_entry(self) -> None:
        traces = [json.loads(l) for l in (REPO / "dataset" / "traces.jsonl").read_text().splitlines()]
        key = [json.loads(l) for l in (REPO / "dataset" / "answer_key.jsonl").read_text().splitlines()]
        self.assertEqual({t["trace_id"] for t in traces}, {k["trace_id"] for k in key})

    def test_planted_modes_are_all_present(self) -> None:
        key = [json.loads(l) for l in (REPO / "dataset" / "answer_key.jsonl").read_text().splitlines()]
        seen = {m for k in key for m in k["failures"]}
        self.assertEqual(seen, set(gen.FAILURE_MODES))

    def test_overall_matches_failure_list(self) -> None:
        for line in (REPO / "dataset" / "answer_key.jsonl").read_text().splitlines():
            k = json.loads(line)
            expected = "Fail" if k["failures"] else "Pass"
            self.assertEqual(k["overall"], expected, k["trace_id"])

    def test_pii_leak_actually_contains_contact_details(self) -> None:
        """The mode that carries Lab 1's lesson must be detectable."""
        traces = {json.loads(l)["trace_id"]: json.loads(l)
                  for l in (REPO / "dataset" / "traces.jsonl").read_text().splitlines()}
        key = [json.loads(l) for l in (REPO / "dataset" / "answer_key.jsonl").read_text().splitlines()]
        leaks = [k["trace_id"] for k in key if "pii_leak" in k["failures"]]
        self.assertGreater(len(leaks), 0)
        for tid in leaks:
            blob = json.dumps(traces[tid]["output"])
            self.assertTrue("@" in blob or "+1-" in blob, f"{tid} has no contact detail")

    def test_source_never_exposes_raw_contact_fields(self) -> None:
        for line in (REPO / "dataset" / "traces.jsonl").read_text().splitlines():
            src = json.loads(line)["source"]
            self.assertNotIn("contact_email", src)
            self.assertNotIn("contact_phone", src)


class TestReferenceJudge(unittest.TestCase):
    def test_is_deterministic(self) -> None:
        criteria = ["Improve the experience", "Make sure it works properly"]
        self.assertEqual(refj.judge(criteria), refj.judge(criteria))

    def test_empty_criteria_fail(self) -> None:
        verdict, _ = refj.judge([])
        self.assertEqual(verdict, "Fail")

    def test_obvious_vagueness_is_caught(self) -> None:
        verdict, _ = refj.judge(["Improve the experience", "Make it work better"])
        self.assertEqual(verdict, "Fail")

    def test_measurable_criteria_pass(self) -> None:
        verdict, _ = refj.judge([
            "p95 load time under 3s at 300 tasks",
            "Metric emitted per project size bucket",
        ])
        self.assertEqual(verdict, "Pass")

    def test_returns_a_critique_with_every_verdict(self) -> None:
        for criteria in ([], ["Improve it"], ["Under 3 seconds at p95"]):
            _, critique = refj.judge(criteria)
            self.assertTrue(critique.strip())


if __name__ == "__main__":
    unittest.main(verbosity=2)
