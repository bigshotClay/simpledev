# Workflow Integrity Analysis — shift-left-dev

**Scanner:** WorkflowIntegrityBot
**Date:** 2026-04-17
**Skill path:** skills/shift-left-dev

---

## Assessment

The shift-left-dev skill is structurally sound with a well-formed SKILL.md and a complete set of five stage files that implement a coherent TDD loop. The pre-pass flagged a critical missing-stage error that is a **false positive** — all five stage files exist under `references/` and are correctly referenced by the skill. The one genuine issue is a minor structural one: the stage files live in `references/` while SKILL.md's routing instruction uses that path, but the scanner expected them at the skill root, not in a subdirectory.

---

## Key Findings

### Medium — Stage files located in `references/` subdirectory, not skill root

**Affected files:** `SKILL.md` line 34, all stage files  
**What's wrong:** The workflow-integrity scanner convention expects stage prompt files (numbered `01-*.md`, `02-*.md`, etc.) at the skill root, not in a `references/` subdirectory. The SKILL.md routing instruction on line 34 — `Load references/0{n}-*.md` — is internally consistent, but this placement caused the pre-pass script to report all stage files as missing. This is a structural deviation from the expected convention that will cause tooling (scripts, scanners) to misidentify the skill as broken.  
**How to fix:** Move `01-entry-gate.md` through `05-merge-close.md` to the skill root and update the three routing references in SKILL.md (lines 22–23 and 34) to remove the `references/` prefix. Use `references/` for genuinely supplemental reference material, not for stage prompt files.

---

### Low — Stage files reference `references/0{n}-*.md` inline with a glob-style pattern

**Affected file:** `SKILL.md` line 34  
**What's wrong:** The routing instruction `Load references/0{n}-*.md` uses a glob-style wildcard (`*`) rather than explicit filenames. This is ambiguous — if additional files with matching prefixes are added to `references/`, it is unclear which file would be loaded. Each stage transition in the skill already names the target file explicitly (e.g., `load references/02-development.md`), making this catch-all instruction redundant and potentially confusing.  
**How to fix:** Remove the generic routing instruction on line 34 entirely. The stage files themselves contain their own `→ load references/0N-*.md` transitions, which are explicit and correct. The SKILL.md instruction is not needed and adds ambiguity.

---

### Low — Stage 5 (`05-merge-close.md`) hardcodes a user name

**Affected file:** `references/05-merge-close.md` line 26  
**What's wrong:** The final line reads `Inform Clay that issue {n} is complete…`. This hardcodes a specific user name, making the skill non-portable. Any project or user other than Clay would receive an incorrectly addressed closing message.  
**How to fix:** Replace `Clay` with a config-driven reference such as `{user_name}` if the config schema supports it, or use neutral phrasing: `Inform the user that issue {n} is complete and ready for the next issue.`

---

## Pre-pass False Positive Note

The pre-pass scanner reported a **critical** issue: `Referenced stage file does not exist: 01-entry-gate.md`. This is a false positive. The file exists at `skills/shift-left-dev/references/01-entry-gate.md`. The scanner looked for stage files at the skill root (`skills/shift-left-dev/01-entry-gate.md`) and missed them in the subdirectory. The Medium finding above (stage files in `references/`) is the root cause of this scanner error.

---

## Strengths

**SKILL.md structure is clean and complete.** Frontmatter is minimal (name and description only), the name matches the folder in kebab-case, and the description follows the two-part format with a clear trigger clause using explicit quoted phrases.

**Description triggers are specific and conservative.** `'start development'`, `'implement issue'`, and `'run the dev loop'` are explicit invocations that will not fire on casual mentions. The skill correctly identifies its position in the larger Architect → Sentinel → Dev Loop chain.

**Stages table provides an excellent at-a-glance flow.** The table in SKILL.md with Coordinates With and Exits-to columns makes the multi-agent orchestration immediately readable and auditable.

**All five stage files have explicit, testable progression conditions.** Each file ends with a clear binary gate: either a named next-stage load or a specific halt/loop-back with a prescribed re-entry reason and payload (coverage percentage, PR number, shadow file path). There are no vague "when ready" transitions.

**Loop-back semantics are well-specified.** Stages 3 and 4 both define exactly what information must be carried forward when looping back to Stage 2, including the re-entry reason template strings. This prevents state-loss bugs during loop iterations.

**Config loading is present in On Activation.** Both `config.yaml` and the optional `config.user.yaml` are referenced, with an appropriate "if present" qualifier for the user file.

**No template artifacts, no orphaned conditionals.** The skill shows no signs of incomplete build (no `{if-complex-workflow}` remnants, no bare placeholder variables).

**Stage files have descriptive names after their number prefixes.** `01-entry-gate`, `02-development`, `03-coverage-gate`, `04-review`, `05-merge-close` — all clearly communicate purpose at a glance.
