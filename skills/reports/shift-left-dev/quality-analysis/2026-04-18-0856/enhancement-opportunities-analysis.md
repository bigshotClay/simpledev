# Enhancement Opportunities Analysis: Shift-Left Dev

## Agent Understanding

**Shift-Left Dev** is a TDD orchestrator that conducts the complete development loop from issue planning to merged PR. It sequences three subagents (Forge for implementation, Sentinel for test planning, Gauntlet for adversarial review) through 5 stages with automated looping on coverage gaps or security findings. The core assumption: good designs exist upstream, tests exist before code, and convergence is achievable within 3 loops. Primary user is a developer or CI pipeline integrating TDD discipline.

---

## User Journey Analysis

### Archetype 1: The First-Timer (Never Used Shift-Left Dev Before)

**Narrative:** A junior engineer gets assigned issue #42. They're told "use shift-left-dev" but have no mental model for what happens, what artifacts matter, or what to do if something breaks.

**Entry friction:**
- The skill description says "start development" but doesn't explain what "shift-left" means or why it matters.
- **Missing:** A quick pre-flight primer: "This uses test-first workflow. Before you start, you'll need a design doc and test plan created by other agents. Here's what happens next..."
- Error messages assume understanding of the design/test-plan pipeline. If artifacts are missing, the user gets told to "run the Architect" but doesn't know that's a separate skill or what to pass it.

**Mid-flow resilience:**
- Stage 2 re-entry after a coverage gap doesn't explain why they're looping or what to expect from Sentinel's test expansion.
- **Missing:** "Sentinel found {X} uncovered lines and is adding {Y} test cases. This loop happens {loop_count} of 3 times allowed before we halt."

**Bright spot:**
- The state file persistence means resuming from crashes feels automatic—junior dev doesn't need to know about `.shift-left-state-{n}.json`.
- Progress prefix `[Shift-Left | Stage {stage}/5 | Loop {loop_count}]` is clear and scaffolds understanding of progression.

**Exit satisfaction:**
- Completion narrative is warm: "Issue #{n} is complete." But doesn't highlight the value: "You shipped a feature with 70% test coverage and passed adversarial security review."

---

### Archetype 2: The Expert (Knows Exactly What They Want)

**Narrative:** A senior engineer on a deadline has a clear fix. They invoke `shift-left-dev --issue 42 --headless` from a CI pipeline and want JSON back—fast.

**Entry friction:**
- The skill works in headless mode, which is excellent. **But:** there's no "fast-track" or "minimal loop" option. If Gauntlet finds a Low-severity finding and loops back, the expert can't override it even if they decide it's acceptable.
- **Missing:** `--max-severity-loop [critical|high|medium]` flag to auto-approve Low or configure thresholds per environment.

**Mid-flow resilience:**
- Headless mode emits `in_progress` JSON at each stage, which is good for monitoring. **But:** no heartbeat/liveness output for long stages (3–5 minutes of coverage analysis feels silent).
- **Missing:** Periodic heartbeat: `{"status": "in_progress", "stage": 3, "substep": "running_coverage_analysis", "elapsed_seconds": 45, "loop_iterations": 1}` so orchestrators know it's not hung.

**Bright spot:**
- `--start-stage {1-5}` allows jumping past completed work. Expert can fix Gauntlet findings locally, then `--start-stage 4` to re-review.

**Exit satisfaction:**
- Success JSON is well-structured. Expert can parse `merged_at` and `coverage_achieved` directly. But **missing:** link to artifacts (design, test plan, review report) so expert can audit the work in one command.

---

### Archetype 3: The Confused User (Wrong Intent or Misuse)

**Narrative:** A designer or PM runs `shift-left-dev` thinking it will generate a feature from a napkin sketch. Or a developer runs it against a closed issue by accident.

