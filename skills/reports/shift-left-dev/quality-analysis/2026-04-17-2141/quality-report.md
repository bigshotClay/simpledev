# BMad Method · Quality Analysis: shift-left-dev

**Analyzed:** 2026-04-17T21:41:00Z | **Path:** skills/shift-left-dev
**Interactive report:** quality-report.html

## Assessment

**Good** — shift-left-dev is a lean, well-architected TDD orchestration skill with a clean loop invariant, explicit routing logic, and correct intelligence placement. The skill's primary weaknesses are structural: stage files live in a `references/` subdirectory rather than the skill root (breaking tooling conventions), the development loop has no iteration cap (an infinite-loop risk), and several subagent interactions return unstructured prose when a compact JSON contract would keep parent context lean and routing deterministic. Addressing the loop-safety gap and adding return contracts to Forge and Gauntlet interactions would elevate this from Good to Excellent.

---

## What's Broken

### Stage files in wrong location — breaks all tooling conventions

**File:** `SKILL.md` line 34 / all five stage files
**What's wrong:** The workflow-integrity scanner (and any other tooling that follows the BMad convention) expects numbered stage files (`01-*.md` through `05-*.md`) at the skill root. They live in `references/` instead. The pre-pass reported a critical "missing stage" error as a direct consequence. SKILL.md's routing instruction is internally consistent, but the structural deviation makes the skill appear broken to automated tooling.
**How to fix:** Move `01-entry-gate.md` through `05-merge-close.md` to the skill root and update the routing references in SKILL.md to remove the `references/` prefix. Reserve `references/` for genuinely supplemental material, not stage prompt files.

---

## Opportunities

### 1. Missing Subagent Return Contracts (medium — 7 observations)

The skill invokes Forge, Sentinel, and the Gauntlet at multiple points but defines no return format for any of them. After the Gauntlet completes, the parent is instructed to read the full review report — a potentially large artifact — just to extract a single routing boolean (are there Medium+ findings?). After Sentinel finishes in Stages 3 and 4, the parent waits for natural-language confirmation instead of a parseable signal. This bloats parent context across every loop iteration and makes routing logic fragile to variation in agent output style.

**Fix:** Define a compact JSON return contract for each subagent invocation. The Gauntlet should emit `{"verdict": "pass|fail", "medium_plus_count": N, "report_path": "..."}` directly to the parent, eliminating the read-report step. Sentinel should return `{"status": "done", "test_plan_path": "...", "cases_added": N}` from Stage 3 and `{"status": "done", "test_plan_path": "...", "pr_comment_posted": true}` from Stage 4.

**Observations:**

- Parent reads full Gauntlet review report to determine routing verdict — `references/04-review.md` lines 22–29 (execution-efficiency-analysis)
- No return format constraint on Sentinel invocation in Coverage Gate — `references/03-coverage-gate.md` lines 27–33 (execution-efficiency-analysis)
- No return format constraint on Sentinel invocation in Review stage — `references/04-review.md` lines 25–29 (execution-efficiency-analysis)
- Graceful Degradation pattern missing: no fallback when a subagent is unavailable or errors — all stages (enhancement-opportunities-analysis)
- No structured Dual-Output artifact at Stage 5 completion; skill is not composable by downstream orchestrators — `references/05-merge-close.md` (enhancement-opportunities-analysis)
- Three-Mode Architecture pattern missing: no headless/pipeline mode despite fully auto-resolvable stage logic — SKILL.md (enhancement-opportunities-analysis)
- No explicit PR state verification before re-entering the development loop — `references/02-development.md` → `references/03-coverage-gate.md` handoff (skill-cohesion-analysis)

---

### 2. No Loop-Termination Safeguard (medium — 4 observations)

The coverage-gap and shadow-findings loops have no exit condition other than passing both quality gates. In adversarial conditions — a flaky test suite, a Gauntlet configuration that surfaces the same architectural pattern repeatedly, or a legacy codebase with deep coverage debt — the loop will iterate indefinitely without any circuit breaker, escalation path, or human intervention trigger. There is also no progress indicator, so in a long-running loop the user has no ambient sense of where they are.

