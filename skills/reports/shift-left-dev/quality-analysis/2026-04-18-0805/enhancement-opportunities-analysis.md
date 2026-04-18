# Enhancement Opportunities Analysis — shift-left-dev

**Scanner:** DreamBot (Creative Edge-Case & Experience Innovation)
**Date:** 2026-04-18
**Skill:** shift-left-dev

---

## Skill Understanding

`shift-left-dev` is a TDD development loop orchestrator that drives a GitHub issue from validated prerequisite state through contract-first implementation, coverage gating, adversarial review, and PR merge. Its primary user is a developer (or another agent) who has already completed upstream planning work (Architect design + Sentinel test plan) and wants to execute the implementation loop without manual hand-holding. The skill makes three core assumptions: (1) upstream artifacts always exist before invocation, (2) the loop converges within 3 iterations, and (3) the three subagents (Forge, Sentinel, Gauntlet) are available and return structured JSON.

---

## User Journeys

### First-Timer

A developer who has heard about the shift-left workflow and types "start development" without having run the Architect or Sentinel agents first. The Entry Gate catches this cleanly — error messages for missing design and test plan are specific and actionable. **Bright spot:** the error messages say exactly which upstream agent to run and with what. **Friction point:** there is no "what comes before this?" link in SKILL.md for someone who doesn't yet know what the Architect or Sentinel agents are. The on-activation message says nothing orienting — it jumps straight to config loading. A first-timer sees a wall of internal mechanics rather than a welcoming entry point.

### Expert User

A developer who knows exactly what they want: "run shift-left for issue 47, 80% coverage threshold, skip to stage 2 because I already ran the entry gate." The `--start-stage` and `--coverage-threshold` flags serve them well. **Friction point:** the expert still has to wait for the full progress prefix and stage-file-load ceremony on every stage transition. There is no way to suppress verbose stage narration in headless mode beyond the structured JSON outputs. An expert running this in a CI pipeline gets a lot of conversational noise around the machine-readable JSON. There is also no `--dry-run` flag to validate that all prerequisites pass before committing Forge to actual implementation work.

### Confused User

A developer who invokes this skill while already mid-way through a different issue's loop — they supply the wrong issue number because two branches are in flight simultaneously. The state file is keyed by issue number (`shift-left-state-{n}.json`), so two parallel invocations on different issues would be fine. But if they accidentally type the right issue number but the wrong `--start-stage`, they could corrupt the loop state. **Friction point:** there is no confirmation in interactive mode when `--start-stage` overrides an existing state file. The user sees "[Resuming from state file]" only when state exists and `--start-stage` was NOT provided — the reverse case (state exists, `--start-stage` IS provided) silently overrides with no warning.

### Edge-Case User

A developer working on a monorepo where coverage tooling needs to be scoped to a sub-package. They pass `--coverage-command "pytest packages/auth --cov=packages/auth --cov-report=xml"` which works for Stage 3. But the diff-cover legacy debt check later hardcodes `coverage.xml` as the path — it does not pick up the XML file produced by the custom command. The user silently gets diff-cover operating on a stale or wrong file. **Friction point:** there is no `--coverage-xml-path` parameter to tell diff-cover where the custom command wrote its XML output.

Another edge case: the issue has already been merged (perhaps by a teammate) by the time Stage 5 runs `gh pr merge`. The skill says "if any step fails after the merge, do not restart." But `gh pr merge` on an already-merged PR throws an error — the merge-verify logic in Stage 5 does not distinguish "merge succeeded" from "was already merged." This means in a race condition, Stage 5 could halt incorrectly rather than recognizing the already-merged state and proceeding to issue close.

### Hostile Environment

A CI pipeline where the GitHub CLI token expired mid-run. Stage 2 delegates to Forge, which calls `gh` commands. If Forge fails because of an auth error, the skill surfaces this as `subagent_failure` with minimal context. The developer looking at the CI log sees `"agent": "agent-dev"` and `"detail": "{what was attempted}"` — but the actual `gh` auth error is buried inside Forge's output, not surfaced in the orchestrator's JSON. **Friction point:** the subagent failure JSON is a routing signal, not a diagnostic — it tells you where it broke but not why, and does not distinguish transient failures (network, auth token) from permanent ones (missing files, logic errors).

