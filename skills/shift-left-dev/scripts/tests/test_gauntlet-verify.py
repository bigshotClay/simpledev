#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# ///
"""Unit tests for gauntlet-verify.py"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).parent.parent / "gauntlet-verify.py"


def run(issue: int, project_root: str) -> tuple[int, dict]:
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--issue", str(issue), "--project-root", project_root],
        capture_output=True, text=True,
    )
    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError:
        data = {}
    return result.returncode, data


def _setup_root(tmp: str) -> Path:
    root = Path(tmp).resolve()
    (root / "planning" / "reviews").mkdir(parents=True)
    (root / "planning" / "shadows").mkdir(parents=True)
    return root


# --- no_report cases ---

def test_no_reviews_directory():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "planning").mkdir()
        code, data = run(1, tmp)
        assert code == 1
        assert data["status"] == "no_report"
        assert data["reason"] == "no_directory"


def test_no_matching_files_empty_dir():
    with tempfile.TemporaryDirectory() as tmp:
        root = _setup_root(tmp)
        code, data = run(1, tmp)
        assert code == 1
        assert data["status"] == "no_report"
        assert data["reason"] == "no_matching_files"
        assert data["files_in_dir"] == 0


def test_no_matching_files_other_issues_present():
    with tempfile.TemporaryDirectory() as tmp:
        root = _setup_root(tmp)
        # Report for issue 2, but we query issue 1
        (root / "planning" / "reviews" / "issue-2-2026-01-01.md").write_text("review")
        code, data = run(1, tmp)
        assert code == 1
        assert data["status"] == "no_report"
        assert data["reason"] == "no_matching_files"
        assert data["files_in_dir"] == 1


# --- pass case ---

def test_pass_no_shadow():
    with tempfile.TemporaryDirectory() as tmp:
        root = _setup_root(tmp)
        report = root / "planning" / "reviews" / "issue-1-2026-01-01.md"
        report.write_text("review content")
        code, data = run(1, tmp)
        assert code == 0
        assert data["status"] == "pass"
        assert data["review_report"] == str(report)


# --- shadow case ---

def test_shadow_present():
    with tempfile.TemporaryDirectory() as tmp:
        root = _setup_root(tmp)
        report = root / "planning" / "reviews" / "issue-1-2026-01-01.md"
        report.write_text("review content")
        shadow = root / "planning" / "shadows" / "issue-1-2026-01-01.md"
        shadow.write_text("shadow patch")
        code, data = run(1, tmp)
        assert code == 0
        assert data["status"] == "shadow"
        assert data["review_report"] == str(report)
        assert data["shadow_file"] == str(shadow)


def test_latest_report_selected():
    """When multiple reports exist, the most recent (sorted last) is returned."""
    with tempfile.TemporaryDirectory() as tmp:
        root = _setup_root(tmp)
        old = root / "planning" / "reviews" / "issue-1-2026-01-01.md"
        old.write_text("old")
        new = root / "planning" / "reviews" / "issue-1-2026-06-15.md"
        new.write_text("new")
        code, data = run(1, tmp)
        assert code == 0
        assert data["review_report"] == str(new)


def test_invalid_project_root():
    code, data = run(1, "/nonexistent/path")
    assert code == 2
    assert "error" in data


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    passed = failed = 0
    for t in tests:
        try:
            t()
            print(f"  PASS  {t.__name__}")
            passed += 1
        except Exception as e:
            print(f"  FAIL  {t.__name__}: {e}")
            failed += 1
    print(f"\n{passed} passed, {failed} failed")
    sys.exit(0 if failed == 0 else 1)
