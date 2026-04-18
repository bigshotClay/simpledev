# Shift-Left Dev: Creative Edge-Case & Experience Innovation Scan

## Skill Understanding

`shift-left-dev` is a TDD workflow orchestrator that conducts issues from design through merged PR, sequencing three subagents (Forge, Sentinel, Gauntlet) across 5 stages with coverage gating, loop-back mechanics for gaps, and state persistence for resume/crash recovery. The primary user is a developer starting an issue (interactive) or CI automation invoking it headless. It assumes design and test plan artifacts pre-exist, GitHub connectivity is reliable, and the codebase has at least a detected test coverage tool.

## User Journeys

### Archetype 1: First-Timer (New to shift-left workflow)

**Narrative:** Developer invokes `shift-left-dev --issue 42` for their first time. They follow the happy path: Entry Gate validates everything, Forge opens a PR, coverage passes at 72%, Gauntlet approves, PR merges.

**Friction Points:**
- **Entry Gate warnings hidden in soft notices** — if an agent is missing, the script warns but proceeds. Developer reaches Stage 2, tries to invoke Forge, and gets a "skill not found" error. They don't understand this was predictable.
- **Cryptic stage headers in interactive mode** — `[Shift-Left | Stage 2/5 | Loop 1]` is terse; first-timer has no context for what "Forge briefed" vs "PR verification" means.
- **No progress visibility during long stages** — Stage 2 (Forge dev) can take 10+ minutes. First-timer sees nothing between "Stage 2 loaded" and "PR is now open." Are they stuck?
- **Loop mechanics unexplained on re-entry** — if coverage fails (62%), they're told "Coverage gap — 62% coverage, needed ≥70%, 3 test cases added" but no context: "You will now loop back to Stage 2. Sentinel added tests. Forge will re-implement using resume-from-update."

**Bright Spots:**
- Prerequisites check is explicit and actionable ("Test plan not found at planning/test-plans/issue-42-plan.md").
- State file enables graceful crash recovery — user can resume from where they left off without losing work.
- Merge & Close narrative ("Issue #42 is complete. PR #123 was merged on 2026-04-18...") is celebratory and clear.

### Archetype 2: Expert (Power User)

**Narrative:** Senior developer knows shift-left by heart, wants to ship fast. They run `--start-stage 3 --issue 42` to skip straight to coverage gating (PR already exists from manual work).

**Friction Points:**
- **No fast-track for "I'm confident in my coverage"** — if they achieve 68% but have high confidence the remaining 2% is untestable (e.g., platform-specific fallbacks), they must loop back to Sentinel, get 3 more tests added, and re-implement. No `--override-coverage` flag or "expert mode."
- **Design refresh assumes problem, not iteration** — `--refresh-design` requires explicit re-invocation each loop. Expert may want to micro-iterate design mid-development without re-running the full Architect. Current model: "hit the architecture problem, explicitly opt into refresh."
- **No way to skip the Gauntlet if you've already reviewed** — you can't say "I did my own review, trust me." The Gauntlet always runs and you always loop on Medium+ findings.
- **Loop history visibility only at cap** — expert wants to see a convergence table after each loop, not just at loop cap. "Loop 2: coverage 65%, +5 tests" would help them anticipate whether they'll hit the cap.

**Bright Spots:**
- `--start-stage` is present and resumable.
- State file is atomic and merge-preserving (temp-file rename avoids corruption).
- Headless mode is well-specified for CI integration.

### Archetype 3: Confused User (Wrong Intent)

