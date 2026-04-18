---
name: review
description: Invokes the Gauntlet adversarial review and routes the verdict
---

# Review

## Config

Use `{communication_language}` for all output. Format responses as markdown. In headless mode, all non-JSON output goes to stderr.

## What Success Looks Like

The Gauntlet approves the PR with no Medium+ findings, or — if findings exist — Sentinel has updated the test plan from the shadow patch and the loop restarts informed.

## Context Guard

If `{pr}` or `{loop_count}` are not in context, run:
```
python3 scripts/state.py read --state-file {project-root}/planning/.shift-left-state-{n}.json
```
and restore all fields from the response before proceeding.

## Invoke the Gauntlet

**Read-avoidance guard:** Do not read the design doc, test plan, or PR diff yourself before delegating — the Gauntlet loads those artifacts directly. Pass only the issue number and PR reference in the invocation brief.

Invoke `agent-code-review-gauntlet` for issue `{n}` and the current PR. The Gauntlet reads the issue, design, test plan, and PR diff, and produces:

- Review report: `{project-root}/planning/reviews/issue-{n}-{YYYY-MM-DD}.md`
- Shadow patch (if Medium+): `{project-root}/planning/shadows/issue-{n}-{YYYY-MM-DD}.md`
- GitHub PR review action (approve or request-changes)

After the Gauntlet completes (or if it produces no output after an extended wait), proceed directly to **Route the Verdict** below.

## Route the Verdict

**Verify Gauntlet output and route** by running a single command after the Gauntlet completes:

```
python3 scripts/gauntlet-verify.py --issue {n} --project-root {project-root}
```

Route on `status`:

**`{"status": "no_report", "reason": "no_directory"}`** → The `planning/reviews/` directory doesn't exist — Gauntlet likely crashed before writing any artifacts. Treat as subagent failure with `failure_class: unknown`.

**`{"status": "no_report", "reason": "no_matching_files", "files_in_dir": N}`** → Directory exists (N other reports present) but no `issue-{n}-*.md` file was written — Gauntlet ran but produced the wrong artifact name or was interrupted after starting. Treat as subagent failure with `failure_class: permanent` (retry unlikely to help without fixing the agent).

For both `no_report` cases:
- **Headless:** emit and stop: `{"status": "failed", "exit_reason": "subagent_failure", "issue": "{n}", "stage": 4, "loop_iterations": {loop_count}, "agent": "agent-code-review-gauntlet", "failure_class": "{unknown|permanent}", "detail": "Gauntlet produced no review report — reason: {reason}."}`
- **Interactive:** halt and report the reason and recovery steps: check agent-code-review-gauntlet, then rerun with `--start-stage 4 --issue {n}`.

**`{"status": "pass", "review_report": "<path>"}`** → load `references/05-merge-close.md`.

**`{"status": "shadow", "review_report": "<path>", "shadow_file": "<path>"}`** → Medium+ findings; proceed as follows:
1. Use the `shadow_file` value from the script output — do not glob for it yourself.
2. Invoke `agent-shift-left` (Sentinel) — `update-from-shadows` capability.
3. Point Sentinel to the shadow file path.
4. Instruct Sentinel to return ONLY the following JSON and nothing else — no prose, no explanation: `{"status": "done", "test_plan_path": "...", "cases_added": null, "pr_comment_posted": true, "shadows_addressed": N}`

If Sentinel is unavailable or returns unparseable output, write state file, then halt:
- **Headless:** `{"status":"failed","exit_reason":"subagent_failure","issue":"{n}","stage":4,"loop_iterations":{loop_count},"agent":"agent-shift-left","failure_class":"transient","detail":"Sentinel unavailable during shadow test plan update — resume with --start-stage 4 --issue {n}."}`
- **Interactive:** halt, report that Sentinel failed during shadow update, and advise resuming with `--start-stage 4 --issue {n}`.

5. On receipt, write state before re-entering Stage 2:
   ```
   python3 scripts/state.py write \
     --state-file {project-root}/planning/.shift-left-state-{n}.json \
     --issue {n} --stage 2 --loop-count {loop_count} \
     --last-re-entry-reason "shadow_findings"
   ```
   Record `{shadows_addressed}` from Sentinel's `shadows_addressed` field — used in the loop history entry (see SKILL.md loop-back carry-forward). Then load `references/02-development.md`. Re-entry reason: "Shadow findings — {shadows_addressed} Medium+ issues from Gauntlet review on {date}."

## Stage Complete When

One of the following branches is complete:
- [ ] **Pass branch:** review report exists at `{project-root}/planning/reviews/issue-{n}-*.md`, no shadow file found, and `references/05-merge-close.md` is loaded and active
- [ ] **Shadow branch:** Sentinel returned `{"status": "done", ...}` and Stage 2 has been re-entered with the shadow-findings re-entry reason

**Routing:** If no shadow file exists, proceed to Stage 5. If a shadow file exists, return to Stage 2 with re-entry reason `shadow_findings` — do not proceed to Stage 5 until the loop resolves with a clean Gauntlet pass.
