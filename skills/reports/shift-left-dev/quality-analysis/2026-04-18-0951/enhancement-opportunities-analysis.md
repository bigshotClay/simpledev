# Enhancement Opportunities Analysis — shift-left-dev

**Scanner:** DreamBot (Creative Edge-Case & Experience Innovation)
**Date:** 2026-04-18
**Skill:** shift-left-dev

---

## Skill Understanding

`shift-left-dev` is a TDD process conductor that orchestrates three specialized subagents — Forge, Sentinel, and the Gauntlet — through a five-stage development loop for GitHub Issues. Its primary user is a developer (or CI pipeline) who has already produced a design doc and initial test plan and wants the full contract→test→code→review→merge lifecycle handled autonomously. The skill's core assumptions are: the workflow always starts from a prepared GitHub Issue with upstream artifacts in place, subagents are always available and well-behaved, and development converges within three loop iterations.

---

## User Journeys

### First-Timer

**Narrative:** A developer who just heard about shift-left workflow reads the description and types `start development`. They have an issue number in mind but haven't run the Architect or Sentinel yet. The entry gate fires, the prerequisites check fails, and they get a message telling them to run `agent-architect` first.

**Friction points:**
- The error message is accurate but the user doesn't know whether to run `agent-architect`, then `agent-shift-left`, then come back, or whether those agents can be invoked from inside this skill. There's no map.
- "Run Sentinel (`agent-shift-left`) to generate the test plan, then rerun this skill" is two separate invocations the user must remember and sequence. No scaffolding.
- If the user is truly new and types `shift-left-dev` without `--issue`, interactive mode prompts for the issue number — good. But what follows is a cold, technical validation output with no context about what the skill is doing or what to expect next.

**Bright spots:** The entry gate's failure messages are specific and actionable. Soft warnings vs hard halts are correctly differentiated.

---

### Expert

**Narrative:** A senior dev has been using this skill for weeks. They have a complex issue requiring frequent coverage-gap loops. They want to skip the confirmation ceremonies and get to the loop quickly.

**Friction points:**
- There is no `--dry-run` to preview which stages will run before committing.
- The `--refresh-design` flag is tracked as a single-use per issue (state file), but there's no way to preview whether the current run will invoke the Architect or not — the expert just has to know. A `--status` subcommand showing current state file contents would be extremely useful.
- When a loop cap is hit, the expert gets a table of loop history and a pointer to the Gauntlet report. That's good. But there's no way to selectively replay *only* the coverage gate (e.g., after manually adding tests) without running the full Stage 2 Forge invocation again. `--start-stage 3` does exist but isn't prominently surfaced at the halt message.
- The expert who wants to use a non-standard branch naming convention (not `feature/issue-{n}-{slug}`) has no override flag — the branch name is entirely Forge's decision.

**Bright spots:** `--start-stage`, `--coverage-command`, and environment variable fallbacks show genuine power-user consideration. The headless mode is well-specified.

---

### Confused User

**Narrative:** A user invokes this skill from a directory that is not the project root — it's a subdirectory of the repo. `git rev-parse --show-toplevel` succeeds, so the skill proceeds. But `_bmad/config.yaml` might be at the repo root while the user's mental model of `{project-root}` is different.

**Friction points:**
- The skill resolves `{project-root}` from git, which is correct, but never confirms the resolved path with the user in interactive mode. A first-time user in a monorepo subpackage could be confused when `planning/` is rooted two directories above them.
- If a user invokes the skill with the wrong issue number — one that exists but belongs to someone else or another project — the entry gate passes. There's no "is this the right issue?" confirmation before Stage 2 launches.
- The confused user who types `--help` will get nothing from this skill — there's no help/usage text path defined. They're left with the raw SKILL.md if they know to find it.

**Bright spots:** The `--abandon` flag is a genuine escape hatch for the user who realizes mid-loop they're working on the wrong thing.

---

### Edge-Case User

