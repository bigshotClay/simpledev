# Skill Cohesion Analysis: shift-left-dev

**Scan type:** Skill Cohesion & Alignment
**Skill path:** `/Users/clay/Development/simpledev/skills/shift-left-dev`
**Date:** 2026-04-18

---

## Assessment

`shift-left-dev` is a well-cohered orchestration skill with a clearly stated purpose and stages that build on each other in logical sequence. The loop-back architecture (Stages 3 and 4 both routing to Stage 2) is intentional and correctly designed, and the loop invariant is well-enforced. The skill's greatest weakness is a structural asymmetry: its SKILL.md describes itself as a process conductor for three named subagents, yet the workflow has no mechanism for the conductor to handle a missing or unprovisioned subagent gracefully before it tries to invoke one — the failure handling section exists but is reactive, not proactive.

---

## Cohesion Dimensions

| Dimension | Score | Notes |
|---|---|---|
| Stage Flow Coherence | **Strong** | Linear progression with well-defined loop-back points; each stage produces exactly what the next stage needs |
| Purpose Alignment | **Strong** | Stated role as "process conductor" is accurately reflected across all stages |
| Complexity Appropriateness | **Strong** | Five stages for a multi-phase TDD loop with three subagents and a loop cap is appropriate |
| Gap & Redundancy Detection | **Moderate** | One meaningful gap: no proactive subagent availability check before Stage 2 invocation |
| Dependency Graph Logic | **Strong** | Stage ordering is strict and correct; no unnecessary parallelism opportunities are missed given the sequential nature of TDD |
| External Skill Integration | **Moderate** | Three external agents are well-described and output contracts are defined, but availability is never validated upfront — only on failure |

---

## Key Findings

### Coverage: diff-cover dependency is implicit (Medium)

**Affected area:** Stage 3 (`03-coverage-gate.md`), the "legacy coverage debt" fallback

**What's wrong:** The fallback path at Stage 3 instructs the skill to run `diff-cover coverage.xml --compare-branch=main --fail-under=70`, but `diff-cover` is never declared as a dependency and is not mentioned in the skill's overview, prerequisites, or entry gate. If `diff-cover` is not installed and the project has legacy coverage debt, the fallback silently fails or errors. The `check-coverage.py` script correctly returns `install_command` for the primary tool, but there is no install path for `diff-cover`.

**How to improve:** Either add a `diff-cover` availability check to `check-coverage.py` (alongside the primary tool check) or add a note in Stage 3 that instructs the model to attempt install (`pip install diff-cover`) before running and to handle not-installed gracefully with a clear message.

---

### No proactive subagent availability check before first invocation (Medium)

**Affected area:** SKILL.md "Subagent Failure Handling" section; Stage 2 (`02-development.md`)

**What's wrong:** The skill correctly documents reactive failure handling (halt with recovery instructions when a subagent crashes), but there is no pre-flight check that the three required subagents (`agent-dev`, `agent-shift-left`, `agent-code-review-gauntlet`) are actually available. This means a user can pass the Entry Gate successfully and then fail mid-Stage-2 simply because Forge is not installed. The Entry Gate is purpose-built for this kind of front-loading of failure, but it only checks issue number, design doc, and test plan.

**How to improve:** Add subagent availability checks to `check-prerequisites.py` or to the Entry Gate stage. Even a soft check — verifying that the named skill files exist in the skills directory — would catch a common misconfiguration before the user has spent time on design and test-plan artifacts.

---

### Loop cap halt message doesn't surface Gauntlet report path (Low)

**Affected area:** SKILL.md loop iteration cap section

**What's wrong:** When the loop cap fires at iteration 4, the halt message tells the user to "review the Gauntlet's latest findings manually" but doesn't tell them where that file is. The Gauntlet writes its report to `{project-root}/planning/reviews/issue-{n}-{YYYY-MM-DD}.md` — that path is known at halt time and should be included in the message.

**How to improve:** Expand the halt message to include: "The Gauntlet's latest review is at `{project-root}/planning/reviews/issue-{n}-*.md` and any shadow patch at `{project-root}/planning/shadows/issue-{n}-*.md`."

---

### `{communication_language}` config is declared but never loaded (Low)

**Affected area:** All reference files (01–05), preamble config block

**What's wrong:** Every stage reference file opens with `> Config: Use {communication_language} for all output.` but the SKILL.md "On Activation" section only loads `_bmad/config.yaml` and `_bmad/config.user.yaml`. Whether `communication_language` is actually defined in those config files is undocumented, and there is no fallback instruction (e.g., "default to English"). If the config key is absent, the template substitution silently produces the literal string `{communication_language}`.

**How to improve:** Either document the expected config key name explicitly in the Overview section, or add a fallback default in SKILL.md: "If `communication_language` is not set, default to English."

---

