# Shift-Left-Dev Skill Cohesion Analysis

**Report Date:** 2026-04-18  
**Skill:** shift-left-dev (TDD development loop orchestration)  
**Analysis Scope:** SKILL.md + all 5 stage references + supporting scripts

---

## Assessment

The shift-left-dev skill is **fundamentally sound with strong stage coherence and excellent state management**. The workflow exhibits well-defined boundaries between responsibilities, correct routing logic, and comprehensive failure handling. External skill integration is purposeful and strategically placed. Minor gaps exist in validation guardrails and error context, but none break the workflow.

---

## Cohesion Dimensions

### 1. Stage Flow Coherence: STRONG

**Evidence:**
- **Linear progression with conditional branches:** 1 → 2 → 3 with conditional loops (3→2 on gap, 4→2 on shadows) → 4 → 5.
- **Entry clarity:** Stage 1 validates ALL prerequisites (issue exists, design + test plan exist, agents discoverable) before proceeding. The `check-prerequisites.py` script is deterministic.
- **Output chains correctly:** Each stage produces what the next stage consumes:
  - Stage 1 validates preconditions
  - Stage 2 (Forge) produces an open PR with contracts, tests, code
  - Stage 3 runs coverage and either passes or collects uncovered paths for Sentinel
  - Stage 4 (Gauntlet review) produces a verdict; shadows loop back to Stage 2
  - Stage 5 merges and closes
- **No dead-end stages:** Every path terminates cleanly or loops intentionally.
- **Loop tracking is explicit:** `loop_count`, `loop_history`, and `last_re_entry_reason` are persisted, enabling resumable loops.

**Strength:** State machine is deterministic and auditable.

---

### 2. Purpose Alignment: STRONG

**Stated Purpose:**
> "Orchestrates the complete TDD development loop for a GitHub Issue — from pre-flight validation through contract→test→code implementation, coverage gating, adversarial review, and final merge."

**Verification:**
- **Contract→test→code principle honored:** Stage 2 briefing explicitly mandates "Contracts first (data classes, interfaces, type definitions...), then tests from the test plan, then code." This is enforced in the handoff narrative, not left to Forge's discretion.
- **Coverage gates are inviolate:** "Never advance from Stage 3 to Stage 4 unless coverage meets `{coverage_threshold}`" is stated as a principle and reinforced in the stage routing: ≥70% loads Stage 4, <70% routes to Sentinel for expansion.
- **TDD loop closure:** The skill closes the loop with Gauntlet review (Stage 4), which surfaces shadows that route back to Stage 2—enabling iterative refinement until no Medium+ findings remain.
- **Fail-safe merge:** Stage 5 only executes after Gauntlet passes. No PR ships without this approval.

**Verification of "design rationale honored by execution":**
- Principle: "No PR ships until test coverage reaches ≥70% and the Gauntlet finds nothing above Low severity."
  - Stage 3 enforces coverage gate (≥70% threshold is mandatory)
  - Stage 4 routes on verdict: shadows cause re-entry, pass proceeds to merge
  - Stage 5 is gated by Stage 4 pass
  - ✓ Principle is enforced end-to-end

- Principle: "State file is the source of truth."
  - State writes occur after every stage transition (SKILL.md, "State writes" section)
  - `state.py` is atomic (temp-file rename pattern)
  - Resume logic reads state before loading stage references
  - ✓ Enforced consistently

---

### 3. Complexity Appropriateness: STRONG

**Decision Space Analysis:**
- **Stage 1:** 2 outcomes (pass → Stage 2 or fail → halt)
- **Stage 2:** 2 outcomes (fresh invoke or re-entry based on PR state pre-check)
- **Stage 3:** 3 outcomes (≥70% → Stage 4, <70% diff-cover check → Sentinel loop or direct loop, language undetected → halt)
- **Stage 4:** 2 outcomes (pass → Stage 5, shadow → Stage 2 re-entry)
- **Stage 5:** 1 outcome (complete)
- **Loop cap:** Halt at 4 iterations (3 loops without convergence)

