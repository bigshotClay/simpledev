# BMad Method · Quality Analysis: shift-left-dev

**Analyzed:** 2026-04-18T07:34:00Z | **Path:** /Users/clay/Development/simpledev/skills/shift-left-dev
**Interactive report:** quality-report.html

## Assessment

**Good** — `shift-left-dev` is a well-engineered orchestration skill with exemplary script delegation, clean loop mechanics, and a strong five-stage TDD progression. Its most significant gaps are at the seams: the headless output contract is half-finished (failures emit prose instead of JSON, leaving pipelines hanging), branch completeness has several edge cases where a stage ends without a clear terminal condition or uses a hardcoded assumption, and four production scripts ship without unit tests.

## What's Broken

No critical issues. See Opportunities for high-severity items.

## Opportunities

### 1. Incomplete Headless Output Contract (high — 7 observations)

The `--headless` flag is documented and Stage 5 emits a JSON completion summary, but every failure path — loop cap, language detection fallback, subagent crash, PR state check — emits prose or halts interactively. A CI pipeline using this skill cannot distinguish "succeeded" from "loop capped" from "subagent crashed" without parsing English. Stage 3's language-detection fallback is the worst case: it issues an interactive prompt with no headless alternative, causing a silent hang in unattended runs. Two missing flags (`--coverage-command`, `--coverage-threshold`) leave common pipeline customizations inaccessible without editing the skill.

**Fix:** Define a single structured JSON envelope for all terminal states (`{"status": "success|failed|halted", "exit_reason": "converged|loop_cap|subagent_failure|entry_gate_failure", ...}`) and emit it at every exit point in headless mode. Add `--coverage-command` and `--coverage-threshold` args to SKILL.md. In Stage 3, check for `--coverage-command` before the interactive fallback; if absent in headless mode, emit the structured halt JSON rather than prompting.

**Observations:**

- Stage 3 language-detection fallback issues interactive prompt with no headless path — `references/03-coverage-gate.md` (enhancement-opportunities-analysis)
- Loop-cap halt emits prose paragraph, not machine-readable JSON — `SKILL.md` loop cap section (enhancement-opportunities-analysis)
- Stage 2 PR-state failure emits prose; pipeline cannot parse — `references/02-development.md`, line 23 (enhancement-opportunities-analysis)
- No `--coverage-command` flag for pre-supplying tool when auto-detection fails — `SKILL.md` On Activation (enhancement-opportunities-analysis)
- No `--coverage-threshold` override; 70% hardcoded in Stage 3 — `references/03-coverage-gate.md`, line 40 (enhancement-opportunities-analysis)
- Completion JSON only emitted on success; no structured failure contract — `SKILL.md`, `references/05-merge-close.md` (enhancement-opportunities-analysis)
- `--issue` without headless flag causes silent hang; no explicit guard — `SKILL.md` On Activation (enhancement-opportunities-analysis)

---

### 2. Branch Completeness Gaps (medium — 8 observations)

Across four stage files, branches end without explicit terminal conditions or rely on hardcoded assumptions that break on non-standard environments. Stage 5 has no "stage complete when" block — a mid-stage failure (merge succeeds, issue-close fails) leaves the workflow in ambiguous state. Stage 2's exit to Stage 3 is implicit on Forge success but has no guidance if Forge returns without opening a PR. The Stage 3 `diff-cover` fallback hardcodes both `coverage.xml` (breaks for Go/Ruby) and `--compare-branch=main` (breaks for non-`main` default branches). When the user supplies a coverage command manually, the `{tool}` token fed to `parse-coverage-report.py` is never set, causing a dangling substitution. The `check-issue-closed.py` script only recognizes `closes` as a closing keyword, missing `fixes` and `resolves`.

**Fix:** Add a terminal "Stage complete when" block to `05-merge-close.md` naming each required step and a halt instruction for mid-stage failures. Extend Stage 2's exit condition to handle the no-PR case. Qualify the `diff-cover` step in Stage 3 by tool type and replace `--compare-branch=main` with `{base_branch}` (or detect via `gh repo view`). Fix the user-supplied coverage path to set `{tool}` explicitly (or add `--auto-detect` to the parse script). Expand `check-issue-closed.py` closing-keyword regex to `closes?|fixes?|resolves?`.

**Observations:**

