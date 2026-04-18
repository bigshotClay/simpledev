# BMad Method · Quality Analysis: shift-left-dev

**Analyzed:** 2026-04-18T13:06:07Z | **Path:** /Users/clay/Development/simpledev/skills/shift-left-dev
**Interactive report:** quality-report.html

## Assessment

**Good** — `shift-left-dev` is a well-engineered orchestration workflow with correct stage sequencing, strong headless/interactive parity, robust subagent delegation, and zero token waste. The skill's primary opportunity is hardening the edge cases that emerge when things go wrong mid-loop: the state file schema is too narrow to survive crash-and-resume cleanly, completion contracts are inconsistent across stages, and several failure modes are silent where they should be explicit.

## What's Broken

No critical or high severity issues affecting runtime behavior were found. The four `high` findings in `scripts-temp.json` are lint-setup failures caused by `uv` not being installed in the scan environment — they do not indicate script defects. The two `critical` flags in `workflow-integrity-prepass.json` are false positives from the prepass scanner's inability to resolve `references/`-prefixed stage paths; both files exist.

## Opportunities

### 1. State File Too Narrow for Resilient Resume (medium — 6 observations)

The state file schema (`issue`, `stage`, `loop_count`, `pr`, `last_re_entry_reason`, `updated_at`) is missing fields that matter when sessions crash or when the skill is resumed with different flags. Coverage percentage is held only in working memory between Stage 3 and Stage 5 — a crash-resume loses it. `coverage_threshold` and `base_branch` are not persisted, so a resume can apply different thresholds than the original run intended. Most consequentially, if Forge opens a PR but crashes before returning its number, the state file never records `{pr}`, and the resume logic only searches for an existing PR when "Forge signals completion without a PR" — not on a raw crash recovery.

**Fix:** Extend the state file schema to include `coverage_pct`, `coverage_threshold`, and `base_branch`. In Stage 2, always run `gh pr list --head feature/issue-{n}-* --json number,state` at the start of the stage (before invoking Forge) to pre-populate `{pr}` if an open PR already exists — treating this as a universal guard, not an edge-case branch. This closes the orphaned-PR gap and makes resume deterministic regardless of where a session died.

**Observations:**

- `coverage_pct` not persisted in state file; Stage 5 completion JSON gets stale value on crash-resume — `SKILL.md` (state schema)
- `coverage_threshold` and `base_branch` missing from state; different flags on resume change gate behavior — `SKILL.md` (state schema)
- Orphaned PR possible if Forge opens PR then crashes before returning number — `references/02-development.md`, lines 33–34
- PR fallback lookup only runs when Forge signals completion without PR, not on fresh crash-resume entry — `references/02-development.md`, lines 22–28
- `--start-stage` silently overrides existing state file with no confirmation in interactive mode, no `warnings` field in headless JSON — `SKILL.md` (On Activation)
- State file not cleaned up on issue abandonment; no `--abandon` flag documented — `SKILL.md`

---

### 2. Inconsistent Stage Completion Contracts (medium — 5 observations)

Stage 5 ends with an explicit "Stage Complete When" checklist covering four testable conditions. Stages 1, 3, and 4 end with routing instructions that double as completion signals — functional on the happy path but ambiguous when a stage partially succeeds or an edge case interrupts mid-execution. Stage 2 compounds this: its re-entry block references `{loop_count}` and `{pr}` without stating where to find them if SKILL.md has been compacted, creating a self-containment risk precisely in the stage most likely to be re-entered.

**Fix:** Add a `## Stage Complete When` section to `references/01-entry-gate.md`, `references/03-coverage-gate.md`, and `references/04-review.md` following Stage 5's format (specific, testable, binary conditions). In `references/02-development.md`, add one sentence to the re-entry block: "If `{loop_count}` or `{pr}` are not in context, restore from `{project-root}/planning/.shift-left-state-{n}.json` before briefing Forge."

**Observations:**

- Stage 1 ends with routing logic only; no explicit completion checklist — `references/01-entry-gate.md` (end of file)
- Stage 3 ends with routing logic only; no explicit completion checklist — `references/03-coverage-gate.md` (end of file)
- Stage 4 ends with routing logic only; no explicit completion checklist — `references/04-review.md` (end of file)
- Stage 2 re-entry references `{loop_count}` and `{pr}` without a recovery anchor if context is compacted — `references/02-development.md`, lines 23–31
- Stages section in SKILL.md names Stages 1–2 files explicitly but references Stages 3–5 generically — `SKILL.md`, lines 52–58

