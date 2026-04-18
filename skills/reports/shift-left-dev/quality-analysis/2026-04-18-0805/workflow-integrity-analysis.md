# Workflow Integrity Analysis — shift-left-dev

**Scanner:** WorkflowIntegrityBot
**Skill path:** `/Users/clay/Development/simpledev/skills/shift-left-dev`
**Date:** 2026-04-18

---

## Assessment

`shift-left-dev` is a structurally sound complex workflow with a well-organized five-stage progression. The SKILL.md blueprint and its five stage prompt files are fully aligned — every referenced stage exists, every stage chains explicitly to the next, and all progression conditions are testable. The pre-pass scanner raised two critical flags for missing stage files (`01-entry-gate.md`, `02-development.md`), but this was a false alarm: both files exist under `references/`, not at the skill root. The skill is build-complete with no template artifacts and strong headless/interactive parity throughout.

---

## Key Findings

### MEDIUM — Prepass scanner mismatch (documentation / tooling concern)

**File:** `workflow-integrity-prepass.json` (pre-pass scanner output)
**Issue:** The pre-pass scanner flagged `01-entry-gate.md` and `02-development.md` as missing (`category: missing-stage`, `severity: critical`). Both files exist at `references/01-entry-gate.md` and `references/02-development.md`. SKILL.md consistently references stages with the `references/` prefix (e.g., "load `references/01-entry-gate.md`"), but the prepass script appears to search for stage files only at the skill root. This is a scanner limitation, not a skill defect. However, it means the pre-pass will always report false critical failures for this skill pattern, which erodes trust in prepass output.

**Fix:** Update `prepass-workflow-integrity.py` to resolve stage references relative to their declared path prefix, not always from the skill root. No change needed to the skill itself.

---

### LOW — Stage table in SKILL.md lists only 2 of 5 stages inline, the rest are implicit

**File:** `SKILL.md`, line 52–58
**Issue:** The Stages table lists all five stages correctly by name. SKILL.md explicitly instructs to load stage files for Stages 1 and 2 by name (`references/01-entry-gate.md`, `references/02-development.md`) but references Stages 3–5 only generically ("Load the stage file for that stage number, e.g., `references/02-development.md`"). This is functional — the instruction is clear — but creates a slight inconsistency between the two explicitly-named stages and the three implicitly-named ones.

**Fix (optional):** Either name all five stage files explicitly in SKILL.md, or remove the explicit names for Stages 1–2 and rely entirely on the generic instruction. The current mixed approach isn't a runtime problem but may confuse future editors.

---

### LOW — `{project-root}` is an unresolved config variable with no explicit resolution step

**File:** `SKILL.md`, line 20; `references/01-entry-gate.md`, line 18; `references/02-development.md`, line 19; `references/03-coverage-gate.md`, line 19; `references/04-review.md`, line 16; `references/05-merge-close.md`, line 16
**Issue:** `{project-root}` is used throughout as a config variable, but the On Activation section does not document where this value comes from. The config load step (`_bmad/config.yaml`) presumably provides it, but that assumption is implicit. If the config file does not define `project-root`, the variable will be silently unresolved in all shell commands and file paths.

**Fix:** Add a sentence in On Activation: after loading config, assert that `{project-root}` is set (either from config or by resolving to the repository root using `git rev-parse --show-toplevel`). Surface a clear error if it is absent rather than letting downstream commands fail with opaque path errors.

---

## Strengths

**Correct workflow type detection.** SKILL.md is unambiguously a complex workflow: it has a routing table, five numbered stage files in `references/`, explicit progression conditions in every stage, and a loop-back mechanism with a convergence cap. No type mismatch.

**Complete stage file set.** All five referenced stages exist: `01-entry-gate.md`, `02-development.md`, `03-coverage-gate.md`, `04-review.md`, `05-merge-close.md`. No orphaned or missing stage files.

**Explicit and testable progression conditions.** Every stage specifies exactly when to advance. Examples: Stage 1 on script `{"status": "pass"}`; Stage 3 on `coverage_pct >= threshold`; Stage 4 on absence of shadow file. None use vague language like "when ready."

**Strong headless/interactive parity.** Every halt condition in every stage provides both a headless JSON emission and an interactive human-readable message. The headless output contract is fully specified in SKILL.md and consistently honored across all five stages.

**No template artifacts.** No orphaned `{if-complex-workflow}`, `{if-simple-workflow}`, `{displayName}`, or other build-time placeholders anywhere in the skill.

**Config header present in all stage prompts.** Every stage file opens with `> Config: Use {communication_language} for all output.` The On Activation section loads config and sets a default language. Config integration is complete.

**Naming conventions correct.** Folder name `shift-left-dev` matches the `name` field in SKILL.md frontmatter. Stage files use numbered kebab-case prefixes (`01-entry-gate.md` … `05-merge-close.md`) with descriptive names and sequential numbering with no gaps.

**Frontmatter is clean.** Only `name` and `description` present. Description follows the two-part format (summary + trigger clause with quoted phrases). Trigger phrases are specific and conservative: `'start development'`, `'implement issue'`, `'run the dev loop'`.

**Loop state management is thorough.** The skill writes state on every transition, supports auto-resume, enforces a loop cap at iteration 3, and deletes the state file on successful completion. This is robust handling for a long-running multi-agent loop.

**Final stage has explicit completion criteria.** `05-merge-close.md` ends with a checklist of four specific conditions that must all be true before the stage is considered complete — the most rigorous completion definition in the skill.
