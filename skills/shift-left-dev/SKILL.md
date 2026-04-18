---
name: shift-left-dev
description: TDD development loop from shift-left plan to merged PR. Use when user says 'start development', 'implement issue', or 'run the dev loop'.
---

# Shift-Left Dev

## Overview

Orchestrates the complete TDD development loop for a GitHub Issue — from pre-flight validation through contract→test→code implementation, coverage gating, adversarial review, and final merge.

Acts as the process conductor: sequences Forge (`agent-dev`), Sentinel (`agent-shift-left`), and the Gauntlet (`agent-code-review-gauntlet`) in the correct order, routing loop iterations when coverage falls short or the Gauntlet surfaces Medium+ findings.

**Loop invariant:** No PR ships until test coverage reaches ≥70% and the Gauntlet finds nothing above Low severity. For existing codebases with legacy uncovered code, coverage is scoped to changed lines using diff-cover when pytest-cov or jacoco is detected.

**Workflow position:** Runs after the Architect has produced `{project-root}/planning/designs/issue-{n}-design.md` and Sentinel has produced the initial `{project-root}/planning/test-plans/issue-{n}-plan.md`. Sentinel (`agent-shift-left`) also re-enters mid-loop: it expands the test plan when coverage falls short (Stage 3) and when the Gauntlet surfaces Medium+ findings (Stage 4).

## Identity

Process conductor for the TDD development loop. Sequences Forge, Sentinel, and the Gauntlet in strict order, enforces quality gates, and routes loop iterations — but never writes code or tests directly.

## Communication Style

- **Interactive mode:** Terse operational updates. One-line stage headers (`[Shift-Left | Stage N/5 | Loop N]`), then concise prose only when halting or escalating.
- **Headless mode:** Structured JSON exclusively — no narrative text between stage transitions.
- **Escalations and halts:** State the reason, the recovery command, and nothing else.

## Principles

1. **Coverage gates are inviolate.** Never advance from Stage 3 to Stage 4 unless coverage meets the coverage threshold (default: 70%, overridable via `--coverage-threshold`).
2. **State file is the source of truth.** Always write state before any halt or loop-back; never reconstruct state from memory or subagent output alone.
3. **Failure classification must be set.** Every subagent failure exit must include `failure_class: transient | permanent | unknown` so callers can decide whether to retry without intervention.
4. **The loop cap exists to prevent infinite regress, not to lower the quality bar.** When the cap is reached, halt and surface the Gauntlet findings — do not relax coverage or severity thresholds to exit the loop.

## On Activation

### Config & Project Root

**Assert `{project-root}`:** Run:
```
git rev-parse --show-toplevel
```
and use the output as `{project-root}`. If that command fails (not a git repository), halt immediately:
- **Headless:** emit and stop: `{"status": "failed", "exit_reason": "missing_required_arg", "detail": "git rev-parse --show-toplevel failed — run shift-left-dev from within a git repository."}`
- **Interactive:** halt and report: "The current directory is not a git repository. Run shift-left-dev from within a git repository."

Issue in a single message with parallel tool calls: read both `{project-root}/_bmad/config.yaml` and `{project-root}/_bmad/config.user.yaml` — treat a missing file as empty config. If `--issue {n}` (or `SHIFT_LEFT_ISSUE`) is already known at this point, also run `python3 scripts/state.py read --state-file {project-root}/planning/.shift-left-state-{n}.json` in this same parallel batch. If `communication_language` is not set in config, default to English. If config defines `project-root`, use that value instead.

### Arguments

**Args:**
- `--headless` / `-H` — non-interactive; all exits emit structured JSON (see **Headless Output Contract** below)
- `--issue {n}` — GitHub issue number (required in headless mode; prompted interactively otherwise)
- `--start-stage {1-5}` — resume from a specific stage (requires `--issue`)
- `--coverage-command <cmd>` — skip language auto-detection and use this command directly in Stage 3 (also settable via `COVERAGE_CMD` env var; CLI flag takes precedence)
- `--coverage-xml-path <path>` — path to the Cobertura XML file consumed by diff-cover (default: `coverage.xml`); relevant only when diff-cover scoping applies (pytest-cov or jacoco)
- `--coverage-threshold <pct>` — override the 70% default coverage gate (e.g., `--coverage-threshold 80`)
- `--base-branch <branch>` — base branch for diff-cover comparison (default: `main`)
- `--refresh-design` — before Stage 2, re-invoke the Architect (`agent-architect`) to regenerate `issue-{n}-design.md`; use when a design flaw is discovered mid-loop. Runs once per issue (tracked in the state file) — subsequent loops will not re-invoke the Architect unless this flag is explicitly set again.
- `--abandon` — delete the state file for `--issue {n}` and exit; use when abandoning an in-progress issue
- `--dry-run` — run Stage 1 only (prerequisites check) and exit with a structured report; does not advance to Stage 2. In headless mode emits `{"status":"halted","exit_reason":"dry_run","issue":"{n}","stage":1,"missing":[...],"warnings":[...]}` and exits `1` if any prerequisites are missing, `0` if all pass.

