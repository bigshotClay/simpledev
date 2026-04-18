# Skill Cohesion Analysis: shift-left-dev

**Analyzed:** 2026-04-18
**Skill path:** `skills/shift-left-dev`
**Scanner:** SkillCohesionBot

---

## Assessment

`shift-left-dev` is a highly cohesive, purpose-built orchestration skill. Its five stages follow the TDD development loop with clear logical progression, the quality gates are consistently enforced, and the loop-back mechanism with explicit re-entry reasons is well-designed. The skill does exactly what it says — no more, no less — with negligible misalignment between its stated design principles and actual execution instructions. This is a mature, production-grade workflow.

---

## Cohesion Dimensions

### Stage Flow Coherence — Strong

The stage sequence is natural and defensible: validate prerequisites → implement → measure coverage → review → merge. No stage is orphaned. Each stage produces what the next stage needs: Stage 1 confirms artifacts exist, Stage 2 produces a PR, Stage 3 produces a coverage verdict and optionally an updated test plan, Stage 4 produces a Gauntlet verdict and optionally a shadow patch, Stage 5 closes the loop. Loop-back paths (Stage 3 → 2 via Sentinel, Stage 4 → 2 via Sentinel) are both logically sound and fully specified.

The one minor gap: Stage 4's "shadow branch" instructs Sentinel to address shadow findings, but the re-entry reason written to state (`shadow_findings`) provides less diagnostic context than the coverage-gap re-entry reason (which includes actual coverage percentage and cases added). Forge re-enters with less signal than it could.

### Purpose Alignment — Strong

The SKILL.md overview promises "contract→test→code implementation, coverage gating, adversarial review, and final merge" — all five stages deliver exactly that. The Identity section declares "never writes code or tests directly," and no stage instruction contradicts this; every implementation task is delegated to Forge or Sentinel. The communication style guidelines (terse headers, JSON-only in headless mode) are carried through consistently in all five stage files.

One design-rationale check worth noting: Stage 4's **Read-avoidance guard** ("Do not read the design doc, test plan, or PR diff yourself before delegating") is an explicit principle correctly stated in the stage instructions. This is well-enforced. A similar explicit guard does not appear in Stage 2 for the Architect refresh path (`--refresh-design`), but the delegation is implied; this is low severity.

### Complexity Appropriateness — Strong

Five stages for a full TDD + CI gate + adversarial review loop is appropriate. The branching complexity (linear forward, two loop-back paths) matches the actual decision space. The headless/interactive dual-mode adds necessary complexity for automation use cases and is well-contained in a dedicated HEADLESS-SPEC.md. The script library (`check-prerequisites.py`, `check-coverage.py`, `parse-coverage-report.py`, `diff-cover-check.py`, `gauntlet-verify.py`, `state.py`, `stage2-pre-check.py`, `pr-merge-verify.py`, `check-issue-closed.py`) is substantial but justified — each script maps to a discrete verification action. No stage feels over-engineered or under-specified.

### Completeness — Strong (with one notable gap)

The core flow is complete. All major process milestones are covered: prerequisites, implementation, coverage, review, merge. Error handling is thorough in every stage, including failure class classification. State persistence is addressed before every halt path, which is a sophisticated and correct design decision.

**Notable gap (medium):** There is no explicit handling of a concurrent-edit conflict or rebase requirement in Stage 2 when looping back. If the base branch advances during a multi-loop issue and the feature branch diverges, Forge is briefed to `resume-from-update` but is not instructed to rebase or resolve conflicts. A long-running issue that loops multiple times could silently accumulate merge conflicts that only surface at Stage 5.

**Minor gap (low):** Stage 5 writes a completion summary JSON but does not instruct the agent to delete the state file in headless mode. SKILL.md's "On successful completion (Stage 5), delete this file" instruction appears only in the SKILL.md On Activation section, not echoed in Stage 5's execution block. An agent following only the stage file could miss this cleanup.

### Redundancy — Strong

