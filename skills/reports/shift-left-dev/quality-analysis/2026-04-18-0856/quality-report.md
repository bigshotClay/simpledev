# BMad Method · Quality Analysis: Shift-Left Dev

**Shift-Left Dev** — TDD Development Loop Orchestrator
**Analyzed:** 2026-04-18T08:56:00Z | **Path:** /Users/clay/Development/simpledev/skills/shift-left-dev
**Interactive report:** quality-report.html

---

## Agent Portrait

Shift-Left Dev is a disciplined process conductor that sequences Forge, Sentinel, and the Gauntlet through a deterministic five-stage TDD loop — enforcing coverage gates, routing on verdicts, and persisting resumable state so no loop iteration is ever lost. It operates in two modes: terse headless JSON for CI pipelines and brief narrative progress for interactive sessions, always speaking in the language of stages and loop counts rather than implementation detail. Its hallmark is the loop invariant: no PR ships until coverage passes and adversarial review clears, and it will loop up to three times — classifying every failure, tracking every transition — before escalating to a human.

---

## Capabilities

| Capability | Status | Observations |
| ---------- | ------ | ------------ |
| references/01-entry-gate.md | Needs attention | 1 (missing progression keywords) |
| references/02-development.md | Needs attention | 2 (missing progression keywords, partial PR state logic) |
| references/03-coverage-gate.md | Needs attention | 2 (diff-cover tool-switch fragility, polite language) |
| references/04-review.md | Needs attention | 2 (missing progression keywords, file existence as LLM work) |
| references/05-merge-close.md | Good | — |

---

## Assessment

**Good** — Shift-Left Dev is operationally mature and architecturally coherent: the five-stage pipeline, atomic state management, headless JSON contract, and subagent delegation discipline are all production-grade. The agent's primary gap is structural rather than functional — it lacks Identity, Communication Style, and Principles sections, leaving its persona undefined in the SKILL.md, and three of five stage files are missing explicit progression-condition language that the LLM needs to route confidently. Fixing the persona scaffold and sharpening stage transitions would take this from a well-engineered workflow tool to a fully realized BMad agent.

---

## What's Broken

No critical-severity findings. High-severity findings follow below in Opportunities.

---

## Opportunities

### 1. Missing Persona Scaffold (high — 3 observations)

**Description:** SKILL.md lacks the three required sections — Identity, Communication Style, and Principles — that prime the agent's behavior. Without these, the agent has no behavioral anchor: it knows what to do (the stages) but not who it is, how it speaks, or what principles to apply when edge cases arise. Every scanner that touched agent structure flagged this gap.

**Fix:** Add three sections to SKILL.md immediately after the Overview:
- **## Identity** (2–3 lines): "I am a TDD workflow conductor. I sequence Forge, Sentinel, and the Gauntlet in strict order, enforce coverage gates, and gate PRs on review completeness. I do not implement code — I orchestrate those who do."
- **## Communication Style** (2–3 bullets): Direct and operational. In headless mode, emit structured JSON only. In interactive mode, brief stage-transition narratives with explicit stage/loop progress prefix. Never elaborate where a status line suffices.
- **## Principles** (3–4 statements): Coverage gates are inviolate unless `--coverage-threshold` explicitly overrides them. State files are the source of truth for resumable loops. Subagent failures are classified: transient, permanent, or unknown — each with a distinct recovery path. The loop cap exists to surface root causes, not mask them.

**Constituent findings:**
- Missing ## Identity section (SKILL.md, line 1) — structure scanner
- Missing ## Communication Style section (SKILL.md, line 1) — structure scanner
- Missing ## Principles section (SKILL.md, line 1) — structure scanner

---

### 2. Stage Progression Ambiguity (high — 3 observations)

**Description:** Three of five stage files (entry-gate.md, development.md, review.md) contain "Stage Complete When" checklists but lack explicit conditional routing keywords — "if", "when", "then", "proceed to Stage N". The checklist items describe completion conditions but don't signal the transition action. This means the LLM must infer where to go next rather than follow a stated instruction. The two stages with explicit keywords (coverage-gate.md, merge-close.md) are the skill's most reliable stages.

