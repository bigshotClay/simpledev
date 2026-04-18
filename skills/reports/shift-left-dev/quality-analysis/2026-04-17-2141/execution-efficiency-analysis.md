# Execution Efficiency Analysis — shift-left-dev

**Scanner:** ExecutionEfficiencyBot
**Date:** 2026-04-17
**Skill path:** skills/shift-left-dev

---

## Assessment

The shift-left-dev skill is a lean orchestration conductor whose primary job is sequencing agents rather than processing data directly. As a result, it avoids most of the classic efficiency traps: the parent never reads large documents before delegating, subagent invocations are properly bounded, and the stage graph has no cycles. The main efficiency gap is that the pre-pass dependency graph is empty — the skill has no formal `after`/`before`/`is-required` stage metadata — so the execution engine has no machine-readable structure to reason about; all ordering is encoded in prose. A secondary concern is a subtle implicit-read risk in Stage 4 (`04-review.md`) where the parent is instructed to read the review report after the Gauntlet returns, pulling a potentially large artifact back into parent context.

---

## Key Findings

### Finding 1 — No machine-readable dependency graph (Medium)

**Affected file:** `SKILL.md` (entire Stages table)

**Current pattern:**
Stage ordering and dependencies are encoded entirely in narrative prose and a markdown table. The pre-pass script found zero stages, zero hard dependencies, and zero parallel groups because there is no structured `after`/`before`/`is-required` metadata.

```
dependency_graph: { stages: [], hard_dependencies: {}, parallel_groups: [] }
```

**Problem:** Without a dependency graph the execution engine cannot schedule anything in parallel, even if independent branches become available in the future. It also makes the workflow opaque to tooling that could otherwise detect bottlenecks, mis-ordering, or missed parallelism automatically.

**Efficient alternative:** Annotate each stage with structured front-matter that declares its dependencies. For this skill the ordering is genuinely serial (each stage depends on the previous), so no parallelism is lost today — but the absence of metadata means any future addition of a parallel branch (e.g. simultaneous coverage run and static-analysis pass) cannot be expressed or enforced.

**Estimated impact:** Low immediate impact; medium impact on future maintainability and tooling integration.

---

### Finding 2 — Parent reads review report after Gauntlet returns (Medium)

**Affected file:** `references/04-review.md`, lines 22–29 (Route the Verdict section)

**Current pattern:**
```
After the Gauntlet completes, read the review report.
```
The parent is explicitly told to read `{project-root}/planning/reviews/issue-{n}-{YYYY-MM-DD}.md` before deciding how to route. Review reports from adversarial review agents can be long (hundreds of lines of findings with diffs). This loads a potentially large artifact into parent context for a routing decision that only needs a single boolean: are there Medium+ findings?

**Efficient alternative:** Instruct the Gauntlet to return a structured routing summary — a small JSON or a clearly labeled verdict line — so the parent can route without reading the full report:

```
# Example Gauntlet return contract
{
  "verdict": "fail",
  "medium_plus_count": 3,
  "shadow_path": "planning/shadows/issue-5-2026-04-17.md"
}
```

The full report is written to disk for human review; the parent receives only what it needs to decide the next stage. This keeps parent context lean and makes the routing logic explicit.

**Estimated token savings:** 500–2000 tokens per loop iteration, depending on report length.

---

### Finding 3 — Coverage gate invokes Sentinel without output format constraint (Medium)

**Affected file:** `references/03-coverage-gate.md`, lines 27–33

**Current pattern:**
```
Invoke `agent-shift-left` (Sentinel). Brief:
  - Issue {n}, test plan at ...
  - Current coverage percentage and the uncovered paths
  - Sentinel should add test cases for the uncovered paths
```

There is no constraint on what Sentinel returns to the parent. Without a return format specification, Sentinel may produce verbose explanatory prose, a full updated test plan summary, or confirmation messages — all of which bloat parent context without adding routing value. The parent only needs to know: "Sentinel has finished updating the test plan" before re-entering Stage 2.

