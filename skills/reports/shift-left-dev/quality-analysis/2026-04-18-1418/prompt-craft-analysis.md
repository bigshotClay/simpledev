# Prompt Craft Analysis — shift-left-dev

**Scanner:** PromptCraftBot
**Date:** 2026-04-18
**Skill path:** `/Users/clay/Development/simpledev/skills/shift-left-dev`

---

## Assessment

**Skill type:** Complex, multi-stage orchestration workflow with branching, loop control, subagent delegation, and dual execution modes (interactive + headless). This is the most demanding skill type — it requires the executing agent to make routing decisions, manage state across loop iterations, and coordinate three distinct subagents.

**Overall craft verdict:** Well-built. The SKILL.md is appropriately lean (106 lines / ~2,216 tokens) for its complexity and uses progressive disclosure correctly — all detailed stage logic lives in `references/` where it belongs. The Overview establishes mission, loop invariant, and workflow position concisely. Stage reference files are self-contained, have config headers, and carry explicit progression conditions. The primary craft weakness is the structural inversion in SKILL.md: the `On Activation` section is overloaded with argument parsing, state management, and config machinery that crowds out readability, and the stage reference files sit in `references/` rather than at skill root — which is structurally unconventional but functionally sound given they're explicitly loaded rather than discovered.

**Synthesis:** This is a production-quality orchestration skill. The biggest risks are: (1) `references/02-development.md` has no progression condition for the "fresh" path (only the state-machine logic is covered at the bottom), which is a minor gap, and (2) the `On Activation` section is doing substantial procedural work that could benefit from tighter structure. No critical findings. No stage prompt has genuine token waste or intelligence placement errors.

---

## Prompt Health Summary

| File | Config Header | Progression Conditions | Self-Contained |
|------|:---:|:---:|:---:|
| SKILL.md | — (n/a for SKILL.md) | Yes | Yes |
| references/01-entry-gate.md | Yes | Yes | Yes |
| references/02-development.md | Yes | Partial | Yes |
| references/03-coverage-gate.md | Yes | Yes | Yes |
| references/04-review.md | Yes | Yes | Yes |
| references/05-merge-close.md | Yes | Yes | Yes |

- **Total stage reference files:** 5
- **Files with config header:** 5 / 5
- **Files with full progression conditions:** 4 / 5 (02-development.md is partial)
- **Self-contained (no SKILL.md back-references):** 5 / 5

---

## Key Findings

### Medium — `references/02-development.md`: Missing progression condition for the fresh path

**Lines:** 25–41 (bottom of file — no "Stage Complete When" section at all)

The file ends after the re-entry path instructions without a `## Stage Complete When` checklist. Every other reference file has one. The fresh path criterion ("When Forge has a PR open, record the PR number as `{pr}`, write the state file, and load `references/03-coverage-gate.md`") is embedded in the instructions rather than called out as a testable completion condition. An agent executing this stage, especially after context compaction, has no explicit checklist to verify it has finished before proceeding.

**Why it matters:** Progression conditions are the agent's checkpoint. Without one, the agent may advance to Stage 3 before Forge has actually produced a PR, or miss the state-file write step.

**Fix:** Add a `## Stage Complete When` block:
```
## Stage Complete When

All of the following are true:
- [ ] PR is open on `feature/issue-{n}-*` (verified via `gh pr list`)
- [ ] `{pr}` is recorded in context
- [ ] State file written to `{project-root}/planning/.shift-left-state-{n}.json`
- [ ] `references/03-coverage-gate.md` has been loaded
```

---

### Medium — `SKILL.md`: `On Activation` section is structurally overloaded

**Lines:** 19–61 (~43 lines)

The `On Activation` section handles: config loading, `{project-root}` assertion, argument parsing for 7 CLI flags, two headless guard conditions, state initialization for 6 variables, auto-resume logic with two sub-branches (with and without `--start-stage`), and state-write protocol. This is cognitively dense for a single section. Structurally, it reads as a long procedural block without internal headers to organize the major phases (config → args → state → resume).

**Why it matters:** Not a size problem — the content is load-bearing and correct. The problem is discoverability: a resuming agent reading this section needs to quickly find the auto-resume logic, and it's buried under 25 lines of arg definitions and guards. The section title ("On Activation") doesn't signal that state management and resume logic live here.

**Fix:** Add lightweight internal sub-headers within `On Activation` to break it into scannable phases:
- `### Config & Project Root` (lines 20–28)
- `### Arguments` (lines 30–38 — the arg list)
- `### State & Resume` (lines 49–61 — initialization + auto-resume)