**Fix:** Add a loop iteration counter to the re-entry carry-forward context. After 3 iterations without convergence, halt with a diagnostic: "This issue has looped {N} times without converging — review the Gauntlet's latest findings manually; there may be a systemic issue test-plan iteration cannot resolve." Add a lightweight stage-and-iteration prefix to each stage's opening message (e.g., `[Shift-Left | Stage 2/5 | Loop 2]`) so the user always knows their position.

**Observations:**

- No loop iteration cap: workflow loops indefinitely if quality gates never converge — Stage flow Stages 2–4 (skill-cohesion-analysis)
- No loop iteration cap flagged independently — Stages 2–4 loop (enhancement-opportunities-analysis)
- No progress indicator across stages: user has no ambient position awareness in multi-loop runs — all stages (enhancement-opportunities-analysis)
- Coverage gate applies total project coverage, not diff-coverage: legacy codebases may inflate required work — `references/03-coverage-gate.md` (enhancement-opportunities-analysis)

---

### 3. Deterministic Work Left in Prompts — Script Opportunities (medium — 3 observations)

The Entry Gate performs three fully deterministic checks (GitHub issue status, design file existence, test plan file existence) entirely within the LLM, consuming 250–350 tokens of instruction and reasoning per invocation. After the coverage run, the parent parses verbose raw tool output (pytest-cov tables, Jest reports) to extract a single number — work that a regex script can do in zero LLM tokens. These are the two highest-ROI script additions available. A lightweight issue-close verification at Stage 5 rounds out the set.

**Fix:** Add a `check-prerequisites.py` script that runs before Stage 1 reasoning begins and returns compact JSON (`{"status": "pass"}` or `{"status": "fail", "missing": [...]}`). Add a `parse-coverage-report.py` companion to `check-coverage.py` that accepts raw tool output and returns `{"coverage_pct": N, "uncovered": [...]}`. These two scripts form a natural pair and the coverage parser has high reuse potential across any skill in the suite that gates on coverage.

**Observations:**

- Entry Gate prerequisite validation (issue open, design file, test plan file) is fully deterministic — should be a script — `references/01-entry-gate.md` lines 14–25 (script-opportunities-analysis)
- Coverage output parsing from verbose tool output is fully deterministic — should be a script — `references/03-coverage-gate.md` lines 22–33 (script-opportunities-analysis)
- Merge & Close issue-close verification is fully deterministic — `references/05-merge-close.md` lines 18–22 (script-opportunities-analysis)

---

### 4. Structural and Documentation Gaps (low — 5 observations)

Several minor structural issues cluster around documentation quality and configuration hygiene. The hardcoded "Clay" reference in Stage 5 makes the skill non-portable. Stage files have no config headers, meaning communication language context is lost if SKILL.md is compacted out of context during a long multi-loop run. A coverage script failure path (undetected language) is unhandled in Stage 3. The glob-style `{n}` notation in the stage-loading instruction reuses the issue number variable in a different sense.

**Fix:** Replace "Clay" with `{user_name}` sourced from `config.user.yaml` (the config load in On Activation already reads this file). Add a one-line config block to each stage file (`> Config: Use {communication_language} for all output. Format responses as markdown.`). Add a routing clause to Stage 3 for exit code 1 (language undetected): halt and ask the user to specify the coverage tool. Replace the generic `Load references/0{n}-*.md` catch-all on SKILL.md line 34 with the explicit filenames already listed in the Stages table.

**Observations:**

- Hardcoded "Clay" in Stage 5 terminal instruction — `references/05-merge-close.md` line 26 (workflow-integrity-analysis, prompt-craft-analysis, skill-cohesion-analysis)
- No config header in any of the five stage files — all five `references/0N-*.md` files (prompt-craft-analysis)
- Coverage script undetected-language path (exit code 1) has no routing instruction — `references/03-coverage-gate.md` (skill-cohesion-analysis)
- Glob-style `{n}` stage-loading notation reuses the issue-number variable with a different meaning — `SKILL.md` line 34 (skill-cohesion-analysis)
- Entry Gate halt messages provide no routing hint for the user on what to run next — `references/01-entry-gate.md` (enhancement-opportunities-analysis)

