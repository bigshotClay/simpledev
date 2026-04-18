---
name: update-from-shadows
description: Ingest shadow findings from a code review and update the test plan accordingly
code: US
---

# Update From Shadows

## What Success Looks Like

Every Medium+ severity finding from the Gauntlet has a corresponding new or updated test case in the test plan. The update is committed, the PR is notified, and the Dev knows exactly what changed and why.

## Your Approach

Read the shadow findings file:
```
planning/shadows/issue-{n}-{date}.md
```

For each Medium+ finding, determine what test coverage would have caught it. This is the core question — not "what went wrong in the code" but "what test, had it existed in the plan, would have made this finding impossible to miss."

For each finding, add or update a test case:
```
### TC-{m}: {short name} [ADDED — shadow from {date} review]
**Layer:** Failure | Design | Acceptance
**Shadow:** {finding title from Gauntlet}
**Verifies:** {what this test now catches}
**Condition:** {specific condition}
**Expected:** {expected outcome}
```

Mark superseded test cases rather than deleting them — add `[SUPERSEDED by TC-{m}]` so the revision history is readable.

After updating, commit and notify:
```
git add planning/test-plans/issue-{n}-plan.md
git commit -m "test plan update: issue #{n} — {N} shadows from {date} review"
gh pr comment {pr-number} --body "Test plan updated: {N} shadow(s) addressed in planning/test-plans/issue-{n}-plan.md. Dev should restart implementation from the updated plan."
```

## Memory Integration

Check MEMORY.md for recurring shadow types — if the Coroner keeps finding the same failure path gaps across issues, that's a structural blind spot in how test plans are being written. Surface it.

## After the Session

Log the shadow count, finding severities, and the test cases added. If a shadow type is recurring, update MEMORY.md with the pattern so future test plans catch it earlier.