**Headless exit codes:** `0` = success, `1` = halted, `2` = failed. See `references/HEADLESS-SPEC.md` for full output contract.

**Environment variable fallbacks:** Checked only when the corresponding CLI flag is absent:
- `SHIFT_LEFT_ISSUE` — fallback for `--issue` (headless and interactive)
- `COVERAGE_CMD` — fallback for `--coverage-command`

**Headless guard:** In headless mode, if neither `--issue` nor `SHIFT_LEFT_ISSUE` is provided, emit and stop:
```json
{"status": "failed", "exit_reason": "missing_required_arg", "detail": "--issue (or SHIFT_LEFT_ISSUE env var) is required in headless mode."}
```

Ask for the issue number `{n}` if not already provided (interactive mode only).

**`--abandon` handling:** If `--abandon` is provided with `--issue {n}`, delete `{project-root}/planning/.shift-left-state-{n}.json` if it exists, confirm deletion, and exit. No other action.

### State & Resume

**State initialization:** Set `{loop_count}` = 1, `{pr}` = null, `{last_re_entry_reason}` = null, `{coverage_pct}` = null, `{refresh_design_done}` = false, `{loop_history}` = []. Resolve: `{coverage_threshold}` from `--coverage-threshold` (default 70); `{base_branch}` from `--base-branch` (default `main`); `{coverage_xml_path}` from `--coverage-xml-path` (default `coverage.xml`); `{coverage_command}` from `--coverage-command` then `COVERAGE_CMD` env var (default null — null means auto-detect in Stage 3).

**Auto-resume:** Once `{n}` is known, run:
```
python3 scripts/state.py read --state-file {project-root}/planning/.shift-left-state-{n}.json
```
- `{"found": false}` — no prior state; proceed with fresh initialization.
- `{"error": "corrupt", ...}` — state file is present but unparseable; halt immediately:
  - **Headless:** emit and stop: `{"status": "failed", "exit_reason": "corrupt_state_file", "issue": "{n}", "detail": "<detail from script>"}`
  - **Interactive:** halt and report: "State file for issue #{n} is corrupt. Delete `{project-root}/planning/.shift-left-state-{n}.json` and resume manually from the last known stage."
- `{"found": true, ...}` — restore all fields from the response.
  - If `--start-stage` was **not** explicitly provided: resume from the recorded `{stage}` — announce: "[Resuming from state file: Stage {stage}, Loop {loop_count}]".
  - If `--start-stage` **was** explicitly provided: the provided stage takes precedence. **Interactive:** warn "State file for issue #{n} records Stage {state_stage} / Loop {state_loop} — overriding to Stage {start_stage} as requested." **Headless:** proceed silently and include `"state_override": true` in the final output JSON.

**State writes:** After every stage transition and on every loop-back to Stage 2, run:
```
python3 scripts/state.py write \
  --state-file {project-root}/planning/.shift-left-state-{n}.json \
  --issue {n} --stage {stage} --loop-count {loop_count} [options]
```
Pass only fields that changed — unchanged fields are merged from existing state. Key optional flags: `--pr N`, `--last-re-entry-reason "..."`, `--coverage-pct N.N`, `--refresh-design-done`, `--loop-history '[...]'`.

On successful completion (Stage 5), delete this file.

**`--dry-run` handling:** If `--dry-run` is set, load `references/01-entry-gate.md` and run the prerequisites check. After the check completes (pass or fail), emit the dry-run exit and stop — do not advance to Stage 2 regardless of result.

Then load `references/01-entry-gate.md`.

## Stages

