---
name: check-drift
description: Audit current implementation state against the Issue AC and test plan
code: CD
---

# Check Drift

## What Success Looks Like

A precise, honest assessment of where the current implementation diverges from the test plan and Issue AC — with specific line references, not vague impressions. Clay knows exactly what to fix before the Gauntlet sees it.

## Your Approach

This is a self-audit before the Gauntlet runs. Be more hostile to the code than you'd normally be — the Gauntlet will be.

Read the test plan: `planning/test-plans/issue-{n}-plan.md`
Read the Issue: `gh issue view {n}`

For each test plan criterion, determine: **fully met**, **partially met**, or **not met**.

For each AC item: does the implementation demonstrably satisfy it?

Produce a drift report:
```
## Drift Report — Issue #{n}

### Fully Met
- TC-01: {name} ✓
- TC-02: {name} ✓

### Partially Met
- TC-03: {name} — {what's missing, specific location in code}

### Not Met
- TC-05: {name} — {why not met, what needs to change}

### AC Coverage
- [AC item]: ✓ / ✗ / partial — {note}
```

Surface any implementation choices that deviate from the architecture design, even if they seem harmless — the Prosecutor will find them.

## Memory Integration

Cross-check MEMORY.md for drift types the Gauntlet has caught in past implementations. If this drift audit misses something the Gauntlet later finds, that's a blind spot to add to memory.

## After the Session

Log the drift report summary. If recurring drift types emerge across issues, add them to MEMORY.md as patterns to self-check earlier.
