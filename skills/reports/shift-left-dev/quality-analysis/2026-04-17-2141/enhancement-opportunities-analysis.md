# Enhancement Opportunities Analysis: shift-left-dev

**Scanner:** DreamBot — Creative Edge-Case & Experience Innovation
**Date:** 2026-04-17
**Skill:** shift-left-dev

---

## Skill Understanding

shift-left-dev is a TDD development loop orchestrator that takes a GitHub Issue from validated prerequisites through contract→test→code implementation, coverage gating, adversarial review, and merge. Its primary user is a developer (specifically Clay) working on a codebase that already has BMad architecture and test plans produced by upstream agents (Architect, Sentinel). The skill's central assumption is that it is always invoked mid-pipeline — meaning the design doc and test plan already exist before this skill starts, and three specialized subagents (Forge, Sentinel, Gauntlet) are installed and callable.

---

## User Journeys

### First-Timer

A developer new to the BMad workflow activates shift-left-dev, not yet knowing that it expects the Architect and Sentinel to have already run. They provide an issue number eagerly. The Entry Gate fires and returns a halt with a clear error about a missing design doc. That's actually a good experience — the messages are specific and actionable. The friction point is that there's no guidance on *what to do next* beyond the error. The halt message says "The Architect must produce this before development begins" but doesn't say how to invoke the Architect, where to find it, or what skill to use. The first-timer is left knowing what's missing but not how to get it.

**Friction:** Halt messages are accurate but don't offer a "here's what to run next" escape hatch.
**Bright spot:** The Entry Gate validates all three prerequisites together and gives specific, targeted messages per failure — not a generic error.

### Expert

An experienced developer has their design and test plan ready, invokes the skill with the issue number in their opening message, and wants the loop to run as fast as possible. The skill handles this reasonably — the issue number can be supplied up-front. However, if they're returning to a loop iteration they already know is a coverage gap, they have no way to signal that and skip straight to Stage 2's re-entry path. They must let the skill re-run the Entry Gate validation, re-invoke Forge, and await coverage results they already know will fail. Iteration feels ceremonially slow when the expert already knows the loop's current state.

**Friction:** No fast-forward mechanism for a known state. No way to inject "I'm at Stage 3 with 58% coverage, proceed accordingly."
**Bright spot:** The re-entry brief (carry forward reason, test plan delta, PR number) is thoughtfully designed — it's explicit that Forge should use `resume-from-update` rather than starting fresh.

### Confused User

A developer invokes shift-left-dev when they wanted to just run the Gauntlet on an existing PR (not the full loop), or when they're trying to start a new feature without any issue at all. The skill's activation description — "start development, implement issue, run the dev loop" — is fairly specific, so genuine confusion is less likely. But a developer who has an open issue but no design or test plan yet might think this skill handles those too. The Entry Gate halt will disabuse them, but without a "here's what to run first" message they might spin in place.

**Friction:** No routing suggestions when the user is in the right area but wrong skill state.
**Bright spot:** Skill description triggers are specific enough to filter most genuine misfires before the skill starts.

### Edge-Case User

A developer is implementing two closely related issues simultaneously. They invoke shift-left-dev for issue 42, complete the loop, and now want to start issue 43 — but issue 43's test plan references contracts created during issue 42's implementation that haven't merged yet (the PR is in review). The skill has no awareness of cross-issue dependency. It validates that the design and test plan files exist, but it cannot know that Forge is about to implement against a contract that doesn't exist in the base branch yet.

Another edge case: what if the issue number contains a non-standard GitHub URL or prefix (e.g., the user types `GH-42` or `#42` or a full URL instead of bare `42`)? The skill passes `{n}` directly to `gh issue view {n}` — `gh` handles some of these, but the skill makes no attempt to normalize input.

**Friction:** Cross-issue dependency is invisible to the loop. Input normalization for issue number is not addressed.
**Bright spot:** The loop invariant (≥70% coverage, no Medium+ findings) provides a hard quality floor regardless of what Forge produces.

### Hostile Environment

