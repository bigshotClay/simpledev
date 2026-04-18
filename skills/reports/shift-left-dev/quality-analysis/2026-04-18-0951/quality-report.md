# BMad Method · Quality Analysis: shift-left-dev

**Analyzed:** 2026-04-18T14:51:00Z | **Path:** /Users/clay/Development/simpledev/skills/shift-left-dev
**Interactive report:** quality-report.html

## Assessment

**Good** — `shift-left-dev` is a well-engineered orchestration skill with a complete five-stage TDD loop, thorough script extraction, and an impressive headless mode. Its primary opportunity is a single systemic gap: the Context Guard pattern that protects Stage 5 from context compaction is absent from Stages 2–4, and the subagent failure-handling policy is referenced by pointer rather than inlined in three stage files — both of which become correctness issues in the multi-loop runs this skill is designed to handle. Closing that gap and completing the headless spec's exit_reason taxonomy represents the full quality delta between Good and Excellent.

## Opportunities

### 1. Context Compaction Undefended in Stages 2–4 (high — 6 observations)

Stage 5 has an explicit Context Guard that restores `{pr}`, `{loop_count}`, `{base_branch}`, and `{coverage_pct}` from the state file when those variables are missing from context. Stages 2, 3, and 4 — which run in a multi-loop pattern and are statistically more exposed to compaction — have no such guard. If compaction drops `{loop_count}` during Stage 3 on loop 2 or 3, the loop cap silently resets and the skill can run indefinitely. If `{pr}` drops during Stage 4, Sentinel is briefed without a PR reference. The builder clearly understands this risk (Stage 5's guard exists), making this a consistent application gap rather than a design blind spot.

**Fix:** Add a single-conditional context guard preamble to Stages 2, 3, and 4, matching Stage 5's pattern: "If `{loop_count}` or `{pr}` are not in context, restore from state file before proceeding." Also add an explicit state-write step to Stage 3's coverage-gap branch before looping back to Stage 2 — the gap branch currently routes to Stage 2 without writing state first.

**Observations:**

- Stage 5 Context Guard demonstrates the builder knows this is a risk but the guard is absent from Stages 2–4 — enhancement-opportunities-analysis.md (Finding 1)
- Coverage-gap loop re-entry from Stage 3 does not explicitly write state before routing to Stage 2 — skill-cohesion-analysis.md (Finding 1)
- `{loop_count}` drop during Stage 3 loop 2+ would silently reset the loop cap — enhancement-opportunities-analysis.md (Top Insight 1)
- Stages 2, 3, 4 carry `{pr}` and `{loop_count}` implicitly without state-file fallback — enhancement-opportunities-analysis.md (Finding 1)
- Stage 3 gap-routing instructions don't carry `{pr}`, `{loop_count}`, `{last_re_entry_reason}` explicitly into the Stage 2 brief — skill-cohesion-analysis.md (Finding 1)
- Stage 5 context guard adds a conditional read that confirms the pattern is correct and lightweight — execution-efficiency-analysis.md (Finding 3)

---

### 2. Subagent Failure Policy Referenced by Pointer in Three Stage Files (medium — 4 observations)

Stages 2, 3, and 4 instruct the agent to "halt per the Subagent Failure Handling policy in SKILL.md" when subagents fail. This is a pointer to a document that may not be in active context during loop 2 or 3. The identical risk that motivated Stage 5's Context Guard applies here: context compaction during a long multi-loop run will drop SKILL.md, leaving the agent with a failure condition and no instruction for how to handle it. Stage 5 is immune — it includes inline failure handling. The prompt-craft scanner notes this is "not a hypothetical — it is a likely operational scenario."

**Fix:** In each stage file that defers to "the policy in SKILL.md," add a one-sentence inline summary of the essential action. Example: "Treat as transient subagent failure: write state file, then halt (Headless: emit `{"status":"failed","exit_reason":"subagent_failure",...}`; Interactive: report agent, stage, and recovery steps)." The full policy need not be duplicated — just enough to execute correctly without SKILL.md in context.

**Observations:**

- `references/02-development.md` line 26: delegates to "Subagent Failure Handling policy in SKILL.md" — prompt-craft-analysis.md
- `references/03-coverage-gate.md` line 63: delegates to "halt per Subagent Failure Handling policy" — prompt-craft-analysis.md
- `references/04-review.md` lines 38–40: back-references SKILL.md for both `no_report` failure paths — prompt-craft-analysis.md
- HEADLESS-SPEC.md may not be loaded for stages 2–4 in headless mode, compounding the missing-policy risk — workflow-integrity-analysis.md

---

### 3. Headless Contract Has Gaps That Will Break Automated Consumers (medium — 5 observations)

The headless spec is impressively complete, but three specific gaps are exactly what CI pipelines will hit first: `corrupt_state_file` is emitted as an `exit_reason` but is not listed in the spec's `failed` enum; `pr_url` is absent from the success output (forcing callers to reconstruct the URL); and `elapsed_seconds` in substep heartbeats has no defined anchor point. An automator doing strict enum parsing will receive an undocumented value and fail loudly. The `--abandon` flag emits no JSON in headless mode, creating a silent exit that breaks caller expectations.

**Fix:** Add `corrupt_state_file` and `coverage_command_failed` to the `failed` exit_reason enum in HEADLESS-SPEC.md. Add `pr_url` to the success JSON output (populate from `gh pr view {pr} --json url --jq '.url'` already available in Stage 5). Add one line defining the `elapsed_seconds` anchor: "All `elapsed_seconds` values are seconds since skill activation." Document `--abandon` headless behavior — either emit `{"status":"aborted","exit_reason":"abandon_requested","issue":"{n}"}` or mark it interactive-only.

**Observations:**

- `corrupt_state_file` emitted as `exit_reason` on `failed` status but absent from HEADLESS-SPEC.md enum — enhancement-opportunities-analysis.md (Finding 3)
- Success JSON includes `"pr"` but not `"pr_url"`, requiring callers to reconstruct the URL — enhancement-opportunities-analysis.md (Finding 4)
- `elapsed_seconds` in heartbeats has no defined anchor (stage start? skill activation?) — enhancement-opportunities-analysis.md (Finding 8)
- `--abandon` flag produces no JSON in headless mode — enhancement-opportunities-analysis.md (Finding 3)
- Stage 5 headless emission does not include HEADLESS-SPEC's `artifacts` block — skill-cohesion-analysis.md (Finding 3)

---

### 4. Script Infrastructure Has Two Gaps (medium — 3 observations)

Nine scripts cover the workflow's deterministic operations with exceptional thoroughness. Two gaps remain: `diff-cover-check.py` uses `requirements.txt`-style dependency management instead of PEP 723 inline deps (the standard for this skill suite), and two scripts (`diff-cover-check.py`, `pr-merge-verify.py`) have no test coverage. The LLM scanning notes an additional content-validation gap: `check-prerequisites.py` confirms the test plan file exists but delegates the structural content check ("does it contain a `## Test Cases` section with entries?") to the LLM, costing ~150–200 tokens and leaving a logical gap in the script's coverage.

**Fix:** Replace `requirements.txt`/`pip install` in `diff-cover-check.py` with a PEP 723 inline dependency block. Add `scripts/tests/test-diff-cover-check.py` and `scripts/tests/test-pr-merge-verify.py`. Extend `check-prerequisites.py` with a `--check-plan-content` flag that validates `## Test Cases` section presence and non-empty content.

**Observations:**

- `scripts/diff-cover-check.py` line 1: references requirements.txt or pip install — use PEP 723 inline deps — scripts-temp.json (high)
- `scripts/diff-cover-check.py`: no unit test found — scripts-temp.json (medium)
- `scripts/pr-merge-verify.py`: no unit test found — scripts-temp.json (medium)

---

### 5. Minor Wording Gaps Affecting Execution Clarity (low — 6 observations)

Several small wording issues that won't break the skill but could cause subtle misbehavior under a less instruction-following model: parallel operations in Stage 5 and On Activation are annotated as parallelizable but not mandated as explicit parallel tool-call batches; Stage 4's Gauntlet invocation lacks the return-contract clarity present for Sentinel (no "proceed to Route the Verdict" bridge instruction); `{coverage_threshold}` is referenced in Principles before it is resolved in On Activation; `COVERAGE_CMD` resolution is duplicated across SKILL.md and Stage 3 with subtly different framing; and a `--help` reference in SKILL.md is suggestive rather than mandatory.

**Fix:** Harden parallel annotations to explicit "issue in a single message with N parallel tool calls" directives. Add one bridge sentence to Stage 4 Gauntlet block: "After the Gauntlet completes (or times out), proceed directly to **Route the Verdict**." Consolidate `COVERAGE_CMD` resolution entirely to On Activation, removing the Stage 3 re-check. Replace `{coverage_threshold}` in Principle 1 with the default value and a parenthetical. Clarify the SKILL.md `--help` reference as either mandatory or enumerate key flags inline.

**Observations:**

- Stage 5 post-merge parallel ops are annotated but not mandated as explicit parallel batch — execution-efficiency-analysis.md (Finding 1)
- On Activation config reads: "if present" qualifier could trigger sequential check-then-read — execution-efficiency-analysis.md (Finding 2)
- `04-review.md` Gauntlet invocation lacks return contract / routing bridge — prompt-craft-analysis.md (MEDIUM finding)
- `SKILL.md` line 30: `{coverage_threshold}` forward reference before On Activation resolves it — workflow-integrity-analysis.md (LOW)
- `COVERAGE_CMD` fallback split across SKILL.md and `03-coverage-gate.md` with different framing — skill-cohesion-analysis.md (Finding 2)
- `SKILL.md` line 97: `--help` reference is suggestive, not mandatory — prompt-craft-analysis.md (LOW)

---

## Strengths

**Principled loop invariant design.** The four Principles are operationalized by stage mechanics: the state-file-first principle prevents lost progress, the failure classification taxonomy (`transient|permanent|unknown`) gives callers actionable retry information, and the loop cap principle prevents silent quality degradation by surfacing findings rather than relaxing thresholds. Each principle includes a rationale clause that prevents the agent from "optimizing" away non-obvious constraints.

**Exceptional script extraction.** Nine Python scripts cover nearly every deterministic operation — state management, PR lookup, language detection, coverage parsing, diff-cover orchestration, Gauntlet artifact verification, issue-close detection. The existing scripts have eliminated an estimated 2,000–5,000+ tokens per invocation of LLM deterministic work. This is the most thorough script extraction expected at this workflow complexity level.

**Script-mediated routing with explicit return contracts.** All routing decisions flow through deterministic Python scripts returning structured JSON. Sentinel's return contract is specified in exact JSON format in both Stage 3 and Stage 4, with the instruction "return ONLY the following JSON and nothing else." This prevents the orchestrator from parsing free-form subagent output.

**Read-avoidance guard in Stage 4.** The explicit instruction "Do not read the design doc, test plan, or PR diff yourself before delegating — the Gauntlet loads those artifacts directly" is the highest-impact efficiency pattern in the skill. It prevents double-loading large files and keeps the orchestrator context lean. This should be the template for any future delegation stages.

**Stage 5 Context Guard demonstrates correct resilience design.** The pattern for restoring state from file when context variables are missing is correctly implemented in Stage 5 and shows the design team understands the compaction risk. It is the template that should be applied to Stages 2–4.

**Consistent stage file structure throughout.** All five stage files follow the same pattern: YAML frontmatter → config header → "What Success Looks Like" → procedures → "Stage Complete When" checklist → Routing note. An agent can orient quickly in any stage file regardless of whether SKILL.md is in context.

**Diff-cover scoping for legacy codebases.** The fallback to changed-line coverage when overall coverage falls short is a non-obvious, pragmatic design that prevents the skill from being unusable on projects with existing technical debt. This is well-executed and worth preserving.

**Headless mode is architecturally complete.** The skill has a formal JSON output contract, a dedicated spec file, failure classification, environment variable fallbacks, and structured failure exits. The three remaining headless gaps (exit_reason enum, pr_url, elapsed_seconds anchor) are specification polish, not architectural work.

**Path standards clean.** Zero path-standards findings across all seven skill files. Naming convention is correct: `name: shift-left-dev` matches folder name, uses kebab-case, follows two-part description format.

---

## Detailed Analysis

### Structure & Integrity

The workflow is structurally sound and complete. All five stage files exist, are properly referenced with the `references/` prefix, carry config headers, and define explicit progression conditions. The prepass confirms zero missing stages, zero orphaned stages, zero path-standards violations, and zero dependency graph issues. One convention deviation: stage files live in `references/` rather than at the skill root — internally consistent with no runtime failure risk, but a departure from the project convention that stage prompts belong at the skill root. `HEADLESS-SPEC.md` is correctly referenced on demand but should be loaded earlier in headless mode (see Opportunity 2). Two low-severity forward references (`{coverage_threshold}` and `{user_name}`) are cosmetically inconsistent but carry no runtime impact given inline fallbacks.

### Craft & Writing Quality

This is a well-crafted orchestration skill. SKILL.md at 149 lines (~2,956 tokens) is appropriately sized for a 5-stage multi-subagent workflow — disciplined progressive disclosure with all stage logic deferred to `references/`. All five stage prompts carry config headers and explicit completion checklists with boolean, testable conditions tied to script outputs. The main craft gap is the self-containment issue in Stages 2–4: three stage files delegate their failure-handling procedure by pointer to SKILL.md, which may not be in active context during multi-loop execution. Stage 5's inline context guard and failure handling is the correct model. Identity and Communication Style sections (8 lines combined) are load-bearing role definition, not padding — preserve them.

**Overview quality:** appropriate — 9 lines establish mission, subagent roles, loop invariant, and upstream/downstream relationships. Load-bearing for an orchestration skill.

**Progressive disclosure:** good — SKILL.md stays well within guidelines; all detail deferred to references.

### Cohesion & Design

The five stages map cleanly onto the GitHub Issue lifecycle with non-overlapping purposes and explicit routing at every boundary. The read-avoidance guard in Stage 4, the Sentinel return contract, and the loop history accumulation are all coherent designs that reinforce the skill's identity as a conductor that never writes code. Two moderate cohesion issues: (1) the coverage-gap loop re-entry from Stage 3 doesn't write state before routing, creating a potential gap between what the state file records and what's in context; (2) `COVERAGE_CMD` resolution is duplicated across SKILL.md and Stage 3 with subtly different framing — this should be consolidated to On Activation. One low issue: Stage 5's headless completion JSON doesn't include the `artifacts` block from HEADLESS-SPEC, diverging from the spec contract.

| Dimension | Score | Notes |
|---|---|---|
| Stage Flow Coherence | Strong | Five stages build strictly on each other with explicit handoff routing |
| Purpose Alignment | Strong | Conductor never writes code; read-avoidance guard enforces this |
| Complexity Appropriateness | Strong | Five stages for a full TDD loop with loop mechanics is exactly right |
| Gap & Redundancy Detection | Moderate | Coverage fallback logic and headless spec have scattered duplications |
| Dependency Graph Logic | Strong | Pre-pass confirms zero issues; parallel Stage 5 ops correctly identified |
| External Skill Integration | Strong | Forge, Sentinel, Gauntlet each invoked at correct moments with clear briefs |

### Execution Efficiency

The orchestrator pattern is correctly implemented. All analysis work is delegated to subagents or scripts. The read-avoidance guard in Stage 4 is the single highest-impact optimization pattern. The pre-pass dependency graph scan found zero issues — the stage sequencing correctly reflects true data dependencies with no artificial bottlenecks. Two low-to-medium wording issues: (1) the Stage 5 parallel post-merge checks are annotated but not mandated as explicit parallel tool-call batches; (2) the On Activation "if present" qualifier on `config.user.yaml` could trigger a sequential check-then-read pattern rather than a parallel attempt. Both are robustness improvements, not correctness fixes.

### User Experience

The skill is headless-ready — the heavy architectural work is done. The main experience gaps fall into three categories: (1) context guards missing from Stages 2–4 (correctness risk in multi-loop scenarios); (2) headless spec gaps that break automated consumers (exit_reason enum, pr_url, elapsed_seconds); (3) first-timer and expert polish missing (no `--help` output, loop cap recovery message directs to Stage 2 when Stage 3 is often the right entry point, no progress indicator during subagent invocations).

| Archetype | Key Friction | Bright Spot |
|---|---|---|
| First-Timer | No `--help`; cold validation output with no map of what's happening | Entry gate failure messages are specific and actionable |
| Expert | No `--status` subcommand; loop cap halt only shows Stage 2 recovery | `--start-stage`, env var fallbacks, headless mode are power-user friendly |
| Automator | `corrupt_state_file` exit_reason undocumented; no `pr_url`; no timeout flag | `failure_class` taxonomy is exactly what retry orchestrators need |
| Edge-Case | No artifact freshness check on design/test plan age | Diff-cover fallback for legacy codebases is a well-executed edge case |
| Hostile Environment | No retry/timeout on `gh run list` post-merge; context guards absent from Stages 2–4 | State written before every halt enables clean crash recovery |

**Autonomous potential:** headless-ready. Core flow requires no interactivity. Remaining gaps are spec polish.

### Script Opportunities

The skill already has the most thorough script extraction at this workflow complexity level. Existing nine scripts have eliminated the heavy-tax deterministic operations. Three residual opportunities: (1) extending `check-prerequisites.py` to validate test plan content (not just existence) — ~150–200 tokens/invocation; (2) wrapping the post-merge `gh run list` + `jq` command in a dedicated script — ~60–80 tokens; (3) extracting the Stage 5 completion JSON assembly into a `write-completion-summary.py` script — ~80–120 tokens. Estimated total savings: **290–400 tokens per full workflow run**, representing incremental refinement rather than structural remediation.

---

## Recommendations

1. **Add context guards to Stages 2, 3, and 4** (resolves 6 observations) — Add the Stage 5 Context Guard pattern as a one-conditional preamble to each stage. Add a state-write step to Stage 3's coverage-gap branch before looping back. This is the correctness fix most likely to manifest as real bugs in production multi-loop runs.

2. **Inline subagent failure handling in Stages 2, 3, and 4** (resolves 4 observations) — Replace "halt per the policy in SKILL.md" with a one-sentence inline summary sufficient to execute correctly without SKILL.md in context. This closes the compaction-driven correctness gap in failure paths.

3. **Complete the headless spec** (resolves 5 observations) — Add `corrupt_state_file` and `coverage_command_failed` to the exit_reason enum; add `pr_url` to success output; define the `elapsed_seconds` anchor; document `--abandon` headless behavior; align Stage 5 completion JSON with the `artifacts` block from HEADLESS-SPEC.

4. **Fix script infrastructure gaps** (resolves 3 observations) — Replace pip/requirements.txt in `diff-cover-check.py` with PEP 723 inline deps. Add tests for `diff-cover-check.py` and `pr-merge-verify.py`. Extend `check-prerequisites.py` with test plan content validation.

5. **Harden minor wording and structure issues** (resolves 6 observations) — Strengthen parallel annotations to explicit batch directives; add Gauntlet routing bridge in Stage 4; consolidate `COVERAGE_CMD` to On Activation; clarify `{coverage_threshold}` forward reference in Principles.
