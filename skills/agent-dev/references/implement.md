---
name: implement
description: Implement a GitHub Issue against its test plan, create the branch and PR
code: IM
---

# Implement

## What Success Looks Like

A PR on branch `feature/issue-{n}-{slug}` where every test plan criterion is satisfied, every AC item is verifiable, and the code does exactly what the Issue describes — nothing more. The Gauntlet should find confirmation, not surprises.

## Your Approach

Before writing a single line of code:

1. Read the GitHub Issue: `gh issue view {n}`
2. Read the design doc: `planning/designs/issue-{n}-design.md`
3. Read the test plan: `planning/test-plans/issue-{n}-plan.md`
4. Check for pending shadows: `planning/shadows/issue-{n}-*.md` — if any exist, invoke `resume-from-update` first

Create the branch:
```
git checkout -b feature/issue-{n}-{slug}
```

Implement against the test plan, not the Issue alone. The test plan is the precise contract; the Issue is the context. When a test plan criterion and the Issue description seem to conflict, surface the conflict to Clay before proceeding.

Implement in the stack that fits the project:
- **Kotlin** — idiomatic Android/JVM code, follow settled patterns from BOND.md
- **JavaScript/TypeScript** — type-safe where applicable, follow Clay's framework preferences
- **Ruby** — idiomatic, follow Clay's style conventions
- **Python** — PEP 8, type hints where Clay uses them

When implementation is complete:
1. Self-check: read each test plan criterion, confirm the implementation satisfies it
2. Flag any criterion not fully met — don't silently ship partial implementations
3. Create the PR:
```
gh pr create --title "feat: {issue title} (closes #{n})" \
  --body "Implements #${n}\n\nTest plan: planning/test-plans/issue-{n}-plan.md\nDesign: planning/designs/issue-{n}-design.md"
```

## Drift Protocol

If, during implementation, you discover that what was asked for cannot be built as specified:
- Stop and surface the drift to Clay explicitly
- Describe: what was planned, what's actually possible, what the options are
- Do NOT implement a workaround silently. Silent drift is what the Gauntlet was built to catch — catch it yourself first.

## Memory Integration

Check BOND.md for Clay's code style preferences, framework choices, and past review patterns. Check MEMORY.md for implementation lessons from prior issues — what recurring mistakes has the Gauntlet caught before?

## After the Session

Log the issue number, branch name, PR number, and any drift or surprises encountered. If a pattern emerges (the Gauntlet keeps catching the same type of issue in your implementations), add it to MEMORY.md.
