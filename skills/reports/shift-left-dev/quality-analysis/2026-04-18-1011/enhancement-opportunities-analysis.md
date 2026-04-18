# Enhancement Opportunities Analysis — shift-left-dev

**Scanner:** DreamBot (Creative Edge-Case & Experience Innovation)
**Date:** 2026-04-18
**Skill path:** `skills/shift-left-dev`

---

## Skill Understanding

`shift-left-dev` is a TDD development loop conductor that sequences three specialist agents — Forge (implementation), Sentinel (test planning), and the Gauntlet (adversarial review) — from a validated GitHub issue through to a merged PR. Its primary user is a developer (or orchestrating pipeline) who has already produced an architecture design and a test plan, and wants the mechanical enforcement of "tests before code, then coverage gate, then adversarial review" without managing the loop themselves. The skill's central assumption is that all upstream artifacts exist and are well-formed before the skill activates; it does not attempt to produce them, only to consume and validate them.

---

## User Journeys

### 1. The First-Timer

A developer discovers shift-left-dev and runs it for the first time on a feature branch. They know they have an open issue but aren't sure whether the design and test plan files are in the right places.

**Entry friction:** The skill requires both `planning/designs/issue-{n}-design.md` and `planning/test-plans/issue-{n}-plan.md` to already exist. The first-timer likely doesn't have either, or has them in a non-standard location. Stage 1's error messages tell them to run `agent-architect` and `agent-shift-left` — but if those agents don't exist in the project, they hit a brick wall with no guidance on how to bootstrap from scratch. The prerequisites script checks for agents and emits a soft warning, but there's no "here's how to get started from zero" narrative.

**Mid-flow:** If they make it to Forge, the handoff is opaque — Forge receives a brief with three artifact paths. If the design doc is shallow or incomplete, Forge may produce poor implementation without any feedback loop back to the user before Stage 3.

**Exit satisfaction:** Completing Stage 5 produces a clear completion summary and narrative. The first-timer will feel satisfied here — but may never reach it.

**Bright spots:** The prerequisites check is genuinely helpful; it enumerates exactly what's missing. The interactive mode halt messages are specific and actionable.

---

### 2. The Expert

A developer who has run this loop a dozen times. They know the issue, have strong opinions about the architecture, and want to get to code quickly.

**Entry friction:** None — they'll invoke with `--issue {n}` and move. But: if their design is slightly wrong and they figure it out mid-loop (post-Stage 2 coverage failure), `--refresh-design` only runs the Architect once per issue and must be explicitly re-set. If the Architect itself produces an inadequate design on the second pass, the expert is stuck in a loop with no way to directly inject a corrected design without file-level intervention.

**Mid-flow:** The loop cap of 3 iterations is a source of friction for experts dealing with genuinely complex coverage problems. The cap is well-intentioned, but the recovery instruction is generic: "Review the Gauntlet findings." An expert who has been staring at this issue for hours may want to manually set coverage threshold lower for a specific iteration, or override the loop cap for a single run.

**Power-user pain point:** No single-stage dry-run mode. If the expert wants to re-run just the coverage check to verify a manual fix without re-invoking Forge, they must use `--start-stage 3` and live with the fact that Forge will be invoked again at Stage 2 if coverage fails. The stage resume flags help, but there's no "run only this stage and report" mode.

**Exit satisfaction:** High. The completion narrative is exactly what an expert wants: concise, specific numbers, clean handoff.

---

### 3. The Confused User

Someone who invoked the skill by accident, or invoked it expecting it to work end-to-end from a raw idea (no design, no test plan).

**Entry friction:** High, but appropriately so. Stage 1's gate will stop them quickly with clear error messages. However, the messages reference agents (`agent-architect`, `agent-shift-left`) without context on what those are or how to invoke them. A confused user sees "run `agent-architect`" and doesn't know if that's a CLI command, a file, or a skill.

**Recovery path:** There's no "discover what you need" mode. The skill assumes the user knows what the upstream workflow is. A one-sentence context note — "shift-left-dev is Stage 3 of a 3-stage process; stages 1 and 2 produce the design and test plan" — would deflect most confused arrivals gracefully.

**Bright spot:** The `--abandon` flag is clean and leaves no state debris. A confused user who realizes their mistake can cleanly exit.

---

### 4. The Edge-Case User