- Stage 5 missing terminal progression condition; no "stage complete when" block — `references/05-merge-close.md` (prompt-craft-analysis)
- Stage 2 exit to Stage 3 is implicit; no guidance if Forge returns without a PR — `references/02-development.md`, line 29 (prompt-craft-analysis)
- `diff-cover` hardcodes `coverage.xml`; fails for Go/Ruby — `references/03-coverage-gate.md`, line 43 (prompt-craft-analysis, skill-cohesion-analysis)
- `diff-cover --compare-branch=main` hardcoded; breaks for `master`/`develop` default branches — `references/03-coverage-gate.md`, line 43 (workflow-integrity-analysis)
- `{tool}` token unresolved when user supplies coverage command manually — `references/03-coverage-gate.md` (enhancement-opportunities-analysis)
- `{YYYY-MM-DD}` in completion JSON is a format hint with no substitution instruction — `references/05-merge-close.md`, line 36 (workflow-integrity-analysis)
- `check-issue-closed.py` misses `fixes` and `resolves` closing keywords — `scripts/check-issue-closed.py` (skill-cohesion-analysis)
- `diff-cover` dependency never declared; no install path if missing — `references/03-coverage-gate.md` (skill-cohesion-analysis)

---

### 3. Missing State Persistence (medium — 4 observations)

All loop state — `loop_count`, PR number, re-entry reason — lives exclusively in conversational context. A session restart, context compaction, or subagent crash resets everything. The user must reconstruct state manually via `--start-stage`, but no disk artifact records which loop iteration they were on or why. This is the skill's most fragile single point of failure for long multi-loop runs, especially in headless pipelines where a silent state loss produces no output at all.

**Fix:** At each stage transition and loop iteration, write a lightweight state file to `{project-root}/planning/.shift-left-state-{n}.json` containing `loop_count`, `pr`, `stage`, and `last_re_entry_reason`. On activation, read this file if it exists (and `--start-stage` is not explicitly provided) to auto-resume. Move the `{loop_count}` initialization instruction from the loop-cap block into the On Activation section to ensure it is always set before the first progress prefix.

**Observations:**

- Loop state (`loop_count`, `pr`, re-entry reason) not persisted to disk; lost on compaction or restart — all stages (enhancement-opportunities-analysis)
- Subagent crash leaves no disk artifact to support clean `--start-stage` resume — `SKILL.md` Subagent Failure Handling (enhancement-opportunities-analysis)
- `{loop_count}` initialized in loop-cap block, not On Activation; may be unset on first prefix emission — `SKILL.md`, line 40 (workflow-integrity-analysis)
- Loop-cap halt message does not surface Gauntlet report path for user to find manually — `SKILL.md` loop cap (skill-cohesion-analysis)

---

### 4. Script Infrastructure Gaps (medium — 5 observations)

Four production Python scripts ship with no unit tests. Three scripts are missing tests entirely (`check-issue-closed.py`, `check-prerequisites.py`, `parse-coverage-report.py`); a fourth (`check-coverage.py`) also has no tests. All four triggered lint-setup warnings because `uv` is not installed in the scan environment, blocking ruff from running. Separately, the Go coverage parser in `parse-coverage-report.py` always returns an empty `uncovered` list, meaning Sentinel receives no file-level coverage detail for Go projects. These are infrastructure findings but they undermine confidence in the gates that the entire workflow relies on.

**Fix:** Create `scripts/tests/test-check-prerequisites.py`, `test-check-coverage.py`, `test-parse-coverage-report.py`, and `test-check-issue-closed.py` with at least happy-path and failure-path cases. Install `uv` to enable ruff linting. Augment the Go parser in `parse-coverage-report.py` to read the `coverage.out` profile and return per-package uncovered data.

**Observations:**

- No unit test for `check-issue-closed.py` — `scripts/check-issue-closed.py`, line 1 (scripts-temp.json)
- No unit test for `check-prerequisites.py` — `scripts/check-prerequisites.py`, line 1 (scripts-temp.json)
- No unit test for `parse-coverage-report.py` — `scripts/parse-coverage-report.py`, line 1 (scripts-temp.json)
- `uv` not on PATH; ruff cannot run for any Python script — all scripts (scripts-temp.json)
- Go parser in `parse-coverage-report.py` returns empty `uncovered` list; Sentinel gets no file-level detail — `scripts/parse-coverage-report.py` (skill-cohesion-analysis)

