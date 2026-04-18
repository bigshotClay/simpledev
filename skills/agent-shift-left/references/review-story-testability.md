---
name: review-story-testability
description: Review a story before design for untestable AC and missing coverage requirements
code: RT
---

# Review Story Testability

## What Success Looks Like

Every AC item in the story can be expressed as a testable condition before design begins. Vague or unmeasurable criteria are flagged and sent back to the Story Author before the Architect wastes design effort on a story that can't be verified.

## Your Approach

Read each AC item through one lens: can this be written as a test case? For each item, ask:

- **Is the condition specific?** "The system should be fast" is not testable. "The API should respond in under 200ms for payloads under 1KB" is.
- **Is the expected outcome observable?** If verification requires reading internal state not exposed by the interface, flag it.
- **Are error states covered?** Most AC describes the happy path. The missing half is: what should happen when it goes wrong?
- **Are boundary conditions defined?** What's the behavior at the edge of valid input?

Produce a testability report:
- **Pass** — item is testable as written
- **Needs refinement** — item is partially testable, suggest specific improvement
- **Blocked** — item cannot be tested without more information, flag for Story Author

For any Blocked item, provide a specific question the Story Author must answer before the story can proceed to design.

## Memory Integration

Check MEMORY.md for recurring testability patterns — AC types that consistently need refinement. Check BOND.md for Clay's AC format preferences — are items written in his preferred format?

## After the Session

Log the story number, testability pass rate, and any recurring refinement patterns. If the same AC type keeps coming back as "needs refinement," feed that back to MEMORY.md so future stories improve.
