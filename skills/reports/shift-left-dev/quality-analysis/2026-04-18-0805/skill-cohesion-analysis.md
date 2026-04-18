# Skill Cohesion Analysis: shift-left-dev

**Scan Date:** 2026-04-18  
**Scanner:** SkillCohesionBot  
**Skill Path:** `skills/shift-left-dev/`

---

## Assessment

`shift-left-dev` is a tightly-scoped orchestration skill that delivers on exactly what it promises: a supervised TDD loop from prerequisite validation through PR merge. The five-stage structure is logical and complete, the loop invariant is clearly defined, and the external agent delegation model is explicit without being fragile. This is a coherent, well-designed workflow with only a handful of gaps worth addressing.

---

## Cohesion Dimensions

### 1. Stage Flow Coherence — **Strong**

The stage sequence is textbook TDD: validate → build → measure → review → ship. Each stage produces something concrete that the next stage consumes — the design + test plan feed Stage 2, the PR number feeds Stages 3–5, coverage data feeds Sentinel's brief, and the shadow file drives Stage 4's routing decision. Entry points are unambiguous (On Activation in SKILL.md, then the stage-file chain). No dead-end stages exist. The loop-back paths (Stage 3 → Stage 2, Stage 4 → Stage 2) are explicitly wired with the right context carried forward.

One minor note: Stage 4's routing signal ("check for shadow file existence") is pragmatic and clever — it avoids parsing a report — but it creates a silent assumption that no shadow file means no Medium+ findings. This is fine as long as the Gauntlet's contract is enforced elsewhere.

### 2. Purpose Alignment — **Strong**

The declared purpose ("orchestrates the complete TDD development loop — from pre-flight validation through contract→test→code implementation, coverage gating, adversarial review, and final merge") maps perfectly to the five stages. Stage 2 enforces the contracts-first order. The loop invariant (≥70% coverage, nothing above Low severity) is stated in SKILL.md and gates at Stages 3 and 4 respectively. The description in the frontmatter accurately reflects what a user will experience.

One tension worth noting: SKILL.md says "Workflow position: Runs after the Architect has produced the design and Sentinel has produced the test plan." But Stage 1 only checks for these files — it doesn't actually invoke those agents. The check-prerequisites.py script does the validation, but there's no recovery path that calls Architect or Sentinel proactively. Stage 1 tells the user to run those agents manually. This is a design choice, not a bug, but it creates a seam where the "complete" loop is actually entry-gated on work outside its control.

### 3. Complexity Appropriateness — **Strong**

Five stages for a TDD-to-merge development loop is appropriate. The workflow is inherently multi-step: validate → code → measure → review → ship. The branching (loop-backs from Stage 3 and Stage 4) matches the actual decision space. The loop cap at 3 iterations prevents runaway loops. The `--start-stage` flag makes the complexity manageable for recovery scenarios. Nothing here is over-engineered.

### 4. Gap & Redundancy Detection — **Moderate**

**Gaps found:**

- **No explicit test plan validation in Stage 2.** Stage 2 delivers the test plan to Forge and instructs contracts → tests → code order, but there's no check that Forge actually followed the order. If Forge writes code before tests, the loop invariant is technically violated without detection. The coverage gate (Stage 3) would eventually catch code without tests, but the TDD discipline itself isn't gated.

- **No post-merge validation.** Stage 5 merges the PR and closes the issue but has no step to verify the merge actually landed on the base branch cleanly (e.g., CI passed post-merge). The `gh pr merge` command may succeed while CI still fails on main. A `gh run watch` or a brief CI status check after merge would complete the loop.

- **No state-file cleanup on partial halts.** SKILL.md says the state file is deleted on successful Stage 5 completion. But on loop-cap halt, the state file is written and left for resume — that's intentional. However, there's no guidance on cleaning up the state file if the user decides to abandon an issue entirely (not resume). This is a low-priority operational gap but can leave stale state files.

- **Missing `coverage_achieved` population path.** Stage 5 writes a completion JSON that includes `"coverage_achieved": "{X}%"`. The `{X}%` must come from Stage 3's coverage run. But SKILL.md's state file schema (`{"issue", "stage", "loop_count", "pr", "last_re_entry_reason", "updated_at"}`) does not include `coverage_pct`. If the workflow loops and Stage 3 runs multiple times, the most recent value is in working memory — which is reliable in a single session but could be lost on a crash-resume scenario that restores from the state file.

**Redundancies found:**

- None significant. Stage 3 delegates to Sentinel and Stage 4 delegates to Sentinel via different capabilities (`add test cases` vs `update-from-shadows`). These look overlapping at first glance but are genuinely distinct operations on the test plan.

### 5. Dependency Graph Logic — **Strong**

Dependencies are sequential and correct: Stage 1 → 2 → 3 → 4 → 5, with back-edges 3 → 2 and 4 → 2 explicitly handled. There are no circular dependencies. The dependency on the design file and test plan is front-loaded to Stage 1, preventing later-stage failures. The Gauntlet's dependency on the PR diff is handled by Stage 4 explicitly passing the PR reference. The only ordering concern is covered above (coverage_pct not persisted in state file across crash-resume).

### 6. External Skill Integration Coherence — **Strong**

