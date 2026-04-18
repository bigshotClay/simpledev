# BMad Method · Quality Analysis: shift-left-dev

**Analyzed:** 2026-04-18T15:11:00Z | **Path:** skills/shift-left-dev
**Interactive report:** quality-report.html

---

## Assessment

**Good** — `shift-left-dev` is a mature, production-ready orchestration skill with exceptional structural integrity: all five stage files are present and matched, failure handling is exhaustive and consistent, and the script library cleanly separates deterministic operations from LLM judgment. The skill's primary opportunities are in reliability hardening at its operational boundaries — specifically, Stage 1 lets workflow-ending configuration errors pass as soft warnings, headless mode lacks the exit code and stdout contracts that would make it production-CI-ready, and Stage 5 performs project artifact discovery inline that belongs in a script.

---

## What's Broken

No critical issues found. One high-severity finding warrants attention before production CI use:

### Ghost Agent Soft Warning (high — Stage 1)

**File:** `references/01-entry-gate.md`
**What's wrong:** Stage 1 checks for required agents (`agent-dev`, `agent-code-review-gauntlet`) and emits a soft warning when they are missing — then proceeds into Stage 2, where the workflow immediately fails with a `subagent_failure` classified as `transient`. The failure is not transient; it is a configuration error. This creates a two-halt journey for a problem that should be caught at the gate.
**Fix:** Promote missing required agents to a Stage 1 hard halt with `exit_reason: "entry_gate_failure"` and a descriptive `missing: [{"check": "required_agent", "name": "..."}]` array. Retain soft warning only for optional agents.

---

## Opportunities

### 1. Headless Mode Boundary Fragility (high — 5 observations)

The headless mode JSON contract is well-designed internally, but its interface with the outside world has two critical gaps: no stdout/stderr separation guarantee and no exit code contract. Any stray prose line from a context guard, stage note, or LLM reasoning artifact corrupts a newline-delimited JSON consumer. A pipeline checking exit codes gets `0` on failure. Together, these mean the skill cannot be dropped into a standard CI pipeline without a fragile wrapper.

**Fix:** In HEADLESS-SPEC.md, add two explicit contracts: (1) all non-JSON output goes to stderr — never stdout — and each stage file must explicitly instruct the LLM of this constraint; (2) define a non-zero exit code protocol: `success → 0`, `halted → 1`, `failed → 2`. Document and reference this in the Arguments section of SKILL.md.

**Observations:**

- Headless stdout integrity — no hard guarantee prose stays off stdout — `references/HEADLESS-SPEC.md` (L5: DreamBot)
- No exit code contract — `status: failed` exits 0, silently passing CI gate checks — `SKILL.md` (L5: DreamBot)
- Stage 4 has no heartbeat substeps — longest subagent call emits no in-progress signals — `references/HEADLESS-SPEC.md` (L4: CohesionBot)
- `failure_class: unknown` is a catch-all — callers cannot distinguish transient from permanent in crash scenarios — `references/HEADLESS-SPEC.md` (L5: DreamBot)
- No `--dry-run` flag — automators cannot validate prerequisites without beginning Stage 2 — `SKILL.md` (L5: DreamBot)

---

### 2. Stage 5 Intelligence Placement: Script-Offloadable Operations (high/medium — 4 observations)

Stage 5 performs three deterministic operations inline using LLM reasoning that belong in scripts: discovering which GitHub artifacts exist for the project (~500 tokens of API enumeration), assembling the completion summary JSON via template substitution (~180 tokens), and checking post-merge CI status via `gh run list` string comparison (~65 tokens). These collectively consume approximately 750 tokens per Stage 5 invocation and are the largest remaining intelligence-placement gaps in an otherwise exemplary script delegation model.

**Fix:** Add three scripts: `scripts/detect-project-artifacts.py --issue {n}` (returns structured artifact inventory for Stage 5 documentation step), `scripts/write-completion-summary.py` (assembles and writes the completion JSON from passed parameters), and `scripts/check-ci-status.py --branch {base_branch}` (returns `{"action": "none"|"warn"}` for post-merge CI routing). Estimated total savings: ~8,100 tokens over 10 issues.

**Observations:**

- Project artifact discovery is fully LLM-side — open-ended GitHub API enumeration in Stage 5 — `references/05-merge-close.md:51-52` (L6: ScriptBot)
- Completion summary JSON assembled by LLM template fill — deterministic given known values — `references/05-merge-close.md:54-76` (L6: ScriptBot)
- Post-merge CI status check is inline string comparison — no script equivalent yet — `references/05-merge-close.md:42-44` (L6: ScriptBot)
- `gh pr view` URL fetch could join the existing Stage 5 parallel batch — one saved round-trip — `references/05-merge-close.md` (L3: EfficiencyBot)

