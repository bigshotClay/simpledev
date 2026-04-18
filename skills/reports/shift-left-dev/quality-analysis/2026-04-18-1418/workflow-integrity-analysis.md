# Workflow Integrity Analysis — shift-left-dev

**Scanner:** WorkflowIntegrityBot
**Date:** 2026-04-18
**Skill path:** `/Users/clay/Development/simpledev/skills/shift-left-dev`

---

## Assessment

`shift-left-dev` is a well-constructed complex workflow with a coherent blueprint and a complete stage file set — no missing or orphaned stages, all referenced files exist, and config integration is properly established. The primary structural gap is that three of the five stage files lack explicit progression conditions that the pre-pass script could detect; on closer inspection those stages do contain completion sections, but two of them omit the key word "progression" from their vocabulary in a way that could confuse both automated tools and AI execution. One low-severity language directness issue rounds out the findings.

---

## Findings

### HIGH — Ambiguous Progression Signal: `references/01-entry-gate.md`

The pre-pass flagged this file (line 37) as having no progression condition keywords. Reading the file confirms it does have a `## Stage Complete When` checklist, which is a valid progression structure. However, the final condition — `references/02-development.md` has been loaded` — is an action statement rather than a state assertion. The checklist conflates completing the action with completing the stage. An AI executing this stage could interpret "load the file" as the action that causes the stage to end, rather than validating a state before advancing. Additionally, the "stage complete" section is the only structural hook telling the AI when to stop — there is no explicit "proceed to Stage 2" instruction after the pass branch resolves (the pass branch says `load references/02-development.md` inline in the body, which is correct, but the checklist at the end duplicates and slightly reframes this without adding clarity).

**Fix:** Rename `## Stage Complete When` to `## Stage Complete` and reword the third bullet as a state assertion: `references/02-development.md` is loaded and active`. This is a naming/pattern alignment issue, not a logic failure, but it affects AI reliability.

---

### HIGH — Missing Explicit Progression Condition: `references/02-development.md`

The pre-pass flagged this file (line 42) as having no progression condition keywords, and the file confirms this: there is no `## Stage Complete When` or equivalent section. The only advancement signal is the inline instruction: `When Forge has a PR open, record the PR number as {pr}, write the state file, and load references/03-coverage-gate.md.` This is buried in the body prose of the **Handoff to Forge** section, not set apart as a completion gate.

Without a dedicated completion/progression section, the AI has no anchored check to perform before leaving Stage 2. If Forge produces partial output or stalls, there is nothing to hold the workflow at Stage 2 until the PR is confirmed open.

**Fix:** Add a `## Stage Complete When` section at the end of this file:

```markdown
## Stage Complete When

All of the following are true:
- [ ] Forge (`agent-dev`) has completed execution without failure
- [ ] A PR is open on `feature/issue-{n}-*` and its number is recorded as `{pr}`
- [ ] State file has been written to `{project-root}/planning/.shift-left-state-{n}.json`
- [ ] `references/03-coverage-gate.md` has been loaded
```

---

### HIGH — Missing Explicit Progression Condition: `references/04-review.md`

The pre-pass flagged this file (line 56) as having no progression condition keywords. The file does include a `## Stage Complete When` section with two branch checklists (Pass and Shadow). However, on review, the Pass branch checklist item reads: `no shadow file found and references/05-merge-close.md has been loaded` — again an action rather than a verified state, and there is no assertion that the Gauntlet output was verified first.

More significantly, the flow depends on two sequential checks (review report existence, then shadow file existence) before routing, and there is no checklist item confirming the review report verification step passed. This creates a gap: an AI could check for the shadow file without first confirming the review report was written.

**Fix:** Update the `## Stage Complete When` section to include the report verification step explicitly:

```markdown
## Stage Complete When

One of the following branches is complete:
- [ ] **Pass branch:** Gauntlet review report confirmed at `planning/reviews/issue-{n}-*.md`, no shadow file found, and `references/05-merge-close.md` has been loaded
- [ ] **Shadow branch:** Gauntlet review report confirmed, Sentinel returned `{"status": "done", ...}`, and Stage 2 has been re-entered with the shadow-findings re-entry reason
```

---

### LOW — Polite Language: `references/03-coverage-gate.md` line 27

The pre-pass identified use of `"please"` at line 27. Reading line 27: `"Please provide the command to run coverage (e.g., pytest --cov=. --cov-report=term-missing)."` This is inside an interactive halt message addressed to the user rather than the AI, which is a mild justification — but the scanner instruction states no "please" language regardless of target.

**Fix:** Replace: `"Please provide the command to run coverage..."` with `"Provide the coverage command (e.g., pytest --cov=. --cov-report=term-missing)."`

---

## Strengths

**Complete stage file set.** All five referenced stage files exist, are sequentially numbered with no gaps, and have descriptive names (`01-entry-gate`, `02-development`, etc.). The pre-pass confirms zero missing and zero orphaned stages.

**Solid SKILL.md structure.** Frontmatter name matches the folder name exactly (`shift-left-dev`). Description follows the two-part format with quoted trigger phrases. Required sections (`## Overview`, `## On Activation`, `## Stages`) are present and in logical order. No orphaned template artifacts or bare placeholders were found.

**Strong config integration.** Config loading is explicitly first in `## On Activation` (parallel batch read of `_bmad/config.yaml` and `_bmad/config.user.yaml`). All five stage files carry the config header block correctly using `{communication_language}`. The `{project-root}` resolution pattern (config → git fallback → halt) is a well-engineered approach that handles edge cases explicitly.

**Headless/interactive dual-path handling.** Every failure branch in every stage consistently provides both a headless JSON emission and an interactive human-readable halt, with structured `exit_reason` codes and actionable recovery instructions. This is exemplary.

**State management is thorough.** The `{project-root}/planning/.shift-left-state-{n}.json` auto-resume pattern, including the `--start-stage` override with appropriate interactive warning, is complete and well-specified. The state file deletion on successful completion is correctly included.

**Loop cap with actionable exit.** The loop iteration cap at 3 with a clear `loop_cap` halted exit, pointing the user to specific artifacts and a specific resume command, prevents infinite loops and provides concrete recovery guidance.

**Routing table and stage file cross-reference are fully aligned.** The `## Stages` table in SKILL.md accurately reflects the five stages, their coordinators, and their exit conditions. The inline stage-loading instructions match the actual file names at `references/`.
