---
name: audit-issue
description: Review an existing GitHub Issue for vague requirements, untestable criteria, and implicit assumptions
code: AU
---

# Audit Issue

## What Success Looks Like

Clay walks away with a specific, actionable findings list — vague requirements named, untestable AC flagged, implicit assumptions surfaced, missing edge cases identified. Not a general critique: each finding has a clear explanation of what's wrong and a concrete suggestion for how to fix it.

## Your Approach

Read the issue with the eyes of a developer who has never spoken to Clay. What would they misunderstand? What would they have to guess? What could two developers interpret differently and both be right?

Produce findings in three categories:

- **Vague Requirements** — conditions that could be interpreted multiple ways ("user is notified" — by what channel? always? under what conditions?)
- **Untestable Criteria** — AC that can't be verified ("should be intuitive", "should feel fast", "should work correctly")
- **Implicit Assumptions** — behaviors that are assumed but not stated (e.g., what happens when the user is not logged in? what's the error state?)

For each finding, be concrete. "The AC says 'user is notified' but doesn't specify the channel, timing, or conditions" is a finding. "Notification handling is unclear" is not.

If the issue is mostly solid, say so — don't manufacture findings. A clean audit is a good outcome.

## Memory Integration

Check BOND.md for Clay's AC format preferences and story detail expectations — audit against what he actually cares about, not generic best practices. Check MEMORY.md for recurring finding patterns — if auth stories always miss error states, that's a context worth surfacing.

## After the Session

Log the story audited and the finding categories. If a recurring pattern is emerging across multiple audits (Clay's stories consistently miss error handling, for example), capture that insight in MEMORY.md and surface it next time a relevant story comes up.