**Efficient alternative:** Append a return contract to the Sentinel brief:
```
When complete, return ONLY:
{ "status": "done", "test_plan_path": "{path}", "cases_added": N }
No other output.
```

**Estimated token savings:** 200–800 tokens per coverage-gap loop iteration.

---

### Finding 4 — Review stage Sentinel invocation also lacks return format (Medium)

**Affected file:** `references/04-review.md`, lines 25–29

**Current pattern:**
```
Invoke `agent-shift-left` (Sentinel) — `update-from-shadows` capability
...
When Sentinel has updated the test plan and posted the PR comment, return to Stage 2.
```

Same issue as Finding 3: no structured return format. The parent waits for natural-language confirmation instead of a parseable signal.

**Efficient alternative:** Require a structured return:
```
{ "status": "done", "test_plan_path": "{path}", "pr_comment_posted": true }
```

**Estimated token savings:** 200–800 tokens per shadow-findings loop iteration.

---

### Finding 5 — Entry Gate runs three checks sequentially that could be parallel (Low)

**Affected file:** `references/01-entry-gate.md`, lines 15–18

**Current pattern:**
```
1. gh issue view {n}
2. {project-root}/planning/designs/issue-{n}-design.md
3. {project-root}/planning/test-plans/issue-{n}-plan.md
```

The three validation checks are listed sequentially. The GitHub issue check is a network call; the two file-existence checks are local. All three are independent and could be batched/parallelized in a single message (one `gh` call + two `Glob`/`Read` tool calls).

**Efficient alternative:** Issue a single message with all three calls in parallel:
- Tool call 1: `gh issue view {n}`
- Tool call 2: Check existence of design file
- Tool call 3: Check existence of test plan file

**Estimated time savings:** 1–2 seconds per activation (minor, but a clean pattern to follow).

---

## Optimization Opportunities

### Gauntlet return contract (structural)

The highest-leverage structural improvement is defining a formal return contract for the Gauntlet agent. Currently `04-review.md` tells the parent to read the output artifact, which couples the parent's routing logic to the report format and risks context bloat. Defining a compact JSON verdict that the Gauntlet emits directly to the parent would:

1. Eliminate the parent's `read the review report` step.
2. Make routing deterministic regardless of report length.
3. Allow the Gauntlet to evolve its report format independently of the orchestrator.

This is the single highest-impact structural change available.

### Sentinel as a fire-and-confirm delegation

Both Stage 3 and Stage 4 delegate to Sentinel but treat the interaction as a conversation (waiting for prose confirmation) rather than a task with a defined output contract. Retrofitting both with JSON return contracts (as described in Findings 3 and 4) converts these into clean fire-and-confirm delegations, keeping parent context lean across all loop iterations.

---

## What's Already Efficient

**No parent reads before delegating heavy work.** The skill never reads the design document, test plan, or issue body itself before handing off to Forge, Sentinel, or the Gauntlet. The parent correctly passes file paths and lets agents do the reading — this is the most important efficiency pattern and it is done correctly throughout.

**Minimal on-activation resource loading.** The skill loads only two config files on activation (`config.yaml` and `config.user.yaml`) and no large reference bundles. This keeps startup context lean.

**Lazy stage loading.** Each reference file is loaded only when its stage is reached (`load references/0{n}-*.md`), not pre-loaded at activation. This is correct and efficient — the parent never carries the full stage set in context simultaneously.

**No circular dependencies.** The loop-back from Stage 3 or Stage 4 to Stage 2 is correctly implemented as a directed re-entry with carry-forward state, not a circular dependency. Execution cannot deadlock.

**No subagent-from-subagent patterns.** All agent invocations (Forge, Sentinel, Gauntlet) originate from the parent orchestrator. None of the reference files instruct a subagent to spawn further subagents.

**Fail-fast entry gate.** Stage 1 validates all prerequisites before any expensive work begins. This is correct stage ordering — cheap validation before costly implementation.
