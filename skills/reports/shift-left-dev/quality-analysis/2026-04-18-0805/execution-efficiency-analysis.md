# Execution Efficiency Analysis — shift-left-dev

**Scanner:** ExecutionEfficiencyBot
**Skill path:** `/Users/clay/Development/simpledev/skills/shift-left-dev`
**Date:** 2026-04-18

---

## Assessment

The shift-left-dev skill is a sequentially-structured orchestration loop with a sound, intentional design. The stage-by-stage pipeline is inherently sequential — each stage depends on the output of the prior stage — so there are no missed parallelization opportunities at the macro level. Subagent delegation is correctly used for the three heavyweight agents (Forge, Sentinel, Gauntlet), and context management in the parent is lean. The one notable efficiency strength is `04-review.md`'s explicit `ls` routing signal rather than reading the shadow file's contents — an excellent pattern. There are a small number of medium and low findings around batched tool calls and implicit read risks on activation, but no critical or high severity issues.

---

## Key Findings

### MEDIUM — On Activation: parent reads two config files sequentially

**File:** `SKILL.md`, lines 20–21
**Pattern:** The activation block instructs the parent to load config from `{project-root}/_bmad/config.yaml` and `{project-root}/_bmad/config.user.yaml`. These are described as independent files. Although the parent only reads these two small files (not large documents), they are loaded with implicit sequential language ("Load available config from X and Y if present"), which may cause the agent to read one, then the other, in two separate tool calls.

**Efficient alternative:** Explicitly instruct the agent to load both config files in a single parallel batch:
```
Load config in parallel: read {project-root}/_bmad/config.yaml and {project-root}/_bmad/config.user.yaml (if present) in a single message with two Read calls.
```

**Estimated savings:** Negligible token cost, but eliminates one round-trip latency for every activation.

---

### MEDIUM — `04-review.md`: implicit read risk before routing

**File:** `references/04-review.md`, lines 24–25
**Pattern:** Stage 4 correctly uses `ls` to check for shadow file existence as the routing signal, explicitly noting "no report reading required." This is good. However, the Gauntlet invocation brief says it "reads the issue, design, test plan, and PR diff." If the parent interprets "Invoke agent-code-review-gauntlet for issue {n} and the current PR" as requiring it to first gather and present those documents, the parent would read multiple potentially large artifacts before delegating.

The Gauntlet brief does not include an explicit instruction like "do not read the issue, design, or PR diff yourself — delegate that reading to the Gauntlet subagent." Without this guard, an agent may try to be helpful and load the design doc and test plan before handing off, bloating parent context.

**Efficient alternative:** Add an explicit read-avoidance guard in the Gauntlet invocation brief:
```
Invoke agent-code-review-gauntlet. Provide the issue number and PR reference only. Do not read the design, test plan, or PR diff yourself — the Gauntlet reads its own inputs.
```

**Estimated savings:** Potentially 2K–8K tokens per review invocation (design + test plan documents) if the implicit read trap fires.

---

### LOW — `03-coverage-gate.md`: sequential script invocations

**File:** `references/03-coverage-gate.md`, lines 19–35
**Pattern:** The coverage gate runs two scripts in sequence: `check-coverage.py` (language detection) and then `parse-coverage-report.py` (report parsing). These are inherently sequential — the second depends on the first — so this is not a missed parallelization opportunity. However, the `diff-cover --version` check (line 50) and the subsequent `diff-cover` run could, in theory, be issued as part of a pre-flight check alongside the coverage run rather than after it. The current ordering causes an extra round-trip only on the sub-path where coverage fails the threshold and the project uses pytest-cov or jacoco. The impact is path-conditional and infrequent.

**Efficient alternative:** Minor: consider checking if diff-cover is installed during the language-detection phase so the install step, if needed, does not add latency inside the already-failing coverage path.

**Estimated savings:** 1 round-trip in the coverage-failure/diff-cover-not-installed sub-path only. Low impact.

---

### LOW — `02-development.md`: PR existence check on re-entry is a single tool call

**File:** `references/02-development.md`, lines 22–28
**Pattern:** On re-entry from a loop iteration, the parent verifies the PR is still open via `gh pr view {pr} --json state --jq '.state'`. This is a single tool call that must happen before handing off to Forge. This is correctly sequential and unavoidable — you need the PR state before briefing Forge. No change needed; flagged for completeness.

**No action required.**

---

## Optimization Opportunities

### Opportunity 1: Explicit parallel config load on activation (Medium, low effort)

The `SKILL.md` activation block (lines 20–21) can be updated with a single-sentence instruction to read both config files in parallel. This is a minimal edit with no architectural impact but eliminates one unnecessary sequential read on every invocation.

### Opportunity 2: Gauntlet brief — add explicit read-avoidance guard (Medium, low effort)

`references/04-review.md` lines 16–22 should add an explicit instruction that the parent must not read the issue, design, test plan, or PR diff before invoking the Gauntlet. The existing `ls`-based routing signal (lines 24–25) is already a best practice — extending the same intent to the invocation brief would close the implicit read trap.

---

## What's Already Efficient

**`04-review.md` — `ls`-based routing signal (lines 24–25):** Instead of reading the shadow file to check for findings, the skill uses `ls` to detect file existence. This is a textbook read-avoidance pattern that keeps the parent context lean after every Gauntlet invocation. Well done.

**Subagent delegation scope:** All three subagent handoffs (Forge for development, Sentinel for test plan updates, Gauntlet for review) delegate the full reading and analysis workload. The parent passes only issue numbers, file paths, and small structured briefs — it does not read the design doc, test plan, or PR diff itself. This keeps parent context consistently lean across the entire loop.

**Script-first validation (Stage 1):** The entry gate runs a single Python script (`check-prerequisites.py`) and branches on its JSON output, rather than checking each prerequisite with individual tool calls. This is correct batching behavior.

**Fail-fast stage ordering:** The pipeline sequences cheapest checks first (entry gate validation → development → coverage → review → merge). The coverage gate precedes the adversarial review, which precedes the PR merge. This is the correct ordering — expensive operations only run after cheaper gates pass.

**State file write pattern:** State is written to disk after every stage transition and on every loop-back. This is a low-overhead operation that enables safe resume without requiring the parent to hold state in context across long subagent operations.

**No circular dependencies:** The pre-pass confirms zero dependency cycles, zero transitive redundancies, and zero parallel groups. For a sequential orchestration loop this is expected and correct — the dependency graph is a simple linear chain with a single back-edge (loop-back to Stage 2), not a structure that benefits from declared parallel groups.

**Subagent return format specifications:** Stage 3 asks Sentinel to return `{"status": "done", "test_plan_path": "...", "cases_added": N}` and Stage 4 asks for `{"status": "done", "test_plan_path": "...", "pr_comment_posted": true, "shadows_addressed": N}`. Both are structured JSON with constrained fields — correct subagent instruction quality.
