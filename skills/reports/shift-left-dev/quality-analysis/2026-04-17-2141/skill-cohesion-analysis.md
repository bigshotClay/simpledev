# Skill Cohesion Analysis: shift-left-dev

**Scan date:** 2026-04-17
**Skill path:** `skills/shift-left-dev`
**Scanner:** SkillCohesionBot

---

## Assessment

`shift-left-dev` is a tightly cohesive orchestration skill with a clear, well-enforced loop invariant (≥70% coverage + Gauntlet clean before merge). The five stages form a logical, linear progression with two well-defined feedback loops, and the skill's stated purpose — full TDD development loop from pre-flight to merged PR — is genuinely delivered by the stages. The main cohesion risks are minor: a hardcoded user reference in the final stage, some implicit assumptions around loop-termination safety, and a small gap in error-path guidance when the coverage script cannot detect the project language.

---

## Cohesion Dimensions

### 1. Stage Flow Coherence — **Strong**

The stage sequence (gate → implement → cover → review → merge) maps perfectly to the natural TDD lifecycle. Earlier stages produce exactly what later stages need: the Entry Gate validates that design and test-plan artifacts exist before Forge is ever invoked; the Coverage Gate runs before the Gauntlet, so the Gauntlet isn't reviewing under-tested code; and Merge & Close can only be reached after both gates are clear. Loop-back paths are explicit and carry the necessary context forward (re-entry reason, updated test plan, PR number). There are no dead-end stages and no ambiguous entry points.

One minor note: the SKILL.md table uses `0{n}` notation (e.g., `references/0{n}-*.md`) to describe the file-loading pattern, which is readable but mixes template syntax with literal filenames. This is a documentation clarity issue, not a flow issue.

### 2. Purpose Alignment — **Strong**

SKILL.md's stated purpose — "orchestrates the complete TDD development loop… from pre-flight validation through contract→test→code implementation, coverage gating, adversarial review, and final merge" — is fully honored by the stage set. Every promised step has a corresponding stage file. The design principle "contracts first, then tests, then code" is explicitly stated in `02-development.md` as a non-optional workflow contract, and Forge is briefed accordingly.

One alignment concern: the final stage (`05-merge-close.md`) ends with `Inform Clay that issue {n} is complete`. This is a hardcoded user name in a skill that otherwise treats the project and issue as parameterized. The Overview and all other stages are persona-neutral. This creates a latent misalignment — the skill claims to be a reusable dev loop but has a user-specific instruction embedded in the terminal step.

### 3. Complexity Appropriateness — **Strong**

Five stages for an end-to-end TDD loop is exactly right. The branching logic (two feedback loops: one for coverage, one for review findings) matches the actual decision space without over-engineering. The skill delegates implementation detail to specialized agents (Forge, Sentinel, Gauntlet) rather than encoding it inline, keeping each stage prompt lean and focused. A more complex branch structure would be justified if the skill also handled partial-coverage exemptions or severity-tiered Gauntlet routing, but those would be enhancements, not corrections.

### 4. Gap and Redundancy Detection — **Moderate**

The five stages cover the core flow well. No overlapping stages were identified. However, a few gaps are worth flagging:

**Gap 1 (Medium): No loop-termination safeguard.** The workflow can loop from Stage 4 → Stage 2 → Stage 3 → Stage 4 indefinitely if the Gauntlet keeps surfacing Medium+ findings after each Sentinel update. There is no defined maximum iteration count, no escalation path, and no guidance on what to do if coverage or review never converges. A real dev loop needs a circuit breaker.

**Gap 2 (Low): Coverage script failure path is thin.** `03-coverage-gate.md` instructs the executor to follow the script's `install_command` if the tool isn't installed, but does not handle the exit code 1 case (language undetected). The script outputs a clear error JSON, but the stage provides no routing instruction for that case. The executor is left to improvise.

**Gap 3 (Low): No explicit PR creation step in Stage 2.** Stage 2 (Development) briefs Forge to produce an open PR but does not itself validate or verify that the PR is actually open before handing to Stage 3. If Forge fails silently or produces a draft PR, Stage 3 proceeds anyway. A brief "confirm PR is open and non-draft" check would close this.

**Gap 4 (Suggestion): No artifact cleanup or rollback path.** If the Entry Gate fails mid-run (e.g., the issue is closed between iterations), there is no guidance on what happens to an already-open PR or any partially-updated test plans. Low-risk in practice, but worth acknowledging in a production workflow.

### 5. Dependency Graph Logic — **Strong**

The skill uses narrative sequencing (load next stage file) rather than formal `after`/`before`/`is-required` declarations in frontmatter — likely by design, as this is an orchestration-level skill rather than a parallel-execution pipeline. Given that constraint, the sequencing logic is correct: no stage attempts to use an artifact that a prior stage hasn't produced, and loop-backs carry all required context. There are no circular dependencies.

The one dependency worth noting: Stage 4 (Review) calls both the Gauntlet and Sentinel sequentially. The Gauntlet produces the shadow patch; Sentinel consumes it. This producer→consumer relationship is correctly sequenced within the stage description.

### 6. External Skill Integration Coherence — **Strong**

The three external agents (Forge / `agent-dev`, Sentinel / `agent-shift-left`, Gauntlet / `agent-code-review-gauntlet`) are each invoked at exactly the right point in the flow, with clear, specific briefs. The skill doesn't assume any of them are running passively — each invocation is explicit and carries the inputs those agents need. Sentinel is invoked in two different modes (coverage gap and shadow findings), and both usages pass distinct, correct context. The skill can also function standalone if any of the agents are unavailable — it would halt at the relevant invocation point with a clear failure rather than silently producing bad output.

