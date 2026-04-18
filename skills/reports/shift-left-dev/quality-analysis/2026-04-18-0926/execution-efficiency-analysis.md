# Execution Efficiency Quality Scan: shift-left-dev

**Scan Date:** 2026-04-18  
**Skill:** shift-left-dev  
**Analyzed Files:** SKILL.md, references/01-entry-gate.md, references/02-development.md, references/03-coverage-gate.md, references/04-review.md, references/05-merge-close.md

---

## Assessment

The shift-left-dev workflow demonstrates mature architectural discipline with explicit state management, failure classification, and principled stage ordering. The skill correctly enforces parallelization in critical startup sequences (config reads) and implements read-avoidance guards to prevent context bloat during subagent delegation. The workflow achieves good structural efficiency but exhibits medium-severity sequencing inefficiencies in Stage 5 (post-merge operations) and a subtle Medium-severity read trap pattern during subagent returns.

---

## Key Findings

### 1. **Stage 5: Sequential Post-Merge Operations (MEDIUM SEVERITY)**

**Location:** `references/05-merge-close.md`, lines 24–48  
**File/Line:** Execution block spans 5 sequential checks: merge → PR state check → CI check → issue close check → doc update

**Current Pattern:**
```
1. gh pr merge {pr} --squash --delete-branch
   → on failure: gh pr view {pr} --json state
2. gh run list --branch {base_branch} --limit 1
3. python3 scripts/check-issue-closed.py --issue {n} --pr {pr}
   → on branch: gh issue close {n} --comment "..."
4. Update project documentation (manual, project-dependent)
5. Write completion summary JSON
```

**Issue:** Operations 1, 2, and 3 are independent after merge succeeds. The CI check does not block issue close; the issue close does not block doc update. This is serialized linearly when operations 1→2, 1→3 can run in parallel after the merge succeeds.

**Efficient Alternative:**
```
Batch 1 (sequential, required):
- Merge PR: gh pr merge {pr} --squash --delete-branch
- If fails, check PR state via gh pr view

Batch 2 (parallel, after merge succeeds):
- gh run list --branch {base_branch} ... (non-blocking, advisory only)
- python3 scripts/check-issue-closed.py --issue {n} --pr {pr}

Then:
- Process issue close if needed
- Update project documentation
- Write completion summary
```

**Estimated Token/Time Savings:** ~10–15% latency reduction (CI polling and issue-close check run in parallel instead of sequentially, ~2–4 seconds on typical GitHub API latency).

---

### 2. **Stage 3: Coverage Tool Detection Missing Parallel Config Check (LOW SEVERITY)**

**Location:** `references/03-coverage-gate.md`, line 14–29  
**File/Line:** "Detect Language and Tool" section

**Current Pattern:**
```
IF coverage_command supplied via CLI:
  Set {tool} to custom, skip detection
ELSE:
  Run check-coverage.py to detect language/tool
```

**Issue:** The skill correctly avoids detection when `--coverage-command` is provided, but there's no explicit mention of checking the `COVERAGE_CMD` env var in parallel with other startup operations. The script checks `COVERAGE_CMD` as a fallback in headless mode (line 26), but this is reactive (on failure) rather than proactive.

**Note:** This is a LOW-severity issue because the CLI flag takes precedence and the env var is already checked early in headless mode. The pattern is acceptable.

---

### 3. **Stage 4: Read-Avoidance Guard Correctly Enforced (EFFICIENT)**

**Location:** `references/04-review.md`, lines 14–16  
**File/Line:** "Invoke the Gauntlet" section

**Current Pattern:**
```
"Read-avoidance guard: Do not read the design doc, test plan, or PR diff yourself 
before delegating — the Gauntlet loads those artifacts directly. Pass only the 
issue number and PR reference in the invocation brief."
```

**Finding:** This is correctly designed. The skill avoids the parent-reads-before-delegating trap by explicitly delegating artifact loading to the Gauntlet. This prevents context bloat and keeps the skill orchestration layer lightweight.

---

### 4. **Stage 1: Parallel Config File Reads (EFFICIENT)**

**Location:** `SKILL.md`, line 47  
**File/Line:** "Config & Project Root" section

**Current Pattern:**
```
"In a single parallel batch, read both {project-root}/_bmad/config.yaml 
and {project-root}/_bmad/config.user.yaml if present."
```

**Finding:** Correctly instructs parallel reads. This is good practice for startup I/O.

---

### 5. **Sentinel Integration: Subagent Output Format Clarity (MEDIUM SEVERITY)**

**Location:** `references/03-coverage-gate.md` line 61, `references/04-review.md` line 44

**Current Pattern:**
```
Coverage gap (line 61):
"Instruct Sentinel to return ONLY the following JSON and nothing else — 
no prose, no explanation: {"status": "done", "test_plan_path": "...", "cases_added": N}"

Shadow findings (line 44):
"Instruct Sentinel to return ONLY the following JSON and nothing else — 
no prose, no explanation: {"status": "done", "test_plan_path": "...", "pr_comment_posted": true, "shadows_addressed": N}"
```

**Issue:** The JSON structures differ between the two Sentinel invocations (coverage-gap vs. shadow-findings). The coverage-gap return includes `cases_added` (a count); the shadow-findings return includes `pr_comment_posted` (a boolean) and `shadows_addressed` (a count). While both are clearly specified, a caller might miss that the return format depends on the re-entry reason.

**Efficient Alternative:** Unify to a single return format with all fields optional:
```json
{
  "status": "done",
  "test_plan_path": "...",
  "cases_added": <N or null>,
  "pr_comment_posted": <true/false or null>,
  "shadows_addressed": <N or null>
}
```

