# Prompt Craft Quality Analysis: shift-left-dev

**Skill Type:** Multi-capability orchestration agent (5 progressive stages)  
**Persona:** Process conductor and loop manager  
**Audit Date:** 2026-04-18  
**Analyst:** PromptCraftBot

---

## Assessment

**shift-left-dev** is a tightly-crafted, outcome-driven orchestration agent that sequentially coordinates four external agents (Forge, Sentinel, Gauntlet) through a deterministic 5-stage TDD loop. The Overview balances domain framing (shift-left philosophy, loop invariants, coverage gating) with operational positioning (workflow location, re-entry points). SKILL.md is appropriately sized at 127 lines (well within ~250 guideline) and includes all required operational sections: argument definitions, state management, headless output contract, and loop cap logic. All five capability prompts include config headers with `{communication_language}` context variables and are self-contained — each loads independently without back-references to SKILL.md. Progressive disclosure is minimal but intentional: only 2 of 5 capabilities define stage-complete progression conditions (coverage-gate and merge-close have branching logic; others are linear). The skill demonstrates strong outcome-focused engineering: every section justifies its existence through operational requirements or subagent coordination logic.

---

## Prompt Health Summary

**Config Headers:** 5/5 prompts present (100%)  
- All include `Use {communication_language} for all output. Format responses as markdown.`
- No hardcoded language values detected

**Progression Conditions:** 2/5 capability prompts  
- **coverage-gate:** Branching on threshold pass/gap (≥70% → Stage 4 | <70% → Sentinel → Stage 2)
- **merge-close:** Terminal stage with artifact guard
- **entry-gate, development, review:** Linear progression (pass → next stage)

**Self-Containment:** All 5 capable of independent execution  
- No "as described in SKILL.md" back-references
- Each loads with sufficient context for a new agent session
- Subagent briefs include artifact paths and expected return structures

**Intelligence Placement:** Correct separation  
- Scripts handle deterministic ops: prerequisites validation, state I/O, coverage parsing, PR state verification, issue close checks
- Prompts handle judgment: "Read-avoidance guard" in review stage directs agent to delegate to Gauntlet rather than analyze design/PR itself
- No prompt-based structure parsing or counting (properly delegated to scripts)

---

## Per-Capability Craft Assessment

### 01-entry-gate.md (37 lines, 454 tokens)
**Quality:** High. Linear validation stage with clear signal flow.  
**Outcome Focus:** Success defined as "Development starts with confidence" — persona-driven, outcome-oriented.  
**Voice Alignment:** Soft notices for warnings, clear halt instructions for failures. Maps script return codes directly to user actions.  
**Strength:** Concise handling of soft-advisory agent-unavailability check (`check: "agent"` → warning only, not halt).

### 02-development.md (50 lines, 670 tokens)
**Quality:** High. Crash-resume guard and re-entry path are sophisticated.  
**Outcome Focus:** Success is "PR is open with contracts written, tests passing, code satisfies test plan."  
**Voice Alignment:** Emphatic on contract-first implementation order ("This is the contract of this workflow — it is not optional.") — operationally justified, not defensive padding.  
**Strength:** Universal PR pre-check guards against Forge crash-resume scenarios (opened PR but state file never written). Re-entry path gracefully distinguishes fresh vs. loop iteration invocations.  
**Note:** Step-by-step "provide the brief" includes bullet points (Issue, Design, Test plan, Required order), which is appropriate for subagent handoff clarity rather than over-specification.

### 03-coverage-gate.md (69 lines, 1,104 tokens)
**Quality:** Very high. Most complex stage with language detection, tool installation, diff-cover scoping, and branching logic.  
**Outcome Focus:** Coverage ≥70% or gaps identified for Sentinel. Diff-cover guard properly scopes legacy debt (changed lines only, not entire project).  
**Voice Alignment:** Clear distinction between fresh invocation and gap-handling. Diff-cover explanation ("If the project has a substantial existing codebase...") justifies the tool choice rather than repeating it.  
**Strength:** Handles three language families (pytest-cov/jacoco Cobertura XML, Go, custom tools) with tailored logic. Return structure from Sentinel is tightly specified (`{"status": "done", ...}` only, no prose).  
**Observation:** Instructions to Sentinel include "return ONLY the following JSON and nothing else — no prose, no explanation:" — strong machine-readable contract enforcement.