---

## Key Findings

### F1 — Hardcoded User Reference in Terminal Stage
**Severity:** Medium
**Affected area:** `references/05-merge-close.md`, final line
**What's wrong:** `Inform Clay that issue {n} is complete and ready for the next issue.` embeds a specific user name in a skill that is otherwise fully parameterized. Any other developer using this workflow will see their completion notification addressed to someone else.
**How to improve:** Replace `Clay` with `the user` or a config-driven variable such as `{config.owner_name}` loaded from `_bmad/config.yaml`.

### F2 — No Loop-Termination Safeguard
**Severity:** Medium
**Affected area:** Stage flow (Stages 2–4 loop)
**What's wrong:** The coverage-gap and shadow-findings loops have no defined exit condition beyond convergence. In adversarial conditions (e.g., a flaky test suite or a Gauntlet configuration that flags the same pattern repeatedly), the workflow has no circuit breaker, no maximum iteration count, and no escalation path.
**How to improve:** Add a loop iteration counter to the re-entry context. After N iterations (e.g., 3), halt with a diagnostic message rather than looping again. Document the escalation path (e.g., "Flag to the user for manual review").

### F3 — Coverage Script Undetected-Language Path Unhandled
**Severity:** Low
**Affected area:** `references/03-coverage-gate.md`
**What's wrong:** The stage handles exit code 0 (tool found, may need install) but does not address exit code 1 (language undetected). The `check-coverage.py` script returns a structured error with a `suggestion` field in this case, but the stage gives no routing instruction.
**How to improve:** Add a short paragraph: "If the script exits with code 1 (language undetected), halt and report the undetected project type. Ask the user to manually specify the coverage tool and update `scripts/check-coverage.py` accordingly."

### F4 — PR Existence Not Verified Before Coverage Gate
**Severity:** Low
**Affected area:** `references/02-development.md` → `references/03-coverage-gate.md` handoff
**What's wrong:** Stage 2 instructs the executor to "load `references/03-coverage-gate.md`" once Forge "has a PR open," but there is no explicit verification step. The executor relies on Forge's implicit signal.
**How to improve:** Add a one-line check before loading Stage 3: `gh pr view --json state,isDraft` — confirm state is `OPEN` and `isDraft` is false.

### F5 — `0{n}` Stage-Loading Notation Could Mislead
**Severity:** Low (documentation)
**Affected area:** `SKILL.md`, "On Activation" / "Stages" section
**What's wrong:** `Load references/0{n}-*.md` uses `{n}` as a stage index, but `{n}` is already used throughout the skill to mean the GitHub issue number. The context makes the distinction clear on careful reading, but a new reader or an LLM executor scanning quickly could misinterpret the glob.
**How to improve:** Use an unambiguous variable such as `{stage}` or simply spell out the full filenames in the table (the table already lists them).

---

## Strengths

**Invariant-first design.** The loop invariant is stated at the top of SKILL.md and is faithfully enforced by the stage structure. This is the right way to design a quality-gated loop — the constraint is visible, not buried in stage logic.

**Precise agent briefs.** Each external agent invocation includes exactly the inputs that agent needs, no more. Stage 2's re-entry brief is especially well-designed: it explicitly distinguishes a fresh start from a loop iteration and tells Forge which mode to use.

**Self-contained coverage detection.** The `check-coverage.py` script is a clean, well-tested polyglot detector. Having it as a bundled script rather than an instruction to "figure out the right command" is a meaningful reliability improvement. The accompanying test suite (`tests/test_check-coverage.py`) tests all major language paths, including the failure cases.

**Halt-early gate.** Stage 1 halts with specific, actionable error messages rather than proceeding with missing artifacts. This is the correct behavior for a precondition gate and prevents wasted execution against an incomplete setup.

**Clean separation of concerns.** The skill is a pure orchestrator — it holds no implementation logic itself. All code, test, and review logic lives in the delegated agents. This makes the skill readable, maintainable, and easy to upgrade one agent at a time.

---

## Creative Suggestions

**Suggestion A — Config-driven coverage threshold.**
The 70% threshold is hardcoded in SKILL.md and referenced in Stage 3. Consider making it a `_bmad/config.yaml` key (e.g., `coverage_threshold: 70`). This would allow projects with stricter or looser standards to use the skill without modifying its source files.

**Suggestion B — Summary handoff document per loop iteration.**
When looping back to Stage 2, the skill passes re-entry reason and PR number as prose context. A lightweight structured artifact (e.g., a one-page `planning/loop-state/issue-{n}-iteration-{k}.md`) would create an audit trail of why the loop ran multiple times, what Sentinel changed each time, and what the Gauntlet found. This also feeds directly into post-mortems and workflow tuning.

**Suggestion C — Gauntlet severity routing tiers.**
Currently, any Medium+ finding triggers a full Sentinel update and loop restart. A possible refinement: Low findings are noted but don't block; Medium findings trigger Sentinel; High/Critical findings halt immediately for human review rather than attempting another automated loop. This mirrors how most real PR review policies work and would reduce unnecessary loop iterations for single High-severity architectural issues that Sentinel can't fix via test plan updates.

**Suggestion D — Post-merge telemetry stage.**
The skill ends at merge. A lightweight optional Stage 6 — "Observe" — could record iteration count, final coverage %, Gauntlet finding counts per severity, and time-to-merge to a project-level metrics log. Over many issues, this data would let Clay tune the skill's thresholds and agent briefs based on actual loop behavior.
