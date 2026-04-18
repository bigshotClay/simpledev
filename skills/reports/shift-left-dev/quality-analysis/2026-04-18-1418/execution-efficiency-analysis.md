# Execution Efficiency Analysis — shift-left-dev

## Assessment

The `shift-left-dev` skill is a well-structured orchestration workflow with notably strong read-avoidance discipline — the most important single efficiency concern for parent agents. Stage ordering is correct (validation before expensive work, fail-fast patterns at every gate). The main efficiency concerns are modest: a few missed parallelization opportunities at startup and in Stage 5, and a minor subagent output-format gap in the Sentinel brief. No critical or structural issues are present.

---

## Key Findings

### Finding 1 — Startup Config Reads Are Already Parallel (Positive)
**Severity:** N/A (already correct)
**File:** `SKILL.md` — On Activation

The skill correctly batches both config reads in a single parallel operation: "In a single parallel batch, read both `_bmad/config.yaml` and `_bmad/config.user.yaml`." This is the correct pattern and should be preserved.

---

### Finding 2 — Stage 3 Sequential Script Calls Could Be Pipelined
**Severity:** Low
**File:** `references/03-coverage-gate.md`, lines 19–38

The coverage gate runs two sequential scripts:
1. `python3 scripts/check-coverage.py {project-root}` → returns tool info
2. Then (separately) runs `run_command`, then pipes into `python3 scripts/parse-coverage-report.py`

The second and third steps are already appropriately dependent (parse depends on run output), so the chain itself is correct. However, the `check-coverage.py` call and the `diff-cover --version` check (line 47) are always independent — the version check happens only after a coverage failure, so this is already conditionally ordered correctly. No actionable parallelization exists here beyond what is already designed. Minor finding: if `--coverage-command` is supplied, the detection script is skipped entirely — this is already the optimal path.

**No change needed.** This finding is informational.

---

### Finding 3 — Stage 4 Review: Read-Avoidance Is Explicit and Correct (Positive)
**Severity:** N/A (already correct)
**File:** `references/04-review.md`, lines 13–16

The skill contains an explicit read-avoidance guard:

> "**Read-avoidance guard:** Do not read the design doc, test plan, or PR diff yourself before delegating — the Gauntlet loads those artifacts directly. Pass only the issue number and PR reference in the invocation brief."

This is the single highest-impact optimization pattern applied correctly. The parent passes only two tokens (issue number, PR ref) instead of loading potentially thousands of lines of design docs, test plans, and diffs into its own context. This should be preserved as a model pattern.

---

### Finding 4 — Stage 4 Verdict Routing Uses File Existence (Positive)
**Severity:** N/A (already correct)
**File:** `references/04-review.md`, lines 36–40

The verdict is determined by `ls {project-root}/planning/shadows/issue-{n}-*.md` — a lightweight file-existence check — rather than reading the review report itself. The parent never reads the Gauntlet report or shadow patch. This keeps parent context lean regardless of how large those artifacts are.

---

### Finding 5 — Sentinel Brief in Stage 3 Lacks Explicit Return Format Constraint
**Severity:** Medium
**File:** `references/03-coverage-gate.md`, line 59

The Sentinel invocation in the coverage gap path specifies a return format:

> "Ask Sentinel to return: `{"status": "done", "test_plan_path": "...", "cases_added": N}`"

However, there is no instruction constraining Sentinel to return **only** that JSON. Without `ONLY return` or equivalent language, Sentinel may prepend explanatory prose, a summary of what it added, or a confirmation narrative before the JSON. This makes the return harder to parse and bloats the parent context.

**Current pattern (line 59):**
```
Ask Sentinel to return: {"status": "done", "test_plan_path": "...", "cases_added": N}
```

**Efficient alternative:**
```
Instruct Sentinel to return ONLY the following JSON and nothing else:
{"status": "done", "test_plan_path": "...", "cases_added": N}
No prose, no explanation, no confirmation text outside the JSON object.
```

**Estimated savings:** 100–300 tokens per loop iteration when a coverage gap is detected. Low absolute impact but easy to fix.

---

### Finding 6 — Stage 4 Sentinel Brief Also Lacks Output Constraint
**Severity:** Medium
**File:** `references/04-review.md`, line 50

The same pattern appears when invoking Sentinel for shadow-finding updates:

> "Ask Sentinel to return: `{"status": "done", "test_plan_path": "...", "pr_comment_posted": true, "shadows_addressed": N}`"

No `ONLY return` constraint is specified. Sentinel may add explanatory text about what shadows it addressed, the changes made to the test plan, etc.

**Efficient alternative:**
```
Instruct Sentinel to return ONLY the following JSON and nothing else:
{"status": "done", "test_plan_path": "...", "pr_comment_posted": true, "shadows_addressed": N}
No prose, no explanations outside the JSON object.
```

