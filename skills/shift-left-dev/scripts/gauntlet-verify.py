#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# ///
"""
Verify Gauntlet output artifacts and return a routing verdict for Stage 4.

Checks review report and shadow file existence after the Gauntlet completes,
replacing two LLM ls-glob operations with a single deterministic JSON call.

Output:
  {"status": "pass",   "review_report": "<path>"}                             — no shadow, proceed to Stage 5
  {"status": "shadow", "review_report": "<path>", "shadow_file": "<path>"}   — shadow exists, return to Stage 2
  {"status": "no_report"}                                                      — Gauntlet produced no review report

Exit codes: 0=verdict determined, 1=no review report (treat as subagent failure), 2=error
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--issue", required=True, type=int, help="GitHub issue number")
    parser.add_argument("--project-root", required=True, help="Path to project root")
    args = parser.parse_args()

    root = Path(args.project_root).resolve()
    if not root.is_dir():
        print(json.dumps({"error": f"Not a directory: {root}"}))
        sys.exit(2)

    n = args.issue
    reviews_dir = root / "planning" / "reviews"
    shadows_dir = root / "planning" / "shadows"

    if not reviews_dir.exists():
        print(json.dumps({"status": "no_report", "reason": "no_directory"}))
        sys.exit(1)

    review_reports = sorted(reviews_dir.glob(f"issue-{n}-*.md"))
    if not review_reports:
        other_reports = list(reviews_dir.glob("*.md"))
        print(json.dumps({
            "status": "no_report",
            "reason": "no_matching_files",
            "files_in_dir": len(other_reports),
        }))
        sys.exit(1)

    review_report = str(review_reports[-1])

    shadow_files = sorted(shadows_dir.glob(f"issue-{n}-*.md")) if shadows_dir.exists() else []
    if shadow_files:
        print(json.dumps({
            "status": "shadow",
            "review_report": review_report,
            "shadow_file": str(shadow_files[-1]),
        }))
    else:
        print(json.dumps({"status": "pass", "review_report": review_report}))


if __name__ == "__main__":
    main()
