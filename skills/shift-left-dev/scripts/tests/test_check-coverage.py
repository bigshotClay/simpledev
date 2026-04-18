#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# ///
"""Unit tests for check-coverage.py"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).parent.parent / "check-coverage.py"


def run(project_root: str) -> tuple[int, dict]:
    result = subprocess.run(
        [sys.executable, str(SCRIPT), project_root],
        capture_output=True,
        text=True,
    )
    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError:
        data = {}
    return result.returncode, data


def test_python_pyproject():
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "pyproject.toml").write_text("[tool.poetry]\nname = 'test'")
        code, data = run(tmp)
        assert code == 0, data
        assert data["language"] == "python"
        assert data["tool"] == "pytest-cov"


def test_python_requirements():
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "requirements.txt").write_text("requests\n")
        code, data = run(tmp)
        assert code == 0, data
        assert data["language"] == "python"


def test_go_module():
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "go.mod").write_text("module example.com/foo\n\ngo 1.21\n")
        code, data = run(tmp)
        assert code == 0, data
        assert data["language"] == "go"
        assert data["tool"] == "go test"


def test_kotlin_gradle_kts():
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "build.gradle.kts").write_text("")
        code, data = run(tmp)
        assert code == 0, data
        assert data["language"] == "kotlin"
        assert data["tool"] == "jacoco"


def test_java_gradle():
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "build.gradle").write_text("")
        code, data = run(tmp)
        assert code == 0, data
        assert data["tool"] == "jacoco"


def test_ruby_gemfile():
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "Gemfile").write_text("source 'https://rubygems.org'\n")
        code, data = run(tmp)
        assert code == 0, data
        assert data["language"] == "ruby"
        assert data["tool"] == "simplecov"


def test_node_jest():
    with tempfile.TemporaryDirectory() as tmp:
        pkg = {"devDependencies": {"jest": "^29.0.0"}}
        Path(tmp, "package.json").write_text(json.dumps(pkg))
        code, data = run(tmp)
        assert code == 0, data
        assert data["tool"] == "jest"
        assert data["language"] == "javascript"


def test_typescript_jest():
    with tempfile.TemporaryDirectory() as tmp:
        pkg = {"devDependencies": {"jest": "^29.0.0"}}
        Path(tmp, "package.json").write_text(json.dumps(pkg))
        Path(tmp, "tsconfig.json").write_text("{}")
        code, data = run(tmp)
        assert code == 0, data
        assert data["language"] == "typescript"
        assert data["tool"] == "jest"


def test_node_vitest():
    with tempfile.TemporaryDirectory() as tmp:
        pkg = {"devDependencies": {"vitest": "^1.0.0"}}
        Path(tmp, "package.json").write_text(json.dumps(pkg))
        code, data = run(tmp)
        assert code == 0, data
        assert data["tool"] == "vitest"


def test_unknown_project():
    with tempfile.TemporaryDirectory() as tmp:
        code, data = run(tmp)
        assert code == 1
        assert "error" in data
        assert "checked" in data


def test_invalid_path():
    code, data = run("/nonexistent/path/xyz123abc")
    assert code == 2
    assert "error" in data


if __name__ == "__main__":
    tests = [(name, fn) for name, fn in sorted(globals().items()) if name.startswith("test_")]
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
