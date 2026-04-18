# Skill Cohesion Analysis: shift-left-dev

**Scan Date:** 2026-04-18
**Scanner:** SkillCohesionBot
**Skill Path:** `/Users/clay/Development/simpledev/skills/shift-left-dev`

---

## Assessment

`shift-left-dev` is a tightly cohered orchestration skill with a clear, purpose-matched stage flow and disciplined external agent delegation. The contract→test→code invariant is stated explicitly and the loop convergence mechanism is well-designed. The skill achieves what it promises: a quality-gated TDD development loop that refuses to ship until both coverage and adversarial review thresholds are met. Minor gaps exist around Sentinel's role in Stage 3 (it's invoked mid-stage but the entry-gate never confirms it exists), and the dependency on upstream artifacts (design + test plan) is validated but the recovery path is advisory rather than actionable within the skill itself.

---

## Cohesion Dimensions

### 1. Stage Flow Coherence — **Strong**

The five stages follow a clean, logical progression:
- Stage 1 (Entry Gate) is a proper pre-flight — validates inputs before any expensive work begins.
- Stage 2 (Development) is the core creation stage, correctly placed after validation.
- Stage 3 (Coverage Gate) gates quality before review — prevents expensive adversarial review on inadequate coverage.
- Stage 4 (Review) runs after implementation is coverage-proven.
- Stage 5 (Merge & Close) is the terminal success path.

The loop-back architecture (Stage 3 → Stage 2, Stage 4 → Stage 2) is coherent: both feedback loops route through development, which is the correct place to absorb new test plan information. The loop iteration cap with clear escape conditions is a notable strength — it prevents infinite convergence failure.

One minor quirk: the coverage gate's "check for legacy coverage debt" path (diff-cover) introduces a conditional bypass of the 70% threshold that isn't mentioned in the SKILL.md Overview. Users reading the overview won't know the gate is scoped to changed lines in legacy codebases. This is a behavior-vs-description gap, though not a flow problem.

### 2. Purpose Alignment — **Strong**

The skill's stated purpose — orchestrating a complete TDD loop from issue to merged PR — is exactly what the stages deliver. The "loop invariant" stated in SKILL.md (≥70% coverage + no Medium+ Gauntlet findings before merge) is enforced by Stage 3 and Stage 4 respectively; neither stage offers a bypass path that would violate it.

The "read-avoidance guard" in Stage 4 is a good example of design principles being actively enforced in execution instructions: the stage explicitly tells the agent not to read design/test artifacts itself, delegating to the Gauntlet directly. This honors the orchestrator-not-reader role stated in the Overview.

One subtle misalignment: SKILL.md states "Runs after Sentinel has produced `{project-root}/planning/test-plans/issue-{n}-plan.md`" as a precondition, but Stage 3 then re-invokes Sentinel mid-loop to expand the test plan when coverage gaps exist. The Overview implies Sentinel is upstream-only; the actual behavior uses Sentinel as a mid-loop collaborator. This isn't wrong, but the Overview framing creates a misleading picture of Sentinel's role.

### 3. Complexity Appropriateness — **Strong**

Five stages for a full TDD-gated development loop with quality gates, adversarial review, loop convergence, state persistence, headless/interactive dual modes, and multi-agent orchestration is if anything lean. The complexity in SKILL.md (args, state file format, headless output contract, subagent failure handling) is justified by the CI-automation use case. This is not over-engineered — each section earns its place.

The separation of concerns between SKILL.md (orchestration logic, state management) and reference files (stage instructions) is well-matched to complexity: the reference files are concise and focused, while the orchestration complexity lives in one place.

### 4. Gap & Redundancy Detection — **Moderate**

**Gaps:**

- **No agent availability check in Entry Gate for Sentinel.** Stage 1 checks for `agent-dev` and treats missing agents as warnings. But Stage 3 invokes `agent-shift-left` (Sentinel) without any prior availability check. If Sentinel is unavailable, the skill will fail mid-loop after Forge has already done work — a more disruptive failure point than Entry Gate would have been.
- **No test plan validation in Entry Gate.** Stage 1 verifies the test plan *exists* but does not validate it is non-empty or structurally sound. A zero-case or malformed test plan would pass Entry Gate and fail silently in Stage 2 when Forge tries to implement from it.
- **Loop-back re-entry reason is not verified.** Stage 2 instructs Forge to use `resume-from-update` when `{loop_count}` is set, but there's no check that Forge actually acknowledges the re-entry context before proceeding. If Forge starts fresh instead of resuming, duplicate or conflicting work could result.
- **No explicit state file cleanup on `--abandon` after loop iteration.** The `--abandon` handling deletes the state file cleanly, but if the in-progress PR exists, the skill takes no action to communicate this to the user (e.g., "Note: PR #{pr} is still open").

