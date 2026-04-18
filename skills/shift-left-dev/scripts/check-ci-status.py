#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# ///
"""
Check post-merge CI status on a branch.

Runs `gh run list` on the specified branch and evaluates the most recent run.

Output:
  {"action": "none"}                                — CI passed or no runs found
  {"action": "warn", "conclusion": "<conclusion>"}  — CI completed with non-success conclusion

Exit codes: 0=success, 2=error (gh CLI failure)
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base-branch", required=True, help="Branch to check (typically the base/main branch)")
    args = parser.parse_args()

    try:
        result = subprocess.run(
            [
                "gh", "run", "list",
                "--branch", args.base_branch,
                "--limit", "1",
                "--json", "status,conclusion",
                "--jq", ".[0]",
            ],
            capture_output=True, text=True, timeout=30,
        )
    except subprocess.TimeoutExpired:
        print(json.dumps({"error": "gh CLI timed out"}), file=sys.stderr)
        sys.exit(2)
    except FileNotFoundError:
        print(json.dumps({"error": "gh CLI not found"}), file=sys.stderr)
        sys.exit(2)

    if result.returncode != 0:
        print(json.dumps({"error": f"gh run list exited {result.returncode}"}), file=sys.stderr)
        sys.exit(2)

    out = result.stdout.strip()
    if not out or out == "null":
        print(json.dumps({"action": "none"}))
        return

    try:
        run = json.loads(out)
    except json.JSONDecodeError:
        print(json.dumps({"error": f"Unparseable gh output: {out!r}"}), file=sys.stderr)
        sys.exit(2)

    status = run.get("status", "")
    conclusion = run.get("conclusion", "")

    if status == "completed" and conclusion not in ("success", "skipped", ""):
        print(json.dumps({"action": "warn", "conclusion": conclusion}))
    else:
        print(json.dumps({"action": "none"}))


if __name__ == "__main__":
    main()
