# Enhancement Opportunities Analysis: shift-left-dev

**Scanner:** DreamBot — Creative Edge-Case & Experience Innovation
**Skill:** shift-left-dev
**Date:** 2026-04-18

---

## Skill Understanding

`shift-left-dev` orchestrates a complete TDD development loop for a GitHub Issue — pre-flight validation through contract→test→code implementation, coverage gating, adversarial review, and final PR merge. Its primary user is a developer (or an automated pipeline) who has a design document and test plan already in hand and wants the skill to drive the entire implementation cycle autonomously. The core assumption is that upstream artifacts (design doc, test plan) exist and that three named subagents (Forge, Sentinel, Gauntlet) are available and well-behaved. A hard loop cap of 4 keeps infinite cycles impossible, but convergence is assumed to be achievable within that window.

---

## User Journeys

### First-Timer

**Narrative:** A developer hears about shift-left-dev and invokes it with `--issue 42`. They haven't run the Architect agent yet, so the prerequisites check fails. The halt message tells them to "Run the Architect agent to produce this artifact first" — but they have never heard of the Architect agent, don't know its name, and don't know how to invoke it.

**Friction points:**
- The entry-gate halt messages name the missing artifact but not the skill or command to produce it. A first-timer stares at "Run the Architect agent" with no actionable next step.
- No onboarding or "how this fits the larger workflow" framing. The SKILL.md's "Workflow position" note is minimal — a first-timer likely reads it after already hitting a wall.
- `{communication_language}` and `{user_name}` are config values. A first-timer with no `_bmad/config.yaml` gets raw template tokens in output if substitution silently fails.

**Bright spots:** The prerequisites script exits cleanly and returns structured JSON, so the failure signal is immediate rather than cryptic.

---

### Expert (Power User)

**Narrative:** An experienced developer already knows all three subagents exist, has the design doc and test plan in place, and wants to run the entire loop headlessly against a CI pipeline. They pass `--headless --issue 99`.