**Fix:** Restructure each affected stage's completion section to include explicit routing language:
- **entry-gate.md**: "When all prerequisites are validated, proceed to Stage 2. If any check fails, emit the appropriate JSON halt and stop."
- **development.md**: "When all of the following are true — PR is open, contracts written, tests passing, code satisfies test plan — proceed to Stage 3 (Coverage Gate)."
- **review.md**: "If no shadow file exists, proceed to Stage 5 (Merge & Close). If a shadow file exists, return to Stage 2 with re-entry reason 'shadow_findings'."

**Constituent findings:**
- No progression condition keywords in 01-entry-gate.md (line 37) — structure scanner
- No progression condition keywords in 02-development.md (line 50) — structure scanner
- No progression condition keywords in 04-review.md (line 56) — structure scanner

---

### 3. LLM Performing Deterministic File I/O (high — 3 observations)

**Description:** Three stage files instruct the LLM to perform file existence checks and route on the result — work that is inherently deterministic and belongs in scripts. The highest-value instance is Stage 4 (review.md), where the LLM runs `ls` globs to check for review reports and shadow files and then routes on the result. Stage 2 (development.md) has a similar pattern for PR state verification. These operations cost an estimated 1,100–1,400 tokens per loop re-entry and introduce non-determinism risk (the LLM might misinterpret glob output).

**Fix:** Implement two scripts: `gauntlet-verify.py` (Stage 4) and `stage2-pre-check.py` (Stage 2). Both should emit a single JSON verdict that the LLM only reads and acts on — not performs. See the script-opportunities analysis for full specs. Estimated aggregate savings: 200,000+ tokens per year at 100 issues.

**Constituent findings:**
- Stage 4 review routing: file existence checks as LLM work (~600–800 tokens per re-entry) — script-opportunities scanner
- Stage 2 re-entry context assembly: PR and state verification as LLM instructions (~300–400 tokens per re-entry) — script-opportunities scanner
- Entry Gate artifact check: LLM parses check-prerequisites.py JSON for warnings (~200–300 tokens) — script-opportunities scanner

---

### 4. Broken Assumptions When Prerequisites Are Stale (high — 2 observations)

**Description:** The skill validates that design and test-plan artifacts exist at entry, but never re-validates whether they are correct or current. If a design flaw is discovered mid-implementation, or a test plan turns out to be fundamentally wrong (not just incomplete), the skill has no path to refresh the design or rewrite the test plan — it loops until the cap and then halts. A developer who needs to fix a stale design is stuck.

**Fix:** Add a `--refresh-design` flag that re-runs the Architect agent before Stage 2, with the outcome tracked in the state file. Additionally, when loop cap is hit, emit a structured convergence summary in the halt JSON showing per-loop re-entry reason, coverage percentage, and findings — so the user can diagnose whether the root cause was a stale design or an incomplete test plan rather than having to manually read multiple Gauntlet reports.

**Constituent findings:**
- No mechanism to change design mid-loop (enhancement-opportunities scanner)
- Loop cap halts without debugging info — no convergence summary emitted (enhancement-opportunities scanner)

---

### 5. Headless Observability Gaps (medium — 3 observations)

**Description:** Headless mode exists and its output contract is excellent, but two observability holes reduce CI reliability. First, there are no heartbeat emissions during long-running stages (coverage analysis on large codebases can take 10+ minutes): a CI orchestrator cannot distinguish "hung" from "slow." Second, success JSON omits artifact links, so an operator who wants to audit design, test plan, and review report must know where to look rather than reading the completion object.

**Fix:** Add periodic `in_progress` JSON emissions every 30–60 seconds during long operations (Stage 2 and Stage 3) with `substep` and `elapsed_seconds` fields. Augment the success JSON with an `artifacts` object containing paths to design, test plan, and review report. Add env-var fallbacks (`SHIFT_LEFT_ISSUE`, `COVERAGE_CMD`) as alternatives to CLI flags for CI configurations.

