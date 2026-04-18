#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# ///
"""Unit tests for pr-merge-verify.py"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).parent.parent / "pr-merge-verify.py"


def _make_fake_gh(bin_dir: Path, exit_code: int, stdout: str) -> None:
    script = f"import sys; print({stdout!r}); sys.exit({exit_code})"
    exe = bin_dir / "gh"
    exe.write_text(f"#!/usr/bin/env python3\n{script}\n")
    exe.chmod(0o755)


def run(pr: int, bin_dir: Path | None = None) -> tuple[int, dict]:
    env = os.environ.copy()
    if bin_dir:
        env["PATH"] = str(bin_dir) + ":" + env.get("PATH", "")
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--pr", str(pr)],
        capture_output=True, text=True, env=env,
    )
    try:
        return result.returncode, json.loads(result.stdout)
    except json.JSONDecodeError:
        return result.returncode, {}


def test_merged_pr():
    with tempfile.TemporaryDirectory() as tmp:
        bin_dir = Path(tmp) / "bin"
        bin_dir.mkdir()
        _make_fake_gh(bin_dir, 0, '{"state": "MERGED", "merged_at": "2026-04-18T12:00:00Z"}')
        code, data = run(42, bin_dir)
        assert code == 0
        assert data["status"] == "merged"
        assert data["merged_at"] == "2026-04-18"


def test_merged_at_truncated_to_date():
    with tempfile.TemporaryDirectory() as tmp:
        bin_dir = Path(tmp) / "bin"
        bin_dir.mkdir()
        _make_fake_gh(bin_dir, 0, '{"state": "MERGED", "merged_at": "2026-01-15T09:30:00Z"}')
        code, data = run(99, bin_dir)
        assert code == 0
        assert data["merged_at"] == "2026-01-15"


def test_open_pr_not_merged():
    with tempfile.TemporaryDirectory() as tmp:
        bin_dir = Path(tmp) / "bin"
        bin_dir.mkdir()
        _make_fake_gh(bin_dir, 0, '{"state": "OPEN", "merged_at": null}')
        code, data = run(42, bin_dir)
        assert code == 1
        assert data["status"] == "not_merged"
        assert data["state"] == "OPEN"


def test_closed_pr_not_merged():
    with tempfile.TemporaryDirectory() as tmp:
        bin_dir = Path(tmp) / "bin"
        bin_dir.mkdir()
        _make_fake_gh(bin_dir, 0, '{"state": "CLOSED", "merged_at": null}')
        code, data = run(42, bin_dir)
        assert code == 1
        assert data["status"] == "not_merged"
        assert data["state"] == "CLOSED"


def test_gh_cli_failure():
    with tempfile.TemporaryDirectory() as tmp:
        bin_dir = Path(tmp) / "bin"
        bin_dir.mkdir()
        _make_fake_gh(bin_dir, 1, "")
        code, data = run(42, bin_dir)
        assert code == 2
        assert "error" in data


def test_gh_unparseable_output():
    with tempfile.TemporaryDirectory() as tmp:
        bin_dir = Path(tmp) / "bin"
        bin_dir.mkdir()
        _make_fake_gh(bin_dir, 0, "not json at all")
        code, data = run(42, bin_dir)
        assert code == 2
        assert data.get("error") == "gh_failed"


def test_merged_at_null_produces_empty_string():
    with tempfile.TemporaryDirectory() as tmp:
        bin_dir = Path(tmp) / "bin"
        bin_dir.mkdir()
        _make_fake_gh(bin_dir, 0, '{"state": "MERGED", "merged_at": null}')
        code, data = run(42, bin_dir)
        assert code == 0
        assert data["status"] == "merged"
        assert data["merged_at"] == ""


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
        except Exception as e:
            print(f"  ✗ {name}: {type(e).__name__}: {e}")
            failed += 1
    print(f"\n{passed} passed, {failed} failed")
    sys.exit(1 if failed else 0)