This would reduce cognitive load on the orchestrator and eliminate a subtle source of parsing bugs. Estimated savings: ~5 minutes of orchestrator debugging if a return format is mishandled.

---

### 6. **State File Write Batching (EFFICIENT)**

**Location:** `SKILL.md`, lines 91–100  
**File/Line:** "State writes" section

**Current Pattern:**
```
After every stage transition and on every loop-back to Stage 2, run:
python3 scripts/state.py write \
  --state-file ... \
  --issue {n} --stage {stage} --loop-count {loop_count} \
  [--pr {pr}] [--last-re-entry-reason "..."] ...

Pass only the fields that changed — unchanged fields are merged from the existing state file.
```

**Finding:** State writes are correctly batched as single operations with delta updates. The skill avoids write-read-modify patterns and uses atomic file operations (temp-file rename). This is efficient.

---

## Optimization Opportunities

### Opportunity 1: Stage 5 Post-Merge Parallelization (Impact: Medium)

**Structural Change:** Restructure Stage 5 Execution section to batch CI check and issue-close check in parallel.

**Implementation:**
- After PR merge succeeds, spawn two independent operations:
  - Operation A: `gh run list` (CI status check, advisory only)
  - Operation B: `python3 scripts/check-issue-closed.py` (issue state check)
- Wait for both to complete, process results independently, then proceed to doc update and summary write.

**Code Pattern to Adopt:**
```
1. Merge PR (sequential, required)
2. Parallel batch: [CI check, issue-close check]
3. Process results (doc update, summary write)
```

**Estimated Impact:** 10–15% latency reduction for Stage 5 completion. On typical GitHub API latency (~200–500ms per call), parallelizing 2 independent checks saves ~200–500ms per issue completion.

---

### Opportunity 2: Unify Sentinel Return Formats (Impact: Low-to-Medium)

**Structural Change:** Consolidate `coverage-gap` and `shadow-findings` Sentinel return contracts to a single JSON schema.

**Current State:**
- Coverage gap return: `{"status": "done", "test_plan_path": "...", "cases_added": N}`
- Shadow findings return: `{"status": "done", "test_plan_path": "...", "pr_comment_posted": true, "shadows_addressed": N}`

**Unified Schema:**
```json
{
  "status": "done",
  "test_plan_path": "<path>",
  "cases_added": <N|null>,
  "pr_comment_posted": <boolean|null>,
  "shadows_addressed": <N|null>
}
```

**Rationale:** Eliminates format variance, simplifies orchestrator parsing, reduces cognitive load, prevents mishandling of variant returns.

**Estimated Impact:** ~5 minutes of debugging time saved if a return format mismatch occurs; modest UX improvement for maintainers.

---

### Opportunity 3: Parallel Diff-Cover and Sentinel Briefing (Impact: Low)

**Location:** `references/03-coverage-gate.md`, lines 47–62

**Current Pattern:**
```
<{coverage_threshold}% coverage:
1. Collect uncovered files from coverage report
2. IF tool in [pytest-cov, jacoco]:
     - Verify diff-cover installed
     - Run diff-cover
     - IF diff-cover passes: load Stage 4 (exit)
     - ELSE: continue to Sentinel
3. Invoke Sentinel
```

**Issue:** If coverage is very low (<50%) and the project uses legacy code, the skill will run diff-cover *first*, then invoke Sentinel. These are sequential. However, diff-cover is a gating check (on its result, the flow branches), so full parallelization is risky.

**Acceptable as-is:** The diff-cover guard is a fail-fast optimization that prevents unnecessary Sentinel invocation when legacy code is to blame. Inverting it (invoke Sentinel first, then diff-cover) would add latency. Current sequencing is justified.

---

## What's Already Efficient

1. **Parallel startup config reads** (SKILL.md line 47) — correctly batched.
2. **Read-avoidance guards** (references/04-review.md line 14) — correctly prevents parent-reads-before-delegating.
3. **State file atomicity** (SKILL.md lines 91–100) — atomic writes with delta merges.
4. **Fail-fast validation** (Stage 1, entry-gate) — prerequisites checked before expensive operations.
5. **Loop history tracking** (SKILL.md lines 116–120) — accurate loop instrumentation for resumption and diagnostics.
6. **Subagent failure classification** (SKILL.md lines 180–189) — transient/permanent/unknown distinction enables intelligent retry policies.
7. **Sentinel output format specification** (references/03-coverage-gate.md line 61, references/04-review.md line 44) — constraints on return format are explicit, preventing ambiguity.
8. **Headless substep heartbeats** (SKILL.md lines 156–169) — long-running stages emit progress lines, distinguishing hung from slow processes.

---

## Summary

**Critical Issues:** None detected.

**High-Severity Issues:** None detected.

**Medium-Severity Issues:**
- Stage 5 post-merge operations are serialized when CI check and issue-close check could run in parallel (latency impact: ~200–500ms per completion).
- Sentinel return format variance (coverage-gap vs. shadow-findings) introduces cognitive load but is clearly specified (debugging impact: ~5 min if mishandled).

**Low-Severity Issues:**
- Coverage tool detection env var fallback is reactive rather than proactive (acceptable, not a functional problem).

**Recommendations:**
1. Parallelize Stage 5 post-merge operations (CI check and issue-close check) for immediate latency gains.
2. Unify Sentinel return formats to reduce variance and improve maintainability.
3. No changes to Stage 3 diff-cover sequencing — current fail-fast design is justified.

---

