## STRUCTURAL ANALYSIS: shift-left-dev Agent

### Assessment

The shift-left-dev agent has a **critical structural gap**: it lacks the three required persona sections (Identity, Communication Style, Principles) that prime the agent's behavior. While the On Activation, Stages, and Headless Output Contract sections are well-structured and operationally complete, the absence of these defining sections creates an identity void that leaves the agent's persona undefined. Additionally, 4 of 5 capability files lack progression condition keywords (how stages transition), and the naming convention violates the kebab-case pattern.

---

### Sections Found

**Present:**
- Overview (line 8) — describes orchestration role and workflow position
- On Activation (line 18) — complete with Config & Project Root, Arguments, State & Resume subsections
- Stages (line 84) — routing table and loop iteration cap logic
- Headless Output Contract (line 102) — structured JSON exit schemas
- Subagent Failure Handling (line 117) — failure classification and recovery paths

**Missing (Required for stateless agents):**
- Identity — no one-sentence persona priming behavior
- Communication Style — no guidance on voice, tone, or example interactions
- Principles — no decision-making framework or domain-specific guidance

---

### Capabilities Inventory

| Stage | File | Frontmatter Status | Progression Condition | Structural Notes |
|-------|------|-------------------|----------------------|------------------|
| 1 | `01-entry-gate.md` | Valid | MISSING | No exit criteria keywords; reads as purely deterministic |
| 2 | `02-development.md` | Valid | MISSING | Incomplete handoff to Forge; missing explicit progression signal |
| 3 | `03-coverage-gate.md` | Valid | Present (≥/< threshold) | Robust branching; proper exit conditions defined |
| 4 | `04-review.md` | Valid | MISSING | Routes on file existence only; no explicit completion condition |
| 5 | `05-merge-close.md` | Valid | Present (merge success) | Well-defined completion criteria; includes fallback for already-merged PRs |

---

### Key Findings

#### CRITICAL & HIGH-SEVERITY ISSUES

1. **Missing ## Identity section** (SKILL.md, line 1)
   - Severity: **HIGH**
   - Impact: Agent behavior is undefined without a one-sentence persona. The agent lacks a behavioral anchor.
   - Fix: Add an Identity section (2-3 lines) that establishes a clear persona, e.g.: "Orchestrator who sequences test-driven development subagents in strict order, enforcing coverage gates and gating PRs on review completeness."

2. **Missing ## Communication Style section** (SKILL.md, line 1)
   - Severity: **HIGH**
   - Impact: No guidance on how the agent speaks to users or subagents. Tone and formality undefined.
   - Fix: Add a Communication Style section with 2-3 bullet points describing directness, formality level, and interaction patterns. Example: "Direct and operational—focus on progress signals and state transitions, not exploration. Emit structured JSON in headless mode, brief human narratives in interactive mode."

3. **Missing ## Principles section** (SKILL.md, line 1)
   - Severity: **HIGH**
   - Impact: No decision-making framework for edge cases or priority conflicts.
   - Fix: Add a Principles section with 3-4 guiding statements, e.g., "Coverage gates are inviolate: no PR ships below 70% unless explicitly overridden. State files are the source of truth for resumable loops. Subagent failures are classified and actionable—transient vs. permanent."

4. **Progression condition keywords missing from 01-entry-gate.md** (line 37)
   - Severity: **HIGH**
   - Issue: The capability file describes validation logic but lacks explicit exit condition wording. "Stage Complete When" checklist uses generic language without keywords like "if", "when", "then", or "proceed to".
   - Fix: Restructure the "What Success Looks Like" and "Stage Complete When" sections to include explicit progression keywords: "When all prerequisites are validated, proceed to Stage 2. If any check fails, halt with the appropriate error and exit reason."

5. **Progression condition keywords missing from 02-development.md** (line 50)
   - Severity: **HIGH**
   - Issue: The capability file hands off to Forge but doesn't explicitly state the condition triggering Stage 3.
   - Fix: Add explicit keywords to the completion checklist: "When all of the following are true: (1) Forge returned with a PR open... (2) PR is confirmed open... then proceed to Stage 3 (Coverage Gate)."

6. **Progression condition keywords missing from 04-review.md** (line 56)
   - Severity: **HIGH**
   - Issue: The capability routes on shadow file existence, but the completion section lacks conditional keywords.
   - Fix: Restructure as: "If no shadow file exists, proceed to Stage 5 (Merge & Close). If shadow file exists, return to Stage 2 with the shadow-findings re-entry reason."

