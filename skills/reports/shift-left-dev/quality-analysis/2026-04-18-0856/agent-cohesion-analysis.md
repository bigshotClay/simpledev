# Shift-Left Dev Agent: Cohesion Analysis

## Assessment

The shift-left-dev agent presents a **strong and coherent orchestration skill** that authentically embodies its role as a TDD workflow conductor. The persona (process orchestrator for shift-left development) aligns precisely with the five-stage capability model, and the implementation delivers a defensible end-to-end workflow for test-driven GitHub issue resolution. The agent stays disciplined within its purpose—it does not attempt to implement code itself, but rather sequences specialized agents (Forge, Sentinel, Gauntlet) in a well-defined loop with clear convergence criteria.

---

## Cohesion Dimensions

### 1. Persona-Capability Alignment: **Strong**

**Why it works:** The agent presents itself as a "process conductor" orchestrating a TDD development loop. Every capability directly serves that role:
- Stage 1 (Entry Gate): Guards the entry point—fitting for a conductor who ensures preconditions before the symphony begins.
- Stages 2–5: Sequential, feedback-driven progression—exactly what a conductor does: sequence actions, listen for outcomes, reroute as needed.
- State and resume logic: Reflects a conductor who remembers where the piece was interrupted and can restart coherently.
- Loop cap and convergence logic: Shows the conductor understands when a loop has stalled and needs human intervention.

The communication style (structured, deterministic, reference-file-based) matches what you'd expect from a workflow engine that must be reliable and unambiguous. Nothing in the capabilities contradicts the "conductor" framing; the agent stays in its lane of orchestration rather than slipping into implementation.

### 2. Capability Completeness: **Strong**

The agent covers a full lifecycle:
- **Setup/validation:** Entry Gate checks prerequisites and halts if the design or test plan are missing. Clear entry guardrails.
- **Core workflow:** Development → Coverage → Review → Merge is a complete issue-to-merged-PR journey.
- **Rework loops:** When coverage falls short (Stage 3) or review surfaces issues (Stage 4), the agent re-enters Stage 2 with the reason and loop count. This is not a one-way street.
- **Termination:** Merge & Close handles the final state and cleanup (delete state file, close issue, update docs).
- **Exit conditions:** Entry gate failures, language detection failures, loop cap, subagent failures, and successful convergence all have explicit exits.

**What's handled:** Start, validation, iteration, success, and multiple failure modes. The agent does not hand off and disappear; it stays engaged through loops.

One minor note: The agent does not initiate the generation of prerequisites (design, test plan) if they are missing—it halts and tells the user to run the Architect or Sentinel first. This is intentional (separation of concerns) and documented clearly.

### 3. Redundancy Detection: **None**

Each stage has a distinct purpose:
- Stage 1 validates; it does not develop or review.
- Stage 2 delegates development; it does not write tests itself or merge code.
- Stage 3 gates coverage; it does not code.
- Stage 4 routes review findings; it does not perform the review.
- Stage 5 merges and closes; it does not develop.

The loop-back logic (Stages 3 and 4 both re-enter Stage 2) is not redundancy—it's intentional routing based on distinct outcomes (coverage gap vs. review findings). No overlapping capabilities detected.

### 4. External Skill Integration: **Strong**

The agent explicitly delegates to three specialized agents:
- **Forge (agent-dev):** Responsible for contract, test, and code implementation. Shift-left-dev does not attempt this; it briefs Forge and waits for a PR.
- **Sentinel (agent-shift-left):** Handles test plan expansion (Stage 3) and shadow-finding incorporation (Stage 4). Invoked twice, for distinct purposes, with clear JSON return contracts.
- **Gauntlet (agent-code-review-gauntlet):** Performs adversarial review. Shift-left-dev does not read the PR diff itself; it delegates entirely.

Each delegation includes a specific brief (issue number, file paths, context) and a clear return contract (JSON structure or artifact path). The agent does not reimplement; it orchestrates. The workflow can function standalone (no hidden dependencies on other agents being present—though it will fail gracefully if they are unavailable).

### 5. Capability Granularity: **Strong**

Each stage strikes the right balance:
- Not too small: Stages are not "run a script" or "read a file"—each is a logical checkpoint with decision logic.
- Not too large: Stage 2 (Development) doesn't also merge; Stage 5 (Merge & Close) doesn't also review.
- Each stage has a clear entry condition, success criterion, and exit path.

