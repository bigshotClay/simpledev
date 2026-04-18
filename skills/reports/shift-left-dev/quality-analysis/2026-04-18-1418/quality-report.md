# BMad Method · Quality Analysis: shift-left-dev

**Analyzed:** 2026-04-18T14:18:00Z | **Path:** /Users/clay/Development/simpledev/skills/shift-left-dev
**Interactive report:** quality-report.html

## Assessment

**Good** — `shift-left-dev` is a production-quality orchestration skill with sophisticated crash-resume engineering, rigorous headless/interactive dual-mode parity, and a well-ordered quality gate sequence. Its core loop architecture — contract→test→code gated by coverage and adversarial review before merge — is implemented with a level of detail and resilience that most orchestration skills don't approach. The primary gaps are structural: five bare `_bmad` path references need `{project-root}` prefixes, three stage files have ambiguous or missing progression conditions, and state management is the one area where the skill's resilience posture doesn't match the rest of its engineering.

---

## What's Broken

### Bare `_bmad` References Without `{project-root}` Prefix — SKILL.md lines 20, 27, 28

The config loading instruction and the `project-root` assertion error messages reference `_bmad/config.yaml` and `_bmad/config.user.yaml` as bare relative paths. The path-standards scanner flagged 5 instances (lines 20 ×2 and 27 ×2 and 28 ×1). An agent executing on a project where the working directory is not the project root will fail to find the config files, or silently read the wrong ones.

**Fix:** Prefix all `_bmad/` references with `{project-root}/`: `{project-root}/_bmad/config.yaml` and `{project-root}/_bmad/config.user.yaml`. Update the error message at line 28 to use `{project-root}/_bmad/config.yaml` as well.

---

## Opportunities

### 1. Progression Condition Gaps (high — 3 observations)

Three of five stage files have progression conditions that are missing, action-framed rather than state-asserting, or incomplete. `references/02-development.md` has no `## Stage Complete When` section at all — the only advancement signal is buried in body prose. `references/01-entry-gate.md` has a completion checklist but the final item is an action ("has been loaded") rather than a verifiable state. `references/04-review.md` has two branch checklists but omits the report-verification step, so an agent could check for a shadow file before confirming the review report was written.

Without anchored completion gates, agents executing under context compaction may advance stages before their conditions are met, skip the state-file write, or enter Stage 3 before a PR is confirmed open.

**Fix:** Add a `## Stage Complete When` block to `references/02-development.md` with four checkable conditions (Forge completed, PR open and number recorded, state file written, next stage loaded). Reword `references/01-entry-gate.md`'s final checklist item as a state assertion. Update `references/04-review.md`'s Pass branch checklist to include the report-verification step before the shadow-file check.

**Observations:**

- Missing `## Stage Complete When` section entirely — references/02-development.md (workflow-integrity, prompt-craft scanners)
- Completion checklist uses action statement not state assertion — references/01-entry-gate.md:37 (workflow-integrity scanner)
- Pass branch missing report-verification step before shadow check — references/04-review.md:56 (workflow-integrity scanner)

---

### 2. State Management Resilience (medium — 3 observations)

The state persistence mechanism is one of the skill's strongest features, but it has three related gaps that share a root cause: the LLM is responsible for reading, merging, and writing the state file JSON. This creates a partial-write risk (a process kill mid-write leaves a corrupt JSON file the next invocation can't parse), a field-mismerge risk (the agent must correctly track 9 state fields across stages), and a silent failure at Stage 5 where `{pr}` and `{coverage_pct}` are used in the completion summary with no instruction to restore them from the state file if context was lost.

A single atomic state-management script would resolve all three gaps while also reducing approximately 800 tokens of LLM state-tracking overhead per issue.

**Fix:** Create `scripts/state.py` with `read` and `write` subcommands that perform atomic file operations (write-then-rename pattern). Add a corruption guard: if the state file is present but unparseable, emit a clear error and halt rather than undefined behavior. Add an explicit state-restore instruction at the top of `references/05-merge-close.md`.

**Observations:**