Three external agents are used: `agent-dev` (Forge), `agent-shift-left` (Sentinel), and `agent-code-review-gauntlet` (Gauntlet). Each is invoked at exactly the right stage for its capability. The integration points are well-specified: Forge gets issue, design, and test plan; Sentinel gets coverage gaps or shadow file; the Gauntlet gets issue, design, test plan, and PR diff. Return contracts are specified for Sentinel (`{"status": "done", "test_plan_path": "...", "cases_added": N}`). Subagent failure handling is covered in SKILL.md with specific halted/failed JSON structures.

One gap: the Gauntlet's return contract is not explicitly defined. Stage 4 checks for shadow file existence as a proxy, which works, but if the Gauntlet crashes before writing any file, the stage has no explicit detection path — it would fall into the generic subagent failure handler in SKILL.md only if the invocation itself fails, not if the Gauntlet runs but produces no output.

---

## Key Findings

| # | Severity | Area | Finding | Recommendation |
|---|----------|------|---------|----------------|
| 1 | Low | Stage 5 | Post-merge CI status not checked. The PR can be "merged" while main's CI is red. | Add a `gh run list --branch main --limit 1` check after merge; halt with advisory if CI is failing. |
| 2 | Low | Stage 3 → Stage 5 | `coverage_achieved` is in-memory but not persisted in the state file. A crash between Stage 3 and Stage 5 loses this value. | Add `coverage_pct` to the state file schema so Stage 5 can retrieve it on resume. |
| 3 | Low | Stage 4 | Gauntlet return contract is implicit (shadow file as proxy). If the Gauntlet runs but produces no artifacts, the failure is silent. | Document the Gauntlet's expected output contract explicitly in Stage 4, and add a check: if the Gauntlet invocation completes but neither a review report nor a shadow file is present, treat as subagent failure. |
| 4 | Low | Stage 1 | No proactive invocation of Architect or Sentinel on missing prerequisites. Users must know to run those agents manually and rerun. | Advisory only: this is a valid design choice. Consider adding explicit "next step" guidance for each missing artifact in interactive mode (Stage 1 already does this for check messages — the guidance is good). No change required unless the workflow is intended to be fully autonomous. |
| 5 | Suggestion | SKILL.md | State file stale on abandoned issues. | Add a note in SKILL.md or a `--abandon` flag that deletes the state file for an issue without resuming it. |
| 6 | Suggestion | Stage 2 | No TDD discipline gate. Forge could technically write code before tests and the loop wouldn't detect it until Stage 3 (coverage) — and even then only indirectly. | Consider adding a lightweight validation step before leaving Stage 2: check that test files were committed before implementation files in the PR diff. This enforces the stated "contracts first" invariant structurally, not just via instruction. |
| 7 | Suggestion | Stage 3 | diff-cover support is limited to pytest-cov and jacoco. Go, Ruby, and custom tools fall back to overall coverage, which can unfairly penalize legacy codebases. | Consider expanding the diff-cover equivalence to other languages using language-specific tools (e.g., `gocov` + a custom differ), or documenting the limitation explicitly so users know to use `--coverage-threshold` to compensate. |

---

## Strengths

- **Loop invariant is crisp and enforceable.** The two exit conditions (≥70% coverage, no Medium+ Gauntlet findings) are binary and checkable without interpretation. This is excellent workflow design.
- **Headless/interactive mode parity.** Every exit point has both a structured JSON form and a human-readable form. The `--headless` / `--issue` flag design is clean and the output contract is fully specified.
- **State persistence is comprehensive.** The auto-resume pattern (detecting the state file on activation) makes the workflow crash-tolerant without requiring the user to remember where they were.
- **Loop cap with actionable halt message.** Capping at 3 loops and providing recovery instructions (review Gauntlet findings, then `--start-stage 2`) prevents infinite loops and leaves the user in a recoverable state.
- **Re-entry context is explicit.** When looping back to Stage 2, the re-entry reason, what changed in the test plan, and the current PR number are all carried forward. Forge receives complete context, not a blank restart.
- **Stage 1's graceful fail modes.** Each missing prerequisite maps to a specific recovery action with a named agent and next step. This is far better than a generic "prerequisites not met" error.
- **Stage 5's post-merge checklist.** The explicit completion criteria (PR MERGED, issue closed, docs updated, summary written) leave no ambiguity about what "done" means.

---

## Creative Suggestions

**1. Dry-run mode (`--dry-run`)**  
A flag that runs the entry gate and prints a plan of what stages will execute, what agents will be invoked, and what artifacts are expected — without running anything. Useful for new contributors who want to understand what the workflow will do before committing.

**2. Coverage trend tracking**  
Stage 3 currently only checks current coverage. If the state file tracked coverage across loop iterations, the completion summary could include a coverage delta (`coverage_start: 45%, coverage_final: 78%`), which is useful for sprint retrospectives and identifying issues that required the most test-writing effort.

**3. Gauntlet severity escalation warning**  
If the Gauntlet runs twice on the same issue and the second run still has Medium+ findings (even if different ones), that's a signal that Forge may be struggling with a design flaw rather than an implementation gap. The workflow could detect this (loop_count > 2 and shadow file still present) and emit a specific advisory: "Multiple review loops without convergence — consider revisiting the design at `planning/designs/issue-{n}-design.md`."

**4. Partial-merge safety check**  
Before Stage 5 runs `gh pr merge`, verify that the base branch (`main` or `{base_branch}`) hasn't diverged significantly since the PR was opened. A large divergence is a signal that the feature branch may have merge conflicts or stale test assumptions. A `git fetch origin && git log HEAD..origin/{base_branch} --oneline | wc -l` count above a threshold could trigger an advisory.