---

### 3. Operational Gaps in Loop-Back and Long-Running Scenarios (medium — 6 observations)

Three distinct loop-back and resumption scenarios lack explicit handling: feature branches can accumulate merge conflicts during multi-loop issues (no rebase guard), DRAFT PRs cause an opaque halt instead of a one-step promotion, and the shadow-findings re-entry reason carries less structured data than the coverage-gap path, making post-mortem loop analysis asymmetric. These all share a root cause: the loop-back path was specified for the happy case but not stress-tested against real-world branch and PR lifecycle events.

**Fix:** (1) Add a mergeable check in Stage 2 loop-back path: run `gh pr view {pr} --json mergeable` — if `CONFLICTING`, halt with instructions to rebase before re-invoking Forge. (2) Add explicit DRAFT PR handling in `stage2-pre-check.py`: return `pr_state: "DRAFT"` as a named case with an offer to promote via `gh pr ready {pr}`. (3) Add a `shadow_cases_added` field to loop history entries for shadow-findings loops, matching the structure of coverage-gap entries.

**Observations:**

- No rebase guard on loop-back — multi-loop issues on advancing base branches can diverge silently — `references/02-development.md` (L4: CohesionBot)
- DRAFT PR causes opaque halt — `stage2-pre-check.py` returns "other" instead of handling DRAFT explicitly — `references/02-development.md` (L5: DreamBot)
- Shadow re-entry reason lacks structured data — `tests_added: null` for shadow loops vs. concrete metrics on coverage loops — `references/04-review.md` (L4: CohesionBot)
- Architect refresh output not verified — `planning/designs/issue-{n}-design.md` freshness not checked after `--refresh-design` — `references/02-development.md` (L4: CohesionBot)
- State file deletion not surfaced in Stage 5 — agent following Stage 5 alone may skip cleanup — `references/05-merge-close.md` (L4: CohesionBot)
- On Activation: state read could batch with config reads when `--issue` is pre-supplied — one saved round-trip — `SKILL.md:39-47` (L3: EfficiencyBot)

---

### 4. Config Header Standardization (medium — 2 observations)

All five stage files use an informal blockquote syntax for config — `> Config: Use {communication_language} for all output.` — rather than a structured header block. The blockquote works in practice but is not recognized by automated health tooling, causing the pre-pass to report `prompts_with_config_header: 0` and future quality scans to misreport this skill's health. The coverage gate also uses an informal continuation instruction pattern that the prepass flags as missing a progression keyword.

**Fix:** Standardize stage files to a formal `## Config` block at the top of each file (2-3 lines). Separately, add a `**Routing:**` line beneath the `## Stage Complete When` checklist in `references/03-coverage-gate.md` to match the pattern used by stages 1, 2, 4, and 5.

**Observations:**

- Config headers use informal blockquote — not recognized by automated tooling — all five `references/*.md` stage files, line 8 (L2: PromptCraftBot, S2)
- Coverage gate progression false positive — `03-coverage-gate.md` lacks keyword-based routing signpost — `references/03-coverage-gate.md:87-92` (P1, L1: IntegrityBot)

---

### 5. Edge-Case Input Handling (medium — 4 observations)

Several real-world inputs produce degraded or confusing outcomes: monorepos where aggregate coverage is meaningless for a PR touching one package, coverage tools not in the detection list (Rust/cargo-tarpaulin, Node/c8, Dart), missing `--cov-report=xml` in auto-detected pytest-cov commands causing silent diff-cover failure, and tool install verification not confirmed before proceeding. These share the root cause that the coverage gate was designed around the happy-path detection flow and not fully hardened for edge environments.

**Fix:** In `check-coverage.py`, always append `--cov-report=xml:{coverage_xml_path}` to the returned `run_command` for pytest-cov. Add a `--coverage-scope changed-files` argument to bypass whole-project threshold and always use diff-cover (recommended for monorepos). After executing `install_command`, re-run `check-coverage.py --verify` before proceeding; halt with `exit_reason: "tool_install_failed"` on second failure.

**Observations:**