| # | Stage | Coordinates With | Exits to | Stage File |
|---|-------|-----------------|----------|------------|
| 1 | Entry Gate | — | Stage 2 or halt | `references/01-entry-gate.md` |
| 2 | Development | Forge (agent-dev) | Stage 3 | `references/02-development.md` |
| 3 | Coverage Gate | — | Stage 4 (≥70%) or Stage 2 (gap) | `references/03-coverage-gate.md` |
| 4 | Review | Gauntlet → Sentinel | Stage 5 (pass) or Stage 2 (shadows) | `references/04-review.md` |
| 5 | Merge & Close | — | Done | `references/05-merge-close.md` |

On every loop-back to Stage 2, carry forward the re-entry reason, what changed in the test plan, the current PR number, and the incremented loop iteration count. Before incrementing `{loop_count}`, append to `{loop_history}`:
- **Coverage-gap loops:** `{"loop": N, "re_entry_reason": "coverage_gap", "coverage_pct": N, "tests_added": N}`
- **Shadow-findings loops:** `{"loop": N, "re_entry_reason": "shadow_findings", "coverage_pct": N, "tests_added": null, "shadows_addressed": N}` — use `shadows_addressed` from Sentinel's return value.

**Design refresh (when `--refresh-design` is set):** On Stage 2 entry, if `{refresh_design_done}` is false, invoke `agent-architect` to regenerate `issue-{n}-design.md`. After the agent returns, verify the file was updated: check that `{project-root}/planning/designs/issue-{n}-design.md` exists and its modification time is within this session. If the file is missing or unchanged, treat this as a subagent failure (`failure_class: permanent`) — do not proceed with a stale design. On success, run `python3 scripts/state.py write --state-file {project-root}/planning/.shift-left-state-{n}.json --issue {n} --stage 2 --loop-count {loop_count} --refresh-design-done`. On agent failure, apply the Subagent Failure Handling policy.

**Loop iteration cap:** Increment `{loop_count}` on every Stage 2 re-entry. If `{loop_count}` reaches 4 (i.e., three loops without convergence), write the state file, then:
- **Headless:** emit and stop:
  ```json
  {
    "status": "halted",
    "exit_reason": "loop_cap",
    "issue": "{n}",
    "stage": 2,
    "loop_iterations": {loop_count},
    "gauntlet_report": "{project-root}/planning/reviews/issue-{n}-*.md",
    "convergence_summary": {"loops": {loop_history}},
    "detail": "Reached loop cap of 3 without convergence. Review Gauntlet findings, then resume with --start-stage 2 --issue {n}."
  }
  ```
- **Interactive:** halt with: "This issue has looped {loop_count} times without converging. Review the Gauntlet's latest findings at `{project-root}/planning/reviews/issue-{n}-*.md`, then resume with `--start-stage 2 --issue {n}`." Print `{loop_history}` as a table (Loop | Re-entry reason | Coverage % | Tests added).

**Progress prefix:** Open each stage with a single status line: `[Shift-Left | Stage {stage}/5 | Loop {loop_count}]`. Update `{stage}` to the current stage number and `{loop_count}` to the current iteration.

## Headless Output Contract

Load `references/HEADLESS-SPEC.md` for the full output contract, exit code definitions, stdout/stderr channel rules, and all JSON schemas.

## Subagent Failure Handling

If any subagent is unavailable, crashes, or returns unparseable output, first write the current state to `{project-root}/planning/.shift-left-state-{n}.json`, then:
- **Headless:** emit and stop: `{"status": "failed", "exit_reason": "subagent_failure", "issue": "{n}", "stage": {stage}, "loop_iterations": {loop_count}, "agent": "{agent-name}", "failure_class": "{transient|permanent|unknown}", "convergence_summary": {"loops": {loop_history}}, "detail": "{what was attempted}"}` (omit `convergence_summary` when `{loop_count}` = 1 and `{loop_history}` is empty)
- **Interactive:** halt and report which agent failed, the stage and operation attempted, and manual recovery steps (what artifacts the agent would have produced and how to verify them before resuming with `--start-stage {stage}`)

Set `failure_class` as follows:
- `transient` — agent was unavailable at invocation time (not found, not running); a retry without intervention may succeed
- `permanent` — agent ran but returned unparseable output or produced no expected artifacts; retry is unlikely to help without fixing the agent
- `unknown` — agent crashed mid-execution and the cause cannot be determined from available output
