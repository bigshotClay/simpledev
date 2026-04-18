# Execution Efficiency Analysis — shift-left-dev

## Assessment

The shift-left-dev skill is a well-structured orchestrator that delegates all heavy implementation work to specialized subagents (Forge, Sentinel, Gauntlet) and relies on scripts for data gathering — this is the correct pattern for an orchestrator. The pre-pass dependency scan found zero issues, and manual inspection confirms the design is sound: stages are correctly serialized where hard dependencies exist, and subagent delegation is used appropriately. One notable explicit optimization is already in place in Stage 4. The few findings below are low-to-medium impact and do not represent fundamental architectural problems.

---

## Key Findings

### Finding 1 — Medium: Stage 5 Parallel Operations Partially Documented but Execution Not Enforced

**File:** `references/05-merge-close.md`, lines 37–51

**Current pattern:** Stage 5 correctly annotates the post-merge CI check and the issue-closed check as parallelizable with the comment "**Run in parallel** — these two checks are independent and can execute simultaneously." However, the stage does not batch the `gh run list` and `python3 scripts/check-issue-closed.py` invocations into a single explicit tool call instruction. An agent interpreting this in headless mode may still run them sequentially.

**Efficient alternative:** Add an explicit instruction: "Issue both commands in a single parallel batch (one message, two tool calls)." The comment currently implies parallelism but does not mandate it as a tool-call-level batch directive.

**Estimated savings:** Modest — ~1–3 seconds per execution for two lightweight shell commands. Low runtime cost, but codifying the pattern removes ambiguity.

---

### Finding 2 — Low: On Activation Config Reads Are Explicitly Parallel but Instruction Wording Is Ambiguous

**File:** `SKILL.md`, lines 47–48

**Current pattern:** "In a single parallel batch, read both `{project-root}/_bmad/config.yaml` and `{project-root}/_bmad/config.user.yaml` if present." This is good — parallel reads are specified. The "if present" qualifier on `config.user.yaml` creates a slight ambiguity: an agent may interpret this as "check first, then conditionally read," introducing a sequential step when a simple parallel read attempt (tolerating a not-found result) would be equivalent and faster.

**Efficient alternative:** Rephrase to: "Read both files in a single parallel batch — tolerate file-not-found for `config.user.yaml` without halting." This removes the temptation for a sequential check-then-read pattern.

**Estimated savings:** Negligible in practice (one file read), but removes a latent sequential interpretation.

---

### Finding 3 — Low: State File Reads Are Appropriately Scoped but Stage 5 Context Guard Adds a Conditional Sequential Step

**File:** `references/05-merge-close.md`, lines 16–21

**Current pattern:** The Context Guard in Stage 5 reads the state file only if required fields are missing from context. This is the correct lazy-load approach. However, the guard runs as a preamble before execution, adding a conditional read on each Stage 5 entry. For a fresh linear run (no crash recovery), this is a no-op read that could be skipped entirely.

**Efficient alternative:** This pattern is already optimal for the crash-recovery case. No change recommended — it is correctly implemented as a guard rather than an unconditional read.

**Note:** Flagging for completeness only; no action needed.

---

### Finding 4 — Low: SKILL.md On Activation Loads Stage 1 Reference After All Init Work

**File:** `SKILL.md`, line 101

**Current pattern:** The `references/01-entry-gate.md` load is the last line of the On Activation block, after config reads, argument parsing, and state resolution. This is the correct ordering — load the reference only after all prerequisites are resolved. No issue here.

**Note:** Flagging as explicitly well-ordered — worth preserving.

---

## What's Already Efficient

**Read-avoidance in Stage 4 (explicit and enforced):** `references/04-review.md`, line 16 contains the explicit guard: "**Read-avoidance guard:** Do not read the design doc, test plan, or PR diff yourself before delegating — the Gauntlet loads those artifacts directly." This is the single highest-impact optimization pattern correctly applied. The Gauntlet receives only the issue number and PR reference, keeping the parent context lean.

**Script-mediated data gathering:** Every data-gathering operation (prerequisites, coverage detection, coverage parsing, diff-cover, Gauntlet verification, state I/O) is delegated to a Python script rather than read-and-parse by the agent. This keeps the parent context lean at every stage.

**Sentinel return format is tightly constrained:** Both Stage 3 and Stage 4 brief Sentinel with "return ONLY the following JSON and nothing else — no prose, no explanation," with the exact JSON structure specified. This is the correct subagent output constraint pattern and prevents verbose response bloat.

**Dependency graph is accurate:** The pre-pass confirms zero dependency issues. Each stage has a hard sequential dependency on the previous one (prerequisites → implementation → coverage → review → merge), and this sequencing is correct — there is no opportunity for stage-level parallelism given the true data dependencies. No artificial bottlenecks exist.

**Loop state is written before every halt:** The skill consistently writes state before any exit, enabling crash recovery without repeated work. This is an efficiency pattern that prevents wasted loop iterations.

**Stage 5 parallel annotation is present:** The post-merge CI check and issue-close check are explicitly annotated as parallel-executable, demonstrating awareness of parallelization opportunities even in terminal stages.

---

## Optimization Opportunities

### Opportunity 1 — Strengthen Parallel Batch Directives

The skill correctly identifies parallelizable operations in multiple places (On Activation config reads, Stage 5 post-merge checks) but uses guidance language rather than imperative tool-call instructions. A single pass to harden these into explicit "issue in a single message with N parallel tool calls" directives would eliminate any sequential interpretation risk by a less instruction-following model.

**Impact:** Low-to-medium. The current wording will work correctly in most cases; this is a robustness improvement rather than a correctness fix.

### Opportunity 2 — Stage 3 Sentinel Briefing Context

In Stage 3, the parent collects "uncovered files and paths from the coverage report" before briefing Sentinel. This is a small amount of structured data (a list of file paths and percentages), not full file content — so it does not constitute a context-bloating read. The pattern is acceptable as-is. No subagent delegation is warranted for this data extraction since it comes from an already-parsed script JSON result, not from raw file reads.

**Impact:** None — already optimal.

---

## Summary

The skill's orchestrator pattern is correctly implemented. All analysis work is delegated to subagents or scripts. The explicit read-avoidance guard in Stage 4 is the strongest efficiency pattern in the file and should be treated as a template for any future stages added to this skill. The two actionable findings (parallel batch wording in Stage 5, config read conditional ambiguity in SKILL.md) are low-to-medium severity and carry minimal runtime impact — they are wording clarifications rather than structural fixes.