No meaningful redundancy detected. The Context Guard pattern (present in Stages 2, 3, 4, 5) is repeated boilerplate but is intentional and necessary given that each stage can be re-entered from a resume. The "Stage Complete When" checklists are consistent in structure and appropriately scoped. The parallel tool call instruction appears in both SKILL.md (config reads on activation) and Stage 5 (post-merge checks) — both are correct use cases, not duplication.

### Dependency Graph Logic — Strong

Dependencies flow cleanly: each stage declares what it needs from prior stages via the Context Guard pattern and writes state before transitioning. The `is-required` concept is implicit (the state file is always the intermediary), so there are no orphaned dependencies. One structural observation: Stage 2's Universal PR pre-check (`stage2-pre-check.py`) is an implied dependency on `gh` CLI availability — this is guarded with a transient failure class and recovery instructions, which is the right approach.

The only dependency that lacks an explicit guard: Stage 3's diff-cover check depends on `{coverage_xml_path}` being correctly resolved, but there is no validation that the file actually exists before passing it to `diff-cover-check.py`. The script presumably handles this, but the stage instructions don't surface a human-readable error for a missing XML file path in interactive mode.

### External Skill Integration Coherence — Strong

Three external skills are coordinated: `agent-dev` (Forge), `agent-shift-left` (Sentinel), and `agent-code-review-gauntlet` (the Gauntlet). The integration pattern is consistent:
- Each is invoked with a specific brief
- Each produces declared artifacts at declared paths
- The conductor (shift-left-dev) verifies output via scripts rather than by reading artifacts itself
- Failure paths are covered for all three with failure class classification

Notably, Sentinel is invoked in two distinct modes: coverage gap (Stage 3) and shadow-findings update (Stage 4). Both modes instruct Sentinel to return a specific JSON schema. This is well-designed — Sentinel's dual role is documented in SKILL.md and honored in execution.

The `agent-architect` integration via `--refresh-design` is the least fully specified external integration. Its output path is assumed (`issue-{n}-design.md`) but not verified by a script before Stage 2 proceeds.

---

## Key Findings

### Medium — Loop-Back Without Rebase Guard

**Area:** Stage 2 re-entry path  
**What's wrong:** When a loop-back to Stage 2 occurs (coverage gap or shadow findings), Forge is briefed to `resume-from-update`, but no instruction handles the case where the base branch has advanced since the feature branch was created. On a multi-loop issue spanning hours, the branch may require a rebase. The current instructions silently allow Forge to push to a diverged branch, which may fail at Stage 5 or produce a confusing merge commit.  
**How to improve:** Add a rebase check step in Stage 2 before re-invoking Forge on loop iterations: run `gh pr view {pr} --json mergeable` and if `mergeable` is `CONFLICTING`, either instruct Forge to rebase or halt with a descriptive message.

### Low — State File Deletion Not Surfaced in Stage 5

**Area:** Stage 5 execution  
**What's wrong:** SKILL.md says "On successful completion (Stage 5), delete this file" (referring to the state file). Stage 5's execution block does not include this step — it writes a completion summary JSON but says nothing about deleting the state file. An agent following Stage 5 in isolation (after a resume) could complete successfully without cleaning up.  
**How to improve:** Add an explicit step in Stage 5's execution block: "Delete the state file: `rm {project-root}/planning/.shift-left-state-{n}.json`" — ideally as the last action before the interactive completion narrative, so failure is surfaced without leaving orphaned state.

### Low — Shadow Re-Entry Reason Lacks Structured Data

**Area:** Stage 4 → Stage 2 loop-back  
**What's wrong:** The coverage-gap re-entry reason includes concrete metrics (`Coverage gap — {X}% coverage, needed ≥{coverage_threshold}%, {cases_added} test cases added`). The shadow-findings re-entry reason is less structured: `"Shadow findings — {shadows_addressed} Medium+ issues from Gauntlet review on {date}."` The loop history records `tests_added: null` for shadow loops, so there is no way to compare loop efficiency between coverage-gap and shadow-findings loops.  
**How to improve:** Include a `severity_breakdown` or at minimum a list of shadow finding categories in the re-entry reason string, and consider adding a `shadow_cases_added` field to the loop history object for shadow loops.

### Low — Architect Refresh Output Not Verified

