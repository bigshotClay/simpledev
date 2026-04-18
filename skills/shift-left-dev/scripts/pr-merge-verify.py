#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# ///
"""
Post-merge PR state verification for Stage 5.

Confirms the PR is merged (or catches the already-merged case from a teammate).
Replaces inline gh pr view + state-check logic with a single deterministic call.

Output:
  {"status": "merged",    "merged_at": "YYYY-MM-DD"}  — PR is confirmed merged
  {"status": "not_merged", "state": "<S>"}             — PR exists but is not merged
  {"error": "gh_failed",  "detail": "..."}             — gh CLI failed or timed out

Exit codes: 0=merged, 1=not_merged, 2=error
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
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--pr", required=True, type=int, help="PR number to verify")
    args = parser.parse_args()

    rc, out = _gh([
        "pr", "view", str(args.pr),
        "--json", "state,mergedAt",
        "--jq", "{state: .state, merged_at: .mergedAt}",
    ])

    if rc != 0 or not out:
        print(json.dumps({"error": "gh_failed", "detail": f"gh pr view exited {rc}."}))
        sys.exit(2)

    try:
        data = json.loads(out)
    except json.JSONDecodeError:
        print(json.dumps({"error": "gh_failed", "detail": f"Unparseable gh output: {out!r}"}))
        sys.exit(2)

    state = data.get("state", "UNKNOWN")
    merged_at = data.get("merged_at") or ""

    if state == "MERGED":
        # Normalize ISO timestamp to YYYY-MM-DD
        date_part = merged_at[:10] if merged_at else ""
        print(json.dumps({"status": "merged", "merged_at": date_part}))
    else:
        print(json.dumps({"status": "not_merged", "state": state}))
        sys.exit(1)


if __name__ == "__main__":
    main()
