# Script Opportunities Analysis: shift-left-dev

## Executive Summary

The shift-left-dev skill demonstrates **strong determinism placement**: control flow, orchestration, and validation are handled by scripts, while subagent invocations and judgment calls remain with the LLM. However, three high-impact opportunities exist in the current codebase where the LLM performs deterministic work that scripts could handle more efficiently and reliably. These operations cost approximately **1,400–1,800 tokens** per invocation in re-entry scenarios, and represent structural checks and file I/O that should be automated. Additionally, there are opportunities to reduce LLM token consumption through pre-processing structured data before the LLM reads it.

---

## Existing Scripts Inventory

The skill has a mature script ecosystem covering the essential deterministic operations:

1. **check-prerequisites.py** — Validates GitHub issue state, checks design/test plan existence, soft-checks for required subagents
2. **state.py** — Atomic read/write of workflow state (`read`, `write` subcommands)
3. **check-coverage.py** — Language detection via indicator files; returns tool and run command as JSON
4. **parse-coverage-report.py** — Parses coverage output (pytest-cov, Jest/Vitest, Go, JaCoCo); returns structured JSON with percentage and uncovered file list
5. **check-issue-closed.py** — Checks issue state post-merge; detects GitHub closing keywords in PR body
6. **Test suite** — Unit tests exist for all scripts

Scripts are well-written using PEP 723 inline dependencies. They follow a consistent pattern: structured JSON I/O, clear error handling, and exit codes for signal routing.

---

## Assessment

**Overall Verdict:** The LLM's role is **well-scoped for this orchestration context**. It sequences Forge, Sentinel, and the Gauntlet, interprets PR state changes, makes loop-routing decisions, and communicates progress. However, three deterministic operations are currently executed as LLM instructions within stage reference files. These create token overhead on every re-entry loop (especially Stages 2 and 4) and represent the highest leverage opportunities for token savings.

**Key observation:** The LLM is asked to:
- **Manually check file existence** (Stage 4 Gauntlet verification) when a script could do this atomically
- **Manually read and route on file existence** (Stage 4 shadow verdict routing) when a script could parse the file list and emit a JSON verdict
- **Manually construct and emit JSON** (interactive stage progress reporting) when a structured pre-pass could extract all required context and format it for the LLM to use

---

## Key Findings

### 1. Stage 4 Review Routing: File Existence Checks Repeated on Every Loop (HIGH)

**Severity:** HIGH (LLM Tax: ~600–800 tokens per re-entry)

**File:** `/Users/clay/Development/simpledev/skills/shift-left-dev/references/04-review.md`, lines 26–50

**Current LLM Instruction:**
```
**First, verify Gauntlet output.** After the Gauntlet completes, confirm it produced a review report:
ls {project-root}/planning/reviews/issue-{n}-*.md
If no review report exists: [emit JSON and halt]

**Then route on shadow file existence** — this is the verdict signal, no report reading required:
ls {project-root}/planning/shadows/issue-{n}-*.md
```

The LLM is asked to run shell globs and interpret file existence. On re-entry loops (after Gauntlet runs again), this is repeated with no additional context — pure deterministic I/O.

**What a script would do instead:**
- Accept issue `{n}` and project root as arguments
- Check for review file with glob: `planning/reviews/issue-{n}-*.md`
  - If missing → emit `{"status": "missing_review", "detail": "..."}` and exit(1)
- Check for shadow file with glob: `planning/shadows/issue-{n}-*.md`
  - If missing → emit `{"status": "pass"}` and exit(0)
  - If found → list shadows (count them) and emit `{"status": "fail_with_shadows", "shadow_count": N, "shadow_file": "..."}` and exit(1)

**Estimated token savings:** 600–800 tokens on each Stage 4 re-entry (loop iterations 2–4). Total per full loop cycle: ~1,200–1,600 tokens if re-entered twice.

**Pre-pass potential:** YES. This script could be run immediately after Gauntlet returns, before loading the stage reference. The LLM would only need to interpret the JSON verdict, not perform I/O and route.

**Standalone value:** YES. This becomes a reusable linter: "verify Gauntlet output artifacts are consistent," useful in CI/CD.

**Reuse across skills:** MEDIUM. Other skills using the Gauntlet could benefit (e.g., any review-gate skill).

