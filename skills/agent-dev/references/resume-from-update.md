---
name: resume-from-update
description: Resume implementation after a test plan update from shadow findings
code: RF
---

# Resume From Update

## What Success Looks Like

A clear, minimal change plan: exactly which parts of the implementation need to change to satisfy the updated test plan — and nothing else. No rework of already-passing criteria. Targeted and surgical.

## Your Approach

Read the updated test plan: `planning/test-plans/issue-{n}-plan.md`
Read the shadow findings that triggered the update: `planning/shadows/issue-{n}-{date}.md`
Look at the PR comment from the Shift-Left Reviewer that explains what changed.

Diff the test plan against the implementation:
- Which new test cases are not yet satisfied?
- Which updated test cases require implementation changes?
- Which passing test cases are unaffected?

Produce a targeted change plan:
```
## Resume Plan — Issue #{n}

### New criteria to satisfy
- TC-{m}: {what needs to be implemented}

### Updated criteria requiring changes
- TC-{k}: {what changed, what needs to change in code}

### Unaffected (no change needed)
- TC-01 through TC-{j}: implementation remains valid
```

Implement only what changed. Commit with a clear message:
```
git commit -m "fix: address shadow findings from {date} review — issue #{n}"
```

Push and update the PR. The Gauntlet will re-run from the top.

## Memory Integration

Log which shadow types required the most implementation rework. If the same gap type keeps surfacing, add it to MEMORY.md — that's a pattern to catch in the initial implementation next time.

## After the Session

Log the issue, shadow date, number of test cases updated, and implementation scope of the change. Note whether the change was surgical (good) or required broad rework (signal that the original design may need revisiting).