**Entry friction:**
- **Error: Issue not found or closed.** The skill halts with "Verify the issue number and rerun." It doesn't clarify: "Is your issue open on GitHub? Check here: {github-url}. It should be assigned to you or have a comment explaining the work."
- **Missing:** Actionable guidance on what "a valid issue" looks like (must be open, must reference a design doc, must have a test plan—or will this skill create them?).
- **Error: Design not found.** "Run the Architect agent" is vague. Confused user doesn't know: Is Architect a separate CLI? A web interface? Do I run it first or does shift-left-dev run it?
- **Missing:** "Next step: `shift-left-design --issue {n}` to generate the design. Then rerun this skill."

**Mid-flow resilience:**
- No mechanism to ask "Did you mean to work on a different issue?" or "Should we start from Stage 1 again?"
- **Missing:** Soft gate after stage 1: "Ready to begin implementation on issue #{n}: {title}? [yes/no]" to catch accidental invocations.

**Bright spot:**
- State file prevents re-doing work accidentally. If you restart, it resumes from where you left off.

---

### Archetype 4: The Edge-Case User (Valid but Unexpected Input)

**Narrative:** A developer works on issue #42, but discovers the design is wrong mid-implementation. Or the test plan was incomplete and needs a full rewrite—not just gap additions.

**Entry friction:**
- **No mechanism to change design mid-loop.** The skill locks in the design at entry-gate and doesn't re-validate it at coverage-gate or review stage.
- **Missing:** `--refresh-design` flag to re-run the Architect before Stage 2, or `--mark-design-stale` to warn Forge about a known stale artifact.

**Mid-flow resilience:**
- **Coverage gap loop assumes incremental tests.** If the test plan is fundamentally broken, Sentinel's "add N cases" won't fix it. The skill will loop until cap (4 loops) and then halt.
- **Missing:** "If adding test cases doesn't resolve coverage, you may need a full test plan rewrite. Run `agent-shift-left --capability rewrite-plan --issue {n}`, then `--start-stage 3 --issue {n}`."

**Bright spot:**
- Loop cap prevents infinite loops. Halting with `loop_iterations: 4` gives the expert time to reflect.

---

### Archetype 5: The Hostile Environment (External Dependencies Fail)

**Narrative:** A developer runs shift-left-dev in a CI pipeline, but GitHub Actions timeout, the code-review-gauntlet is unavailable, or the project uses an unsupported language.

**Entry friction:**
- **Subagent unavailable.** If Forge is not running, the skill halts with "agent-dev not found." But it doesn't suggest: "Is the agent CLI installed? Try `claude-code --version`. Is it running in the right workspace?"
- **Missing:** Structured troubleshooting: "Failed to invoke agent-dev. Possible causes: [not installed, workspace mismatch, network error]. See {doc-link} for recovery steps."

**Mid-flow resilience:**
- **Coverage tool undetected.** For Go, Ruby, or custom tooling, the skill asks the user to provide a coverage command. In CI/headless, this becomes a blocker—no user to ask.
- **Missing:** Fallback strategy: "Headless mode with undetected language. Accepting `--coverage-command` from environment variable `COVERAGE_CMD` or falling back to no-coverage-gate (allow progress with warning)."

**Bright spot:**
- `--coverage-command` override exists, so expert can pre-supply it in CI config.

---

### Archetype 6: The Automator (Cron Job or Headless Orchestration)

**Narrative:** A CI system orchestrates shift-left-dev as part of a nightly batch, collecting results into a dashboard.

**Entry friction:**
- **No environment variable support.** The skill requires `--issue {n}` and `--headless` as CLI flags. If the orchestrator wants to pass the issue number via env var, it has to construct the full CLI invocation each time.
- **Missing:** Support for env vars: `SHIFT_LEFT_ISSUE`, `SHIFT_LEFT_HEADLESS`, `SHIFT_LEFT_START_STAGE` so CI config is cleaner.

**Mid-flow resilience:**
- **State file location is hardcoded.** `{project-root}/planning/.shift-left-state-{n}.json` works, but if the project has multiple CI runners or a distributed setup, concurrent invocations could collide.
- **Missing:** `--state-file-dir {path}` to override or `--state-file-lock {timeout}` to handle race conditions gracefully.
- **Long runs with no heartbeat.** Coverage analysis on a large Go project can take 10+ minutes. The automator has no intermediate signal that work is progressing.
- **Missing:** Periodic JSON emissions like `{"status": "in_progress", "stage": 3, "substep": "coverage_running", "elapsed": 300, "loop_iterations": 1}` for health monitoring.

