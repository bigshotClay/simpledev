#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# ///
"""Unit tests for state.py"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).parent.parent / "state.py"


def run(cmd_args: list[str]) -> tuple[int, dict]:
    result = subprocess.run(
        [sys.executable, str(SCRIPT)] + cmd_args,
        capture_output=True, text=True,
    )
    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError:
        data = {}
    return result.returncode, data


# --- read subcommand ---

def test_read_missing_file():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "state.json"
        code, data = run(["read", "--state-file", str(path)])
        assert code == 0
        assert data == {"found": False}


def test_read_valid_file():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "state.json"
        state = {"issue": "7", "stage": 3, "loop_count": 1, "pr": "42",
                 "coverage_pct": 85.0, "updated_at": "2026-04-18"}
        path.write_text(json.dumps(state))
        code, data = run(["read", "--state-file", str(path)])
        assert code == 0
        assert data["found"] is True
        assert data["issue"] == "7"
        assert data["stage"] == 3
        assert data["coverage_pct"] == 85.0


def test_read_corrupt_file():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "state.json"
        path.write_text("{broken json")
        code, data = run(["read", "--state-file", str(path)])
        assert code == 2
        assert data["error"] == "corrupt"
        assert "detail" in data


# --- write subcommand ---

def test_write_fresh_state():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "planning" / ".state-7.json"
        code, data = run(["write", "--state-file", str(path),
                          "--issue", "7", "--stage", "2", "--loop-count", "1"])
        assert code == 0
        assert data["status"] == "ok"
        assert path.exists()
        written = json.loads(path.read_text())
        assert written["issue"] == "7"
        assert written["stage"] == 2
        assert written["loop_count"] == 1
        assert "updated_at" in written


def test_write_merges_existing_fields():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "state.json"
        # Write initial state
        run(["write", "--state-file", str(path),
             "--issue", "7", "--stage", "2", "--loop-count", "1",
             "--coverage-threshold", "80", "--base-branch", "develop"])
        # Update only stage and loop-count
        code, data = run(["write", "--state-file", str(path),
                          "--stage", "3", "--loop-count", "1"])
        assert code == 0
        written = json.loads(path.read_text())
        assert written["stage"] == 3
        assert written["issue"] == "7"           # preserved
        assert written["coverage_threshold"] == 80  # preserved
        assert written["base_branch"] == "develop"  # preserved


def test_write_null_pr():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "state.json"
        run(["write", "--state-file", str(path),
             "--issue", "7", "--stage", "2", "--loop-count", "1", "--pr", "42"])
        run(["write", "--state-file", str(path), "--pr", "null"])
        written = json.loads(path.read_text())
        assert written["pr"] is None


def test_write_missing_required_field():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "state.json"
        # Missing --issue
        code, data = run(["write", "--state-file", str(path),
                          "--stage", "2", "--loop-count", "1"])
        assert code == 2
        assert data["error"] == "missing_required_field"
        assert data["field"] == "issue"


def test_write_overwrites_corrupt_file():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "state.json"
        path.write_text("{corrupt")
        code, data = run(["write", "--state-file", str(path),
                          "--issue", "7", "--stage", "2", "--loop-count", "1"])
        assert code == 0
        written = json.loads(path.read_text())
        assert written["issue"] == "7"


def test_write_is_atomic_no_temp_file_left():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "state.json"
        run(["write", "--state-file", str(path),
             "--issue", "7", "--stage", "2", "--loop-count", "1"])
        tmp_files = list(Path(tmp).glob("*.tmp"))
        assert tmp_files == [], f"Temp files not cleaned up: {tmp_files}"


def test_write_coverage_pct():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "state.json"
        run(["write", "--state-file", str(path),
             "--issue", "7", "--stage", "3", "--loop-count", "1",
             "--coverage-pct", "87.5"])
        written = json.loads(path.read_text())
        assert written["coverage_pct"] == 87.5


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
