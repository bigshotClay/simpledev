---
name: merge-close
description: Merges the approved PR, closes the issue, and updates project documentation
---

# Merge & Close

## Config

Use `{communication_language}` for all output. Format responses as markdown. In headless mode, all non-JSON output goes to stderr.

## What Success Looks Like

The PR is merged, the issue is closed on GitHub, and all project progress documentation reflects the completed work.

## Context Guard

If `{pr}`, `{coverage_pct}`, `{loop_count}`, or `{base_branch}` are not in context, run:
```
python3 scripts/state.py read --state-file {project-root}/planning/.shift-left-state-{n}.json
```
and restore all fields from the response before proceeding.

## Execution

**Merge the PR:**
```
gh pr merge {pr} --squash --delete-branch
```

If this command fails, verify state before halting:
```
python3 scripts/pr-merge-verify.py --pr {pr}
```
- `{"status": "merged", "merged_at": "YYYY-MM-DD"}` → PR was already merged (e.g., by a teammate). Record `merged_at` and continue — do not halt.
- `{"status": "not_merged", ...}` → halt and report the merge failure; do not proceed to issue-close.
- `{"error": ...}` → gh CLI failed; halt and report.

**Issue in a single message with 3 parallel tool calls** — these are all independent:

*Post-merge CI check:*
```
python3 scripts/check-ci-status.py --base-branch {base_branch}
```
- `{"action": "warn", "conclusion": "<c>"}` → print a soft notice: "Post-merge CI on `{base_branch}` is `{conclusion}` — verify the branch is stable before starting the next issue." Do not halt.
- `{"action": "none"}` → proceed.

*Issue-closed check:*
```
python3 scripts/check-issue-closed.py --issue {n} --pr {pr}
```
- `{"action": "none"}` — issue auto-closed, proceed.
- `{"action": "close"}` — issue still open; run: `gh issue close {n} --comment "Closed by PR #{pr}."`

*PR URL fetch:*
```
gh pr view {pr} --json url --jq '.url'
```
Record the result as `{pr_url}`.

**Update project documentation** — detect which GitHub-tracked progress artifacts exist for this issue:
```
python3 scripts/detect-project-artifacts.py --issue {n}
```
Update each artifact present (`project_board`, `milestone`, `wiki`) to reflect the completed work. If no artifacts are found (all fields `false`), skip this step and proceed.

**Write completion summary:**
```
python3 scripts/write-completion-summary.py \
  --issue {n} \
  --pr {pr} \
  --pr-url {pr_url} \
  --merged-at {YYYY-MM-DD} \
  --coverage-pct {X} \
  --loop-iterations {loop_count} \
  --design {project-root}/planning/designs/issue-{n}-design.md \
  --test-plan {project-root}/planning/test-plans/issue-{n}-plan.md \
  --review-report {review_report_path} \
  --output {project-root}/planning/reviews/issue-{n}-completion.json
```
The script writes the file and prints the path. In headless mode, read `{project-root}/planning/reviews/issue-{n}-completion.json` and emit its contents to stdout as the terminal exit.

**Delete state file:**
```
python3 scripts/state.py delete --state-file {project-root}/planning/.shift-left-state-{n}.json
```
If the state file does not exist, skip silently.

**Interactive completion narrative:** Before emitting the JSON, output a brief human-readable summary:

> Issue #{n} is complete. PR #{pr} was merged on {YYYY-MM-DD} with {X}% test coverage achieved across {loop_count} loop(s). The Gauntlet found no blocking findings. The branch has been deleted and the issue is closed.
>
> **Next:** `git checkout {base_branch} && git pull` to sync your local branch, then run `shift-left-dev --issue <next-issue>` for the next issue.

In headless mode, skip the narrative and emit only the completion summary JSON to stdout.

## Stage Complete When

All of the following are true:
- [ ] PR `{pr}` is in state MERGED (via `gh pr merge` or confirmed already merged by a teammate)
- [ ] `check-issue-closed.py` returned `{"action": "none"}` or the manual `gh issue close` command succeeded
- [ ] Project documentation updated (or no GitHub-tracked artifacts exist for this project)
- [ ] Completion summary JSON written to `{project-root}/planning/reviews/issue-{n}-completion.json`

**If any step fails after the merge:** do not restart — the PR is already merged. Resolve the specific failure (issue close, doc update, or summary write) individually and halt with a description of what remains. Do not re-invoke Stage 2.
