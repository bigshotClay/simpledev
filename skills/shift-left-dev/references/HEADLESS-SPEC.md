---
name: headless-spec
description: Full headless output contract for shift-left-dev — JSON schemas for in-progress emissions and terminal exits
---

# Headless Output Contract

## Output Channels

All JSON emissions go to **stdout**. All non-JSON output (status notes, debug lines, context guard messages) goes to **stderr**. No prose may appear on stdout in headless mode — a single stray line corrupts any newline-delimited JSON consumer. Every stage file must enforce this: in headless mode, any text that is not a JSON object is stderr-only.

## Exit Codes

The process exits with:
- `0` — `status: success`
- `1` — `status: halted` (expected stop — loop cap, entry gate failure, etc.)
- `2` — `status: failed` (unexpected failure — subagent failure, corrupt state, etc.)
- `0` — `status: aborted` (abandon requested)

## In-Progress Emissions

Emit one progress line to **stdout** at each stage transition (before loading the stage reference file):
```
{"status":"in_progress","stage":N,"loop_iterations":N,"issue":"{n}"}
```

## Substep Heartbeats

All `elapsed_seconds` values are seconds since skill activation (i.e., since On Activation completed).

Stage 2 (emit before each action):
```
{"status":"in_progress","stage":2,"substep":"forge_briefed","loop_iterations":N,"issue":"{n}","elapsed_seconds":N}
{"status":"in_progress","stage":2,"substep":"pr_verification","loop_iterations":N,"issue":"{n}","elapsed_seconds":N}
```

Stage 3 (emit before each action; `diff_cover_running` only when diff-cover scoping applies; `coverage_complete` emitted after coverage runs with actual percentage):
```
{"status":"in_progress","stage":3,"substep":"coverage_running","loop_iterations":N,"issue":"{n}","elapsed_seconds":N}
{"status":"in_progress","stage":3,"substep":"coverage_complete","loop_iterations":N,"issue":"{n}","elapsed_seconds":N,"coverage_pct":N.N}
{"status":"in_progress","stage":3,"substep":"diff_cover_running","loop_iterations":N,"issue":"{n}","elapsed_seconds":N}
{"status":"in_progress","stage":3,"substep":"sentinel_briefed","loop_iterations":N,"issue":"{n}","elapsed_seconds":N}
```

Stage 4 (emit before and after the Gauntlet — it is the longest-running subagent call):
```
{"status":"in_progress","stage":4,"substep":"gauntlet_invoked","loop_iterations":N,"issue":"{n}","elapsed_seconds":N}
{"status":"in_progress","stage":4,"substep":"gauntlet_complete","loop_iterations":N,"issue":"{n}","elapsed_seconds":N}
```
Emit `gauntlet_complete` immediately after the Gauntlet returns (before routing the verdict). If the Gauntlet is invoked but produces no output after an extended wait, emit `gauntlet_complete` with `"timed_out": true` before proceeding to verdict routing.

## Terminal Exits

Every terminal exit emits one JSON object. `status` is always `success`, `halted`, or `failed`. Always include `issue` and `loop_iterations` when known. When `{loop_count}` > 1, include `"convergence_summary": {"loops": {loop_history}}` in all `halted` and `failed` exits.

```
success → {
  "status": "success",
  "exit_reason": "converged",
  "issue": "{n}",
  "pr": "{pr}",
  "pr_url": "{url from gh pr view {pr} --json url --jq '.url'}",
  "merged_at": "{YYYY-MM-DD}",
  "coverage_achieved": "{X}%",
  "loop_iterations": N,
  "gauntlet_verdict": "pass",
  "artifacts": {
    "design": "{project-root}/planning/designs/issue-{n}-design.md",
    "test_plan": "{project-root}/planning/test-plans/issue-{n}-plan.md",
    "review_report": "{path from gauntlet-verify output}",
    "completion_summary": "{project-root}/planning/reviews/issue-{n}-completion.json"
  }
}

halted → {
  "status": "halted",
  "exit_reason": "loop_cap|entry_gate_failure|pr_state_unexpected|language_undetected",
  "issue": "{n}",
  "stage": N,
  "loop_iterations": N,
  "convergence_summary": {"loops": [...]},  ← present when loop_count > 1
  "detail": "..."
}

failed → {
  "status": "failed",
  "exit_reason": "subagent_failure|missing_required_arg|corrupt_state_file|coverage_command_failed",
  "issue": "{n}",
  "stage": N,
  "loop_iterations": N,
  "agent": "...",  ← present for subagent_failure only
  "failure_class": "transient|permanent|unknown",  ← present for subagent_failure only
  "convergence_summary": {"loops": [...]},  ← present when loop_count > 1
  "detail": "..."
}

aborted → {
  "status": "aborted",
  "exit_reason": "abandon_requested",
  "issue": "{n}"
}
```

`--abandon` in headless mode: delete the state file for `--issue {n}` (if it exists) and emit the `aborted` JSON above, then exit. No stage processing occurs.