- State file corruption (partial write) is unhandled — undefined behavior on next invocation (enhancement scanner)
- LLM handles state file read/write with field-merge risk across 9 fields — SKILL.md:51–59 (script-opportunities scanner)
- Stage 5 has no instruction to restore `{pr}` or `{coverage_pct}` from state file if context lost — references/05-merge-close.md (cohesion scanner)

---

### 3. Sentinel Role Under-Specified (medium — 3 observations)

The skill has three related gaps around Sentinel (`agent-shift-left`): the SKILL.md Overview frames Sentinel as an upstream-only dependency ("runs after Sentinel has produced..."), but Stage 3 actively invokes Sentinel mid-loop to expand test plans. The Entry Gate checks for `agent-dev` availability but never checks for Sentinel, so if Sentinel is unavailable the skill fails mid-loop after Forge has already done expensive work. Both Sentinel invocations (Stage 3 and Stage 4) also lack `ONLY return` constraints, meaning Sentinel may prepend explanatory prose before the expected JSON, creating parse risk.

**Fix:** Update the SKILL.md Overview to reflect Sentinel's dual role ("Sentinel authors the initial test plan and expands it during coverage-gap iterations"). Add a Sentinel availability check to `check-prerequisites.py` alongside the existing `agent-dev` check (soft warning, same pattern). Add "return ONLY the following JSON and nothing else — no prose, no explanation" to both Sentinel invocations at `references/03-coverage-gate.md:59` and `references/04-review.md:50`.

**Observations:**

- SKILL.md Overview misrepresents Sentinel as upstream-only — SKILL.md (cohesion scanner)
- No Sentinel availability check at Entry Gate — references/01-entry-gate.md (cohesion scanner)
- Both Sentinel briefs lack `ONLY return` constraint — references/03-coverage-gate.md:59 and references/04-review.md:50 (efficiency scanner)

---

### 4. Navigability and Discoverability Gaps (low — 4 observations)

Four low-severity writing and structure issues reduce navigability without affecting correctness. The `On Activation` section handles 7 areas (config, project-root, 7 arg definitions, headless guards, state init, auto-resume, state-write protocol) in an unbroken 43-line block — a resuming agent has to scan the whole section to find the auto-resume logic. The Stages table duplicates routing information that also appears as prose below it. The diff-cover tool constraint ("only for pytest-cov and jacoco") is buried mid-paragraph rather than surfaced as a bolded guard. The diff-cover bypass isn't mentioned in the Overview, so users see a "≥70%" invariant that is actually scoped to changed lines in legacy codebases.

**Fix:** Add three lightweight sub-headers to `On Activation` (`### Config & Project Root`, `### Arguments`, `### State & Resume`). Add a `Stage File` column to the Stages routing table and remove the redundant prose. Surface the diff-cover constraint as a bolded guard at the top of that block in `references/03-coverage-gate.md`. Add one sentence to the SKILL.md Overview clarifying that coverage is scoped to changed lines for legacy codebases.

**Observations:**

- `On Activation` is a 43-line unbroken procedural block — SKILL.md:19–61 (prompt-craft scanner)
- Stages table routing info duplicated in prose below — SKILL.md:73–74 (prompt-craft scanner)
- Diff-cover tool constraint buried mid-paragraph — references/03-coverage-gate.md:47 (prompt-craft scanner)
- Diff-cover bypass behavior not reflected in Overview invariant statement — SKILL.md (cohesion scanner)

---

## Strengths

**Crash-resume engineering.** The universal PR pre-check at Stage 2 entry (detecting an open PR before invoking Forge), state file persistence after every stage transition, the `--start-stage` override with interactive warning, and the `--abandon` escape hatch represent production-grade resilience thinking. Most orchestration skills omit this class of engineering entirely.

**Headless/interactive parity is exemplary.** Every failure branch in every stage consistently provides both a structured JSON emission and an interactive halt, with `exit_reason` codes and actionable recovery instructions. The formal `Headless Output Contract` section, in-progress emissions, and consistent error taxonomy are already CI-ready.

**Read-avoidance discipline.** Stage 4's explicit guard ("Do not read the design doc, test plan, or PR diff yourself before delegating") and the shadow-file verdict routing via `ls` rather than report content are the right pattern and they're enforced explicitly. No implicit read traps exist anywhere in the skill.