Also: in a low-token or heavily compacted session, the state file helps with resume, but the state file does not record which stage-specific artifacts were partially produced. If Forge opens a PR but crashes before returning the PR number, the orchestrator never records `{pr}` — yet a real PR now exists on GitHub. On resume, Stage 2 would instruct Forge to start fresh, potentially creating a duplicate PR. The `gh pr list --head feature/issue-{n}-*` fallback in Stage 2 only runs "if Forge signals completion without a PR" — not on a crash-and-resume.

### Automator

A CI/CD pipeline invoking this skill headlessly on every newly-created issue as part of a deploy pipeline. The headless output contract is well-designed. **Bright spots:** structured JSON for every exit, `loop_iterations` in every output, resumable state. **Friction point:** there is no way for the automator to know the _current_ status of a running invocation — only terminal exits emit JSON. A CI system that wants to surface "currently on Stage 3, Loop 2" to a dashboard has no polling hook. There is also no webhook or callback URL parameter — the automator must wait for the process to complete synchronously, which for a multi-loop run could take significant time.

---

## Headless Assessment

**Level: Headless-ready**

The skill already has a complete headless implementation with `--headless` / `-H`, structured JSON for every exit path, a full arg set (`--issue`, `--start-stage`, `--coverage-command`, `--coverage-threshold`, `--base-branch`), and a resumable state file. This is one of the better-prepared headless implementations a workflow scanner is likely to see.

**Remaining interaction points that could be improved:**

| Interaction Point | Current Behavior | Headless Enhancement |
|---|---|---|
| Coverage tool not installed | `install_command` run silently? | Emit JSON with `install_command` so CI can surface it |
| PR not found after Forge | Asks Forge to open PR | Emit `subagent_failure` with detail instead of looping |
| Project documentation update | "Project-dependent; update whatever tracks work" | Headless mode has no guidance — this step is a silent no-op or undetectable failure |
| Completion message | "Inform {user_name} that issue {n} is complete" | In headless mode this personal message is vestigial — the JSON covers it |

---

## Key Findings

### 1. Silent State Override on `--start-stage` with Existing State File
**Severity:** high-opportunity
**Affected area:** On Activation / SKILL.md
**What I noticed:** When a state file exists AND `--start-stage` is explicitly provided, the spec says the state file restore only happens when `--start-stage` was _not_ provided. But there is no warning or confirmation when `--start-stage` overrides a state file. A user who accidentally provides the wrong start stage could wipe loop progress silently in interactive mode, or a CI pipeline could unknowingly restart a loop that was mid-convergence.
**Suggestion:** In interactive mode, if a state file exists and `--start-stage` is explicitly provided, emit: "State file found for issue {n} (Stage {saved_stage}, Loop {saved_loop_count}). You've requested start at Stage {start-stage} — this will override the saved state. Continue? [y/N]". In headless mode, emit a `warnings` field in the success/halted JSON if a state override occurred.

### 2. Orphaned PR on Crash-and-Resume
**Severity:** high-opportunity
**Affected area:** Stage 2 (Development) / `02-development.md`
**What I noticed:** If Forge opens a PR but crashes before returning its number, the state file never records `{pr}`. On resume, Stage 2 checks for an existing PR only "if Forge signals completion without a PR" — not on a fresh invocation after a crash. This means a resume after Forge crash could spawn a second PR for the same issue.
**Suggestion:** At the start of Stage 2 (before invoking Forge), always run `gh pr list --head feature/issue-{n}-* --json number,state` to check for an existing open PR. If one is found, pre-populate `{pr}` before invoking Forge and brief Forge in `resume-from-update` mode rather than fresh-start mode, even on the first entry of a new session.

### 3. diff-cover XML Path Not Configurable
**Severity:** medium-opportunity
**Affected area:** Stage 3 (Coverage Gate) / `03-coverage-gate.md`
**What I noticed:** The diff-cover invocation hardcodes `coverage.xml` as the input file. When `--coverage-command` points to a custom command that writes XML to a different path, diff-cover silently operates on a stale or missing file rather than the actual coverage output.
**Suggestion:** Add a `--coverage-xml-path <path>` parameter to the skill's arg set, defaulting to `coverage.xml`. Pass this to diff-cover as `--coverage-xml-path`. Document it alongside `--coverage-command` in SKILL.md.

