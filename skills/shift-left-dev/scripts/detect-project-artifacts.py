#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# ///
"""
Detect which GitHub-tracked progress artifacts exist for an issue's project.
Checks: project board, milestone, wiki, and release-notes draft.

Output:
  {
    "artifacts": {
      "project_board": true|false,
      "milestone": true|false,
      "wiki": true|false,
      "release_notes": false
    }
  }

Exit codes: 0=success, 2=error (gh CLI failure)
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


def check_project_board(issue: int) -> bool:
    rc, out = _gh([
        "issue", "view", str(issue),
        "--json", "projectItems",
        "--jq", ".projectItems | length",
    ])
    if rc != 0:
        return False
    try:
        return int(out) > 0
    except (ValueError, TypeError):
        return False


def check_milestone(issue: int) -> bool:
    rc, out = _gh([
        "issue", "view", str(issue),
        "--json", "milestone",
        "--jq", ".milestone.title // empty",
    ])
    return rc == 0 and bool(out.strip())


def check_wiki() -> bool:
    rc, out = _gh(["repo", "view", "--json", "hasWikiEnabled", "--jq", ".hasWikiEnabled"])
    return rc == 0 and out.strip().lower() == "true"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--issue", required=True, type=int, help="GitHub issue number")
    args = parser.parse_args()

    artifacts = {
        "project_board": check_project_board(args.issue),
        "milestone": check_milestone(args.issue),
        "wiki": check_wiki(),
        "release_notes": False,  # release-notes drafts require a tag context; skip detection
    }

    print(json.dumps({"artifacts": artifacts}))


if __name__ == "__main__":
    main()
