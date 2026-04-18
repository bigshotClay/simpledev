# Enhancement Opportunities Analysis — shift-left-dev

**Scanner:** DreamBot (Creative Edge-Case & Experience Innovation)
**Date:** 2026-04-18
**Skill:** `shift-left-dev`

---

## Skill Understanding

`shift-left-dev` is a TDD orchestration conductor that sequences three specialized subagents (Forge, Sentinel, Gauntlet) through a 5-stage loop: entry validation → contract/test/code implementation → coverage gating → adversarial review → merge and close. Its primary user is a developer (or CI pipeline) who already has an Architect-produced design and a Sentinel-produced test plan in place. The skill's core value proposition is enforcing quality gates without the developer having to manage the loop themselves. Its central assumption is that all three subagents are available, functioning, and the upstream planning artifacts already exist.

---

## User Journeys

### The First-Timer

The first-timer invokes the skill by typing something like "start development" or "implement issue 42" — which matches the trigger. But the experience quickly reveals its assumptions: the skill immediately tries to read `_bmad/config.yaml` and run a prerequisites check. If neither the config file nor the planning artifacts exist, the first-timer gets halted with a message pointing them to the Architect and Sentinel agents. There is no onboarding moment — no explanation of what "shift-left" means or what the full pipeline looks like before the first-timer commits to invoking it.

**Friction:** No pre-flight checklist or "here's what you need before starting" orientation. The entry gate script handles the _validation_ but the skill has no educational moment for someone who doesn't know what `planning/designs/issue-{n}-design.md` is or how to produce it.

**Bright spot:** The entry gate warnings are soft notices — the first-timer won't get hard-stopped for advisory issues, which is considerate.

---

### The Expert

An experienced developer knows exactly what they want: "run the dev loop for issue 47, skip confirmation, get back a JSON result." They'll use `--headless --issue 47`. The skill handles this well. The headless contract is well-specified, in-progress emissions give CI visibility, and the output JSON is consistent.

**Friction:** The expert who wants to fast-track through a known-good codebase has no way to signal "I know this codebase passes the entry gate — skip it." `--start-stage 2` technically skips Stage 1 but requires the expert to know that Stage 1 is the entry gate. The flag is powerful but requires knowing the internal stage numbering.

**Friction:** There's no `--dry-run` or `--check-only` mode that would let an expert validate the plan and prerequisites without actually invoking Forge. Sometimes you want to confirm everything is wired up before committing to a long loop.

---

### The Confused User

Someone who invokes this skill by accident, expecting a different kind of development help (e.g., they wanted to fix a quick bug without an issue), will hit the entry gate failure immediately. The halt message correctly tells them to create an issue and run the Architect, but it doesn't explain _why_ those artifacts are required — someone confused about the workflow won't know whether they actually need this skill or a different one.

**Friction:** No disambiguation moment. The skill doesn't ask "did you mean to invoke shift-left-dev?" or explain its scope before diving in. A confused user who typed "implement issue" expecting pair-programming help will get a cryptic gate failure.

**Bright spot:** The error messages point to the right next step (`agent-architect`, `agent-shift-left`), which is better than a generic failure.

---

### The Edge-Case User

Consider a user who has an issue but whose project is a monorepo with multiple language stacks, or a project using a custom test runner (e.g., Bazel, Nx, Pants). The language detection script covers common cases, but an exotic stack will hit the "language undetected" halted state in Stage 3. In headless mode, the skill correctly tells them to use `--coverage-command` — but in interactive mode, it _asks_ for the command mid-flow. If the user doesn't know their coverage command, the workflow stalls with no guidance on how to find it.

**Edge case:** A user who provides `--issue 0` or a non-numeric issue number. The prerequisites script likely handles this, but the skill itself doesn't validate the issue number format before invoking the script.

**Edge case:** A user whose PR gets force-pushed to by a teammate mid-loop. The coverage gate and review stage both assume the PR contains only the expected changes; a teammate's force-push could cause the Gauntlet to review changes it wasn't meant to. There's no guard for this.

---

### The Hostile Environment

Connectivity drops between Stage 4 (Review) and Stage 5 (Merge). The Gauntlet has run and approved, the shadow file check returns clean, Stage 5 begins, and then `gh pr merge` fails due to a transient GitHub API error. The skill correctly handles the "already merged" case but the general failure case just says "halt and report the merge failure." There's no retry guidance or instruction on how to complete the merge manually and signal the skill to continue.