**Narrative:** User runs `shift-left-dev --issue 999` (issue doesn't exist) or with a closed issue, or in a non-git directory.

**Friction Points:**
- **Halts are clear but offer no recovery path from some errors** — "Issue #999 not found or already closed. Verify the issue number and rerun." But what if the issue was just closed by a teammate? The user doesn't know whether to create a new issue or if there's a shared context they should check first.
- **Missing design/test plan error is prescriptive but assumes solo development** — "run the Architect agent to generate the design" — but what if the design already exists in another branch? Or was created locally but not committed? No guidance on checking the actual state.
- **Non-git repo halt doesn't offer workaround** — "Run shift-left-dev from within a git repository." But a user in a mono-repo might not be at the root. No suggestion: "Run from {project-root} (e.g., `cd $(git rev-parse --show-toplevel)`)"

**Bright Spots:**
- Prerequisites script catches issues early (Stage 1).
- JSON output in headless mode is machine-parseable, enabling wrapper scripts to provide better UX.

### Archetype 4: Edge-Case User (Valid but Unexpected Input)

**Narrative:** Developer uses the skill in unusual but valid ways.

**Friction Points:**
- **Coverage threshold override is global, not per-language** — `--coverage-threshold 80` applies to pytest-cov and jest identically. But Python codebases often have 80%+ coverage norms while Go projects think 60% is respectable. No per-tool defaults.
- **Diff-cover assumption: XML exists and is fresh** — "defaults to `coverage.xml`". But some projects run pytest-cov and save to `build/coverage.xml` or `.coverage`. Diff-cover invocation assumes the XML is from the current commit. If coverage was stale, user gets a false "coverage passed" verdict without realizing the report is old.
- **PR branch name assumption** — scripts assume PR branch is `feature/issue-{n}-*`. If user manually created a PR on a different branch, `stage2-pre-check.py` won't find it. You get "no PR found, starting fresh Forge invocation" → Forge opens a second PR.
- **Sentinel return contract is strict** — "return ONLY the following JSON and nothing else — no prose, no explanation: `{"status": "done", ...}`" But what if Sentinel's response includes a markdown block with JSON in it? Parser will fail. No fallback: "extract JSON from response if present."
- **Loop history lost on corruption** — if state file corrupts mid-loop, the `{loop_history}` field is lost. On recovery, convergence table is incomplete.

**Bright Spots:**
- Coverage command override via `--coverage-command` is flexible.
- Base branch override (`--base-branch`) enables multi-target workflows.

### Archetype 5: Hostile Environment (External Dependencies Fail)

**Narrative:** Developer's system or repo is in an unusual state.

**Friction Points:**
- **gh CLI timeout is silent to user** — Stage 2 pre-check calls `gh pr list --head feature/issue-42-*`. If gh is slow or network is flaky, it times out (30s) and returns exit code 2 ("error"). User sees: "gh CLI failed — check gh auth and repo access." But the real issue is network, not auth. No retry logic or timeout adjustment.
- **Coverage tool not installed, no graceful guidance** — `check-coverage.py` detects Python but no pytest-cov. It returns `install_command: "uv add --dev pytest-cov"`. But if user runs `uv add` in a venv, it may silently fail. No post-install verification. User runs coverage tool anyway, it fails, and they're confused by the error message.
- **Diff-cover unavailable silently degrades** — "First verify diff-cover is installed: `diff-cover --version`. If not installed, run `pip install diff-cover`". But the instructions are in the Stage 3 reference doc, not enforced in code. If user doesn't read carefully, they skip diff-cover and get false "coverage passed" on partial coverage.
- **Sentinel failure classification can be vague** — "failure_class: unknown" when Sentinel crashes. What does the user do? "Unknown" tells them nothing about whether to retry or investigate the agent. No examples: "Sentinel crashed mid-execution — typical causes: memory limit exceeded, file system full, subagent internal error."
- **State file corruption has no easy reset** — User must manually delete `.shift-left-state-{n}.json`. If they delete the wrong file or miss it, the state persists and they're confused about what's stale.

**Bright Spots:**
- State file atomic write (temp-file rename) prevents partial corruption.
- Subagent failure handling is explicit: exit reason, agent name, and failure_class fields in JSON.
- `--abandon` flag provides a clean reset path.

### Archetype 6: Automator (CI Pipeline / Headless Mode)

**Narrative:** CI invokes `shift-left-dev --headless --issue 42` in a scheduled job or PR workflow.

**Friction Points:**
- **Heartbeat emissions are sparse during long waits** — Stage 2 substep emissions ("forge_briefed", "pr_verification") are emitted *before* each action, not *after*. If Forge takes 15 minutes, CI sees: `{"status":"in_progress","stage":2,"substep":"forge_briefed",...}` at t=0s and nothing until Forge finishes. CI orchestrator times out thinking the process hung. No configurable heartbeat interval.
- **JSON output is not streamed** — all progress lines go to stdout. If orchestrator needs to parse final status while capturing logs, it must read entire stdout, parse JSON lines, and extract the last one. No way to emit to stderr or a sidecar channel.
- **Coverage percentage not emitted until Stage 5** — CI wants to know "coverage achieved: 72%" as soon as Stage 3 completes. But it's not in the headless output until final success JSON. Orchestrator must poll the state file.
- **Loop cap halts with JSON, but convergence_summary is absent in non-cap halts** — If the script halts for "entry_gate_failure", there's no convergence summary (because there were no loops). But if it halts on loop_cap, the summary is present. CI parser must handle both patterns.
- **No structured artifact paths in final output** — success JSON includes `"artifacts": {"design": "...", "test_plan": "...", "review_report": "..."}`. But it's a flat object. If you want to download artifacts, you get absolute paths. No standardized artifact roles (e.g., "design", "tests_added_count", "coverage_achieved") that could be extracted programmatically.

**Bright Spots:**
- Headless mode exists and is well-specified.
- Exit codes are used: 0=success, non-zero=failure.
- JSON output is structured and parseable.
- Stage and loop counts are emitted for progress tracking.

## Headless Assessment

### Current Implementation Quality

**Strengths:**
- **Explicit output contract** — SKILL.md §Headless Output Contract defines all emission formats with field precision.
- **Atomic state persistence** — `state.py` uses temp-file rename to prevent partial writes, enabling safe resume.
- **Structured routing** — Every terminal exit emits JSON with consistent `status` field; exit reasons are enumerated.
- **Substep heartbeats** — Stage 2 and 3 emit progress lines at labeled substeps, enabling hung-process detection.

**Gaps:**
1. **Heartbeat interval not configurable** — CI orchestrators may need different timing thresholds. No `--heartbeat-interval` flag.
2. **Coverage percentage not available mid-stream** — CI wants to know coverage *immediately* after Stage 3, not wait for merge. Coverage pct is in state file but not in Stage 3 progress emission.
3. **No artifact streaming or sidecar channel** — All output to stdout. Large artifacts (review reports) are not separately channeled.
4. **Convergence summary structure inconsistent** — Present only when `exit_reason == "loop_cap"`, absent for other halts. Orchestrators must handle both patterns.
5. **No final artifact inventory in success output** — `artifacts` field lists paths, but doesn't include artifact *sizes*, *creation times*, or roles. No way to verify completeness programmatically.
6. **Missing re-entry context in progress emissions** — When looping back to Stage 2, the reason (coverage gap vs. shadow findings) is not emitted until the re-entry narrative. Orchestrator must wait for verbose output to parse the reason.

### Headless Path Quality Issues

- **Language undetected halt path:** In headless mode, if `COVERAGE_CMD` env var is set, the skill continues. But the documentation only hints at this in a note. More prominent discovery needed.
- **PR state unexpected halt:** If a PR is found in a non-OPEN state (e.g., DRAFT), the skill halts with `exit_reason: "pr_state_unexpected"`. But the state value is not emitted in the JSON. Orchestrator doesn't know what the unexpected state was.
- **Subagent failure classification:** For a `failure_class: "unknown"` failure, the orchestrator has no guidance. No examples of failure reasons or recovery steps.

## Key Findings

### High-Opportunity Issues

**1. First-timer friction at coverage loop boundary**

*Area:* Stage 3 → Stage 2 re-entry (Coverage gap routing)

*What I noticed:* When coverage falls short (e.g., 62%), the workflow loops back to Stage 2 with a message like "Coverage gap — 62% coverage, needed ≥70%, 3 test cases added." But the message doesn't contextualize the loop for a first-timer:
- "You are now looping back to Stage 2. Why? Because coverage is below the gate (70%). Sentinel added 3 test cases to the test plan. Forge will now re-implement using the 'resume-from-update' path — it will reuse the existing PR and add tests + code for the new cases."

*Suggestion:* Inject a brief re-entry narrative at Stage 2 loop boundaries. Example: "[Shift-Left | Stage 2/5 | Loop 2] — Looping: coverage was 62%, needed ≥70%. Sentinel added 3 test cases. Forge will resume the PR and implement them." This clarifies intent and helps first-timers understand the workflow without reading SKILL.md.

---

**2. Headless coverage percentage visibility gap**

*Area:* Stage 3 headless emissions; CI orchestration

*What I noticed:* In interactive mode, the user sees coverage pct immediately after running the coverage tool. In headless mode, the pct is calculated in Stage 3 but not emitted until the final success JSON. CI orchestrators that want to track coverage progress must either poll the state file (ugly) or wait for the entire workflow to complete.

*Suggestion:* Emit coverage percentage in the Stage 3 "coverage_running" and "diff_cover_running" substep emissions. Example: `{"status":"in_progress","stage":3,"substep":"coverage_running","coverage_pct":62.5,"loop_iterations":N,"issue":"{n}","elapsed_seconds":N}`. This allows CI to ingest coverage data in real-time without polling.

---

**3. No fast-track for edge-case coverage scenarios**

*Area:* Stage 3 coverage gate decision logic

*What I noticed:* The skill enforces the 70% coverage threshold rigidly. If a project has untestable code (e.g., platform-specific fallbacks, hard-coded error paths), an expert developer cannot override the gate. They must loop, get more tests added (which may not meaningfully increase coverage), and re-implement. This is frustrating for experienced users who know their codebase.

*Suggestion:* Add an `--override-coverage` flag (interactive mode only; disabled in headless). When set, if coverage is within 5% of the threshold (65-75% for 70% gate), the user is prompted: "Coverage is {pct}%, needed ≥70%. Sentinel can add more tests, or you can override the gate if you're confident coverage gaps are untestable. Override? (y/n)". If they override, proceed to Stage 4 (review). This preserves the quality gate while offering escape hatch for edge cases.

---

**4. Design refresh re-invocation is all-or-nothing**

*Area:* Stage 2 design refresh logic (`--refresh-design` flag)

*What I noticed:* The `--refresh-design` flag is a one-time opt-in per issue. Once set, it's honored once, then subsequent loops ignore it. But a developer may discover a design flaw on Loop 2, explicitly set `--refresh-design` again to re-invoke the Architect, and expect it to run. Instead, `refresh_design_done` is already true, so it's skipped. The user must delete the state file to reset it.

*Suggestion:* Change the flag semantics: `--refresh-design` means "refresh design on the next Stage 2 entry." Track it as `refresh_design_requested: true` (not yet done) instead of a one-time boolean. On Stage 2 entry, if `refresh_design_requested` is true, invoke Architect and set `refresh_design_requested: false`. This makes the flag re-entrant and intuitive.

---

**5. Missing recovery guidance for silent gh CLI failures**

*Area:* Stage 2 pre-check, Stage 5 merge/close operations

*What I noticed:* The scripts call gh CLI with 30-second timeouts. If gh hangs (slow network, high API load), it times out silently. User sees an error: "gh CLI failed — check gh auth and repo access." But the real issue is network, not auth. User wastes time re-authenticating.

*Suggestion:* Enhance error messages to differentiate timeout from auth failure. In `stage2-pre-check.py` and `check-issue-closed.py`, catch timeout separately: "gh CLI timed out (network issue?). Verify network connectivity and GitHub availability, then retry." For auth failures, keep the current message. Also, consider adding a `--gh-timeout` flag to allow users to increase the timeout for slow connections.

---

**6. Diff-cover setup is not enforced, leading to false passes**

*Area:* Stage 3 coverage gate (legacy coverage debt scoping)

*What I noticed:* The Stage 3 reference doc says: "First verify diff-cover is installed: `diff-cover --version`. If not installed, run `pip install diff-cover` before proceeding." But this is guidance, not enforced. If a user doesn't read carefully and skips diff-cover, the gate uses full-project coverage (which may be 40% due to legacy uncovered code). If `diff-cover` scoping would bring it to 75% (changed lines only), the gate incorrectly fails and loops. This is silent and confusing.

*Suggestion:* Add a pre-flight check in Stage 3 coverage logic: if the tool is `pytest-cov` or `jacoco` and coverage is below the threshold, verify diff-cover is installed before proceeding. If not, emit a structured error: `{"status": "failed", "exit_reason": "missing_dependency", "detail": "diff-cover is required for scoped coverage gating on legacy codebases. Install with: pip install diff-cover"}`. This prevents silent failures and makes the dependency explicit.

---

### Medium-Opportunity Issues

**7. PR branch naming assumption can cause duplicate PRs**

*Area:* Stage 2 pre-check (`stage2-pre-check.py` branch glob)

*What I noticed:* The script searches for `feature/issue-{n}-*` to find an existing PR. If a user manually created a PR on branch `fix/issue-42-auth` (or `bugfix/issue-42-...`), the script won't find it and will tell Forge to open a new PR, creating duplicates.

*Suggestion:* Broaden the search pattern to include common branch prefixes: `{feature,fix,bugfix,refactor}/issue-{n}-*`. Or, accept an optional `--pr-branch` flag to override the assumed pattern. Document this assumption prominently in the skill's "Notes" section.

---

**8. Loop history is uninitialized, then populated inconsistently**

*Area:* State file initialization and loop tracking

*What I noticed:* The `loop_history` field is mentioned in SKILL.md §Stages (append to `loop_history` on each loop-back) but is not initialized in the state initialization logic. If a skill halts on Loop 1, the state file has no `loop_history` field. On resume, if the script appends to an undefined field, it may fail. Additionally, the history is only printed on loop_cap halt (interactive) — not available for inspection otherwise.

*Suggestion:* Initialize `loop_history = []` in state initialization. Always append to it on loop-back (not just at cap). In interactive mode, offer a `--show-history` flag to inspect loop history mid-workflow without halting. In headless mode, include `loop_history` in every multi-loop halt JSON (not just loop_cap).

---

**9. Sentinel's shadow patch update path is terse**

*Area:* Stage 4 review (shadow finding routing)

*What I noticed:* When Gauntlet finds Medium+ issues, Sentinel is invoked with "update-from-shadows" capability. The stage reference says: "Point Sentinel to the shadow file path" and "Instruct Sentinel to return ONLY the following JSON: `{"status": "done", ...}`". But there's no prose description of what Sentinel is doing. A first-timer reading the stage docs doesn't understand: "Sentinel is analyzing the Gauntlet's criticisms and expanding the test plan to catch those edge cases before you re-implement."

*Suggestion:* Add a brief context line before invoking Sentinel: "The Gauntlet found {N} Medium+ issues. Sentinel will now expand the test plan to address these gaps, ensuring the re-implementation covers the shadowed findings." This clarifies the feedback loop for readers.

---

**10. State file corruption recovery is manual and error-prone**

*Area:* State file management (state.py error handling)

*What I noticed:* If the state file corrupts (e.g., malformed JSON), the script emits: `{"error": "corrupt", "state_file": "...", "detail": "..."}` and exits 2. The interactive user is told: "Delete `{project-root}/planning/.shift-left-state-{n}.json` and resume manually from the last known stage." But what is the "last known stage"? If they deleted the state mid-Stage 3, they don't know if coverage ran or if diff-cover completed. No guidance on recovery steps.

*Suggestion:* On state file corruption, offer a guided recovery path:
  - Interactive: "State file is corrupt. Before resuming, verify the last known stage by checking artifact timestamps: does `planning/reviews/issue-{n}-*.md` exist? If yes, start from Stage 4. If not, check `planning/.shift-left-state-{n}.json.backup` (if present) or start from Stage 2. Then run `--start-stage {N} --issue {n}`."
  - Headless: Include `recovery_steps` in the failure JSON to guide the orchestrator.

---

### Low-Opportunity Issues

**11. Gauntlet output contract requires manual file search**

*Area:* Stage 4 gauntlet-verify.py

*What I noticed:* `gauntlet-verify.py` globs for the latest review report: `sorted(reviews_dir.glob(f"issue-{n}-*.md"))[-1]`. This assumes a predictable file pattern. If the Gauntlet names files differently (e.g., without a date), the glob fails. No fallback.

*Suggestion:* Low-urgency, but add a `--report-path` flag to accept an explicit path if globbing fails. Or document the exact expected file naming convention in the Gauntlet's output contract.

---

**12. Post-merge CI check is a soft notice, not actionable**

*Area:* Stage 5 merge & close (post-merge CI verification)

*What I noticed:* After merging, the skill checks post-merge CI status: "If `conclusion` is not `success` or `skipped`, print a soft notice". But the notice is informational only. User must manually decide whether to halt or continue. For CI automation, this is ambiguous.

*Suggestion:* Add a `--halt-on-ci-failure` flag. In headless mode, if set and CI fails, emit a structured halt with `exit_reason: "post_merge_ci_failure"`. This lets orchestrators decide whether to escalate.

---

## Top Insights

### 1. The Loop Boundary is the Friction Bottleneck
The skill's greatest strength is loop-based convergence (coverage gap → test expansion → re-implement → retry). But the transitions are opaque. First-timers don't understand that looping is *expected and healthy*, not a failure. Every loop re-entry should include a narrative explaining why and what changed. Currently, only the coverage and shadow findings are mentioned; the orchestration and intent are hidden. Adding a single context line before Stage 2 re-entry would transform the experience from "something went wrong, now repeating" to "Sentinel added tests, Forge will implement them."

### 2. Headless Mode is Well-Specified but CI Integration Friction Remains
The skill's headless output contract is thorough and structured. But the orchestrator integration has gaps: no mid-stream coverage telemetry, no configurable heartbeat, no artifact inventory. These are solvable with small additions (emit coverage in substep JSON, add `--heartbeat-interval` flag, include `artifacts: [{name, path, size}]` in final output). The skill is *almost there* for production CI integration.

### 3. Expert Mode is Missing — the Skill Assumes One Quality Bar
The skill is built for one use case: enforce the quality bar (70% coverage, no Medium+ findings). But experienced teams have edge cases: "this code is untestable," "we trust our review," "we want 80% coverage." The skill has no escape hatches for these (except `--abandon`). Adding `--override-coverage` and making design refresh re-entrant would unlock expert workflows without sacrificing the default quality bar for novices.

## Facilitative Patterns Check

| Pattern | Present? | Value for This Skill |
|---------|----------|---------------------|
| **Soft Gate Elicitation** | Partial | Entry Gate validates prerequisites with soft warnings for missing agents (advisory-only). Good foundation. Missing: no elicitation of user's coverage risk tolerance or code review preferences. |
| **Intent-Before-Ingestion** | Weak | Script assumes intent is "ship this issue through the full TDD loop." No early check: "Are you starting fresh, resuming, or skipping to a specific stage?" (`--start-stage` exists but assumes user knows their stage). |
| **Capture-Don't-Interrupt** | Missing | State file captures context atomically. But first-timer at loop boundary is interrupted ("go read the Gauntlet report, then decide what to do"). No "continue automatically if findings are all Low severity" option. |
| **Dual-Output** | Present | Interactive and headless modes coexist. But coverage-pct visibility is asymmetric (visible in interactive, hidden until final JSON in headless). |
| **Parallel Review Lenses** | Not applicable | Gauntlet provides adversarial review; Sentinel expands tests. No multiple concurrent reviewers needed. |
| **Three-Mode Architecture** | Partial | Not explicitly three-mode (input, process, output), but state file and JSON outputs hint at it. Could be more explicit: differentiate "setup," "execute," and "report" phases. |
| **Graceful Degradation** | Strong | Coverage command override, diff-cover scoping, agent warnings. Skill adapts to missing tools and legacy codebases. Missing: no alternative when gh CLI is unavailable (e.g., no fallback to local git). |

**Most Valuable Pattern for This Skill:** Add **Capture-Don't-Interrupt** at loop boundaries. When coverage or shadow findings trigger a re-entry, offer a "auto-loop" mode: "Sentinel will expand the test plan and Forge will resume. Continue automatically when the PR is ready? (y/n)". This reduces friction for first-timers by removing decision fatigue at the loop boundary, while keeping the prompt for users who want explicit control.

---

## Summary

`shift-left-dev` is a well-architected TDD conductor with strong state management, clear separation of concerns, and explicit headless support. The primary friction points are **experiential** (loop boundaries are opaque to first-timers), **integration-level** (CI orchestrators lack mid-stream telemetry), and **flexibility** (no escape hatches for expert edge cases). The highest-impact opportunities are: (1) clarify loop re-entries with brief context narratives, (2) emit coverage pct in headless substep JSON, (3) add `--override-coverage` for expert workflows, and (4) make design refresh re-entrant. These are all low-effort, high-value changes that would serve multiple user archetypes without disrupting the core workflow.