### 4. Stage 5 Does Not Handle Already-Merged PR
**Severity:** medium-opportunity
**Affected area:** Stage 5 (Merge & Close) / `05-merge-close.md`
**What I noticed:** `gh pr merge {pr} --squash --delete-branch` fails with an error if the PR is already merged (e.g., a teammate merged it between Stage 4 and Stage 5). The Stage 5 error-handling advice ("do not restart — the PR is already merged") only applies after a _successful_ merge command. If the command itself fails with "already merged," the skill would halt rather than recognizing this as a success state.
**Suggestion:** After `gh pr merge` fails, check PR state: `gh pr view {pr} --json state --jq '.state'`. If `MERGED`, treat as success and continue to issue-close. Emit a soft notice: "PR #{pr} was already merged — continuing to issue close."

### 5. No Diagnostic Depth in Subagent Failure JSON
**Severity:** medium-opportunity
**Affected area:** Subagent Failure Handling / SKILL.md
**What I noticed:** The `subagent_failure` JSON includes `"agent"` and `"detail"` but does not distinguish transient failures (auth expired, network timeout) from permanent ones (malformed artifact, logic error). A CI system receiving this JSON has no signal on whether to retry vs. escalate.
**Suggestion:** Add a `"failure_class"` field with values `transient` / `permanent` / `unknown` to the subagent failure JSON. Add guidance in the Subagent Failure Handling section for how the orchestrator should classify: GitHub auth errors and network timeouts → `transient`; missing artifact, unparseable output → `permanent`. This lets automators implement retry logic without human triage.

### 6. No "What Comes Before This?" Orientation for First-Timers
**Severity:** medium-opportunity
**Affected area:** SKILL.md — Overview
**What I noticed:** SKILL.md states "Runs after the Architect has produced... and Sentinel has produced..." but does not link to how to invoke those agents. A first-time user who hits Entry Gate failure knows what's missing but not how to produce it.
**Suggestion:** Add a "Workflow Position" callout box or bullet in SKILL.md with: "Before running this skill: (1) run `agent-architect` for issue {n} to produce the design, (2) run `agent-shift-left` for issue {n} to produce the test plan." This is a one-line addition that saves first-timers a search.

### 7. Coverage Threshold Override Not Reflected in State File
**Severity:** low-opportunity
**Affected area:** State persistence / SKILL.md
**What I noticed:** The state file JSON schema includes `issue`, `stage`, `loop_count`, `pr`, `last_re_entry_reason`, and `updated_at` — but not `coverage_threshold` or `base_branch`. If a session is resumed with different flags than the original invocation, the coverage gate could apply a different threshold or diff-cover base branch than the original run intended.
**Suggestion:** Add `coverage_threshold` and `base_branch` to the state file schema so resume sessions inherit the original invocation parameters rather than relying on the caller to remember to re-supply them.

### 8. Project Documentation Update is Headlessly Undefined
**Severity:** low-opportunity
**Affected area:** Stage 5 (Merge & Close) / `05-merge-close.md`
**What I noticed:** "Update project documentation" is explicitly project-dependent. In interactive mode, the LLM infers what to update. In headless mode, this step is effectively a no-op unless the project has documented its tracking artifacts somewhere. There's no way for a CI pipeline to know if this step was performed or skipped.
**Suggestion:** Add a `"docs_updated": true|false|"skipped"` field to the completion summary JSON, and instruct that headless mode should set this to `"skipped"` if no project-documentation artifacts are detectable, rather than attempting open-ended inference.

### 9. No Progress Hook for Long-Running Headless Runs
**Severity:** low-opportunity
**Affected area:** Headless Output Contract / SKILL.md
**What I noticed:** Headless mode only emits JSON on terminal exits. A multi-loop run (3 iterations, each with Forge + Gauntlet) could run for many minutes with no output. A CI system has no signal that the process is still alive vs. hung.
**Suggestion:** Emit a structured progress line to stdout at each stage transition (not just on exit): `{"status":"in_progress","stage":N,"loop_count":N,"issue":"{n}","timestamp":"..."}`. This does not break the output contract (terminal exits remain the only `success`/`halted`/`failed` emissions) but gives automators a liveness signal.