**Hostile scenario:** The state file at `{project-root}/planning/.shift-left-state-{n}.json` is corrupted or truncated (e.g., by a disk-full error during the write). The skill tries to restore state from it on the next invocation and gets a JSON parse error. There's no guard for this — the behavior is undefined.

**Hostile scenario:** Both `planning/shadows/` and `planning/reviews/` directories don't exist yet (fresh project). The `ls` commands in Stage 4 would return non-zero exit codes. The skill treats the absence of a shadow file as a pass signal — but a directory-not-found error looks identical to a clean result from `ls` unless the distinction is explicitly handled.

---

### The Automator

A CI pipeline invokes this skill in headless mode on every push that closes an issue. This is well-supported: the headless contract is documented, in-progress emissions give liveness signals, and all terminal exits emit structured JSON. The loop cap prevents infinite loops.

**Friction:** The automator has no way to inject a timeout. Long-running loops (3 iterations × a slow Gauntlet review) could run for hours in CI with no timeout escape. The only bound is the loop cap of 3 iterations.

**Friction:** The automator can't easily get the final JSON output separate from in-progress emissions — all output goes to stdout mixed together. A CI parser has to differentiate `{"status":"in_progress",...}` from `{"status":"success",...}`. This works, but a `--output-file <path>` flag for the terminal JSON would make CI integration cleaner.

**Bright spot:** The `--abandon` flag is excellent for CI cleanup scenarios where a loop needs to be reset without manual file deletion.

---

## Headless Assessment

**Level: Headless-ready**

This skill already has a well-implemented headless path. The `--headless` flag, `--issue` requirement, structured JSON contract, in-progress emissions, and error code taxonomy are all present. Almost every interaction point either has a headless alternative or properly halts with a structured error.

**Interaction points that could be further automated:**

| Stage | Current Behavior | Headless Enhancement |
|---|---|---|
| Stage 3, language undetected | Interactive: asks for coverage command | Could accept `--coverage-language <lang>` as a hint to check-coverage.py before falling through to "unknown" |
| Stage 5, project documentation | "Update whatever tracks work in progress" — intentionally vague | Could accept `--skip-docs` or `--docs-artifacts <list>` for fully automated pipelines |
| Stage 2, re-entry notice | Interactive prints re-entry reason | Already handled well via in-progress JSON |

**What a headless invocation returns today:** A terminal JSON object with status, issue, PR, coverage achieved, loop iterations, and gauntlet verdict. This is already a solid output contract.

**Suggested addition:** `--output-file <path>` flag to write the terminal JSON to a file separately from stdout, making CI log parsing cleaner.

---

## Key Findings

### Finding 1 — No Pre-Flight Orientation for New Users
**Severity:** medium-opportunity
**Area:** Entry Gate (Stage 1) / SKILL.md

The skill dives immediately into config reads and prerequisite validation. A first-timer who doesn't know what `planning/designs/` is or that they needed to run the Architect first gets a halt with a pointer to another agent. There's no moment where the skill explains its own prerequisites before starting.

**Suggestion:** Add a brief "What you need before starting" block to SKILL.md as a user-facing description, and consider a `--check` dry-run mode in Stage 1 that prints a readiness checklist without starting the loop. Even just: "Before running, you need: (1) an open GitHub issue, (2) a design at `planning/designs/issue-{n}-design.md`, (3) a test plan at `planning/test-plans/issue-{n}-plan.md`." This could be printed as a soft notice at the very start of interactive mode if the issue number hasn't been provided yet.

---

### Finding 2 — State File Corruption Is Unhandled
**Severity:** high-opportunity
**Area:** SKILL.md (state initialization / auto-resume)

The state file is written after every stage transition. If the file is partially written (disk full, process kill, filesystem error), the next invocation will attempt to JSON-parse a corrupt file. The skill doesn't guard for this case — the behavior is undefined and could cause confusing failures far from the actual problem.

**Suggestion:** Wrap state file reads in a try/catch equivalent. If the file is present but unparseable, print a clear warning: "State file for issue #{n} appears corrupt. Restarting from Stage 1. To override, delete `{project-root}/planning/.shift-left-state-{n}.json` and rerun." In headless mode, emit `{"status": "halted", "exit_reason": "state_file_corrupt", ...}` and stop.

