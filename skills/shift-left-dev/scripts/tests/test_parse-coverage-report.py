#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# ///
"""Unit tests for parse-coverage-report.py"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).parent.parent / "parse-coverage-report.py"

# Load module directly to test parse() and helpers without subprocess overhead
spec = importlib.util.spec_from_file_location("parse_coverage_report", SCRIPT)
_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(_mod)
parse = _mod.parse
_parse_go_profile = _mod._parse_go_profile


def run_script(text: str, tool: str | None = None, profile_path: str | None = None) -> tuple[int, dict]:
    cmd = [sys.executable, str(SCRIPT)]
    if tool:
        cmd += ["--tool", tool]
    if profile_path:
        cmd += ["--coverage-profile", profile_path]
    result = subprocess.run(cmd, input=text, capture_output=True, text=True)
    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError:
        data = {}
    return result.returncode, data


# --- pytest-cov ---

_PYTEST_OUTPUT = """\
Name                Stmts   Miss  Cover   Missing
-------------------------------------------------
src/app.py             50      8    84%   10-15
src/utils.py           30      0   100%
src/empty.py            5      5     0%
-------------------------------------------------
TOTAL                  85     13    85%
"""


def test_pytest_cov_percentage():
    result = parse(_PYTEST_OUTPUT, tool_hint="pytest-cov")
    assert result is not None
    assert result["coverage_pct"] == 85.0
    assert result["tool_detected"] == "pytest-cov"


def test_pytest_cov_uncovered_files():
    result = parse(_PYTEST_OUTPUT)
    assert "src/app.py" in result["uncovered"]
    assert "src/empty.py" in result["uncovered"]
    assert "src/utils.py" not in result["uncovered"]


def test_pytest_cov_all_covered():
    output = "Name    Stmts  Miss  Cover\n---\nfoo.py    10     0   100%\n---\nTOTAL   10     0   100%\n"
    result = parse(output)
    assert result["coverage_pct"] == 100.0
    assert result["uncovered"] == []


# --- Jest / Vitest ---

_JEST_OUTPUT = """\
--------------------------|---------|----------|---------|---------|
File                      | % Stmts | % Branch | % Funcs | % Lines |
--------------------------|---------|----------|---------|---------|
All files                 |   72.34 |    85.43 |      90 |   88.24 |
 src/app.ts               |   65.00 |    80.00 |      90 |   85.00 |
 src/utils.ts             |  100.00 |   100.00 |     100 |  100.00 |
--------------------------|---------|----------|---------|---------|
"""


def test_jest_percentage():
    result = parse(_JEST_OUTPUT, tool_hint="jest")
    assert result is not None
    assert result["coverage_pct"] == 72.34
    assert result["tool_detected"] == "jest/vitest"


def test_jest_uncovered_files():
    result = parse(_JEST_OUTPUT)
    assert "src/app.ts" in result["uncovered"]
    assert "src/utils.ts" not in result["uncovered"]


# --- Go ---

_GO_SINGLE = "ok\tgithub.com/user/repo\t0.123s\tcoverage: 78.5% of statements"
_GO_MULTI = """\
ok  github.com/user/repo/pkg1  0.123s  coverage: 80.0% of statements
ok  github.com/user/repo/pkg2  0.456s  coverage: 60.0% of statements
"""

_GO_PROFILE = """\
mode: set
github.com/user/repo/pkg/handler.go:10.5,15.3 3 0
github.com/user/repo/pkg/handler.go:20.1,25.7 4 1
github.com/user/repo/pkg/util.go:5.1,10.3 2 0
github.com/user/repo/pkg/covered.go:1.1,5.5 2 1
"""


def test_go_single_package():
    result = parse(_GO_SINGLE, tool_hint="go")
    assert result is not None
    assert result["coverage_pct"] == 78.5
    assert result["tool_detected"] == "go-test"
    assert result["uncovered"] == []


def test_go_multi_package_average():
    result = parse(_GO_MULTI)
    assert result["coverage_pct"] == 70.0


def test_go_profile_uncovered():
    with tempfile.NamedTemporaryFile(mode="w", suffix=".out", delete=False) as f:
        f.write(_GO_PROFILE)
        profile_path = f.name
    result = parse(_GO_SINGLE, tool_hint="go", coverage_profile=profile_path)
    assert "github.com/user/repo/pkg/handler.go" in result["uncovered"]
    assert "github.com/user/repo/pkg/util.go" in result["uncovered"]
    assert "github.com/user/repo/pkg/covered.go" not in result["uncovered"]


def test_go_profile_parse_go_profile_helper():
    uncovered = _parse_go_profile(_GO_PROFILE)
    assert "github.com/user/repo/pkg/handler.go" in uncovered
    assert "github.com/user/repo/pkg/util.go" in uncovered
    assert "github.com/user/repo/pkg/covered.go" not in uncovered


def test_go_profile_missing_file():
    result = parse(_GO_SINGLE, tool_hint="go", coverage_profile="/nonexistent/coverage.out")
    assert result is not None
    assert result["uncovered"] == []


# --- Failure paths ---

def test_unrecognized_output():
    code, data = run_script("no coverage data here")
    assert code == 1
    assert "error" in data


def test_empty_input():
    code, data = run_script("")
    assert code == 1


# --- CLI integration ---

def test_cli_tool_hint():
    code, data = run_script(_PYTEST_OUTPUT, tool="pytest-cov")
    assert code == 0
    assert data["coverage_pct"] == 85.0


def test_cli_go_profile():
    with tempfile.NamedTemporaryFile(mode="w", suffix=".out", delete=False) as f:
        f.write(_GO_PROFILE)
        profile_path = f.name
    code, data = run_script(_GO_SINGLE, tool="go", profile_path=profile_path)
    assert code == 0
    assert len(data["uncovered"]) > 0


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
