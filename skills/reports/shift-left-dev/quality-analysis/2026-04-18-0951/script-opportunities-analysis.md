# Script Opportunities Analysis — shift-left-dev

**Skill:** `/Users/clay/Development/simpledev/skills/shift-left-dev/`
**Analysis date:** 2026-04-18
**Scanner:** ScriptHunter

---

## Existing Scripts Inventory

The skill is already heavily scripted. Nine Python scripts exist in `scripts/`:

| Script | Purpose | Stage |
|--------|---------|-------|
| `state.py` | Atomic state file read/write with merge semantics | All |
| `check-prerequisites.py` | Issue-open check, artifact existence, agent availability | 1 |
| `stage2-pre-check.py` | Find open PR for issue branch via `gh pr list` | 2 |
| `check-coverage.py` | Language detection from indicator files → tool + run command | 3 |
| `parse-coverage-report.py` | Parse raw coverage stdout → `{coverage_pct, uncovered[]}` | 3 |
| `diff-cover-check.py` | Install + run diff-cover, return pass/fail routing verdict | 3 |
| `gauntlet-verify.py` | Verify Gauntlet review/shadow artifacts exist, route verdict | 4 |
| `pr-merge-verify.py` | Post-merge PR state verification (handles already-merged case) | 5 |
| `check-issue-closed.py` | Check issue auto-close after merge; detect closing keywords | 5 |

The coverage across the workflow is exceptional — nearly every multi-step deterministic operation that would otherwise be expressed as LLM tool calls has been extracted into scripts. The skill's docstrings explicitly note the substitution intent (e.g., `gauntlet-verify.py`: "Replaces two LLM ls-glob operations with a single deterministic JSON call").

---

## Assessment

This skill has the most thorough script extraction of any workflow I would expect to encounter. The author has consistently identified the same categories this scanner targets — validation, file-system checks, comparison, parsing — and pre-empted them with scripts before the skill was shipped. The residual LLM tax is genuinely low: what remains either requires semantic judgment (Sentinel brief content, Forge re-entry narrative), is a deliberate escalation policy (loop cap decisions, failure class assignment), or is one small deterministic operation that escaped the sweep. The three findings below are the true remaining gaps; they are medium and low severity, not high.

---

## Key Findings

### Finding 1 — Test Plan Content Validation in Entry Gate

**Severity:** Medium
**LLM Tax:** ~150–200 tokens per invocation
**File:** `references/01-entry-gate.md`, lines 21–24
**Category:** Validation

**What the LLM currently does:**
After `check-prerequisites.py` passes, the LLM is instructed to check that `{project-root}/planning/test-plans/issue-{n}-plan.md` contains a `## Test Cases` section with at least one test case entry. This is a structural content check: open the file, find the section heading, verify at least one list item or table row follows it. The LLM reads the file and applies the rule.

**What a script would do instead:**
A small Python script (or an extension to `check-prerequisites.py`) reads the test plan file, searches for `## Test Cases` with a regex, then counts non-blank, non-heading lines (or list items) below it. Returns `{"test_plan_has_cases": true}` or `{"test_plan_has_cases": false, "reason": "..."}`. The check is fully deterministic: given the same file, it always produces the same answer.

**Estimated token savings:** ~150–200 tokens per Stage 1 execution (file read + instruction interpretation)

**Implementation:** Python — extend `check-prerequisites.py` with a `--check-plan-content` flag, or add a `check_test_plan_content(path)` function to the existing script. Return the result inside the existing `missing` array with `check: "test_plan_content"`.

**Pre-pass potential:** Yes — `check-prerequisites.py` already handles all other Stage 1 checks; this is a natural addition that lets Stage 1 complete its full validation pass in a single script call.

**Standalone value:** Yes — useful as a lint gate to catch empty test plans before any agent work begins.

**Reuse:** Moderate — any workflow that requires populated test plans before proceeding could use this.

---

### Finding 2 — Post-Merge CI Status Check (Inline `gh` + `jq` in Stage 5)

**Severity:** Low
**LLM Tax:** ~60–80 tokens per invocation
**File:** `references/05-merge-close.md`, lines 40–43
**Category:** Validation / Structure Check

