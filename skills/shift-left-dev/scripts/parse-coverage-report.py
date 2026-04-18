#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# ///
"""
Parse raw coverage tool output and return a compact JSON summary.
Reads from stdin. Supports pytest-cov, Jest/Vitest, Go, and JaCoCo terminal output.

Output: {"coverage_pct": N.N, "uncovered": ["path/file.py", ...], "tool_detected": "..."}
Exit codes: 0=parsed, 1=could not detect coverage percentage, 2=error
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


# --- pytest-cov ---

_PYTEST_TOTAL = re.compile(r"^TOTAL\s+\d+\s+\d+\s+(\d+)%", re.MULTILINE)
# Matches lines like: src/app.py   50   8   84%   10-15
_PYTEST_FILE = re.compile(r"^(\S+\.py)\s+\d+\s+\d+\s+(\d+)%", re.MULTILINE)


def _parse_pytest(text: str) -> dict | None:
    m = _PYTEST_TOTAL.search(text)
    if not m:
        return None
    pct = float(m.group(1))
    uncovered = [
        f.group(1) for f in _PYTEST_FILE.finditer(text)
        if int(f.group(2)) < 100
    ]
    return {"coverage_pct": pct, "uncovered": uncovered, "tool_detected": "pytest-cov"}


# --- Jest / Vitest ---

# "All files  |  72.34  |  ..." — statements column is first numeric field
_JEST_ALL = re.compile(r"All files\s*\|\s*([\d.]+)", re.IGNORECASE)
# File rows with < 100% stmts: "  src/app.ts  |  72.34  |  ..."
_JEST_FILE = re.compile(r"^\s+(\S+\.\w+)\s*\|\s*([\d.]+)", re.MULTILINE)


def _parse_jest(text: str) -> dict | None:
    m = _JEST_ALL.search(text)
    if not m:
        return None
    pct = float(m.group(1))
    uncovered = [
        f.group(1) for f in _JEST_FILE.finditer(text)
        if float(f.group(2)) < 100
    ]
    return {"coverage_pct": pct, "uncovered": uncovered, "tool_detected": "jest/vitest"}


# --- Go ---

# "ok  github.com/user/repo  0.123s  coverage: 72.3% of statements"
# or "coverage: 72.3% of statements in ./..."
_GO_TOTAL = re.compile(r"coverage:\s*([\d.]+)%\s+of\s+statements")


def _parse_go_profile(profile_text: str) -> list[str]:
    """Parse a coverage.out profile and return file paths that have uncovered blocks."""
    uncovered: set[str] = set()
    for line in profile_text.splitlines():
        line = line.strip()
        if not line or line.startswith("mode:"):
            continue
        # Format: file:start.col,end.col stmts exec_count
        try:
            location, _stmts, exec_count = line.rsplit(" ", 2)
            if exec_count == "0":
                uncovered.add(location.rsplit(":", 1)[0])
        except ValueError:
            continue
    return sorted(uncovered)


def _parse_go(text: str, coverage_profile: str | None = None) -> dict | None:
    matches = _GO_TOTAL.findall(text)
    if not matches:
        return None
    # If multiple packages, take the average — or if a combined line exists, use it
    pcts = [float(p) for p in matches]
    pct = round(sum(pcts) / len(pcts), 1) if len(pcts) > 1 else pcts[0]

    uncovered: list[str] = []
    if coverage_profile:
        try:
            uncovered = _parse_go_profile(Path(coverage_profile).read_text())
        except (OSError, IOError):
            pass

    return {"coverage_pct": pct, "uncovered": uncovered, "tool_detected": "go-test"}


# --- JaCoCo terminal ---

# Gradle prints: "BUILD SUCCESSFUL" but coverage is in the XML; however
# some plugins print: "Total coverage: 72.3%"
_JACOCO_TOTAL = re.compile(r"[Tt]otal\s+(?:coverage|Coverage)[:\s]+([\d.]+)%")


def _parse_jacoco(text: str) -> dict | None:
    m = _JACOCO_TOTAL.search(text)
    if not m:
        return None
    return {"coverage_pct": float(m.group(1)), "uncovered": [], "tool_detected": "jacoco"}


# --- Generic fallback ---

_GENERIC_PCT = re.compile(r"(?:coverage|covered)[^\d]*([\d.]+)%", re.IGNORECASE)


def _parse_generic(text: str) -> dict | None:
    m = _GENERIC_PCT.search(text)
    if not m:
        return None
    return {"coverage_pct": float(m.group(1)), "uncovered": [], "tool_detected": "unknown"}


PARSERS = [_parse_pytest, _parse_jest, _parse_go, _parse_jacoco, _parse_generic]


def parse(text: str, tool_hint: str | None = None, coverage_profile: str | None = None) -> dict | None:
    hint_map = {
        "pytest-cov": _parse_pytest,
        "jest": _parse_jest,
        "vitest": _parse_jest,
        "go": _parse_go,
        "jacoco": _parse_jacoco,
    }
    ordered = ([hint_map[tool_hint]] if tool_hint and tool_hint in hint_map else []) + PARSERS
    for parser_fn in ordered:
        result = parser_fn(text, coverage_profile) if parser_fn is _parse_go else parser_fn(text)
        if result is not None:
            return result
    return None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tool", help="Coverage tool hint (pytest-cov, jest, vitest, go, jacoco)")
    parser.add_argument("--coverage-profile", help="Path to coverage.out for per-file Go uncovered data")
    parser.add_argument("input", nargs="?", help="Input file path (default: stdin)")
    args = parser.parse_args()

    try:
        if args.input:
            text = Path(args.input).read_text()
        else:
            text = sys.stdin.read()
    except (OSError, IOError) as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(2)

    result = parse(text, tool_hint=args.tool, coverage_profile=args.coverage_profile)

    if result is None:
        print(json.dumps({"error": "Could not detect coverage percentage from output", "raw_length": len(text)}))
        sys.exit(1)

    print(json.dumps(result))


if __name__ == "__main__":
    main()
