# Script Opportunity Analysis — shift-left-dev

## Existing Scripts Inventory

The skill ships with four Python scripts that already cover the highest-value deterministic operations:

| Script | What It Does |
|--------|-------------|
| `scripts/check-prerequisites.py` | Validates GitHub issue is open + design and test-plan files exist; returns structured JSON pass/fail |
| `scripts/check-coverage.py` | Detects project language and coverage tool from indicator files; returns tool + run command as JSON |
| `scripts/parse-coverage-report.py` | Parses raw coverage tool output (pytest-cov, Jest/Vitest, Go, JaCoCo) into `{coverage_pct, uncovered, tool_detected}` JSON |
| `scripts/check-issue-closed.py` | Checks GitHub issue state post-merge and returns an action signal (`none` / `close`) |

This is an unusually well-scripted skill. Every gating decision that could meaningfully be scripted already has a script. The LLM's role in every stage is correctly reduced to orchestration and communication, not data extraction or validation arithmetic.

## Assessment

Intelligence placement is good. The scripts cover all four hard gates (prerequisite check, language detection, coverage parsing, issue-close check), which are the highest-token, highest-determinism operations in the workflow. What remains for the LLM is genuinely agentic work: invoking subagents, routing on their returns, narrating progress, and constructing the completion summary JSON. There are three residual opportunities — one medium and two low — none of which are blocking quality concerns.

---

## Key Findings

### Finding 1 — PR State Re-check on Loop Re-entry

**Severity:** Medium (estimated ~150 tokens per loop re-entry)  
**Affected file:** `references/02-development.md`, lines 23–27  
**What the LLM does now:** On every loop re-entry, the LLM is instructed to run `gh pr view {pr} --json state --jq '.state'` inline and then interpret the output — checking whether the result equals `"OPEN"`, branching on `CLOSED` or `MERGED`, and emitting a halt message. This is a conditional branch on a deterministic API call.  
**What a script would do instead:** A `check-pr-open.py --pr {pr}` script returning `{"state": "OPEN"}` or `{"state": "CLOSED", "action": "halt", "message": "PR #{pr} was closed/merged unexpectedly..."}` — identical in structure to `check-issue-closed.py`, which already exists for the analogous post-merge case.  
**Estimated token savings:** ~150 tokens per loop re-entry (skipped on first pass; triggered on iterations 2–4 at most). Across three loop iterations, up to 450 tokens.  
**Implementation:** Python, ~40 lines. Wraps `gh pr view --json state,url` and emits a JSON action signal.  
**Pre-pass potential:** No — this is a guard gate, not a data feed to an LLM scanner.  
**Reuse:** Yes — usable by any skill that manages a PR lifecycle loop.

---

### Finding 2 — Completion Summary JSON Construction

**Severity:** Low (estimated ~60–80 tokens per invocation)  
**Affected file:** `references/05-merge-close.md`, lines 30–42  
**What the LLM does now:** The LLM is told to write a specific JSON document to `{project-root}/planning/reviews/issue-{n}-completion.json` with fields `issue`, `pr`, `merged_at`, `coverage_achieved`, `loop_iterations`, and `gauntlet_verdict`. It must format the date, assemble the JSON, and write the file. These are all deterministic given the inputs.  
**What a script would do instead:** A `write-completion-summary.py --issue {n} --pr {pr} --coverage {X} --loops {N} --verdict pass --project-root {root}` script that writes the JSON file and echoes a confirmation. The LLM simply invokes it and reports success to the user.  
**Estimated token savings:** ~70 tokens per invocation. Low individually; high-value if this skill runs frequently.  
**Implementation:** Python, ~30 lines. Uses `datetime.date.today()` for `merged_at`, constructs the dict, writes with `json.dumps(indent=2)`.  
**Pre-pass potential:** No.  
**Reuse:** Potentially reusable by other release/close workflows that emit structured completion records.

---

### Finding 3 — Shadow File Existence Check

**Severity:** Low (estimated ~40 tokens per invocation)  
**Affected file:** `references/04-review.md`, lines 24–26  
**What the LLM does now:** The routing signal in Stage 4 is determined by whether a shadow file exists: `ls {project-root}/planning/shadows/issue-{n}-*.md`. The LLM runs this, interprets the output (file found vs. not found), and branches accordingly.  
**What a script would do instead:** This is already a single-line shell command functioning as a script stub. The only gain would be wrapping it in a `check-shadow-exists.py --issue {n} --project-root {root}` that returns `{"shadow_exists": true, "path": "..."}` or `{"shadow_exists": false}`. The current inline shell command is borderline acceptable — it is a single deterministic check, not a multi-step interpretation task.  
**Estimated token savings:** ~40 tokens per invocation.  
**Implementation:** Python or Bash, ~20 lines.  
**Pre-pass potential:** No.  
**Reuse:** Low — specific to the Gauntlet/shadow pattern.  
**Note:** This finding is lower priority than it appears. The inline `ls` pattern is already doing the right thing. A dedicated script would add consistency with the rest of the skill's scripting style but provides minimal functional improvement.

---

## Aggregate Savings

| Finding | Severity | Tokens Per Invocation | Invocations Estimate | Total Savings |
|---------|----------|----------------------|---------------------|---------------|
| PR state re-check on loop re-entry | Medium | ~150 | Up to 3 per issue | ~450 |
| Completion summary JSON construction | Low | ~70 | 1 per issue | ~70 |
| Shadow file existence check | Low | ~40 | 1 per issue per review | ~40 |

**Total per issue run (single loop):** ~110 tokens  
**Total per issue run (three-loop worst case):** ~560 tokens

These are modest savings against a workflow that already does an excellent job offloading deterministic work to scripts. The existing scripts cover the operations that would otherwise cost 500–2000+ tokens per invocation (coverage parsing alone spans multi-line regex interpretation across four tool formats). The residual opportunities are real but low-urgency.

## Recommendation

Implement Finding 1 (`check-pr-open.py`) on the next iteration — it mirrors an already-existing script pattern (`check-issue-closed.py`), is low-effort, and makes the loop re-entry logic consistent with the rest of the skill's scripted gates. Findings 2 and 3 can wait until a batch cleanup pass.