- Coverage XML path not guaranteed — pytest-cov `run_command` may not include `--cov-report=xml` — `references/03-coverage-gate.md` (L5: DreamBot)
- Tool install not verified before running coverage — silent failure in air-gapped/restricted environments — `references/03-coverage-gate.md` (L5: DreamBot)
- Monorepo coverage scope gap — aggregate threshold is unreliable for single-package PRs in large monorepos — `references/03-coverage-gate.md` (L5: DreamBot)
- No bootstrap orientation for first-timers — Stage 1 error messages reference agents without explaining the upstream workflow — `references/01-entry-gate.md` (L5: DreamBot)

---

## Strengths

**Complete, matched stage set.** All five stage files exist at declared paths, numbered sequentially with no gaps and no orphaned files. The prepass confirms zero missing and zero orphaned stages — structural integrity is perfect.

**Exhaustive and consistent failure handling.** Every subagent call, script invocation, and tool operation has an explicit failure path with `failure_class` set and recovery instructions. The `transient | permanent | unknown` taxonomy is consistently applied across all five stages — a level of rigor uncommon in orchestration skills.

**Read-avoidance guard in Stage 4.** The explicit instruction "Do not read the design doc, test plan, or PR diff yourself before delegating — the Gauntlet loads those artifacts directly" is precisely placed and directly prevents a high-severity context-bloat anti-pattern. Both L2 and L3 scanners independently identified this as a strong pattern worth preserving.

**Exemplary script delegation model.** All deterministic routing decisions are offloaded to Python scripts that return structured JSON. The LLM never reads source files or PR diffs to make routing decisions. State persistence, prerequisite validation, coverage parsing, diff scoping, Gauntlet artifact verification — all scripted. This is the right architecture.

**State-first failure handling.** Every halt and loop-back path writes state before emitting its exit. This ensures any resume from any failure point is safe and deterministic — correctly implemented across all five stages.

**Loop-back state management is precisely specified.** SKILL.md:113 specifies exactly what to carry forward on each Stage 2 re-entry and what to append to `{loop_history}`. This prevents state drift across iterations, which is the most common failure mode in iterative orchestration workflows.

**Headless mode is fundamentally well-designed.** The JSON contract is complete, versioned, and semantically clear. `failure_class` is present on all failure exits, `convergence_summary` is included when looping, and `--start-stage` enables idempotent retry. The boundary hardening opportunities (stdout/stderr, exit codes) are additions to a strong foundation, not repairs to a broken one.

**Activation sequence is clean and correctly ordered.** Config loading precedes routing to stage files with no ordering violations. The `git rev-parse` → parallel config reads sequence is correct, and config is established before any stage-level decision is made.

**Context Guards handle compaction correctly.** Stages 2–5 open with Context Guards that name exact variables to check and provide the restore command. This is the correct pattern for a multi-stage skill where context compaction may drop initialized variables.

**Frontmatter is clean and well-scoped.** `name` matches the folder in kebab-case; `description` uses the two-part format with explicit trigger phrases rather than casual keyword matches; no extra fields.

---

## Detailed Analysis

### Structure & Integrity

The skill passes path standards with zero findings. All five stage files are present and matched. Config headers are present in all stages per the prepass. The single prepass flag — progression detection on `03-coverage-gate.md` — was assessed by L1 as a false positive: the stage has explicit `## Stage Complete When` criteria with conditional branches; it simply lacks the keyword-based routing signpost that the script looks for. No template artifacts, naming violations, or missing sections were found.

**Remaining finding not covered by themes:**
- Stage files reside in `references/` rather than skill root — internally consistent, zero runtime impact, no action required. (L1, low)
- `SKILL.md` references `references/HEADLESS-SPEC.md` — file confirmed to exist by L2 scanner; reference is intentional. (L1, low — resolved)

### Craft & Writing Quality

SKILL.md is well-proportioned at 149 lines (~3kT) for a five-stage complex workflow. The overview covers all four load-bearing elements for orchestration skills. Progressive disclosure is cleanly implemented: SKILL.md handles activation, routing, and context; stage detail lives in references/. The Principles section is actionable and non-obvious — each encodes a specific constraint with a consequence.

**Remaining findings not covered by themes:**
- Redundant headless output specification — SKILL.md:135-137 summarizes what HEADLESS-SPEC.md already specifies in full. Replace with a single load directive. (L2, medium)
- Loop-back annotation over-specifies rationale — trim "Forge needs this to restart correctly" from SKILL.md:113. (L2, low)
- Stage 5 documentation step lacks a zero-artifact fallback — add "if no artifacts found, skip this step." (`references/05-merge-close.md:52-53`, L2, low)

### Cohesion & Design