**Bright spot:**
- Headless JSON output is machine-parseable. Orchestrator can grep for `"status"` and act on `"success"`, `"halted"`, or `"failed"` deterministically.
- `--start-stage` allows resuming a stalled run without re-doing all prior work.

---

## Headless Assessment

**Potential Level:** Easily Adaptable

**Current Headless Readiness:** The skill already supports `--headless` mode with structured JSON output. Most interaction points are pre-supplied via CLI flags:
- `--issue` (required)
- `--start-stage` (optional, interactive prompt if missing)
- `--coverage-command` (optional, interactive if tool undetected)
- `--coverage-threshold`, `--base-branch`, `--coverage-xml-path` (optional, sensible defaults)

**What Could Be Headless-Native:**
1. **Entry-gate validation.** Currently interactive warnings are printed. Could emit a validation JSON object with warnings array instead, letting the orchestrator decide whether to proceed.
2. **Coverage tool detection.** When undetected, the skill prompts for a custom command. Could fall back to a reasonable default (e.g., `pytest --cov --cov-report=xml`) or accept `COVERAGE_CMD` env var.
3. **Soft gates (e.g., "Ready to proceed?").** None currently exist, but if added, they should auto-accept in headless mode or accept a `--auto-confirm` flag.

**Suggested Headless Contract Enhancements:**

```json
// Entry point (headless invocation)
{
  "mode": "headless",
  "issue": 42,
  "start_stage": 1,
  "coverage_command": "pytest --cov",
  "coverage_threshold": 70,
  "auto_confirm": true  // NEW: skip interactive gates
}

// Mid-run heartbeat (every 30–60 seconds on long operations)
{
  "status": "in_progress",
  "stage": 3,
  "substep": "running_coverage_analysis",
  "elapsed_seconds": 45,
  "loop_iterations": 1,
  "issue": 42
}

// Terminal output (unchanged, but enhanced)
{
  "status": "success",
  "exit_reason": "converged",
  "issue": 42,
  "pr": 123,
  "merged_at": "2026-04-18",
  "coverage_achieved": "72%",
  "loop_iterations": 1,
  "gauntlet_verdict": "pass",
  "artifacts": {
    "design": "planning/designs/issue-42-design.md",
    "test_plan": "planning/test-plans/issue-42-plan.md",
    "review": "planning/reviews/issue-42-2026-04-18.md",
    "completion": "planning/reviews/issue-42-completion.json"
  }
}
```

---

## Key Findings

### High-Opportunity Issues

#### 1. **Dead-End on Undetected Language (Coverage Gate)**
- **Affected Area:** Stage 3 (Coverage Gate), headless workflows
- **What Noticed:** When `check-coverage.py` fails to detect language, the skill halts in headless mode with a "provide the command" error. But there's no way to provide it mid-flow in headless mode—you'd have to rerun with `--coverage-command`, losing progress context.
- **Severity:** High — breaks CI automation entirely for unsupported languages (Go, Rust, Nix, Bazel).
- **Concrete Suggestion:** 
  - Add fallback heuristics in `check-coverage.py`: if detection fails but `Makefile` has a `test` target, run `make test` and capture output.
  - Or: accept `COVERAGE_COMMAND` and `COVERAGE_TOOL` env vars so CI can pre-supply before invocation.
  - Or: allow `--coverage-command pytest --cov --cov-report=xml` to be composable, not just a one-time override.

