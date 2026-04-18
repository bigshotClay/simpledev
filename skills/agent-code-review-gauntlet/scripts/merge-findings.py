#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# ///
"""
Merge and deduplicate findings from four Gauntlet reviewers into a single report.

Reads four JSON findings files (one per reviewer), deduplicates overlapping
findings by location+category, preserves highest severity for duplicates,
and writes a merged markdown report.

Usage:
    python3 merge-findings.py \\
        --infiltrator planning/reviews/issue-42-infiltrator-2026-04-17.md \\
        --coroner     planning/reviews/issue-42-coroner-2026-04-17.md \\
        --prosecutor  planning/reviews/issue-42-prosecutor-2026-04-17.md \\
        --paleo       planning/reviews/issue-42-paleo-2026-04-17.md \\
        --output      planning/reviews/issue-42-2026-04-17.md
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

SEVERITY_RANK = {"critical": 5, "high": 4, "medium": 3, "low": 2, "info": 1}
REVIEWER_LABELS = {
    "infiltrator": "The Infiltrator (Security)",
    "coroner": "The Coroner (Failure Paths)",
    "prosecutor": "The Prosecutor (Spec Compliance)",
    "paleontologist": "The Paleontologist (Technical Debt)",
}


def load_findings(path: str | None) -> list[dict]:
    if not path:
        return []
    p = Path(path)
    if not p.exists():
        print(f"Warning: {path} not found, skipping", file=sys.stderr)
        return []
    try:
        data = json.loads(p.read_text())
        return data.get("findings", [])
    except (json.JSONDecodeError, KeyError) as e:
        print(f"Warning: could not parse {path}: {e}", file=sys.stderr)
        return []


def dedup_key(f: dict) -> str:
    loc = f.get("location", "general")
    cat = f.get("category", "")
    title_words = f.get("title", "").lower().split()[:4]
    return f"{loc}:{cat}:{' '.join(title_words)}"


def deduplicate(all_findings: list[dict]) -> list[dict]:
    seen: dict[str, dict] = {}
    for f in all_findings:
        key = dedup_key(f)
        if key in seen:
            existing_rank = SEVERITY_RANK.get(seen[key].get("severity", "info"), 1)
            new_rank = SEVERITY_RANK.get(f.get("severity", "info"), 1)
            if new_rank > existing_rank:
                seen[key] = f
        else:
            seen[key] = f
    return list(seen.values())


def sort_findings(findings: list[dict]) -> list[dict]:
    return sorted(findings, key=lambda f: SEVERITY_RANK.get(f.get("severity", "info"), 1), reverse=True)


def render_report(findings: list[dict], issue: str, review_date: str) -> str:
    lines = [
        f"# Gauntlet Review — Issue #{issue}",
        "",
        f"**Date:** {review_date}  ",
        f"**Total findings:** {len(findings)}  ",
    ]

    by_severity: dict[str, int] = {}
    for f in findings:
        s = f.get("severity", "info")
        by_severity[s] = by_severity.get(s, 0) + 1

    for sev in ["critical", "high", "medium", "low", "info"]:
        if sev in by_severity:
            lines.append(f"**{sev.capitalize()}:** {by_severity[sev]}  ")

    medium_plus = sum(v for k, v in by_severity.items() if SEVERITY_RANK.get(k, 0) >= 3)
    verdict = "APPROVE" if medium_plus == 0 else f"REQUEST CHANGES ({medium_plus} medium+ finding(s))"
    lines += ["", f"**Verdict:** {verdict}", ""]

    if not findings:
        lines += ["## Findings", "", "_No findings. All reviewers passed._", ""]
        return "\n".join(lines)

    lines += ["## Findings", ""]

    for f in findings:
        sev = f.get("severity", "info").upper()
        reviewer = f.get("reviewer", "unknown")
        label = REVIEWER_LABELS.get(reviewer, reviewer)
        lines += [
            f"### [{sev}] {f.get('title', 'Untitled')}",
            f"**Reviewer:** {label}  ",
            f"**Location:** `{f.get('location', 'general')}`  ",
            f"**Category:** {f.get('category', '')}  ",
            "",
            f.get("description", ""),
            "",
        ]
        if f.get("evidence"):
            lines += [f"**Evidence:** `{f['evidence']}`", ""]
        for extra_key, label_str in [
            ("impact", "Impact"),
            ("scenario", "Scenario"),
            ("future_cost", "Future cost"),
            ("spec_reference", "Spec reference"),
        ]:
            if f.get(extra_key):
                lines += [f"**{label_str}:** {f[extra_key]}", ""]
        lines.append("---")
        lines.append("")

    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Merge Gauntlet reviewer findings into a single report",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--infiltrator", metavar="FILE")
    parser.add_argument("--coroner", metavar="FILE")
    parser.add_argument("--prosecutor", metavar="FILE")
    parser.add_argument("--paleo", metavar="FILE")
    parser.add_argument("--output", "-o", metavar="FILE", required=True)
    parser.add_argument("--issue", metavar="N", default="unknown")
    parser.add_argument("--date", metavar="YYYY-MM-DD", default=date.today().isoformat())
    args = parser.parse_args()

    all_findings: list[dict] = []
    for reviewer, path in [
        ("infiltrator", args.infiltrator),
        ("coroner", args.coroner),
        ("prosecutor", args.prosecutor),
        ("paleontologist", args.paleo),
    ]:
        findings = load_findings(path)
        for f in findings:
            f.setdefault("reviewer", reviewer)
        all_findings.extend(findings)

    merged = deduplicate(all_findings)
    sorted_findings = sort_findings(merged)

    report = render_report(sorted_findings, args.issue, args.date)

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(report)
    print(f"Merged {len(all_findings)} findings → {len(merged)} unique → written to {args.output}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
