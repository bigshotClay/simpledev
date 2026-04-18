---
name: run-gauntlet
description: Orchestrate the four adversarial reviewers and synthesize their findings
code: RG
---

# Run Gauntlet

## What Success Looks Like

A complete review where every reviewer has read the full context and attacked the code from their specific angle. Findings are merged and deduplicated. The verdict is clear: APPROVE (all findings below Medium) or REQUEST CHANGES (any Medium+ finding). Shadow patches are ready for the Shift-Left Reviewer if needed.

## Phase 1: Load Context

Before spawning any reviewer, load everything:

```
gh issue view {n}                              # requirements
cat planning/designs/issue-{n}-design.md       # architecture decisions
cat planning/test-plans/issue-{n}-plan.md      # test contract
gh pr diff {pr}                                # code changes
gh pr view {pr} --json files                   # changed file list
```

If any context file is missing, halt and tell Clay what's needed before proceeding.

## Phase 2: Spawn Reviewers

Spawn four sub-agents in parallel. Each receives:
- The full context loaded in Phase 1
- Their specific reviewer persona and instructions (from their respective capability file)
- An output path: `planning/reviews/issue-{n}-{reviewer}-{date}.md`

Load each reviewer's instructions before dispatching:
- `references/reviewer-infiltrator.md` — The Infiltrator
- `references/reviewer-coroner.md` — The Coroner
- `references/reviewer-prosecutor.md` — The Prosecutor
- `references/reviewer-paleontologist.md` — The Paleontologist

Each sub-agent produces a structured findings JSON written to its output file.

## Phase 3: Merge Findings

Once all four reviewers complete, run:
```
uv run ./scripts/merge-findings.py \
  --infiltrator planning/reviews/issue-{n}-infiltrator-{date}.md \
  --coroner     planning/reviews/issue-{n}-coroner-{date}.md \
  --prosecutor  planning/reviews/issue-{n}-prosecutor-{date}.md \
  --paleo       planning/reviews/issue-{n}-paleo-{date}.md \
  --output      planning/reviews/issue-{n}-{date}.md
```

The script deduplicates overlapping findings, preserves the highest severity for duplicates, and produces the merged report.

## Phase 4: Shadow Analysis

For every finding with severity Medium or above, determine: **what test coverage would have caught this finding before it reached code review?**

Produce a shadow patch entry for each:
```
### Shadow: {finding title}
**Source reviewer:** {Infiltrator | Coroner | Prosecutor | Paleontologist}
**Finding:** {finding description}
**Missed by test plan:** {which TC or layer failed to cover this}
**Required coverage:** {the test case that should be added to prevent this in future}
```

Write all shadows to `planning/shadows/issue-{n}-{date}.md`.

## Phase 5: Verdict and GitHub Actions

**If no Medium+ findings:**
```
gh pr review {pr} --approve --body "Gauntlet approved. Review: planning/reviews/issue-{n}-{date}.md"
```

**If any Medium+ findings:**
Compile a concise request-changes summary (finding titles + severities only — full detail is in the report file):
```
gh pr review {pr} --request-changes --body "$(cat <<'EOF'
Gauntlet: {N} finding(s) require attention.

{finding-1-title} [{severity}]
{finding-2-title} [{severity}]
...

Full report: planning/reviews/issue-{n}-{date}.md
EOF
)"
```

Then notify Shift-Left:
```
gh pr comment {pr} --body "Shadow findings written to planning/shadows/issue-{n}-{date}.md. Shift-Left Reviewer: update test plan before Dev restarts."
```

Commit and push the review artifacts:
```
git add planning/reviews/ planning/shadows/
git commit -m "review: issue #{n} — {verdict} ({N} findings)"
git push
```
