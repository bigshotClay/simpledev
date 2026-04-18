# Prompt Craft Analysis — shift-left-dev

**Scanner:** PromptCraftBot
**Date:** 2026-04-18
**Skill path:** /Users/clay/Development/simpledev/skills/shift-left-dev

---

## Assessment

**Skill type:** Complex multi-stage workflow with branching, subagent orchestration, loop iteration, and both interactive and headless execution modes. This is the most context-demanding category of skill — it requires the executing agent to hold process state, make routing decisions, and communicate appropriately across two different execution modes.

**Overview quality:** Good. The Overview is 9 lines and covers the mission, the agents being orchestrated, the loop invariant, and the workflow's position in a larger pipeline. The loop invariant ("No PR ships until...") is especially well-placed here — it tells the agent what "done" means before it reads a single stage instruction. The workflow position note (requires Architect and Sentinel artifacts) closes a gap that would otherwise require reading to discover. No excess or philosophical padding.

**Progressive disclosure:** Properly implemented. The SKILL.md is 82 lines with a 7-line routing table; all stage logic lives in `references/01-05-*.md`. The references are loaded on demand with explicit `load references/XX-stage.md` instructions at transition points. No content belongs in SKILL.md that isn't there, and nothing is inline that belongs in references.

**Overall synthesis:** The skill is well-crafted and avoids the most common anti-patterns for complex orchestration workflows. The stage reference files each have a "What Success Looks Like" orientation block, config headers, and explicit progression conditions — the prompt health picture is strong. The main issues are two missing progression condition blocks (Stages 1–4 lack formal completion checklists matching Stage 5's format) and one moderate self-containment risk in Stage 2's re-entry handling.

---

## Prompt Health Summary

The pre-pass reports 0 stage prompt `.md` files at skill root — all stage content lives in `references/`. These files function as stage prompts and are evaluated here as such.

| File | Config Header | Progression Conditions | Self-Contained |
|------|--------------|----------------------|----------------|
| references/01-entry-gate.md | Yes (line 8) | Partial — implicit (routes to Stage 2 or halts, no checklist) | Yes |
| references/02-development.md | Yes (line 8) | Partial — implicit (routes to Stage 3 on PR open) | Partial — re-entry context depends on SKILL.md state vars |
| references/03-coverage-gate.md | Yes (line 9) | Partial — implicit (routes to Stage 4 or loops) | Yes |
| references/04-review.md | Yes (line 8) | Partial — implicit (routes to Stage 5 or loops) | Yes |
| references/05-merge-close.md | Yes (line 8) | Yes — explicit checklist at end | Yes |

**Summary:** 5/5 have config headers. 1/5 has an explicit completion checklist; 4/5 rely on implicit routing as their only completion signal.

---

## Key Findings

### MEDIUM — references/01-entry-gate.md, 03-coverage-gate.md, 04-review.md: Missing explicit progression condition blocks

**Affected files:** `references/01-entry-gate.md`, `references/03-coverage-gate.md`, `references/04-review.md`
**Lines:** End-of-file sections

**What's wrong:** Stages 1, 3, and 4 end with routing logic (route to next stage, or halt/loop) but have no explicit "Stage Complete When" checklist. Stage 5 (`references/05-merge-close.md`) has a well-formed checklist that makes completion unambiguous. The other three stages rely on the routing instructions doubling as progression conditions, which works for the happy path but leaves the agent without a clear framework for partial or edge-case completion states.

**Why it matters:** In a multi-loop workflow, the executing agent may encounter edge cases mid-stage — a script that partially succeeds, a subagent return that's ambiguous, or a state where one branch condition was met but a cleanup step wasn't. Without an explicit checklist, the agent has no anchor for "did I actually finish this stage?" in those cases. The asymmetry with Stage 5's checklist also suggests these were left incomplete by design rather than deliberately omitted.

**How to fix:** Add a `## Stage Complete When` section to each of the three files, following Stage 5's format. For Stage 1: pass result received, warnings emitted if present, `02-development.md` loaded. For Stage 3: coverage result obtained, threshold decision made, either `04-review.md` loaded or Sentinel invoked and Stage 2 re-entry initiated. For Stage 4: shadow check run, either `05-merge-close.md` loaded or Sentinel invoked and Stage 2 re-entry initiated.

---

### MEDIUM — references/02-development.md: Partial self-containment risk on loop re-entry

**Affected file:** `references/02-development.md`
**Lines:** 23–31

**What's wrong:** The re-entry block references `{loop_count}`, `{pr}`, and "what changed in the test plan" without defining where these come from. An agent reading this file in a compacted context would know to include re-entry context in the Forge brief but wouldn't know the values to use if SKILL.md's state initialization section has been compacted away.

**Why it matters:** Context compaction in long-running workflows is a real risk. The development stage is the most frequently re-entered stage (it loops back from both Stage 3 and Stage 4). If the context window compacts SKILL.md during loop iteration 2 or 3, the agent must reconstruct state from the stage file alone. The current file tells the agent to carry forward `{loop_count}` and `{pr}` but doesn't tell it where to find them if not already set.

**How to fix:** Add a one-sentence note in the re-entry block: "If `{loop_count}` or `{pr}` are not in context, restore from `{project-root}/planning/.shift-left-state-{n}.json` before briefing Forge." This is a self-containment anchor, not new logic — the state file mechanism already exists in SKILL.md.

---

### LOW — SKILL.md line 59: Prose routing instruction mixed with transition logic

**Affected file:** `SKILL.md`
**Line:** 59

**What's wrong:** The sentence "On every loop-back to Stage 2, carry forward the re-entry reason, what changed in the test plan, the current PR number, and the incremented loop iteration count — Forge needs this to restart correctly." appears in the Stages section prose, after the routing table. This instruction is effectively duplicated in `references/02-development.md` (line 23–31), though with more detail.

**Why it matters:** The duplication is mild — the SKILL.md version is a brief summary and the stage file version is the operational instruction. It's not confusion-inducing. But the trailing sentence in the Stages section reads as an annotation on the table rather than a standalone instruction, which slightly undercuts the clean table-based routing design.

**How to fix:** Remove the sentence from SKILL.md line 59 and trust `references/02-development.md` to carry this instruction. Alternatively, keep it as a deliberate summary but tighten to: "Loop-back to Stage 2 always carries the re-entry reason, changed test plan context, PR number, and incremented loop count."

---

### LOW — references/03-coverage-gate.md line 47: Implicit tool scoping condition for diff-cover

**Affected file:** `references/03-coverage-gate.md`
**Line:** 47

**What's wrong:** The diff-cover fallback is conditionally scoped — "Only applicable when `{tool}` is `pytest-cov` or `jacoco`" — but this condition appears mid-paragraph, after the instruction to "check for legacy coverage debt." An agent skimming the section could invoke diff-cover for a Go or custom tool before reading the scoping condition.

**Why it matters:** The consequence is a failed diff-cover invocation (diff-cover requires Cobertura XML which Go doesn't produce), which would interrupt the stage with an unexpected failure that the halted/failed output contract doesn't cover. It's low severity because the instruction is clear when read carefully.

**How to fix:** Move the scoping condition to the beginning of the diff-cover step: "**If `{tool}` is `pytest-cov` or `jacoco`** (these produce Cobertura XML; skip for Go, Ruby, and custom tools):" as a leading conditional before the detail.

---

## Strengths

**Overview is correctly calibrated.** The 9-line Overview for a complex orchestration skill is appropriately sized. It establishes the mission, names the three agents being coordinated, states the loop invariant, and anchors the workflow's position in a pipeline — all in direct, non-padded language. This is the right amount of context for a complex workflow.

**"What Success Looks Like" in every stage.** Each reference file opens with a 1-2 sentence outcome statement before procedural steps. This is exactly the right pattern for informed execution — the agent knows what it's producing before it reads how to produce it.

**Config headers are consistent.** All five reference files use the same config block (`{communication_language}`, markdown formatting). This is correct, consistent, and follows the SKILL.md standard.

**Routing signals are explicit and testable.** Stage 4's routing on shadow file existence (`ls {project-root}/planning/shadows/issue-{n}-*.md`) is an elegant design — it makes verdict routing a filesystem check rather than report parsing. The explanation "this is the routing signal, no report reading required" is a good example of design rationale that prevents an agent from over-engineering the step.

**Stage 5 is the completion-condition gold standard.** The `## Stage Complete When` checklist in `references/05-merge-close.md` is specific, testable, and handles the post-merge partial-failure case explicitly. The other stages should match this pattern.

**Loop iteration cap and headless/interactive dual-mode handling** are thorough without being verbose. Both modes are handled at every exit point with consistent JSON schema. The loop cap reasoning ("Review Gauntlet findings, then resume") gives the user an actionable next step rather than just a failure notice.

**Zero token waste identified.** No defensive padding, meta-explanation, filler phrases, or redundant instructions were found across any of the five stage files or SKILL.md.
