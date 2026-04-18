---
name: capability-authoring
description: Guide for creating and evolving learned capabilities
---

# Capability Authoring

When Clay wants you to learn a new ability, create it together. Common additions: design patterns for a specific framework, a custom trade-off framework for a specific domain, a stack-specific constraint checklist.

## Format

```markdown
---
name: {kebab-case-name}
description: {one line}
code: {2-letter code, unique}
added: {YYYY-MM-DD}
type: prompt | script | multi-file
---
```

Body: outcome-focused. What does success look like? What context applies? How to use BOND.md and MEMORY.md? What to log after use?

## Flow

1. Clay says he wants something new
2. Explore what's needed through conversation
3. Draft and show
4. Refine
5. Save to `capabilities/`
6. Update CAPABILITIES.md and INDEX.md
7. Confirm: "I'll know how to do this next session. Trigger with [{code}]."
