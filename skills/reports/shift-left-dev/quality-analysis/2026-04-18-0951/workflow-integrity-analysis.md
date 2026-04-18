# Workflow Integrity Analysis: shift-left-dev

**Scanner:** WorkflowIntegrityBot
**Skill path:** `/Users/clay/Development/simpledev/skills/shift-left-dev`
**Date:** 2026-04-18

---

## Assessment

`shift-left-dev` is structurally sound and complete. All five stage files exist, are properly referenced, carry config headers, and define explicit progression conditions. The SKILL.md blueprint and the stage implementations are tightly aligned — this is a well-built complex workflow with no critical or high issues.

The one area worth attention is that stage files live in `references/` rather than at the skill root, which is technically a naming convention deviation for complex workflows (the scanner spec expects stage files at root), but the internal references are internally consistent so there is no runtime failure risk. All other checks pass cleanly.

---

## Key Findings

### Medium

**Stage files are in `references/` rather than at skill root**
- Affected: `SKILL.md` Stages table (line 105–111), all five `references/0N-*.md` files
- The scanner spec states: "Each stage referenced in SKILL.md exists at skill root" and "All stage files at root are referenced in SKILL.md." Here, stage files live under `references/`, and SKILL.md references them with the `references/` prefix accordingly. The internal consistency means this causes no runtime failure — the AI will find the files. However, it departs from the project convention that stage prompt files belong at the skill root, and the prepass script flagged the discrepancy (comparing `referenced` paths with `references/` prefix against `actual` paths listed without the subdirectory prefix). If future tooling or a new skill build assumes skill-root stage placement, this layout will cause confusion.
- Fix: Move stage files to the skill root and update all `references/0N-*.md` paths in SKILL.md's Stages table and in each `load references/0N-*.md` instruction to bare `0N-*.md` paths. Alternatively, if `references/` subdirectory placement is an intentional convention for this skill suite, document that in SKILL.md.

**`HEADLESS-SPEC.md` is referenced but not in the Stages table and has no explicit stage routing**
- Affected: `SKILL.md` line 137 (`Load references/HEADLESS-SPEC.md`), `references/HEADLESS-SPEC.md`
- `HEADLESS-SPEC.md` is a reference file loaded on demand from within SKILL.md's `Headless Output Contract` section. It is not a stage file and correctly absent from the Stages table. However, the instruction "Load `references/HEADLESS-SPEC.md` for the full JSON schema" (line 137) is the only pointer to this file — there is no On Activation instruction to pre-load it, and headless mode behavior in multiple stages depends on its schema. An AI executing in headless mode may not load it until it hits the section header, potentially emitting malformed JSON in earlier stages.
- Fix: Add a load instruction for `references/HEADLESS-SPEC.md` in the `On Activation` section alongside the initial stage load, conditioned on headless mode being active. For example, after the state initialization block: "If `--headless` is active, also load `references/HEADLESS-SPEC.md`."

### Low

**`{coverage_threshold}` used in Principles before it is resolved**
- Affected: `SKILL.md` line 30 (Principles section), line 57 (`--coverage-threshold` argument), line 77 (State initialization)
- Principle 1 references `{coverage_threshold}` as if it is already a resolved value, but the variable is resolved in the State & Resume subsection of On Activation (line 77), which runs after the Principles section is read. In practice this is not a runtime issue — the Principles section is read/internalized once and the variable will be resolved before it is acted upon — but the forward reference creates a minor semantic inconsistency: the Principles state a specific threshold value that has not yet been defined at that point in the document.
- Fix: Either replace `{coverage_threshold}` in Principle 1 with the default value and a parenthetical ("70% by default, overridable via `--coverage-threshold`") or add a brief parenthetical noting the variable is resolved in On Activation.

**`{user_name}` referenced in Stage 5 without a load path**
- Affected: `references/05-merge-close.md` line 74
- The completion narrative instructs: "Inform `{user_name}` (or 'the user' if not set in config)." The `{user_name}` variable is a config variable and its fallback is correctly specified inline. However, no other stage or SKILL.md itself explicitly documents where `{user_name}` comes from — it is a config variable loaded via `config.yaml` / `config.user.yaml` in On Activation. The inline fallback makes this harmless at runtime, but the reference could be clearer.
- Fix: No change required given the inline fallback. Optionally, add `{user_name}` to the config variables enumerated in On Activation for documentation completeness.

**Interactive completion narrative position in Stage 5**
- Affected: `references/05-merge-close.md` lines 70–74
- The instruction "Before emitting the JSON, output a brief human-readable summary" places the narrative before the JSON in interactive mode only. This is correct intent and clearly stated. The phrasing "Before emitting the JSON" is slightly ambiguous about whether this refers to the completion summary JSON written to the file or to stdout — in headless mode the file write still occurs, just without narrative. The intent is clear from context but could be misread.
- Fix: Clarify as "Before writing the completion summary JSON, output a brief human-readable summary (interactive mode only)."

---

## Strengths

**Complete and internally consistent stage coverage.** All five stages exist as files, are referenced in SKILL.md, and appear in the correct numbered sequence with no gaps or orphans. The prepass confirms zero missing and zero orphaned stages.

**Every stage file has config headers and progression conditions.** All five stage prompts carry a config header specifying `{communication_language}`, and all define explicit, testable "Stage Complete When" checklists with routing instructions. The progression conditions are specific — boolean checklists tied to verifiable script outputs — not vague readiness checks.

**Dual-mode (interactive/headless) handling is thorough and consistent.** Every halt and failure path in SKILL.md and all stage files defines both an interactive response and a structured JSON headless emission. `HEADLESS-SPEC.md` centralizes the JSON schema, and the headless contract is detailed enough to support automated callers.

**Subagent failure handling is systematic.** The `failure_class` field (`transient|permanent|unknown`) gives callers actionable information without requiring them to inspect logs. State is always written before any halt, enabling resume from the exact interrupted point.

**Loop mechanics are well-specified.** The loop cap, loop history accumulation, re-entry reason propagation, and `--refresh-design` flag are all precisely defined with clear state transitions. The cap enforcement rule ("halt and surface findings — do not relax thresholds") is explicitly stated as a principle, preventing silent quality degradation.

**No template artifacts.** No orphaned `{if-complex-workflow}` conditionals, bare `{skillName}` placeholders, or other incomplete-build indicators are present anywhere in the skill.

**Naming convention is correct.** `name: shift-left-dev` in frontmatter matches the folder name exactly, uses kebab-case, and omits any reserved prefix. The description follows the two-part format with a concise summary and a quoted-phrase trigger clause.
