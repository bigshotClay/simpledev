# Prompt Craft Analysis — shift-left-dev

**Scanner:** PromptCraftBot
**Skill path:** `skills/shift-left-dev`
**Date:** 2026-04-18

---

## Assessment

**Skill type:** Complex, multi-stage workflow with subagent orchestration, branching loop logic, and both interactive and headless execution modes.

**Overview quality:** Present and well-formed. At 9 lines it lands within the ~10-12 sentence guideline for a skill of this complexity. It covers the mission (TDD loop from issue to merged PR), the loop invariant (coverage + Gauntlet gates), workflow position (runs after Architect and Sentinel pre-work), and the cast of agents (Forge, Sentinel, Gauntlet). All four elements recommended for complex orchestration skills are represented: what the skill does, domain framing (what the workflow is and what agents it sequences), design rationale (loop invariant explained), and contextual positioning. Nothing needs trimming.

**Progressive disclosure:** Well-executed. SKILL.md (149 lines, ~3 kT) serves as the conductor's handbook — it handles activation logic, argument parsing, state management, and stage routing, while all per-stage procedural detail lives in `references/01-entry-gate.md` through `references/05-merge-close.md`. HEADLESS-SPEC.md correctly holds the JSON schema detail. The Stages table functions as a clean routing table. Size is well within the multi-branch ~250-line guideline.

**Synthesis:** This is a well-crafted orchestration skill. SKILL.md establishes strong domain context and manages activation complexity (arguments, state, resume, loop cap) centrally, while each stage prompt is self-contained enough to survive context compaction. The primary craft issues are: stage reference files lack config headers (a consistent gap across all five), one structural repetition in the headless output specification across SKILL.md and HEADLESS-SPEC.md, and a minor over-specification in the Stages loop-back annotation. No critical failures.

---

## Prompt Health Summary

| File | Config Header | Progression Conditions | Self-Contained |
|------|:---:|:---:|:---:|
| `SKILL.md` | N/A | Yes (Stages table + loop cap) | N/A |
| `references/01-entry-gate.md` | Partial* | Yes | Yes |
| `references/02-development.md` | Partial* | Yes | Yes |
| `references/03-coverage-gate.md` | Partial* | Yes | Yes |
| `references/04-review.md` | Partial* | Yes | Yes |
| `references/05-merge-close.md` | Partial* | Yes | Yes |

*All five reference files use `> Config: Use {communication_language} for all output. Format responses as markdown.` — this covers language and format, but it is embedded as a blockquote rather than a structured YAML/config header block. It provides the functional value but may not be detected by automated tooling expecting a standard header.

**Pre-pass note:** The pre-pass reports `total_prompts: 0` because all stage files live in `references/` rather than at skill root. They function as stage prompts and are evaluated as such.

---

## Key Findings

### Medium — Redundant headless output specification across SKILL.md and HEADLESS-SPEC.md

**File:** `SKILL.md:135-137` and `references/HEADLESS-SPEC.md:1-86`

**What's wrong:** SKILL.md's `## Headless Output Contract` section (lines 135–137) provides a prose summary of the full JSON schema, while `HEADLESS-SPEC.md` holds the same contract in complete detail. The summary in SKILL.md adds: `emit {"status":"in_progress"...} at each stage transition` and `Stages 2 and 3 emit substep heartbeats` and `Terminal exits use status: success|halted|failed`. All of this is already specified in `HEADLESS-SPEC.md` with greater precision. This duplication means that if the schema changes, both locations must be updated — and any inconsistency between them will silently produce wrong behavior.

**Why it matters:** The prose summary is not adding load-bearing context that HEADLESS-SPEC.md doesn't already carry. It creates a maintenance seam.

**Fix:** Remove the summary prose from `SKILL.md:135-137` and replace the section with a single directive: `Load references/HEADLESS-SPEC.md for the full headless output contract.` The executing agent loads it on demand; the summary in SKILL.md is unnecessary duplication.

---

### Medium — Config headers use informal blockquote syntax rather than a structured header

**Files:** All five `references/*.md` stage files, line 8 each

**What's wrong:** Each stage file uses `> Config: Use {communication_language} for all output. Format responses as markdown.` as a blockquote. This is semantically clear to a human reader but is informal — it's not a dedicated config block, it's a prose instruction embedded in a blockquote. The pattern works in practice, but it's inconsistent with what "config header" means in the BMad quality framework (a structured section that formally establishes execution context), and it may not be detected by automated health scanners.

**Why it matters:** Low operational risk — the instruction is present and readable. Primary risk is tooling blind spots: the pre-pass correctly reports `prompts_with_config_header: 0` because the config header pattern is not recognized, meaning future automated checks will misreport health for this skill.

**Fix:** Standardize to a formal config block at the top of each stage file. A minimal consistent pattern:

```
## Config
- Language: `{communication_language}`
- Output format: markdown
```

Or if the project uses a YAML frontmatter convention for this, move it there. The blockquote form works but is not idiomatic.

---

### Low — Stages section loop-back annotation over-specifies what Forge "needs"

**File:** `SKILL.md:113`

**What's wrong:** The annotation below the Stages table states: "On every loop-back to Stage 2, carry forward the re-entry reason, what changed in the test plan, the current PR number, and the incremented loop iteration count — Forge needs this to restart correctly." The phrase "Forge needs this to restart correctly" is explanatory padding — the instructions already specify carrying forward the fields, and the context guards in `references/02-development.md` handle the restore path. Adding a justification for why the fields are needed is mildly useful context, but the phrasing is conversational and the rationale is self-evident from the procedure.

**Why it matters:** Minor verbosity only; does not affect execution. One sentence of low-value prose.

**Fix:** Trim to: "On every loop-back to Stage 2, carry forward the re-entry reason, what changed in the test plan, the current PR number, and the incremented loop iteration count." The "why Forge needs it" is evident.

---

### Low — Stage 5 post-merge documentation step lacks specificity and delegates judgment without a fallback frame

**File:** `references/05-merge-close.md:52-53`

**What's wrong:** The "Update project documentation" step reads: "update any GitHub-tracked progress artifacts for this issue: project board column, milestone progress, wiki progress log, or release notes draft. The specific artifacts are project-dependent; update whatever tracks work in progress for this project."

This is intentionally flexible, but it gives the agent no fallback frame for what to do when there are no tracked artifacts at all — should it skip silently, emit a soft notice, or log that no artifacts were found? The step currently says "update whatever tracks work in progress" without addressing the zero-artifact case.

**Why it matters:** In most real projects this is fine. But in a headless pipeline where this skill is unattended, silently doing nothing vs. silently failing are both acceptable but undefined — the agent will make a judgment call without criteria.

**Fix:** Add a single sentence: "If no GitHub-tracked artifacts are found for this project, skip this step and proceed." This closes the zero-case ambiguity without adding friction to the happy path.

---

### Note — Context Guards in each stage file are correctly placed for compaction survival

**Files:** `references/02-development.md:16-21`, `references/03-coverage-gate.md:16-19`, `references/04-review.md:16-19`, `references/05-merge-close.md:16-19`

Stages 2–5 each open with a Context Guard that restores state from the state file if named variables are absent from context. This is the correct pattern for a multi-stage skill where context compaction may drop SKILL.md's initialized variables. The guard is specific (names exact variables to check), actionable (provides the restore command), and handles the first-entry case gracefully (Stage 2 notes the state file won't exist on first entry — expected). This is well-crafted defensive design.

---

### Note — Read-avoidance guard in Stage 4 is good intelligence placement

**File:** `references/04-review.md:24`

The explicit instruction "Do not read the design doc, test plan, or PR diff yourself before delegating — the Gauntlet loads those artifacts directly" correctly prevents the orchestrator from doing work that belongs to the subagent. This is a clean intelligence placement boundary: the orchestrator passes references, the Gauntlet does the reading and reasoning. Worth preserving explicitly — removing it would likely cause the agent to load the artifacts redundantly.

---

## Strengths

**Overview establishes all four load-bearing elements.** The SKILL.md Overview (lines 9–16) covers mission, agent cast, loop invariant, and workflow position in 4 compact paragraphs. An executing agent reading only the Overview has the domain vocabulary and quality bar needed to make routing decisions even without reading the full procedure.

**Principles section is actionable and non-obvious.** The four Principles (lines 30–34) are not platitudes — each encodes a specific non-obvious constraint with a consequence ("Loop cap exists to prevent infinite regress, not to lower the quality bar"). These directly counter the most likely agent errors in a multi-loop workflow.

**Failure handling is exhaustive and consistent.** Every subagent call, script invocation, and tool operation has an explicit failure path with `failure_class` set and recovery instructions. The `transient | permanent | unknown` taxonomy is consistently applied across all five stages.

**Loop-back state management is precisely specified.** SKILL.md:113 specifies exactly what to carry forward on each Stage 2 re-entry and what to append to `{loop_history}` before incrementing — this prevents state drift across iterations, which is the most common failure mode in iterative orchestration workflows.

**Stage progression conditions are specific and testable.** Every stage file closes with a "Stage Complete When" checklist that names exact artifacts, exact return values, and exact routing decisions. None of the conditions are vague ("when done"). This is the correct pattern for multi-agent handoffs where the orchestrator must confirm completion before advancing.

**Progressive disclosure is cleanly implemented.** SKILL.md stays lean (149 lines) by delegating all stage procedural detail to references/ while retaining activation logic, routing, and context centrally. The Stages table at line 103 provides a routing map that is easy to parse.
