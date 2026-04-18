# Script Opportunities Analysis — shift-left-dev

## Existing Scripts Inventory

No `scripts/` directory exists under `skills/shift-left-dev/`. However, SKILL.md and all stage reference files reference a `scripts/` directory that is presumed to live at `{project-root}/scripts/` — i.e., in the consuming project, not bundled with the skill itself. The scripts referenced across the skill are:

| Script | Called From | Purpose |
|--------|------------|---------|
| `scripts/state.py` | SKILL.md, 02, 03, 04, 05 | State file read/write |
| `scripts/check-prerequisites.py` | 01-entry-gate.md | Validates issue, design, test plan existence |
| `scripts/stage2-pre-check.py` | 02-development.md | Checks for an existing open PR before invoking Forge |
| `scripts/check-coverage.py` | 03-coverage-gate.md | Detects language and coverage tool |
| `scripts/parse-coverage-report.py` | 03-coverage-gate.md | Parses coverage output to JSON |
| `scripts/diff-cover-check.py` | 03-coverage-gate.md | Scopes coverage to changed lines |
| `scripts/gauntlet-verify.py` | 04-review.md | Verifies Gauntlet artifacts and routes verdict |
| `scripts/pr-merge-verify.py` | 05-merge-close.md | Confirms PR merge status after a failed merge command |
| `scripts/check-issue-closed.py` | 05-merge-close.md | Determines whether to close the issue |

This skill already has excellent script coverage for its core control-flow operations. The existing scripts handle all the structural checks, coverage parsing, diff-cover scoping, and state management. The design clearly separates LLM judgment from deterministic operations.

---

## Assessment

The shift-left-dev skill is one of the best-instrumented BMad skills examined from a script-vs-LLM intelligence-placement standpoint. Nearly every deterministic operation — state persistence, prerequisite validation, PR status checks, coverage parsing, diff scoping, Gauntlet artifact verification, and issue-close routing — is delegated to Python scripts. The LLM's role is confined to briefing subagents, interpreting unstructured failure output, updating project documentation, and producing the completion narrative. The opportunities below are genuine gaps, not criticisms of the architecture.

---

## Key Findings

### Finding 1 — Project Documentation Update Is Fully LLM-Side with No Script Scaffold

**Severity:** High
**File:** `references/05-merge-close.md`, lines 51–52
**LLM Tax:** Heavy (500–800 tokens per invocation)

**What the LLM is doing:** Stage 5 instructs the LLM to "update any GitHub-tracked progress artifacts for this issue: project board column, milestone progress, wiki progress log, or release notes draft." The instruction is open-ended — the LLM must discover which artifacts exist, determine which apply to this project, then perform the updates.

**What a script would do instead:** A pre-pass script (`scripts/detect-project-artifacts.py --issue {n} --project-root {project-root}`) could enumerate which of the following are configured in the project: GitHub Projects board (via `gh project list`), milestones (`gh api /repos/{owner}/{repo}/milestones`), wiki (`gh api /repos/{owner}/{repo}` → `has_wiki`), release notes draft (`gh release list --draft`). It would return a compact JSON like:

```json
{
  "artifacts": [
    {"type": "project_board", "project_id": 42, "column": "In Progress"},
    {"type": "milestone", "milestone_id": 7, "title": "v1.2"}
  ],
  "actions_required": ["move_project_card", "update_milestone_progress"]
}
```

The LLM would receive this structured artifact inventory and execute the specific gh CLI commands against known IDs — rather than performing discovery itself.

**Token savings:** ~500 tokens per successful Stage 5 (eliminated discovery reasoning).
**Implementation:** Python with `subprocess` calling `gh` CLI, or shell wrapping `gh` JSON flags.
**Pre-pass value:** High — feeds directly to the LLM completion step, reducing its reasoning surface to executing known commands.
**Reuse:** Applicable to any skill that closes a GitHub issue (e.g., the Architect agent, standalone merge tools).

---

### Finding 2 — Completion Summary JSON Is Assembled by the LLM with Inline String Substitution

**Severity:** Medium
**File:** `references/05-merge-close.md`, lines 54–76
**LLM Tax:** Moderate (150–250 tokens per invocation)

**What the LLM is doing:** Stage 5 asks the LLM to assemble and write a completion summary JSON by substituting `{pr}`, `{coverage_pct}`, `{loop_count}`, `{loop_history}`, today's date, and the PR URL (obtained via a `gh pr view` call) into a template. This is deterministic given those values.

**What a script would do instead:** A `scripts/write-completion-summary.py` script accepting `--issue {n} --pr {pr} --coverage-pct {X} --loop-count {N} --loop-history '{[...]}' --review-report {path}` would assemble and write the JSON itself, returning `{"written": true, "path": "..."}`. The LLM invokes one script call instead of constructing JSON by hand.

