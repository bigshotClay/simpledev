#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# ///
"""Unit tests for diff-cover-check.py"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

SCRIPT = Path(__file__).parent.parent / "diff-cover-check.py"


def run(args: list[str], env: dict | None = None) -> tuple[int, dict | str]:
    result = subprocess.run(
        [sys.executable, str(SCRIPT)] + args,
        capture_output=True, text=True, env=env or os.environ.copy(),
    )
    try:
        return result.returncode, json.loads(result.stdout)
    except json.JSONDecodeError:
        return result.returncode, result.stdout.strip()


def _make_fake_diff_cover(bin_dir: Path, exit_code: int, stdout: str = "") -> None:
    script = f"import sys; print({stdout!r}); sys.exit({exit_code})"
    exe = bin_dir / "diff-cover"
    exe.write_text(f"#!/usr/bin/env python3\n{script}\n")
    exe.chmod(0o755)


def test_skipped_for_non_applicable_tool():
    code, data = run(["--tool", "jest", "--coverage-xml", "coverage.xml"])
    assert code == 0
    assert data == {"status": "skipped", "reason": "not_applicable"}


def test_skipped_for_go_tool():
    code, data = run(["--tool", "go", "--coverage-xml", "coverage.xml"])
    assert code == 0
    assert data == {"status": "skipped", "reason": "not_applicable"}


def test_pass_result(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    _make_fake_diff_cover(bin_dir, 0, stdout="Coverage: 85% of changed lines covered")
    env = {**os.environ, "PATH": str(bin_dir) + ":" + os.environ.get("PATH", "")}
    with tempfile.NamedTemporaryFile(suffix=".xml", dir=tmp_path) as f:
        code, data = run(["--tool", "pytest-cov", "--coverage-xml", f.name, "--compare-branch", "main"], env=env)
    assert code == 0
    assert data["status"] == "pass"
    assert data.get("coverage_pct") == 85.0


def test_fail_below_threshold(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    _make_fake_diff_cover(bin_dir, 1, stdout="Coverage: 60% of changed lines covered")
    env = {**os.environ, "PATH": str(bin_dir) + ":" + os.environ.get("PATH", "")}
    with tempfile.NamedTemporaryFile(suffix=".xml", dir=tmp_path) as f:
        code, data = run(["--tool", "pytest-cov", "--coverage-xml", f.name, "--compare-branch", "main"], env=env)
    assert code == 1
    assert data["status"] == "fail"
    assert data.get("coverage_pct") == 60.0


def test_error_on_unexpected_failure(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    _make_fake_diff_cover(bin_dir, 2, stdout="fatal: something went wrong")
    env = {**os.environ, "PATH": str(bin_dir) + ":" + os.environ.get("PATH", "")}
    with tempfile.NamedTemporaryFile(suffix=".xml", dir=tmp_path) as f:
        code, data = run(["--tool", "pytest-cov", "--coverage-xml", f.name, "--compare-branch", "main"], env=env)
    assert code == 2
    assert "error" in data


def test_jacoco_tool_is_applicable(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    _make_fake_diff_cover(bin_dir, 0, stdout="Coverage: 90% of changed lines covered")
    env = {**os.environ, "PATH": str(bin_dir) + ":" + os.environ.get("PATH", "")}
    with tempfile.NamedTemporaryFile(suffix=".xml", dir=tmp_path) as f:
        code, data = run(["--tool", "jacoco", "--coverage-xml", f.name, "--compare-branch", "main"], env=env)
    assert code == 0
    assert data["status"] == "pass"


if __name__ == "__main__":
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_")]
    passed = failed = 0
    for name, fn in tests:
        import inspect
        sig = inspect.signature(fn)
        try:
            if sig.parameters:
                import tempfile as _tmp
                with _tmp.TemporaryDirectory() as d:
                    fn(Path(d))
            else:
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