**Loop convergence architecture.** Both feedback loops (Stage 3 → Stage 2 on coverage gap, Stage 4 → Stage 2 on shadow findings) route through development with specific re-entry context. The loop cap with an operational halt (emitting the Gauntlet findings path and exact resume command) prevents infinite loops and gives engineers concrete recovery steps.

**Subagent failure classification.** The transient/permanent/unknown failure taxonomy in `Subagent Failure Handling` is notably more sophisticated than most orchestration skills — it gives CI operators meaningful diagnostic information rather than a generic failure.

**Fail-fast stage ordering.** Entry Gate (cheap validation) precedes Development (expensive subagent), Coverage Gate precedes Review (expensive Gauntlet). The ordering correctly minimizes wasted tokens on doomed workflows.

**Script delegation is excellent.** The four existing scripts (`check-prerequisites.py`, `check-coverage.py`, `parse-coverage-report.py`, `check-issue-closed.py`) cover the highest-cost deterministic operations correctly. No stage asks the agent to parse output formats, count items, or validate structure itself for the cases these scripts handle.

---

## Detailed Analysis

### Structure & Integrity

The skill has a complete stage file set with no missing or orphaned stages, a frontmatter name that matches the folder exactly, and correctly ordered required sections. The pre-pass confirms zero structural gaps. The three HIGH progression condition findings are the primary structural concern — they are not logic failures but framing issues that affect AI reliability, particularly after context compaction. The five bare `_bmad` path references in SKILL.md are the only hard-broken items.

Remaining findings not covered by themes: none.

### Craft & Writing Quality

SKILL.md is appropriately lean at 106 lines (~2,216 tokens) for a complex multi-stage orchestration workflow. Progressive disclosure is used correctly — all stage logic lives in `references/` where it belongs. All five reference files are self-contained with no back-references to SKILL.md. Variable naming is consistent across all files. The primary craft weakness is the unstructured `On Activation` section (covered in Theme 4) and the Stages table duplication. No token waste patterns were detected in the pre-pass.

**Overview quality:** appropriate | **Progressive disclosure:** good

Remaining findings not covered by themes:
- Stage routing prose below Stages table duplicates table content — SKILL.md:73–74

### Cohesion & Design

The skill achieves strong cohesion across all six dimensions assessed. Stage flow is logically ordered with no gaps or misplacements. The loop convergence mechanism is well-designed. External agent roles (Forge: implementation, Sentinel: test authoring, Gauntlet: adversarial review) are non-overlapping and clearly specified. Dependency ordering is enforced through stage loading sequence.

**Dimensions:**
- **Stage flow:** strong — clean 5-stage progression with well-designed feedback loops
- **Purpose alignment:** strong — loop invariant (≥70% coverage + no Medium+ Gauntlet findings) is enforced with no bypass paths
- **Complexity appropriateness:** strong — complexity is justified by the CI-automation use case
- **Gap & redundancy:** moderate — Sentinel availability gap, Stage 5 state restore gap, `--abandon` silent PR gap
- **Dependency graph:** strong — clean sequential dependencies, all handoffs explicit
- **External integration:** strong — read-avoidance guard, structured briefs, failure classification

Remaining finding not covered by themes:
- `--abandon` silently discards open PR number without notifying user — SKILL.md (cohesion scanner)
- No test plan content validation at Entry Gate (zero-case stub passes) — references/01-entry-gate.md (cohesion scanner)

### Execution Efficiency

The skill has strong efficiency discipline: parallel config load at startup, read-avoidance guard in Stage 4, shadow-file verdict via `ls` rather than content read, fail-fast stage ordering, state persistence for crash-resume. The pre-pass dependency graph found no structural parallelization issues. The two actionable efficiency findings are the missing `ONLY return` constraints on Sentinel briefs (covered in Theme 3) and the Stage 5 sequential CI/issue-closed checks.

Remaining finding not covered by themes:
- Stage 5 post-merge CI check and issue-closed check are sequential when both could be batched in one parallel message — references/05-merge-close.md:30–39 (efficiency scanner)

### User Experience

The skill is headless-ready with a well-implemented `--headless` path, structured JSON contract, in-progress emissions, and error taxonomy. The interactive path is considerate — soft warnings don't hard-stop first-timers at Entry Gate. The primary friction points are oriented toward new users (no pre-flight orientation before prerequisites validation) and CI automators (no timeout bound, no `--output-file` flag for terminal JSON).

