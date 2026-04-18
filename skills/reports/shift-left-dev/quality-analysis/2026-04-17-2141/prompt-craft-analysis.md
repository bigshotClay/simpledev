# Prompt Craft Analysis: shift-left-dev

**Scanner:** PromptCraftBot  
**Date:** 2026-04-17  
**Skill path:** skills/shift-left-dev

---

## Assessment

**Skill type:** Complex multi-stage workflow with agent orchestration, looping logic, and routing decisions. This type demands an Overview that establishes mental model and domain framing.

**Overview quality:** Strong. The Overview is 9 lines — well within the ~10-12 sentence ceiling. It establishes what the skill does (orchestrates TDD development loop), names the agents by alias (Forge, Sentinel, Gauntlet), defines the loop invariant (≥70% coverage, no Medium+ findings), and states the prerequisite workflow position. Theory of mind guidance is appropriately absent — this is an agent-to-agent orchestration skill, not a user-facing conversation. The Overview gives the executing agent exactly what it needs to route correctly and understand why the invariants exist.

**Progressive disclosure:** Excellent. SKILL.md is 35 lines / ~445 tokens and defers all stage detail to `references/0{n}-*.md` files. The Stages table functions as a clean routing table — condition-based routing (≥70%/pass vs. gap/shadows) is clearly expressed in the "Exits to" column. No stage procedure logic lives in SKILL.md.

**Synthesis:** This is a well-crafted orchestration skill. The SKILL.md is lean and highly contextual; the reference files carry the right level of procedural detail for each stage; and the overall architecture reflects good progressive disclosure discipline. The primary quality gap is the absence of config headers and formal progression conditions in the stage files — a structural pattern worth establishing, though the current files handle routing adequately within their own structure.

---

## Prompt Health Summary

| Metric | Value |
|--------|-------|
| Stage prompt files | 5 (all in references/) |
| Prompts with config header | 0 / 5 |
| Prompts with formal progression conditions | 0 / 5 — routing is handled inline via explicit conditional blocks |
| SKILL.md size | 35 lines / ~445 tokens (well within guidelines) |
| No-stage root prompt files (`*.md` at skill root) | 0 |
| Waste patterns detected by pre-pass | 0 |
| Back-references detected by pre-pass | 0 |

Note on progression: each stage file handles routing through explicit conditional blocks ("**All pass** → load…", "**≥70%** → load…", "**No Medium+ findings** → load…"). This serves the same purpose as formal progression conditions, but is structured as inline prose rather than a dedicated section. The scanner flags the absence of a formal structure, not missing routing logic.

---

## Key Findings

### MEDIUM — No config headers in stage reference files

**Files:** `references/01-entry-gate.md`, `references/02-development.md`, `references/03-coverage-gate.md`, `references/04-review.md`, `references/05-merge-close.md` (all five)

Each stage file has a front-matter header (`name`, `description`) but no config header establishing `{communication_language}` or output format context for the executing agent. The stage files load independently via `Load references/0{n}-*.md` calls — if SKILL.md is compacted out of context during a long loop iteration (coverage gap → re-entry → Gauntlet → re-entry is a realistic multi-pass scenario), the stage files have no anchor for communication language or format expectations.

**Fix:** Add a minimal config block to each stage file, e.g.:
```
> **Config:** Use `{communication_language}` for all output. Format responses as markdown.
```
This is a one-line addition per file — low friction, high resilience.

### LOW — `05-merge-close.md`: Hardcoded user name

**File:** `references/05-merge-close.md`, line 26

The instruction "Inform Clay that issue `{n}` is complete" hardcodes a specific user name. This is appropriate for a personal workflow tool, but if this skill is ever ported to another project or user, this line will silently produce wrong output.

**Fix:** Replace with `Inform the user that issue {n} is complete` or load the user name from config (`{user_name}` or similar). If this skill is intentionally personal and will never be ported, treat as a Note rather than a Low finding.

### NOTE — Self-containment: moderate risk in loop scenarios, not a defect

The stage files are designed to be loaded in sequence, and each file explicitly references the next stage to load. This is intentional design. However, in a multi-loop scenario (coverage gap triggers Stage 2 re-entry, then Gauntlet triggers another Stage 2 re-entry), the executing agent must carry forward loop-state context ("re-entry reason, what changed in the test plan, current PR number") across multiple stage loads.

The re-entry requirements are documented in `references/02-development.md` (the "If re-entering" block) and in SKILL.md's final instruction. These are two places — SKILL.md establishes the carry-forward requirement, and the development stage restates it. This is appropriate redundancy for a loop-back pattern, not token waste.

No action required; this is a structural observation.

### NOTE — No waste patterns, no back-references

The pre-pass detected 0 waste patterns and 0 back-references across all scanned files. No defensive padding ("make sure to…"), meta-explanation, or broken context references. The reference files are clean.

---

## Strengths

**SKILL.md routing table.** The Stages table (`#`, `Stage`, `Coordinates With`, `Exits to`) is the right instrument for a looping multi-agent workflow. It gives the executing agent a unified map of the state machine without burying it in prose. The exit conditions ("≥70% or Stage 2 (gap)", "pass or Stage 2 (shadows)") are concise and testable.

**Loop invariant as explicit contract.** Stating the loop invariant ("No PR ships until test coverage reaches ≥70% and the Gauntlet finds nothing above Low severity") in the Overview is well-placed. An executing agent that understands the invariant can enforce it even if routing logic is ambiguous — it knows what "done" means.

**Agent aliases consistently used.** Forge, Sentinel, and Gauntlet are introduced with their technical IDs in the Overview and used consistently across all stage files. This reduces the chance of confusion when multiple agent-invocation instructions appear in sequence.

**"What Success Looks Like" blocks.** Every stage file opens with a brief outcome statement before procedural steps. This is exactly the right pattern — the agent knows what it's trying to achieve before it reads how to do it. Outcome-first structure makes the stage files resilient to novel situations not covered by the procedure.

**Coverage gate uses a script for deterministic work.** `check-coverage.py` handles language detection and tool selection — deterministic logic that belongs in a script, not in a prompt. The stage file correctly delegates this to the script and uses its output. This is clean intelligence placement.

**Progression is explicit and conditional.** Despite the absence of formal "progression conditions" sections, every stage file closes with a binary routing decision (pass/fail or ≥threshold/<threshold) with a specific next action for each case. The routing is unambiguous.