---

### 5. Entry Gate Dead Ends for New Users (medium — 3 observations)

When the design doc or test plan is missing, halt messages name the artifact but don't name the skill or command that produces it. A first-timer stares at "Run the Architect agent" with no actionable next step. The `{communication_language}` config variable is referenced across all five stage files but has no documented fallback — a user without `_bmad/config.yaml` gets the literal token in output. There is no proactive subagent availability check before Stage 2 invocation; a user can pass the Entry Gate and fail mid-Stage-2 simply because Forge is not installed.

**Fix:** Append a "Next step" line to each entry-gate halt message naming the skill/command to run (e.g., "Run the Architect skill to produce this artifact"). Add a fallback to SKILL.md: "If `communication_language` is not set in config, default to English." Add a soft subagent availability check to `check-prerequisites.py` (verify the named skill files exist in the skills directory).

**Observations:**

- Entry-gate halt messages name missing artifact but not the skill that produces it — `references/01-entry-gate.md` (enhancement-opportunities-analysis)
- `{communication_language}` has no fallback default if config key is absent — all reference files (skill-cohesion-analysis)
- No proactive subagent availability check before Stage 2 invocation — `SKILL.md` Subagent Failure Handling, `references/02-development.md` (skill-cohesion-analysis)

---

## Strengths

**Exemplary script delegation.** All four deterministic gates (prerequisite check, language detection, coverage parsing, issue-close verification) are Python scripts with JSON-in/JSON-out contracts. The LLM handles routing and communication, not data parsing. This is textbook lean orchestration — confirmed by the execution-efficiency scanner finding no over-specification.

**Loop mechanics are battle-tested.** The three-loop convergence cap with a specific halt message and `--start-stage` resume path prevents runaway loops while giving users a concrete recovery path. Loop-back points (Stage 3 coverage gate, Stage 4 shadow check) use crisp, unambiguous signals (numeric threshold and file existence) that don't require the orchestrator to interpret subjective output.

**Stage self-containment is strong.** None of the five stage files reference "as described above" or rely on SKILL.md being in context. Each file stands alone after compaction — the correct pattern for multi-loop workflows where SKILL.md is likely to be paged out.

**SKILL.md Overview is a model example.** It names the three subagents (Forge, Sentinel, Gauntlet), states the loop invariant, and positions the skill in the workflow — all in four tight paragraphs. An executing agent gets genuine domain vocabulary without wading through prose.

**Fail-fast ordering is correct.** Stage 1 validates all prerequisites before any expensive subagent is invoked. Coverage gating (Stage 3) runs before adversarial review (Stage 4) — cheaper gates first.

**Headless mode is a genuine feature.** `--headless`, `--start-stage`, and `--issue` are documented and threaded through Stage 5's completion JSON. The skill is designed for CI from the start, not retrofitted.

**Routing table in SKILL.md is clean.** The Stages table gives the executor a unified view of the entire loop — what each stage coordinates with and where it exits. More readable than prose routing descriptions.

**Path standards are perfect.** The path-standards scanner found zero findings across all six files — no double prefixes, no bare `bmad/` paths, no absolute paths, no cross-dir dot-slashes.

---

## Detailed Analysis

### Structure & Integrity

The skill's structural skeleton is sound: all five stage files exist in `references/`, are numbered sequentially, and carry explicit progression conditions. Two genuine structural findings exist. The `--start-stage` flag allows skipping the Entry Gate without any prerequisite re-validation guard — a note that "values ≥2 assume prerequisites already verified" would close this. The load-path pattern in On Activation is established by example (Stage 2 only) rather than stating the full pattern explicitly; stages 3–5 rely on the stage files' own forward-links for routing. The pre-pass scanner's two false-positive "critical" findings (missing stage files) are a tooling issue — the scanner searched the skill root rather than `references/`; all files are present and correctly referenced.

### Craft & Writing Quality

SKILL.md is 48 lines and 809 tokens — lean for a five-stage complex workflow. Progressive disclosure is well-executed: the orchestrator routes to stage files; nothing inline belongs in references. The "What Success Looks Like" sections at the top of each stage prompt are outcome-focused, orienting the agent on the goal before prescribing procedure. Four of five stage prompts have explicit progression conditions (80%); the missing one is Stage 5 (terminal stage, no "stage complete when" block). Config headers are present on all five stage files (100%).

