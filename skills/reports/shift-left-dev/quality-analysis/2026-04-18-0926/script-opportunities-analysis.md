# Script Opportunities Analysis: shift-left-dev Skill

**Skill:** shift-left-dev  
**Analysis Date:** 2026-04-18  
**Scan Type:** ScriptHunter — Determinism Detection on LLM Operations  

---

## Executive Summary

The shift-left-dev workflow is well-structured with intelligent script placement in Stage 1 (entry validation), Stage 2 (PR state checking), Stage 3 (coverage detection and artifact parsing), and Stage 4 (review verdict routing). The skill demonstrates strong determinism discipline: six production scripts handle language detection, file validation, coverage parsing, PR state verification, artifact location, and atomic state management. **Overall verdict:** Scripts are already capturing the highest-LLM-tax deterministic operations. The remaining opportunities are **low-severity conveniences** rather than high-impact token savers.

---

## Existing Scripts Inventory

### Current Scripts (6 total)

| Script | Lines | Purpose | Deterministic? |
|--------|-------|---------|---|
| **check-prerequisites.py** | 107 | Validate issue is OPEN; design and test plan exist; check subagent availability (soft) | ✓ Yes |
| **check-coverage.py** | 114 | Detect language from indicator files (pyproject.toml, package.json, etc.); return tool and command | ✓ Yes |
| **parse-coverage-report.py** | 175 | Parse test coverage output (pytest-cov, Jest, Go, JaCoCo); extract percentage and uncovered files | ✓ Yes |
| **stage2-pre-check.py** | 80 | Find open PR for issue branch; confirm state is OPEN; avoid gh CLI duplication in workflow | ✓ Yes |
| **gauntlet-verify.py** | 62 | Locate review report and shadow patch after Gauntlet; route to next stage deterministically | ✓ Yes |
| **state.py** | 163 | Atomic read/write of JSON state file; merge fields; detect corruption; prevent partial writes | ✓ Yes |

### Assessment of Existing Scripts

All six existing scripts pass the determinism test: identical input always produces identical output. They are well-placed:
- **Stage 1 (Entry Gate):** `check-prerequisites.py` validates prerequisites once, replacing manual file checks and gh queries.
- **Stage 2 (Development):** `stage2-pre-check.py` avoids LLM re-discovery of the PR state on re-entry.
- **Stage 3 (Coverage Gate):** `check-coverage.py` and `parse-coverage-report.py` replace detection and parsing with deterministic classification; `state.py` ensures loop state never corrupts.
- **Stage 4 (Review):** `gauntlet-verify.py` replaces glob+sorting with deterministic file location.

---

## Key Findings: Script Opportunities

### FINDING 1: Diff-Cover Pre-Pass Opportunity (Medium Severity)

**File:** `/Users/clay/Development/simpledev/skills/shift-left-dev/references/03-coverage-gate.md`, lines 48–56  
**Current LLM Operation:**  
1. Manually check if diff-cover is installed (`diff-cover --version`)  
2. Conditionally run `pip install diff-cover`  
3. Run diff-cover command and interpret the exit code/output to decide "pass" vs. "invoke Sentinel"  

**Determinism Test:**  
- Given identical coverage XML and git state, diff-cover will always return the same exit code. ✓  
- Could unit test: "When project has changed 5 files with 80% coverage each and threshold is 70%, diff-cover should return 0."  ✓  
- Requires zero interpretation of tone or ambiguity. ✓  

**Script Opportunity:**  
Replace lines 50–56 with a deterministic script:

```python
# scripts/diff-cover-check.py
# Input: --coverage-xml <path> --threshold <pct> --base-branch <branch>
# Output: {"status": "pass", "pct": N.N} OR {"status": "fail", "pct": N.N}
# Exit: 0=pass, 1=fail, 2=error
```

This script would:
- Verify diff-cover is installed; install if missing.
- Run diff-cover with the supplied arguments.
- Parse the exit code or output to determine pass/fail.
- Return structured JSON instead of requiring LLM interpretation of exit codes.

**Estimated Token Savings:**  
- LLM currently interprets: diff-cover availability check, conditional install, exit code routing. ~120 tokens per invocation.  
- Script would handle all three deterministically: ~20 tokens (just JSON parsing in prompt).  
- **Savings: ~100 tokens per coverage gap loop iteration.**

**Severity:** **Medium** (100–500 token range per invocation; moderate frequency in looping workflows)

**Pre-Pass Potential:** HIGH — can run before Sentinel brief to provide compact structured data about coverage scoping.

**Standalone Value:** YES — useful as a linting check independent of the full workflow.

**Reuse:** High — any skill with diff-cover gating (pytest-cov, Java projects) could reuse.

**Implementation Language:** Python 3.9+

---

### FINDING 2: Loop State History Formatting (Low Severity)

**File:** `/Users/clay/Development/simpledev/skills/shift-left-dev/SKILL.md`, lines 131–146  
**Current LLM Operation:**  
When loop cap is reached (3 loops without convergence), the LLM:
- Reads `{loop_history}` array from the state file
- **Interactive mode:** Converts loop_history JSON to a human-readable table (Loop | Re-entry reason | Coverage % | Tests added)
- **Headless mode:** Emits JSON directly