**Narrative:** A user has an issue that requires changes across multiple PRs (e.g., a large refactor split into parts). They invoke `shift-left-dev` for issue #42 — which already has a prior PR that was merged. Stage 2's `stage2-pre-check.py` finds no open PR and proceeds with fresh Forge invocation, which is correct — but Forge may inherit confusion from stale artifacts in `planning/designs/` or `planning/test-plans/` left from the previous partial work.

**Friction points:**
- There's no artifact freshness check. If `issue-{n}-design.md` was written three weeks ago and the issue has since been updated, the skill proceeds on stale context with no warning.
- When the coverage command produces valid output but `parse-coverage-report.py` can't parse it (e.g., a new coverage tool format), the failure is unhandled by name — it falls into the generic subagent failure path, which is correct mechanically but gives the user no clue that the parser is the problem.
- If `{coverage_xml_path}` doesn't exist when diff-cover is invoked, the diff-cover script's behavior depends on its own error handling. The skill has no pre-flight check for this file's presence before invoking.
- The `{loop_history}` array grows unboundedly in the state file. For a long-running issue with many manual restarts, this could contain dozens of entries — no cap or truncation is mentioned.

**Bright spots:** The diff-cover scoping for legacy codebases is a genuinely thoughtful edge case, not something most workflow builders consider.

---

### Hostile Environment

**Narrative:** A user is running `shift-left-dev` in a CI environment where the `gh` CLI is authenticated but has rate limits. Partway through Stage 5, `gh pr merge` succeeds, but the post-merge CI check hits a rate limit and returns a non-zero exit code. The skill interprets this as a CI conclusion failure and prints a soft notice — but the real issue is the API rate limit, not a broken branch.

**Friction points:**
- The post-merge CI check (`gh run list`) is not wrapped in a retry or timeout mechanism. A transient rate limit produces a misleading "CI is failing" notice.
- If the network drops between state file write and subagent invocation in Stage 2, the state file records Stage 2 but Forge was never actually briefed. On resume, the skill finds an open PR (none exists) — `stage2-pre-check.py` returns `pr_found: false` and tries a fresh Forge invocation — which is correct, but only if the state file's stage is handled gracefully. There could be a race condition between what the state file records and what actually happened.
- Context compaction is a real risk in long loops (3 iterations × multiple subagent handoffs). If compaction drops the `{loop_history}` or `{loop_count}` from context mid-loop, the skill relies on the state file — but the state file read only happens at activation, not at every stage transition. The "Context Guard" in Stage 5 shows the builder knows this is a risk, but it exists only in Stage 5. Stages 2, 3, and 4 have no equivalent guard.
- If Forge opens a PR but crashes before returning the PR number, `{pr}` is never recorded. `stage2-pre-check.py` would discover the open PR on the next run — but only if the user reruns the skill. There's no automatic retry path.

**Bright spots:** The state file as single source of truth is a strong resilience pattern. The per-stage failure classification (`transient|permanent|unknown`) is genuinely useful for automated retry orchestration.

---

### Automator

**Narrative:** A CI pipeline wants to run `shift-left-dev --headless --issue 42` after every Architect/Sentinel run. It expects a parseable JSON exit and wants to chain the PR URL into a downstream deployment check.

**Friction points:**
- The headless success output includes `pr` (the PR number) but not `pr_url`. A downstream system wanting to post the PR URL to Slack or open it in a browser must reconstruct the URL from the repo name and PR number — that reconstruction isn't documented.
- The headless spec shows `artifacts` on success (design, test plan, review report paths) — but doesn't include the completion summary JSON path (`planning/reviews/issue-{n}-completion.json`). A downstream system wanting to read the completion summary doesn't know where to find it from the output alone.
- There's no `--timeout` flag. A headless invocation that hangs in Stage 3 (coverage command running indefinitely) has no built-in escape. The automator must wrap the entire invocation in an external timeout.
- Substep heartbeats include `elapsed_seconds` but it's unclear what this is relative to — the start of the stage? The start of the entire invocation? No epoch/anchor is emitted in the initial `in_progress` line.
- The headless spec's `halted` exit uses `exit_reason` values (`loop_cap`, `entry_gate_failure`, `pr_state_unexpected`, `language_undetected`) but the `failed` exit only lists two (`subagent_failure`, `missing_required_arg`). The corrupt state file halt emits `corrupt_state_file` which doesn't appear in the spec's `failed` enum. An automator parsing `exit_reason` strictly would break on this undocumented value.