### 04-review.md (56 lines, 756 tokens)
**Quality:** High. Verdict routing is artifact-based (shadow file existence), not report reading.  
**Outcome Focus:** Gauntlet approves with no Medium+ findings, or loop restarts with shadow findings addressed.  
**Voice Alignment:** Read-avoidance guard is persona-consistent ("Do not read the design doc, test plan, or PR diff yourself before delegating") — directs agent to trust external agents, reinforces orchestration role.  
**Strength:** Verdict signal is deterministic (shadow file existence = Medium+ → loop back | no shadow = pass → merge). Gauntlet failure handling explicitly checks artifact production before treating as subagent failure.  
**Observation:** Stage uses `ls` to check file existence rather than invoking a script, which is appropriate given the simple existence check.

### 05-merge-close.md (82 lines, 927 tokens)
**Quality:** Very high. Context guard, post-merge CI soft notice, and issue-close logic are well-orchestrated.  
**Outcome Focus:** PR merged, issue closed, documentation updated, completion summary emitted.  
**Voice Alignment:** Soft notice on post-merge CI failure ("Do not halt") emphasizes responsibility boundary — orchestrator ensures merge completes but doesn't block on CI.  
**Strength:** Clear failure modes: already-merged by teammate (success case, continue), merge rejected (halt and report), post-merge CI failure (warn only), issue-close (auto-check with fallback manual close).  
**Note:** Completion JSON and optional narrative (interactive only) are clearly separated — headless outputs JSON only, interactive includes 3–5 line summary.

---

## Key Findings

### Critical Issues
None detected.

### High-Severity Issues
None detected.

### Medium-Severity Issues

**Finding 1: Diff-cover conditional scoping [coverage-gate.md, lines 48–56]**  
**Severity:** Medium  
**What:** Diff-cover guard is conditional on tool being `pytest-cov` or `jacoco`. If coverage tool changes (e.g., new Java project discovers different tool), the legacy-debt scoping silently fails to activate.  
**Why it matters:** For large legacy codebases with mixed coverage, not scoping to changed lines risks false negatives (coverage fails despite PR being well-tested). The instruction text is clear, but the tool switch is fragile.  
**How to fix:** Add explicit logging/progress signal when diff-cover is skipped: "Legacy coverage check skipped — tool `{tool}` is not Cobertura-compatible" before routing to Sentinel. Alternatively, document this as a known limitation in SKILL.md Overview or move diff-cover decision into the `check-coverage.py` script.

**Finding 2: Loop cap context dependency [SKILL.md, lines 96–99]**  
**Severity:** Medium  
**What:** Loop cap logic (`loop_count` reaches 4 → halt) is documented in SKILL.md but not explicitly checked before Stage 2 re-entry in `development.md`.  
**Why it matters:** If Forge is invoked without the loop-cap guard being enforced by the orchestrator, the loop could theoretically exceed the cap. This is a responsibility-boundary issue, not a code bug, but it's worth explicit statement.  
**How to fix:** Add a single-line progress note at the start of development.md Stage 2 re-entry path: "Check loop cap: if `{loop_count}` == 4, return to SKILL.md loop-cap halt logic instead of briefing Forge." Or move the check into SKILL.md's unified control flow (already implied by stages table).

### Low-Severity Issues

**Finding 3: "Soft notice" terminology [merge-close.md, line 40; review.md, implied]**  
**Severity:** Low  
**What:** "Soft notice" used consistently to mean "inform user but do not halt." The term is clear in context but not defined in SKILL.md glossary.  
**Why it matters:** Consistency and explicitness. If this term is reused across other skills, it should be defined once in a central reference.  
**How to fix:** Optional: add 1-line definition to SKILL.md "On Activation" section: "Soft notice: inform the user but do not block workflow progression."