**Journeys:**

- **First-timer:** Immediately hits config reads and prerequisite validation with no "what you need before starting" orientation. Entry Gate soft warnings are considerate, but a first-timer who doesn't know what `planning/designs/` is gets a halt pointing to other agents without context on why.
- **Expert:** `--headless --issue N` is well-supported. Minor friction: skipping Stage 1 requires knowing that Stage 1 = Entry Gate; no `--dry-run` / `--check-only` mode to validate prerequisites without invoking Forge.
- **Confused user:** Error messages correctly point to next steps (`agent-architect`, `agent-shift-left`), better than a generic failure. No disambiguation before diving in.
- **Edge-case (exotic stack):** Monorepo or custom test runner hits "language undetected" halt in Stage 3. In interactive mode, user is asked for the coverage command with no guidance on how to find it.
- **Hostile environment:** State file corruption from partial writes is unhandled (covered in Theme 2). Stage 4 shadow check has a silent false-positive risk when `planning/shadows/` directory doesn't exist (directory-not-found vs. empty are indistinguishable from `ls`).
- **Automator (CI pipeline):** Excellent headless support. Two gaps: no `--timeout-minutes` flag means a hanging Gauntlet blocks CI indefinitely; all output (in-progress + terminal) goes to stdout mixed together without an `--output-file` option.

**Autonomous potential:** headless-ready — the skill already has a well-implemented headless path with complete structured output; two small additions (`--timeout-minutes`, `--output-file`) would complete the CI integration story.

Remaining findings not covered by themes:
- No pre-flight orientation for new users before prerequisite validation — SKILL.md / references/01-entry-gate.md (enhancement scanner)
- Stage 4 shadow check indistinguishable from directory-not-found — references/04-review.md (enhancement scanner)
- No `--timeout-minutes` CI timeout bound — SKILL.md (enhancement scanner)
- No `--output-file` for terminal JSON in headless mode — SKILL.md (enhancement scanner)

### Script Opportunities

The skill's four existing scripts cover the highest-cost deterministic operations correctly. Three additional script candidates remain: a `check-pr-state.py` for Stage 2 PR detection (~525 tokens saved over a 3-loop run), a `check-gauntlet-artifacts.py` for Stage 4 routing (~375 tokens), and `state.py` for atomic state file management (~900 tokens, plus reliability). Together these represent approximately 1,870 tokens of deterministic work per issue currently delegated to the LLM. The state management script has the strongest reliability argument (covered in Theme 2) beyond just token savings.

The scripts scanner found 4 medium findings for `uv not found on PATH — cannot run ruff for Python linting`. These are scanner environment issues, not script quality issues — the scripts themselves passed linting (0 lint issues found in 4 files).

**Estimated total token savings from new scripts:** ~1,870 tokens/issue (~18,700 tokens for a 10-issue sprint)

---

## Recommendations

1. **Fix bare `_bmad` path references in SKILL.md** (resolves 5 findings — the only hard-broken items) — *effort: low*
2. **Add `## Stage Complete When` to `references/02-development.md` and tighten progression conditions in `01-entry-gate.md` and `04-review.md`** (resolves 3 high-severity structural findings, highest reliability impact) — *effort: low*
3. **Create `scripts/state.py` with atomic read/write and corruption guard** (resolves 3 findings spanning state corruption risk, LLM field-merge risk, Stage 5 context loss; ~900 token savings) — *effort: medium*
4. **Add Sentinel availability check and `ONLY return` constraints to both Sentinel briefs** (resolves 3 medium findings; prevents parse failures on Sentinel responses) — *effort: low*
5. **Update SKILL.md Overview for Sentinel's dual role and diff-cover scoping; add sub-headers to `On Activation`** (resolves 4 low-severity navigability findings) — *effort: low*
6. **Add `check-pr-state.py` and `check-gauntlet-artifacts.py` scripts** (resolves 2 script-opportunity findings; ~900 combined token savings) — *effort: medium*
7. **Add `--timeout-minutes` flag and `--output-file` flag** (completes CI integration story; no structural change needed) — *effort: medium*