**Redundancies:**

- Coverage percentage is captured in Stage 3 and stored in state, but Stage 5 references `{coverage_pct}` in the completion summary with the comment "from Stage 3." This is fine, but there's no explicit instruction to carry `{coverage_pct}` into the Stage 5 context — it depends on the agent maintaining it from three stages ago. A state file read at Stage 5 entry would make this more robust.
- Stage 4's "verify Gauntlet output" step (checking for the review report with `ls`) and then "route on shadow file existence" (another `ls`) are two sequential filesystem checks that could be combined into a single structured check. Minor.

### 5. Dependency Graph Logic — **Strong**

The dependency chain is clean and correctly ordered. Each stage depends on the previous stage's outputs in a way that's both declared (via stage sequencing) and enforced (stage complete criteria before loading next reference). No circular dependencies exist.

The `after`/`before` dependency mechanism isn't used explicitly (this is a sequential skill, not a parallel DAG), but the handoff logic between stages is sound:
- Stage 1 must pass before Stage 2 loads.
- Stage 2 hands off PR number before Stage 3 runs.
- Stage 3 needs `{coverage_threshold}` and `{tool}` before producing the gate decision.
- Stage 4 depends on Stage 2's PR artifact.
- Stage 5 depends on Stage 4's approval signal.

One dependency concern: Stage 5 uses `{pr}` and `{coverage_pct}` that were set in earlier stages. The state file is the implied mechanism for carrying these across stages, but Stage 5 has no explicit instruction to read the state file on entry if context has been lost. This is a latent resilience gap.

### 6. External Skill Integration Coherence — **Strong**

The three external agents (`agent-dev`/Forge, `agent-shift-left`/Sentinel, `agent-code-review-gauntlet`/Gauntlet) each have clearly defined, non-overlapping roles:
- Forge: implementation (contracts → tests → code)
- Sentinel: test plan authoring and expansion
- Gauntlet: adversarial review

The invocation pattern is consistent: brief the agent, specify what to produce, validate the output before routing. The "read-avoidance guard" in Stage 4 is the clearest example of deliberate design thinking about agent delegation.

The skill handles subagent unavailability with a dedicated failure mode (transient/permanent/unknown classification), which is notably more sophisticated than most orchestration skills.

---

## Key Findings

### Finding 1 — Sentinel availability not checked at Entry Gate
**Severity:** Medium
**Area:** Stage 1 (Entry Gate) / Stage 3 (Coverage Gate)

Stage 1 checks for `agent-dev` availability (treating it as a soft warning) but does not check for `agent-shift-left`. Sentinel is invoked in Stage 3 after Forge has already done expensive work. If Sentinel is unavailable, the skill fails mid-loop with no pre-warning. 

**How to improve:** Add a Sentinel availability check to `check-prerequisites.py` or add it alongside the existing agent check in Stage 1. Treat it as a soft warning (same as agent-dev), but surface it early so users aren't surprised mid-loop.

---

### Finding 2 — SKILL.md Overview misrepresents Sentinel's role
**Severity:** Low
**Area:** SKILL.md Overview

The Overview states the skill "runs after... Sentinel has produced `{project-root}/planning/test-plans/issue-{n}-plan.md`" — implying Sentinel is a pure upstream dependency. But Stage 3 actively invokes Sentinel mid-loop to expand test plans when coverage gaps exist. Sentinel is a collaborator throughout the loop, not just an upstream producer.

**How to improve:** Update the Overview to reflect Sentinel's dual role: "Sentinel (`agent-shift-left`) authors the initial test plan and expands it during coverage-gap loop iterations."

---

### Finding 3 — diff-cover coverage scoping bypass not mentioned in Overview
**Severity:** Low
**Area:** Stage 3 (Coverage Gate) / SKILL.md

The SKILL.md loop invariant states "≥70%" as an absolute. Stage 3 contains a legitimate legacy-debt exception that scopes the threshold to changed lines only. A user reading the Overview would believe the 70% gate is always a project-wide check; in legacy codebases it may pass on far lower project-wide coverage.

**How to improve:** Add one sentence to the SKILL.md overview: "For existing codebases, coverage is scoped to changed lines using diff-cover when pytest-cov or jacoco is detected."

---

