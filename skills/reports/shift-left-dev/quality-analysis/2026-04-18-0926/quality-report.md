# BMad Method · Quality Analysis: shift-left-dev

**Analyzed:** 2026-04-18T09:26:00Z | **Path:** /Users/clay/Development/simpledev/skills/shift-left-dev
**Interactive report:** quality-report.html

---

## Assessment

**Grade: Good**

shift-left-dev is a professionally crafted TDD orchestration skill with strong structural integrity, deterministic state management, and well-specified headless contracts. The workflow's five-stage architecture enforces quality gates correctly and handles failure classification with sophistication that distinguishes it from typical workflow skills. The primary opportunity is reducing the ~1,020 tokens of implementation-level detail embedded in the orchestration prompts — not because anything is broken, but because the skill's excellent core logic would be cleaner and more maintainable if specification scaffolding were separated from behavioral guidance. Secondary opportunities exist to improve the loop-boundary experience for first-time users and close a handful of validation gaps that don't block execution but create observability blind spots.

---

## Opportunities

### Theme 1: Prompt Verbosity — Implementation Detail in Orchestration Context

**Root cause:** SKILL.md carries ~1,020 tokens of specification-level content (exact script invocation flags, full JSON schema examples, headless output contracts, and defensive meta-commentary) that the LLM doesn't need to hold in context during orchestration. This is the same finding across three scanners from different angles.

**Severity:** High

**Impact:** Reducing to ~2,600 tokens frees context, improves prompt clarity, and makes SKILL.md maintainable — changes to script signatures or output contracts won't require editing the orchestration prompt.

**Action:** Extract the Headless Output Contract (SKILL.md lines 149–178) to a separate `HEADLESS-SPEC.md` file and replace with a 3-line summary. Move the detailed `state.py` command signatures (lines 75–102) to a `SCRIPTS.md` reference or inline script comments. Collapse the defensive padding in Principles (lines 28–34) and the design refresh guard (lines 122–129) to imperative statements. Tighten each stage's "What Success Looks Like" to 1–2 lines. Condense the Stage 2 error handling scaffolding (lines 16–27) to a routing table.

**Constituent findings (8):**
- SKILL.md:149–178 — Headless Output Contract: 30 lines of JSON schema examples (prompt-craft, HIGH)
- SKILL.md:75–102 — State management commands over-specified with all flag variants (prompt-craft, HIGH)
- SKILL.md:28–34 + 122–129 — Defensive padding and meta-explanation (prompt-craft, HIGH)
- references/01-entry-gate.md:10–11 — "What Success Looks Like" contains atmospheric prose (prompt-craft, MEDIUM)
- references/02-development.md:16–27 — Error handling scaffolding verbose across all branch cases (prompt-craft, MEDIUM)
- SKILL.md:116–120 — Loop history JSON schema documented in orchestration prompt (prompt-craft, MEDIUM)
- references/03-coverage-gate.md:14–29 — Coverage detection section uses roundabout conditional phrasing (prompt-craft, LOW)
- references/03-coverage-gate.md:41 — Script output fields referenced without brief description (prompt-craft, LOW)

---

### Theme 2: Loop Boundary Opacity — Transitions Are Machine-Correct but Human-Opaque

**Root cause:** The skill routes correctly through coverage-gap and shadow-finding loops but provides no explanatory narrative at loop re-entry. A first-timer sees a terse stage header and a re-entry reason without understanding that looping is expected, what changed, or what Forge will do differently. The headless path compounds this with sparse mid-stream telemetry.

**Severity:** Medium

**Impact:** Adding context at loop boundaries transforms the experience from "something failed, repeating" to "Sentinel expanded the test plan, Forge will now implement the additions." Also unlocks better CI observability without polling the state file.

**Action:** Add a brief re-entry narrative block at Stage 2 loop-back entry: state the loop number, why re-entry was triggered, what Sentinel changed, and what Forge will do. Emit coverage percentage in Stage 3 headless substep JSON (`coverage_running` emission). Add `loop_history` to all multi-loop halt JSONs, not just loop-cap exits.

**Constituent findings (5):**
- references/02-development.md — No re-entry context line explaining loop intent to first-timers (enhancement-opportunities, HIGH)
- SKILL.md:149–178 — Headless coverage percentage not available mid-stream until final success JSON (enhancement-opportunities, HIGH)
- references/03-coverage-gate.md — Loop re-entry message lists facts but omits orchestration intent (enhancement-opportunities, MEDIUM)
- SKILL.md:131–146 — Loop history only emitted on loop-cap halt, not other multi-loop exits (enhancement-opportunities, MEDIUM)
- references/04-review.md — Shadow patch update path context is terse for first-time readers (enhancement-opportunities, MEDIUM)