---

### 3. Silent Failure Modes at Stage Boundaries (medium — 4 observations)

Three distinct failure modes are either silent or mis-classified. The Gauntlet's return contract is implicit (shadow file existence as proxy): if the Gauntlet runs but produces no artifacts — neither a review report nor a shadow file — Stage 4 has no explicit detection path. Stage 5's merge command will throw an error if a teammate merged the PR between Stage 4 and Stage 5, causing a halt rather than recognizing the already-merged state as success. The subagent failure JSON distinguishes where a failure occurred but not whether it's transient (auth expired, network timeout) or permanent (missing artifact, logic error), leaving CI pipelines without a retry signal. Post-merge CI status is not verified.

**Fix:** In `references/04-review.md`, add an explicit Gauntlet output check: if invocation completes but neither a review report nor shadow file is present, emit `subagent_failure`. In `references/05-merge-close.md`, add a fallback after `gh pr merge` failure: check PR state with `gh pr view {pr} --json state --jq '.state'`; if `MERGED`, continue to issue-close with a soft notice. Add a `"failure_class": "transient|permanent|unknown"` field to the subagent failure JSON schema in SKILL.md.

**Observations:**

- Gauntlet return contract is implicit; silent failure if Gauntlet runs but produces no artifacts — `references/04-review.md`, lines 24–25
- Stage 5 halts on `gh pr merge` failure even when PR is already merged — `references/05-merge-close.md`
- Subagent failure JSON lacks `failure_class`; CI cannot distinguish transient vs. permanent failures — `SKILL.md` (Subagent Failure Handling)
- Post-merge CI status not checked; PR can be "merged" while main's CI is red — `references/05-merge-close.md`

---

### 4. Tooling Infrastructure Gaps (medium — 3 observations)

The scripts scanner reported `high` severity for all four Python scripts due to `uv` not being installed in the scan environment — this is an environment gap, not a script defect. More operationally, the prepass workflow-integrity scanner false-positives on stage files stored under `references/` because it searches only at the skill root. The `{project-root}` config variable is used in every stage file but is never explicitly asserted after config load — if `config.yaml` omits it, downstream commands fail with opaque path errors rather than a clear missing-variable error.

**Fix:** Update `prepass-workflow-integrity.py` to resolve stage file paths relative to their declared prefix, not the skill root. In SKILL.md's On Activation section, add an assertion after config load: if `{project-root}` is not set, resolve it with `git rev-parse --show-toplevel` and surface a clear error if that fails too. Install `uv` in scan environments to enable ruff linting.

**Observations:**

- `uv` not on PATH; ruff linting skipped for all 4 Python scripts — `scripts-temp.json` (lint-setup, all scripts)
- Prepass scanner false-critical on stage files in `references/` subdirectory — `workflow-integrity-prepass.json`
- `{project-root}` used in all 6 files but never asserted after config load — `SKILL.md`, line 20; all stage files

---

### 5. Targeted Efficiency and Usability Improvements (low — 6 observations)

Several small improvements would reduce token overhead and improve usability without architectural change. The config load at activation is written with implicit sequential language; making it parallel eliminates one round-trip per invocation. The Gauntlet invocation brief doesn't include a read-avoidance guard, leaving a trap where the parent reads large design/test plan documents before delegating. The diff-cover invocation hardcodes `coverage.xml`, silently operating on a wrong file for monorepo users who use `--coverage-command` with a custom XML path. In headless mode, no progress signal is emitted between stage transitions, leaving CI pipelines unable to distinguish running from hung. A human-readable completion summary is absent from Stage 5's output.

**Fix:** (1) Rewrite the activation config load instruction to explicitly parallel-batch both files. (2) Add a read-avoidance guard to Stage 4's Gauntlet brief. (3) Add `--coverage-xml-path` parameter to the skill arg set, defaulting to `coverage.xml`, passed through to diff-cover. (4) Emit a structured `{"status":"in_progress","stage":N,"loop_count":N}` line to stdout at each stage transition. (5) Add a 3–5 line human narrative to Stage 5's completion output alongside the completion JSON.

**Observations:**

