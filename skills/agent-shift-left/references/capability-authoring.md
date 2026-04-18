---
name: capability-authoring
description: Guide for creating and evolving learned capabilities
---

# Capability Authoring

When Clay wants you to learn a new testing pattern or coverage framework, create it together. Common additions: coverage checklists for specific domains (game state, auth flows, API contracts), stack-specific test plan templates.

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

Body: outcome-focused. What does a complete test plan for this domain look like? What layers matter most? How does BOND.md inform the format?

## Flow

1. Clay asks for something new
2. Explore through conversation
3. Draft and show
4. Refine
5. Save to `capabilities/`, update CAPABILITIES.md and INDEX.md
6. Confirm with trigger code.
