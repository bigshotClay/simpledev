#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# ///
"""
Check whether a GitHub issue was auto-closed after a PR merge.
Inspects issue state and PR body for GitHub closing keywords (closes, fixes, resolves).

Output: {"action": "none", "issue_closed": true}
     or {"action": "close", "issue_closed": false, "pr_has_closes_keyword": bool}
Exit codes: 0=issue closed (no action needed), 1=issue still open (close needed), 2=error
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys

# Matches: close/closes/closed, fix/fixes/fixed, resolve/resolves/resolved
_CLOSING_KW = re.compile(
    r'\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s+#(\d+)\b',
    re.IGNORECASE,
)


def gh_json(gh_args: list[str]) -> dict | None:
    try:
        result = subprocess.run(
            ["gh"] + gh_args,
            capture_output=True, text=True, timeout=30,
        )
        if result.returncode != 0:
            return None
        return json.loads(result.stdout)
    except (subprocess.TimeoutExpired, json.JSONDecodeError, FileNotFoundError):
        return None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--issue", required=True, type=int, help="GitHub issue number")
    parser.add_argument("--pr", required=True, type=int, help="GitHub PR number")
    args = parser.parse_args()

    issue_data = gh_json(["issue", "view", str(args.issue), "--json", "state"])
    if issue_data is None:
        print(json.dumps({"error": f"Could not fetch issue #{args.issue} — check gh auth and repo access."}))
        sys.exit(2)

    if issue_data.get("state") == "CLOSED":
        print(json.dumps({"action": "none", "issue_closed": True}))
        sys.exit(0)

    pr_data = gh_json(["pr", "view", str(args.pr), "--json", "body"])
    pr_body = (pr_data or {}).get("body", "")
    has_closes = any(
        int(m.group(1)) == args.issue
        for m in _CLOSING_KW.finditer(pr_body)
    )

    print(json.dumps({
        "action": "close",
        "issue_closed": False,
        "pr_has_closes_keyword": has_closes,
    }))
    sys.exit(1)


if __name__ == "__main__":
    main()