### Finding 4 — Stage 5 has no explicit state file read instruction
**Severity:** Low
**Area:** Stage 5 (Merge & Close)

Stage 5 uses `{pr}`, `{coverage_pct}`, `{loop_count}`, `{n}`, and `{base_branch}` in its completion summary but has no instruction to read the state file if context is lost. In a long-running headless session, the agent may not have these values in working memory by the time it reaches Stage 5.

**How to improve:** Add an explicit instruction at the top of Stage 5: "If `{pr}` or `{coverage_pct}` are not in context, restore them from `{project-root}/planning/.shift-left-state-{n}.json` before proceeding."

---

### Finding 5 — `--abandon` doesn't surface open PR
**Severity:** Low
**Area:** SKILL.md (--abandon handling)

`--abandon` deletes the state file and exits. If `{pr}` is recorded in the state file, there may be an open pull request that the user doesn't know to close. The skill silently discards this information.

**How to improve:** Before deleting the state file on `--abandon`, check if `pr` is non-null and print: "Note: PR #{pr} is still open — close or delete it manually if no longer needed." Then delete the state file.

---

### Finding 6 — No test plan content validation at Entry Gate
**Severity:** Low
**Area:** Stage 1 (Entry Gate)

`check-prerequisites.py` confirms the test plan file exists but the skill makes no attempt to verify it has usable content. A zero-case or stub test plan passes Entry Gate and would result in Forge writing minimal tests, triggering a coverage gap loop that could have been caught earlier.

**How to improve:** This is a judgment call on complexity tradeoff — a lightweight check (line count > N, or presence of a "## Test Cases" section) could be added to `check-prerequisites.py` as a soft warning rather than a hard fail.

---

## Strengths

**Loop convergence architecture is excellent.** The loop-back paths from Stage 3 and Stage 4 both route through Stage 2 (Development) with specific re-entry context. The loop cap with recovery instructions is thoughtful — it doesn't fail silently or loop forever.

**State persistence and auto-resume are well-designed.** The state file format, the auto-resume on re-invocation, and the `--start-stage` override are all production-quality CI features that most skills omit entirely. The `--abandon` flag is a good escape hatch.

**Dual-mode (headless/interactive) is cleanly separated.** Every failure path explicitly branches on headless vs. interactive. The headless output contract is formally specified and consistently applied across all stages.

**Subagent failure classification (transient/permanent/unknown) is sophisticated** and gives CI operators meaningful information to diagnose failures without manually inspecting logs.

**The read-avoidance guard in Stage 4 enforces the orchestrator role correctly.** Explicitly telling the orchestrating agent not to read design/test artifacts prevents the common failure mode of redundant context loading and honors the separation of concerns with the Gauntlet.

**The universal PR pre-check in Stage 2** (checking for an existing open PR before invoking Forge) is a production-hardened crash-resume guard that demonstrates mature thinking about long-running workflow resilience.

---

## Creative Suggestions

**Suggestion A — Add a "dry run" mode (`--dry-run`).**
A dry-run that runs Entry Gate + reports what agents would be invoked with what briefs (without actually invoking them) would be valuable for testing CI integration without burning agent credits. Low implementation cost; high value for new users onboarding the skill.

**Suggestion B — Emit stage timing metrics in headless mode.**
The headless output currently reports loop count and stage but not duration. Adding `stage_duration_seconds` to each `in_progress` emission and to the final success JSON would let CI dashboards surface "which stage is slowest" without log parsing. This costs nothing in the skill — just timestamp subtraction.

**Suggestion C — Gauntlet findings summary in completion JSON.**
The completion summary in Stage 5 records `"gauntlet_verdict": "pass"` but no detail about what the Gauntlet found (e.g., number of Low findings, number of loop iterations caused by Medium+ findings). Adding `"gauntlet_findings_summary": {"low": N, "loops_triggered": N}` would make the completion artifact more informative for sprint retrospectives.

**Suggestion D — Coverage trend tracking.**
Since coverage percentage is already stored per-issue, the skill could optionally append to a project-level `planning/coverage-history.json` on each completion. Over time this creates a coverage trend the team can review — without any additional agent cost, just a file write.

**Suggestion E — Named loop re-entry reason in the progress prefix.**
The progress prefix is currently `[Shift-Left | Stage {stage}/5 | Loop {loop_count}]`. On loop iterations > 1, including a brief reason (`[Shift-Left | Stage 2/5 | Loop 2 | coverage gap]`) would make monitoring long-running headless runs significantly more informative at a glance.