The `check-coverage.py` script handles undetected languages by returning an error JSON and exit code 1. But Stage 3 instructs the skill to follow the `install_command` output before proceeding — for languages like Kotlin/Java where the install command is "configured in build.gradle," this instruction is unclear and could stall the loop. Worse: if the project uses a monorepo with multiple language subdirectories, the script will match the first indicator file found at the project root, which may not be the correct one for the code being tested.

If the Gauntlet or Sentinel subagent is unavailable (not installed, crashes, or returns garbled output), the skill has no fallback. The loop will stall silently at Stage 4 with no recovery path.

**Friction:** Monorepo ambiguity in coverage detection. No fallback when a subagent fails.
**Bright spot:** The coverage script returns structured JSON with actionable install hints for most languages.

### Automator

An orchestration agent or CI pipeline wants to invoke shift-left-dev headlessly, supplying issue number 42 via parameters and expecting the loop to run to completion and return the merged PR URL. The skill cannot do this today. Every stage requires the invoking agent to read a new reference file, invoke a subagent, and parse output before routing to the next stage. The skill is written as a conductor's score, not a self-executing pipeline. A CI system invoking it would need to be an active participant in the orchestration — which defeats the purpose.

**Friction:** No self-executing path; requires human-or-agent-in-the-loop at every stage transition.
**Bright spot:** The stage structure and clear entry/exit conditions make headless adaptation straightforward to design.

---

## Headless Assessment

**Level: Easily Adaptable**

The skill's interaction points are almost entirely routing decisions, not discovery conversations. The inputs needed to run the full loop are known up front: issue number, project root, and optionally a "start at stage N" flag for re-entry. Every HITL moment is a gate or a subagent invocation — none of them are conversations.

What a headless invocation would need:
- `issue_number` — mandatory
- `project_root` — mandatory (could be inferred from CWD if not supplied)
- `start_stage` — optional, defaults to 1; allows re-entry at 2/3/4 without repeating earlier stages
- `headless` flag — when set, skip any confirmations and run the loop to completion autonomously

Which stages could auto-resolve:
- **Stage 1 (Entry Gate):** Fully auto-resolvable. It's pure validation with binary pass/fail.
- **Stage 2 (Development):** Auto-resolvable — just invoke Forge with the brief and await PR creation.
- **Stage 3 (Coverage Gate):** Auto-resolvable — run the script, parse output, route automatically.
- **Stage 4 (Review):** Auto-resolvable — invoke Gauntlet, read the report, route on verdict.
- **Stage 5 (Merge & Close):** Auto-resolvable — three deterministic commands.

Output contract for headless mode: `{ "pr_url": "...", "issue": 42, "loops": 2, "final_coverage": "78%", "status": "merged" }`

Where the `headless` flag would be checked: Stage 5 currently informs "Clay" by name — in headless mode this should be suppressed or replaced with structured output.

---

## Key Findings

### 1. No Upstream Routing on Entry Gate Halt

**Severity:** high-opportunity
**Area:** Stage 1 (Entry Gate)
**Observation:** When the Entry Gate halts because the design or test plan is missing, the user receives a clear message about what's absent but zero guidance on how to produce the missing artifact. For a first-timer or someone who ran the skill prematurely, the halt is a dead end.
**Suggestion:** Extend each halt message with a one-line routing hint: "Run the Architect skill to produce the design document before continuing." and "Run Sentinel's `create-test-plan` capability to produce the test plan." These hints don't need to invoke anything — just telling the user the next step prevents abandonment friction.

---

### 2. No Subagent Failure Recovery

**Severity:** high-opportunity
**Area:** Stages 2, 3, 4 (all subagent calls)
**Observation:** Forge, Sentinel, and the Gauntlet are invoked with no fallback if they're unavailable, crash mid-task, or return output that can't be parsed. The skill has no graceful degradation path — a subagent failure stalls the entire loop with no recovery guidance.
**Suggestion:** Add a failure clause to each subagent invocation stage: "If the agent is unavailable or errors, report the failure with the agent name, the point of failure, and what the user should do manually (e.g., 'Forge is unavailable — manually create the PR on branch `feature/issue-{n}-{slug}` and re-enter at Stage 3')." This transforms dead stalls into recoverable states.

