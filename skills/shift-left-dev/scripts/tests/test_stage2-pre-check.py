#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# ///
"""Unit tests for stage2-pre-check.py"""

from __future__ import annotations

import importlib.util
import io
import json
import sys
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).parent.parent / "stage2-pre-check.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("stage2_pre_check", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _run_main(mod, issue: int, fake_gh_fn) -> tuple[int, dict]:
    """Patch _gh and sys.argv, call main(), return (exit_code, parsed_output)."""
    mod._gh = fake_gh_fn
    buf = io.StringIO()
    exit_code = 0
    with patch.object(sys, "argv", ["stage2-pre-check.py", "--issue", str(issue)]):
        try:
            with redirect_stdout(buf):
                mod.main()
        except SystemExit as e:
            exit_code = e.code or 0
    try:
        data = json.loads(buf.getvalue())
    except json.JSONDecodeError:
        data = {"_raw": buf.getvalue()}
    return exit_code, data


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

def test_pr_found_open():
    mod = _load_module()
    code, data = _run_main(mod, 1, lambda args: (0, json.dumps({"number": 42, "state": "OPEN"})))
    assert data == {"pr_found": True, "pr": 42, "state": "OPEN"}, data
    assert code == 0


def test_pr_found_merged():
    mod = _load_module()
    code, data = _run_main(mod, 1, lambda args: (0, json.dumps({"number": 42, "state": "MERGED"})))
    assert data == {"pr_found": True, "pr": 42, "state": "MERGED"}, data
    assert code == 1


def test_no_pr_found_null():
    mod = _load_module()
    code, data = _run_main(mod, 1, lambda args: (0, "null"))
    assert data == {"pr_found": False}, data
    assert code == 0


def test_no_pr_found_empty():
    mod = _load_module()
    code, data = _run_main(mod, 1, lambda args: (0, ""))
    assert data == {"pr_found": False}, data
    assert code == 0


def test_gh_cli_failure():
    mod = _load_module()
    code, data = _run_main(mod, 1, lambda args: (1, ""))
    assert data.get("error") == "gh_failed", data
    assert code == 2


def test_unparseable_output():
    mod = _load_module()
    code, data = _run_main(mod, 1, lambda args: (0, "not-json-at-all"))
    assert data.get("error") == "gh_failed", data
    assert code == 2


def test_issue_number_used_in_head_filter():
    """The gh call should filter by feature/issue-{n}-* for the given issue."""
    mod = _load_module()
    captured_args = {}

    def fake_gh(args):
        captured_args["head"] = args[args.index("--head") + 1] if "--head" in args else None
        return 0, "null"

    _run_main(mod, 99, fake_gh)
    assert captured_args.get("head") == "feature/issue-99-*", captured_args


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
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