---

### Theme 3: Validation Gaps — Entry Gate and State Initialization Leave Silent Failure Paths

**Root cause:** Three distinct validation shortcuts exist that don't break the happy path but produce confusing failures when encountered: the Entry Gate checks test plan existence but not content validity; state.py doesn't initialize `loop_history` to `[]` on first write; and coverage tool failures emit raw errors without structured diagnostics.

**Severity:** Medium

**Impact:** Closing these gaps converts silent mid-workflow failures into actionable early errors, and makes the convergence summary reliable even after manual state edits.

**Action:** Add content validation to Entry Gate for test plan (verify `## Test Cases` section exists with at least one case). Add `loop_history = []` initialization to state.py write subcommand. Enhance Stage 3 coverage execution failure to emit structured diagnostics (command run, exit code, first 500 chars of stderr).

**Constituent findings (4):**
- references/01-entry-gate.md — Test plan existence is checked but content validity is not (skill-cohesion, MEDIUM)
- scripts/state.py — `loop_history` not initialized to `[]` on first write; manual state edits break convergence summary (skill-cohesion, LOW)
- references/03-coverage-gate.md — Coverage tool failure emits raw errors rather than structured diagnostics (skill-cohesion, MEDIUM)
- references/04-review.md — Gauntlet `no_report` path doesn't distinguish crash from intentional non-report (skill-cohesion, LOW)

---

### Theme 4: Parallelization and Contract Consistency — Small Efficiency Debts

**Root cause:** Two structural patterns in Stage 5 and Stage 3–4 leave modest efficiency on the table: post-merge operations in Stage 5 are serialized when CI check and issue-close check are independent; and Sentinel's two return formats (coverage-gap vs. shadow-findings) diverge unnecessarily, adding cognitive load and a parsing edge case.

**Severity:** Medium

**Impact:** Stage 5 parallelization saves 10–15% latency per issue completion. Unifying Sentinel's return format reduces orchestrator complexity and eliminates a subtle source of parsing bugs.

**Action:** Restructure Stage 5 execution block to run CI check and issue-close check in a parallel batch after merge succeeds. Unify the two Sentinel return contracts to a single schema: `{status, test_plan_path, cases_added, pr_comment_posted, shadows_addressed}` with optional fields.

**Constituent findings (2):**
- references/05-merge-close.md:24–48 — CI check and issue-close check serialized; can run in parallel after merge (execution-efficiency, MEDIUM)
- references/03-coverage-gate.md + references/04-review.md — Sentinel return format differs between coverage-gap and shadow-findings invocations (execution-efficiency, MEDIUM)

---

### Theme 5: Missing Scripts — Three Deterministic Operations Still in LLM Context

**Root cause:** Three operations that pass the determinism test (identical input → identical output, no LLM judgment required) remain as inline LLM logic: diff-cover installation/execution/routing, post-merge PR state verification, and loop history table formatting.

**Severity:** Medium

**Impact:** Extracting these to scripts saves 300–500 tokens per issue on typical workflows, removes fragile inline routing logic, and makes the scripts reusable across other skills.

**Action:** Create `scripts/diff-cover-check.py` to handle installation verification, execution, and pass/fail routing for coverage scoping (high reuse potential). Create `scripts/pr-merge-verify.py` to wrap post-merge state verification. Both should output structured JSON. The loop history formatter is low-urgency and can be skipped unless multi-language output is required.

**Constituent findings (3):**
- references/03-coverage-gate.md:48–56 — Diff-cover install/run/route is deterministic but inline in the prompt (script-opportunities, MEDIUM)
- references/05-merge-close.md:25–34 — PR merge state verification is deterministic but inline (script-opportunities, MEDIUM)
- scripts/gauntlet-verify.py + scripts/stage2-pre-check.py — Missing unit tests for two production scripts (scripts-temp, MEDIUM)

---

## Strengths

### Clear Stage Routing and Progression
All five stage prompts have explicit, testable "Stage Complete When" conditions with deterministic routing logic. The stages table in SKILL.md provides a scannable summary that properly previews detail in the stage files.

### Atomic State Management
The `state.py` script uses temp-file rename for atomic writes, making the workflow crash-recoverable at any point. State is written at every stage transition and loop-back, and resume logic reads state before loading stage references.