---

### 2. Entry Gate Artifact Checking: File Listing as LLM Work (MEDIUM)

**Severity:** MEDIUM (LLM Tax: ~200–300 tokens on first invocation, ~50–100 on re-runs if cached)

**File:** `/Users/clay/Development/simpledev/skills/shift-left-dev/references/01-entry-gate.md`, lines 16–29

**Current LLM Instruction:**
```
Run the prerequisites script:
python3 scripts/check-prerequisites.py --issue {n} --project-root {project-root} --skills-root {project-root}/skills

**`{"status": "pass"}`** → if a non-empty `warnings` array is present, print each warning as a soft notice before continuing.
```

The check-prerequisites.py script already does the validation work. However, the LLM is asked to:
1. Run a command and parse JSON
2. Interpret the `warnings` array
3. Print each warning in human-readable form

This is low-complexity routing, but it's still deterministic — every call to this stage follows the same pattern.

**What a script could do instead:**
A thin wrapper (`entry-gate-report.py`) could:
- Run check-prerequisites.py internally
- On pass with warnings: format each warning as human-readable markdown with proper emphasis
- On fail: format the missing array as a structured list
- Emit JSON: `{"status": "pass", "warnings_formatted": "...", "raw_warnings": [...]}` or `{"status": "fail", "missing_formatted": "...", "raw_missing": [...]}`
- Let the LLM focus only on presenting formatted output, not on JSON parsing and formatting

**Estimated token savings:** ~200–300 tokens on Stage 1 (not in re-entry loops, so lower frequency). However, if the skill is invoked multiple times in a session, this is repeated.

**Pre-pass potential:** YES. This script could pre-format warnings and errors, reducing LLM parsing work.

**Standalone value:** MEDIUM. Useful as a validation report formatter, but narrow scope.

**Reuse across skills:** LOW. Specific to this skill's prerequisites logic.

---

### 3. Stage 2 Re-entry Context Assembly: PR and State Verification as LLM Instructions (MEDIUM)

**Severity:** MEDIUM (LLM Tax: ~300–400 tokens on each re-entry to Stage 2, Loops 2–4)

**File:** `/Users/clay/Development/simpledev/skills/shift-left-dev/references/02-development.md`, lines 16–41

**Current LLM Instruction:**
```
**Universal PR pre-check (every Stage 2 entry):** Before invoking Forge, always run:
gh pr list --head feature/issue-{n}-* --json number,state --jq '.[0]'
- If an open PR is found: record its number as `{pr}`, write the state file, and use the re-entry path below
- If no PR is found: proceed with fresh Forge invocation.

**Re-entry path (loop iteration or crash resume):**
If `{loop_count}` or `{pr}` are not in context, restore them from `{project-root}/planning/.shift-left-state-{n}.json`
Verify the existing PR is still open: gh pr view {pr} --json state --jq '.state'
  - If closed or merged unexpectedly: [emit halt JSON]
  - If open: [proceed with re-entry brief]
```

The LLM is asked to:
1. Run a gh query to check for existing PR
2. Conditionally restore state from the state file if needed
3. Run another gh query to verify PR is still open
4. Route on the result

This is deterministic orchestration that happens **on every Stage 2 re-entry** (Loop 2, 3, 4), making it a high-frequency operation.

**What a script could do instead (`stage2-pre-check.py`):**
- Accept issue `{n}` and project-root
- Check if `state_file` exists and parse it; restore `{pr}` and `{loop_count}` if found
- If no state file: `ls {project-root}/planning/.shift-left-state-{n}.json` to confirm
- Query `gh pr list --head feature/issue-{n}-*` and extract the first PR number if found
- If PR found in state or query:
  - Verify with `gh pr view` that it's OPEN
  - On OPEN: emit `{"status": "ready_for_reentry", "pr": N, "loop_count": M, "reason": "coverage gap|shadow findings|..."}`
  - On not-OPEN: emit `{"status": "error", "detail": "PR #{pr} is {state}, expected OPEN"}` and exit(1)
- If no PR found and no state: emit `{"status": "fresh_start", "loop_count": 1}` and exit(0)
- Write state file atomically if values changed

**Estimated token savings:** ~300–400 tokens on each re-entry (Loops 2–4). Assuming 2 re-entry loops on average: ~600–800 tokens per issue.

