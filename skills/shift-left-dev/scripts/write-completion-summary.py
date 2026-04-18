#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# ///
"""
Assemble and write the completion summary JSON for a completed issue.

Accepts all known values as arguments, writes the JSON file, and prints the
output path to stdout.

Exit codes: 0=success, 1=write error, 2=argument error
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--issue", required=True, type=int)
    parser.add_argument("--pr", required=True, type=int)
    parser.add_argument("--pr-url", required=True)
    parser.add_argument("--merged-at", required=True, help="YYYY-MM-DD")
    parser.add_argument("--coverage-pct", required=True, help="e.g. 84.3")
    parser.add_argument("--loop-iterations", required=True, type=int)
    parser.add_argument("--design", required=True, help="Path to design doc")
    parser.add_argument("--test-plan", required=True, help="Path to test plan")
    parser.add_argument("--review-report", required=True, help="Path to Gauntlet review report")
    parser.add_argument("--output", required=True, help="Path to write completion summary JSON")
    args = parser.parse_args()

    n = args.issue
    output_path = Path(args.output)

    summary = {
        "status": "success",
        "exit_reason": "converged",
        "issue": str(n),
        "pr": args.pr,
        "pr_url": args.pr_url,
        "merged_at": args.merged_at,
        "coverage_achieved": f"{args.coverage_pct}%",
        "loop_iterations": args.loop_iterations,
        "gauntlet_verdict": "pass",
        "artifacts": {
            "design": args.design,
            "test_plan": args.test_plan,
            "review_report": args.review_report,
            "completion_summary": str(output_path),
        },
    }

    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    except OSError as e:
        print(json.dumps({"error": f"Failed to write {output_path}: {e}"}), file=sys.stderr)
        sys.exit(1)

    print(str(output_path))


if __name__ == "__main__":
    main()
