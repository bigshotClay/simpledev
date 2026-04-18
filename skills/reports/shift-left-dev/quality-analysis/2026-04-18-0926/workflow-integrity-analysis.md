# Workflow Integrity Analysis: shift-left-dev

**Skill:** `shift-left-dev`  
**Analysis Date:** 2026-04-18  
**Scanner:** WorkflowIntegrityBot  
**Workflow Type:** Complex (5-stage process with routing logic)

---

## Assessment

The shift-left-dev skill demonstrates strong structural integrity with comprehensive stage definitions, explicit progression conditions, and clear state management. All five stage files exist with correct naming conventions and sequential numbering. The skill successfully integrates configuration loading, headless operation contracts, and loop iteration control. One minor language directness issue was identified in Stage 3 that uses "Please" in interactive mode. Overall, the workflow is production-ready with excellent adherence to complex workflow standards.

---

## Key Findings

### Low Severity Issues

#### Issue 1: Polite language in Stage 3 coverage-gate.md
**File:** `/Users/clay/Development/simpledev/skills/shift-left-dev/references/03-coverage-gate.md`  
**Line:** 27  
**Severity:** Low  
**Category:** Language & Directness  

**What's wrong:**  
The interactive mode response uses "Please provide the command" which violates the directive directive principle. This is a minor style issue that doesn't impact functionality.

**Line text:**
```
- **Interactive:** halt and ask: "Could not detect the project's test coverage tool. Please provide the command to run coverage..."
```

**How to fix:**  
Remove "Please" and use direct imperative: Change "Please provide the command" to "Provide the command".

---

## Strengths

### Frontmatter & Naming
- ✅ Skill name `shift-left-dev` matches folder name (kebab-case, no extra fields)
- ✅ Description follows two-part format with trigger clause: [8-word summary]. [Use when clause with quoted trigger phrases]
- ✅ All stage files use correct numbered prefix convention (`01-` through `05-`) with no gaps
- ✅ All stage files at skill root have descriptive names after the number prefix
- ✅ Frontmatter in all stage files is minimal (name + description only)

### Required Sections
- ✅ `## Overview` present and comprehensive (lines 8-16 in SKILL.md)
- ✅ `## Identity` present with clear process conductor role (lines 18-20)
- ✅ `## Communication Style` present with interactive and headless modes (lines 22-26)
- ✅ `## Principles` present with four concrete, purposeful principles (lines 28-33)
- ✅ `## On Activation` present with detailed config loading and state management (lines 35-104)
- ✅ `## Stages` table present with all 5 stages, coordinates, exits, and file paths (lines 106-114)
- ✅ `## Headless Output Contract` present with complete JSON schemas (lines 149-178)
- ✅ `## Subagent Failure Handling` present with clear failure classification (lines 180-189)
- ✅ All sections in logical order: Identity → Communication Style → Principles → On Activation → Stages → Output Contract → Error Handling

### Stage File Completeness
- ✅ **Stage 1 (Entry Gate):** Has "What Success Looks Like", validation logic, completion criteria, and routing (01-entry-gate.md)
- ✅ **Stage 2 (Development):** Has "What Success Looks Like", Forge handoff with PR pre-check, re-entry path, completion criteria (02-development.md)
- ✅ **Stage 3 (Coverage Gate):** Has "What Success Looks Like", language detection, coverage execution with diff-cover guard, Sentinel briefing, completion criteria (03-coverage-gate.md)
- ✅ **Stage 4 (Review):** Has "What Success Looks Like", Gauntlet invocation, verdict routing (pass/shadow), completion criteria (04-review.md)
- ✅ **Stage 5 (Merge & Close):** Has "What Success Looks Like", context guard, execution steps (merge, CI check, issue close, doc update, completion summary), completion criteria (05-merge-close.md)

