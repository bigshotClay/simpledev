---
name: coverage-gate
description: Runs test coverage tooling and gates on the 70% threshold before review
---

# Coverage Gate

## Config

Use `{communication_language}` for all output. Format responses as markdown. In headless mode, all non-JSON output goes to stderr.

## What Success Looks Like

Coverage is ≥70%, or gaps are identified and routed to Sentinel for test plan expansion before the loop restarts.

## Context Guard

If `{pr}`, `{loop_count}`, or `{base_branch}` are not in context, run:
```
python3 scripts/state.py read --state-file {project-root}/planning/.shift-left-state-{n}.json
```
and restore all fields from the response before proceeding.

## Detect Language and Tool

**If `{coverage_command}` was supplied via `--coverage-command`:** skip detection entirely and go directly to **Run Coverage** using that command. Set `{tool}` to `custom`.

Otherwise, run the language detection script:
```
python3 scripts/check-coverage.py {project-root} \
  --coverage-xml-path {coverage_xml_path} \
  --coverage-scope {coverage_scope|project}
```

This returns JSON with `language`, `tool`, `install_command`, `run_command`, and `coverage_scope`. For pytest-cov, `run_command` will already include `--cov-report=xml:{coverage_xml_path}`.

- **Exit code 1 (language undetected):**
  - **Headless:** If `{coverage_command}` is set (resolved during On Activation from `--coverage-command` or `COVERAGE_CMD`), use it as the coverage command (set `{tool}` to `custom`) and continue to **Run Coverage** — do not halt. If `{coverage_command}` is null, emit and stop: `{"status": "halted", "exit_reason": "language_undetected", "issue": "{n}", "stage": 3, "loop_iterations": {loop_count}, "detail": "check-coverage.py could not detect project language. Set COVERAGE_CMD env var or re-run with --coverage-command <cmd>."}`
  - **Interactive:** halt and ask: "Could not detect the project's test coverage tool. Provide the command to run coverage (e.g., `pytest --cov=. --cov-report=xml:coverage.xml`) and the tool name if known (e.g., `pytest-cov`, `jest`, `go`). Mention that `COVERAGE_CMD` can be set permanently to skip detection on future runs. Set `{tool}` to the provided name (or `unknown` if not specified), then continue to **Run Coverage** using the supplied command."
- **Exit code 0, tool not installed:** Run `install_command`. Then re-run `check-coverage.py --coverage-xml-path {coverage_xml_path}` to verify the tool is now available. If it still returns not-installed, halt:
  - **Headless:** `{"status":"failed","exit_reason":"coverage_command_failed","issue":"{n}","stage":3,"loop_iterations":{loop_count},"command":"{install_command}","detail":"Tool install failed or tool still not found after install."}`
  - **Interactive:** "Coverage tool install failed or tool is still not found. In restricted environments, set `COVERAGE_CMD` to a pre-installed command and rerun with `--start-stage 3 --issue {n}`."
- **Exit code 0, tool ready:** Continue to **Run Coverage**.

## Run Coverage

Execute the returned `run_command`, capturing stdout and stderr. If the command exits non-zero and produces no parseable coverage output, halt with structured diagnostics:
- **Headless:** `{"status":"failed","exit_reason":"coverage_command_failed","issue":"{n}","stage":3,"loop_iterations":{loop_count},"command":"{run_command}","exit_code":N,"stderr_excerpt":"<first 500 chars of stderr>"}`
- **Interactive:** report the command, exit code, and first 500 chars of stderr. Suggest running the command manually to diagnose, then resuming with `--start-stage 3 --issue {n}` or `--coverage-command <cmd>`.

Parse captured output with:
```
python3 scripts/parse-coverage-report.py --tool {tool}
```
(pipe the coverage output into stdin, or save it to a file and pass as a positional arg)

For Go projects, the terminal output contains only per-package totals. Pass `--coverage-profile coverage.out` to include per-file uncovered detail (requires `go test ./... -coverprofile=coverage.out`).