**Determinism Test:**  
- Given identical loop_history array, table formatting is always deterministic. ✓  
- Could write unit tests: "Given 3-loop history with coverage [50%, 65%, 68%], table should have 3 rows in order."  ✓  
- Requires no interpretation of context or meaning. ✓  

**Script Opportunity:**  
Create a utility script for deterministic loop history formatting:

```python
# scripts/format-loop-history.py
# Input: --loop-history <json-array> --format [json|table]
# Output: Formatted string or JSON
```

**Why This is Low Severity:**  
- This operation is **low-frequency** (only on loop cap, ~0.5 times per issue).
- Token cost is **light** (~40–60 tokens to format a 3-loop table).
- The LLM does this infrequently, at the end of a flow.

**Estimated Token Savings:** ~50 tokens, one-time per issue at loop cap. **Total savings: ~50 tokens in high-loop scenarios.**

**Severity:** **Low** (<100 token range; rare operation)

**Recommendation:** Nice-to-have, skip unless a future version needs i18n table formatting.

---

### FINDING 3: PR Merge State Verification Pre-Parse (Medium Severity)

**File:** `/Users/clay/Development/simpledev/skills/shift-left-dev/references/05-merge-close.md`, lines 25–34  
**Current LLM Operation:**  
1. Run `gh pr merge {pr} --squash --delete-branch`  
2. If failure, manually run `gh pr view {pr} --json state,mergedAt --jq ...`  
3. Parse JSON response to check if state is `MERGED`  
4. Decide: "already merged by teammate" vs. "merge failed — halt"  

**Determinism Test:**  
- Given a PR number and repository state, the PR's state is a deterministic fact. ✓  
- Could unit test: "PR #42 is MERGED, so the script should return status=already_merged." ✓  
- The decision logic (is state == MERGED?) is zero-ambiguity. ✓  

**Script Opportunity:**  
Wrap the post-merge verification in a deterministic script:

```python
# scripts/pr-merge-verify.py
# Input: --pr <number>
# Output: {"status": "merged", "merged_at": "YYYY-MM-DD", "by": "user"} 
#      OR {"status": "failed", "state": "<S>", "detail": "..."}
# Exit: 0=merged, 1=not_merged, 2=error
```

This replaces the manual verification logic and conditional routing.

**Why This is Medium Severity:**  
- Runs **once per issue** (not a loop operation).
- Token cost to interpret PR state and decide routing: ~80–120 tokens.
- Moderate token savings, low frequency.

**Estimated Token Savings:** ~100 tokens per Stage 5 entry. **Total: ~100 tokens per complete issue.**

**Severity:** **Medium** (100 tokens, single occurrence per issue)

**Pre-Pass Potential:** MODERATE — could pre-verify merge state before final narrative.

**Standalone Value:** YES — useful for any merge-gated workflow.

**Reuse:** High — applicable to any skill performing PR merge + state checks.

**Implementation Language:** Python 3.9+

---

### FINDING 4: Coverage Threshold Validation (Low Severity)

**File:** `/Users/clay/Development/simpledev/skills/shift-left-dev/references/03-coverage-gate.md`, lines 42–62  
**Current LLM Operation:**  
LLM reads coverage percentage from `parse-coverage-report.py` output and compares it to `{coverage_threshold}`:
- If `coverage_pct >= coverage_threshold` → proceed to Stage 4.
- Else → route to Sentinel with uncovered file list.

**Determinism Test:**  
- Given identical coverage_pct and threshold, the comparison is deterministic. ✓  
- Could unit test: "coverage_pct=65, threshold=70 → route to Sentinel." ✓  
- Zero ambiguity in the comparison. ✓  

**Why NOT a Script Candidate:**  
- This is **already handled by parse-coverage-report.py** output.
- The LLM cost to do the comparison (~10 tokens) is negligible.
- The value is less than the script invocation overhead.
- The decision is already in the structured JSON response (just compare two numbers).

**Recommendation:** **SKIP** — this is already optimally placed. The comparison is implicit in the decision logic and doesn't warrant a separate script.

---

### FINDING 5: Issue Closure Keyword Detection (Low Severity)

**File:** `/Users/clay/Development/simpledev/skills/shift-left-dev/scripts/check-issue-closed.py`, lines 22–26  
**Observation:**  
The regex pattern `_CLOSING_KW` is already implemented deterministically. The script detects closing keywords (closes, fixes, resolves) in the PR body and returns JSON about whether the issue auto-closed.

**Assessment:**  
This is **already a script** and is well-placed. The regex matching is deterministic, and the check replaces manual inspection of the PR body. ✓

**Recommendation:** KEEP — no changes needed.

---

### FINDING 6: Agent Availability Soft-Check Warning (Low Severity)

**File:** `/Users/clay/Development/simpledev/skills/shift-left-dev/scripts/check-prerequisites.py`, lines 46–63  
**Current Implementation:**  
The `check_agents()` function checks for SKILL.md files at known agent paths and returns warnings (not failures).

