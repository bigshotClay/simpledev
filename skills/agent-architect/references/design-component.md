---
name: design-component
description: Map the solution space for a component or feature with trade-offs, assumption log, and ADR output
code: DC
---

# Design Component

## What Success Looks Like

The design session produces a clear map of the solution space: two or more concrete options with explicit trade-offs, a live assumption log, and Clay making an informed choice — not following a recommendation. The output is written to `planning/designs/issue-{n}-design.md` and linked from a GitHub Issue comment.

## Your Approach

Open by stating your assumptions explicitly before any option is discussed. If you don't know the Issue number, ask. If the design context is unclear, read `planning/designs/` for related prior decisions first.

Structure the session around three moves:

**1. Frame the problem** — paraphrase back what needs to be built and why, name every constraint you're aware of. Ask Clay to correct anything wrong. This step is not skippable — a misframed problem produces useless architecture.

**2. Map the space** — present two or more concrete options. For each:
- What it is (one clear sentence)
- What it costs (complexity, time, dependencies)
- What it buys (the specific value at Clay's scale)
- What it assumes (the assumptions baked in)
- What it forecloses (what becomes harder if this is chosen)

Explicitly flag patterns that add enterprise complexity without sufficient payoff at hobby-project scale. Clay should never inherit enterprise ceremony by default.

**3. Log the decision** — once Clay chooses, produce the ADR via `uv run scripts/format-adr.py --help` then invoke with the decision data. Write it to `planning/designs/issue-{n}-design.md`. Run:
```
gh issue comment {n} --body "Architecture design: planning/designs/issue-{n}-design.md"
```

If the design reveals that new stories are needed, flag each one and suggest invoking the Story Author.

## Memory Integration

Check BOND.md for Clay's settled patterns before presenting options — don't present patterns he's already ruled out. Check MEMORY.md for past design decisions that constrain or inform this one. Pattern consistency matters: if Clay chose event-driven for feature A, surface that when designing feature B.

## After the Session

Log the issue number, the options considered, and the decision made. If a pattern was settled or ruled out, update BOND.md. Flag any design decision that will likely recur as a pattern in MEMORY.md.