The 5-stage structure matches the task complexity. Coverage gate and adversarial review each deserve a dedicated stage. Loop cap of 3 is reasonable—prevents infinite loops while allowing for legitimate multi-pass refinement.

**Stage count justification:**
- Stage 1 (validation) is distinct from Stage 2 (development) — entry gates must precede work
- Stage 3 (coverage) is distinct from Stage 4 (adversarial review) — different quality dimensions
- Stage 5 (merge) is appropriately isolated — only executes when all gates pass

No stage is redundant; no stage is overloaded.

---

### 4. Gap & Redundancy Detection: MODERATE

**Gaps Identified:**

1. **Gap: No explicit test plan validation in Stage 1** (Medium severity)
   - **Affected area:** Entry Gate validation
   - **What's wrong:** Stage 1 checks that `planning/test-plans/issue-{n}-plan.md` exists, but does not validate its *content* (e.g., is it parseable YAML? Does it contain test cases?). If Sentinel produces a malformed or empty test plan, the skill will proceed to Stage 2 and fail when Forge tries to consume it.
   - **How to improve:** Add a `check-test-plan.py` script that validates:
     - File is valid markdown
     - Contains a `## Test Cases` section or equivalent
     - Lists at least one test case
     - Report validation failure as a soft warning in Entry Gate (do not halt — allow manual review and retry)

2. **Gap: No validation of coverage.xml path before Stage 3 runs coverage** (Low severity)
   - **Affected area:** Coverage Gate
   - **What's wrong:** The skill accepts `--coverage-xml-path` at invocation but does not verify the path exists or is writable until the coverage tool runs. If the path is invalid, the diff-cover step (Stage 3, line 49-56) will fail with unclear error context.
   - **How to improve:** In Stage 3, after language detection but before running coverage, verify that the parent directory of `{coverage_xml_path}` is writable. Emit a clear error if not.

3. **Gap: No detection of "test plan changed" between Stage 2 entry and exit** (Low severity)
   - **Affected area:** Development → Coverage Gate transition
   - **What's wrong:** If Forge is re-invoked after a loop-back (e.g., coverage gap), the skill passes `{last_re_entry_reason}` and what changed in the test plan, but does not verify that Sentinel actually updated the test plan file. If Sentinel fails mid-execution, the skill proceeds to Stage 2 without confirmation.
   - **How to improve:** Before calling Forge on loop-back, compute a hash of `planning/test-plans/issue-{n}-plan.md` and compare it to the hash recorded in the state file (when Sentinel updated it). Halt with clear guidance if the test plan was not actually updated.

**Redundancies:**

None identified. Each stage has a distinct responsibility.

**Gap: Missing fallback for missing loop_history** (Low severity)
   - **Affected area:** Loop cap exit and convergence summary
   - **What's wrong:** The skill assumes `{loop_history}` is always present in state when computing loop_cap halts (SKILL.md, lines 131-145). If an old state file lacks this field, the convergence_summary JSON will be incomplete or malformed.
   - **How to improve:** In the loop-cap check, ensure `{loop_history}` defaults to `[]` if not in state. This is defensive, as `state.py` initializes it to `[]` on first write, but a manual state file edit could break this assumption.

---

### 5. Dependency Graph Logic: STRONG

**Dependency Chains:**

1. **Stage 1 → Stage 2:**
   - Pre-condition: Issue exists, design exists, test plan exists, agents discoverable
   - Dependency: `check-prerequisites.py` (reads GitHub API + filesystem)
   - Outcome: All prerequisites validated; proceed to Forge invocation

2. **Stage 2 (Fresh) → Stage 2 (Pre-check) → Stage 3:**
   - Pre-condition: Forge is invoked; PR is open
   - Dependency: `stage2-pre-check.py` (checks PR state)
   - If PR already exists: re-entry path (loop recovery)
   - If no PR: fresh invocation

3. **Stage 3 → Sentinel (on gap) → Stage 2:**
   - Dependency: Coverage result from `parse-coverage-report.py`
   - If <70%: Sentinel expands test plan
   - Sentinel returns JSON with `cases_added`
   - Re-entry reason set: "Coverage gap — {X}% coverage..."
   - Loop counter incremented; loop history appended

