# Execution Efficiency Analysis — shift-left-dev

**Scanner:** ExecutionEfficiencyBot
**Skill path:** `skills/shift-left-dev`
**Date:** 2026-04-18

---

## Assessment

The skill is a well-structured orchestrator that delegates the heavy work (coding, reviewing, test plan updates) to named subagents rather than reading artifact content itself. The most significant efficiency pattern — the read-avoidance guard in Stage 4 — is explicitly written and correctly positioned. The main inefficiencies are: a missed parallel-read opportunity in On Activation, a sequential state-read pattern repeated in three stage guards, and one Stage 5 tool call that could be batched with another that is already parallel. No circular dependencies, no subagent-from-subagent violations, and no context-bloating read-before-delegate patterns were found.

---

## Key Findings

### MEDIUM-1 — On Activation: sequential config reads

**File:** `SKILL.md`, line 47
**Current pattern:**
```
Issue in a single message with 2 parallel tool calls: read both {project-root}/_bmad/config.yaml
and {project-root}/_bmad/config.user.yaml
```
The instruction says "2 parallel tool calls" which is the correct behavior, so this is already addressed. No issue here — flagged during review but confirmed clean.

---

### MEDIUM-2 — On Activation: sequential git + state read before parallel config read

**File:** `SKILL.md`, lines 39–47
**Current pattern:**
```
1. Run: git rev-parse --show-toplevel       (Bash call 1)
2. [then] Read _bmad/config.yaml            (Bash call 2, parallel)
           Read _bmad/config.user.yaml       (Bash call 3, parallel)
3. [then] python3 scripts/state.py read ... (Bash call 4, if issue is known)
```
The `git rev-parse` call must come first to establish `{project-root}`, so config reads correctly depend on it. However, when `--issue {n}` is already provided (or available from `SHIFT_LEFT_ISSUE`), the state read (`state.py read`) does not depend on the config values — it only needs `{project-root}` and `{n}`. The current instruction sequentializes it after config reads, adding one unnecessary round-trip.

**Efficient alternative:** Once `{project-root}` is known and `{n}` is known, batch the state read in the same parallel message as the two config reads (3 parallel calls instead of 2 parallel calls followed by 1 sequential call).

**Estimated savings:** ~1 LLM round-trip on every fresh invocation when `--issue` is supplied. Low per-invocation cost, but the skill is designed to be invoked frequently in headless automation.

---

### LOW-1 — Context Guard pattern repeated verbatim in Stages 2, 3, 4, and 5

**Files:** `references/02-development.md` line 16–19, `references/03-coverage-gate.md` lines 16–19, `references/04-review.md` lines 16–19, `references/05-merge-close.md` lines 16–19
**Current pattern:** Each stage file carries an identical Context Guard block:
```
If {pr}, {loop_count}, ... are not in context, run:
  python3 scripts/state.py read --state-file ...
and restore all fields before proceeding.
```
This is not an efficiency problem per se — the guard only triggers when state was lost, which is the correct behavior. However, the pattern adds ~8 lines of instruction text to every loaded stage file. If stages are loaded sequentially (each replacing the previous in context), this is fine. If stage files are ever loaded cumulatively, the redundant guard adds minor context weight.

**Efficient alternative:** No change required if stages are loaded one at a time. If cumulative loading is ever added, consolidate the guard into a shared `references/context-guard.md` and include by reference.

**Estimated savings:** Negligible under current single-load-at-a-time model.

---

### LOW-2 — Stage 5: one tool call that could join the existing parallel batch

**File:** `references/05-merge-close.md`, lines 54–72
**Current pattern:**
```
[Parallel batch already instructed]:
  gh run list --branch {base_branch} ...    (call A)
  python3 scripts/check-issue-closed.py ... (call B)

[Then, sequential]:
  Update project documentation              (narrative action)
  Write completion summary JSON             (file write)
  gh pr view {pr} --json url --jq '.url'   (call C, embedded in JSON template)
```
Call C (`gh pr view` for the PR URL) is used to populate the `pr_url` field in the completion summary JSON. It has no dependency on calls A or B. It could be batched into the existing parallel message with A and B as a third call, eliminating one round-trip before the summary write.

**Efficient alternative:** Issue 3 parallel tool calls in one message: CI check, issue-closed check, and `gh pr view {pr} --json url --jq '.url'`. Record the URL, then write the completion summary with all three results in hand.

**Estimated savings:** ~1 LLM round-trip at the end of every successful execution.

---

### LOW-3 — Subagent return format in Stage 3 is explicit and correct; Stage 4 shadow path uses script output correctly

**Files:** `references/03-coverage-gate.md` line 77, `references/04-review.md` line 55–58
**Observation (positive):** Both Sentinel invocations specify exact JSON return formats with `ONLY` constraint language and no prose. The shadow file path in Stage 4 is taken from `gauntlet-verify.py` output rather than globbed by the parent. These are strong patterns — no issues found.

---

## Optimization Opportunities

### OPT-1 — On Activation state read batching (medium impact)

When `--issue {n}` or `SHIFT_LEFT_ISSUE` is available at activation, move the `state.py read` call into the same parallel message as the two config reads. This requires the activation flow to check whether the issue number is already known before issuing the parallel config reads, then conditionally add the state read to the same batch. The config reads only affect `communication_language` and `project-root` override — neither is needed by `state.py read`. Net effect: shave one round-trip on every non-interactive headless invocation with a pre-supplied issue number.

### OPT-2 — Stage 5 PR URL fetch batching (low impact)

As described in LOW-2: the `gh pr view` URL fetch can move into the existing parallel batch at Stage 5 start. Change is isolated to `references/05-merge-close.md` — no cross-file impact.

---

## What's Already Efficient

**Read-avoidance guard in Stage 4 is explicit and well-placed.** `references/04-review.md` line 24 contains a direct instruction: "Do not read the design doc, test plan, or PR diff yourself before delegating — the Gauntlet loads those artifacts directly." This is precisely the right pattern and prevents a high-severity context-bloat anti-pattern that is common in orchestrator skills.

**Subagent return formats are tightly constrained.** Both Sentinel calls (coverage-gap path in Stage 3 and shadow-findings path in Stage 4) specify exact JSON shapes with "ONLY return" language, preventing conversational filler from inflating the parent's context.

**Script-mediated routing eliminates parent-side file inspection.** All routing decisions (prerequisite checks, coverage detection, gauntlet output verification, PR state, issue close state) are offloaded to named Python scripts that return small, structured JSON. The parent never reads source files or PR diffs to make routing decisions.

**Dependency graph is clean.** The pre-pass found no stages declared with `after`/`before` fields, no hard dependencies, and no cycles. Stage sequencing is enforced through explicit load-next-file instructions rather than a dependency engine, which is correct for this skill's linear-with-loop topology.

**Config reads on activation are already parallel.** `SKILL.md` line 47 explicitly instructs parallel tool calls for the two config files. This pattern is in place.

**Parallel batch in Stage 5 is partially implemented.** The CI check and issue-closed check are correctly batched in a single parallel message (`references/05-merge-close.md` line 37–51). The only missed opportunity is adding the PR URL fetch to that same batch (LOW-2).
