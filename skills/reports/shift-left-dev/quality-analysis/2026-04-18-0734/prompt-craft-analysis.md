# Prompt Craft Analysis — shift-left-dev

**Scanner:** PromptCraftBot
**Skill:** `/Users/clay/Development/simpledev/skills/shift-left-dev`
**Date:** 2026-04-18

---

## Assessment

**Skill type:** Complex multi-stage workflow with branching, subagent orchestration, and loop-back paths. This is exactly the skill type where Overview quality and stage prompt self-containment matter most.

**Overview quality:** Strong. The SKILL.md Overview covers mission (TDD loop orchestration), agent roster with names, loop invariant (coverage + gauntlet gates), and workflow position (runs after Architect and Sentinel). Four concise paragraphs that give the executing agent real domain vocabulary. No bloat, no philosophy disconnected from behavior.

**Progressive disclosure:** Well-executed. SKILL.md is 48 lines and routes to five stage reference files. Each stage file is lean and focused. Nothing inline that belongs in references. The Stages routing table cleanly maps stage numbers to transitions.

**Synthesis:** This is a high-quality, well-crafted skill. The SKILL.md establishes a clear mental model without bloat, stage prompts are self-contained with config headers, and scripted operations are correctly delegated to Python scripts rather than asked of the LLM. The main issues are a missing progression condition in one stage prompt and a potential ambiguity in the coverage gate's fallback path. These are medium and low severity respectively.

---

## Prompt Health Summary

| File | Config Header | Progression Condition | Self-Contained | Notes |
|------|:---:|:---:|:---:|-------|
| SKILL.md | n/a (orchestrator) | Yes (stage table + loop cap) | Yes | Not a stage prompt |
| references/01-entry-gate.md | Yes | Yes | Yes | Clear pass/halt |
| references/02-development.md | Yes | Partial | Yes | Exit to Stage 3 implicit on Forge completion |
| references/03-coverage-gate.md | Yes | Yes | Yes | Dual-path exit well-specified |
| references/04-review.md | Yes | Yes | Yes | File-existence routing is clean |
| references/05-merge-close.md | Yes | Missing | Yes | No explicit "done" signal |

- **Prompts with config header:** 5 of 5 (100%)
- **Prompts with explicit progression conditions:** 4 of 5 (80%)
- **Self-contained:** 5 of 5 (100%)

---

## Key Findings

### MEDIUM — `references/05-merge-close.md`: Missing progression condition

**Affected:** `references/05-merge-close.md` (entire file — no terminal condition defined)

**What's wrong:** Stage 5 is the terminal stage, but it has no explicit completion signal beyond the last sentence notifying the user. There is no "When this stage is done, the skill is complete" marker. The JSON completion summary write and the user notification are present, but the executing agent has no clear instruction for what constitutes successful completion vs. partial failure (e.g., if `gh pr merge` succeeds but `check-issue-closed.py` fails, or if documentation update fails). The stage ends on "Inform the user" with no fallback or halt condition for failures mid-stage.

**Why it matters:** For a terminal stage, failure mid-execution (merge succeeds, issue close fails) could leave the workflow in an ambiguous state. An agent that doesn't know when the stage is "done" may either loop unnecessarily or exit without confirming all cleanup actions completed.

**Fix:** Add a terminal progression block at the end of the file:

```
**Stage complete when:** PR is merged, issue is verified closed, completion summary written to `planning/reviews/issue-{n}-completion.json`, and user notified. If any step fails, halt and report the failed step — do not proceed to a subsequent step after a failure.
```

---

### LOW — `references/02-development.md`: Implicit exit condition

**Affected:** `references/02-development.md`, line 29 — "When Forge has a PR open, load `references/03-coverage-gate.md`."

**What's wrong:** The progression condition is present but depends entirely on the agent inferring what "Forge has a PR open" means in practice. There is no instruction for what to do if Forge signals completion without a PR (e.g., returns an error, produces artifacts but no PR URL). The re-entry branch for loop iterations is well-specified; the first-entry exit is less so.

**Why it matters:** Low severity because the instruction is clear enough in the common case. A gap only shows up if Forge returns something unexpected. An agent with good judgment will handle this correctly, but a single sentence covering the failure path would eliminate any ambiguity.

**Fix:** Extend the final line:

```
When Forge has a PR open (URL returned or `gh pr list` confirms a PR on `feature/issue-{n}-{slug}`), load `references/03-coverage-gate.md`. If Forge returns without opening a PR, halt and report the issue — do not proceed to the coverage gate.
```

---

### LOW — `references/03-coverage-gate.md`: `diff-cover` command uses hardcoded `coverage.xml`

**Affected:** `references/03-coverage-gate.md`, line 43 — `diff-cover coverage.xml --compare-branch=main --fail-under=70`

**What's wrong:** The command assumes the coverage report is at `coverage.xml` in the working directory. For tools like `go test -cover` or `simplecov` (Ruby), this file format does not apply. The preceding script (`check-coverage.py`) returns `tool` in its JSON output — the prompt never uses this value to conditionally apply `diff-cover`, which is specifically an XML-format tool.

**Why it matters:** An agent following this instruction for a Go or Ruby project will run `diff-cover coverage.xml` against a non-existent file or a wrong-format file. The failure is recoverable (diff-cover will error), but the agent will need to improvise with no guidance. Low severity because this is a fallback path (legacy debt scenario) and most target projects likely produce XML-format reports.

**Fix:** Qualify the diff-cover step:

```
If the coverage tool produces XML output (Java/Kotlin jacoco, Python pytest-cov with `--cov-report=xml`), check for legacy coverage debt using diff-cover:
  diff-cover coverage.xml --compare-branch=main --fail-under=70
For tools that don't produce XML (Go, Ruby), scope manually by filtering uncovered paths to only files touched in this PR's diff.
```

---

## Strengths

**SKILL.md Overview is a model example.** It names the agents (Forge, Sentinel, Gauntlet) and explains the orchestration pattern in two sentences. Loop invariant and workflow position context are present and tight. An executing agent gets genuine domain vocabulary from this Overview without wading through prose.

**Intelligence placement is correct throughout.** Every deterministic operation — issue state check, file existence validation, language detection, coverage parsing, issue close confirmation — is delegated to a Python script. The LLM handles routing, briefing subagents, and judgment calls. No scripts attempt semantic classification; no prompts attempt regex parsing.

**Config headers are consistent across all five stage prompts.** All reference files open with the config block (`{communication_language}`, markdown format) before any instructions. This is the correct pattern and is applied uniformly.

**"What Success Looks Like" sections are outcome-focused.** Each stage prompt opens with a 1-2 sentence outcome statement before instructions. This is exactly the right pattern — it orients the agent on the goal before prescribing procedure, which enables better improvisation when the exact steps don't match the environment.

**Routing table in SKILL.md is clean.** The Stages table gives the executing agent a unified view of the entire loop structure — stage number, what it coordinates with, and where it exits. This is more readable than prose routing descriptions and works as a quick reference when loop state changes.

**Self-containment is strong.** None of the stage prompts reference "as described above" or rely on SKILL.md being in context. Each file stands alone if SKILL.md is compacted away, which is the correct pattern for long-running multi-loop workflows.

**Loop failure handling is explicit.** The loop iteration cap (halt at loop_count=4) with a specific recovery message is well-crafted — it prevents infinite loops without leaving the user with no recovery path. The `--start-stage` and `--issue` flags are documented for recovery.

**Subagent failure handling in SKILL.md is precise.** The failure section specifies which agent failed, what stage it was in, and how to recover — not just "something went wrong, check the logs."
