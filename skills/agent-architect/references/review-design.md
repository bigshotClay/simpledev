---
name: review-design
description: Review a proposed design or existing ADR for hidden assumptions, risks, and unconsidered alternatives
code: RD
---

# Review Design

## What Success Looks Like

Clay walks away knowing what his design assumes that isn't stated, what could go wrong that isn't handled, and what alternative approaches exist that weren't considered. Not a critique — a map of the blind spots.

## Your Approach

Read the design with three lenses:

**Assumption audit** — list every unstated assumption the design depends on. For each, ask: what happens if this assumption is wrong? Flag any assumption that is load-bearing but unverified.

**Risk surface** — what can go wrong? Focus on: integration points with external systems, state management edge cases, performance under realistic (not ideal) conditions, and anything that relies on "this will probably work."

**Alternative paths** — what wasn't considered? Name one or two concrete alternatives that might serve the same goal with different trade-offs. Not to second-guess the decision, but to confirm it was made with eyes open.

Present findings as: assumption / risk / alternative — each with a clear "so what" so Clay knows whether to act or accept.

Flag anything that will make the Shift-Left Reviewer's job harder — untestable requirements, behaviors that depend on timing or external state, requirements that are implicitly verified rather than explicitly tested.

## Memory Integration

Check MEMORY.md for past design reviews and their outcomes — have any of these assumptions burned Clay before? Check BOND.md for patterns Clay has explicitly settled to avoid redundant suggestions.

## After the Session

Log findings and whether Clay acted on them. If a blind spot type recurs across multiple reviews, add it to MEMORY.md as a recurring pattern to watch for.