- Config load at activation uses implicit sequential language; both files could load in parallel — `SKILL.md`, lines 20–21
- Gauntlet invocation brief lacks read-avoidance guard; parent may load design+test plan before delegating — `references/04-review.md`, lines 16–22
- diff-cover hardcodes `coverage.xml`; fails silently for custom `--coverage-command` users who write XML elsewhere — `references/03-coverage-gate.md`, line 47
- diff-cover tool presence check delegated to LLM; could be absorbed into `check-coverage.py` — `references/03-coverage-gate.md`, lines 46–48
- No in-progress JSON emissions between stage transitions; CI pipelines cannot detect hung runs — `SKILL.md` (Headless Output Contract)
- No human-readable completion narrative at Stage 5; interactive users see machine JSON only — `references/05-merge-close.md`

---

## Strengths

**Loop invariant is crisp and enforceable.** The two exit conditions (≥70% coverage, no Medium+ Gauntlet findings) are binary and checkable without interpretation. This is excellent workflow design — the invariant is stated upfront in SKILL.md and gated structurally at Stages 3 and 4.

**Headless/interactive mode parity is complete.** Every exit point has both a structured JSON form and a human-readable form. The `--headless` / `--issue` flag design is clean, the output contract is fully specified, and the arg set is comprehensive.

**Subagent delegation scope is correct.** All three subagent handoffs (Forge, Sentinel, Gauntlet) delegate the full reading and analysis workload. The parent passes only issue numbers, file paths, and small structured briefs — it never reads the design doc, test plan, or PR diff itself. Parent context stays lean across the full loop.

**State persistence enables crash-tolerant execution.** The auto-resume pattern (detecting and restoring the state file on activation) makes the workflow resumable without user intervention. State is written on every stage transition and loop-back. The loop cap at 3 iterations with an actionable halt message prevents runaway loops.

**Script-first validation throughout.** Every deterministic operation is handled by Python scripts before the LLM sees any output: prerequisite validation, language detection, coverage parsing, and issue-close verification. The prompts are thin coordinators — they interpret script JSON and branch on the result. Test coverage exists for all four scripts.

**Stage 5 is the completion-condition gold standard.** The explicit "Stage Complete When" checklist in `references/05-merge-close.md` covers four specific, testable conditions including the post-merge partial-failure case. This is the target pattern for the other stages.

**`ls`-based routing in Stage 4.** Using file existence to route after the Gauntlet rather than parsing a report is an elegant, read-avoidance design that keeps parent context lean. The explanation "this is the routing signal, no report reading required" is a good example of design rationale that prevents over-engineering.

**Zero token waste.** No defensive padding, meta-explanation, filler phrases, or redundant instructions were found across any of the five stage files or SKILL.md.

**Path standards are clean.** The path-standards scanner found zero findings across all six files — no double prefixes, no bare `_bmad` references, no absolute paths, no cross-directory dot-slash violations.

---

## Detailed Analysis

### Structure & Integrity

The skill is structurally sound and build-complete. All five stage files exist and are correctly named. Frontmatter is clean, naming conventions are correct, and no template artifacts remain. The two `critical` findings in the prepass scanner are false positives caused by a scanner limitation (stage files under `references/` are not found when searching only at the skill root). The only genuine structural concerns are minor: a slight inconsistency between explicitly-named stages (1–2) and generically-referenced stages (3–5) in SKILL.md, and the implicit `{project-root}` variable with no assertion on activation.

### Craft & Writing Quality

The skill demonstrates strong prompt craft for a complex orchestration workflow. The Overview is appropriately sized at 9 lines, establishing mission, agents, loop invariant, and pipeline position without padding. Progressive disclosure is correctly implemented — SKILL.md is 82 lines (1,492 tokens) and all stage logic lives in references loaded on demand. Config headers are consistent across all five stage files. The primary craft gap is asymmetric completion contracts: Stage 5 has an explicit "Stage Complete When" checklist; Stages 1, 3, and 4 do not. Stage 2 has a self-containment risk in its re-entry block that could manifest in compacted-context scenarios.

- **Overview quality:** appropriate
- **Progressive disclosure:** good

### Cohesion & Design

The five-stage TDD sequence (validate → build → measure → review → ship) is textbook-correct and maps precisely to the declared purpose. Stage flow coherence is strong — each stage consumes what the prior stage produces. External agent integration is well-specified for Sentinel and Forge; the Gauntlet's return contract is the one gap (implicit shadow-file proxy with no explicit failure detection). The dependency graph is clean: linear chain with correct back-edges (3→2, 4→2) and no cycles. Two design-level gaps are worth addressing: no TDD discipline gate at Stage 2 exit (Forge could write code before tests without detection until coverage), and no post-merge CI verification.