### Principled Loop Architecture
The loop cap (3 iterations), loop history tracking, and convergence summary show sophisticated orchestration design. The distinction between transient and permanent failure classes enables intelligent retry decisions by callers.

### Full Headless Mode Support
The headless output contract, substep heartbeats for long-running stages, and structured JSON exits make the skill production-ready for CI integration. Each stage can be understood by both humans and orchestration tools.

### Disciplined Intelligence Placement (Scripts)
Six deterministic scripts offload language detection, file validation, coverage parsing, PR state verification, artifact location, and state management. The skill keeps interpretation, brief construction, and context-dependent decisions in prompts where they belong.

### Excellent Domain Framing
The Overview establishes that this is a process conductor, not a code-writing agent, and clearly states the loop invariant. External skill roles (Forge, Sentinel, Gauntlet) are explained with correct handoff/consumption patterns for each.

### Diff-Cover Legacy Debt Scoping
The diff-cover guard in Stage 3 avoids penalizing new code for pre-existing uncovered legacy code. This is a pragmatic and well-implemented escape from a common coverage gate problem.

### Self-Contained Stage Prompts
No stage prompt references "as described in SKILL.md" or assumes prior context. Each is independently readable with its own config header and progression conditions.

---

## Detailed Analysis

### Structure

All five stage files exist with correct numbered naming (`01-` through `05-`), no gaps, and no orphaned stages. Required SKILL.md sections are present in logical order: Identity, Communication Style, Principles, On Activation, Stages, Headless Output Contract, Subagent Failure Handling. Config integration is comprehensive — `communication_language`, `project-root`, `coverage_threshold`, `base_branch`, and `coverage_xml_path` are all referenced correctly. The one structural style issue is a single "Please" in Stage 3 interactive mode text (line 27) that should use direct imperative.

**Findings:**
- references/03-coverage-gate.md:27 — "Please provide the command" uses polite phrasing; change to "Provide the command" (workflow-integrity, LOW)

---

### Craft

The skill demonstrates mature prompt construction: explicit routing conditions, proper progressive disclosure, self-contained stage prompts, and clear domain framing. The primary craft opportunity is that SKILL.md is carrying ~1,020 tokens of specification scaffolding that should be in reference files or script documentation. The Overview is appropriate in length (9 lines). Progressive disclosure works — the stages table in SKILL.md correctly previews the detail that lives in each stage file.

**overview_quality:** appropriate
**progressive_disclosure:** good

**Findings covered by Theme 1 (see above).**

---

### Cohesion

The skill's stage flow is deterministic and auditable: each stage produces what the next stage consumes, with no dead-end paths and no redundant stages. Purpose alignment is strong — "Coverage gates are inviolate" and "contract→test→code order" stated as principles are enforced in execution. External skill integration (Forge, Sentinel, Gauntlet) follows correct handoff/consumption patterns with explicit JSON return contracts. The moderate gap is in validation depth: test plan content is not checked, coverage.xml path is not pre-validated, and test plan delta is not verified before Forge re-invocation.

**Dimensions:**
- Stage flow: STRONG — linear with intentional conditional loops, no dead ends, explicit loop tracking
- Purpose alignment: STRONG — stated principles are enforced end-to-end in stage routing
- Complexity appropriateness: STRONG — 5 stages match task complexity, each with distinct responsibility
- Gap & redundancy: MODERATE — validation gaps in test plan content and coverage.xml path; no redundancies
- Dependency graph: STRONG — all dependencies are acyclic, bottlenecks are by design
- External integration: STRONG — Forge, Sentinel, Gauntlet handoffs follow correct consume/produce patterns

**Findings not covered by themes:**
- references/03-coverage-gate.md — coverage.xml path not verified for existence/writability before tool runs (skill-cohesion, LOW)
- references/02-development.md — test plan delta not verified before Forge re-invocation on loop-back (skill-cohesion, LOW)
- references/01-entry-gate.md — agent discovery warnings are advisory-only; recommend adding user-facing recommendation to verify agents before Stage 2 (skill-cohesion, LOW)

---

### Efficiency

The workflow demonstrates mature architectural discipline: parallel startup config reads, read-avoidance guards before subagent delegation, atomic state writes with delta merges, and fail-fast Stage 1 validation. Stage 5 is the main opportunity — post-merge operations are serialized when two of them are independent. Sentinel's divergent return formats are the other medium-severity item.

