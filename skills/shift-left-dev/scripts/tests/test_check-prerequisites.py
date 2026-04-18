#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# ///
"""Unit tests for check-prerequisites.py"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).parent.parent / "check-prerequisites.py"


def _make_fake_gh(bin_dir: Path, issue_state: str | None) -> None:
    """Write a Python fake-gh script that returns a controlled issue state."""
    if issue_state is None:
        body = "import sys; sys.exit(1)"
    else:
        body = f"import sys; print('{issue_state}'); sys.exit(0)"
    gh = bin_dir / "gh"
    gh.write_text(f"#!/usr/bin/env python3\n{body}\n")
    gh.chmod(0o755)


def run(issue: int, project_root: str, bin_dir: Path | None = None, skills_root: str | None = None, check_plan_content: bool = False) -> tuple[int, dict]:
    env = dict(os.environ)
    if bin_dir:
        env["PATH"] = str(bin_dir) + ":" + env.get("PATH", "")
    cmd = [sys.executable, str(SCRIPT), "--issue", str(issue), "--project-root", project_root]
    if skills_root:
        cmd += ["--skills-root", skills_root]
    if check_plan_content:
        cmd += ["--check-plan-content"]
    result = subprocess.run(cmd, capture_output=True, text=True, env=env)
    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError:
        data = {}
    return result.returncode, data


def _scaffold(root: Path, issue: int, *, design: bool = True, plan: bool = True, plan_content: str = "## Test Cases\n- Case 1\n") -> None:
    if design:
        d = root / "planning" / "designs"
        d.mkdir(parents=True, exist_ok=True)
        (d / f"issue-{issue}-design.md").write_text("design")
    if plan:
        p = root / "planning" / "test-plans"
        p.mkdir(parents=True, exist_ok=True)
        (p / f"issue-{issue}-plan.md").write_text(plan_content)


def test_all_pass():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        bin_dir = root / "bin"; bin_dir.mkdir()
        _make_fake_gh(bin_dir, "OPEN")
        _scaffold(root, 42)
        code, data = run(42, str(root), bin_dir)
        assert code == 0, data
        assert data["status"] == "pass"


def test_issue_not_found():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        bin_dir = root / "bin"; bin_dir.mkdir()
        _make_fake_gh(bin_dir, None)
        _scaffold(root, 42)
        code, data = run(42, str(root), bin_dir)
        assert code == 1, data
        assert data["status"] == "fail"
        assert any(m["check"] == "issue" for m in data["missing"])


def test_issue_closed():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        bin_dir = root / "bin"; bin_dir.mkdir()
        _make_fake_gh(bin_dir, "CLOSED")
        _scaffold(root, 42)
        code, data = run(42, str(root), bin_dir)
        assert code == 1
        assert any(m["check"] == "issue" for m in data["missing"])


def test_design_missing():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        bin_dir = root / "bin"; bin_dir.mkdir()
        _make_fake_gh(bin_dir, "OPEN")
        _scaffold(root, 42, design=False)
        code, data = run(42, str(root), bin_dir)
        assert code == 1
        assert any(m["check"] == "design" for m in data["missing"])
        assert not any(m["check"] == "test_plan" for m in data["missing"])


def test_test_plan_missing():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        bin_dir = root / "bin"; bin_dir.mkdir()
        _make_fake_gh(bin_dir, "OPEN")
        _scaffold(root, 42, plan=False)
        code, data = run(42, str(root), bin_dir)
        assert code == 1
        assert any(m["check"] == "test_plan" for m in data["missing"])
        assert not any(m["check"] == "design" for m in data["missing"])


def test_both_files_missing():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        bin_dir = root / "bin"; bin_dir.mkdir()
        _make_fake_gh(bin_dir, "OPEN")
        _scaffold(root, 42, design=False, plan=False)
        code, data = run(42, str(root), bin_dir)
        assert code == 1
        checks = {m["check"] for m in data["missing"]}
        assert "design" in checks
        assert "test_plan" in checks


def test_all_three_missing():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        bin_dir = root / "bin"; bin_dir.mkdir()
        _make_fake_gh(bin_dir, None)
        _scaffold(root, 42, design=False, plan=False)
        code, data = run(42, str(root), bin_dir)
        assert code == 1
        checks = {m["check"] for m in data["missing"]}
        assert checks == {"issue", "design", "test_plan"}


def test_invalid_project_root():
    code, data = run(42, "/nonexistent/path/xyz999")
    assert code == 1


def test_agents_present_no_warnings():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        bin_dir = root / "bin"; bin_dir.mkdir()
        _make_fake_gh(bin_dir, "OPEN")
        _scaffold(root, 42)
        skills_root = root / "skills"
        for agent in ("agent-dev", "agent-shift-left", "agent-code-review-gauntlet"):
            (skills_root / agent).mkdir(parents=True)
            (skills_root / agent / "SKILL.md").write_text("# Agent")
        code, data = run(42, str(root), bin_dir, skills_root=str(skills_root))
        assert code == 0
        assert data["status"] == "pass"
        assert "warnings" not in data


def test_missing_agent_produces_warning():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        bin_dir = root / "bin"; bin_dir.mkdir()
        _make_fake_gh(bin_dir, "OPEN")
        _scaffold(root, 42)
        skills_root = root / "skills"
        # Only create two of the three agents
        for agent in ("agent-dev", "agent-shift-left"):
            (skills_root / agent).mkdir(parents=True)
            (skills_root / agent / "SKILL.md").write_text("# Agent")
        code, data = run(42, str(root), bin_dir, skills_root=str(skills_root))
        assert code == 0, data  # soft check: pass but with warning
        assert "warnings" in data
        assert any("agent-code-review-gauntlet" in w for w in data["warnings"])


def test_all_agents_missing_still_passes():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        bin_dir = root / "bin"; bin_dir.mkdir()
        _make_fake_gh(bin_dir, "OPEN")
        _scaffold(root, 42)
        empty_skills = root / "empty-skills"
        empty_skills.mkdir()
        code, data = run(42, str(root), bin_dir, skills_root=str(empty_skills))
        assert code == 0  # still a pass — agent check is soft
        assert len(data.get("warnings", [])) == 3


def test_check_plan_content_passes_with_test_cases():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        bin_dir = root / "bin"; bin_dir.mkdir()
        _make_fake_gh(bin_dir, "OPEN")
        _scaffold(root, 42, plan_content="## Test Cases\n- Case 1: verify login\n- Case 2: verify logout\n")
        code, data = run(42, str(root), bin_dir, check_plan_content=True)
        assert code == 0
        assert data["status"] == "pass"


def test_check_plan_content_fails_with_empty_section():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        bin_dir = root / "bin"; bin_dir.mkdir()
        _make_fake_gh(bin_dir, "OPEN")
        _scaffold(root, 42, plan_content="## Test Cases\n\n## Other Section\nstuff\n")
        code, data = run(42, str(root), bin_dir, check_plan_content=True)
        assert code == 1
        assert any(m["check"] == "test_plan_content" for m in data["missing"])


def test_check_plan_content_fails_with_no_section():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        bin_dir = root / "bin"; bin_dir.mkdir()
        _make_fake_gh(bin_dir, "OPEN")
        _scaffold(root, 42, plan_content="# Test Plan\n\nNo test cases section here.\n")
        code, data = run(42, str(root), bin_dir, check_plan_content=True)
        assert code == 1
        assert any(m["check"] == "test_plan_content" for m in data["missing"])


def test_check_plan_content_not_triggered_without_flag():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        bin_dir = root / "bin"; bin_dir.mkdir()
        _make_fake_gh(bin_dir, "OPEN")
        _scaffold(root, 42, plan_content="# Test Plan\n\nNo test cases section.\n")
        code, data = run(42, str(root), bin_dir, check_plan_content=False)
        assert code == 0  # no content check without flag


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
