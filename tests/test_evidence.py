"""Offline regression checks. Model failure paths use saved synthetic responses."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from log_parser_lab import __main__ as cli, replay, report
from log_parser_lab.core import ProposalError

ROOT = Path(__file__).resolve().parents[1]


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.baseline = ROOT / "baseline-results.json"
        self.base = replay.read_record(self.baseline)
        self.model = replay.read_record(ROOT / "model-results-final.json")

    def simulate(self, errors=(), rejected=(), expected=0):
        rows = iter(enumerate(self.model["cases"]))

        def fake(case):
            i, row = next(rows)
            self.assertEqual(row["case_id"], case["id"])
            if i in errors:
                raise cli.ModelError("simulated failure")
            raw = "{}" if i in rejected else row["raw_model_output"]
            return raw, row["measurement"]

        with (tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()),
              contextlib.redirect_stderr(io.StringIO()), patch.object(cli, "infer", fake),
              patch.object(cli, "verify_model", return_value=self.model["model"])):
            output = Path(folder) / "record.json"
            page = Path(folder) / "page.html"
            self.assertEqual(cli.main(["--mode", "model", "--authorized-local", "--repeat", "2",
                                       "--output", str(output)]), expected)
            self.assertEqual(replay.main([str(output)]), expected)
            self.assertEqual(report.main([str(self.baseline), str(output), "--output", str(page)]), expected)
            record = replay.read_record(output)
            html = page.read_text(encoding="utf-8")
            self.assertIn("Model run: " + record["status"], html)
            self.assertEqual("Both were exact" in html, not errors and not rejected)
            return record, html

    def test_complete_and_legacy(self):
        record, _ = self.simulate()
        self.assertEqual(record["status"], "COMPLETE")
        self.assertEqual(record["schema_version"], 2)
        self.assertEqual(record["summary"], self.model["summary"])
        self.assertIn("Both were exact", report.render(self.base, self.model))

    def test_wrong_abstention(self):
        index = next(i for i, row in enumerate(self.model["cases"]) if row["expected_decision"] == "abstain")
        record, html = self.simulate(rejected=[index])
        self.assertIn("1/2", html)
        self.assertEqual(record["summary"]["correct_abstentions"], 1)
        self.assertEqual(record["status"], "COMPLETE")

    def test_supported_rejection(self):
        _, html = self.simulate(rejected=[0])
        self.assertIn("Rejected: 1", html)

    def test_partial(self):
        record, html = self.simulate(errors=[0], expected=1)
        self.assertIn("Responses replayed: 9/10", html)
        self.assertEqual(record["status"], "PARTIAL")
        record["status"] = "COMPLETE"
        with self.assertRaises(ProposalError):
            replay.verify_record(record)

    def test_failed(self):
        record, html = self.simulate(errors=range(10), expected=2)
        self.assertEqual(record["status"], "FAILED")
        self.assertIn("Not scored", html)
        self.assertIn("Unavailable: 10", html)

    def test_raw_response_required(self):
        row = self.model["cases"][0]
        row["raw_model_output"] = row["measurement"] = None
        with self.assertRaises(ProposalError):
            replay.verify_record(self.model)

    def test_model_contract(self):
        for key, value in (("tag", "wrong"), ("digest", "0" * 64), ("think", 0), ("options", {})):
            changed = dict(self.model, model=dict(self.model["model"], **{key: value}))
            with self.subTest(key=key), self.assertRaises(ProposalError):
                replay.verify_record(changed)

    def test_type_strict_summary(self):
        for value in (False, 0.0, "0"):
            self.model["summary"]["scored_rows_only"]["false_positive_matches"] = value
            with self.subTest(value=value), self.assertRaises(ProposalError):
                report.render(self.base, self.model)

    def test_type_strict_result(self):
        self.model["cases"][0]["result"]["operational_approval"] = 0
        with self.assertRaises(ProposalError):
            replay.verify_record(self.model)

    def test_baseline_row_reconstruction(self):
        self.base["cases"][0]["result"]["decision"] = "REJECT_EVALUATION"
        with self.assertRaises(ProposalError):
            report.render(self.base, self.model)

    def test_record_schema(self):
        for changed in (dict(self.model, schema_version=True), dict(self.model, extra=True),
                        dict(self.model, schema_version=2), dict(self.model, limitations=42)):
            with self.assertRaises(ProposalError):
                replay.verify_record(changed)

    def test_invalid_measurement(self):
        self.model["cases"][0]["measurement"]["latency_ms"] = False
        with self.assertRaises(ProposalError):
            replay.verify_record(self.model)