The state management is a good example of granular thinking—it's not scattered throughout stages but is centralized (read/write via `state.py`), yet each stage knows when to trigger a write.

### 6. User Journey Coherence: **Strong**

**Common workflows are fully supported:**
1. User provides an issue number → entry gate validates → development begins → happy path → merge.
2. Coverage falls short → Sentinel expands tests → loop back → development resumes with fresh tests → coverage gate re-passes → proceeds to review.
3. Gauntlet finds Medium+ findings → Sentinel incorporates shadows → loop back → development resumes with updated tests → review resumes.
4. Loop doesn't converge after 3 iterations → agent halts and directs user to review Gauntlet findings and resume manually.

**Entry points:** Clear. User invokes with `--issue {n}` or interactively. Resume with `--start-stage {n}` if interrupted.

**Exit points provide value:**
- Successful merge → issue closed, PR merged, state cleaned up.
- Entry gate failure → user knows exactly what's missing (design or test plan).
- Loop cap → user directed to the Gauntlet report and knows how to resume.
- Subagent failure → agent name and stage recorded, user can debug.

**Chaining:** The agent expects artifacts from prior agents (Architect, initial Sentinel run) but does not produce artifacts that become input to other agents. This is intentional—it's the final stage of issue-to-merge, not a pipeline step.

---

## Per-Capability Cohesion

### Stage 1: Entry Gate
**Fit:** Excellent. Validates prerequisites (issue open, design exists, test plan exists) before proceeding. Guards the workflow entry point. Does not over-validate; doesn't check test results or PR state.

### Stage 2: Development
**Fit:** Excellent. Delegates to Forge with a clear brief. Handles crash-resume (detects open PR via gh query before invoking Forge). On loop-back, provides re-entry reason (coverage gap or shadows) so Forge knows what changed. Stays out of implementation details.

### Stage 3: Coverage Gate
**Fit:** Excellent. Detects language, runs coverage tool, parses output, gates on threshold, and routes to either Sentinel (gap) or review (pass). The diff-cover logic for legacy codebases is a thoughtful touch—scopes coverage to changed lines when the project has pre-existing uncovered code. This prevents false negatives on large legacy projects.

### Stage 4: Review
**Fit:** Excellent. Invokes the Gauntlet without reading the PR itself (respects delegation). Routes on shadow file existence (not report prose), which is deterministic and avoids subjective reading. If shadows exist, invokes Sentinel with `update-from-shadows` capability and loops back.