The skill scores strong across all six cohesion dimensions: stage flow, purpose alignment, complexity appropriateness, completeness, redundancy, and dependency graph logic. The dual Sentinel integration (coverage expansion and shadow-findings update with different return schemas) is a clean design that keeps the agent roster minimal. The three external skill integrations all follow a consistent pattern: specific brief, declared artifact paths, script-mediated verification, covered failure paths.

**Dimension scores:**
- Stage Flow: Strong
- Purpose Alignment: Strong
- Complexity Appropriateness: Strong
- Completeness: Strong (with loop-back gaps addressed in Theme 3)
- Redundancy: Strong
- Dependency Graph Logic: Strong

**Remaining finding not covered by themes:**
- Stage 3 diff-cover depends on `{coverage_xml_path}` file existence not validated in stage instructions before passing to script — low risk if script handles it; document script behavior. (L4, low)

### Execution Efficiency

The dependency graph is clean with no cycles, no circular dependencies, and no subagent-from-subagent violations. Config reads on activation are already parallel. The read-avoidance guard in Stage 4 is explicitly written and correctly positioned. Script-mediated routing eliminates parent-side file inspection for all control-flow decisions.

**Remaining findings not covered by themes:**
- Context Guard pattern repeated verbatim in Stages 2–5 — negligible under single-load-at-a-time model; if cumulative loading is ever added, consolidate to `references/context-guard.md`. (L3, low)

### User Experience

`shift-left-dev` is headless-ready — one of the more capable BMad skills for automation. The JSON contract is complete, the field semantics are clear, and resume is idempotent. Interactive mode has clean halt messages with specific, actionable error content.

**User journey summaries:**
- **First-timer:** Stops quickly at Stage 1 prerequisites with specific error messages, but references agent names without explaining the upstream workflow context. A "both artifacts missing" branch could emit a first-run orientation message.
- **Expert:** Entry is frictionless. The loop cap of 3 iterations is a source of friction for complex coverage problems. A `--no-confirm` mode (interactive output, no prompts) would serve developers who want readable output with minimal interruption.
- **Confused user:** Appropriately gated at Stage 1. `--abandon` provides a clean exit. Agent name references without context are the main pain point.
- **Edge-case (monorepo/unusual coverage tools):** Coverage gate is the friction point — see Theme 4 for specifics.
- **Hostile environment:** `gh` auth expiry mid-flow has no token-refresh advisory. Stage 3 tool install has no success verification.
- **Automator:** Headless mode is fundamentally strong; the boundary gaps (stdout/stderr, exit codes) are addressed in Theme 1.

**Autonomous potential:** Headless-ready. The HEADLESS-SPEC.md is a standalone reference; `--headless` flag and environment variable fallbacks are all implemented.

### Script Opportunities

The skill is already exceptionally well-instrumented. The script library covers state persistence, prerequisites, PR status, coverage parsing, diff scoping, Gauntlet verification, and issue-close routing. The remaining gaps are confined to Stage 5, where project artifact discovery, completion summary assembly, and CI status interpretation remain inline LLM operations. Estimated savings from the three high-value script additions: ~8,100 tokens over 10 issues, dominated by the artifact discovery script (~5,500 tokens).

---

## Recommendations

1. **Add `scripts/detect-project-artifacts.py` and `scripts/write-completion-summary.py` for Stage 5** — resolves 4 observations across script and efficiency scanners; eliminates the largest remaining intelligence-placement gap; estimated ~730 tokens saved per Stage 5 invocation. (Effort: medium)

2. **Harden headless mode: stdout/stderr separation and exit code contract** — resolves 5 observations; makes the skill production-CI-composable without wrappers; changes are to HEADLESS-SPEC.md and stage file instructions only. (Effort: low)

3. **Promote missing required agents to Stage 1 hard halt** — resolves 1 high-severity observation but eliminates an entire class of confusing two-halt failures; change is isolated to `references/01-entry-gate.md` and `check-prerequisites.py`. (Effort: low)

4. **Fix loop-back gaps: rebase guard + DRAFT PR handling + shadow re-entry data** — resolves 3 observations that all affect multi-loop and real-world branch lifecycle scenarios; DRAFT PR handling in particular is a guaranteed UX failure for a common developer pattern. (Effort: medium)

5. **Standardize config headers and add routing signpost to `03-coverage-gate.md`** — resolves 2 observations; eliminates tooling false positives on future quality scans; minimal content change. (Effort: low)

6. **Add edge-case coverage hardening: XML path guarantee + install verification + monorepo scope flag** — resolves 4 observations; prevents silent failures in restricted environments and common pytest-cov configurations. (Effort: medium)