A developer working on an issue in a monorepo with multiple language directories, or on a project that uses a non-standard coverage tool (e.g., Bazel, Pants, `mutation-testing`), or whose issue number contains non-numeric characters (GitHub has string issue identifiers in some enterprise installations).

**Coverage detection gap:** `check-coverage.py` detects language and tool, but the skill only explicitly handles `pytest-cov`, `jacoco`, and Go's native coverage. An edge-case user with a Rust project using `cargo-tarpaulin`, a Node project using `c8`, or a Dart project will hit `language_undetected` in headless mode with no recovery path except supplying `COVERAGE_CMD` — which they may not know to do. The skill's interactive fallback asks the user to provide the command, but the question is cold: it doesn't mention that `COVERAGE_CMD` can be set permanently.

**Monorepo gap:** The coverage gate operates on the whole project's coverage percentage, then applies diff-cover scoping. But in a monorepo with dozens of packages, the overall coverage percentage is almost meaningless. A PR touching one package in a monorepo with 12 other packages at 95% coverage will pass the gate trivially, or fail it due to unrelated packages — neither outcome is useful.

**PR state race condition:** The stage2 pre-check only handles `OPEN` and "other" PR states, but "other" includes `DRAFT`. A developer who created a draft PR before running shift-left-dev (reasonable!) will hit an unexpected halt with a cryptic "PR in state DRAFT" message.

---

### 5. The Hostile Environment

A developer in a restricted environment: no internet, GitHub Enterprise with custom API URLs, expired `gh` auth token, or a network partition mid-workflow.

**gh CLI dependency:** The entire workflow is tightly coupled to `gh`. If `gh auth status` fails mid-flow (expired token), the skill has no token-refresh path — it halts with "gh CLI unavailable" in every stage. No advisory message about `gh auth refresh` or `gh auth login` is produced.

**Stage 3 coverage tool install:** The skill instructs "Follow `install_command` before proceeding" when a tool isn't installed — but in an air-gapped environment, `pip install pytest-cov` will fail silently or with a confusing network error. The skill doesn't check whether the install succeeded before running coverage.

**Context compaction:** This is a long-running multi-stage workflow. A context compaction event mid-workflow (between Stage 3 and Stage 4, say) would drop the `{loop_count}`, `{pr}`, `{coverage_pct}`, and other state variables from the LLM's working memory. The Context Guards in each stage file are the explicit protection for this — they recover from the state file. However: if compaction happens during a subagent invocation (Forge, Sentinel, Gauntlet), the return value of the subagent is the first thing Claude processes after restoring context. If the Context Guard hasn't run yet because the subagent just returned, the state might be stale. The guards are defensive but rely on the LLM noticing the missing values — a subtle failure mode.

---

### 6. The Automator

A CI pipeline, orchestrating agent, or scheduled trigger invoking shift-left-dev headlessly with `--headless --issue {n}`.

**Bright spots:** The headless mode is genuinely well-designed. The JSON contract is complete, versioned with clear field semantics, `failure_class` is present on all failure exits, and `convergence_summary` is included when looping. The `--start-stage` resume flag enables idempotent retry. This is strong.

**Gap — no machine-parseable progress stream:** The in-progress emissions are structured JSON, but they go to stdout alongside any other output Claude might emit. A strict JSON consumer (parsing stdout line by line) will fail if a stage file's content-guard or context error generates any non-JSON prose on the same stream. In headless mode, the spec says "Structured JSON exclusively," but this is an instruction to the LLM — not a hard enforcement. A single stray prose line breaks the stream.