**Bright spots:** The headless mode is impressively well-specified compared to most skills. The failure_class taxonomy is exactly what a retry orchestrator needs. Environment variable fallbacks are automation-friendly.

---

## Headless Assessment

**Level: Headless-ready**

This skill already has a formal headless mode with a complete JSON output contract, a dedicated spec file, environment variable fallbacks, and structured failure exits. The heavy lifting is done. The remaining gaps are polish, not architecture:

- `pr_url` missing from success output
- Undocumented `exit_reason` values
- No `--timeout` flag
- Ambiguous `elapsed_seconds` anchor
- Context guards missing from Stages 2–4 (only present in Stage 5)

A minimal headless invocation today would need: `--headless --issue {n}`. Optional but useful: `--coverage-threshold`, `--coverage-command`, `--base-branch`. Nothing about the core flow requires interactivity to function.

---

## Key Findings

### 1. Missing Context Guards in Stages 2, 3, and 4

**Severity:** high-opportunity
**Area:** Resilience / State integrity

**What was noticed:** Stage 5 has an explicit Context Guard: "if `{pr}`, `{coverage_pct}`, `{loop_count}`, or `{base_branch}` are not in context, restore from state file." This is a direct acknowledgment that context compaction can silently drop state. But Stages 2, 3, and 4 — which are arguably more at risk because they run in a longer loop — have no equivalent guard. If compaction drops `{loop_count}` during Stage 3, the loop cap logic silently breaks.

**Suggestion:** Add a lightweight context guard preamble to Stages 2, 3, and 4 matching Stage 5's pattern. It can be a single conditional: "If `{loop_count}` or `{pr}` are not in context, restore from state file before proceeding."

---

### 2. No Upstream Artifact Freshness Check

**Severity:** high-opportunity
**Area:** Entry Gate / User Experience

**What was noticed:** Stage 1 validates that design and test plan files *exist* but not whether they're *fresh*. A developer who runs the Architect 3 months ago, closes the issue, reopens it, and re-invokes shift-left-dev will proceed on a stale design. The issue could have evolved substantially. There's no `last_modified` comparison against the issue's `updated_at`.

**Suggestion:** In the prerequisites check, compare the mtime of `issue-{n}-design.md` against the GitHub issue's `updated_at` timestamp. If the design is older, emit a soft warning: "Design doc is older than the last issue update — consider running `--refresh-design`." Don't halt; just surface the signal.

---

### 3. `exit_reason` Taxonomy Is Incomplete in Headless Spec

**Severity:** high-opportunity
**Area:** Headless contract / Automator experience

**What was noticed:** SKILL.md emits `corrupt_state_file` as an `exit_reason` on the `failed` status, but HEADLESS-SPEC.md lists only `subagent_failure` and `missing_required_arg` for `failed` exits. An automator doing strict enum parsing will receive an undocumented value with no handling guidance. Similarly, SKILL.md's `--abandon` exits without emitting any JSON — a headless caller gets silence on `--abandon`.

**Suggestion:** Add `corrupt_state_file` and `coverage_command_failed` to the `failed` exit_reason enum in HEADLESS-SPEC.md. Document `--abandon` headless behavior: either emit a confirmatory JSON `{"status":"aborted","exit_reason":"abandon_requested","issue":"{n}"}` or explicitly note that `--abandon` is an interactive-only flag.

---

### 4. No `pr_url` in Headless Success Output

