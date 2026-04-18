# Script Opportunity Analysis — shift-left-dev

## Existing Scripts Inventory

The skill already has a strong scripting foundation — four Python scripts cover the main deterministic operations:

| Script | Purpose |
|--------|---------|
| `scripts/check-prerequisites.py` | Validates issue state (GitHub API), design file, test plan file, subagent availability |
| `scripts/check-coverage.py` | Detects project language from indicator files, returns tool + run command as JSON |
| `scripts/parse-coverage-report.py` | Parses raw coverage output (pytest-cov, Jest/Vitest, Go, JaCoCo) into compact JSON |
| `scripts/check-issue-closed.py` | Checks issue state post-merge, detects closing keywords in PR body |

All four scripts follow the correct pattern: they are invoked by prompts, return structured JSON to stdout, and keep the LLM entirely out of deterministic work. Test coverage in `scripts/tests/` exists for all four scripts.

---

## Assessment

This skill places intelligence well. Every operation that can be scripted is already scripted: prerequisite validation, language detection, coverage parsing, and issue-close verification are all handled by Python scripts before the LLM sees any output. The prompts themselves are thin coordinators that interpret script JSON and branch on the result — they do not perform validation or parsing themselves.

The remaining LLM work is genuinely judgment-driven: briefing subagents, interpreting re-entry context, routing halt conditions, and composing human-readable messages. There are a small number of remaining deterministic operations that scripts could absorb, described below.

---

## Key Findings

### Finding 1 — PR State Check Embedded in Prompt Instruction

**Severity:** Low
**File:** `references/02-development.md`, lines 23–26
**Category:** Comparison / Structure Check

The prompt for Stage 2 re-entry tells the LLM: "Verify the existing PR is still open: `gh pr view {pr} --json state --jq '.state'`". The LLM runs this command and then checks whether the returned state is `"OPEN"`, branching to a halted JSON output or an interactive halt.

This is deterministic: given a PR number, the state is either OPEN or not, and the correct branch is fully determined by that. The LLM is spending tokens reading the instruction, formatting the command, interpreting the output string, and composing the halt JSON.

A one-function extension to `check-prerequisites.py` (or a standalone `check-pr-state.py`) could accept `--pr {pr}` and return `{"state": "OPEN"}` or `{"state": "CLOSED", "action": "halt", ...}`, eliminating the LLM from this branch entirely.

**Estimated token savings:** ~60–80 tokens per re-entry loop (light LLM tax — the operation is small but repeated on every loop iteration beyond the first).
**Implementation language:** Python (extend `check-prerequisites.py`) or Bash one-liner.
**Pre-pass potential:** No — this is a gate check, not a data reduction.

---

### Finding 2 — Diff-Cover Installation Check Delegated to LLM

**Severity:** Low
**File:** `references/03-coverage-gate.md`, lines 46–48
**Category:** Validation / Structure Check

The coverage gate prompt tells the LLM: "First verify diff-cover is installed: `diff-cover --version`. If not installed, run `pip install diff-cover` before proceeding." The LLM is checking tool presence via a subprocess call and interpreting the return code to decide whether to install.

Tool presence detection is completely deterministic. The `check-coverage.py` script already handles the analogous problem of detecting whether coverage tools are installed (via `install_command`). A `--check-diffcover` flag on that script, or a two-line addition to any pre-stage script, would absorb this check without LLM involvement.

**Estimated token savings:** ~50–80 tokens (light; this branch only runs when coverage is below threshold and the project qualifies for diff-cover).
**Implementation language:** Python (add to `check-coverage.py` or a new `check-diffcover.py`).
**Pre-pass potential:** No — this is a presence check, not data extraction.

---

### Finding 3 — PR List Fallback Resolution in Prompt

**Severity:** Low
**File:** `references/02-development.md`, lines 33–34
**Category:** Data Extraction / Structure Check

When Forge signals completion without a PR, the prompt says: "run `gh pr list --head feature/issue-{n}-* --json number,state` to check for an existing PR on the feature branch. If one exists, use it."

