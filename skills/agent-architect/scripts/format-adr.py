#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# ///
"""
Format a structured architectural decision as an ADR markdown document.

Accepts decision data as JSON (file or stdin). Outputs formatted ADR markdown.

Usage:
    python3 format-adr.py --input decision.json
    python3 format-adr.py --input decision.json --output planning/designs/issue-42-design.md
    echo '{...}' | python3 format-adr.py

Input JSON schema:
    {
      "issue":       "42",               (optional — GitHub Issue number)
      "title":       "string",           (required — short decision title)
      "date":        "YYYY-MM-DD",       (optional — defaults to today)
      "status":      "accepted",         (optional — accepted|proposed|deprecated|superseded)
      "context":     "string",           (required — situation that forced this decision)
      "options":     [                   (required — at least 2)
        {
          "name":       "string",
          "summary":    "string",
          "costs":      "string",
          "benefits":   "string",
          "assumptions":"string"
        }
      ],
      "decision":    "string",           (required — what was chosen and core reason)
      "consequences":"string",           (required — what this enables/forecloses)
      "assumptions": ["string"]          (optional — load-bearing assumptions)
    }
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path


def render_adr(data: dict) -> str:
    title = data.get("title", "").strip()
    if not title:
        raise ValueError("'title' is required")

    context = data.get("context", "").strip()
    if not context:
        raise ValueError("'context' is required")

    decision = data.get("decision", "").strip()
    if not decision:
        raise ValueError("'decision' is required")

    consequences = data.get("consequences", "").strip()
    if not consequences:
        raise ValueError("'consequences' is required")

    options = data.get("options", [])
    if len(options) < 1:
        raise ValueError("at least one option is required")

    issue = data.get("issue", "").strip()
    today = data.get("date", date.today().isoformat())
    status = data.get("status", "accepted")
    assumptions = data.get("assumptions", [])

    lines = []

    heading = f"# ADR: {title}"
    if issue:
        heading += f" (Issue #{issue})"
    lines.append(heading)
    lines.append("")
    lines.append(f"**Date:** {today}  ")
    lines.append(f"**Status:** {status}")
    lines.append("")

    lines.append("## Context")
    lines.append("")
    lines.append(context)
    lines.append("")

    lines.append("## Options Considered")
    lines.append("")
    for opt in options:
        lines.append(f"### {opt.get('name', 'Option')}")
        if opt.get("summary"):
            lines.append(opt["summary"])
        if opt.get("benefits"):
            lines.append(f"- **Buys:** {opt['benefits']}")
        if opt.get("costs"):
            lines.append(f"- **Costs:** {opt['costs']}")
        if opt.get("assumptions"):
            lines.append(f"- **Assumes:** {opt['assumptions']}")
        lines.append("")

    lines.append("## Decision")
    lines.append("")
    lines.append(decision)
    lines.append("")

    if assumptions:
        lines.append("## Load-Bearing Assumptions")
        lines.append("")
        for a in assumptions:
            lines.append(f"- {a}")
        lines.append("")

    lines.append("## Consequences")
    lines.append("")
    lines.append(consequences)
    lines.append("")

    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Format a structured architectural decision as an ADR",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--input", "-i", metavar="FILE",
                        help="JSON file with decision data (default: stdin)")
    parser.add_argument("--output", "-o", metavar="FILE",
                        help="Output file path (default: stdout)")
    args = parser.parse_args()

    try:
        if args.input:
            raw = Path(args.input).read_text()
        else:
            if sys.stdin.isatty():
                print("Reading from stdin (paste JSON, then Ctrl-D)...", file=sys.stderr)
            raw = sys.stdin.read()
        data = json.loads(raw)
    except FileNotFoundError:
        print(f"Error: file not found: {args.input}", file=sys.stderr)
        return 2
    except json.JSONDecodeError as e:
        print(f"Error: invalid JSON — {e}", file=sys.stderr)
        return 2

    try:
        adr = render_adr(data)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    if args.output:
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(adr)
        print(f"Written to {args.output}", file=sys.stderr)
    else:
        print(adr)

    return 0


if __name__ == "__main__":
    sys.exit(main())
