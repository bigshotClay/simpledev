#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# ///
"""Unit tests for format-adr.py"""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "format_adr",
    Path(__file__).parent.parent / "format-adr.py",
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
render_adr = _mod.render_adr

MINIMAL = {
    "title": "Use MVVM for game screens",
    "context": "Need a pattern for Android game UI.",
    "options": [{"name": "MVVM", "summary": "Standard Android pattern"}],
    "decision": "MVVM — aligns with Kotlin/Android ecosystem.",
    "consequences": "Enables testable ViewModels. Requires lifecycle awareness.",
}


class TestRenderAdr(unittest.TestCase):

    def test_title_in_output(self):
        out = render_adr(MINIMAL)
        self.assertIn("Use MVVM for game screens", out)

    def test_issue_number_in_heading(self):
        data = {**MINIMAL, "issue": "42"}
        out = render_adr(data)
        self.assertIn("Issue #42", out)

    def test_no_issue_number_omitted(self):
        out = render_adr(MINIMAL)
        self.assertNotIn("Issue #", out)

    def test_status_defaults_to_accepted(self):
        out = render_adr(MINIMAL)
        self.assertIn("accepted", out)

    def test_custom_status(self):
        data = {**MINIMAL, "status": "proposed"}
        out = render_adr(data)
        self.assertIn("proposed", out)

    def test_all_required_sections_present(self):
        out = render_adr(MINIMAL)
        for section in ["## Context", "## Options Considered", "## Decision", "## Consequences"]:
            self.assertIn(section, out)

    def test_assumptions_section_only_when_provided(self):
        out = render_adr(MINIMAL)
        self.assertNotIn("Load-Bearing Assumptions", out)
        data = {**MINIMAL, "assumptions": ["Network is always available"]}
        out = render_adr(data)
        self.assertIn("Load-Bearing Assumptions", out)
        self.assertIn("Network is always available", out)

    def test_missing_title_raises(self):
        data = {k: v for k, v in MINIMAL.items() if k != "title"}
        with self.assertRaises(ValueError):
            render_adr(data)

    def test_missing_context_raises(self):
        data = {k: v for k, v in MINIMAL.items() if k != "context"}
        with self.assertRaises(ValueError):
            render_adr(data)

    def test_option_fields_rendered(self):
        data = {**MINIMAL, "options": [{
            "name": "MVVM",
            "summary": "Standard pattern",
            "benefits": "Testable",
            "costs": "Boilerplate",
            "assumptions": "Lifecycle managed correctly",
        }]}
        out = render_adr(data)
        self.assertIn("Testable", out)
        self.assertIn("Boilerplate", out)


if __name__ == "__main__":
    unittest.main()
