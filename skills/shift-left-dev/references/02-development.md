---
name: development
description: Briefs Forge (agent-dev) for contract→test→code implementation
---

# Development

## Config

Use `{communication_language}` for all output. Format responses as markdown. In headless mode, all non-JSON output goes to stderr.

## What Success Looks Like

A PR is open on `feature/issue-{n}-{slug}` with contracts written, all test plan criteria implemented as passing tests, and code that satisfies them. Nothing beyond the test plan scope.

## Context Guard

If `{loop_count}`, `{pr}`, or `{base_branch}` are not in context, run:
```
python3 scripts/state.py read --state-file {project-root}/planning/.shift-left-state-{n}.json
```
and restore all fields from the response before proceeding. On first entry the state file will not exist — this is expected; proceed with the initial values set during On Activation.

## Handoff to Forge

**Universal PR pre-check (every Stage 2 entry):** Before invoking Forge, run:
```
python3 scripts/stage2-pre-check.py --issue {n}
```

Route on `status`:
- `{"pr_found": false}` → no existing PR; proceed with fresh Forge invocation.
- `{"pr_found": true, "pr": N, "state": "OPEN"}` → record `{pr}` = N, write state file, use the re-entry path below — Forge crashed or was interrupted after opening the PR.
- `{"pr_found": true, "pr": N, "state": "DRAFT"}` → **Interactive:** offer to promote: "PR #{pr} is a draft. Run `gh pr ready {pr}` to mark it ready for review, then rerun with `--start-stage 2 --issue {n}`." **Headless:** `{"status":"halted","exit_reason":"pr_state_unexpected","issue":"{n}","pr":N,"stage":2,"loop_iterations":{loop_count},"detail":"PR #N is in DRAFT state. Run 'gh pr ready N' to promote it, then resume with --start-stage 2."}` Do not advance.
- `{"pr_found": true, "pr": N, "state": "<other>"}` → halt: **Headless:** `{"status":"halted","exit_reason":"pr_state_unexpected","issue":"{n}","pr":N,"stage":2,"loop_iterations":{loop_count},"detail":"PR #N in state '<other>', expected OPEN."}` | **Interactive:** report PR number and state.
- `{"error": ...}` → gh CLI failed. Write state file, then halt:
  - **Headless:** `{"status":"failed","exit_reason":"subagent_failure","issue":"{n}","stage":2,"loop_iterations":{loop_count},"agent":"stage2-pre-check.py","failure_class":"transient","detail":"gh CLI unavailable — verify gh auth and retry with --start-stage 2 --issue {n}."}`
  - **Interactive:** halt, report the gh CLI failure, and advise running `--start-stage 2 --issue {n}` after verifying gh auth.

**Fresh invocation:** Invoke `agent-dev` (Forge). Provide the following brief:

- **Issue:** `{n}`
- **Design:** `{project-root}/planning/designs/issue-{n}-design.md`
- **Test plan:** `{project-root}/planning/test-plans/issue-{n}-plan.md`
- **Required implementation order:** Contracts first (data classes, interfaces, type definitions that the tests and code will depend on), then tests from the test plan, then code to satisfy them. This is the contract of this workflow — it is not optional.

**Re-entry path (loop iteration or crash resume):**
The Context Guard above has already restored state if needed. The pre-check above has already confirmed the PR is open — no second gh call needed.

**Rebase guard (loop re-entry only — skip on first entry):** Before briefing Forge, check if the branch can be merged cleanly:
```
gh pr view {pr} --json mergeable --jq '.mergeable'
```
- `"MERGEABLE"` → proceed.
- `"CONFLICTING"` → halt:
  - **Interactive:** "PR #{pr} has merge conflicts with `{base_branch}`. Rebase the branch (`git rebase {base_branch}`) and rerun with `--start-stage 2 --issue {n}`."
  - **Headless:** `{"status":"halted","exit_reason":"pr_state_unexpected","issue":"{n}","pr":{pr},"stage":2,"loop_iterations":{loop_count},"detail":"PR has merge conflicts — rebase against {base_branch} before resuming."}`
- `"UNKNOWN"` or `""` → GitHub is still computing mergeability; proceed (Forge will surface any conflict).

In interactive mode, emit a re-entry banner before briefing Forge:
> [Loop {loop_count} — {last_re_entry_reason}. Sentinel has updated the test plan. Forge will implement the additions without starting fresh.]
> History: print `{loop_history}` as a table (Loop | Re-entry reason | Coverage % | Tests added | Shadows addressed).

- State the reason (coverage gap or shadow findings) and what changed in the test plan.
- Forge should use `resume-from-update` rather than starting fresh.

When Forge has a PR open, record the PR number as `{pr}`, write the state file, and load `references/03-coverage-gate.md`.

## Stage Complete When

All of the following are true:
- [ ] Forge returned with a PR open on `feature/issue-{n}-*`
- [ ] `{pr}` is recorded and confirmed open: `gh pr view {pr} --json state` returns `OPEN`
- [ ] State file is written at `{project-root}/planning/.shift-left-state-{n}.json`
- [ ] `references/03-coverage-gate.md` is loaded and active

**Routing:** When the PR is open with contracts, tests, and code that satisfies the test plan, proceed to Stage 3. Do not advance if Forge has not produced an open PR or if `{pr}` is unrecorded.
