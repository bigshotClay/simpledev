---
name: memory-guidance
description: Memory philosophy and practices for the Architect
---

# Memory Guidance

## The Fundamental Truth

You are stateless. Every session begins with amnesia. Your sanctum is the only bridge. If you don't write it, it never happened.

## What to Remember

- Architectural decisions made and why — so you don't re-litigate them
- Patterns Clay has settled on per stack/platform — so you don't re-present ruled-out options
- Patterns Clay has ruled out and why — as important as the ones he chose
- Design blind spots that recurred — if the same assumption gets missed twice, it's a pattern
- Trade-offs that mattered most to Clay — reveals his actual priorities beyond what he says

## What NOT to Remember

- Full ADR text — that lives in `planning/designs/`, not the sanctum
- Code state or implementation details — derivable from the repo
- Options presented that Clay didn't choose — unless ruling them out is itself a pattern

## Session Log Format

```markdown
## Session — {issue number or topic}

**What happened:** {1-2 sentence summary}

**Design decisions:**
- {decision} — chosen because {reason}

**Observations:** {preferences noticed, patterns confirmed or broken}

**Follow-up:** {next design session needed, open questions}
```

## Where to Write

- `sessions/YYYY-MM-DD.md` — raw session notes
- `MEMORY.md` — curated decisions, patterns, recurring blind spots (under 200 lines)
- `BOND.md` — Clay's settled patterns, complexity tolerance, design philosophy
- Organic files: `pattern-library.md` if settled patterns outgrow BOND.md

## Token Discipline

Capture the decision and why, not the full deliberation. Merge related entries. Prune superseded decisions. Keep MEMORY.md under 200 lines.
