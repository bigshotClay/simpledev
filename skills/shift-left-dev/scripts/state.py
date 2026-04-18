#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# ///
"""
Atomic read/write/delete for the shift-left-dev state file.

Subcommands:
  read   --state-file <path>        Read state file and emit JSON
  write  --state-file <path> ...    Merge fields and atomically write state file
  delete --state-file <path>        Delete state file if it exists (no-op if absent)

The write subcommand reads the existing state file (if present), merges the provided
fields as overrides, then writes atomically via a temp-file rename. This means only
changed fields need to be passed — unchanged fields are preserved from the prior state.

Corruption guard: if the state file exists but cannot be parsed, read exits 2 with a
structured error. write overwrites a corrupt file rather than merging from it.

Exit codes: 0=success, 2=error (corrupt file, write failure, missing required field)
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from datetime import date
from pathlib import Path


def _load_state(path: Path) -> dict:
    """Return parsed state dict from path. Raises ValueError if present but unparseable."""
    try:
        return json.loads(path.read_text())
    except json.JSONDecodeError as e:
        raise ValueError(f"State file exists but cannot be parsed: {e}") from e
    except OSError as e:
        raise ValueError(f"State file exists but cannot be read: {e}") from e


def cmd_read(args: argparse.Namespace) -> None:
    state_file = Path(args.state_file)
    if not state_file.exists():
        print(json.dumps({"found": False}))
        return
    try:
        state = _load_state(state_file)
    except ValueError as e:
        print(json.dumps({
            "error": "corrupt",
            "state_file": str(state_file),
            "detail": str(e),
        }))
        sys.exit(2)
    print(json.dumps({"found": True, **state}))


def cmd_write(args: argparse.Namespace) -> None:
    state_file = Path(args.state_file)

    # Load existing state as merge base; ignore corrupt (overwrite it)
    existing: dict = {}
    if state_file.exists():
        try:
            existing = _load_state(state_file)
        except ValueError:
            existing = {}

    state: dict = {**existing}

    # Ensure loop_history is always a list (guards against manual state edits)
    if "loop_history" not in state:
        state["loop_history"] = []

    # Apply provided args as overrides; absent args leave existing values untouched
    if args.issue is not None:
        state["issue"] = str(args.issue)
    if args.stage is not None:
        state["stage"] = int(args.stage)
    if args.loop_count is not None:
        state["loop_count"] = int(args.loop_count)
    if args.pr is not None:
        state["pr"] = None if args.pr == "null" else str(args.pr)
    if args.last_re_entry_reason is not None:
        state["last_re_entry_reason"] = (
            None if args.last_re_entry_reason == "null" else args.last_re_entry_reason
        )
    if args.coverage_pct is not None:
        state["coverage_pct"] = (
            None if args.coverage_pct == "null" else float(args.coverage_pct)
        )
    if args.coverage_threshold is not None:
        state["coverage_threshold"] = int(args.coverage_threshold)
    if args.base_branch is not None:
        state["base_branch"] = args.base_branch
    if args.coverage_xml_path is not None:
        state["coverage_xml_path"] = args.coverage_xml_path
    if args.refresh_design_done:
        state["refresh_design_done"] = True

    state["updated_at"] = date.today().isoformat()

    for required in ("issue", "stage", "loop_count"):
        if required not in state:
            print(json.dumps({
                "error": "missing_required_field",
                "field": required,
                "detail": f"--{required.replace('_', '-')} is required for a new state file.",
            }))
            sys.exit(2)

    # Atomic write: write to sibling temp file, then rename
    state_file.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd, tmp_path = tempfile.mkstemp(dir=state_file.parent, suffix=".tmp")
        try:
            with os.fdopen(fd, "w") as f:
                json.dump(state, f)
        except Exception:
            os.unlink(tmp_path)
            raise
        os.replace(tmp_path, state_file)
    except OSError as e:
        print(json.dumps({
            "error": "write_failed",
            "state_file": str(state_file),
            "detail": str(e),
        }))
        sys.exit(2)

    print(json.dumps({"status": "ok", "state_file": str(state_file)}))


def cmd_delete(args: argparse.Namespace) -> None:
    state_file = Path(args.state_file)
    if state_file.exists():
        try:
            state_file.unlink()
        except OSError as e:
            print(json.dumps({"error": "delete_failed", "state_file": str(state_file), "detail": str(e)}))
            sys.exit(2)
        print(json.dumps({"status": "deleted", "state_file": str(state_file)}))
    else:
        print(json.dumps({"status": "not_found", "state_file": str(state_file)}))


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_read = sub.add_parser("read", help="Read state file")
    p_read.add_argument("--state-file", required=True, help="Path to state file")

    p_delete = sub.add_parser("delete", help="Delete state file if it exists")
    p_delete.add_argument("--state-file", required=True, help="Path to state file")

    p_write = sub.add_parser("write", help="Atomically write/merge state file")
    p_write.add_argument("--state-file", required=True, help="Path to state file")
    p_write.add_argument("--issue", help="GitHub issue number")
    p_write.add_argument("--stage", type=int, help="Current stage (1–5)")
    p_write.add_argument("--loop-count", type=int, help="Loop iteration count")
    p_write.add_argument("--pr", help="PR number or 'null'")
    p_write.add_argument("--last-re-entry-reason", help="Reason for last Stage 2 re-entry, or 'null'")
    p_write.add_argument("--coverage-pct", help="Coverage percentage or 'null'")
    p_write.add_argument("--coverage-threshold", type=int, help="Coverage threshold (default 70)")
    p_write.add_argument("--base-branch", help="Base branch for diff-cover (default 'main')")
    p_write.add_argument("--coverage-xml-path", help="Path to coverage XML file")
    p_write.add_argument("--refresh-design-done", action="store_true", help="Mark design refresh as completed for this issue")

    args = parser.parse_args()

    if args.cmd == "read":
        cmd_read(args)
    elif args.cmd == "write":
        cmd_write(args)
    elif args.cmd == "delete":
        cmd_delete(args)


if __name__ == "__main__":
    main()