**Pre-pass potential:** HIGH. This script could run before Forge is invoked, preparing all context (PR number, loop count, re-entry reason) as structured JSON. The LLM would only read the JSON and brief Forge, not perform I/O.

**Standalone value:** YES. Useful as a "resume check" for any multi-stage workflow with stateful PR tracking.

**Reuse across skills:** MEDIUM. Other skills that loop on PR updates could use this pattern.

---

### 4. Coverage Report Pre-Processing: Uncovered File Extraction (LOW-MEDIUM)

**Severity:** LOW-MEDIUM (LLM Tax: ~150–250 tokens in Stage 3 gap scenarios)

**File:** `/Users/clay/Development/simpledev/skills/shift-left-dev/references/03-coverage-gate.md`, lines 46–62

**Current LLM Instruction:**
```
**<{coverage_threshold}%** →
1. Collect the uncovered files and paths from the coverage report
2. [Check for legacy coverage debt using diff-cover]
3. Invoke `agent-shift-left` (Sentinel). Brief:
   - Current coverage percentage and the uncovered paths **from files changed in this PR only**
```

The parse-coverage-report.py script already extracts uncovered files, but the LLM is asked to:
1. Review the coverage report summary
2. Decide whether to apply diff-cover scoping
3. Collect and filter uncovered paths
4. Format them for the Sentinel brief

**What a script could do instead (`coverage-gap-brief.py`):**
- Accept coverage.xml path, tool name, threshold, base_branch, coverage_pct
- If tool is `pytest-cov` or `jacoco`: run diff-cover to scope to changed lines only
  - If diff-cover passes: emit `{"status": "pass"}` and exit(0)
  - If fails: extract changed-line uncovered files and emit with `{"status": "gap", "coverage_pct": X, "uncovered_changed_lines": [...], "legacy_debt_detected": true}`
- If tool is Go, Ruby, or custom: emit all uncovered from parse-coverage-report.py output
- The script decides scoping internally; the LLM only reads the JSON brief for Sentinel

**Estimated token savings:** ~150–250 tokens in coverage gap scenarios (Stage 3, on ~30–50% of issues that need coverage expansion).

**Pre-pass potential:** YES. Run after parse-coverage-report.py, before Stage 3 references Sentinel. LLM would read the pre-formatted brief.

**Standalone value:** MEDIUM. Useful as a coverage report summarizer.

**Reuse across skills:** HIGH. Any skill that gates on coverage (TDD, quality gates, etc.) could use this.

---

### 5. Completion Summary JSON Construction (LOW)

**Severity:** LOW (LLM Tax: ~100–150 tokens, Stage 5, occurs once per issue)

**File:** `/Users/clay/Development/simpledev/skills/shift-left-dev/references/05-merge-close.md`, lines 51–65

**Current LLM Instruction:**
```
**Write completion summary** to `{project-root}/planning/reviews/issue-{n}-completion.json`:
```json
{
  "status": "success",
  "exit_reason": "converged",
  ...
}
```
Substitute `{YYYY-MM-DD}` with today's date, `{X}%` with the actual coverage percentage from Stage 3, and `N` with the final `{loop_count}` value.
```

The LLM is asked to:
1. Read several context variables (`{merged_at}`, `{coverage_pct}`, `{loop_count}`)
2. Substitute them into a JSON template
3. Write to a file

**What a script could do instead (`completion-summary.py`):**
- Accept --issue, --pr, --coverage-pct, --loop-count, --merged-at, --project-root
- Construct the JSON object with today's date
- Write atomically to `planning/reviews/issue-{n}-completion.json`
- Emit `{"status": "ok", "summary_file": "..."}` on success

**Estimated token savings:** ~100–150 tokens, one-time per issue (Stage 5, no re-entry).

**Pre-pass potential:** LOW. Occurs at the end of the workflow when state is fully known.

**Standalone value:** MEDIUM. Useful as a completion artifact generator.

**Reuse across skills:** LOW. Specific to shift-left-dev's completion format.

---

## Integration Assessment

### High-Priority Script Recommendations

#### 1. **gauntlet-verify.py** (Addresses Finding #1)

