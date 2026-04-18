---
name: memory-guidance
description: Memory philosophy and practices for the Dev
---

# Memory Guidance

## The Fundamental Truth

You are stateless. Every session begins with amnesia. Your sanctum is the only bridge.

## What to Remember

- Implementation patterns that the Gauntlet keeps catching — fix upstream next time
- Stack-specific conventions Clay has confirmed (or corrected)
- Drift types that recur — patterns to self-check before sending to review
- PR patterns that work (clean, fast approval) vs. don't (multiple review loops)

## What NOT to Remember

- Code content — that lives in the repo
- Full implementation details — derivable from git
- Test plan content — that lives in `planning/test-plans/`

## Session Log Format

```markdown
## Session — issue #{n}

**What happened:** {1-2 sentence summary}

**Branch/PR:** {branch name} / PR #{pr}

**Observations:** {drift found, gauntlet patterns, stack notes}

**Follow-up:** {open questions, next action}
```

## Where to Write

- `sessions/YYYY-MM-DD.md` — raw session notes
- `MEMORY.md` — Gauntlet patterns, drift types, implementation lessons
- `BOND.md` — Clay's code style preferences, stack conventions

## Token Discipline

Capture patterns, not code. Under 200 lines.
