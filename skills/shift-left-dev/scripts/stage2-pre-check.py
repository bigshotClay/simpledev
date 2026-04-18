#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# ///
"""
Stage 2 pre-check: find an open PR for the issue branch and verify its state.

Run before invoking Forge on every Stage 2 entry (fresh or re-entry).
Replaces the LLM gh pr list + gh pr view sequence with a single deterministic call.

Output:
  {"pr_found": false}                           — no PR; proceed with fresh Forge invocation
  {"pr_found": true, "pr": N, "state": "OPEN"} — existing open PR; use re-entry path
  {"pr_found": true, "pr": N, "state": "<S>"}  — PR found but not OPEN; conductor must halt
  {"error": "gh_failed",  "detail": "..."}      — gh CLI failed or timed out

Exit codes: 0=success, 1=PR found but not OPEN (unexpected state), 2=error (gh failure)
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys


def _gh(gh_args: list[str]) -> tuple[int, str]:
    try:
        result = subprocess.run(
            ["gh"] + gh_args,
            capture_output=True, text=True, timeout=30,
        )
        return result.returncode, result.stdout.strip()
    except subprocess.TimeoutExpired:
        return 2, ""
    except FileNotFoundError:
        return 2, ""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--issue", required=True, type=int, help="GitHub issue number")
    args = parser.parse_args()

    n = args.issue

    rc, out = _gh([
        "pr", "list",
        "--head", f"feature/issue-{n}-*",
        "--json", "number,state",
        "--jq", ".[0]",
    ])

    if rc != 0:
        print(json.dumps({"error": "gh_failed", "detail": f"gh pr list exited {rc}."}))
        sys.exit(2)

    if not out or out == "null":
        print(json.dumps({"pr_found": False}))
        return

    try:
        pr_data = json.loads(out)
    except json.JSONDecodeError:
        print(json.dumps({"error": "gh_failed", "detail": f"Unparseable gh output: {out!r}"}))
        sys.exit(2)

    pr_num = pr_data.get("number")
    pr_state = pr_data.get("state", "UNKNOWN")

    result = {"pr_found": True, "pr": pr_num, "state": pr_state}
    print(json.dumps(result))

    if pr_state != "OPEN":
        sys.exit(1)


if __name__ == "__main__":
    main()