**Finding 4: PR state check omitted from merge-close PRE-check [merge-close.md]**  
**Severity:** Low (already covered by merge command)  
**What:** merge-close stage reads context-guard state but does not check if PR still exists before attempting merge. The `gh pr merge` command will fail if PR is deleted, but the error message may be opaque.  
**Why it matters:** Clarity. A pre-flight check ("Verify PR still exists: `gh pr view {pr}`") would provide better error context before attempting merge.  
**How to fix:** Optional: add single-line check after context guard: "Verify PR #{pr} still exists: `gh pr view {pr} --json state`" with clear halt instructions if not found.

### Observations (Not Issues)

**Observation 1: No explicit "agent unavailable" handling in capability prompts**  
Subagent failures (Forge, Sentinel, Gauntlet) are handled by SKILL.md's unified Subagent Failure Handling section, not by individual capability prompts. This is correct design (centralized failure policy), but it means each capability implicitly delegates to that section. The design is sound but worth documenting in a brief "if subagent fails" section in each prompt for clarity.

**Observation 2: `{communication_language}` usage is defensive but appropriate**  
Each capability repeats the config header instruction, which could be seen as repetitive. However, given that capability prompts are self-contained and may be loaded independently, the repetition is justified and load-bearing (ensures language preference is honored even if SKILL.md is not in context).

**Observation 3: Gauntlet read-avoidance is elegant**  
The instruction "Do not read the design doc, test plan, or PR diff yourself before delegating" in review.md is outcome-focused (avoid duplicate work, trust the Gauntlet) and persona-consistent (orchestrator, not implementer). This is exemplary craft.

**Observation 4: State file recovery pattern is consistent**  
Both development.md (re-entry path) and merge-close.md (context guard) use identical state-file read pattern:  
```
python3 scripts/state.py read --state-file {project-root}/planning/.shift-left-state-{n}.json
```
This consistency is intentional and well-designed.

---

## Strengths

1. **Outcome-Driven Design:** Every capability is framed as a success condition (e.g., "Development starts with confidence," "Coverage is ≥70%"), not a procedural checklist. Persona is consistent: orchestrator, not doer.

2. **Self-Contained Prompts:** All five capability files load independently without SKILL.md context. Config headers are present and use variables (`{communication_language}`), not hardcoded values.

3. **Deterministic Loop Control:** Loop cap (4 iterations), coverage threshold (70%), and re-entry signals (coverage gap, shadow findings) are explicit and centralized. State machine is clear: Stage 1 → 2 (linear), 2 → 3 (linear), 3 → 4 or back to 2, 4 → 5 or back to 2, 5 → done.

4. **Crash-Resume Guards:** Multiple guards catch mid-flight failures (PR pre-check in development.md, context-guard in merge-close.md, artifact checks in review.md). These are well-positioned and operationally justified.

5. **Subagent Handoff Clarity:** Briefs to Forge, Sentinel, and Gauntlet include artifact paths, expected return structures, and failure handling. Development.md's "contract-first implementation order" is emphatic and justified.

6. **Script Delegation is Clean:** Deterministic operations (validation, parsing, state I/O) are delegated to Python scripts (`check-prerequisites.py`, `parse-coverage-report.py`, `state.py`). Prompts handle orchestration judgment (routing, soft notices, re-entry decisions).

7. **Headless Contract:** Output JSON is precisely defined with status, exit_reason, and optional detail fields. Interactive narratives are brief (3–5 lines) and separate from machine-readable output.

8. **Diff-Cover Scoping:** Legacy coverage debt handling is sophisticated: large codebases with mixed coverage use diff-cover to scope to changed lines only, avoiding false negatives. This is load-bearing design context, not waste.

---

## Summary

**Overall Verdict: Well-Crafted**

shift-left-dev demonstrates excellent prompt engineering discipline. The skill balances token efficiency with operational clarity. SKILL.md is appropriately sized with comprehensive state management and loop control logic. All five capability prompts include config headers, are self-contained, and are outcome-focused. Progression conditions are explicitly defined for branching stages. No genuine token waste detected (all explanatory text justifies its presence). Two medium-severity findings address edge case handling (diff-cover tool switching, loop-cap context) but do not indicate design flaws. The skill is production-ready and exemplary for multi-agent orchestration patterns.

---

**Analyst:** PromptCraftBot  
**Audit Date:** 2026-04-18  
**Status:** Complete
