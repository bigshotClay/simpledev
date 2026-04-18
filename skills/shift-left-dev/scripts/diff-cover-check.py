#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["diff-cover"]
# ///
"""
Diff-cover availability check, execution, and pass/fail routing for Stage 3.

Verifies diff-cover is installed (installing it if not), runs it against the
coverage XML, and returns a structured routing verdict.

Output:
  {"status": "pass"}                                    — changed lines meet threshold
  {"status": "fail", "coverage_pct": N.N}              — changed lines below threshold
  {"status": "skipped", "reason": "not_applicable"}    — tool is not pytest-cov or jacoco
  {"error": "install_failed", "detail": "..."}         — pip install failed
  {"error": "run_failed", "exit_code": N, "stderr_excerpt": "..."} — diff-cover failed unexpectedly

Exit codes: 0=pass or skipped, 1=fail (below threshold), 2=error
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys


def _run(cmd: list[str], **kwargs) -> tuple[int, str, str]:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120, **kwargs)
        return r.returncode, r.stdout.strip(), r.stderr.strip()
    except subprocess.TimeoutExpired:
        return 2, "", "Command timed out after 120s"
    except FileNotFoundError:
        return 2, "", f"Command not found: {cmd[0]}"


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--coverage-xml", default="coverage.xml", help="Path to Cobertura XML file")
    parser.add_argument("--compare-branch", default="main", help="Base branch for diff comparison")
    parser.add_argument("--fail-under", type=float, default=70.0, help="Coverage threshold (default 70)")
    parser.add_argument("--tool", default="", help="Coverage tool name (pass to skip for non-applicable tools)")
    args = parser.parse_args()

    # Only applicable for pytest-cov and jacoco (Cobertura XML producers)
    if args.tool and args.tool.lower() not in ("pytest-cov", "jacoco", ""):
        print(json.dumps({"status": "skipped", "reason": "not_applicable"}))
        return

    # Verify diff-cover is installed; install if missing
    rc, _, _ = _run(["diff-cover", "--version"])
    if rc != 0:
        rc2, _, stderr = _run([sys.executable, "-m", "pip", "install", "diff-cover", "-q"])
        if rc2 != 0:
            print(json.dumps({"error": "install_failed", "detail": stderr[:500]}))
            sys.exit(2)

    # Run diff-cover
    rc, stdout, stderr = _run([
        "diff-cover", args.coverage_xml,
        f"--compare-branch={args.compare_branch}",
        f"--fail-under={args.fail_under}",
    ])

    # Parse coverage percentage from output
    coverage_pct: float | None = None
    match = re.search(r"(\d+(?:\.\d+)?)\s*%\s*(?:of changed lines|covered)", stdout, re.IGNORECASE)
    if match:
        coverage_pct = float(match.group(1))

    if rc == 0:
        result: dict = {"status": "pass"}
        if coverage_pct is not None:
            result["coverage_pct"] = coverage_pct
        print(json.dumps(result))
    elif rc == 1:
        # Below threshold
        result = {"status": "fail"}
        if coverage_pct is not None:
            result["coverage_pct"] = coverage_pct
        print(json.dumps(result))
        sys.exit(1)
    else:
        print(json.dumps({"error": "run_failed", "exit_code": rc, "stderr_excerpt": stderr[:500]}))
        sys.exit(2)


if __name__ == "__main__":
    main()
