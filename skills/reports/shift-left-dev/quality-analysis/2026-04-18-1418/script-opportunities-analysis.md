# Script Opportunity Analysis: shift-left-dev

## Existing Scripts Inventory

The skill already has a strong scripting foundation — four scripts covering the most tokenintensive deterministic operations:

| Script | Purpose | Invoked From |
|---|---|---|
| `scripts/check-prerequisites.py` | Validates issue is open (gh CLI), design doc exists, test plan exists, subagent SKILL.md files present | `references/01-entry-gate.md` |
| `scripts/check-coverage.py` | Detects project language and returns the appropriate coverage tool + run command as JSON | `references/03-coverage-gate.md` |
| `scripts/parse-coverage-report.py` | Parses raw coverage tool output (pytest-cov, Jest/Vitest, Go, JaCoCo) into `{"coverage_pct", "uncovered", "tool_detected"}` | `references/03-coverage-gate.md` |
| `scripts/check-issue-closed.py` | Checks if GitHub issue was auto-closed after merge; inspects PR body for closing keywords | `references/05-merge-close.md` |

These scripts handle what would otherwise be the heaviest deterministic loads in the skill. The pattern is well-established.

---

## Assessment

This skill uses scripts exceptionally well for its highest-cost deterministic operations — prerequisite validation, language detection, coverage parsing, and issue-close detection are all offloaded to Python. The remaining prompt instructions deal primarily with orchestration, routing, and subagent briefing, which are genuinely judgment-dependent. There are three moderate-cost script opportunities remaining: PR state detection in Stage 2, Gauntlet artifact existence checks in Stage 4, and state file read/write that is currently delegated to the LLM. None of these are severe, but the PR state check in particular is a clean script candidate.

---

## Key Findings

### Finding 1 — PR State Check in Stage 2 (Moderate)

**File:** `references/02-development.md`, lines 17–22  
**Severity:** Medium  
**LLM Tax:** ~150–200 tokens per Stage 2 entry (universal PR pre-check runs on every invocation including re-entries)

**What the LLM currently does:** The LLM is instructed to run `gh pr list --head feature/issue-{n}-* --json number,state --jq '.[0]'`, interpret the returned JSON, decide whether to record `{pr}` and take the re-entry path, or proceed with fresh invocation. It also separately runs `gh pr view {pr} --json state --jq '.state'` to validate PR state on re-entry. These are two distinct deterministic decisions: "does an open PR exist for this branch?" and "is a known PR still open?"

**What a script would do:** A `check-pr-state.py --issue {n} --project-root {project-root}` script would run both gh queries, apply both conditionals, and return one of three structured results:
```json
{"status": "no_pr"}
{"status": "open_pr", "pr": 123}
{"status": "pr_unexpected_state", "pr": 123, "state": "MERGED"}
```
The LLM reads the result and routes without needing to interpret shell output or apply the conditional logic itself.

**Estimated token savings:** ~150 tokens per Stage 2 entry (and Stage 2 is entered on every loop iteration — potentially 3+ times per issue).  
**Implementation:** Python (~40 lines)  
**Pre-pass potential:** No — this is a gate check, not a pre-pass for a subsequent LLM step.  
**Standalone value:** Yes — useful as a CI lint check before invoking the skill.  
**Reuse:** Yes — any skill that manages feature branches against issues would benefit.

---

### Finding 2 — Gauntlet Artifact Existence Checks in Stage 4 (Low–Moderate)

**File:** `references/04-review.md`, lines 26–43  
**Severity:** Low–Medium  
**LLM Tax:** ~100–150 tokens per Stage 4 entry

**What the LLM currently does:** After the Gauntlet completes, the LLM runs two `ls` glob commands to check for artifact existence — `ls {project-root}/planning/reviews/issue-{n}-*.md` (to confirm a report was written) and `ls {project-root}/planning/shadows/issue-{n}-*.md` (to determine the routing verdict). It then interprets the output of each and applies routing logic. This is entirely deterministic: file exists or it doesn't.

**What a script would do:** A `check-gauntlet-artifacts.py --issue {n} --project-root {project-root}` script would check both paths, return:
```json
{"review_report": "planning/reviews/issue-42-2026-04-18.md", "shadow_file": null}
```
or `{"review_report": null, "shadow_file": null}` (failure case), or `{"review_report": "...", "shadow_file": "planning/shadows/issue-42-2026-04-18.md"}` (shadow case). The LLM reads the single JSON response and routes without running shell commands or interpreting their output.