---

### 3. Hardcoded Mention of "Clay" in Stage 5

**Severity:** medium-opportunity
**Area:** Stage 5 (Merge & Close)
**Observation:** The merge stage ends with "Inform Clay that issue `{n}` is complete." This is the only stage with a hardcoded user name. It's a minor issue in interactive mode (Clay is the likely user), but it's a signal that the skill hasn't been fully generalized — and in headless or multi-user contexts it's simply wrong.
**Suggestion:** Replace "Clay" with "the user" or use a config variable (`{user_name}`) sourced from `config.user.yaml`. The config load in SKILL.md's On Activation already reads `config.user.yaml` — this is the right place to store a name preference.

---

### 4. Monorepo Coverage Detection Ambiguity

**Severity:** medium-opportunity
**Area:** Stage 3 (Coverage Gate), `check-coverage.py`
**Observation:** The coverage detection script matches the first indicator file at the project root. In a monorepo with a `pyproject.toml` at root (for tooling config) and a `go.mod` in the actual service directory, the script will detect Python and run pytest — which finds no tests. This is a silent false positive: coverage runs, finds nothing, and may report 0% (triggering a loop) or 100% (incorrectly passing).
**Suggestion:** Either (a) accept an optional `--src-dir` argument to the script so the skill can pass the relevant subdirectory, or (b) add a config option in `config.yaml` to override the detected language/tool. A one-line addition to Stage 3 — "If the project uses a monorepo, consult `_bmad/config.yaml` for a `coverage_src_dir` override" — would cover most real cases without script changes.

---

### 5. No Loop Iteration Cap