#### 2. **No Recovery Path for Crashed Subagent Mid-Implementation**
- **Affected Area:** Stage 2 (Development), subagent failure handling
- **What Noticed:** If Forge crashes after opening a PR but before committing code, the skill detects the open PR and loops back with "re-entry path," but doesn't offer guidance if Forge's last commit is incomplete (e.g., contracts only, no tests). User is stuck in a half-state.
- **Severity:** High — expert user is blocked and must manually inspect PR state to decide next move.
- **Concrete Suggestion:**
  - Add a PR state inspection subcommand: `gh pr diff {pr} --stat` to show what's been committed.
  - If PR has contracts but no tests, offer: "Forge incomplete. Run `--start-stage 2` to resume implementation from the test stage," with explicit guidance that prior contracts will be skipped (fast-forward).
  - Or: add a `--verify-pr-state {pr}` command that audits the PR structure before resuming.

#### 3. **Loop Iterations Cap Halts Without Debugging Info**
- **Affected Area:** Loop cap logic (after Stage 4)
- **What Noticed:** When `{loop_count}` reaches 4 (3 loops without convergence), the skill halts with "Reached loop cap of 3 without convergence. Review Gauntlet findings..." But it doesn't say *which* finding is blocking progress or *what* Sentinel changed in the last iteration.
- **Severity:** High — expert user can't diagnose the root cause without manually reading multiple Gauntlet reports and test plan diffs.
- **Concrete Suggestion:**
  - Before halting at loop cap, emit a structured summary:
    ```json
    {
      "status": "halted",
      "exit_reason": "loop_cap",
      "issue": 42,
      "loop_iterations": 4,
      "convergence_summary": {
        "loop_1": { "re_entry_reason": "coverage_gap", "coverage_pct": 45, "tests_added": 8 },
        "loop_2": { "re_entry_reason": "shadow_findings", "medium_count": 2, "findings": ["missing_error_handling", "race_condition_risk"] },
        "loop_3": { "re_entry_reason": "coverage_gap", "coverage_pct": 58, "tests_added": 5 }
      },
      "last_gauntlet_report": "planning/reviews/issue-42-2026-04-18.md"
    }
    ```
  - This tells the user: "You looped 3 times on coverage + findings. The last Gauntlet report is here. The findings were X and Y. Consider expanding the scope or revising the design."

#### 4. **Missing Design Validation During Implementation**
- **Affected Area:** Stage 1 (Entry Gate) and Stage 2 (Development)
- **What Noticed:** The skill validates the design exists, but not whether it's *accurate* or *still relevant*. If a developer discovers a design flaw mid-implementation (Forge starts on wrong assumptions), the skill offers no path to refresh the design or mark it stale.
- **Severity:** High — forces loop-until-cap behavior even when the root cause (bad design) is unfixable via test expansion.
- **Concrete Suggestion:**
  - Add a soft gate after stage 1 completion: "Design validated. Ready to implement? If the design is incorrect, run `shift-left-design --refresh-issue {n} --revision` before proceeding."
  - Or: allow `--refresh-design` as a flag that re-runs Architect before Stage 2, with the output tracked in the state file.

### Medium-Opportunity Issues

#### 5. **State File Corruption or Race Conditions Unhandled**
- **Affected Area:** State persistence (`.shift-left-state-{n}.json`)
- **What Noticed:** The skill checks for corrupt state and halts, which is good. But there's no recovery path—user must manually delete the file. In a distributed CI environment, concurrent invocations could corrupt the file if they write simultaneously.
- **Severity:** Medium — rare, but catastrophic when it happens.
- **Concrete Suggestion:**
  - Implement file-level locking: `fcntl.flock()` on the state file before writing, with a reasonable timeout (5–10s).
  - Or: use atomic writes with a temp file + rename (already done per spec, good).
  - Or: add a `--force-reset-state` flag to bypass state file checks if recovery is needed.

#### 6. **No Insight Into Why Tests Are Failing**
- **Affected Area:** Stage 2 (Development) re-entry path
- **What Noticed:** When looping back to Stage 2 due to coverage gaps, the brief to Forge says "Sentinel added N test cases for uncovered paths." But Forge doesn't know if those tests are *passing* or *failing*. If they're failing, Forge doesn't know whether to expand the code or revisit test expectations.
- **Severity:** Medium — increases loop iterations by forcing Forge to re-run and inspect locally.
- **Concrete Suggestion:**
  - Before looping back to Stage 2, run the tests once: `{coverage_command} --tb=short` to capture pass/fail status.
  - Brief Forge with: "Coverage gap: {X}%. Sentinel added {Y} tests. Status: {pass_count} passing, {fail_count} failing. Failures: {brief_list}. Prioritize fixing failing tests first."