4. **Stage 4 → Gauntlet → Stage 5 or Stage 2:**
   - Dependency: `gauntlet-verify.py` (checks review and shadow artifacts)
   - If no shadows: proceed to Stage 5
   - If shadows exist: Sentinel's `update-from-shadows`, then Stage 2 re-entry
   - Re-entry reason set: "Shadow findings — {N} Medium+ issues..."

5. **Stage 5 (Pre-condition) → State restoration → Merge:**
   - Dependency: State file (must exist and be parseable)
   - If state is corrupt: halt (this is caught in Stage 1 or resume logic)

**Circular Dependencies:** None. All dependencies are acyclic.

**Bottlenecks:** 
- Forge must complete before coverage can run (by design — tests and code must exist first). This is a feature, not a bottleneck.
- Gauntlet must approve before merge (by design — gates on quality). Correct.

---

### 6. External Skill Integration Coherence: STRONG

**Identified External Skills:**
1. **Forge (`agent-dev`)** — Stage 2
2. **Sentinel (`agent-shift-left`)** — Stage 3 (coverage gap) and Stage 4 (shadows)
3. **Gauntlet (`agent-code-review-gauntlet`)** — Stage 4

**Integration Pattern Analysis:**

**Forge (Stage 2):**
- **Clear handoff:** Design + test plan + explicit contract→test→code order
- **Re-entry handling:** Skill checks if PR is already open; if so, provides re-entry context (reason, test plan delta, loop count)
- **Consumption:** Forge produces an open PR; skill records PR number and proceeds to coverage
- **Feedback:** If Forge fails to produce a PR, skill halts (subagent failure)
- ✓ Coherent

**Sentinel (Stage 3 & 4):**
- **Stage 3 (coverage gap):**
  - **Precondition:** Coverage <70%; uncovered paths identified
  - **Handoff:** Issue #, test plan, uncovered files (from changed lines only via diff-cover)
  - **Constraint:** "Add test cases for uncovered paths; return ONLY JSON, no prose"
  - **Output consumption:** `{"status": "done", "test_plan_path": "...", "cases_added": N}`
  - **Feedback:** cases_added appended to loop_history; loop counter incremented
  - ✓ Coherent

- **Stage 4 (shadows):**
  - **Precondition:** Gauntlet found Medium+ issues (shadow file exists)
  - **Handoff:** Issue #, shadow file path, Sentinel's `update-from-shadows` capability
  - **Constraint:** "Return ONLY JSON; report shadows_addressed count"
  - **Output consumption:** `{"status": "done", "test_plan_path": "...", "pr_comment_posted": true, "shadows_addressed": N}`
  - **Feedback:** re-entry reason set; loop counter incremented
  - ✓ Coherent

**Gauntlet (Stage 4):**
- **Precondition:** PR is open; design + test plan exist; coverage ≥70%
- **Handoff:** Issue #, PR reference (skill does NOT read design/test plan itself — delegates to Gauntlet)
- **Output artifacts:**
  - Review report: `planning/reviews/issue-{n}-{YYYY-MM-DD}.md`
  - Shadow patch (optional): `planning/shadows/issue-{n}-{YYYY-MM-DD}.md`
  - GitHub PR review action (approve or request-changes)
- **Consumption:** `gauntlet-verify.py` checks artifacts and routes on verdict
- **Guard:** "Do not read the design doc, test plan, or PR diff yourself before delegating" (Stage 4, lines 16-17) — prevents duplication and ensures Gauntlet is the authority
- ✓ Coherent

**Implicit Dependency:** Architect (`agent-architect`) is called optionally if `--refresh-design` is set (Stage 2, lines 122-129). Integration is clean — waits for design file to be written, then continues. Refreshed design feeds into Forge.

---

## Key Findings

### Issue 1: Insufficient Coverage Report Error Context (Medium severity)

**Affected area:** Stage 3 Coverage Gate, coverage tool execution