**Area:** `--refresh-design` path in Stage 2  
**What's wrong:** When `--refresh-design` invokes `agent-architect`, the stage instructions do not verify that `issue-{n}-design.md` was actually updated before proceeding. If the Architect fails silently or writes to an unexpected path, Stage 2 proceeds with the stale design.  
**How to improve:** After invoking `agent-architect`, check that `planning/designs/issue-{n}-design.md` has a modification timestamp newer than the state file's last write. The existing `check-prerequisites.py` already validates the design file's existence — a `--check-design-freshness` flag could serve this purpose.

### Suggestion — Loop History Should Track Stage 3 Diff-Cover Mode

**Area:** State file / loop history  
**What's wrong (suggestion):** The loop history records `coverage_pct` but not whether that coverage was measured against full project or diff-cover scope. This makes post-mortems ambiguous: a 65% full-project coverage that passed via diff-cover looks identical in history to a 72% project-wide pass.  
**How to improve:** Add a `coverage_scope: "full"|"diff"` field to each loop history entry. `gauntlet-verify.py` would not need changes — this can be set in the Stage 3 routing logic before writing state.

### Suggestion — Headless Mode Lacks a Heartbeat for Stage 4

**Area:** HEADLESS-SPEC.md / Stage 4  
**What's noted:** HEADLESS-SPEC.md specifies substep heartbeats for Stages 2 and 3 but not Stage 4. The Gauntlet is likely the longest-running subagent call in the workflow, yet headless callers receive no progress signal between the Stage 4 `in_progress` emission and the terminal exit. For automated pipelines with timeouts, this is a blind spot.  
**How to improve:** Add Stage 4 substep heartbeats to HEADLESS-SPEC.md: `gauntlet_invoked` (before delegation) and `gauntlet_complete` (after delegation, before routing). Emit these from Stage 4 as with the existing Stage 2/3 patterns.

### Suggestion — `--dry-run` Flag for Pre-flight Inspection

**Area:** SKILL.md arguments  
**What's noted:** The skill has no way to validate the environment without beginning Stage 2 delegation. A `--dry-run` flag (or `--check-only`) that runs Stage 1 and reports prerequisites without proceeding would be useful for CI pre-checks and onboarding.  
**How to improve:** Add `--dry-run` as an argument that runs `check-prerequisites.py` and exits with a structured JSON summary (`{"status": "pass|fail", "checks": [...]}`) without loading Stage 2. This requires only a routing change in SKILL.md's On Activation section.

---

## Strengths

**State-first failure handling.** Every halt and loop-back path writes state before emitting its exit. This is consistently applied across all five stages and is the right design — it means any resume from any failure is safe and deterministic.

**Failure class taxonomy.** The `transient|permanent|unknown` classification on every subagent failure is sophisticated and directly useful to headless callers making retry decisions. Most workflow skills omit this entirely.

**Read-avoidance guard in Stage 4.** Explicitly instructing the conductor NOT to read design docs or PR diffs before delegating to the Gauntlet is a well-considered token conservation and role-separation principle. It's stated clearly and not contradicted anywhere.

**Dual Sentinel integration.** Using Sentinel in two distinct modes (coverage expansion and shadow-findings update) with different return schemas, both clearly specified, is a clean design. It avoids creating a second agent for a closely related responsibility and keeps the agent roster minimal.

**Loop history and convergence summary.** The `{loop_history}` array with per-loop metadata, propagated through every terminal exit, gives headless callers and post-mortems complete visibility into convergence behavior. Combined with the loop cap and its structured exit, this makes the workflow's iterative behavior transparent and debuggable.

**Context Guards.** Every non-entry stage opens with a Context Guard that restores state from disk if in-context variables are missing. This is defensive programming applied correctly — it handles crash-resume, stage skips, and fresh re-entry uniformly without requiring the conductor to track where state came from.

**Script delegation over in-prompt logic.** Complex checks (prerequisites, coverage detection, diff-cover scoping, Gauntlet verification, PR merge verification, issue-closed state) are all offloaded to Python scripts rather than expressed as in-prompt conditional logic. This reduces prompt complexity, enables independent testing of the scripts, and produces machine-readable outputs that drive routing cleanly.
