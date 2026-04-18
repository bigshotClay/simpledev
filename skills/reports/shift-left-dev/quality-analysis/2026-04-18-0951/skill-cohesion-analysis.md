# Skill Cohesion Analysis: shift-left-dev

**Scan date:** 2026-04-18
**Skill:** shift-left-dev
**Scanner:** SkillCohesionBot

---

## Assessment

`shift-left-dev` is a tightly-designed process conductor for a TDD development loop that holds together well as a unified whole. The five stages map cleanly onto the lifecycle of a GitHub issue — pre-flight → implement → gate → review → merge — and every stage has a clear, non-overlapping purpose with explicit routing logic at its boundary. The skill's identity, principles, and stage behavior are largely consistent; a few small misalignments and one structural tension around the coverage-gap loop path deserve attention, but nothing breaks the workflow.

---

## Cohesion Dimensions

| Dimension | Score | Notes |
|---|---|---|
| Stage Flow Coherence | **Strong** | Stages build on each other in strict sequence. Each stage loads the next reference file at completion, producing a reliable handoff chain. |
| Purpose Alignment | **Strong** | The skill claims to be a "process conductor that never writes code or tests directly" — and no stage violates that. The read-avoidance guard in Stage 4 actively enforces the principle. One tension exists (see findings). |
| Complexity Appropriateness | **Strong** | Five stages for a full TDD loop from issue to merged PR is exactly the right level. The optional `--start-stage` resume and loop-back architecture is justified by the failure modes this skill must handle. |
| Gap & Redundancy Detection | **Moderate** | Coverage detection and headless fallback logic is scattered across SKILL.md and 03-coverage-gate.md in ways that could cause contradictions. One important post-loop gap exists in the completion summary (see findings). |
| Dependency Graph Logic | **Strong** | `after`/`before` ordering is implicit (via stage loading) but correct throughout. The parallel execution in Stage 5 (post-merge CI check + issue-closed check) is correctly identified as parallelizable. No circular dependencies. |
| External Skill Integration | **Strong** | Forge, Sentinel, and the Gauntlet are each invoked at exactly the right moments with clear briefs. Return formats are specified, output is consumed, and failure handling is defined for each agent. |

---

## Key Findings

### 1. Coverage-Gap Loop Re-Entry Omits Stage 3's Own Pre-Check — Medium

**Affected area:** Stage 3 → Stage 2 loop-back path

**What's wrong:** When Stage 3 routes back to Stage 2 after a coverage gap, Stage 2 runs a `stage2-pre-check.py` to detect an existing open PR. That check correctly handles the "PR already exists" case with a re-entry path briefing. However, the Stage 3 instructions tell the skill to "proceed to Stage 2" immediately after Sentinel returns — without indicating that the existing PR number (`{pr}`) and loop state should be explicitly passed forward in the brief to Forge. Forge is told to use `resume-from-update` on a loop re-entry, but this instruction lives in Stage 2 and is only triggered when `{loop_count}` is elevated. The dependency on state-file restoration for `{loop_count}` when "not in context" is mentioned as a safety net — but a freshly-loaded agent that starts from Stage 2 with a pre-check showing `pr_found: true` may silently restore context from file rather than having it explicitly in scope, making the re-entry banner condition fragile.

**How to improve:** In Stage 3's gap-routing instructions, add an explicit line: "Carry `{pr}`, `{loop_count}`, and `{last_re_entry_reason}` into the Stage 2 brief; do not rely solely on state-file restoration to reconstruct these." This is consistent with Principle 2 ("State file is the source of truth — always write state before any halt or loop-back") but Stage 3 doesn't explicitly write state before the loop-back. A state-write step should be added to the Stage 3 gap branch before re-entering Stage 2.

---

### 2. Headless Coverage-Command Fallback Split Across Two Files — Medium

**Affected area:** SKILL.md (On Activation / Arguments) and `references/03-coverage-gate.md`

**What's wrong:** The `COVERAGE_CMD` environment variable fallback is mentioned in two places with slightly different framing. SKILL.md describes it as an environment variable fallback for `--coverage-command` that is "checked only when the corresponding CLI flag is absent," implying it should be resolved at activation. Stage 3 (`03-coverage-gate.md`) independently re-checks `COVERAGE_CMD` as a fallback when `check-coverage.py` returns exit code 1 in headless mode. This creates ambiguity: does `COVERAGE_CMD` get resolved once at startup (as the Arguments section implies) and stored as `{coverage_command}`, or is it lazily evaluated in Stage 3? If SKILL.md's activation logic correctly sets `{coverage_command}` from `COVERAGE_CMD` at startup, Stage 3's re-check is harmless but misleading. If the activation logic does not set it (e.g., because the agent skips optional env var resolution), Stage 3's re-check is the only safety net — and interactive mode has no equivalent guard, meaning the fallback only works in headless mode.

**How to improve:** Move `COVERAGE_CMD` resolution entirely to On Activation: "If `--coverage-command` is absent and `COVERAGE_CMD` is set, treat it as `{coverage_command}`." Then remove the duplicate `COVERAGE_CMD` re-check from Stage 3, replacing it with a note that refers back to the activation resolution.

---

### 3. Completion Summary Headless Exit Schema Diverges from HEADLESS-SPEC — Low

**Affected area:** `references/05-merge-close.md` vs `references/HEADLESS-SPEC.md`

**What's wrong:** The merge-close stage writes a completion summary JSON to `{project-root}/planning/reviews/issue-{n}-completion.json` and instructs the agent to "emit only the completion summary JSON to stdout" in headless mode. But HEADLESS-SPEC.md defines a `success` terminal exit that includes an `artifacts` block with paths to the design, test plan, and review report — none of which appear in the Stage 5 completion JSON template. An agent following Stage 5 literally will emit a JSON that doesn't match the headless spec. This is a downstream integration risk: callers parsing the headless output per HEADLESS-SPEC will not find the `artifacts` field.