This costs 3 lines and substantially improves navigability for both human authors and executing agents.

---

### Low — `SKILL.md`: `Stages` table routing instruction is in prose after the table

**Lines:** 73–74**

The routing instruction "Load the corresponding stage file to begin each stage: `references/01-entry-gate.md` (Stage 1), `references/02-development.md` (Stage 2)..." is written as a prose sentence after the routing table. The table on lines 65–71 already covers stages, coordinators, and exit targets. This creates two representations of the same routing information.

**Why it matters:** Minor duplication. The prose sentence could become stale if the table changes. The information in both places is slightly different (table shows stage structure; prose shows file paths), so this is closer to complementary than truly duplicated.

**Fix:** Add a `Stage File` column to the table or move the file-path list into the table as a fourth column. This consolidates both representations into one authoritative structure and removes the need for the subsequent prose.

---

### Low — `references/03-coverage-gate.md`: Diff-cover invocation note is inline rather than flagged as conditional

**Lines:** 46–54**

The diff-cover pathway (lines 46–54) handles a nuanced conditional: legacy coverage debt, tool compatibility (pytest-cov/jacoco only), installation verification, and a secondary pass/fail branch — all within the `< {coverage_threshold}%` branch. The logic is correct but the nesting is deep (branch inside branch inside branch), with the tooling constraint buried mid-paragraph at line 47.

**Why it matters:** An agent reading this section under time pressure may miss the "Only applicable when `{tool}` is `pytest-cov` or `jacoco`" constraint and attempt diff-cover on a Go or Ruby project.

**Fix:** Surface the constraint as a bolded guard at the top of the diff-cover block rather than inline:

```
**Only for `pytest-cov` and `jacoco` projects** (these produce Cobertura XML; Go, Ruby, and custom tools do not):
```

This is a one-line change that makes the conditional unmissable.

---

### Note — Progressive disclosure is used correctly

All five stage reference files are correctly stored in `references/` and loaded explicitly when needed. SKILL.md stays well under the 250-line guideline for multi-branch skills. No large data tables, schemas, or reference material appear inline in SKILL.md. This is good design.

---

### Note — Headless/interactive parity is thorough

Every branch point in every stage reference file carries both a `Headless:` and `Interactive:` response. The JSON schemas in SKILL.md's `Headless Output Contract` (lines 81–94) are self-consistent with the structured exits found in every reference file. This is the correct approach for a skill that operates in two execution modes.

---

### Note — Self-containment is strong

No reference file uses phrases like "as described above" or "per the SKILL.md overview." All variables (`{n}`, `{pr}`, `{loop_count}`, `{project-root}`, `{coverage_threshold}`, `{base_branch}`, `{coverage_xml_path}`) are unambiguous in context and consistently named across files. Context compaction should not affect correctness.

---

### Note — Intelligence placement is appropriate

All deterministic operations are delegated to scripts: `check-prerequisites.py`, `check-coverage.py`, `parse-coverage-report.py`, `check-issue-closed.py`. No reference file asks the agent to parse output formats, count items, or validate structure itself. The agent handles only judgment calls: routing verdicts, re-entry reason formulation, user communication, and subagent briefs. This is correct placement.

---

## Strengths

**Loop invariant and workflow position stated upfront.** Lines 14–16 of SKILL.md give the executing agent two critical constraints before any procedure: the coverage gate (≥70%) and the prerequisite position (Architect + Sentinel outputs required). These two facts prevent an enormous class of incorrect execution paths.

**Read-avoidance guard in Stage 4.** `references/04-review.md` line 16: "Do not read the design doc, test plan, or PR diff yourself before delegating — the Gauntlet loads those artifacts directly." This is a well-placed efficiency instruction that most orchestration skills omit, resulting in redundant artifact loading by the orchestrator.

**Crash-resume engineering.** The universal PR pre-check at the top of `references/02-development.md` (lines 16–23) catches the case where Forge opened a PR but the orchestrator's state file was never written. This is genuinely defensive engineering, not over-specification — it handles a real failure mode specific to multi-agent handoffs.

**Loop cap with actionable halt.** The `loop_cap` exit at SKILL.md lines 75–77 is specific and operational: it emits the path to the Gauntlet's findings report and the exact resume command. This is the right level of specificity for a halted state — an engineer reading the JSON output can act immediately.

**Config header format is consistent and minimal.** All five reference files use the same two-line config header (`{communication_language}` + markdown formatting). No file embeds a verbose config preamble. Good discipline.