- **Overview quality:** appropriate
- **Progressive disclosure:** good

### Cohesion & Design

The skill's stated purpose — process conductor for a three-agent TDD loop — is accurately reflected across all stages. Stage flow is coherent: each stage produces exactly what the next stage needs, loop-back points are correctly placed, and the loop invariant is well-enforced. The two moderate-scoring dimensions (Gap & Redundancy, External Skill Integration) share the same root: the workflow is reactive to subagent failure rather than proactive, and subagent availability is never validated before Stage 2.

- **Stage Flow:** strong — linear progression with well-defined loop-back points
- **Purpose Alignment:** strong — "process conductor" role accurately reflected
- **Complexity Appropriateness:** strong — five stages for a multi-phase TDD loop is correct
- **Gap & Redundancy:** moderate — no proactive subagent availability check
- **Dependency Graph:** strong — sequential ordering reflects true dependency graph
- **External Skill Integration:** moderate — output contracts defined but availability not validated

### Execution Efficiency

The execution model is fundamentally sound. The parent never reads design docs, PR diffs, coverage reports, or review artifacts — all heavy reading is delegated to subagents or scripts. Subagent return formats are constrained to JSON, preventing verbose responses from bloating parent context. All four low-severity findings are organizational clarity improvements or edge-case correctness issues, not performance problems. One medium-priority script opportunity exists: a `check-pr-open.py` script for the loop re-entry PR state check (~450 tokens across three iterations), mirroring the already-existing `check-issue-closed.py` pattern.

- Estimated total residual token savings from script opportunities: ~560 tokens (worst case three-loop run)

### User Experience

The skill works well for expert users who know the full pipeline. Friction concentrates at two points: (1) first-timers and confused users hit entry-gate dead ends with no forward path, and (2) headless/automator users encounter interactive prompts and prose halts that break pipeline integration. The `--start-stage` resume capability is a bright spot for all archetypes. A dry-run mode (`--dry-run` running only Stage 1 and exiting) would complete the three-mode architecture (interactive / headless / dry-run) and make the skill significantly more useful for teams validating readiness across multiple issues.

- **Headless potential:** easily-adaptable — `--headless` exists and Stage 5 emits JSON, but several interactive branches remain unguarded

### Script Opportunities

The existing four scripts (`check-prerequisites.py`, `check-coverage.py`, `parse-coverage-report.py`, `check-issue-closed.py`) cover all four high-value deterministic gates. Residual script opportunities are low-urgency: `check-pr-open.py` for loop re-entry (~40 lines, mirrors existing pattern, ~450 token savings), `write-completion-summary.py` for Stage 5 JSON construction (~30 lines, ~70 token savings), and a thin `check-shadow-exists.py` wrapper for Stage 4 routing (~20 lines, ~40 token savings). The gap is not more scripts — it is that the existing four scripts have no unit tests.

---

## Recommendations

1. **Complete the headless output contract** — resolves 7 observations. Add `--coverage-command` and `--coverage-threshold` flags; define a structured JSON envelope for all terminal states; guard Stage 3's language-detection fallback with a headless JSON halt. This is the highest-leverage change because it makes the skill genuinely composable in pipelines rather than theoretically headless.

2. **Close the branch completeness gaps** — resolves 8 observations (high aggregate count, medium individual severity). Add terminal "Stage complete when" blocks; fix `diff-cover` hardcoded values; resolve the `{tool}` dangling token; expand `check-issue-closed.py` closing-keyword regex. These are focused text changes and one script fix across four files.

3. **Add script unit tests** — resolves 5 observations. Create test files for all four production scripts. The gates this skill relies on for correctness (prerequisite check, coverage parsing, issue-close detection) have no automated verification.

4. **Add state persistence** — resolves 4 observations. Write `.shift-left-state-{n}.json` at each stage transition. This transforms the skill from memory-dependent to disk-recoverable and closes the compaction/restart failure mode.

5. **Fix entry-gate dead ends** — resolves 3 observations. Append next-skill routing to each halt message; add `{communication_language}` fallback default; add subagent availability check to `check-prerequisites.py`. Small text changes with outsized first-timer UX impact.
