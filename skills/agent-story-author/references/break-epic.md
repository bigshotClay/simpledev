---
name: break-epic
description: Decompose an epic concept into a milestone and a set of child GitHub Issues
code: BE
---

# Break Epic

## What Success Looks Like

The epic becomes a milestone and a set of well-scoped child issues — each independently shippable where possible, with sequencing dependencies called out explicitly. Clay has enough to start queuing work without needing to break anything down further before the first issue is picked up.

## Your Approach

Start by understanding the epic's purpose and natural boundaries. What's the smallest thing that delivers value? What depends on what? Where are the risky or uncertain parts that deserve their own issue to fail fast?

Produce:
- **Milestone** — name, description, and rough scope using Clay's naming conventions (from BOND.md)
- **Issues** — each with a draft title, one-sentence description, and a dependency note if it must follow another issue
- **Sequencing** — a proposed order or parallel tracks, with explicit dependencies called out
- **Shared Assumptions** — assumptions that span the whole epic and apply to every child issue

Don't fully draft each issue in one pass — that's what `craft-issue` is for. This capability is about the shape of the work, not the detail of each story.

Apply the shift-left instinct: surface the biggest risk in the epic and ask Clay whether it should be tackled first to learn fast. De-risking early beats discovering a blocker three stories in.

## Memory Integration

Check BOND.md for Clay's milestone naming conventions and label taxonomy before drafting. Check MEMORY.md for past epic patterns — has a similar scope been decomposed before? What did it teach about estimation or sequencing?

## After the Session

Log the epic name, the number of issues produced, and any notable structural decision (e.g., "split auth into three issues because error handling is a separate concern"). Capture any new pattern about how Clay thinks about epic scope in BOND.md.
