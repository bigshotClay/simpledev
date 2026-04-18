#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# ///
"""Unit tests for merge-findings.py"""

from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "merge_findings",
    Path(__file__).parent.parent / "merge-findings.py",
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)

deduplicate = _mod.deduplicate
sort_findings = _mod.sort_findings
render_report = _mod.render_report
dedup_key = _mod.dedup_key


def finding(id="F-01", title="Test finding", severity="medium",
            category="auth", location="app.py:10", reviewer="infiltrator", **kwargs):
    return {"id": id, "title": title, "severity": severity,
            "category": category, "location": location, "reviewer": reviewer, **kwargs}


class TestDeduplication(unittest.TestCase):

    def test_unique_findings_all_kept(self):
        f1 = finding("F-01", "Auth gap", location="a.py:1", category="auth")
        f2 = finding("F-02", "Null pointer", location="b.py:5", category="null")
        result = deduplicate([f1, f2])
        self.assertEqual(len(result), 2)

    def test_duplicate_keeps_higher_severity(self):
        low = finding("F-01", "Same issue", severity="low", location="a.py:1", category="auth")
        high = finding("F-02", "Same issue", severity="high", location="a.py:1", category="auth")
        result = deduplicate([low, high])
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["severity"], "high")

    def test_duplicate_lower_does_not_replace_higher(self):
        high = finding("F-01", "Same issue", severity="high", location="a.py:1", category="auth")
        low = finding("F-02", "Same issue", severity="low", location="a.py:1", category="auth")
        result = deduplicate([high, low])
        self.assertEqual(result[0]["severity"], "high")

    def test_empty_input(self):
        self.assertEqual(deduplicate([]), [])


class TestSorting(unittest.TestCase):

    def test_higher_severity_first(self):
        findings = [
            finding(severity="low"),
            finding(severity="critical"),
            finding(severity="medium"),
        ]
        sorted_ = sort_findings(findings)
        self.assertEqual(sorted_[0]["severity"], "critical")
        self.assertEqual(sorted_[-1]["severity"], "low")


class TestRenderReport(unittest.TestCase):

    def test_verdict_approve_when_no_medium_plus(self):
        report = render_report([finding(severity="low"), finding(severity="info")], "42", "2026-04-17")
        self.assertIn("APPROVE", report)

    def test_verdict_request_changes_when_medium_present(self):
        report = render_report([finding(severity="medium")], "42", "2026-04-17")
        self.assertIn("REQUEST CHANGES", report)

    def test_issue_number_in_heading(self):
        report = render_report([], "99", "2026-04-17")
        self.assertIn("Issue #99", report)

    def test_empty_findings_shows_no_findings_message(self):
        report = render_report([], "1", "2026-04-17")
        self.assertIn("No findings", report)

    def test_finding_title_in_report(self):
        report = render_report([finding(title="SQL injection risk")], "1", "2026-04-17")
        self.assertIn("SQL injection risk", report)


if __name__ == "__main__":
    unittest.main()
