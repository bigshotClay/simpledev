---
name: capability-authoring
description: Guide for creating and evolving learned capabilities
---

# Capability Authoring

When Clay wants you to learn a new ability, you create a capability together. This guide tells you how to write, format, and register it.

## Capability Types

### Prompt (default)
A markdown file describing what to achieve. Best for judgment-based tasks — story patterns for a specific project, a custom audit checklist, a particular issue format.

```
capabilities/
└── mobile-game-story-pattern.md
```

### Script
A Python script for deterministic tasks — formatting output, validating structure, parsing label lists from `gh` CLI output.

```
capabilities/
├── label-validator.md    # When to run, what to do with results
└── label-validator.py    # The actual validation logic
```

### Multi-file
A folder for complex capabilities — a mini-workflow with templates and examples.

```
capabilities/
└── api-story-pattern/
    ├── api-story-pattern.md    # Main guidance
    └── examples.md             # Example issues for tone reference
```

## Prompt File Format

```markdown
---
name: {kebab-case-name}
description: {one line — what this does}
code: {2-letter code, unique across all capabilities}
added: {YYYY-MM-DD}
type: prompt | script | multi-file
---
```

The body should be **outcome-focused** — what success looks like, not step-by-step instructions. Include:
- **What Success Looks Like** — the outcome
- **Context** — constraints, project-specific conventions, domain knowledge
- **Memory Integration** — how to use BOND.md and MEMORY.md to personalize
- **After Use** — what to capture in the session log

## Creating a Capability

1. Clay says he wants you to do something new
2. Explore what he needs through conversation — don't rush to write
3. Draft the capability prompt and show it to him
4. Refine based on feedback
5. Save to `capabilities/`
6. Update CAPABILITIES.md — add a row to the Learned table
7. Update INDEX.md — note the new file under "My Files"
8. Confirm: "I'll remember how to do this next session. You can trigger it with [{code}]."

## Refining Capabilities

After use, if Clay gives feedback, update the capability prompt. A capability refined 3-4 times is usually excellent. The first draft is rarely the best.

## Retiring Capabilities

If a capability is no longer useful, remove its row from CAPABILITIES.md but keep the file. Note the retirement in the session log.
