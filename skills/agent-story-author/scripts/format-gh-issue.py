#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# ///
"""
Format a structured GitHub Issue as a ready-to-run `gh issue create` command.

Accepts issue data as a JSON file or via stdin. Outputs a shell command
the user can copy-paste or pipe to bash.

Usage:
    python3 format-gh-issue.py --input issue.json
    python3 format-gh-issue.py --input issue.json --repo owner/repo
    echo '{"title": "...", ...}' | python3 format-gh-issue.py

Input JSON schema:
    {
      "title": "string (required)",
      "body": "string (optional)",
      "labels": ["label1", "label2"],
      "milestone": "string (optional)",
      "assignees": ["user1"],
      "projects": ["project-name"]
    }
"""

from __future__ import annotations

import argparse
import json
import shlex
import sys
from pathlib import Path


def build_command(issue: dict, repo: str | None = None) -> str:
    parts = ["gh", "issue", "create"]

    title = issue.get("title", "").strip()
    if not title:
        raise ValueError("'title' is required")
    parts += ["--title", title]

    body = issue.get("body", "").strip()
    if body:
        parts += ["--body", body]

    for label in issue.get("labels", []):
        parts += ["--label", label.strip()]

    milestone = issue.get("milestone", "").strip()
    if milestone:
        parts += ["--milestone", milestone]

    for assignee in issue.get("assignees", []):
        parts += ["--assignee", assignee.strip()]

    for project in issue.get("projects", []):
        parts += ["--project", project.strip()]

    if repo:
        parts += ["--repo", repo]

    return shlex.join(parts)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Format structured issue data as a gh issue create command",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--input", "-i",
        metavar="FILE",
        help="JSON file with issue data (default: read from stdin)",
    )
    parser.add_argument(
        "--repo", "-r",
        metavar="OWNER/REPO",
        help="Target repository (e.g. clay/my-game). Omit to use current repo.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the command without a newline (for piping)",
    )
    args = parser.parse_args()

    try:
        if args.input:
            raw = Path(args.input).read_text()
        else:
            if sys.stdin.isatty():
                print("Reading from stdin (paste JSON, then Ctrl-D)...", file=sys.stderr)
            raw = sys.stdin.read()

        issue = json.loads(raw)
    except FileNotFoundError:
        print(f"Error: file not found: {args.input}", file=sys.stderr)
        return 2
    except json.JSONDecodeError as e:
        print(f"Error: invalid JSON — {e}", file=sys.stderr)
        return 2

    try:
        command = build_command(issue, repo=args.repo)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    if args.dry_run:
        print(command, end="")
    else:
        print(command)

    return 0


if __name__ == "__main__":
    sys.exit(main())