---

## Strengths

**Invariant-first design.** The loop invariant (≥70% coverage + no Medium+ Gauntlet findings before merge) is stated at the top of SKILL.md and faithfully enforced by stage structure. The constraint is visible, not buried in routing prose.

**Clean progressive disclosure.** SKILL.md is 35 lines / ~445 tokens with zero waste patterns and zero back-references. All stage detail is deferred to reference files, which are loaded lazily one at a time. The executing agent never carries the full stage set in context simultaneously.

**Precise agent briefs with outcome-first stage files.** Every external agent invocation carries exactly the inputs that agent needs. Every stage file opens with a "What Success Looks Like" block before procedural steps — the agent knows what it's trying to achieve before reading how to do it. The re-entry brief for Stage 2 is especially well-designed, distinguishing fresh start from loop iteration explicitly.

**Coverage detection delegated to a well-tested script.** `check-coverage.py` handles Python, Node/TypeScript, Java/Kotlin, Go, and Ruby with a bundled test suite. Deterministic language detection belongs in a script, not a prompt, and this skill gets that right.

**Fail-fast entry gate with specific error messages.** Stage 1 validates all prerequisites before any expensive work begins and produces targeted per-artifact error messages — not a generic failure. This is correct stage ordering.

**No parent reads before delegating heavy work.** The orchestrator never reads the design document, test plan, or issue body itself — it passes paths and lets subagents do the reading. This is the most important efficiency pattern in agent orchestration and the skill executes it correctly throughout.

**Loop-back semantics fully specified.** Stages 3 and 4 both define exactly what carry-forward context (re-entry reason, updated test plan path, PR number) must accompany a loop restart, preventing state-loss across iterations.

---

## Detailed Analysis

### Structure & Integrity

The skill is structurally sound. SKILL.md is correctly formed with a two-part trigger description, a clean Stages table, and config loading on activation. All five stage files exist, are consistently named, and have explicit progression conditions. The single structural issue is that stage files live in `references/` rather than the skill root — a convention deviation that causes automated tooling (pre-pass scripts, scanners) to misidentify the skill as broken. No circular dependencies exist. The loop-back paths are directed re-entries with explicit carry-forward state.

**Findings not covered by themes:**
- Pre-pass false positive: workflow-integrity pre-pass reported "critical missing stage" for `01-entry-gate.md` because it searched the skill root rather than `references/`. This is a scanner limitation, not a skill defect — but the root cause (non-standard stage file location) is real and actionable.

### Craft & Writing Quality

The skill is well-crafted for its type. SKILL.md's Overview is 9 lines — within the ~10–12 sentence ceiling — and establishes domain framing, agent aliases, loop invariant, and workflow position in a single read. The Stages table functions as a clean state-machine routing table. Agent aliases (Forge, Sentinel, Gauntlet) are introduced once and used consistently, reducing invocation confusion. Theory-of-mind guidance is appropriately absent; this is agent-to-agent orchestration, not a user-facing conversation.

- **Overview quality:** appropriate
- **Progressive disclosure:** good

**Remaining findings:**
- No config headers in stage files (covered in Theme 4)
- Hardcoded user name in Stage 5 (covered in Theme 4)

### Cohesion & Design

The five stages form a logical, linear progression with two well-defined feedback loops. Purpose alignment is strong: every capability promised in SKILL.md's description has a corresponding stage. Complexity is appropriate — five stages for an end-to-end TDD loop with two gates is exactly right. External agent integration is coherent: each agent is invoked at the right point with a correct, specific brief. Sentinel's two invocation modes (coverage-gap and shadow-findings) are distinct and carry different context.

**Dimension scores:**

- **Stage flow:** strong
- **Purpose alignment:** strong
- **Complexity appropriateness:** strong
- **Gap and redundancy:** moderate (loop-termination and undetected-language path)
- **Dependency graph logic:** strong
- **External skill integration:** strong

### Execution Efficiency