### Progression Conditions
- ✅ All stage prompts contain explicit, testable progression conditions
- ✅ Stage 1 (Entry Gate): Routes to Stage 2 on `{"status": "pass"}` or halts on `{"status": "fail"}`
- ✅ Stage 2 (Development): Routes to Stage 3 once PR is open and confirmed via `gh pr view`
- ✅ Stage 3 (Coverage Gate): Routes to Stage 4 if coverage ≥threshold, or loops back to Stage 2 with Sentinel update on gap; includes diff-cover scoping for legacy codebases
- ✅ Stage 4 (Review): Routes to Stage 5 on pass verdict, or loops back to Stage 2 with Sentinel shadow update on Medium+ findings
- ✅ Stage 5 (Merge & Close): Final stage with completion summary and success emission

### Config Integration
- ✅ Config loading defined in "On Activation" (lines 37-47): reads both `_bmad/config.yaml` and `_bmad/config.user.yaml`
- ✅ `communication_language` defaults to English if not set in config
- ✅ Config values used appropriately throughout:
  - `{communication_language}` specified in config header of every stage prompt
  - `{project-root}` used throughout for file paths and artifact locations
  - `{coverage_threshold}`, `{base_branch}`, `{coverage_xml_path}` used in Stage 3
  - `{user_name}` referenced in Stage 5 completion narrative

### Complex Workflow Requirements
- ✅ **Headless Mode:** Fully defined with JSON output contract (lines 149-178)
- ✅ **State File Management:** Atomic read/write via `python3 scripts/state.py` with fields for loop tracking, coverage, and re-entry reason
- ✅ **Loop Iteration Cap:** Enforced at `loop_count = 4` (three loops max) with halt condition and convergence summary
- ✅ **Loop History Tracking:** Appended with loop number, re-entry reason, coverage %, and tests added
- ✅ **Design Refresh Guard:** One-time refresh controllable via `--refresh-design` flag
- ✅ **Subagent Failure Classification:** Required `failure_class` field (transient|permanent|unknown) for every agent failure exit
- ✅ **Stage Progress Prefix:** `[Shift-Left | Stage N/5 | Loop N]` format specified for each stage entry
- ✅ **Headless Heartbeats:** Substep emissions defined for long-running Stage 2 and Stage 3 with elapsed_seconds timing

### Language & Directness
- ✅ No over-specification of LLM general capabilities ("handle appropriately" avoided; specific action instructions given)
- ✅ Imperatives used (e.g., "Run the prerequisites script", "Route on `status`", "Invoke", "Write", "Load", "Proceed")
- ✅ Clear, testable routing conditions (no vague routing)
- ✅ No orphaned template artifacts or bare placeholder values — all `{bracketed}` variables are defined in context
- ✅ State file is declared as "source of truth" in Principles (Line 30)

### Logical Consistency
- ✅ Description accurately reflects workflow: "TDD development loop from shift-left plan to merged PR" matches the 5-stage orchestration
- ✅ Stage references in table (lines 106-114) match actual files in references/ directory
- ✅ All activation arguments documented (`--headless`, `--issue`, `--start-stage`, `--coverage-command`, etc.)
- ✅ Environment variable fallbacks documented (`SHIFT_LEFT_ISSUE`, `COVERAGE_CMD`)
- ✅ Subagent names documented: Forge (`agent-dev`), Sentinel (`agent-shift-left`), Gauntlet (`agent-code-review-gauntlet`)
- ✅ Artifact paths consistent: `planning/designs/issue-{n}-design.md`, `planning/test-plans/issue-{n}-plan.md`, `planning/reviews/issue-{n}-*.md`, etc.

---

## Summary

**Total Issues Found:** 1 (Low severity)  
**Critical:** 0 | **High:** 0 | **Medium:** 0 | **Low:** 1

The shift-left-dev skill is **structurally complete and production-ready**. It exemplifies a well-designed complex workflow with:
- Comprehensive stage definitions with explicit progression
- Robust state management and loop iteration control
- Full headless mode support with JSON contracts
- Clear subagent integration with failure handling
- Proper configuration integration
- One minor language directness improvement

**Recommended Action:** Fix the single Low-severity "Please" language issue in Stage 3 for style consistency.