This returns `{"coverage_pct": N.N, "uncovered": [...], "tool_detected": "..."}`. Use `coverage_pct` for the threshold check and `uncovered` for the Sentinel brief.

**If `coverage_scope` is `changed-files`:** skip the whole-project threshold check entirely — proceed directly to the diff-cover step (step 2 in the gap branch below). This is the recommended path for monorepos where aggregate coverage is unreliable.

**≥{coverage_threshold}%** (default 70%) → load `references/04-review.md`.

**<{coverage_threshold}%** →
1. Collect the uncovered files and paths from the coverage report
2. **Check for legacy coverage debt:**
   Before running diff-cover, verify `{coverage_xml_path}` exists (it should have been produced by `run_command`). If it is missing, halt:
   - **Headless:** `{"status":"failed","exit_reason":"coverage_command_failed","issue":"{n}","stage":3,"loop_iterations":{loop_count},"detail":"Coverage XML not found at {coverage_xml_path} — ensure run_command includes --cov-report=xml:{coverage_xml_path}."}`
   - **Interactive:** "Coverage XML file not found at `{coverage_xml_path}`. This is required for diff-cover. Re-run with `--coverage-xml-path <path>` pointing to the correct output file, or rerun with `--start-stage 3 --issue {n}` after verifying the coverage command produces XML output."

   Run the diff-cover script (handles installation, execution, and routing):
   ```
   python3 scripts/diff-cover-check.py \
     --coverage-xml {coverage_xml_path} \
     --compare-branch {base_branch} \
     --fail-under {coverage_threshold} \
     --tool {tool}
   ```
   - `{"status": "pass"}` → treat as passing; load `references/04-review.md`. Only route to Sentinel for files touched by this PR, not the entire project.
   - `{"status": "skipped", "reason": "not_applicable"}` → tool doesn't produce Cobertura XML; skip diff-cover and continue with overall coverage result.
   - `{"error": ...}` → diff-cover failed unexpectedly. Write state file, then halt:
     - **Headless:** `{"status":"failed","exit_reason":"subagent_failure","issue":"{n}","stage":3,"loop_iterations":{loop_count},"agent":"diff-cover-check.py","failure_class":"unknown","detail":"diff-cover-check.py returned an error — see error key for detail. Retry with --start-stage 3 --issue {n}."}`
     - **Interactive:** halt, report the error returned by the script, and advise resuming with `--start-stage 3 --issue {n}` after diagnosing the diff-cover failure.
3. Invoke `agent-shift-left` (Sentinel). Brief:
   - Issue `{n}`, test plan at `{project-root}/planning/test-plans/issue-{n}-plan.md`
   - Current coverage percentage and the uncovered paths **from files changed in this PR only**
   - Sentinel should add test cases for the uncovered paths
   - Instruct Sentinel to return ONLY the following JSON and nothing else — no prose, no explanation: `{"status": "done", "test_plan_path": "...", "cases_added": N, "pr_comment_posted": null, "shadows_addressed": null}`
4. On receipt of Sentinel's return, write state before re-entering Stage 2:
   ```
   python3 scripts/state.py write \
     --state-file {project-root}/planning/.shift-left-state-{n}.json \
     --issue {n} --stage 2 --loop-count {loop_count} \
     --last-re-entry-reason "coverage_gap" --coverage-pct {X}
   ```
   Then load `references/02-development.md`. Re-entry reason: "Coverage gap — {X}% coverage, needed ≥{coverage_threshold}%, {cases_added} test cases added."

## Stage Complete When

One of the following branches is complete:
- [ ] **Pass branch:** coverage ≥ `{coverage_threshold}`% and `references/04-review.md` has been loaded
- [ ] **Gap branch:** Sentinel returned `{"status": "done", ...}` and Stage 2 has been re-entered with the coverage-gap re-entry reason

**Routing:** If coverage passes the threshold, proceed to Stage 4. If coverage fails and diff-cover also fails, route to Sentinel and back to Stage 2. Do not advance to Stage 4 until coverage is confirmed passing.