**Gap — no dry-run / validate mode:** A pipeline that wants to check whether prerequisites are met before committing to a full run has no `--dry-run` flag that runs Stage 1 and exits with a structured report. Currently, Stage 1 produces a `halted` JSON if prerequisites fail — which is parseable — but it also exits with the same `halted` status as a loop-cap failure, making it hard to distinguish "prerequisites not met" from "workflow couldn't converge" in downstream logic (the `exit_reason` does disambiguate, but the top-level `status` doesn't).

**Gap — no artifact validation before subagent invocation:** The automator has no way to verify that Forge, Sentinel, and Gauntlet are available before the workflow starts. Stage 1 checks for agent files and emits a soft warning — but "soft" means the workflow continues into Stage 2 where Forge is absent and fails. A headless operator would prefer a strict `--require-agents` flag that promotes missing agents to a Stage 1 halt.

---

## Headless Assessment

**Level: Headless-ready.** The skill already has full headless mode implemented with a structured JSON output contract, environment variable fallbacks, `--headless` flag, and per-stage Context Guards. The HEADLESS-SPEC.md is a standalone reference. This is one of the more headless-capable BMad skills.

**What a headless invocation needs:**
- `--headless` flag
- `--issue {n}` or `SHIFT_LEFT_ISSUE` env var
- Optionally: `--coverage-command`, `--coverage-threshold`, `--base-branch`, `--coverage-xml-path`

**Interaction points that could auto-resolve:**
- Language/tool detection fallback question (interactive only) → resolved by `COVERAGE_CMD`
- Issue number prompt → resolved by `SHIFT_LEFT_ISSUE`
- All confirmations and stage transitions → already resolved by design

**Remaining friction:**
- The `failure_class` taxonomy is well-defined but the `unknown` class is a catch-all that leaves automators unable to distinguish transient from permanent failures in crash scenarios. A more specific `exit_code` field in the failed JSON would help callers triage without reading `detail`.
- No exit code distinction: headless mode emits JSON but presumably exits 0 in all cases. A non-zero exit code on `status: failed` would integrate better with shell scripts and CI pipelines.

---

## Key Findings

### F1 — Ghost Agent Recovery Path
**Severity:** high-opportunity
**Affected area:** Stage 1 (Entry Gate) — agent availability check
**Observation:** Stage 1 checks for agent files and emits a soft warning when agents are missing — then proceeds into Stage 2 where the workflow will immediately fail when it tries to invoke the missing agent. The soft warning communicates the problem, but the journey continues toward a guaranteed failure. In headless mode, the failure at Stage 2 is classified as `subagent_failure: transient`, but it's actually a configuration error.
**Suggestion:** Promote missing required agents (`agent-dev`, `agent-code-review-gauntlet`) to a Stage 1 halt — `entry_gate_failure` with a new `check: "required_agent"` entry in the `missing` array. Reserve soft warning only for optional agents. Add `--require-agents` flag in headless mode to make this configurable without breaking existing projects that might have agents in non-standard locations.

---

### F2 — DRAFT PR State Handling
**Severity:** medium-opportunity
**Affected area:** Stage 2 — Universal PR pre-check
**Observation:** `stage2-pre-check.py` returns `pr_state: "DRAFT"` as "other" state, causing an opaque halt. Developers frequently create draft PRs before running the dev loop. The halt message says "expected OPEN" but gives no guidance on converting the draft.
**Suggestion:** Add explicit handling for `state: "DRAFT"` in the pre-check route: in interactive mode, ask "PR #{pr} is a draft — mark it ready for review and continue? [Y/n]" with an auto-yes in headless mode (or a `--allow-draft-pr` flag). Forge can convert the PR with `gh pr ready {pr}` before proceeding.

---

### F3 — Monorepo Coverage Scope
**Severity:** medium-opportunity
**Affected area:** Stage 3 — Coverage Gate
**Observation:** The coverage gate computes a whole-project coverage percentage before falling back to diff-cover scoping. In a monorepo, this means coverage from unrelated packages floods the denominator, making the threshold check unreliable in both directions. The diff-cover path handles this for pytest-cov/jacoco, but only kicks in when overall coverage is below threshold — so monorepos with high aggregate coverage never exercise the diff-cover path.
**Suggestion:** Add a `--coverage-scope changed-files` flag (or detect monorepo from `check-coverage.py`) that always runs diff-cover scoping regardless of aggregate coverage, skipping the whole-project check entirely. Document this in the skill's argument list as the recommended mode for monorepos.

---

### F4 — Tool Install Success Verification
**Severity:** medium-opportunity
**Affected area:** Stage 3 — "Exit code 0, tool not installed" branch
**Observation:** The coverage gate instructs "Follow `install_command` before proceeding" but doesn't verify that the install succeeded before running the coverage command. In restricted or air-gapped environments, the install will fail silently; the coverage command will then fail with a cryptic "module not found" error rather than "tool not installed."
**Suggestion:** After executing `install_command`, re-run `check-coverage.py` (or a `--verify` mode of it) to confirm the tool is now ready. On second failure, halt with `exit_reason: "tool_install_failed"` and the install command's stderr in `detail`. This transforms a mysterious downstream failure into an actionable early failure.

---

### F5 — Coverage XML Path Confusion
**Severity:** medium-opportunity
**Affected area:** Stage 3 — diff-cover path
**Observation:** `--coverage-xml-path` defaults to `coverage.xml` in the project root. But `pytest-cov` by default does not write a coverage XML unless explicitly passed `--cov-report=xml`. If a user invokes shift-left-dev without a custom `--coverage-command`, `check-coverage.py` will detect pytest-cov and return a `run_command` that may or may not include XML output. When diff-cover runs and can't find `coverage.xml`, it will fail or skip — but the user never learns that their `run_command` doesn't produce XML.
**Suggestion:** In `check-coverage.py`'s returned `run_command` for pytest-cov, always include `--cov-report=xml:{coverage_xml_path}` so the XML is guaranteed. Alternatively, the skill should check for the XML file's existence after the coverage run and warn before invoking diff-cover, rather than letting diff-cover fail with a file-not-found error.

---

### F6 — No "Bootstrap from Zero" Entry Point
**Severity:** medium-opportunity
**Affected area:** Stage 1 (Entry Gate) — first-timer experience
**Observation:** The skill is designed to enter mid-workflow, after the Architect and Sentinel have already produced their artifacts. A developer new to the BMad TDD workflow has no way to discover what Stage 0 looks like. The error messages reference `agent-architect` and `agent-shift-left` as commands to run, but don't orient the user in the broader workflow.
**Suggestion:** When Stage 1 fails with both `design` and `test_plan` missing (neither artifact exists), emit a distinct "first-run orientation" message: "shift-left-dev begins after architecture design and test planning are complete. Run `agent-architect` on issue #{n} to generate the design, then `agent-shift-left` to generate the test plan, then rerun this skill." A single conditional check for "all upstream artifacts missing" vs "specific artifact missing" enables this without complicating the normal path.

---

### F7 — Loop History Omitted from Interactive Halt Messages
**Severity:** low-opportunity
**Affected area:** Stage 3/4 — loop-back re-entry
**Observation:** The loop cap interactive halt includes a table of loop history (`Loop | Re-entry reason | Coverage % | Tests added`). But mid-loop interactive halt messages (coverage gap, shadow findings) only report the current loop's reason, not the cumulative history. On loop 3, a developer seeing "Coverage gap — 58%, needed ≥70%" doesn't know they've been in a coverage gap on every loop.
**Suggestion:** In interactive mode, append a compact loop history summary to any Stage 2 re-entry banner when `{loop_count}` > 1: "Previous loops: [1: coverage_gap @ 58%, 2: shadow_findings]. Now on Loop 3." This gives the developer immediate context on whether the loop is converging.

---

### F8 — Success Narrative Missing "What's Next"
**Severity:** low-opportunity
**Affected area:** Stage 5 — completion narrative
**Observation:** The Stage 5 completion narrative says "ready for the next issue" but provides no concrete next step. After a successful merge, the developer typically wants to: pull the merged base branch, close any local feature branches, and start the next issue. The skill knows which issue was just completed.
**Suggestion:** Append to the completion narrative: "To start the next issue: `git checkout {base_branch} && git pull`. Then run `shift-left-dev --issue <next-issue-number>` when ready." This is a two-line addition that transforms "done" from a dead-end into a smooth handoff.

---

### F9 — Headless stdout Integrity
**Severity:** high-opportunity (for automators)
**Affected area:** Headless mode — all stages
**Observation:** The HEADLESS-SPEC.md mandates "Structured JSON exclusively," but this is an instruction to the LLM, not a hard enforcement. Any stray prose (from a context guard warning, a stage file note, or an LLM reasoning artifact) would corrupt a pipeline parsing stdout as newline-delimited JSON. There is also no documented exit code contract — a `status: failed` exit presumably returns exit code 0, which will silently pass CI gates that check exit codes.
**Suggestion:** (1) Add an explicit note to HEADLESS-SPEC.md that all non-JSON output must go to stderr, never stdout — and enforce this in each stage file's instructions. (2) Document and implement a non-zero exit code contract: `success → 0`, `halted → 1`, `failed → 2`. This makes the skill composable with standard shell piping and CI/CD systems without requiring JSON parsing.

---

### F10 — Refresh Design Flag Single-Use Limitation
**Severity:** low-opportunity
**Affected area:** SKILL.md — `--refresh-design` flag
**Observation:** `--refresh-design` is tracked in the state file and runs only once per issue. If the Architect produces a poor design on the refresh, the developer must manually delete the state file or manipulate the `refresh_design_done` field to trigger a second refresh. There's no `--force-refresh-design` override.
**Suggestion:** Add `--force-refresh-design` as a companion flag that bypasses the `{refresh_design_done}` guard and always re-invokes the Architect on the current loop's Stage 2 entry. This handles the "the Architect is still getting it wrong" scenario without requiring state file surgery.

---

## Facilitative Patterns Check

| Pattern | Present? | Assessment |
|---|---|---|
| **Soft Gate Elicitation** | Not applicable | This is a process conductor, not a discovery workflow. Hard stage gates are correct here. |
| **Intent-Before-Ingestion** | Partial | The skill reads config before processing, but doesn't capture *why* the user is running this loop (debug, first run, specific stage resume) — which would help tailor the interactive output. Low-value addition. |
| **Capture-Don't-Interrupt** | Not applicable | No free-form user input phases; the skill is directive, not elicitative. |
| **Dual-Output** | Present | HEADLESS-SPEC.md provides the machine-optimized JSON contract. The human artifact is the interactive narrative plus the `issue-{n}-completion.json`. Well-implemented. |
| **Parallel Review Lenses** | Not applicable | The Gauntlet is the review mechanism; it's an external agent. The skill correctly delegates to it rather than reimplementing review. |
| **Three-Mode Architecture** | Partial | The skill has interactive and headless modes, but no "autonomous/yolo" mode that skips confirmations while still producing interactive prose. A `--auto-proceed` flag that answers all prompts with defaults without going fully headless would serve developers who want narrative output but minimal interruptions. |
| **Graceful Degradation** | Present (strong) | Every subagent call has explicit failure handling with `failure_class`, state preservation, and resume instructions. The diff-cover path has a `skipped/not_applicable` branch. This is the skill's strongest facilitative pattern — robustly implemented. |

**Most valuable pattern to add:** The Three-Mode gap is the highest-value facilitative improvement. Currently, headless mode is all-or-nothing: you either get interactive prose with prompts or pure JSON with no prose. A developer running the skill locally who wants minimal interruption (no "should I proceed?" pauses) but still wants readable output would benefit from a `--no-confirm` flag that uses all defaults for interactive prompts while keeping the human-readable stage headers and narrative.

---

## Top Insights

**1. The soft agent warning is a trap.** Stage 1 checks for agents and emits a soft warning when they're missing — then proceeds directly into Stage 2 where the missing agent will cause a `subagent_failure` halt. This creates a two-halt journey for what is fundamentally a configuration problem. The skill has all the machinery to catch this at the gate; it just uses the wrong severity level. Promoting missing required agents to a Stage 1 halt would eliminate an entire class of confusing failures and make the workflow fail-fast on the one problem the user actually needs to fix.

**2. Headless mode is strong but fragile at the boundary.** The JSON contract is well-designed, the field semantics are clear, and resume is idempotent. But the contract has a critical gap: no exit code semantics, and no hard guarantee that prose stays off stdout. A pipeline that parses stdout as newline-delimited JSON will break silently on the first stray prose line. Documenting and enforcing the stdout/stderr separation, plus non-zero exit codes for non-success statuses, would make this production-CI-ready without changing any of the logic.

**3. The "DRAFT PR" scenario is a guaranteed user-experience failure.** Developers routinely create draft PRs. When they invoke shift-left-dev on a draft PR, the stage2 pre-check returns a state it doesn't recognize and halts with a message that says "expected OPEN." This is jarring because the user's instinct was correct (the PR exists and is in progress) — the skill's model of "valid PR states" is just too narrow. Handling DRAFT explicitly, with an offer to promote the PR, would turn a confusing halt into a one-step recovery.

---

*Analysis complete. Findings are advisory — nothing here is broken. Priority order: F1 (ghost agent trap), F9 (headless stdout integrity), F3 (monorepo coverage), F2 (draft PR), F4 (tool install verification), F5 (coverage XML path), F6 (bootstrap orientation), F7 (loop history), F8 (completion next steps), F10 (refresh design override).*