**Severity:** medium-opportunity
**Area:** Headless contract / Automator experience

**What was noticed:** The success JSON includes `"pr": "{pr}"` (a PR number) but not `"pr_url"`. Every downstream system that wants to link, open, or post the PR must reconstruct the URL from the repo slug and PR number. That reconstruction is trivial but undocumented, error-prone in multi-remote setups, and shouldn't be the caller's job.

**Suggestion:** Add `"pr_url": "https://github.com/{owner}/{repo}/pull/{pr}"` to the success JSON output. This can be populated from `gh pr view {pr} --json url --jq '.url'` which is already available in Stage 5.

---

### 5. Loop Cap Hit: `--start-stage 3` Not Surfaced

**Severity:** medium-opportunity
**Area:** Expert UX / Loop cap recovery

**What was noticed:** When the loop cap is hit (three iterations without convergence), the interactive halt message directs the user to `--start-stage 2 --issue {n}`. But many loop-cap scenarios arise because coverage is fluctuating just below threshold — the user might want to run Stage 3 alone after manually adding a test, rather than re-invoking Forge (Stage 2) from scratch. The message doesn't mention `--start-stage 3` as an option.

**Suggestion:** Expand the loop cap halt message to offer two recovery paths: "If you want Forge to implement more tests, run `--start-stage 2 --issue {n}`. If you've already added tests manually, run `--start-stage 3 --issue {n}` to re-evaluate coverage without invoking Forge."

---

### 6. No Progress Indicator for Subagent Duration

**Severity:** medium-opportunity
**Area:** Interactive UX / Long-running operations

**What was noticed:** In interactive mode, the user sees `[Shift-Left | Stage 2/5 | Loop 1]` then silence while Forge runs. Forge can take several minutes on a complex issue. There's no "still working..." signal, no elapsed time, no indication that the process is alive. Users will wonder if it hung.

**Suggestion:** In interactive mode, after briefing Forge (or any subagent), emit a single soft status line: "Forge is implementing contracts, tests, and code — this may take a few minutes." This requires no structural change — it's one line before the subagent delegation.

---

### 7. No `--help` / Usage Path

**Severity:** medium-opportunity
**Area:** First-timer experience

**What was noticed:** The skill has a rich set of flags (`--headless`, `--issue`, `--start-stage`, `--coverage-command`, `--coverage-xml-path`, `--coverage-threshold`, `--base-branch`, `--refresh-design`, `--abandon`) with non-obvious interactions. There is no documented `--help` behavior. A first-time user who types `shift-left-dev --help` will get no response.

**Suggestion:** Add a `--help` / `-h` handling block to the "On Activation" → "Arguments" section: if the only argument is `--help`, emit a brief usage summary (flags, descriptions, examples of common invocations) and exit. This is a 10-line addition that removes a common first-timer friction.

---

### 8. `elapsed_seconds` Anchor Is Undefined

**Severity:** low-opportunity
**Area:** Headless spec / Automator experience

**What was noticed:** HEADLESS-SPEC.md shows substep heartbeats with `elapsed_seconds` but never specifies what this is relative to. Is it since the stage began? Since the skill activated? Since the previous heartbeat? An automator building a progress UI or timeout logic can't reliably interpret this field.

**Suggestion:** Add one line to the headless spec: "All `elapsed_seconds` values are seconds since the skill was activated (wall-clock time from the first output line)." This costs nothing to implement and removes ambiguity.

---

### 9. Capture-Don't-Interrupt Pattern Missing in Re-Entry Brief

**Severity:** low-opportunity
**Area:** Stage 2 / Expert UX

**What was noticed:** The re-entry banner to Forge summarizes the re-entry reason and what changed in the test plan. If the user adds context in the same message — "also, I noticed the auth module has a bug" — that signal is lost because the re-entry path doesn't acknowledge or defer it.

**Suggestion:** Add a capture clause: if the user includes additional context alongside a re-entry invocation, acknowledge it and append it to the Forge brief or the state file's `notes` field (if one exists). Forge deserves to know about user-supplied signal, not just the Sentinel update.