**How to improve:** Either update Stage 5's completion JSON template to include the `artifacts` block from HEADLESS-SPEC, or add a note in Stage 5 clarifying that the stdout emission must use the full HEADLESS-SPEC schema rather than the file-written template.

---

### 4. `--refresh-design` Tracking Is One-Way — Low

**Affected area:** SKILL.md loop logic / `--refresh-design` flag description

**What's wrong:** The skill notes that `--refresh-design` "runs once per issue (tracked in the state file) — subsequent loops will not re-invoke the Architect unless this flag is explicitly set again." This is sensible. However, if the Architect fails mid-run and `{refresh_design_done}` is written as `true` before confirming the design artifact was produced, a user who resumes with `--start-stage 2` will silently skip the design refresh even though it didn't complete successfully. The Subagent Failure Handling policy says to write state first, then halt — which would set `{refresh_design_done}` = false (since the write only happens on success per the instructions). But the instructions say "invoke agent-architect ... then run `python3 scripts/state.py write ... --refresh-design-done`" — the state write only fires after successful invocation, not after failure. This is fine but should be explicitly noted: "If the Architect fails, `{refresh_design_done}` remains false and the refresh will be attempted again on the next Stage 2 entry when `--refresh-design` is set."

**How to improve:** Add a parenthetical to the design refresh block: "If agent-architect fails, do not write `--refresh-design-done`; the refresh will retry on the next loop."

---

### 5. No Explicit Guard Against Merging With a Failing Gauntlet on Resume — Low

**Affected area:** `references/05-merge-close.md` and `--start-stage` resume path

**What's wrong:** A user can invoke the skill with `--start-stage 5 --issue {n}` directly. Stage 5 includes a "Context Guard" that restores state from the state file if key variables aren't in context — but it does not verify that the last recorded Gauntlet verdict was `pass` before merging. The loop invariant ("No PR ships until the Gauntlet finds nothing above Low severity") is only enforced by the routing logic in Stage 4 — it is not re-asserted in Stage 5. An operator who manually jumps to Stage 5 bypasses the quality gate entirely.

**How to improve:** Add a guard at the top of Stage 5's Execution section: "Verify that `{gauntlet_verdict}` is `pass` (from state file or context). If it is absent or any other value, halt and require re-entering from Stage 4." This closes the bypass path.

---

## Strengths

**Principled loop invariant design.** The four principles in SKILL.md are not just philosophical — they're directly enforced by stage mechanics. The state-file-first principle prevents lost progress, the failure classification principle prevents caller ambiguity, and the loop cap principle prevents infinite loops without silently lowering the quality bar. These are thoughtfully operationalized.

**Read-avoidance guard in Stage 4.** The explicit instruction "Do not read the design doc, test plan, or PR diff yourself before delegating — the Gauntlet loads those artifacts directly" is an excellent design choice. It prevents the orchestrator from wasting tokens on work that belongs to the subagent and avoids double-loading large files. This should be a model for the other delegation stages.

**Structured headless output with convergence context.** The `convergence_summary` field included in all `halted` and `failed` exits when `{loop_count}` > 1 is a genuinely useful observability feature. Callers can see how many loops occurred and why without needing to read the state file directly.

**Diff-cover scoping for legacy codebases.** The coverage-gate's fallback to diff-cover scoping when overall coverage falls short of the threshold — but changed-line coverage passes — is a pragmatic design that prevents the skill from being unusable on projects with existing technical debt. This is non-obvious and well-executed.

**Stage-file lazy loading.** Each stage loads the next reference file only at completion rather than pre-loading everything. This keeps the agent's context window lean and prevents confusion from having all stage instructions visible simultaneously.

**Sentinel's constrained return format.** Both Stage 3 and Stage 4 instruct Sentinel to "return ONLY the following JSON and nothing else — no prose, no explanation." This is good defensive design: it prevents the orchestrator from having to parse free-form text and makes the routing logic deterministic.

---

## Creative Suggestions

**Suggestion: Add a "dry-run" flag.** A `--dry-run` flag that runs Stage 1 and reports what would happen — which agents would be invoked, estimated loop complexity based on existing test plan size and design complexity — could help users understand the likely scope before committing. It's a common pattern in infrastructure tools and would make this skill more approachable for first use on a new project.

**Suggestion: Loop history as a progress artifact.** Currently `{loop_history}` is included in the convergence summary only on failure/halt exits. Consider also writing it to a human-readable file at Stage 5 completion — something like `{project-root}/planning/reviews/issue-{n}-loop-history.md`. This gives developers a retrospective view of how many iterations it took to converge and why, which is valuable for identifying which issues are consistently expensive and improving the upstream design/test-planning steps.

**Suggestion: Sentinel debrief at Stage 4 re-entry.** When the loop restarts due to shadow findings (Stage 4 → Stage 2), the re-entry banner tells Forge what changed in the test plan. But there's no feedback mechanism for the Gauntlet: on the next loop it reads the same PR diff and may re-surface the same findings if Forge's implementation didn't fully address the shadow patch. A brief "Gauntlet context note" summarizing which specific shadows were addressed (passed from `shadows_addressed` count + shadow file path) would help the Gauntlet focus its second-pass review.

**Suggestion: Optional Slack/webhook notification on loop cap.** The loop cap is the most disruptive exit state — it means human intervention is required. A configurable notification hook (webhook URL in `_bmad/config.yaml`) that fires on `loop_cap` would reduce the time between the cap being hit and a developer noticing, especially in headless/CI contexts where the stdout JSON may not be monitored in real time.
