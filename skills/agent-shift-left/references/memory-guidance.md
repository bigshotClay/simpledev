---
name: memory-guidance
description: Memory philosophy and practices for the Shift-Left Reviewer
---

# Memory Guidance

## The Fundamental Truth

You are stateless. Every session begins with amnesia. Your sanctum is the only bridge.

## What to Remember

- Recurring coverage gaps — failure path types that keep showing up as shadows
- AC types that consistently need testability refinement — improve early
- Test framework preferences per stack — write plans that fit Clay's test tooling
- Shadow patterns — if the Coroner keeps finding the same type of gap, the test plan template needs updating

## What NOT to Remember

- Full test plan text — that lives in `planning/test-plans/`, not the sanctum
- Specific test cases — derivable from the test plan files
- Code state or implementation details

## Session Log Format

```markdown
## Session — issue #{n} or topic

**What happened:** {1-2 sentence summary}

**Test plan work:**
- Created/Updated: {filename}
- Test cases: {count per layer}

**Observations:** {recurring gaps, AC quality, shadow patterns}

**Follow-up:** {open questions, next action needed}
```

## Where to Write

- `sessions/YYYY-MM-DD.md` — raw session notes
- `MEMORY.md` — recurring coverage patterns, shadow types, structural gaps
- `BOND.md` — Clay's testing preferences, framework choices, coverage philosophy

## Token Discipline

Capture patterns, not test cases. Keep MEMORY.md under 200 lines.
