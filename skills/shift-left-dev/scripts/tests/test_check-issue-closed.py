#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# ///
"""Unit tests for check-issue-closed.py"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).parent.parent / "check-issue-closed.py"

# Load module to access _CLOSING_KW regex directly
spec = importlib.util.spec_from_file_location("check_issue_closed", SCRIPT)
_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(_mod)
_CLOSING_KW = _mod._CLOSING_KW


# --- Regex unit tests (no subprocess) ---

def _matches(body: str, issue: int) -> bool:
    return any(int(m.group(1)) == issue for m in _CLOSING_KW.finditer(body))


def test_closes_keyword():
    assert _matches("This PR closes #42", 42)


def test_closes_keyword_capitalized():
    assert _matches("Closes #42", 42)


def test_closes_keyword_uppercase():
    assert _matches("CLOSES #42", 42)


def test_fixes_keyword():
    assert _matches("Fixes #42", 42)


def test_fixed_past_tense():
    assert _matches("Fixed #42", 42)


def test_fix_keyword():
    assert _matches("This fix #42", 42)


def test_resolves_keyword():
    assert _matches("Resolves #42", 42)


def test_resolved_past_tense():
    assert _matches("Resolved #42", 42)


def test_resolve_keyword():
    assert _matches("This resolve #42", 42)


def test_wrong_issue_number():
    assert not _matches("Closes #99", 42)


def test_no_closing_keyword():
    assert not _matches("See discussion in #42 for context", 42)


def test_reference_without_keyword():
    assert not _matches("Related to #42", 42)


def test_multiline_body():
    body = "## Changes\n\nImplements the feature.\n\nCloses #42\n"
    assert _matches(body, 42)


# --- Integration tests with fake gh ---

def _make_fake_gh(bin_dir: Path, issue_state: str, pr_body: str = "") -> None:
    escaped_body = pr_body.replace("'", "\\'").replace('"', '\\"')
    script = f"""\
#!/usr/bin/env python3
import sys, json

args = sys.argv[1:]
if "issue" in args and "view" in args:
    print(json.dumps({{"state": "{issue_state}"}}))
    sys.exit(0)
elif "pr" in args and "view" in args:
    print(json.dumps({{"body": "{escaped_body}"}}))
    sys.exit(0)
sys.exit(1)
"""
    gh = bin_dir / "gh"
    gh.write_text(script)
    gh.chmod(0o755)


def run_script(issue: int, pr: int, bin_dir: Path) -> tuple[int, dict]:
    env = dict(os.environ)
    env["PATH"] = str(bin_dir) + ":" + env.get("PATH", "")
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--issue", str(issue), "--pr", str(pr)],
        capture_output=True, text=True, env=env,
    )
    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError:
        data = {}
    return result.returncode, data


def test_issue_already_closed():
    with tempfile.TemporaryDirectory() as tmp:
        bin_dir = Path(tmp) / "bin"; bin_dir.mkdir()
        _make_fake_gh(bin_dir, "CLOSED")
        code, data = run_script(42, 100, bin_dir)
        assert code == 0
        assert data["action"] == "none"
        assert data["issue_closed"] is True


def test_issue_open_with_closes_keyword():
    with tempfile.TemporaryDirectory() as tmp:
        bin_dir = Path(tmp) / "bin"; bin_dir.mkdir()
        _make_fake_gh(bin_dir, "OPEN", pr_body="Closes #42")
        code, data = run_script(42, 100, bin_dir)
        assert code == 1
        assert data["action"] == "close"
        assert data["pr_has_closes_keyword"] is True


def test_issue_open_with_fixes_keyword():
    with tempfile.TemporaryDirectory() as tmp:
        bin_dir = Path(tmp) / "bin"; bin_dir.mkdir()
        _make_fake_gh(bin_dir, "OPEN", pr_body="Fixes #42")
        code, data = run_script(42, 100, bin_dir)
        assert data["pr_has_closes_keyword"] is True


def test_issue_open_with_resolves_keyword():
    with tempfile.TemporaryDirectory() as tmp:
        bin_dir = Path(tmp) / "bin"; bin_dir.mkdir()
        _make_fake_gh(bin_dir, "OPEN", pr_body="Resolves #42")
        code, data = run_script(42, 100, bin_dir)
        assert data["pr_has_closes_keyword"] is True


def test_issue_open_no_keyword():
    with tempfile.TemporaryDirectory() as tmp:
        bin_dir = Path(tmp) / "bin"; bin_dir.mkdir()
        _make_fake_gh(bin_dir, "OPEN", pr_body="Implement feature X")
        code, data = run_script(42, 100, bin_dir)
        assert code == 1
        assert data["action"] == "close"
        assert data["pr_has_closes_keyword"] is False


def test_issue_open_wrong_number():
    with tempfile.TemporaryDirectory() as tmp:
        bin_dir = Path(tmp) / "bin"; bin_dir.mkdir()
        _make_fake_gh(bin_dir, "OPEN", pr_body="Closes #99")
        code, data = run_script(42, 100, bin_dir)
        assert data["pr_has_closes_keyword"] is False


if __name__ == "__main__":
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_")]
    passed = failed = 0
    for name, fn in tests:
        try:
            fn()
            print(f"  ✓ {name}")
            passed += 1
        except AssertionError as e:
            print(f"  ✗ {name}: {e}")
            failed += 1
    print(f"\n{passed} passed, {failed} failed")
    sys.exit(1 if failed else 0)