**Constituent findings:**
- No heartbeat/liveness signal during long stages (enhancement-opportunities scanner)
- Success JSON missing artifact links (enhancement-opportunities scanner)
- Coverage tool undetected in headless mode is a dead-end without env-var fallback (enhancement-opportunities scanner)

---

## Strengths

**Atomic state persistence with auto-resume.** The state file architecture (atomic temp-file rename, field merging, explicit loop counting) is production-grade. Any crash at any stage — including mid-Forge — can be resumed without re-doing completed work. The `--abandon` flag for clean teardown is a thoughtful addition.

**Headless output contract.** Structured JSON exits with `status`, `exit_reason`, `stage`, `issue`, and `loop_iterations` are precisely defined and CI-friendly. Progress emissions at every stage transition give pipelines a liveness signal on every transition boundary.

**Read-avoidance guard in Stage 4.** The explicit instruction "Do not read the design doc, test plan, or PR diff yourself before delegating — the Gauntlet loads those artifacts directly" is exemplary orchestration craft. It prevents duplicate work and keeps the agent in its conductor role.

**Subagent failure classification.** Distinguishing transient (agent unavailable, retry may succeed) from permanent (bad output, retry unlikely to help) from unknown (crash, cause indeterminate) gives operators actionable recovery paths rather than opaque failures.

**Coverage scoping with diff-cover.** Scoping coverage to changed lines for legacy codebases (pytest-cov and JaCoCo) is a sophisticated guard that prevents false failures on projects with pre-existing uncovered code. This is a rare design decision that reflects real-world constraints.

**Loop convergence cap.** A hard cap of 3 iterations (halting on loop_count = 4) prevents infinite loops and surfaces root causes. The cap is configurable via context and the halt message points directly to the Gauntlet report and resume instructions.

**Mature script ecosystem.** Five Python scripts (PEP 723 inline dependencies, consistent JSON I/O, unit tests) handle all deterministic operations. The intelligence/script boundary is correctly drawn everywhere except the three findings in Opportunity #3.

**Capability file consistency.** All five stage files follow the same pattern (What Success Looks Like → Execution → Stage Complete When), config headers present in all five, and each is self-contained for independent loading.

---

## Detailed Analysis

### Structure & Capabilities

The skill's operational architecture is excellent: comprehensive On Activation logic, robust argument handling, state persistence, and a clean five-stage routing table. The structural deficit is confined to the SKILL.md persona sections: Identity, Communication Style, and Principles are all absent. Additionally, three of five stage files lack the explicit progression condition keywords the prepass requires. All five prompt frontmatters are valid; path standards scan returned zero findings; naming convention (shift-left-dev vs. agent-shift-left-dev) is a low-priority cleanup item.

**Findings not covered by themes:**
- Naming convention: frontmatter name should follow `agent-{name}` pattern (SKILL.md, medium)
- Polite language: "please" in 03-coverage-gate.md line 27 should be direct imperative (low)

---

### Persona & Voice

The prompt-craft scanner rated the skill "Well-Crafted" — the highest verdict — with zero critical or high issues. SKILL.md is appropriately sized at 127 lines (2,423 tokens), well within guidelines. All five capability prompts include config headers with `{communication_language}` variables and are self-contained with no back-references to SKILL.md. The overview/identity ratio is appropriate. Token waste patterns: zero. The two medium findings are edge cases (diff-cover tool-switch fragility, loop-cap context dependency) rather than structural problems.

**Findings not covered by themes:**
- Diff-cover conditional scoping: if coverage tool changes, legacy-debt scoping silently fails (03-coverage-gate.md, medium)
- Loop cap context dependency: loop-cap guard is in SKILL.md but not explicitly checked in development.md before Stage 2 re-entry (medium)
- "Soft notice" terminology not defined in SKILL.md glossary (low, optional)
- PR state pre-check omitted from merge-close context guard (low, optional)

---

### Identity Cohesion