**Token savings:** ~150 tokens per Stage 5 invocation (eliminated template-fill reasoning and JSON construction).
**Implementation:** Python `json.dump` with `datetime.date.today()` and `subprocess` calling `gh pr view --json url`.
**Pre-pass value:** Low — this is post-processing, not pre-processing.
**Standalone value:** High — the script is a clean, testable artifact writer useful independently.
**Reuse:** Could be a shared utility across any BMad skill that emits completion summaries.

---

### Finding 3 — Loop History Table Rendering in Interactive Mode Is LLM-Side Formatting

**Severity:** Low
**File:** `SKILL.md`, lines 130–131
**LLM Tax:** Light (~60–80 tokens per invocation when loop cap is hit)

**What the LLM is doing:** When the loop cap is reached in interactive mode, the LLM is instructed to "Print `{loop_history}` as a table (Loop | Re-entry reason | Coverage % | Tests added)." The `{loop_history}` is a JSON array already in the state file. Formatting a JSON array as a markdown table is fully deterministic.

**What a script would do instead:** `scripts/state.py` already reads the state file. Adding a `--format-history-table` flag (or a separate `scripts/format-loop-history.py`) would produce the markdown table directly, which the LLM prints verbatim.

**Token savings:** ~60 tokens on loop-cap hits only (low-frequency path).
**Implementation:** 5-line addition to `state.py` — iterate the `loop_history` array and format as a markdown table.
**Pre-pass value:** None — this is terminal output, not a pre-pass.
**Standalone value:** Low.
**Reuse:** No.

---

### Finding 4 — Post-Merge CI Status Interpretation in Stage 5

**Severity:** Low
**File:** `references/05-merge-close.md`, lines 42–44
**LLM Tax:** Light (~50–80 tokens per invocation)

**What the LLM is doing:** Stage 5 runs `gh run list` and asks the LLM to check if `status` is `completed` and `conclusion` is not `success` or `skipped`, then emit a soft notice. This is a conditional check on two string fields — fully deterministic.

**What a script would do instead:** `scripts/check-ci-status.py --branch {base_branch}` would return `{"action": "none"}` or `{"action": "warn", "conclusion": "failure"}`. The LLM routes on the JSON key, identical to the existing `check-issue-closed.py` pattern already used in Stage 5.

**Token savings:** ~60 tokens per Stage 5 invocation.
**Implementation:** Python with `subprocess` calling the same `gh run list` command already in the prompt.
**Pre-pass value:** None.
**Standalone value:** Moderate — useful as a standalone CI health check.
**Reuse:** Any skill that merges a PR could benefit from a post-merge CI check script.

---

### Finding 5 — Context Guard State Restoration Across Multiple Stage Files

**Severity:** Low
**File:** `references/02-development.md` lines 16–20, `references/03-coverage-gate.md` lines 14–19, `references/04-review.md` lines 14–19, `references/05-merge-close.md` lines 14–19
**LLM Tax:** Light (~30–50 tokens each time triggered, but rarely triggered in practice)

**What the LLM is doing:** Each stage file contains an identical Context Guard block that checks whether specific variables are in context, and if not, calls `scripts/state.py read` and restores them. The check itself — "are these variable names in my current context?" — is an LLM judgment about its own state that has no script equivalent. However, the prose description of what to check is duplicated across four files.

**What a script would do instead:** This pattern is already correctly delegated — the actual read is done by `scripts/state.py`. The duplicate prose is a prompt-craft issue rather than a script-opportunity issue. No new script is needed, but the guard block could be replaced by a single one-line instruction referencing a shared definition.

**Token savings:** ~25 tokens per stage file by collapsing the guard to a one-liner.
**Implementation:** Not a script — a prompt-craft consolidation. Noted here for completeness.
**Pre-pass value:** None.

---

## Aggregate Savings

| Finding | Frequency | Per-Invocation Savings | Estimated Savings Over 10 Issues |
|---------|-----------|----------------------|----------------------------------|
| 1 — Project artifact discovery | Every Stage 5 | ~550 tokens | ~5,500 tokens |
| 2 — Completion summary JSON | Every Stage 5 | ~180 tokens | ~1,800 tokens |
| 3 — Loop history table | Loop-cap hits only | ~70 tokens | ~70 tokens (1 hit est.) |
| 4 — Post-merge CI check | Every Stage 5 | ~65 tokens | ~650 tokens |
| 5 — Context guard consolidation | Rarely triggered | ~25 tokens | ~100 tokens |
| **Total** | | | **~8,120 tokens** |

Findings 1 and 2 dominate the savings. Finding 1 (project artifact discovery) is the highest-value script opportunity not already covered and represents a genuine intelligence-placement error — project board/milestone discovery is deterministic API enumeration, not LLM judgment.