**Estimated token savings:** ~100 tokens per Stage 4 entry.  
**Implementation:** Python, ~30 lines  
**Pre-pass potential:** No  
**Standalone value:** Low — narrow to this workflow  
**Reuse:** Moderate — any workflow that routes on Gauntlet output would benefit.

---

### Finding 3 — State File Read/Write in SKILL.md (Low)

**File:** `SKILL.md`, lines 51–59  
**Severity:** Low  
**LLM Tax:** ~80–100 tokens per state transition (state is read/written at every stage boundary)

**What the LLM currently does:** The LLM is responsible for reading and writing a structured JSON state file — parsing it on resume, merging individual fields, and serializing it back at every stage transition. Although the file format is simple, the LLM must correctly track and merge state across multiple variables (`loop_count`, `pr`, `stage`, `last_re_entry_reason`, `coverage_pct`, `coverage_threshold`, `base_branch`, `coverage_xml_path`, `updated_at`). Mismerging state fields is a real failure mode.

**What a script would do:** A `state.py read --issue {n} --project-root {project-root}` and `state.py write --issue {n} --project-root {project-root} --field stage=3 --field loop_count=2 ...` (or a single merged-update form) would make state transitions atomic file operations. The LLM passes in only what changed; the script handles merge + serialize. This also prevents partial-write corruption if the LLM is interrupted mid-state-update.

**Estimated token savings:** ~80 tokens per state transition × ~10 transitions per issue = ~800 tokens across a full successful run.  
**Implementation:** Python, ~60 lines  
**Pre-pass potential:** No  
**Standalone value:** Yes — directly testable; prevents state corruption bugs.  
**Reuse:** Yes — any multi-stage workflow with persistent state would benefit from a shared state-management script.

---

### Finding 4 — Post-merge CI Check in Stage 5 (Low)

**File:** `references/05-merge-close.md`, lines 29–32  
**Severity:** Low  
**LLM Tax:** ~60–80 tokens

**What the LLM currently does:** Runs `gh run list --branch {base_branch} --limit 1 --json status,conclusion --jq '.[0]'` and interprets the result — checking if `status == "completed"` and `conclusion` is not `success` or `skipped`. If both conditions are true, emits a soft notice. This is a fully deterministic two-field check.

**What a script would do:** A `check-post-merge-ci.py --base-branch {base_branch}` script returns `{"status": "ok"}` or `{"status": "unstable", "conclusion": "failure"}`. The LLM reads one field rather than interpreting raw JSON and applying the compound conditional.

**Estimated token savings:** ~70 tokens, one-shot at Stage 5 end.  
**Implementation:** Python or Bash, ~20 lines  
**Pre-pass potential:** No  
**Standalone value:** Low (narrow single check)  
**Reuse:** Moderate — any workflow that merges to a branch and monitors CI would reuse this.

---

## Aggregate Savings

| Finding | Invocations Per Issue | Tokens Per Invocation | Total |
|---|---|---|---|
| Finding 1 — PR state check (Stage 2) | 3 (avg, 3-loop run) | ~175 | ~525 |
| Finding 2 — Gauntlet artifact checks (Stage 4) | 3 (avg) | ~125 | ~375 |
| Finding 3 — State file read/write | ~10 transitions | ~90 | ~900 |
| Finding 4 — Post-merge CI check | 1 | ~70 | ~70 |
| **Total** | | | **~1,870 tokens/issue** |

For a 10-issue sprint, this represents roughly 18,700 tokens of deterministic work currently handled by the LLM. Finding 3 (state management) has the highest aggregate savings and the strongest reliability argument — state corruption from partial writes or field mismerges is a real production risk, not just a token cost.

## Priority Order

1. **Finding 3** (state file script) — highest aggregate savings and eliminates a real reliability failure mode
2. **Finding 1** (PR state check) — clean script candidate, reusable, runs on every loop entry
3. **Finding 2** (Gauntlet artifact checks) — straightforward, removes shell command interpretation from the LLM
4. **Finding 4** (post-merge CI check) — low value, implement only if creating a general CI utilities library