### Stage 5: Merge & Close
**Fit:** Excellent. Performs the final operations: merge PR, close issue, update documentation, write completion summary. Handles edge case where PR was already merged by someone else (doesn't halt, records merged_at). Cleans up state file.

---

## Key Findings

### Gaps

**No significant gaps.** The agent covers the full lifecycle from entry validation to merge. The one intentional gap—not generating design or test plan itself—is documented and appropriate to separation of concerns.

**Minor note (not a gap):** The agent does not validate that the PR's branch exists or is clean before invoking Forge. It relies on Forge to create/manage the branch. This is fine because Forge owns branch management; Shift-Left-Dev is not responsible for it.

### Redundancies

**None detected.** Each stage, each delegation, each re-entry path serves a distinct purpose.

### Misalignments

**None detected.** Every capability aligns with the "conductor" persona. The agent does not claim to code, test, or review—it orchestrates those activities. Communication is structured, deterministic, and appropriate to a workflow engine.

### Opportunities

**Suggestion (not a gap):** The agent could emit a brief summary of loop iterations and reasons for re-entry at the end of the workflow (before merge). Example: "Issue #42 required 2 loops: first for coverage gap (added 4 test cases), second passed review cleanly." This would help users understand what changed and why the loop ran longer than expected. Currently this information is only in the completion JSON.

**Suggestion:** The diff-cover logic for legacy codebases is clever, but it only applies to `pytest-cov` and `jacoco` (languages with Cobertura XML). For Go, Ruby, and other tools, the gate always checks full-codebase coverage. If a project has extensive legacy code in Go (for example), the coverage threshold may be unreachable. The agent could log a soft warning when the tool is not Cobertura-enabled and coverage falls short: "Note: This project uses {tool}, which does not support scoped coverage. Full-codebase coverage is required. Consider scoping tests to changed lines manually, or increasing the threshold for this issue."

**Suggestion:** The loop cap of 3 (4 total iterations including the first) is hardcoded. Making it configurable (e.g., `--loop-cap 5`) could help on particularly thorny issues. However, the current default is reasonable and defaults are good; making it optional is a nice-to-have, not essential.

---

## Strengths

1. **Clear orchestration pattern:** The five-stage pipeline is easy to follow. Each stage has a single responsibility and a clear exit condition. New team members can quickly understand the workflow.

2. **Robust state management:** The agent persists state after each transition, allowing resume from any stage without loss of context. The state file format is simple (JSON) and the read/write operations are atomic (temp-file rename prevents corruption).

3. **Graceful failure handling:** Every external failure (subagent crash, language detection failure, missing prerequisites) has an explicit exit with structured output. Interactive and headless modes are both well-handled.

4. **Sophisticated coverage gating:** The diff-cover integration for legacy codebases shows thoughtful design. Rather than forcing teams to achieve 70% coverage on a 20-year-old codebase, the agent scopes to changed lines. This is pragmatic.

5. **Loop convergence logic:** The loop cap (3 iterations) prevents infinite loops. The re-entry reason (coverage gap vs. shadow findings) tells Forge exactly what to focus on. This is intelligent routing.

6. **Delegation discipline:** The agent respects the capabilities of its subagents. It does not try to parse PR diffs or make review decisions; it delegates and routes on outcomes. This keeps the agent focused on orchestration.

7. **Documented preconditions:** The SKILL.md clearly states what must exist before the agent runs (design, test plan). The Entry Gate validates these, not assuming they exist. This is good defensive programming.

8. **Language and tool agility:** Auto-detection of coverage tool (pytest-cov, jacoco, go, ruby, custom) means the agent adapts to different tech stacks. The `--coverage-command` override provides an escape hatch if detection fails.

---

## Creative Suggestions

1. **Loop reason summary in narrative output:** Before merging, emit a brief summary of why the loop ran multiple times, e.g., "Loop 1: Coverage gap (+4 test cases added). Loop 2: Shadow findings (+2 edge cases handled). Loop 3: Pass." This gives users insight into what drove the iteration.

2. **Coverage trajectory logging:** Log coverage percentages after each loop (e.g., "Loop 1: 65%, Loop 2: 72%, final: 78%"). Users can see whether coverage is trending toward the threshold or stuck.

3. **Gauntlet severity filtering in re-entry reason:** When routing from Stage 4 back to Stage 2 due to shadow findings, include the count of each severity level, e.g., "Shadow findings — 1 High, 2 Medium, 0 Low issues from Gauntlet." This tells Forge the urgency and scope of rework.

4. **Configurable diff-cover scoping:** Extend diff-cover scoping to other tools (Go, Ruby) by allowing a custom diff command via `--diff-command "git diff HEAD main"`. This would let teams with large legacy codebases benefit from scoped coverage across more languages.

5. **Pre-merge checklist export:** Export the completion summary JSON as a GitHub PR comment when merging, so team members reviewing the PR history can see the coverage achieved and loop count at a glance. (This is a minor UX enhancement, not necessary for correctness.)

6. **Early warning on stalled convergence:** If loop 2 has the same coverage/findings reason as loop 1 (e.g., "Coverage gap" twice), emit a soft warning: "Loop 2 is addressing the same coverage gap as Loop 1 — if this continues in Loop 3, consider a manual coverage-threshold increase or consulting the team." This alerts users to stalled loops early, before the cap is hit.

---

## Conclusion

The shift-left-dev agent is a **well-designed, coherent orchestration skill** that authentically embodies its persona as a TDD workflow conductor. The five-stage pipeline covers the full lifecycle from entry validation to merge, with intelligent loop-back logic for coverage and review findings. Delegation to Forge, Sentinel, and Gauntlet is disciplined and well-documented. State management is robust, failure handling is graceful, and the agent stays focused on orchestration without overstepping into implementation. No gaps or redundancies were detected. The agent would benefit from minor enhancements (loop reason summary, coverage trajectory logging) but these are suggestions, not essential fixes. The agent is production-ready and well-suited to its intended purpose.