The agent-cohesion scanner rated cohesion as strong across all six dimensions: persona-capability alignment, capability completeness, redundancy detection, external skill integration, capability granularity, and user journey coherence. The conductor persona is authentic — the skill never slips into implementation. Each of the three delegated agents (Forge, Sentinel, Gauntlet) has a distinct brief, specific return contract, and clear failure handling. No redundancies or misalignments were found. The only observations were suggestions (loop reason summary in narrative output, coverage trajectory logging, configurable diff-cover scoping) rated as enhancements rather than gaps.

---

### Execution Efficiency

The execution-deps prepass found zero dependency issues — no cycles, no redundant transitions. The LLM scanner confirmed the agent is well-optimized for its orchestration role. Read-avoidance in Stage 4, atomic state writes, and structured subagent return contracts are all correctly implemented. The three optimization findings are low-impact micro-parallelizations: entry gate sequential checks (30–100ms savings), PR list state unification (~100ms per re-entry), and a documentation clarity note on config read ordering.

---

### Conversation Experience

The enhancement-opportunities scanner identified strong headless fundamentals but surfaced meaningful friction for first-timers and hostile environments. The first-timer journey lacks contextual guidance on what "shift-left" means and what prerequisite artifacts must exist before invocation. The confused-user path offers halt messages that reference agent names without explaining how to invoke them. The automator journey lacks heartbeats and env-var support. The expert journey works well except for the missing severity-threshold-for-looping control and absent artifact links in success JSON. Autonomous potential is rated "Easily Adaptable."

---

### Script Opportunities

The skill has a mature five-script ecosystem (check-prerequisites.py, state.py, check-coverage.py, parse-coverage-report.py, check-issue-closed.py) with unit tests and PEP 723 inline dependencies. The scripts-temp.json scan findings are scanner-environment artifacts (uv not on PATH for linting) — not actual script quality issues; zero lint issues were found on the 5 files scanned. Three new scripts would meaningfully reduce LLM token consumption: `gauntlet-verify.py` (highest priority, 600–800 tokens per re-entry), `stage2-pre-check.py` (300–400 per re-entry), and `coverage-gap-brief.py` (150–250 in gap scenarios). Aggregate estimated savings: 200,000–275,000 tokens per year at 100 issues.

---

## Recommendations

1. **Add Identity, Communication Style, and Principles sections to SKILL.md.** Resolves 3 high-severity structure findings and gives the agent a behavioral anchor for edge-case decisions. Effort: low (30–40 lines of prose).

2. **Add explicit progression routing language to entry-gate.md, development.md, and review.md.** Resolves 3 high-severity progression findings — changes "Stage Complete When" checklists from implied transitions to stated conditional routing. Effort: low (1–3 lines per file).

3. **Implement gauntlet-verify.py.** Moves Stage 4 file existence routing from LLM instructions to a deterministic script. Highest token savings of any single change (600–800 per re-entry). Effort: low (50–80 lines of Python matching existing script patterns).

4. **Implement stage2-pre-check.py.** Consolidates PR state verification and state file restoration into a single pre-pass script for Stage 2. Eliminates 300–400 tokens per loop re-entry. Effort: low-medium (80–100 lines).

5. **Enhance loop-cap halt JSON with convergence summary.** When the cap is hit, emit per-loop re-entry reason, coverage percentage, and test-addition count so operators can diagnose root cause without reading multiple Gauntlet reports. Effort: medium (requires state file to carry per-loop metrics).

6. **Add heartbeat emissions and artifact links to headless contract.** Adds `in_progress` JSON with substep/elapsed during long stages; augments success JSON with artifact paths. Makes CI integration more robust. Effort: medium.

7. **Implement coverage-gap-brief.py.** Pre-processes uncovered file extraction and diff-cover scoping before Sentinel brief. Saves 150–250 tokens on the ~40% of issues that hit coverage gaps. Effort: medium (integrates with parse-coverage-report.py and diff-cover).

8. **Rename SKILL.md frontmatter from shift-left-dev to agent-shift-left-dev.** Naming convention cleanup. Effort: minimal (one-line change).