---

### Finding 3 — Coverage Gate Doesn't Scope to Changed Files for Non-XML Tools
**Severity:** medium-opportunity
**Area:** Coverage Gate (Stage 3)

The diff-cover scoping (covering only changed lines, not the whole project) is only available for pytest-cov and jacoco because they produce Cobertura XML. Go, Ruby, and custom tools get whole-project coverage gating. This means a Go project with 10,000 lines of legacy uncovered code will fail the coverage gate for a PR that adds 50 lines at 100% coverage.

**Suggestion:** For non-XML tools, add a heuristic: if the coverage report includes many files that have zero new git-touched lines (as determined by `git diff --name-only {base_branch}`), print a soft notice: "Coverage is {X}% project-wide. This may include legacy uncovered files not touched by this PR. Consider using a coverage tool that produces Cobertura XML (e.g., go-cobertura wrapper) for diff-scoped gating." Then offer a `--force-pass-coverage` escape hatch for manual override when legacy debt is the acknowledged cause.

---

### Finding 4 — Loop Cap Failure Message Doesn't Surface Root Cause
**Severity:** medium-opportunity
**Area:** SKILL.md (loop iteration cap)

When the loop cap is hit, the message correctly points to the Gauntlet's latest findings file. But a user returning to a 3x-looped issue after a few hours won't have context on _why_ convergence failed. The state file stores `last_re_entry_reason` but that only records the most recent re-entry, not a history of all loop iterations.

**Suggestion:** On each re-entry to Stage 2, append the re-entry reason to a loop history array in the state file. When the loop cap is hit, include this history in the halt output: `"loop_history": ["Loop 1: Coverage gap — 45%", "Loop 2: Coverage gap — 62%", "Loop 3: Shadow findings — 2 Medium issues"]`. In interactive mode, print this as a summary before pointing to the Gauntlet report.

---

### Finding 5 — No CI Timeout Bound
**Severity:** medium-opportunity
**Area:** SKILL.md (headless mode)

The skill has a loop cap (3 iterations max before halting) but no wall-clock timeout. A slow Gauntlet review that hangs, or a Forge invocation that runs indefinitely, will cause CI pipelines to block without recourse. The loop cap prevents infinite loops but doesn't bound execution time.

**Suggestion:** Add a `--timeout-minutes <n>` flag. If the total elapsed time exceeds the threshold, write the state file and emit `{"status": "halted", "exit_reason": "timeout", "elapsed_minutes": N, ...}`. Default could be 60 minutes. This gives CI pipelines a reliable escape valve without the builder needing to set external timeouts.

---

### Finding 6 — Stage 4 Shadow Check Has a Silent False Positive Risk
**Severity:** medium-opportunity
**Area:** Review (Stage 4)

The pass/fail verdict is determined entirely by whether a shadow file exists at `planning/shadows/issue-{n}-*.md`. This is elegant and avoids re-reading reports, but it creates a silent failure mode: if the shadows directory doesn't exist yet (fresh project, first issue), `ls` returns a non-zero exit code. The skill interprets no shadow file as a pass signal. If the Gauntlet actually produced findings but wrote them to an unexpected path (wrong issue number, different date format), the loop would pass silently with unfixed Medium+ issues.

