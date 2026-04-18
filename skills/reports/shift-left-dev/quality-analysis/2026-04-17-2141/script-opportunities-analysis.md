# Script Opportunities Analysis — shift-left-dev

## Existing Scripts Inventory

**`scripts/check-coverage.py`** — Detects project language from indicator files and returns the appropriate test coverage tool and run command as JSON. Handles Python (pytest-cov), Node/TypeScript (jest, vitest), Java/Kotlin (jacoco), Go, and Ruby. Well-structured with `--help` support, `--verbose` flag, and clean JSON output. Tests exist at `scripts/tests/test_check-coverage.py`.

This is the only script in the skill. The rest of the workflow is entirely prompt-driven.

---

## Assessment

The skill is lean and well-scoped. The coverage detection step is correctly handled by a script, and the core workflow stages rely appropriately on LLM judgment for orchestration, routing, and agent-to-agent handoffs. However, the Entry Gate (Stage 1) asks the LLM to perform three file-existence and GitHub API checks that are fully deterministic — checks that a script could execute faster and with zero LLM tokens. There is also a lightweight opportunity to script the post-merge issue-close verification. The intelligence placement is sound overall; these are targeted improvements, not architectural concerns.

---

## Key Findings

### Finding 1 — Entry Gate: Prerequisite validation (High)

**File:** `references/01-entry-gate.md`, lines 14–25

**What the LLM currently does:** Runs `gh issue view {n}` and checks two file paths (`planning/designs/issue-{n}-design.md` and `planning/test-plans/issue-{n}-plan.md`) for existence, then evaluates results and produces a structured pass/fail report with specific error messages.

**The determinism test:** Given identical inputs (issue number, project root), this will always produce identical output. Every branch is a known state — issue open/closed/missing, file present/absent. Zero semantic judgment is required.

**What a script would do instead:** A `check-prerequisites.py` script takes `{project-root}` and `{n}`, runs `gh issue view {n}` to confirm the issue exists and is open, checks both file paths with `pathlib.Path.exists()`, and exits with a structured JSON result listing what passed and what failed with the exact error messages the skill currently asks the LLM to compose.

**Estimated token savings:** ~250–350 tokens per invocation. The validation logic itself (~150 tokens of instructions), plus the LLM reasoning through `gh` output and constructing the error message (~100–200 tokens consumed reasoning about the result).

**LLM Tax:** Moderate

**Implementation language:** Python (consistent with existing `check-coverage.py`)

**Pre-pass potential:** Yes — the script runs before Stage 1 reasoning begins. The LLM receives a compact JSON result (`{"status": "pass"}` or `{"status": "fail", "missing": [...]}`) and simply routes on it. This eliminates both the instruction tokens and the LLM execution tokens for the validation work itself.

**Standalone value:** High — this same "do prerequisites exist?" check is useful in any multi-stage workflow that gates on artifacts. It could be generalized or reused in sibling skills.

**Reuse across skills:** Moderate — the file-path convention (`planning/designs/issue-{n}-*.md`) is workflow-specific, but the pattern of "check GitHub issue open + check file list" is reusable with parameterization.

---

### Finding 2 — Merge & Close: Issue auto-close verification (Low)

**File:** `references/05-merge-close.md`, lines 18–22

**What the LLM currently does:** After merge, verifies whether the issue auto-closed by checking that the PR body contains `closes #{n}`. If the issue did not close, it runs `gh issue close {n}`.

**The determinism test:** Checking whether a string contains `closes #{n}` and checking whether the issue is still open are both fully deterministic operations.

**What a script would do instead:** A one-liner or small helper script checks `gh issue view {n} --json state -q .state` and closes the issue if it is still open, posting the comment inline. The LLM does not need to reason about this at all.

**Estimated token savings:** ~80–120 tokens per invocation (the conditional logic and the decision to close).

**LLM Tax:** Light

**Implementation language:** Bash (trivially simple) or added as a function in the existing Python scripting pattern.

**Pre-pass potential:** No — this is a post-merge cleanup step, not a pre-pass.

**Standalone value:** Low — too narrow to be reusable outside this workflow.

**Reuse across skills:** Low — specific to merge-and-close patterns in this workflow.

---

### Finding 3 — Coverage Gate: Coverage output parsing (Medium)

**File:** `references/03-coverage-gate.md`, lines 22–33

**What the LLM currently does:** Executes the coverage run command, then parses the coverage tool's text output to extract an overall percentage and identify uncovered files/paths for Sentinel's brief.

**The determinism test:** Extracting a numeric percentage from coverage tool output (e.g., `pytest-cov`'s `TOTAL ... 68%` line or Jest's `All files | 65.2`) is a pattern-matching operation — given identical tool output, the extracted number is always the same. Listing uncovered files is equally deterministic.

**What a script would do instead:** A `parse-coverage-report.py` script accepts the raw coverage output via stdin (or a report file path), extracts the overall percentage and uncovered-file list, and emits compact JSON. The LLM receives `{"coverage_pct": 65, "uncovered": ["src/foo.py", "src/bar.py"]}` instead of raw multi-line tool output.

**Estimated token savings:** ~150–400 tokens per invocation. Coverage tool output is verbose — `pytest --cov` with `--cov-report=term-missing` produces dozens of lines; Jest coverage tables can run 50–100 lines. Extracting the key numbers from this noise consumes meaningful LLM context and can introduce parsing errors when output formats vary slightly between tool versions.

**LLM Tax:** Moderate

**Implementation language:** Python (regex-based parsing per tool; tool identity already known from `check-coverage.py` JSON output, so it can be passed as `--tool pytest-cov` etc.)

**Pre-pass potential:** Yes — `check-coverage.py` already tells the LLM which tool will run. A companion `parse-coverage-report.py` could accept `--tool` as an argument and run as a post-processor immediately after the coverage command, feeding compact JSON to the LLM rather than raw output. These two scripts form a natural pair.

**Standalone value:** High — coverage parsing is a cross-project utility. Any workflow that gates on coverage needs this.

**Reuse across skills:** High — any skill in the suite that checks coverage (agent-dev, shift-left-dev, future CI-validation skills) would benefit from a shared parser.

---

## Aggregate Savings

| Finding | Severity | Tokens Saved / Invocation |
|---------|----------|--------------------------|
| Entry Gate prerequisite validation | Moderate | 250–350 |
| Coverage output parsing | Moderate | 150–400 |
| Merge & Close issue-close verification | Light | 80–120 |
| **Total** | | **480–870 tokens per full loop iteration** |

A workflow that loops twice (one coverage gap, one Gauntlet finding) would save roughly 1,000–1,700 tokens in deterministic work alone — before accounting for improved LLM accuracy from receiving compact structured JSON instead of raw tool output.

The highest-ROI investment is a `check-prerequisites.py` script for the Entry Gate (runs on every invocation, straightforward to implement, consistent with the existing scripting pattern) and a `parse-coverage-report.py` companion to `check-coverage.py` (high reuse potential, eliminates the noisiest raw output the LLM currently has to parse).