**What's wrong:**
- When `check-coverage.py` exits with code 1 (language undetected), the error message directs the user to set `COVERAGE_CMD` env var or use `--coverage-command` CLI flag.
- However, if the user provides a `--coverage-command` but the command fails at runtime, the script output is not captured or summarized — the raw tool error is emitted.
- In headless mode, this raw error may not provide enough context for orchestration tools to diagnose the root cause (e.g., missing dependency, syntax error in command).

**How to improve:**
- Enhance the coverage execution step (Stage 3, "Run Coverage") to catch tool execution failures and emit structured diagnostics:
  - Command that was run
  - Exit code
  - First 500 chars of stderr (to avoid overwhelming logs)
  - Suggestion: "Coverage tool failed; check tool is installed and project structure is correct"
- Emit this as a JSON block in headless mode, or as a formatted message in interactive mode.

---

### Issue 2: Gauntlet Failure Path Lacks Agent Context (Low severity)

**Affected area:** Stage 4 Review, subagent failure handling

**What's wrong:**
- `gauntlet-verify.py` returns `{"status": "no_report"}` if the Gauntlet completes without writing a review report.
- The skill then treats this as a subagent failure (stage 4 reference, lines 34-36).
- However, the error message assumes the Gauntlet crashed. In reality, the Gauntlet may have encountered a non-blocking issue (e.g., PR diff is empty, design is ambiguous) and intentionally did not produce a report.
- Without this context, a user resuming with `--start-stage 4` may not know whether to troubleshoot the Gauntlet or fix the PR.

**How to improve:**
- Have `gauntlet-verify.py` inspect the PR diff and design to provide diagnostic hints if no report is found:
  - "No review report found. Check: Is the PR diff empty? Does the design exist and is it parseable?"
- Include these hints in the failure message.

---

### Issue 3: Loop History Schema Not Explicitly Documented (Low severity)

**Affected area:** State management, loop history initialization

**What's wrong:**
- SKILL.md (lines 116-120) documents the structure appended to `loop_history` on re-entry:
  ```json
  {"loop": {loop_count}, "re_entry_reason": "{reason}", "coverage_pct": {coverage_pct}, "tests_added": {cases_added_or_null}}
  ```
- However, `state.py` does not initialize `loop_history` to `[]` on first write — it only merges the field if provided.
- If a manual state file edit or pre-existing state omits `loop_history`, the convergence_summary JSON (loop_cap exit) will fail to build or be incomplete.

**How to improve:**
- Add initialization logic to `state.py` write subcommand:
  ```python
  if "loop_history" not in state:
    state["loop_history"] = []
  ```
- This is defensive and maintains invariants.

---

### Issue 4: Entry Gate Warnings Are Soft Notices, Not Blocking (Low severity)

**Affected area:** Stage 1 Entry Gate, agent discovery

**What's wrong:**
- If a required agent (Forge, Sentinel, Gauntlet) is not discoverable, `check-prerequisites.py` adds a warning (not a missing check) and returns status=pass.
- Stage 1 prints warnings as soft notices and proceeds to Stage 2.
- If the agent truly is not installed, Stage 2 will fail with a subagent unavailable error, causing a re-run.
- This design is intentional (agents may be installed later, or discoverable at execution time), but it means Entry Gate does not guarantee all agents are ready at invocation.

**How to improve:**
- This is by design (soft check) and is defensible. However, consider adding a recommendation in the interactive output:
  - "**Recommended:** Ensure all required agents are installed before starting Stage 2. Agent discovery will be retried at invocation time."
- This sets user expectations.

---

## Strengths

1. **Atomic State Management:** The `state.py` script uses temp-file rename pattern for atomic writes. State is never partially written, making recovery predictable. Resume logic is robust.

2. **Explicit Routing Logic:** Each stage has clear, deterministic routing conditions. The use of helper scripts (`check-prerequisites.py`, `stage2-pre-check.py`, `gauntlet-verify.py`) replaces ambiguous shell conditionals with structured JSON responses.

3. **Loop Tracking & Convergence:** The `loop_history` array and convergence_summary provide auditability. Users and orchestrators can inspect exactly what changed across loops and why the process halted or succeeded.