#### 7. **No Link Between Coverage Threshold and Gauntlet Severity Threshold**
- **Affected Area:** Stage 3 (Coverage Gate) and Stage 4 (Review)
- **What Noticed:** The skill enforces a 70% coverage threshold and re-loops on *any* Medium+ Gauntlet finding. But there's no correlation: a risky change with 99% coverage can trigger looping, while an unreviewed change with 70% coverage passes through.
- **Severity:** Medium — misaligned incentives for expert users who want to balance rigor and speed.
- **Concrete Suggestion:**
  - Add a `--severity-threshold-for-looping [critical|high|medium]` flag so expert users can say: "Loop on critical/high findings only; auto-approve medium."
  - Or: allow Sentinel's update-from-shadows to filter findings: "You have 2 medium findings. Review indicates both are acceptable for this issue scope. Proceed without looping."

#### 8. **Gauntlet Report Requires Manual Reading**
- **Affected Area:** Stage 4 (Review), post-verdict routing
- **What Noticed:** The skill checks for shadow file existence to decide routing, which is clean. But the Gauntlet report itself is never summarized or highlighted. User must manually read the entire report to understand what passed/failed.
- **Severity:** Medium — creates friction for first-timers and slows down expert review.
- **Concrete Suggestion:**
  - After routing on shadow file, emit a summary in headless JSON:
    ```json
    {
      "gauntlet_report": "planning/reviews/issue-42-2026-04-18.md",
      "findings_by_severity": { "critical": 0, "high": 0, "medium": 0, "low": 2 },
      "verdict": "pass",
      "summary": "No blocking findings. 2 low-severity suggestions noted in report."
    }
    ```
  - In interactive mode, print: "Gauntlet review complete: No blocking findings (2 low suggestions in {report_path})."

### Low-Opportunity Issues

#### 9. **Progress Prefix Updates Only at Stage Transition**
- **Affected Area:** Stage 2 (Development), long-running operations
- **What Noticed:** The progress prefix `[Shift-Left | Stage 2/5 | Loop 1]` is printed at stage entry, but during long implementations (Forge running for 10+ minutes), there's no intermediate progress signal. User doesn't know if work is stalled.
- **Severity:** Low — visual feedback, not blocking.
- **Concrete Suggestion:**
  - Add a monitor task: `Monitor` or background echo of Forge's own progress signal. Or: ask Forge to emit heartbeat events every 30s.
  - Or: simple heuristic in headless: emit `in_progress` JSON every 60s during Stage 2 with `elapsed_seconds`.

#### 10. **Completion Narrative Doesn't Highlight Learning**
- **Affected Area:** Stage 5 (Merge & Close), interactive mode
- **What Noticed:** The completion narrative is warm but generic: "Issue #{n} is complete. PR #{pr} merged with {X}% coverage across {loop_count} loops." It doesn't reflect on the journey: "You identified coverage gaps, looped twice on Gauntlet findings, and converged on a robust solution."
- **Severity:** Low — UX polish, not functional.
- **Concrete Suggestion:**
  - Tailor the narrative to the loop count and findings:
    - 1 loop: "Smooth execution—shipped on first attempt with {X}% coverage."
    - 2–3 loops: "Iterative refinement: {coverage_gap} coverage gap required test expansion, then {gauntlet} Gauntlet findings pushed security improvements."
    - 4+ loops: "This was a challenging issue with {complexity} drivers. Final solution achieves {X}% coverage and passes rigorous review."

---

## Top Insights

### 1. **Design and Test Plan Are Load-Bearing Assumptions That Lack Runtime Validation**

The skill assumes the design is correct and the test plan is comprehensive. When these assumptions break mid-loop (designer realized flaw, test plan was incomplete), the skill falls into a "loop-until-cap" death spiral instead of offering a path to fix the root cause. **Adding lightweight design refresh capability and test plan rewrite pathways would reduce wasted iterations and improve expert user confidence.**