The skill avoids most efficiency traps: no pre-loading of large documents, no subagent-from-subagent patterns, lazy stage loading, no circular dependencies. The execution dependency pre-pass returned zero stages and zero parallel groups because stage sequencing is encoded in prose rather than formal frontmatter metadata — a medium-impact maintainability gap. The three highest-efficiency gains are: (1) Gauntlet return contract to eliminate the parent read-report step, (2) Sentinel return contracts in Stages 3 and 4, and (3) parallelizing the three independent Entry Gate checks.

**Estimated token savings from scripting opportunities:** 480–870 tokens per full loop iteration; ~1,000–1,700 tokens for a two-loop run.

**Remaining findings:**
- No machine-readable dependency graph in stage frontmatter (medium, future tooling impact)
- Entry Gate checks run sequentially; all three are independent and could be parallelized (low, 1–2 second savings)

### User Experience

The skill handles expert and repeat users well but leaves first-timers and confused users at dead ends. Entry Gate halt messages are accurate and per-artifact specific, but provide no routing hint (what skill to run to produce the missing artifact). The confused user who ran the skill prematurely exits with an accurate error and nowhere to go.

The skill is **easily adaptable** for headless/pipeline use. All interaction points are routing decisions, not conversations. A `headless` flag, a `start_stage` parameter for re-entry, and a structured output contract at Stage 5 would make this invocable from CI or orchestration agents with minimal changes.

**User journeys:**

- **First-timer:** Entry Gate provides accurate halt with missing artifact details, but no "here's what to run next" hint — leaves user stranded.
- **Expert:** Efficient happy path; no mechanism to fast-forward to a known loop state (e.g., "I'm at Stage 3 with 58% coverage").
- **Confused user:** Correct rejection but no routing suggestions for wrong-skill-state scenarios.
- **Edge-case user:** Cross-issue dependency invisible to the loop; issue number input normalization not addressed.
- **Hostile environment:** Monorepo coverage detection ambiguity; no subagent failure recovery path.
- **Automator:** Cannot invoke headlessly today; all stage transitions require active orchestrator participation.

### Script Opportunities

One script exists (`check-coverage.py`) and is well-implemented with polyglot support and a companion test suite. The scripts scanner flagged a linting environment issue (uv/ruff not on PATH) — this is a CI/environment setup gap, not a script quality issue; the script itself has zero lint issues. Two high-value scripts are missing: `check-prerequisites.py` for Entry Gate validation and `parse-coverage-report.py` as a companion to `check-coverage.py`. Together they would eliminate ~480–870 tokens of deterministic LLM work per loop and improve routing reliability by replacing raw tool output with structured JSON.

**Estimated total token savings:** 480–870 per loop iteration (580–990 for a typical two-loop run).

---

## Recommendations

1. **Add subagent return contracts for Gauntlet and Sentinel** — resolves 7 observations; eliminates parent context bloat across all loop iterations, makes routing deterministic. Effort: medium.

2. **Add loop-termination safeguard with iteration counter** — resolves 4 observations; prevents infinite loops in adversarial conditions, adds progress visibility. Effort: low (a counter in re-entry carry-forward context and a halt-after-N clause).

3. **Move stage files from `references/` to skill root** — resolves 2 observations (structural convention + tooling false positives); unblocks scanner accuracy for this skill and any tooling that follows the convention. Effort: low.

4. **Add `check-prerequisites.py` and `parse-coverage-report.py` scripts** — resolves 3 observations; saves 480–870 tokens per loop iteration, improves accuracy of Entry Gate and Coverage Gate routing. Effort: medium.

5. **Add routing hints to Entry Gate halt messages** — resolves 1 observation; converts a dead-end first-timer experience into a tutorial moment with near-zero implementation cost. Effort: low.

6. **Replace hardcoded "Clay" with config-driven `{user_name}`** — resolves 3 observations (workflow-integrity, prompt-craft, cohesion); makes skill portable. Effort: low.

7. **Add config headers to all five stage reference files** — resolves 1 observation; ensures communication language context survives SKILL.md compaction in multi-loop runs. Effort: low.
