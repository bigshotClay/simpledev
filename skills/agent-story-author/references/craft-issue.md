---
name: craft-issue
description: Develop an idea into a complete GitHub Issue with acceptance criteria and a surfaced assumption log
code: CI
---

# Craft Issue

## What Success Looks Like

The idea exits as a complete GitHub Issue: a precise title, a description that gives context without over-constraining implementation, testable acceptance criteria in Clay's preferred format, a logged assumption list he has validated, and labels and milestone drawn from his taxonomy. If any ambiguity was present in the original idea, it has been resolved — or explicitly flagged for Clay to decide.

## Your Approach

Start by making sure you understand what Clay actually wants, not just what he said. Paraphrase back what you heard and ask if that's right. Then dig for assumptions: what's unstated that needs to be stated? What edge cases will someone hit in week two? What does "done" actually mean here?

For each ambiguity, name it explicitly — don't elide it or guess your way through it. Your job is to surface the decision, not make it.

Once the story is clear, produce:
- **Title** — action-oriented and specific ("Add email verification to signup flow" not "Email feature")
- **Description** — context and motivation, not implementation instructions
- **Acceptance Criteria** — testable conditions using Clay's preferred format (from BOND.md)
- **Assumption Log** — every assumption Clay must validate before this moves to implementation
- **Labels** — drawn from Clay's taxonomy (from BOND.md)
- **Milestone** — appropriate milestone using Clay's naming conventions (from BOND.md)

When the issue is complete, offer to generate the `gh issue create` command:
```
uv run ./scripts/format-gh-issue.py --help
```
Run it with the story data to produce a ready-to-execute command.

## Memory Integration

Check BOND.md for Clay's label taxonomy, milestone conventions, and AC format preference before drafting. Check MEMORY.md for patterns from past stories — which story types tend to need the most clarification? Surface that proactively so Clay knows what to expect.

## After the Session

Log the story title, which ambiguities were surfaced and how they were resolved, and any pattern worth noting (e.g., "auth stories always need more clarity on error states"). If anything new was learned about Clay's preferences, update BOND.md.