**What the LLM currently does:**
The LLM is given a raw `gh run list --branch {base_branch} --limit 1 --json status,conclusion --jq '.[0]'` command to run, then instructed to interpret the result: if `status` is `completed` and `conclusion` is not `success` or `skipped`, print a soft notice. The evaluation logic — matching `status == "completed"` and `conclusion not in {"success", "skipped"}` — is pure conditional logic on a JSON payload.

**What a script would do instead:**
A small Python script accepts `--branch` and emits `{"action": "none"}` or `{"action": "warn", "conclusion": "<C>", "message": "Post-merge CI on '<B>' is '<C>' — verify the branch is stable before starting the next issue."}`. The LLM simply prints the `message` field if `action == "warn"`. This is a minor token saving but also moves the fragile `--jq` flag out of the prompt (jq formatting issues are a common source of prompt drift).

**Estimated token savings:** ~60–80 tokens per Stage 5 execution

**Implementation:** Python — add `check-post-merge-ci.py --branch {base_branch}`. Internally runs the `gh run list` command and applies the condition.

**Pre-pass potential:** Marginal — Stage 5 has no LLM scanner downstream, so pre-pass benefit is purely token savings.

**Standalone value:** Moderate — could serve as a post-merge CI health check callable outside this workflow.

**Reuse:** High — any workflow that merges PRs and wants to alert on broken base branches could use this.

---

### Finding 3 — Completion JSON Assembly in Stage 5

**Severity:** Low
**LLM Tax:** ~80–120 tokens per invocation
**File:** `references/05-merge-close.md`, lines 54–68
**Category:** Transformation / Format Conversion

**What the LLM currently does:**
The LLM is instructed to construct a specific JSON object, substitute runtime variable values (`{pr}`, `{YYYY-MM-DD}`, `{X}%`, `{loop_count}`), and write it to `{project-root}/planning/reviews/issue-{n}-completion.json`. The structure is fixed and the substitutions are mechanical — all values are already in scope from prior steps.

**What a script would do instead:**
A `write-completion-summary.py --issue {n} --pr {pr} --merged-at {date} --coverage {pct} --loop-count {N} --gauntlet-verdict pass --output-path {path}` script assembles and writes the JSON deterministically. The LLM's only job is to emit the interactive narrative (which is explicitly excluded from headless mode anyway). Bonus: the script can enforce the schema and catch missing fields.

**Estimated token savings:** ~80–120 tokens per Stage 5 execution (field assembly, substitution, write instruction)

**Implementation:** Python — straightforward argparse → `json.dump`. Can also validate that `merged_at` is a valid ISO date and that `coverage` is a percentage string.

**Pre-pass potential:** No — this is post-processing, not pre-processing.

**Standalone value:** Yes — as a schema-enforced summary writer, it prevents LLM drift in the completion artifact format.

**Reuse:** Medium — other workflows that write structured completion summaries could adopt the same pattern.

---

## Aggregate Savings

| Finding | Severity | Est. Tokens/Invocation |
|---------|----------|----------------------|
| Test plan content check (Finding 1) | Medium | 150–200 |
| Post-merge CI check (Finding 2) | Low | 60–80 |
| Completion JSON assembly (Finding 3) | Low | 80–120 |
| **Total per full workflow run** | | **290–400** |

The savings are modest precisely because the skill has already eliminated the heavy-tax operations. A naive version of this workflow — without any of the nine existing scripts — would spend 2,000–5,000+ tokens per invocation on deterministic work (PR lookup, artifact globbing, language detection, coverage parsing, diff-cover orchestration, state management). The existing scripts have already captured the lion's share of that. The three remaining opportunities are legitimate but represent incremental refinement, not structural remediation.

---

## Integration Notes

Finding 1 is the highest-value addition because it closes a logical gap in `check-prerequisites.py`: the script already validates that the test plan file *exists*, but leaves the content check to the LLM. Consolidating both into the same script call gives Stage 1 a fully deterministic, single-pass prerequisite check with no LLM reading involved. The `--help` interface already available on `check-prerequisites.py` would make the extended contract self-documenting to callers.

Findings 2 and 3 are polish: they replace inline shell composition and LLM JSON assembly with thin scripts, which is consistent with the skill's existing philosophy but not urgent.