### 2. **Subagent Unavailability Is Handled, but Partial Failures Are Not**

The skill robustly detects when a subagent crashes (missing artifact). But it doesn't handle partial completions: Forge opens a PR but doesn't finish tests, Sentinel adds test cases but doesn't update the test plan file, Gauntlet approves but doesn't post the review comment. **Introducing state inspection routines (PR diff audits, test count checks, comment verification) would enable graceful recovery instead of manual intervention.**

### 3. **Headless Mode Exists but Lacks Intermediate Observability for Long Runs**

Headless JSON output is machine-parseable and excellent for CI. But there's no heartbeat during long stages (coverage analysis on a 500k-line codebase). CI orchestrators can't distinguish "hung" from "slow," forcing conservative timeouts. **Adding periodic `in_progress` JSON emissions with elapsed time and substep info would enable smart orchestration and faster feedback.**

---

## Facilitative Workflow Patterns Check

### Present Patterns

| Pattern | Present? | Quality | Notes |
|---------|----------|---------|-------|
| **Soft Gate Elicitation** | Partial | Medium | Entry gate halts hard on missing artifacts; no soft "ready to proceed?" after design validation. Could add soft gate after Stage 1. |
| **Intent-Before-Ingestion** | Weak | Low | No upfront question "what's your goal?" or "is this a bugfix/feature/refactor?" Could tailor test rigor. |
| **Capture-Don't-Interrupt** | Strong | High | State file captures all context; soft warnings (agent unavailable) don't halt. Excellent discipline here. |
| **Dual-Output** | Partial | Medium | Produces PR + artifacts, but no LLM-optimized distillate (e.g., "here's what changed, here's why coverage changed"). Could emit summary JSON. |
| **Parallel Review Lenses** | Strong | High | Gauntlet reviews against design and test plan in parallel, surfaces findings from multiple angles. Good. |
| **Three-Mode Architecture** | Partial | Medium | Has Guided (interactive) and Yolo (headless), but no Autonomous mode (e.g., cron job with auto-merge after pass). Could add. |
| **Graceful Degradation** | Medium | Medium | Offers custom coverage command when tool undetected; offers state-file reset on corruption. But no fallbacks for missing subagents or network errors. |

### Recommended Additions (Highest Value)

1. **Soft Gate After Entry Gate:** "Design validated. Sentinel test plan loaded. Ready to begin development? [yes/skip-to-review/abandon]"
   - Lets first-timers sanity-check before heavy lifting.
   - Lets expert users skip to review if they've already implemented locally.
   - **Facilitative pattern:** Soft Gate Elicitation.

2. **Intent Elicitation at Entry:** "Is this issue a [feature/bugfix/refactor/test-only/doc]?" Used to customize test rigor and inform Sentinel's test plan scope.
   - **Facilitative pattern:** Intent-Before-Ingestion.

3. **Design Refresh Pathway:** `--refresh-design` or soft gate "Design looks correct?" with fallback to Architect.
   - **Facilitative pattern:** Graceful Degradation.

4. **Autonomous Mode (Auto-Merge):** Add `--auto-merge-on-pass` flag for CI; automatically merges after pass without human confirmation.
   - **Facilitative pattern:** Three-Mode Architecture.

5. **Convergence Diagnostic Summary:** When loop cap hit, emit structured breakdown of why loops happened (coverage %, findings, test additions).
   - **Facilitative pattern:** Dual-Output (LLM-optimized distillate of loop history).

---

## Conclusion

**Shift-Left Dev is a well-architected orchestrator with strong fundamentals:** state persistence, structured error handling, subagent coordination, and headless support. The primary enhancement opportunities lie in **handling edge cases when assumptions break** (stale design, incomplete tests, partial subagent failures) and **improving observability for long-running operations** (heartbeats, intermediate diagnostics, convergence summaries). Adding these would unlock confidence for first-timers, speed for experts, and reliability for CI automation.

The skill is ready for production use; these enhancements would move it from "robust" to "delightful."