**Suggestion:** Before routing the verdict, check that the Gauntlet's review report exists AND that `planning/shadows/` directory is accessible (not just empty). If the directory can't be listed (doesn't exist vs. empty), treat it as an empty result with a soft notice: "Shadows directory does not exist — treating as no findings. Creating directory for future use." This distinguishes "Gauntlet found nothing" from "directory not accessible."

---

### Finding 7 — No "Quick-Win Mode" for Trivial Issues
**Severity:** low-opportunity
**Area:** SKILL.md / Overall architecture

The skill treats all issues identically: full 5-stage loop with Forge, coverage gate, and Gauntlet review. For a trivial issue (a one-line config change, a typo fix, a documentation update), this is significant overhead. Power users know their change is low-risk but have no way to signal that.

**Suggestion:** Add a `--no-review` flag that skips Stage 4 entirely and goes directly to Stage 5 after a passing coverage gate. Gate this behind an explicit confirmation in interactive mode: "This will skip the Gauntlet review. Confirm? [y/N]." This respects the quality loop for substantive changes while letting trivial changes move faster.

---

### Finding 8 — Missing Intent-Before-Ingestion Pattern
**Severity:** medium-opportunity
**Area:** SKILL.md (On Activation) / Stage 1

The skill starts by loading config, then asserting `project-root`, then running the prerequisites check — all before it has any sense of why the user is invoking it or what state they're in. A user resuming after a 2-day break has a different intent from a user starting fresh, but both get the same cold-start sequence.

**Suggestion:** In interactive mode, after the issue number is known, ask one orienting question before running the prerequisites script: "Are you starting fresh or resuming a previous run for issue #{n}?" If resuming and a state file exists, describe the current state before asking whether to continue. This one question costs 5 seconds and saves significant confusion for users returning to an in-progress issue.

---

### Finding 9 — No Dual-Output for Downstream Consumption
**Severity:** low-opportunity
**Area:** Stage 5 (Merge & Close)

The completion summary JSON (`issue-{n}-completion.json`) is useful but minimal. Downstream tools (dashboards, release note generators, sprint trackers) would benefit from a richer summary that includes which files were changed, what tests were added, and what the Gauntlet found. Currently that context is scattered across multiple review and shadow files.

**Suggestion:** Extend the completion summary or offer a `--rich-completion` flag that writes a more detailed artifact including: files changed (from `git diff --name-only`), test cases added (from Sentinel's final return value), Gauntlet findings summary (count by severity), and total elapsed time. This transforms the completion artifact from a status record into a useful downstream input.

---

## Top Insights

**1. State file corruption is a silent workflow killer.** The state persistence mechanism is one of the skill's most valuable features — it enables crash recovery and CI resume. But it has no resilience against partial writes. A single disk-full event during a state write leaves the next invocation in an undefined state with no clear error. This is the highest-priority fix because it can cause data loss (the PR exists, the state is gone, and the user has to figure out where they are manually).

**2. The diff-scoped coverage gate only works for two tools.** The skill is aware enough to check for legacy coverage debt, but the elegant diff-cover solution only applies to pytest-cov and jacoco. Any team using Go, Ruby, or a custom runner who has legacy uncovered code will face a frustrating coverage gate that blocks quality PRs because of debt they didn't create. Adding even a soft-notice heuristic for non-XML tools would significantly reduce friction for non-Python/Java projects.

**3. The headless contract is one small addition away from being CI-ready out of the box.** The skill already has excellent headless support — structured JSON, in-progress emissions, loop cap, error taxonomy. Adding `--timeout-minutes` and `--output-file` would complete the CI integration story and make this skill invocable from GitHub Actions, Jenkins, or any pipeline with zero shell scripting around it.

---

## Facilitative Patterns Check

| Pattern | Status | Assessment |
|---|---|---|
| **Soft Gate Elicitation** | Absent | The skill doesn't use conversational discovery or elicitation — it's a conductor, not an interviewer. Not applicable here. |
| **Intent-Before-Ingestion** | Partially present | The skill reads config before understanding why the user is invoking it. In interactive mode, asking a single orienting question before the prerequisites check would add meaningful value (see Finding 8). |
| **Capture-Don't-Interrupt** | Not applicable | No open-ended user input collection. The workflow is command-driven. |
| **Dual-Output** | Absent | The completion summary is minimal. A richer artifact for downstream tools is a low-cost, medium-value addition (see Finding 9). |
| **Parallel Review Lenses** | Absent | The Gauntlet is a single review agent. A "skeptic + opportunity spotter" fan-out isn't applicable to a code review workflow where the Gauntlet is itself a specialized multi-lens agent. Not recommended. |
| **Three-Mode Architecture** | Partially present | The skill has interactive and headless modes. A third "check/dry-run" mode (validate prerequisites and print status without starting the loop) would serve a real user need (see Finding 1). |
| **Graceful Degradation** | Present | Subagent failure handling is explicit and thorough — state is written, failure class is set, recovery instructions are provided. This is one of the skill's strongest areas. |

**Most valuable pattern to add:** Three-Mode Architecture (specifically a `--check` dry-run mode). The interactive and headless modes are well-implemented; a check mode would complete the coverage and serve both first-timers (orientation) and experts (pre-flight validation) without any fundamental architectural change.