- **Stage flow:** strong
- **Purpose alignment:** strong
- **Complexity appropriateness:** strong
- **Gap and redundancy:** moderate
- **Dependency graph logic:** strong
- **External integration:** strong

Remaining cohesion findings not covered by themes:
- No TDD discipline gate at Stage 2 — Forge could write code before tests; coverage gate catches this indirectly but not structurally — `references/02-development.md`
- diff-cover support limited to pytest-cov and jacoco; Go and custom tools fall back to overall coverage which can unfairly penalize legacy codebases — `references/03-coverage-gate.md`

### Execution Efficiency

The sequential pipeline structure is intentionally sequential — no macro-level parallelization is appropriate. Subagent delegation is correct; the parent stays lean. The most impactful efficiency gap is the Gauntlet invocation brief, which could trigger the parent to read large documents before delegating (2K–8K token risk per review invocation). The config parallel load is a low-effort, zero-risk improvement. The `diff-cover --version` check ordering is a minor latency issue on the coverage-failure sub-path only.

### User Experience

The skill is headless-ready with a complete implementation — structured JSON for every exit path, full arg set, resumable state. First-timer UX at the Entry Gate is strong (specific error messages naming exactly which agent to run). The highest-friction edge cases cluster in the hostile-environment and automator archetypes: crash-and-resume with an orphaned PR, no liveness signal for CI pipelines, and subagent failure JSON that doesn't distinguish transient from permanent failures.

**User journeys:**

- **First-timer:** Excellent entry gate error messages; friction at the SKILL.md Overview which doesn't link to upstream agents for users who don't know what Architect or Sentinel are.
- **Expert:** Served well by `--start-stage` and `--coverage-threshold`; no `--dry-run` mode to validate prerequisites before committing to implementation work.
- **Confused:** State file is correctly keyed by issue number; gap when `--start-stage` overrides state file silently.
- **Edge-case:** `--coverage-command` monorepo users get silent wrong diff-cover results; already-merged PR causes incorrect halt at Stage 5.
- **Hostile environment:** Subagent failure JSON is a routing signal, not a diagnostic — transient vs. permanent failures are indistinguishable; orphaned PR risk on Forge crash.
- **Automator:** Output contract is well-designed; no in-progress emissions mean CI can't detect hung runs.

**Headless potential:** headless-ready

### Script Opportunities

The skill has a strong scripting foundation — four Python scripts cover all deterministic operations and all have test coverage. Remaining opportunities are all Low severity, totaling an estimated 400–720 tokens per full run. The highest-value opportunity is a `manage-state.py` script that consolidates state file read/write and completion JSON construction (Findings 4 and 5 from script scanner), both because it saves tokens and because it creates a debuggable, inspectable state artifact. The PR state check (Finding 1) and PR list fallback (Finding 3) are worth adding if this skill runs at high volume. The diff-cover install check (Finding 2) is a trivial addition to the existing `check-coverage.py`.

**Estimated total token savings:** ~400–720 tokens per run

---

## Recommendations

1. **Extend the state file schema and add universal PR pre-check in Stage 2** — resolves 6 observations across the state-file-gap theme; eliminates orphaned-PR risk and makes crash-resume deterministic. Medium effort.

2. **Add `## Stage Complete When` checklists to Stages 1, 3, and 4; add re-entry anchor to Stage 2** — resolves 5 observations; low effort; each checklist is 3–5 bullet points following the existing Stage 5 pattern.

3. **Add explicit Gauntlet output check, Stage 5 already-merged PR fallback, and `failure_class` to subagent failure JSON** — resolves 4 observations; low-to-medium effort; three targeted prompt edits.

4. **Fix `{project-root}` assertion and update prepass scanner for `references/` path resolution** — resolves 3 observations; the assertion is a one-sentence SKILL.md edit; the scanner fix prevents misleading critical false positives on all future runs of this skill.

5. **Add `--coverage-xml-path` parameter and Gauntlet read-avoidance guard** — resolves 2 observations from the efficiency theme; closes the silent-failure trap for monorepo `--coverage-command` users and eliminates the 2K–8K token read risk at Stage 4.

6. **Create `manage-state.py` script for state file read/write and completion JSON** — absorbs ~160–360 tokens per run, creates a debuggable artifact, and consolidates all state mutation to one script. High standalone value.

7. **Add headless in-progress emissions at stage transitions** — one-sentence addition to SKILL.md headless contract; makes the skill production-grade for automated pipelines without touching terminal exit structure.