4. **Principle Enforcement:** The overview states principles (e.g., "Coverage gates are inviolate") and the execution instructions enforce them. Contract→test→code order is mandated in Forge handoff; coverage thresholds are checked deterministically in Stage 3; Gauntlet approval gates Stage 5.

5. **Graceful Degradation on Coverage Debt:** The diff-cover scoping (Stage 3, lines 48-56) is smart—it avoids penalizing new code for pre-existing uncovered code in a legacy codebase. This is pragmatic without lowering the coverage bar.

6. **Clear Subagent Failure Classification:** The skill requires `failure_class: transient | permanent | unknown` on every subagent failure. This enables callers to decide programmatically whether a retry is worth attempting.

7. **Dual-Mode Support:** Headless JSON output and interactive markdown output coexist cleanly. Each stage can be understood by both humans and orchestration tools.

---

## Creative Suggestions

1. **Suggestion: Multi-Issue Batch Mode**
   - Currently, shift-left-dev accepts a single `--issue {n}`. Consider adding `--issue-batch` (list of issue numbers) that parallelizes stages across issues, subject to the constraint that:
     - All issues run Stage 1 in sequence (to validate prerequisites)
     - Stages 2–5 run in parallel for different issues
   - This would allow teams to pipeline multiple issues through the workflow.
   - *Trade-off:* Added complexity in state management and loop handling; benefit is high throughput.

2. **Suggestion: Coverage Delta Reporting**
   - In Stage 3, enhance `parse-coverage-report.py` to emit not just `coverage_pct` but also `delta_pct` (change from prior run or base branch).
   - If coverage *decreases* from the last loop, emit a warning: "Coverage dropped by {delta}% — investigation required."
   - This helps detect regressions caused by test plan updates that inadvertently remove coverage.

3. **Suggestion: Shadow Patch Auto-Apply Option**
   - Currently, Stage 4 routes shadows to Sentinel for manual `update-from-shadows`. Consider adding a `--auto-shadow-patch` flag that:
     - Automatically applies the shadow patch to the test plan
     - Invokes Forge to implement the shadow findings
     - Re-runs coverage and Gauntlet (still goes back to Stage 2 for proper integration)
   - This would reduce latency for teams with high trust in Gauntlet's recommendations.
   - *Trade-off:* Assumes Gauntlet shadows are always correct; human review is bypassed.

4. **Suggestion: Per-Stage Timeout Configuration**
   - Currently, all gh CLI calls use a 30-second timeout (scripts). Consider allowing `--stage-timeouts` (JSON) to configure:
     - Stage 2 (Forge) timeout: default 3600s
     - Stage 3 (Coverage) timeout: default 600s
     - Stage 4 (Gauntlet) timeout: default 1200s
   - This enables tuning for slow projects (large monorepos, slow CI).

5. **Suggestion: Artifact Caching & Reuse**
   - If `--start-stage {N}` is provided but the PR is not open (Stage 2 pre-check fails), the skill halts. Consider adding `--resume-from-pr {pr_num}` to allow manual PR specification and re-entry into any stage (skipping Forge if desired).
   - *Benefit:* Enables recovery from edge cases (e.g., PR was manually created, or workflow was interrupted and PR exists locally but is not discoverable via gh).

---

## Summary

The shift-left-dev skill exhibits **strong cohesion** across all dimensions. The stage flow is logical, the principles are enforced, the state management is robust, and external skill integration is clean and purposeful. The identified gaps are minor (validation depth, error context) and do not break the workflow. The skill is production-ready with minor enhancements recommended for observability and error diagnostics.

**Recommended Priority:**
1. **High:** Add test plan content validation in Entry Gate (Gap 1)
2. **High:** Improve coverage tool error context in Stage 3 (Issue 1)
3. **Medium:** Add `loop_history` initialization to state.py (Issue 3)
4. **Low:** Enhance Gauntlet failure diagnostics (Issue 2)

The creative suggestions are transformative but optional—they trade complexity for increased throughput and automation.