**Friction points:**
- In headless mode the skill says "complete all stage transitions autonomously" but the stage files themselves still contain phrases like "Ask the user" (Stage 3's language detection fallback). The headless contract at the stage level is incomplete — one unhandled branch breaks the whole run.
- The completion JSON at Stage 5 is emitted to stdout in headless mode, but there's no machine-readable progress signal during the loop. A CI job watching the process has no idea whether it's on loop 1 of 4 or loop 3 of 4 unless it parses prose progress prefixes.
- No way to override the 70% coverage threshold from the command line. An expert working on a legacy repo that realistically can't reach 70% on changed lines even with diff-cover must edit config or modify the skill itself.

**Bright spots:** `--start-stage` and `--issue` flags provide meaningful resume control. The loop cap prevents runaway cycles.

---

### Confused User

**Narrative:** A developer invokes this skill thinking it will write the design document and test plan for them, not understanding the "Workflow position" prerequisite. They hit the entry-gate halt on the first run.

**Friction points:**
- The halt messages assume the user understands the upstream pipeline. There's no gentle reorientation: "This skill runs after planning is complete. If you haven't done planning yet, try the Architect skill first."
- The SKILL.md description says "Use when user says 'start development'" — this trigger phrase maps perfectly to what a confused user would say. They invoke it too early, and the skill halts without helping them understand the broader workflow.

**Bright spots:** The halt is clean rather than a confusing mid-flow failure — the user at least knows they're blocked.

---

### Edge-Case User

**Narrative:** A developer is working on an issue where the project has no tests at all (a greenfield with no test framework configured) and runs Stage 3.

**Friction points:**
- `check-coverage.py` exits with code 1 if language is undetected. The skill halts and asks the user for the coverage command. But if the user provides a command and coverage runs cleanly, Stage 3 resumes using that raw command output — it then pipes into `parse-coverage-report.py --tool {tool}`, but `{tool}` is now undefined because it came from user input, not the JSON detection result. The stage file says "no JSON parsing needed" but `{tool}` substitution is left dangling.
- An issue with multiple PRs already open (because the developer manually created a branch before invoking the skill) is never checked at Stage 1. Stage 2 re-entry checks the PR state but only after Forge already tried to open a new one.
- `--start-stage 3` without a PR number in scope would leave `{pr}` unresolved throughout Stage 3 and 5.

**Bright spots:** diff-cover fallback for legacy coverage debt is a genuinely thoughtful edge case that most workflows skip.

---

### Hostile Environment

**Narrative:** Midway through a multi-loop run, context compaction occurs. The skill loses `{loop_count}`, `{pr}`, and the re-entry reason. The next user message restarts the skill from the top.

**Friction points:**
- No state persistence between sessions. `loop_count`, `pr`, and re-entry reason are carried purely in conversational context. A compaction or session restart resets everything — the user must reconstruct state manually using `--start-stage`.
- When a subagent fails, the skill halts and prints manual recovery instructions. But it doesn't write any state artifact to disk that would let `--start-stage` resume cleanly without re-reading the entire conversation. The user must remember which loop iteration they were on.
- GitHub API rate limits are never mentioned. If `gh pr view` or `gh issue close` fails with a rate-limit error, the skill has no retry guidance and may halt confusingly.

**Bright spots:** `--start-stage` provides a well-designed manual recovery path that partially compensates for the stateless design.

---

### Automator (Headless Pipeline / CI)

**Narrative:** A CI pipeline invokes the skill headlessly after an upstream planning pipeline completes. It passes `--headless --issue {n}` and expects a JSON result.

**Friction points:**
- Stage 3's language-detection fallback halts and asks the user — this is interactive-only behavior with no headless alternative. In a headless pipeline this becomes a hang or crash with no output.
- There is no explicit input contract documented for headless invocation: what environment variables or flags does headless mode require beyond `--issue`? What is the expected exit code on success vs. failure? This makes CI integration a guessing game.
- The completion JSON schema in Stage 5 doesn't include failure cases. A pipeline that wants to detect "looped out without converging" vs "succeeded" has to parse prose output from the loop-cap halt, which is not machine-readable.
- If context compaction drops state mid-run in headless mode, the pipeline receives no output at all — a silent hang rather than a structured failure.

**Bright spots:** `--headless` flag exists and is documented. The completion JSON schema is a good start.

---

## Headless Assessment

**Level: Easily Adaptable**

The skill already has `--headless` defined and Stage 5 emits a JSON completion summary. However, several interaction points are not yet headless-safe:

| Stage | Interaction Point | Current Behavior | Headless Gap |
|-------|------------------|------------------|--------------|
| Stage 3 | Language undetected | Halts, asks user for command | No headless alternative — should check config or fail with structured JSON |
| Stage 2 | PR state check | Halts if PR unexpectedly closed | Output is prose, not structured — pipeline can't parse it |
| SKILL.md | Issue number request | "Ask for the issue number if not already provided" | Headless invocation without `--issue` hangs silently |
| Stage 5 | Loop-cap halt | Prose halt message | Pipeline receives no machine-readable failure signal |

**What a headless invocation needs:**
- Mandatory `--issue {n}` (already partially handled)
- Optional `--coverage-command` to pre-supply the coverage command when auto-detection fails
- Optional `--coverage-threshold` to override the 70% default
- Structured JSON on every halt/failure, not just on success

**Suggested output contract additions:**
```json
{
  "status": "success|failed|halted",
  "issue": "{n}",
  "pr": "{pr}",
  "exit_reason": "converged|loop_cap|subagent_failure|entry_gate_failure",
  "loop_iterations": N,
  "coverage_achieved": "{X}%",
  "gauntlet_verdict": "pass|blocked"
}
```

---

## Key Findings

### 1. Missing Headless Coverage-Tool Fallback
**Severity:** high-opportunity
**Affected area:** Stage 3 (coverage-gate.md)
**What:** When `check-coverage.py` exits with code 1 (language undetected), the skill halts and asks the user for the coverage command. In headless mode, this is a silent hang.
**Suggestion:** Add a `--coverage-command` flag to SKILL.md's headless args. In Stage 3, check whether this flag is set before falling through to the interactive prompt — if set, use it directly. If not set in headless mode, emit `{"status": "halted", "reason": "coverage_tool_undetected"}` and exit.

---

### 2. No Machine-Readable Failure Contract for Pipelines
**Severity:** high-opportunity
**Affected area:** SKILL.md, Stage 5
**What:** The completion JSON is only emitted on success. Every failure path (loop cap, subagent crash, entry gate halt) emits prose. A CI pipeline cannot distinguish "loop capped" from "subagent crashed" from "PR already merged" without parsing English text.
**Suggestion:** Define a single structured JSON envelope for all terminal states — success and failure — and emit it at every exit point in headless mode. The envelope from the Headless Assessment section above is a minimal starting point.

---

### 3. Entry-Gate Halt Messages Don't Route to the Next Skill
**Severity:** high-opportunity
**Affected area:** Stage 1 (entry-gate.md), SKILL.md
**What:** When the design doc or test plan is missing, the halt message names the artifact but doesn't tell the user which skill or command produces it. A first-timer or someone new to the BMad workflow hits a wall.
**Suggestion:** Append a one-line "Next step" to each halt message: e.g., "Run the Architect skill (`/bmad-agent-builder architect`) to produce this artifact." This costs nothing and eliminates a common dead-end for users who aren't already fluent in the full pipeline.

---

### 4. Unresolved `{tool}` Token After User-Supplied Coverage Command
**Severity:** medium-opportunity
**Affected area:** Stage 3 (coverage-gate.md)
**What:** When the user supplies a coverage command manually, Stage 3 says "no JSON parsing needed" — but the next step still references `parse-coverage-report.py --tool {tool}` where `{tool}` came from the JSON that was never parsed. The template variable is silently unresolved, likely causing the parse script to fail or behave unexpectedly.
**Suggestion:** When the user supplies the command directly, either (a) ask them to also specify the tool name (e.g., "Which tool does this use? `pytest`, `jest`, `go test`?"), or (b) add a `--auto-detect` mode to `parse-coverage-report.py` that infers the tool from the output format. Update Stage 3 to branch cleanly: user-supplied path vs. auto-detected path, with no shared steps that reference `{tool}`.

---

### 5. No State Persistence Across Sessions
**Severity:** medium-opportunity
**Affected area:** SKILL.md, all stages
**What:** `loop_count`, `pr`, and re-entry reason are carried purely in conversational context. A session restart or context compaction resets them. The user must reconstruct state manually and use `--start-stage` with the right loop count.
**Suggestion:** At each stage transition and loop iteration, write a lightweight state file to disk: `{project-root}/planning/.shift-left-state-{n}.json` containing `{loop_count}`, `{pr}`, `{stage}`, and `{last_re_entry_reason}`. On startup, read this file if it exists (and `--start-stage` is not explicitly provided) to auto-resume. This transforms a fragile memory-dependent workflow into a recoverable one.

---

### 6. Loop-Cap Halt Doesn't Emit Resume Instructions for Headless Mode
**Severity:** medium-opportunity
**Affected area:** SKILL.md
**What:** When `loop_count` reaches 4, the halt message is a prose paragraph with a `--start-stage 2 --issue {n}` suggestion. In headless mode, this is not machine-readable and the pipeline receives an unexpected text output instead of the JSON it expects.
**Suggestion:** Emit the loop-cap halt as structured JSON in headless mode: `{"status": "halted", "reason": "loop_cap", "loop_count": 4, "resume_with": "--start-stage 2 --issue {n}"}`. Then write the prose message only in interactive mode.

---

### 7. No Coverage Threshold Override
**Severity:** medium-opportunity
**Affected area:** Stage 3 (coverage-gate.md), SKILL.md
**What:** The 70% coverage threshold is hardcoded in Stage 3. Teams with legacy codebases, generated code, or intentionally excluded paths may have a legitimate threshold that differs from 70% — but there's no way to configure it without editing the skill directly.
**Suggestion:** Add an optional `--coverage-threshold` flag (default 70) to SKILL.md's headless args, and read it from `_bmad/config.yaml` as `coverage_threshold`. Stage 3 replaces the hardcoded `70` with `{coverage_threshold}`. This is a one-line change per file but significantly increases the skill's portability across projects.

---

### 8. Duplicate Shadow-File Routing Assumes No Pre-Existing Shadows
**Severity:** low-opportunity
**Affected area:** Stage 4 (review.md)
**What:** The routing check is `ls {project-root}/planning/shadows/issue-{n}-*.md` — if a shadow file from a prior iteration of the same issue still exists on disk (e.g., the developer manually reran the Gauntlet), the routing would incorrectly treat a pass as a failure.
**Suggestion:** Before invoking the Gauntlet, archive or delete any existing shadow file for issue `{n}`. Alternatively, use the date-stamped filename and check for today's shadow only: `ls {project-root}/planning/shadows/issue-{n}-$(date +%Y-%m-%d).md`. This makes routing deterministic regardless of prior run artifacts.

---

### 9. Success Amnesia at Completion
**Severity:** low-opportunity
**Affected area:** Stage 5 (merge-close.md)
**What:** At completion, the skill tells the user "issue {n} is complete and ready for the next issue." This is functional but doesn't surface the value created: how many loops it took, what coverage was achieved, which Gauntlet findings were resolved. The user did work they can't easily review.
**Suggestion:** The completion summary JSON is already being written — surface its key values in the human-readable close message: "Issue #{n} is complete. Coverage: {X}%, Iterations: {N}, Gauntlet: pass. Full summary at planning/reviews/issue-{n}-completion.json." This costs nothing and makes the outcome visible.

---

### 10. No Dry-Run Mode for Entry Gate
**Severity:** low-opportunity
**Affected area:** Stage 1 (entry-gate.md)
**What:** There's no way to check prerequisites without committing to starting the development run. A developer who wants to verify readiness across 5 issues before starting any of them has to invoke the skill 5 times and cancel each one.
**Suggestion:** Add a `--dry-run` flag that runs only Stage 1, reports the prerequisite check result, and exits cleanly without transitioning to Stage 2. This is a one-liner in Stage 1: check for `{dry_run}` flag after pass and emit `{"status": "ready", "issue": "{n}"}` instead of loading Stage 2.

---

## Facilitative Patterns Check

| Pattern | Present? | Assessment |
|---------|----------|------------|
| **Soft Gate Elicitation** | N/A | This is an execution workflow, not a discovery workflow. Not applicable. |
| **Intent-Before-Ingestion** | Partial | The skill asks for the issue number before loading Stage 1, which is the right order. However, it doesn't confirm the user's intent (e.g., "Do you want to run the full loop, or resume from a specific stage?") before scanning prerequisites. Minor gap. |
| **Capture-Don't-Interrupt** | N/A | No creative discovery phase. Not applicable. |
| **Dual-Output** | Partial | The completion JSON is an LLM-optimized distillate for downstream consumption, but it only exists at completion. No intermediate machine-readable output is available. Adding structured JSON for all exit states would complete this pattern. |
| **Parallel Review Lenses** | Missing | The Gauntlet is a single reviewer. There's no mention of fanning out multiple review perspectives — though the Gauntlet itself may do this internally. If the Gauntlet is a single-perspective reviewer, adding a second lens (e.g., a security-focused review or a performance-focused review) alongside it would increase the coverage of medium-opportunity findings caught per loop. |
| **Three-Mode Architecture** | Partial | Interactive and headless modes exist. A "dry-run" mode (entry gate only) is absent and would complete the architecture. |
| **Graceful Degradation** | Present | Subagent failure handling is explicitly documented — halt with manual recovery instructions. Could be improved with `--start-stage` auto-detection from disk state, but the pattern is present. |

**Most valuable missing pattern:** Structured headless output contract (Dual-Output) — this would transform the skill from "works headlessly if nothing goes wrong" to "reliably composable in pipelines."

---

## Top Insights

**1. The headless mode is half-built.** The `--headless` flag exists, Stage 5 emits JSON, and `--start-stage` provides resume. But the failure paths (loop cap, subagent crash, language undetected) emit prose and leave a pipeline hanging. Completing the output contract for all exit states is the single highest-leverage change — it makes the skill genuinely composable rather than just theoretically headless.

**2. Entry-gate halts are dead ends for first-timers.** The skill is positioned as the "start development" trigger, which is exactly what a first-timer would say. But the most common failure mode (missing upstream artifacts) offers no forward path — it names what's missing without saying how to get it. Routing halt messages to the next skill in the pipeline is a small text change with significant UX impact.

**3. State lives only in conversation memory.** The entire loop state — which iteration, which PR, why we're looping — is held in conversational context with no disk persistence. This is the skill's most fragile single point of failure. A lightweight state file written at each transition would make the skill resumable not just by flag but automatically, and would solve the compaction, session-restart, and subagent-crash recovery problem in one move.