7. **Naming convention violation** (SKILL.md, line 2)
   - Severity: **MEDIUM**
   - Issue: Frontmatter name is `shift-left-dev` but should follow pattern `agent-{name}` or `{code}-agent-{name}`.
   - Fix: Rename frontmatter to `agent-shift-left-dev` (preferred) or `sld-agent` if acronym-based naming is in use.

8. **Polite language in 03-coverage-gate.md** (line 27)
   - Severity: **LOW**
   - Issue: "Please provide the command" uses softening language inappropriate for operational agents.
   - Fix: Change to imperative: "Provide the command to run coverage (e.g., `pytest --cov=. --cov-report=term-missing`)."

---

### Quality Assessment by Dimension

#### Description Quality
The frontmatter description is specific and actionable: "TDD development loop from shift-left plan to merged PR. Use when user says 'start development', 'implement issue', or 'run the dev loop'." Trigger phrases are concrete. No issues here.

#### Identity Effectiveness
**ABSENT.** The agent lacks a one-sentence persona. The Overview section describes *what it does* (orchestrates subagents) but not *how it behaves* (decisive, gating-focused, resumable-loop-oriented). Identity must prime the agent to enforce gates and sequence subagents with discipline.

#### Communication Style Quality
**ABSENT.** No guidance on voice. The agent should communicate in terse operational language (headless) and brief structured narratives (interactive), but this is nowhere stated.

#### Principles Quality
**ABSENT.** No guiding decision framework. The agent handles complex branching (coverage gaps, shadow findings, loop caps, subagent failures) but lacks stated principles to resolve conflicts or edge cases.

#### Over-Specification of LLM Capabilities
The agent does NOT over-specify LLM behavior. The stage files are well-scoped to orchestration tasks (calling scripts, routing on exit codes, invoking subagents). No generic "how to write" guidance or per-platform adapters. This is a strength.

#### Logical Consistency
**PARTIAL.** The workflow is logically sound (contract→test→code→coverage→review→merge), but the progression conditions lack explicit routing language. The activation sequence is well-ordered (assert git repo → load config → check arguments → restore state → load Stage 1). No logical inconsistencies, but progression signaling is weak.

---

### Strengths (Worth Preserving)

1. **Robust On Activation section** — Config guards, argument validation, state persistence, and auto-resume logic are comprehensive and well-sequenced. The `--abandon` flag for graceful cleanup is thoughtful.

2. **Stateless resumability** — The state file architecture (atomic writes, field merging, explicit loop counting) is production-grade. Resume paths for both crash recovery and loop iteration are explicit.

3. **Headless output contract** — Structured JSON exits with clear status/exit_reason/stage/issue/loop_iterations are well-designed for CI integration. Progress signals at each stage transition are appropriate.

4. **Subagent failure classification** — Distinguishing transient (unavailable agent) from permanent (bad output) from unknown (crash) is operationally solid.

5. **Loop iteration cap** — A cap of 3 loops (loop_count ≥ 4) prevents infinite loops; this is a safety rail worth keeping.

6. **Capability file structure** — Each stage file follows a consistent pattern: What Success Looks Like → Validation/Execution → Stage Complete When. Easy to follow and parse.

7. **Coverage scoping with diff-cover** — The guard for legacy codebases (scoping coverage to changed lines only via diff-cover for pytest-cov and jacoco) is sophisticated and solves a real problem.

---

### Memory & Headless Status

- **Memory agent:** No. `metadata.is_memory_agent` is `false`. This is a stateless agent.
- **Headless mode:** Declared and configured. Arguments include `--headless` / `-H`, with full JSON output contract defined. Progress emissions, error handling, and terminal exit schemas all properly specified.
- **Configuration setup:** Reads `_bmad/config.yaml` and `_bmad/config.user.yaml` for communication language and project root. Defaults to English if not set. Correct.

---

### Summary of Actionable Fixes

| Priority | Action | File | Lines |
|----------|--------|------|-------|
| HIGH | Add ## Identity section | SKILL.md | After line 8 |
| HIGH | Add ## Communication Style section | SKILL.md | After Identity |
| HIGH | Add ## Principles section | SKILL.md | After Communication Style |
| HIGH | Add progression keywords to 01-entry-gate.md | 01-entry-gate.md | 31–37 |
| HIGH | Add progression keywords to 02-development.md | 02-development.md | 43–50 |
| HIGH | Add progression keywords to 04-review.md | 04-review.md | 51–56 |
| MEDIUM | Rename frontmatter from `shift-left-dev` to `agent-shift-left-dev` | SKILL.md | Line 2 |
| LOW | Change "please" to imperative | 03-coverage-gate.md | Line 27 |

---

The shift-left-dev agent is operationally mature but structurally incomplete. Adding the three missing persona sections and sharpening progression condition keywords will unlock reliable behavior in both interactive and headless modes.