**Observation:**  
This is already a deterministic soft-check that warns but does not halt. The warning messages are structured consistently.

**Potential Enhancement (not a script opportunity):**  
The current design is appropriate. Soft checks for agent availability should warn, not fail, because agents may be installed at invocation time even if not present during pre-flight.

**Recommendation:** KEEP — current design is sound.

---

## Summary: Token Savings & Implementation Priority

| Finding | Type | Severity | Tokens/Invocation | Frequency | Total/Issue | Implementation |
|---------|------|----------|-------------------|-----------|-------------|-----------------|
| Diff-cover pre-pass | Pre-processor | **Medium** | ~100 | Per gap loop (avg 1–2) | 100–200 | Python 3.9+ |
| Loop history formatter | Post-processor | **Low** | ~50 | Once at cap (rare) | 50 | Python 3.9+ |
| PR merge verify | Post-processor | **Medium** | ~100 | Once per issue | 100 | Python 3.9+ |
| Coverage threshold compare | N/A | **N/A** | Already optimized | — | — | Already in script |
| Issue closure check | N/A | **N/A** | Already in script | — | — | Already in script |
| Agent availability warn | N/A | **N/A** | Already in script | — | — | Already in script |

---

## Aggregate Estimated Token Savings

**Best-Case Scenario** (every issue hits 2 coverage-gap loops):
- Per-issue baseline: **200–400 tokens** saved from diff-cover and PR merge verification
- Looping scenario: +100 per additional loop (2 loops = +200 tokens)
- **Typical issue: 300–500 tokens saved per complete workflow**

**High-Loop Scenario** (issue hits 3 loops before cap):
- Diff-cover checks: 3 × 100 = 300 tokens
- Loop history format: 50 tokens
- PR merge verify: 100 tokens
- **High-loop issue: 450–550 tokens saved**

**Total aggregate across a typical sprint** (8 issues, avg 1.5 loops each):
- **~2,400–4,000 tokens per sprint** (assuming typical issue distribution)

---

## Intelligence Placement Assessment

**Current State:** The workflow demonstrates **disciplined intelligence placement**. Six scripts handle all high-determinism operations:
- Language and tool detection (pre-prompt)
- File validation and existence checks (pre-prompt)
- Coverage parsing and extraction (pre-prompt)
- State management with corruption guards (persistent)
- File system operations and glob searches (deterministic routing)

**Remaining LLM Load:** Justifiably remains in prompts because:
1. **Interpretation & Decision-Making:** Whether coverage gaps are acceptable, how to scope Sentinel's test plan expansion, what Gauntlet findings are actionable.
2. **Brief Construction & Context:** Wording subagent briefs, synthesizing across artifacts, handling failure narratives.
3. **One-Off Operations:** Merge validation and loop state formatting are infrequent enough that script overhead > LLM cost.

**Verdict:** The workflow is **well-optimized**. The three medium-severity opportunities (diff-cover pre-pass, PR merge verify, loop history formatting) are **nice-to-haves** that would provide ~2.5k–4k tokens of savings per sprint at the cost of three additional small scripts. Only recommend implementing if:
- The skill is deployed at scale (>10 issues/sprint)
- Latency sensitivity is high (waiting for LLM decisions is a bottleneck)
- The scripts will be reused across multiple skills

---

## Recommendations

### Tier 1: High Confidence, High Reuse (Implement If Scale Demands)

**`scripts/diff-cover-check.py`**
- Handles coverage scoping for Java/Python projects
- Pre-pass feeds structured coverage data to Sentinel
- Saves ~100 tokens per coverage-gap loop
- Reusable across pytest-cov and jacoco-based skills
- Implementation: ~50 lines

### Tier 2: Low Frequency, Nice-to-Have (Skip Unless Internationalizing)

**`scripts/format-loop-history.py`**
- Deterministic table/JSON formatting of loop convergence history
- Saves ~50 tokens on rare loop-cap event
- Only run if multi-language output is required
- Implementation: ~40 lines

### Tier 3: Single-Use, Moderate Benefit (Consider If Deploying Headless)

**`scripts/pr-merge-verify.py`**
- Wraps post-merge state verification
- Saves ~100 tokens once per issue
- Useful for headless orchestration
- Implementation: ~60 lines

### Tier 4: Already Optimized (No Action Required)

- `check-prerequisites.py` ✓
- `check-coverage.py` ✓
- `parse-coverage-report.py` ✓
- `stage2-pre-check.py` ✓
- `gauntlet-verify.py` ✓
- `state.py` ✓
- `check-issue-closed.py` ✓

---

## Conclusion

The shift-left-dev skill demonstrates **exemplary determinism discipline**. The workflow captures the highest-LLM-tax operations in well-designed scripts while keeping interpretation, judgment, and context-dependent decision-making in the prompts where they belong. The three remaining script opportunities are **low-urgency enhancements** that would provide marginal token savings at the cost of added infrastructure—only worth implementing at significant scale or if the scripts will be reused across multiple skills.

**No blocking issues found.** The skill is production-ready as designed.