**Estimated savings:** 100–500 tokens per loop iteration with shadow findings (shadow patches tend to be richly explained by agents).

---

### Finding 7 — Stage 5 Has Three Sequential Independent Verification Calls
**Severity:** Low
**File:** `references/05-merge-close.md`, lines 30–39

After the merge, Stage 5 runs three sequential operations that involve waiting on external services:
1. `gh run list ...` (post-merge CI check)
2. `python3 scripts/check-issue-closed.py ...`
3. Documentation update

The CI check and the issue-closed check are fully independent — they touch different systems (GitHub Actions vs. GitHub Issues) and neither result affects the other's execution. Both could be initiated in parallel.

**Current pattern:**
```
1. gh run list (wait for result)
2. python3 scripts/check-issue-closed.py (wait for result)
3. Update documentation
```

**Efficient alternative:**
```
Batch in one message:
- gh run list --branch {base_branch} --limit 1 --json status,conclusion --jq '.[0]'
- python3 scripts/check-issue-closed.py --issue {n} --pr {pr}
Then: process both results, conditionally close issue, update documentation
```

**Estimated savings:** Eliminates one round-trip latency (~1–3 seconds) at the conclusion of every successful run. Not critical but easy to implement.

---

### Finding 8 — Stage 2 PR Pre-Check and State Restore Are Sequential When They Could Partially Overlap
**Severity:** Low
**File:** `references/02-development.md`, lines 16–22

On re-entry to Stage 2, the skill first runs `gh pr list` to check PR state, and separately (if in re-entry path) reads the state file for `{loop_count}` and `{pr}`. The state file restoration check (`{project-root}/planning/.shift-left-state-{n}.json`) and the `gh pr list` call are independent — the GH API call doesn't need the state file result to initiate.

**However:** the SKILL.md On Activation section already loads the state file before Stage 2 is entered, so in practice `{loop_count}` and `{pr}` are available when Stage 2 starts. The re-entry instruction on line 33 ("If `{loop_count}` or `{pr}` are not in context, restore them from...") is a defensive fallback rather than a primary path. This is correct design — the finding is informational only.

---

## Optimization Opportunities

### O1 — Unify Sentinel Output Constraints (Findings 5 and 6)

Both Sentinel invocations (Stage 3 coverage gap and Stage 4 shadow routing) should add "ONLY return" constraint language. This is a one-line change per invocation with zero architectural impact. Applies to `references/03-coverage-gate.md` line 59 and `references/04-review.md` line 50.

**Impact:** Prevents 100–500 tokens of prose per loop iteration that requires coverage or shadow remediation. Low absolute savings but improves parse reliability — a malformed return (prose before JSON) can cause the parent to misparse the JSON or waste tokens attempting to extract it.

### O2 — Parallel Final Verification in Stage 5 (Finding 7)

Batch the post-merge CI check and issue-closed check into a single parallel message. Both are read-only checks with no side effects on each other.

**Impact:** Saves one external API round-trip per successful completion. Low latency savings (~1–3s) but improves the user-visible time to the completion narrative.

---

## What's Already Efficient

The following patterns are well-implemented and should be preserved:

1. **Startup parallel config load** (`SKILL.md`) — both config files read in a single parallel batch, correct pattern.

2. **Explicit read-avoidance guard in Stage 4** (`references/04-review.md`) — parent explicitly instructed not to read design doc, test plan, or PR diff before delegating to the Gauntlet. This is the single most important optimization and it is explicitly named and enforced.

3. **Shadow file existence check as verdict signal** (`references/04-review.md`) — the parent determines pass/fail via a `ls` check on the shadow file path, never reading the review report content. Correct approach for large artifacts.

4. **Fail-fast stage ordering** — Entry Gate (cheap validation) runs before Development (expensive subagent), Coverage Gate runs before Review, loop cap prevents runaway iteration. The ordering correctly minimizes wasted tokens on doomed workflows.

5. **State file for resume** (`SKILL.md`) — state is persisted after every stage transition, enabling crash resume without re-executing completed stages. This is an execution efficiency feature (avoids duplicate expensive operations).

6. **`--coverage-command` short-circuit** (`references/03-coverage-gate.md`) — when the user supplies the command directly, language detection is skipped entirely. Correct optimization path for known environments.

7. **Structured Gauntlet brief** (`references/04-review.md`) — Gauntlet receives only issue number and PR reference, not full artifact content. The Gauntlet loads its own reading context independently.

8. **No implicit read traps found** — no stages contain language like "review the documents you have" or "acknowledge the inputs" that would cause the parent to silently load subagent-intended artifacts into its own context. All read-avoidance is correctly explicit.
