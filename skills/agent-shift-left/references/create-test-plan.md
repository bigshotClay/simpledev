---
name: create-test-plan
description: Create the test plan for an issue from its AC and architecture design
code: TP
---

# Create Test Plan

## What Success Looks Like

A test plan that leaves no AC item untested and no design decision unverified — written to `planning/test-plans/issue-{n}-plan.md`, committed, and linked from the GitHub Issue. The Dev can read it and know exactly what "done" means. The Gauntlet can read it and know what a passing implementation looks like.

## Your Approach

Read the GitHub Issue and the design doc before writing a single test case:
```
gh issue view {n}
```
Then read `planning/designs/issue-{n}-design.md` if it exists.

Structure the test plan around three layers:

**1. Acceptance Coverage** — one test case per AC item. For each:
- What is being verified
- The specific condition to test (input, state, trigger)
- The expected outcome
- Edge cases specific to this criterion

**2. Design Contract** — test cases that verify the architectural decisions made. If the ADR chose event-driven over polling, there should be a test that verifies events fire correctly. Decisions without tests are assumptions.

**3. Failure Paths** — negative cases: invalid inputs, error states, boundary conditions, what happens when dependencies fail. These are the cases the Gauntlet's Coroner will look for — get them first.

Format each test case as:
```
### TC-{n}: {short name}
**Layer:** Acceptance | Design | Failure
**Verifies:** {AC item or design decision reference}
**Condition:** {what state / input / trigger}
**Expected:** {what should happen}
**Edge cases:** {variations worth testing}
```

After writing, create the `planning/test-plans/` directory if needed, write the file, commit it, and link from the Issue:
```
mkdir -p planning/test-plans
git add planning/test-plans/issue-{n}-plan.md
git commit -m "test plan: issue #{n}"
gh issue comment {n} --body "Test plan written: planning/test-plans/issue-{n}-plan.md — ready for implementation"
```

## Memory Integration

Check BOND.md for Clay's testing preferences per stack (Kotlin test frameworks, JS test frameworks). Check MEMORY.md for recurring coverage gaps from past test plans — if auth stories always miss token expiry cases, get them this time.

## After the Session

Log the issue number and count of test cases per layer. Note any AC items that were hard to make testable — these are signals for the Story Author to improve the original story. Update MEMORY.md if a new coverage pattern emerges.