This is a deterministic lookup — given an issue number, either a matching PR exists on the expected branch pattern or it does not. The LLM extracts the PR number from JSON, checks the `state`, and assigns `{pr}`. All of this is table-stakes JSON parsing.

A `find-pr.py --issue {n} --project-root {project-root}` script could return `{"pr": N, "state": "OPEN"}` or `{"pr": null}`, reducing the LLM's role to interpreting one boolean.

**Estimated token savings:** ~80–120 tokens per invocation (moderate; only runs in Forge's edge case but the extraction logic is entirely deterministic).
**Implementation language:** Python or Bash (`gh pr list | jq`).
**Pre-pass potential:** No — gate check, not data reduction.

---

### Finding 4 — State File Read/Write JSON Managed by LLM

**Severity:** Low
**File:** `SKILL.md`, lines 41–45 (state writes section)
**Category:** Transformation / Data Extraction

The skill instructs the LLM to write `.shift-left-state-{n}.json` after every stage transition — constructing the JSON with current values of `{issue}`, `{stage}`, `{loop_count}`, `{pr}`, `{last_re_entry_reason}`, and `{updated_at}`. On auto-resume, the LLM reads the file and restores those variables.

The state file format is fully specified and deterministic. A `manage-state.py --write --issue {n} --stage N --loop-count N --pr {pr} --reason "..."` and `manage-state.py --read --issue {n}` script pair would make this zero-token. The LLM would pass values it already holds as CLI flags rather than formatting JSON directly.

**Estimated token savings:** ~100–150 tokens across the full workflow lifecycle (state is written at every stage boundary and on resume). Individually each write is ~30–40 tokens, but it happens 5+ times per run.
**Implementation language:** Python (simple JSON read/write with pathlib).
**Pre-pass potential:** Yes — the `--read` mode could emit structured JSON that the LLM consumes directly, replacing the file-reading instruction in the resume path.
**Standalone value:** High — a state manager is independently useful as a debuggable artifact. Operators can inspect state files; a script with `--read` is self-documenting.

---

### Finding 5 — Completion JSON Composed by LLM

**Severity:** Low
**File:** `references/05-merge-close.md`, lines 30–44
**Category:** Transformation

The merge-close stage instructs the LLM to write `issue-{n}-completion.json` by constructing JSON with `{n}`, `{pr}`, today's date, the coverage percentage from Stage 3, and `{loop_count}`. The format is fully specified and static aside from variable substitution.

This is pure template substitution — no judgment required. The state management script from Finding 4 could double as a completion writer: `manage-state.py --write-completion --issue {n} --pr {pr} --coverage X --loops N`.

Alternatively, the same `manage-state.py --finalize` could write the completion file and delete the state file as an atomic operation, removing both from LLM instruction.

**Estimated token savings:** ~60–80 tokens per completion.
**Implementation language:** Python (extend the state manager from Finding 4).
**Pre-pass potential:** No — this is a terminal write, not a data source.

---

## Aggregate Savings

| Finding | Severity | Frequency | Estimated Tokens Saved/Run |
|---------|----------|-----------|---------------------------|
| 1 — PR state check | Low | Per loop re-entry (0–2×) | 60–160 |
| 2 — diff-cover install check | Low | Per coverage-fail run | 50–80 |
| 3 — PR list fallback | Low | Rare edge case | 80–120 |
| 4 — State file read/write | Low | 5–7 writes per run | 150–280 |
| 5 — Completion JSON write | Low | Once per run | 60–80 |
| **Total per run** | | | **~400–720 tokens** |

All findings are Low severity. None approach the 500-token threshold for High — this is a well-scripted skill. The highest-value opportunity is consolidating Findings 4 and 5 into a single `manage-state.py` script, which would also improve operational debuggability by centralizing state mutation. The remaining findings (1, 2, 3) are minor and worth addressing only if this skill runs at high volume or as part of a larger scripting pass.
