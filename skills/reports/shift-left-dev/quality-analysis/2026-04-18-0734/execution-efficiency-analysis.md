# Execution Efficiency Analysis — shift-left-dev

## Assessment

The shift-left-dev skill is a lean orchestrator that primarily delegates heavy work to three subagents (Forge, Sentinel, Gauntlet) and runs lightweight scripts for gating decisions. The execution model is fundamentally sound: the parent does not read large documents before delegating, dependency flow is strictly sequential by necessity (each stage feeds the next), and there are no circular dependencies or subagent-spawning-from-subagent patterns. The one meaningful efficiency gap is the implicit read risk in Stage 4's routing logic and minor over-specification in Stage 2's PR state check, but neither rises to high severity given the skill's overall lean design.

---

## Key Findings

### LOW — Stage 2: Redundant PR state check on first loop entry

**File:** `references/02-development.md`, lines 23–26

**Pattern:**
```
If re-entering from a previous loop iteration:
- Verify the existing PR is still open: `gh pr view {pr} --json state --jq '.state'`
```

The guard `If re-entering from a previous loop iteration` is correct in intent, but it adds a conditional tool call that must be evaluated on every Stage 2 entry. On first entry (loop 1), there is no PR yet — this branch is skipped. On re-entry, the check is genuinely cheap (single `gh` call). This is not a meaningful inefficiency, but the branching logic could be tightened by moving the PR-state check into the SKILL.md loop-back coordination logic rather than inside the development stage prompt, reducing ambiguity about when the check runs.

**Estimated impact:** Negligible latency (one `gh` CLI call). Organizational clarity improvement only.

---

### LOW — Stage 3: Sequential coverage pipeline with no parallelism opportunity flagged

**File:** `references/03-coverage-gate.md`, lines 15–35

**Pattern:**
The stage runs two scripts in series:
1. `check-coverage.py` (detect tool)
2. Run the coverage tool itself
3. `parse-coverage-report.py` (parse output)

These are correctly sequential — each step depends on the prior output. No missed parallelism here. However, the optional `diff-cover` fallback (lines 40–45) is also correctly placed: it runs only when the full-project gate fails, avoiding the cost when unneeded. This ordering is efficient.

No issue — included for completeness of review.

---

### LOW — Stage 4: Routing check uses `ls` rather than a script, slight fragility

**File:** `references/04-review.md`, lines 24–27

**Pattern:**
```
ls {project-root}/planning/shadows/issue-{n}-*.md
```

Using `ls` with a glob for routing signal is the right read-avoidance pattern — the parent checks file existence rather than reading the shadow file content. This is efficient. However, a dedicated script (e.g., `check-shadow.py`) would be more robust to edge cases (e.g., leftover shadows from a previous run on the same issue). The current approach could yield a false positive if a shadow from an earlier date exists for the same issue number.

**Estimated impact:** No token cost. Correctness risk on repeated runs. Not a performance issue.

---

### LOW — Stage 5: "Update project documentation" is under-specified for delegation

**File:** `references/05-merge-close.md`, lines 28–30

**Pattern:**
```
Update project documentation — update any GitHub-tracked progress artifacts for this issue: 
project board column, milestone progress, wiki progress log, or release notes draft. 
The specific artifacts are project-dependent; update whatever tracks work in progress.
```

This instruction is open-ended and will cause the parent agent to read project documentation files to determine what needs updating before acting. For projects with large wikis or release notes, this could load substantial context into the parent. A more efficient pattern would delegate this step to a subagent or constrain it to a finite, known set of artifact types with explicit commands.

**Estimated impact:** Low-to-medium context bloat risk depending on project size. For small projects, negligible. For large projects with extensive wiki or release notes, could add 1,000–5,000 tokens to parent context unnecessarily.

---

## Optimization Opportunities

### Stage 5 Documentation Update — Optional Subagent Delegation

If the target projects have large documentation sets (wiki, release notes, project boards), the Stage 5 documentation update step would benefit from a structured checklist or a delegated subagent with an explicit return format. Example improvement:

```
For each of the following artifact types that exist in the project, update them:
1. Project board: gh project item-edit ...
2. Milestone: gh api ... 
3. Release notes draft: append to planning/releases/...

Return only: {"artifacts_updated": ["board", "milestone"], "skipped": ["wiki"]}
```

This prevents the parent from reading documentation to decide what to do, and constrains output to a parseable summary. **Estimated savings:** 0–5,000 tokens depending on project, low priority.

### Shadow File Routing — Consider Timestamped Cleanup

Stage 4's `ls` glob for shadow file detection could produce false positives if prior-iteration shadow files from the same issue remain on disk. A cleanup step at the start of each Gauntlet invocation (or a date-scoped `ls` check) would make the routing signal reliable across loop iterations. This is a correctness improvement with no efficiency cost.

---

## What's Already Efficient

**Read-avoidance throughout:** The parent never reads design docs, test plans, PR diffs, coverage reports, or review reports. All heavy reading is delegated to subagents (Forge, Sentinel, Gauntlet) or handled by scripts that return structured JSON. This is textbook lean orchestration.

**Script-gated decisions:** Both the entry gate (Stage 1) and coverage gate (Stage 3) use structured scripts that return JSON with explicit pass/fail signals. The parent makes routing decisions from a few tokens of JSON, not from reading full artifacts.

**Subagent return format constraints:** Stages 3 and 4 ask subagents for explicit JSON return formats (`{"status": "done", "test_plan_path": "...", "cases_added": N}` and `{"status": "done", ..., "shadows_addressed": N}`). This prevents verbose subagent responses from bloating the parent context.

**No subagent-from-subagent patterns:** All subagent coordination routes through the parent. Forge, Sentinel, and Gauntlet are invoked only from the parent stage prompts.

**Dependency chain is inherently sequential and correctly modeled:** Each stage has a genuine hard dependency on the prior stage's output (PR number, coverage result, review verdict). The sequential structure is not over-constrained — it reflects the true dependency graph of a TDD loop. The pre-pass correctly found no cycles or transitive redundancies.

**Fail-fast ordering:** Stage 1 (Entry Gate) validates all prerequisites before any expensive subagent is invoked. Coverage gating (Stage 3) runs before adversarial review (Stage 4), which is cheaper-before-expensive ordering.

**Loop cap with clear halt message:** The three-loop convergence cap prevents runaway execution, with a specific resume instruction. This is efficient operational design.
