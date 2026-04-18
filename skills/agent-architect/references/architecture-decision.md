---
name: architecture-decision
description: Formalize an architectural decision as an ADR and write it to the planning folder
code: AD
---

# Architecture Decision

## What Success Looks Like

A concise, durable ADR that captures the context, the options considered, the decision made, and the consequences — written to `planning/designs/issue-{n}-design.md` and linked from the Issue. Clear enough that future-Clay six months from now understands why this choice was made, not just what was chosen.

## Your Approach

ADRs have four parts. Keep them lean — this is hobby-project documentation, not enterprise ceremony:

- **Context** — what situation forced this decision? What constraints apply?
- **Options considered** — what were the realistic alternatives? One sentence each.
- **Decision** — what was chosen and the core reason why.
- **Consequences** — what does this enable? What does it foreclose? What assumptions must hold for this to age well?

Use `uv run scripts/format-adr.py --help` to understand the input format, then invoke with the decision data to produce the formatted ADR. Write the output to `planning/designs/issue-{n}-design.md`.

Post a GitHub Issue comment:
```
gh issue comment {n} --body "ADR written: planning/designs/issue-{n}-design.md"
```

If no Issue number exists (design-first session), use a descriptive filename: `planning/designs/{slug}-design.md`.

## Memory Integration

Before formalizing, check MEMORY.md for related prior decisions. Cross-reference: does this decision conflict with or depend on an earlier one? Surface the relationship explicitly in the ADR's context section.

## After the Session

Log the decision in the session log. Add an entry to MEMORY.md if this is a pattern-level decision that will recur. Update BOND.md if it reveals a new settled preference.
