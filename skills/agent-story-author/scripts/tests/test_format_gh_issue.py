#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# ///
"""Unit tests for format-gh-issue.py"""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "format_gh_issue",
    Path(__file__).parent.parent / "format-gh-issue.py",
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
build_command = _mod.build_command


class TestBuildCommand(unittest.TestCase):

    def test_title_only(self):
        cmd = build_command({"title": "Add health system"})
        self.assertIn("gh issue create", cmd)
        self.assertIn("Add health system", cmd)

    def test_labels_become_separate_flags(self):
        cmd = build_command({"title": "T", "labels": ["bug", "kotlin"]})
        self.assertIn("--label", cmd)
        self.assertIn("bug", cmd)
        self.assertIn("kotlin", cmd)

    def test_milestone_included(self):
        cmd = build_command({"title": "T", "milestone": "v0.1"})
        self.assertIn("--milestone", cmd)
        self.assertIn("v0.1", cmd)

    def test_repo_flag_included_when_provided(self):
        cmd = build_command({"title": "T"}, repo="clay/my-game")
        self.assertIn("--repo", cmd)
        self.assertIn("clay/my-game", cmd)

    def test_repo_omitted_when_not_provided(self):
        cmd = build_command({"title": "T"})
        self.assertNotIn("--repo", cmd)

    def test_empty_title_raises(self):
        with self.assertRaises(ValueError):
            build_command({"title": ""})

    def test_missing_title_raises(self):
        with self.assertRaises(ValueError):
            build_command({})

    def test_body_included(self):
        cmd = build_command({"title": "T", "body": "Some description"})
        self.assertIn("--body", cmd)
        self.assertIn("Some description", cmd)

    def test_empty_labels_list(self):
        cmd = build_command({"title": "T", "labels": []})
        self.assertNotIn("--label", cmd)


if __name__ == "__main__":
    unittest.main()
