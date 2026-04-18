#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# ///
"""
Validate prerequisites for the shift-left-dev workflow.
Checks: GitHub issue is open, architecture design exists, test plan exists,
and required subagents are discoverable (soft check — warns, does not fail).

Exit codes: 0=pass, 1=fail (missing artifacts), 2=error
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


def check_issue(issue_num: int) -> str | None:
    try:
        result = subprocess.run(
            ["gh", "issue", "view", str(issue_num), "--json", "state", "--jq", ".state"],
            capture_output=True, text=True, timeout=30,
        )
        if result.returncode != 0:
            return f"Issue #{issue_num} not found or inaccessible."
        state = result.stdout.strip()
        if state != "OPEN":
            return f"Issue #{issue_num} is {state.lower()}, expected OPEN."
    except subprocess.TimeoutExpired:
        return "gh CLI timed out checking issue state."
    except FileNotFoundError:
        return "gh CLI not found — install the GitHub CLI to proceed."
    return None


def check_file(path: Path, label: str) -> str | None:
    if not path.exists():
        return f"{label} not found at {path.relative_to(path.parents[3]) if len(path.parents) > 3 else path}"
    return None


def check_plan_content(path: Path) -> str | None:
    """Return an error message if the test plan exists but has no test cases under ## Test Cases."""
    if not path.exists():
        return None  # existence is checked separately
    text = path.read_text(encoding="utf-8", errors="replace")
    # Find the ## Test Cases section
    import re
    match = re.search(r"^##\s+Test Cases\s*$", text, re.MULTILINE | re.IGNORECASE)
    if not match:
        return "Test plan has no '## Test Cases' section."
    # Check for at least one non-empty line after the section header
    after = text[match.end():]
    next_section = re.search(r"^##\s", after, re.MULTILINE)
    section_body = after[:next_section.start()] if next_section else after
    if not section_body.strip():
        return "Test plan '## Test Cases' section is empty — run agent-shift-left to populate it."
    return None


_REQUIRED_AGENTS = [
    ("agent-dev", "Forge (agent-dev) — needed for Stage 2 implementation"),
    ("agent-shift-left", "Sentinel (agent-shift-left) — needed for coverage and review loops"),
    ("agent-code-review-gauntlet", "Gauntlet (agent-code-review-gauntlet) — needed for Stage 4 review"),
]


def check_agents(skills_root: Path) -> tuple[list[dict], list[str]]:
    """Return (missing_entries, warnings) for required agent SKILL.md discovery.

    Missing entries are hard-fail items; warnings are advisory only.
    All agents in _REQUIRED_AGENTS are treated as required.
    """
    missing = []
    for agent_name, label in _REQUIRED_AGENTS:
        skill_file = skills_root / agent_name / "SKILL.md"
        if not skill_file.exists():
            missing.append({
                "check": "required_agent",
                "name": agent_name,
                "message": f"{label} not found at {skill_file}. Install the agent before running shift-left-dev.",
            })
    return missing, []


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--issue", required=True, type=int, help="GitHub issue number")
    parser.add_argument("--project-root", required=True, help="Path to project root")
    parser.add_argument("--skills-root", help="Path to skills directory for subagent availability check (default: {project-root}/skills)")
    parser.add_argument("--check-plan-content", action="store_true", help="Also validate that test plan has a non-empty ## Test Cases section")
    args = parser.parse_args()

    root = Path(args.project_root).resolve()
    n = args.issue
    missing = []
    warnings = []

    err = check_issue(n)
    if err:
        missing.append({"check": "issue", "message": err})

    design_path = root / "planning" / "designs" / f"issue-{n}-design.md"
    err = check_file(design_path, "Architecture design")
    if err:
        missing.append({"check": "design", "message": err})

    plan_path = root / "planning" / "test-plans" / f"issue-{n}-plan.md"
    err = check_file(plan_path, "Test plan")
    if err:
        missing.append({"check": "test_plan", "message": err})

    skills_root = Path(args.skills_root).resolve() if args.skills_root else root / "skills"
    agent_missing, agent_warnings = check_agents(skills_root)
    missing.extend(agent_missing)
    warnings.extend(agent_warnings)

    if args.check_plan_content:
        err = check_plan_content(plan_path)
        if err:
            missing.append({"check": "test_plan_content", "message": err})

    if missing:
        print(json.dumps({"status": "fail", "missing": missing, "warnings": warnings}))
        sys.exit(1)

    result: dict = {"status": "pass"}
    if warnings:
        result["warnings"] = warnings
    print(json.dumps(result))


if __name__ == "__main__":
    main()