### 10. Missing Three-Mode Architecture (Guided / Yolo / Autonomous)
**Severity:** low-opportunity
**Affected area:** Overall skill design
**What I noticed:** The skill has one interaction style: headless or interactive. There is no "yolo" mode where the user says "just do it, confirm nothing, tell me when you're done." Interactive mode currently implies the user is watching and confirming; headless implies a machine caller with full pre-supplied args. A power-user developer who wants to run this with their laptop open but not be asked questions has no clean path.
**Suggestion:** Consider a `--yolo` flag (or `autonomous` mode) that runs interactively but suppresses all confirmation prompts and progress narration except the final summary. This is distinct from headless (which requires structured JSON) and interactive (which narrates every stage). Many power users in this workflow category would find this the ideal mode.

---

## Top Insights

**1. The orphaned-PR crash-and-resume gap is the most consequential blind spot.** The state file is the skill's resilience backbone, but it only records state _after_ a clean handoff. A Forge crash between "PR opened" and "PR number returned" leaves the system in a state the resume logic doesn't account for. This is not a theoretical edge case — network interruptions and context compaction mid-subagent are common. Pre-checking for an existing PR on branch `feature/issue-{n}-*` before every Stage 2 entry is a small change with high protective value.

**2. The diff-cover hardcoded XML path is a silent-failure trap for monorepo users.** The `--coverage-command` flag was added specifically for users who can't use auto-detection — often monorepo/sub-package users. But the diff-cover legacy debt check that follows uses `coverage.xml` without knowing where the custom command wrote it. This means the one population most likely to use `--coverage-command` is the one most likely to get a silent wrong result from diff-cover. Adding `--coverage-xml-path` closes this gap completely.

**3. The headless output contract is excellent but lacks a liveness signal.** The structured JSON design is clean and usable. The single gap — no in-progress emissions — means CI pipelines can't distinguish "running normally" from "hung." A single `in_progress` JSON line per stage transition would make this skill genuinely production-grade for automated pipelines without touching the terminal exit contract.

---

## Facilitative Patterns Check

This skill is primarily an orchestrator, not a discovery/interview workflow. Most facilitative patterns are not applicable. The relevant assessment:

| Pattern | Present? | Assessment |
|---|---|---|
| **Soft Gate Elicitation** | N/A | No discovery/interview stages — correctly absent |
| **Intent-Before-Ingestion** | Partial | Interactive mode asks for issue number before loading anything — good. But there is no "what's your goal today?" framing for a first-timer who might benefit from knowing the skill's scope. |
| **Capture-Don't-Interrupt** | N/A | No open-ended user input stages |
| **Dual-Output** | Not present | The completion summary JSON is machine-readable, but there is no human-readable summary of what was produced (contracts written, test cases added, coverage achieved, findings addressed). A brief human summary alongside the JSON would serve interactive users. |
| **Parallel Review Lenses** | Not present | The Gauntlet is a single review agent. Not suggesting multiple Gauntlets — the adversarial review design is intentional — but noting the pattern is absent. |
| **Three-Mode Architecture** | Partial | Headless/interactive split is present; yolo/autonomous mode for power-user interactive is missing (see Finding #10). |
| **Graceful Degradation** | Partial | Subagent failure writes state and halts cleanly. But there is no fallback path when a subagent is unavailable — the skill always halts rather than suggesting a manual alternative. For interactive mode, "here's what Forge would have done, you can do it manually and resume at --start-stage 3" would be more graceful than a hard stop. |

**Highest-value missing pattern:** Dual-Output. The completion summary JSON is well-structured for machines. Adding a 3-5 line human narrative at Stage 5 completion ("Issue #47 merged. 2 loops. Coverage: 83%. Gauntlet found 3 shadows, all addressed. PR #112 merged and branch deleted.") would make interactive runs feel finished rather than just... stopped.