**Severity:** medium-opportunity
**Area:** Stages 2–4 loop
**Observation:** The loop re-enters Stage 2 whenever coverage is below 70% or the Gauntlet finds Medium+ issues. There is no escape hatch if the loop iterates indefinitely — for instance, if Sentinel keeps adding test cases that Forge implements incorrectly, or if the Gauntlet surfaces the same findings repeatedly (e.g., because they're architectural, not fixable by test additions). A pathological loop could run forever.
**Suggestion:** Add a loop iteration counter. After 3 iterations without reaching Stage 5, surface a halt: "This issue has looped {N} times without converging. Review the Gauntlet's latest findings manually — there may be a systemic issue that test-plan iteration cannot resolve." This transforms an infinite loop into a debugging prompt.

---

### 6. Coverage Gate Doesn't Differentiate New vs. Existing Code

**Severity:** medium-opportunity
**Area:** Stage 3 (Coverage Gate)
**Observation:** The 70% threshold applies to the project's total coverage output. If an existing legacy codebase has 40% coverage and the new feature code is fully covered, the loop will still fail and route Sentinel to add tests for uncovered legacy paths — which is outside the scope of this issue. This could inflate the work required for any issue in a legacy codebase.
**Suggestion:** Suggest using coverage diffing (e.g., `pytest-cov`'s `--cov-report` with a branch comparison, or `diff-cover`) to gate only on new/changed lines rather than total project coverage. Add a note in Stage 3: "If the project has pre-existing coverage debt, consider configuring `diff-cover` to gate on changed lines only — this is more precise for issue-scoped development." This prevents the loop from expanding scope unnecessarily.

---

### 7. No Progress Indicator for Multi-Stage Loop

**Severity:** low-opportunity
**Area:** All stages
**Observation:** The skill moves through up to five stages silently — there's no convention for communicating to the user where the loop currently is or how many iterations have completed. In a long-running loop (three iterations, each with Forge + Gauntlet invocations), the user has no ambient awareness of progress.
**Suggestion:** Add a lightweight status prefix to each stage's opening: e.g., "**[Shift-Left | Stage 2/5 | Loop 1]** Briefing Forge…" This is low-cost to implement (a single formatting convention in each reference file's preamble) and substantially improves the user's sense of position within a long workflow.

---

### 8. No Explicit PR State Check on Re-entry

**Severity:** low-opportunity
**Area:** Stage 2 re-entry path
**Observation:** On loop re-entry, Stage 2 tells Forge to use `resume-from-update` and provides the existing PR number. But it doesn't verify that the PR is still open before re-briefing Forge. If the PR was inadvertently closed or merged between iterations, Forge will attempt to push to a closed PR with undefined results.
**Suggestion:** Add a single validation line at the start of the re-entry path: "Verify `gh pr view {pr}` shows the PR is still open before re-briefing Forge. If closed, report to the user and halt."

---

### 9. Stage 5 Documentation Update Is Vague

**Severity:** low-opportunity
**Area:** Stage 5 (Merge & Close)
**Observation:** "Update project documentation — update any GitHub-tracked progress artifacts for this issue… The specific artifacts are project-dependent; update whatever tracks work in progress for this project." This is an invitation for the agent to hallucinate or guess at project-specific structure. Different projects will have wildly different conventions, and an agent doing its best here could make noisy or wrong updates.
**Suggestion:** Either make this step conditional on the presence of a `progress_artifacts` key in `config.yaml` (defining which files/boards to update), or explicitly note "Skip this step if no progress artifacts are configured." Vague instructions at the end of a workflow are where agents diverge most from user intent.

---

## Top Insights

**1. The skill is one loop-cap away from being safe to run autonomously.** The loop structure is clean, the invariants are well-defined, and the subagent briefs are specific. The single biggest risk is that the loop has no exit condition other than passing quality gates — a loop-iteration cap with a diagnostic halt would make this safe to run without supervision.

**2. The Entry Gate is the highest-leverage touchpoint for new users, and it currently dead-ends on failure.** Every halt message is accurate but leaves the user with no path forward. Adding a single routing hint per halt message would convert the most common "wrong start" experience from a brick wall into a tutorial moment. This costs almost nothing to implement.

**3. The skill is easily adaptable for headless/pipeline use.** All interaction points are routing decisions, not conversations. A `headless` flag, a `start_stage` parameter, and a structured output contract would make this invocable from CI or other orchestration agents with minimal changes. Given that it's part of a BMad suite likely to be orchestrated by other skills, this is a high-value adaptation.

---

## Facilitative Patterns Check

| Pattern | Present? | Assessment |
|---|---|---|
| **Soft Gate Elicitation** | N/A | The skill doesn't involve user discovery — it's a process conductor. This pattern doesn't apply. |
| **Intent-Before-Ingestion** | Partial | The skill asks for the issue number before loading any reference files, which is intent-first. However, it doesn't ask "what state are you starting from?" before loading Stage 1, which could save validation time for known re-entry scenarios. |
| **Capture-Don't-Interrupt** | N/A | No free-form user input beyond the issue number. Not applicable. |
| **Dual-Output** | Missing | The skill produces a merged PR but no structured summary artifact (coverage achieved, loop count, Gauntlet findings summary). A lightweight output distillate at Stage 5 would make this skill composable — another orchestrating skill could read `{project-root}/planning/reviews/issue-{n}-summary.json` to know what happened. Medium-opportunity. |
| **Parallel Review Lenses** | Absent | The Gauntlet is a single review agent. No multi-lens review is used. For this type of skill (code review, not artifact creation), this pattern is less critical — but worth noting if the Gauntlet itself supports multiple reviewers internally. |
| **Three-Mode Architecture** | Missing | The skill supports only one mode: fully interactive, stage-by-stage. A headless/autonomous mode (see Headless Assessment) would be high-value. A "status-check" mode (report current loop state without executing) could also be useful. High-opportunity. |
| **Graceful Degradation** | Missing | No fallback paths for subagent unavailability (see Finding 2). Every subagent-dependent stage blocks on failure. High-opportunity. |

**Most valuable patterns to add (ranked):**
1. **Graceful Degradation** — the most likely real-world failure mode; transforms hard stalls into recoverable states
2. **Three-Mode Architecture** — adding a headless mode dramatically increases the skill's composability value
3. **Dual-Output** — a structured summary at Stage 5 would enable downstream automation without parsing prose output