---

### 10. Three-Mode Architecture: Guided Mode Missing

**Severity:** low-opportunity
**Area:** Architecture / First-timer experience

**What was noticed:** The skill supports headless (full automation) and interactive (conversational) modes but has no "guided" mode for first-timers: step-by-step walkthrough with explanation at each stage, confirmation before each subagent invocation, and educational context about what's happening and why. Power users don't want this — but first-timers would find it transformative.

**Suggestion:** Consider adding a `--guided` flag that adds a one-paragraph explanation before each stage describing what's about to happen and why it matters, and asks "Ready? [y/n]" before delegating to each subagent. This costs nothing architecturally (it's a presentation layer toggle) and would dramatically lower the barrier for new adopters.

---

## Top Insights

### 1. Context Guards Exist in Stage 5 But Nowhere Else — and That's a Latent Bug

The builder clearly understands that context compaction can drop state mid-loop (hence the Stage 5 Context Guard), but the same risk exists in Stages 2, 3, and 4. A compaction event during a three-iteration loop that drops `{loop_count}` would silently reset the loop cap logic and allow the loop to run indefinitely. This is the single highest-risk gap in the skill because it's invisible — it won't produce an error, just incorrect behavior. Adding matching guards to the other stages is a one-line fix per stage.

### 2. The Headless Contract Is 90% There — and the Last 10% Matters Most to Automators

The headless spec is impressively complete, but the three gaps that remain (`pr_url` missing, `exit_reason` enum incomplete, `elapsed_seconds` anchor undefined) are exactly the fields that automated consumers will try to use first. A CI pipeline that gets a `corrupt_state_file` exit_reason it doesn't recognize will fail loudly. Fixing the spec costs nothing to implement and eliminates a class of integration surprises.

### 3. The Loop Cap Recovery Message Sends Users to the Wrong Stage

When convergence fails after three loops, the most common recovery path is "add more tests and re-check coverage" — which is Stage 3, not Stage 2. Yet the halt message directs all users to `--start-stage 2`, which re-invokes Forge unnecessarily. A two-path recovery message (Stage 2 for Forge, Stage 3 for coverage-only recheck) would save time on the exact scenario where the user is already frustrated by a loop cap.

---

## Facilitative Patterns Check

| Pattern | Status | Assessment |
|---|---|---|
| **Soft Gate Elicitation** | Not applicable | This is a process conductor, not a discovery workflow. No elicitation is performed. |
| **Intent-Before-Ingestion** | Present (partial) | The entry gate validates prerequisites before scanning artifacts. The issue number is gathered before any file reads. Could be stronger: the skill never asks "what's the goal of this issue?" before diving in. |
| **Capture-Don't-Interrupt** | Missing | If a user provides out-of-band context during a re-entry (e.g., "also fix X"), it's not captured. Low impact here since the skill is highly structured, but a notes-capture mechanism would be useful. |
| **Dual-Output** | Present | Headless mode produces machine-readable JSON alongside human-readable narrative. The completion summary JSON is the LLM-optimized distillate. Well executed. |
| **Parallel Review Lenses** | Not applicable | The Gauntlet is already a multi-perspective adversarial reviewer. No additional fanning needed at the skill-conductor level. |
| **Three-Mode Architecture** | Partial | Headless and interactive modes are well-defined. A "guided" mode for first-timers is absent. Low priority given the skill's technical audience, but worth noting. |
| **Graceful Degradation** | Present | Subagent failures are classified and handled with state preservation and recovery instructions. The `failure_class` taxonomy is a strong graceful degradation mechanism. |

**Most valuable pattern to add:** The **Capture-Don't-Interrupt** mechanism for re-entry context, and more prominently, the **Guided mode** for first-time users. Neither is high-priority for this skill's core audience, but both would reduce drop-off among developers who are new to the shift-left workflow.