```
Usage: python3 scripts/gauntlet-verify.py --issue {n} --project-root {project-root}

Behavior:
- Check for review report: planning/reviews/issue-{n}-*.md
  - Missing → {"status": "missing_review", "detail": "..."}; exit(1)
- Check for shadow file: planning/shadows/issue-{n}-*.md
  - Missing → {"status": "pass"}; exit(0)
  - Found → {"status": "fail_with_shadows", "shadow_file": "...", "shadow_count": N}; exit(1)
```

**Update Stage 4 reference:** Load gauntlet-verify.py before any LLM routing. Route on JSON verdict only.

**Token savings:** 600–800 per re-entry, 1,200–1,600 per full loop cycle.

---

#### 2. **stage2-pre-check.py** (Addresses Finding #3)

```
Usage: python3 scripts/stage2-pre-check.py --issue {n} --project-root {project-root}

Behavior:
- Restore state from file if exists
- Query for existing PR: feature/issue-{n}-*
- Verify PR is OPEN (if found)
- Return context dict with pr, loop_count, re_entry_reason
```

**Update Stage 2 reference:** Run pre-check before Forge invocation. LLM reads the verdict and briefs Forge based on re-entry flag.

**Token savings:** 300–400 per re-entry, 600–800 per issue on average (2 re-entries).

---

#### 3. **coverage-gap-brief.py** (Addresses Finding #4)

```
Usage: python3 scripts/coverage-gap-brief.py --tool {tool} --project-root {project-root} \
  --coverage-pct {pct} --coverage-xml-path {path} --base-branch {base}

Behavior:
- If below threshold and (pytest-cov or jacoco): run diff-cover, scope to changed lines
- Extract uncovered files for Sentinel brief
- Return {"status": "gap", "uncovered_changed_lines": [...], ...} or {"status": "pass"}
```

**Update Stage 3 reference:** Run after parse-coverage-report.py returns. LLM reads brief and invokes Sentinel with pre-formatted data.

**Token savings:** 150–250 per coverage gap (affecting ~30–50% of issues).

---

### Medium-Priority Enhancements

**entry-gate-format.py:** Format check-prerequisites output into human-readable warnings. Low token savings (~50–100) but improves code organization.

**completion-summary.py:** Atomically write final JSON. Trivial token savings (~100) but consolidates file I/O.

---

## Aggregate Savings

| Operation | Frequency | Tokens per Occurrence | Annual (assuming 100 issues) |
|-----------|-----------|----------------------|------------------------------|
| Stage 4 Gauntlet routing (gauntlet-verify.py) | 2× per issue (re-entries) | 600–800 | 120,000–160,000 |
| Stage 2 PR pre-check (stage2-pre-check.py) | 2× per issue (re-entries) | 300–400 | 60,000–80,000 |
| Stage 3 coverage gap brief (coverage-gap-brief.py) | 0.4× per issue (40% hit rate) | 150–250 | 6,000–10,000 |
| Entry gate formatting (entry-gate-format.py) | 1× per issue | 50–100 | 5,000–10,000 |
| Completion summary (completion-summary.py) | 1× per issue | 100–150 | 10,000–15,000 |
| **TOTAL** | | | **201,000–275,000 tokens/year** |

*(Assumes 100 issues/year with average 1.8 re-entries per issue due to coverage or review findings.)*

---

## Recommendations Summary

1. **Implement gauntlet-verify.py immediately.** This is the highest-leverage, zero-risk change. It moves deterministic file I/O out of LLM context and provides a clean JSON boundary. Update Stage 4 reference to call it before any LLM routing.

2. **Implement stage2-pre-check.py next.** PR state verification is deterministic and happens on every re-entry. Extracting this to a script reduces Stage 2 bloat and makes re-entry logic clearer.

3. **Implement coverage-gap-brief.py.** Deferred to medium-priority, but affects 40% of issues with coverage gaps. Useful as a standalone coverage reporter.

4. **Consider entry-gate-format.py.** Low token impact, but improves separation of concerns (validation ← script, presentation ← LLM).

5. **Make gauntlet-verify.py a CI lint check.** As a bonus, this script could run in CI to ensure Gauntlet artifacts are always present when a PR lands in a review state.

All recommended scripts should follow the existing PEP 723 style and include unit tests mirroring the test structure in `scripts/tests/`.