### `parse-coverage-report.py` Go support returns empty `uncovered` list (Low)

**Affected area:** `scripts/parse-coverage-report.py`, Go parser; Stage 3 Sentinel brief

**What's wrong:** The Go coverage parser (`_parse_go`) correctly extracts the overall percentage but always returns `"uncovered": []`. When the coverage gate fails for a Go project and the skill briefs Sentinel with "uncovered paths from files changed in this PR," that list will be empty. Sentinel receives a coverage gap notification with no file-level detail, reducing the quality of the test plan expansion.

**How to improve:** Augment the Go parser to read the `coverage.out` profile (produced by `-coverprofile=coverage.out`) and extract uncovered packages or functions. Alternatively, document this limitation in Stage 3 so the model knows to ask the user for uncovered file details when the tool is `go-test` and `uncovered` is empty.

---

### `check-issue-closed.py` uses case-sensitive "closes" keyword matching (Low)

**Affected area:** `scripts/check-issue-closed.py`

**What's wrong:** The closing-keyword check uses `f"closes #{args.issue}" in pr_body.lower()`. GitHub recognizes multiple closing keywords (`closes`, `fixes`, `resolves`) in various forms including `fix #N` and `resolve #N`. A PR body with "Fixes #42" will be detected correctly because `.lower()` normalizes case, but "Resolves #42" and "Fixed #42" will not be detected. In practice this is a minor issue since auto-close still happens when the PR merges, but the diagnostic output will incorrectly report `pr_has_closes_keyword: false` even when a recognized keyword was present.

**How to improve:** Expand the regex to cover all GitHub-recognized closing keywords: `closes?|fixes?|resolves?`.

---

## Strengths

**Loop invariant design is excellent.** The two routing points (Stage 3 coverage gate and Stage 4 shadow check) each have crisp pass/fail signals (numeric threshold and file existence, respectively) that don't require the orchestrator to interpret subjective output. This is the right design for a loop that must terminate reliably.

**Loop cap with actionable halt message** prevents infinite loops while giving the user a concrete recovery path (`--start-stage 2 --issue {n}`). The loop count is carried forward correctly across re-entries.

**Entry Gate is well-structured.** The decision to fail fast on prerequisite checks before any agent work begins is sound, and the error messages are specific and actionable — each failure code maps to a named artifact and the upstream step that produces it.

**Script-driven automation reduces model ambiguity.** Using `check-prerequisites.py`, `check-coverage.py`, and `parse-coverage-report.py` for deterministic checks means the model only interprets human-legible output, not raw tool output. The JSON-in/JSON-out contracts are clear and consistently applied.

**Headless mode is a genuine feature, not an afterthought.** The `--headless` flag and `--start-stage` resume capability are both documented in SKILL.md and correctly threaded through Stage 5's completion summary. This makes the skill usable in CI pipelines without modification.

**Stage 4 routing signal is elegant.** Using shadow file existence (`ls {project-root}/planning/shadows/...`) rather than report content parsing as the routing signal is robust: a file either exists or it doesn't. This avoids model misinterpretation of review severity levels.

---

## Creative Suggestions

**Suggestion: Emit a machine-readable loop log.** At each Stage 2 re-entry, append a structured JSON line to `{project-root}/planning/loops/issue-{n}-loop-log.jsonl` recording: `loop_count`, `re_entry_reason`, `coverage_pct` (if from Stage 3), `shadows_addressed` (if from Stage 4), and `timestamp`. This costs almost nothing but gives the user (and any downstream tooling) a full audit trail of why the loop iterated, which is invaluable for debugging convergence failures.

**Suggestion: Add a "fast-pass" skip for trivial issues.** For issues where the Gauntlet approved on the first pass and coverage was ≥70% immediately, the total loop path is Entry Gate → Development → Coverage Gate → Review → Merge. Consider an optional `--fast` flag that merges immediately on Gauntlet approval without prompting the user, making the fully automated headless path even smoother for teams running this in CI.

**Suggestion: Surface coverage trend across loop iterations.** When re-entering Stage 2 from a coverage gap, the skill carries forward the re-entry reason but not the coverage history. Adding `"coverage_history": [{"loop": 1, "pct": 62.1}, {"loop": 2, "pct": 68.4}]` to the loop log (see above) would let Sentinel see whether coverage is trending upward (normal case) or stalling (systemic gap). A stalling trend might warrant an early loop-cap warning before iteration 4.

**Suggestion: Add a "skip coverage gate" escape hatch for brownfield projects.** The diff-cover fallback is a good start for legacy debt, but some projects cannot realistically reach 70% on changed lines in a single issue. A config key (`shift_left.coverage_gate: skip`) with an explicit override in `config.yaml` would let teams onboard the workflow without being blocked on coverage, while keeping the gate enforced by default for greenfield work.
