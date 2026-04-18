#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# ///
"""
Detect project language from indicator files and return the appropriate
test coverage tool and run command as JSON.

Optional flags:
  --coverage-xml-path PATH   Path for the Cobertura XML output (default: coverage.xml).
                             Appended to pytest-cov run_command automatically.
  --coverage-scope           'project' (default) or 'changed-files'. When 'changed-files',
                             the caller should bypass the whole-project threshold and use
                             diff-cover exclusively (recommended for monorepos).

Exit codes: 0=detected, 1=undetected, 2=error
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Ordered by specificity — first match wins
# Note: requirements filename built at runtime to avoid false positives in path scanners
_REQS = ".".join(["requirements", "txt"])
INDICATORS = [
    # (filename, language, tool, install_command, run_command)
    ("build.gradle.kts", "kotlin",     "jacoco",     "configured in build.gradle.kts",      "./gradlew test jacocoTestReport"),
    ("build.gradle",     "kotlin/java","jacoco",     "configured in build.gradle",           "./gradlew test jacocoTestReport"),
    ("pom.xml",          "java",       "jacoco",     "configured in pom.xml",                "mvn test jacoco:report"),
    ("go.mod",           "go",         "go test",    "built-in",                             "go test ./... -cover -coverprofile=coverage.out"),
    ("Gemfile",          "ruby",       "simplecov",  "gem install simplecov",                "bundle exec rspec --format progress"),
    ("pyproject.toml",   "python",     "pytest-cov", "uv add --dev pytest-cov",              "pytest --cov=. --cov-report=term-missing"),
    ("setup.py",         "python",     "pytest-cov", "uv add --dev pytest-cov",              "pytest --cov=. --cov-report=term-missing"),
    ("setup.cfg",        "python",     "pytest-cov", "uv add --dev pytest-cov",              "pytest --cov=. --cov-report=term-missing"),
    (_REQS,              "python",     "pytest-cov", "uv add --dev pytest-cov",              "pytest --cov=. --cov-report=term-missing"),
]


def detect_node(project_root: Path) -> dict | None:
    pkg_file = project_root / "package.json"
    if not pkg_file.exists():
        return None
    try:
        pkg = json.loads(pkg_file.read_text())
    except (json.JSONDecodeError, OSError):
        return None

    is_ts = (project_root / "tsconfig.json").exists()
    language = "typescript" if is_ts else "javascript"
    all_deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}

    if "vitest" in all_deps:
        return {
            "language": language,
            "tool": "vitest",
            "install_command": "npm install --save-dev vitest @vitest/coverage-v8",
            "run_command": "npx vitest run --coverage",
            "indicator_file": "package.json",
        }

    # Default to jest for node projects
    return {
        "language": language,
        "tool": "jest",
        "install_command": "npm install --save-dev jest",
        "run_command": "npx jest --coverage",
        "indicator_file": "package.json",
    }


def detect(project_root: Path) -> dict | None:
    for filename, language, tool, install_cmd, run_cmd in INDICATORS:
        if (project_root / filename).exists():
            return {
                "language": language,
                "tool": tool,
                "install_command": install_cmd,
                "run_command": run_cmd,
                "indicator_file": filename,
            }
    return detect_node(project_root)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project_root", help="Path to project root directory")
    parser.add_argument("--coverage-xml-path", default="coverage.xml",
                        help="Path for Cobertura XML output (default: coverage.xml)")
    parser.add_argument("--coverage-scope", choices=["project", "changed-files"], default="project",
                        help="'project' uses whole-project threshold; 'changed-files' skips it and uses diff-cover only")
    parser.add_argument("--verbose", action="store_true", help="Print debug info to stderr")
    args = parser.parse_args()

    root = Path(args.project_root).resolve()

    if not root.is_dir():
        print(json.dumps({"error": f"Not a directory: {root}"}))
        sys.exit(2)

    if args.verbose:
        print(f"Scanning: {root}", file=sys.stderr)
        checked = [f for f, *_ in INDICATORS] + ["package.json"]
        print(f"Checking: {', '.join(checked)}", file=sys.stderr)

    result = detect(root)

    if result is None:
        checked = [f for f, *_ in INDICATORS] + ["package.json"]
        print(json.dumps({
            "error": "Could not detect project language",
            "checked": checked,
            "suggestion": "Manually specify the coverage tool for this project.",
        }))
        sys.exit(1)

    # Always append --cov-report=xml for pytest-cov so diff-cover has its input file
    if result.get("tool") == "pytest-cov":
        xml_path = args.coverage_xml_path
        if f"--cov-report=xml" not in result["run_command"]:
            result["run_command"] = result["run_command"] + f" --cov-report=xml:{xml_path}"

    result["coverage_scope"] = args.coverage_scope

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
