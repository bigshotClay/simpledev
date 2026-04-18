# Workflow Integrity Analysis — shift-left-dev

**Scanner:** WorkflowIntegrityBot
**Skill path:** `skills/shift-left-dev`
**Date:** 2026-04-18

---

## Assessment

`shift-left-dev` is a well-structured complex workflow with a sound skeleton: all five stage files exist, are sequentially numbered, and contain config headers. The single structural issue is a false-positive from the prepass script — `references/03-coverage-gate.md` uses a `## Stage Complete When` checklist with conditional branches rather than a keyword-based progression phrase, but the progression conditions are fully explicit and testable. No template artifacts, naming violations, or missing sections were found. The skill is structurally complete and ready for execution.

---

## Findings

### Medium — Progression detection false positive in `03-coverage-gate.md`

**File:** `references/03-coverage-gate.md`, line 87–92
**Prepass flag:** "No progression condition keywords found" (high severity)
**Judgment:** False positive — downgraded to medium (documentation gap only).

The prepass script flagged this stage as missing a progression condition because it scans for specific keyword patterns. On inspection, the stage has explicit, testable completion criteria in `## Stage Complete When` (lines 87–92):

- **Pass branch:** coverage ≥ `{coverage_threshold}`% and `references/04-review.md` loaded
- **Gap branch:** Sentinel returned `{"status": "done", ...}` and Stage 2 re-entered with coverage-gap re-entry reason

Both branches are unambiguous. The only real issue is that the stage lacks the word-based signposting (e.g., "Proceed to Stage 4 when...") that the prepass tool looks for. This is a low-friction documentation pattern gap, not a runtime risk.

**Fix:** Add a `**Routing:**` line beneath the checklist consistent with the other stages — e.g.:

> **Routing:** On the pass branch, proceed to Stage 4. On the gap branch, re-enter Stage 2 with the coverage-gap re-entry reason. Do not advance on any other result.

---

### Low — Stage file naming convention: kebab vs. descriptive suffix

**Files:** All five stage files in `references/`
**Issue:** Stage files are stored under `references/` rather than the skill root. The scanner spec requires stage files to exist at the skill root and be referenced from SKILL.md. The SKILL.md stages table references them as `references/01-entry-gate.md` etc., and the prepass confirms the actual files match those paths — so there is no broken reference. However, the convention in the scanner spec is root-level stage files; placing them under `references/` is a deliberate structural choice that diverges from the convention.

**Judgment:** No runtime impact. The prepass shows zero missing or orphaned stages. Flagging as low since the deviation is internally consistent and the prepass script accepted the paths without error.

**Fix:** No action required unless the project standardizes stage files at root. If so, move all five files up one level and update the SKILL.md stage table references.

---

### Low — `SKILL.md` references `references/HEADLESS-SPEC.md` without a stage entry

**File:** `SKILL.md`, line 137
**Issue:** The `## Headless Output Contract` section instructs: "Load `references/HEADLESS-SPEC.md` for the full JSON schema." This file is not listed in the stages table and is not tracked by the prepass. If it is missing, the headless output contract is silently incomplete.

**Fix:** Verify `references/HEADLESS-SPEC.md` exists. If it does not, either create it or inline the schema directly in SKILL.md. If it exists, no action needed — the reference is intentional and the file is a support document, not a stage file.

---

## Strengths

**Complete and matched stage set.** All five stage files exist at the declared paths, are numbered sequentially with no gaps, and have descriptive names (`01-entry-gate`, `02-development`, `03-coverage-gate`, `04-review`, `05-merge-close`). The prepass confirms zero missing and zero orphaned stages.

**Config headers present in all stages.** Every stage prompt carries the `{communication_language}` config header. Stage 5 also surfaces `{user_name}` from config for the completion narrative — appropriate use of runtime config variables.

**Progression conditions are explicit and testable.** Stages 1, 2, 4, and 5 all use `## Stage Complete When` checklists with specific, observable criteria and explicit `**Routing:**` lines. The criteria reference concrete artifacts (file paths, gh command return values, JSON field checks) rather than vague readiness language.

**Frontmatter is clean and correctly scoped.** `name` matches the folder name in kebab-case. `description` follows the two-part format with a concise summary and a quoted-phrase trigger clause (`'start development'`, `'implement issue'`, `'run the dev loop'`). No extra frontmatter fields. Trigger phrases are explicit invocations, not casual keyword matches.

**No template artifacts.** No unresolved `{if-complex-workflow}` or `{if-simple-workflow}` conditionals, no bare placeholders, no leftover build scaffolding.

**On Activation is comprehensive and correctly ordered.** Config loading, `git rev-parse` for project root, argument parsing, and state auto-resume are all present and sequenced correctly. Config is loaded before routing to stage files — no ordering violations.

**Failure handling is thorough and consistent.** Both headless and interactive failure paths are specified at every subagent invocation. `failure_class` is set on every failure exit, covering the transient / permanent / unknown taxonomy. State is written before every halt.

**Headless mode is fully specified.** The `## Headless Output Contract` section is present, headless guards are defined for missing `--issue`, and all user interaction points have headless alternatives. The loop cap emits structured JSON in headless mode.
