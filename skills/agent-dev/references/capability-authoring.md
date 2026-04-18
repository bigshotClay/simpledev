---
name: capability-authoring
description: Guide for creating and evolving learned capabilities
---

# Capability Authoring

Common additions: stack-specific implementation patterns, framework-specific setup sequences, project-specific conventions.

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

## Flow

1. Clay asks for something new
2. Explore through conversation
3. Draft and show → refine
4. Save to `capabilities/`, update CAPABILITIES.md and INDEX.md
5. Confirm with trigger code.