**Findings covered by Theme 4 (see above).**

---

### Experience

**First-timer:** Strong prerequisites checking and a clear final completion narrative bracket a confusing middle — the loop boundary is opaque, long Stage 2 waits have no visibility, and re-entry context is missing. The skill reads like it was designed by someone who knows the workflow intimately and forgot that first-timers don't.

**Expert:** The `--start-stage` flag and atomic state file enable power-user workflows. The skill lacks escape hatches: no `--override-coverage` for edge cases with untestable code, no re-entrant `--refresh-design`, no way to skip Gauntlet when an expert has reviewed.

**Confused user:** Prerequisites script catches most errors early with actionable messages. Non-git-repo halt could add a `cd $(git rev-parse --show-toplevel)` suggestion.

**Edge case:** PR branch naming assumption (`feature/issue-{n}-*`) can cause duplicate PRs for non-standard branches. Diff-cover XML staleness is a silent false-pass risk. Sentinel's strict JSON-only return has no fallback if the response wraps JSON in markdown.

**Hostile environment:** `gh` CLI timeout errors are reported as auth failures, not network failures. Diff-cover guidance is in the reference doc but not code-enforced, creating a silent fail path on legacy codebases.

**Automator (CI):** Headless mode is well-specified but has gaps: no mid-stream coverage telemetry, sparse heartbeats during long Forge waits, inconsistent convergence summary presence, and no structured artifact inventory in success output.

**Autonomous potential:** easily-adaptable — the skill has full headless mode with JSON contracts; the gaps (heartbeat configurability, mid-stream telemetry, artifact inventory) are additions rather than fundamental redesigns.

**Findings not covered by themes:**
- references/01-entry-gate.md — non-git-repo error lacks `cd $(git rev-parse --show-toplevel)` suggestion (enhancement-opportunities, LOW)
- references/02-development.md — no `--override-coverage` escape hatch for expert workflows with untestable code (enhancement-opportunities, MEDIUM)
- scripts/stage2-pre-check.py — branch glob assumes `feature/issue-{n}-*`; non-standard branches trigger duplicate PR creation (enhancement-opportunities, MEDIUM)
- references/03-coverage-gate.md — diff-cover staleness not detected; stale XML produces false-pass verdict (enhancement-opportunities, MEDIUM)
- SKILL.md — `--refresh-design` is one-shot per issue; subsequent loops cannot re-invoke Architect without deleting state file (enhancement-opportunities, MEDIUM)
- references/05-merge-close.md — post-merge CI failure is a soft notice; no `--halt-on-ci-failure` for headless orchestration (enhancement-opportunities, LOW)

---

### Scripts

The skill has six well-placed scripts covering all high-determinism operations. All are correctly scoped and pass the determinism test. Two scripts (gauntlet-verify.py and stage2-pre-check.py) lack unit tests. Three additional script opportunities exist for diff-cover execution, PR merge state verification, and loop history formatting — all of which are currently handled inline by the LLM. Estimated sprint-level savings from implementing the two medium-severity scripts: 2,400–4,000 tokens across 8 typical issues.

**token_savings:** 300–500 tokens per issue; ~2,400–4,000 tokens per typical sprint (8 issues)

**Findings covered by Theme 5 (see above).**

---

## Recommendations

| Rank | Action | Resolves | Effort |
|------|--------|----------|--------|
| 1 | Extract headless output contract and state.py command signatures from SKILL.md; collapse defensive padding in Principles and design refresh guard; tighten "What Success Looks Like" sections across all stage prompts | 8 findings, ~1,020 tokens | medium |
| 2 | Add re-entry context narrative to Stage 2 loop-back; emit coverage_pct in Stage 3 headless substep JSON; include loop_history in all multi-loop halt JSONs | 5 findings | low |
| 3 | Add test plan content validation to Entry Gate; initialize loop_history to [] in state.py; add structured diagnostics to Stage 3 coverage failure path | 4 findings | low |
| 4 | Parallelize Stage 5 post-merge operations; unify Sentinel return contracts across coverage-gap and shadow-findings invocations | 2 findings | low |
| 5 | Create scripts/diff-cover-check.py and scripts/pr-merge-verify.py; add unit tests for gauntlet-verify.py and stage2-pre-check.py | 3 findings | medium |
| 6 | Broaden stage2-pre-check.py branch glob to cover common prefixes (fix/, bugfix/, refactor/); add --halt-on-ci-failure flag for headless orchestration | 2 findings | low |
