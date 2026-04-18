# Prompt Craft Quality Analysis: shift-left-dev

**Skill Path:** `/Users/clay/Development/simpledev/skills/shift-left-dev`
**Scan Date:** 2026-04-18
**Scanner:** PromptCraftBot v1.0

---

## Assessment

This is a **well-structured, load-bearing workflow skill** with clear domain framing, intentional design rationale, and unambiguous progression logic. The SKILL.md demonstrates mature craft with appropriate scope and progressive disclosure. Stage prompts have proper config headers and explicit progression conditions. However, several token-efficiency issues and minor clarity gaps are present that warrant selective pruning.

---

## Prompt Health Summary

**SKILL.md:**
- **Config Header:** N/A (SKILL.md is the master definition, not a stage prompt)
- **Overview:** Present and substantive (9 lines, lines 8–16). Establishes domain (TDD loop orchestration), mission (process conductor), and key constraints (coverage gates, loop iteration cap).
- **Progression:** Explicit in the **Stages** table (lines 106–114) and detailed in the **On Activation** section (lines 35–190).
- **Self-Containment:** Good — SKILL.md is the source of truth; stage references link to it cleanly.

**Stage Prompts (references/*.md):**
- **Config Headers:** All 5 stage prompts have proper config headers (lines 8–9 in each file).
- **Progression Conditions:** All 5 stage prompts have explicit completion conditions and routing logic:
  - Stage 1 (Entry Gate, lines 31–38): Validation pass/fail with clear halt/advance routing.
  - Stage 2 (Development, lines 43–51): PR open + state file written + proceed to Stage 3.
  - Stage 3 (Coverage Gate, lines 64–68): Pass to Stage 4 (≥70%) OR loop to Stage 2 (gap) — explicit branches.
  - Stage 4 (Review, lines 48–53): Pass to Stage 5 OR loop to Stage 2 (shadows) — explicit branches.
  - Stage 5 (Merge & Close, lines 73–81): Merge confirmed + issue closed + docs updated + summary written.
- **Self-Containment:** All stage prompts work independently. No "as described above" references requiring context from SKILL.md.

---

## Key Findings

### CRITICAL

**None identified.** Progression conditions are explicit and testable across all stages.

---

### HIGH

#### 1. **Excessive Headless Output Contract Detail (SKILL.md, lines 149–178)**
**Severity:** HIGH | **Lines:** 149–178 | **Token Count:** ~450 tokens

**What's Wrong:** The **Headless Output Contract** section is extremely detailed — 30 lines of JSON schema examples, substep heartbeat timing, and field-by-field emission rules. This includes:
- Full JSON template examples for `in_progress`, `success`, `halted`, and `failed` states (lines 150–177)
- Detailed substep heartbeat rules for Stage 2 and Stage 3 (lines 156–170) with `elapsed_seconds` tracking
- Prescriptive language about when to emit each state

This is implementation-level detail that belongs in **developer/engineering documentation**, not in the skill definition itself. The skill is instructing the model how to format and emit JSON — detailed specification that the model doesn't need to understand in natural language.

**Why It Matters:** Token waste on specification that could be moved to inline comments or a separate implementation guide. The model doesn't need to learn JSON schema examples in detail; it needs to know *when* to emit and *why*.

**How to Fix:** 
1. Extract the **Headless Output Contract** section to a separate `IMPLEMENTATION.md` or `HEADLESS-SPEC.md` file in the skill directory.
2. Replace lines 149–178 with a 3–4 line summary: "In headless mode, emit one progress line to stdout at each stage transition (JSON format per the Headless Output Contract implementation guide). On every terminal exit, emit one final JSON object with status, issue, loop_iterations, and reason."
3. Reference the external spec file in SKILL.md Overview or Implementation section if needed.

**Estimated Savings:** ~400 tokens. **Estimated Tokens in Final Prompt:** ~3,200 (vs. current 3,578).

---

#### 2. **Over-Specified State Management Commands (SKILL.md, lines 75–102)**
**Severity:** HIGH | **Lines:** 75–102 | **Token Count:** ~280 tokens

**What's Wrong:** The **State & Resume** section (lines 75–102) contains extremely detailed `python3 scripts/state.py` invocations with exhaustive command-line flags:
- Line 80–81: Full `python3 scripts/state.py read` command with all query fields
- Lines 92–99: Full `python3 scripts/state.py write` command with ~10 optional flags and explanations
- Lines 126–128: Another state.py write invocation for design refresh tracking

This is **prescriptive scripting detail** — the model is told exactly how to invoke external scripts with every possible flag. This creates brittle, over-specified procedures that are hard to maintain if script signatures change.

**Why It Matters:** The model doesn't need to learn the exact script signatures and flag names. It needs to know:
1. When state is read/written (at resume, stage transition, loop-back)
2. What state fields matter (issue, stage, loop_count, pr, coverage_pct, etc.)
3. That state writes are atomic and survive crashes

The detailed flag signatures should be in script documentation or comments.

**How to Fix:**
1. Replace the detailed `scripts/state.py` commands with high-level descriptions: "On resume, read the state file using the state management script. If corrupt, halt. If found, restore fields. If not found, initialize fresh."
2. Move the detailed `scripts/state.py` command signatures to a `SCRIPTS.md` reference file or inline script comments.
3. Keep only the field names in context (issue, stage, loop_count, pr, coverage_pct, base_branch, coverage_xml_path, coverage_threshold).

**Estimated Savings:** ~200 tokens.

---

#### 3. **Defensive Padding and Meta-Explanation (SKILL.md, lines 28–34, 122–129)**
**Severity:** HIGH | **Lines:** 28–34 + 122–129 | **Token Count:** ~180 tokens

**What's Wrong:** 

Lines 28–34 (Principles section):
- Line 30: "Never advance from Stage 3 to Stage 4 unless coverage meets `{coverage_threshold}`. **No exceptions for "close enough."**" — emphasizing the rule with scare quotes and meta-commentary.
- Line 33: "The loop cap exists to prevent infinite regress, not to lower the quality bar." — Explaining the *rationale* for the rule in terms of preventing a misconception ("don't lower the bar").
- Line 34: "When the cap is reached, halt and surface the Gauntlet findings — do not relax coverage or severity thresholds to exit the loop." — Restating the rule with explicit counter-example.

Lines 122–129 (Design Refresh section):
- Line 122: "On Stage 2 entry, if `{refresh_design_done}` is false, invoke `agent-architect`..." — Verbose conditional setup.
- Line 129: "On subsequent loop-backs, `{refresh_design_done}` will be true — do not re-invoke the Architect unless `--refresh-design` is explicitly supplied again." — Defensive padding explaining what *won't* happen.

**Why It Matters:** This is instructional padding that explains the model to itself or pre-emptively addresses misconceptions. The rules are clear without the defensive tone. The model doesn't need reassurance that it won't violate the coverage gate or need explanation of *why* the loop cap exists — it just needs the rule.

**How to Fix:**
1. Lines 30–34: Collapse to: "Coverage gates are inviolate. Never advance from Stage 3 to Stage 4 unless coverage meets `{coverage_threshold}`. The loop cap prevents infinite regress; when reached, halt and surface findings without relaxing thresholds."
2. Lines 122–129: Collapse to: "On Stage 2 entry, if `{refresh_design_done}` is false, invoke `agent-architect`. Set `{refresh_design_done}` = true. On subsequent loop-backs, `{refresh_design_done}` remains true — do not re-invoke unless `--refresh-design` is explicitly supplied again."

**Estimated Savings:** ~120 tokens.

---

### MEDIUM

#### 4. **Redundant Stage Transition Descriptions (Stage Prompts, all references/*.md)**
**Severity:** MEDIUM | **Files:** references/01-entry-gate.md (lines 11–12), references/02-development.md (lines 11–13), references/03-coverage-gate.md (lines 11–12), references/04-review.md (lines 10–12), references/05-merge-close.md (lines 10–12) | **Token Count:** ~120 tokens across all 5 files

**What's Wrong:** Each stage prompt begins with a "What Success Looks Like" section that is highly verbose and repetitive:
- "Development starts with confidence. Issue `{n}` is open on GitHub and every required artifact exists." (01-entry-gate, lines 10–11)
- "A PR is open on `feature/issue-{n}-{slug}` with contracts written, all test plan criteria implemented as passing tests, and code that satisfies them. Nothing beyond the test plan scope." (02-development, lines 11–13) — This is clear but very long.
- "Coverage is ≥70%, or gaps are identified and routed to Sentinel for test plan expansion before the loop restarts." (03-coverage-gate, lines 11–12)

These are helpful for human understanding but contain unnecessary elaboration (e.g., "Nothing beyond the test plan scope" is implied by the stage design; "development starts with confidence" is atmospheric).

**Why It Matters:** Moderate token waste on narrative that could be more concise. The intent is clear without the surrounding prose.

**How to Fix:**
1. Tighten each "What Success Looks Like" to 1–2 lines focusing on the actual completion criteria.
2. Example: "02-development: 'PR open on `feature/issue-{n}-*` with all test plan criteria implemented and passing.'"

**Estimated Savings:** ~100 tokens across all stage prompts.

---

#### 5. **Excessive Error Handling Scaffolding (02-development.md, lines 16–27)**
**Severity:** MEDIUM | **Lines:** 16–27 | **Token Count:** ~180 tokens

**What's Wrong:** The "Handoff to Forge" section (lines 16–27) contains detailed routing logic for every possible output state from the `stage2-pre-check.py` script:
- Line 22: `{"pr_found": false}` → proceed
- Lines 23–26: `{"pr_found": true, "pr": N, "state": "OPEN"}` → use re-entry path (3 sub-conditions)
- Lines 24–26: `{"pr_found": true, "pr": N, "state": "<other>"}` → halt with full error emission
- Line 27: `{"error": ...}` → treat as transient failure

This is **complete specification of every branch** of the pre-check logic. While necessary, the formatting is verbose with full JSON examples and repeated "Interactive/Headless" branching for each case.

**Why It Matters:** The logic is correct but over-documented for the model context. The model doesn't need to learn every error case; it needs to know the happy path and critical halts.

**How to Fix:**
1. Condense to a table or 5–6 line summary: "Run stage2-pre-check.py. If `pr_found: false`, proceed. If `pr_found: true` and state is OPEN, record PR and continue. If state is not OPEN, halt with the error. If the script returns error, treat as transient and halt."
2. Move the detailed JSON schema (what each field means) to inline script documentation.

**Estimated Savings:** ~100 tokens.

---

#### 6. **Verbose Loop History Documentation (SKILL.md, lines 116–120)**
**Severity:** MEDIUM | **Lines:** 116–120 | **Token Count:** ~80 tokens

**What's Wrong:** The loop history tracking section is extremely detailed about the JSON structure being appended:
```json
{"loop": {loop_count}, "re_entry_reason": "{last_re_entry_reason}", "coverage_pct": {coverage_pct}, "tests_added": {cases_added_or_null}}
```
And then explains: "`tests_added` is `cases_added` from the Stage 3 Sentinel response for coverage-gap loops, or `null` for shadow-findings loops."

This level of schema detail doesn't belong in the skill orchestration logic — it's implementation scaffolding.

**Why It Matters:** Token waste on JSON schema documentation that could live in comments.

**How to Fix:** Replace with 2–3 lines: "On loop-back, append the current loop iteration to `{loop_history}` with re-entry reason, coverage %, and test cases added (null for shadow-findings loops)."

**Estimated Savings:** ~40 tokens.

---

### LOW

#### 7. **Minor Verbosity in Coverage Gate Detection (03-coverage-gate.md, lines 14–29)**
**Severity:** LOW | **Lines:** 14–29 | **Token Count:** ~120 tokens

**What's Wrong:** The "Detect Language and Tool" section uses conditional phrasing that could be more direct:
- Line 15: "**If `{coverage_command}` was supplied via `--coverage-command`:** skip detection entirely..." — Conditional structure with full sentence.
- Lines 25–27: Detailed error handling with repeated "Headless/Interactive" branching.

The logic is sound but could be more concise.

**How to Fix:** Tighten to: "If `{coverage_command}` was supplied, use it directly. Otherwise, run language detection script. On detection failure, check `COVERAGE_CMD` env var as fallback. If no fallback, halt. On success, proceed to Run Coverage."

**Estimated Savings:** ~60 tokens.

---

#### 8. **Reference to Script Output Without Self-Containment Hint (03-coverage-gate.md, line 41)**
**Severity:** LOW | **Lines:** 41 | **Token Count:** ~20 tokens

**What's Wrong:** Line 41 says "Use `coverage_pct` for the threshold check and `uncovered` for the Sentinel brief." This assumes the reader understands what the parse-coverage-report script outputs, but the script is not invoked locally in this file — it's referenced as an external tool.

Minor clarity issue: the stage prompt could brief what those fields mean in context.

**How to Fix:** Add: "This returns coverage percentage and list of uncovered file paths."

**Estimated Savings:** Negligible (adds clarity, net neutral token impact).

---

## Strengths

1. **Excellent Domain Framing (SKILL.md Overview, lines 8–16):** The Overview establishes that this is a *process conductor*, not a code-writing agent. It clearly states the loop invariant (coverage ≥70%, no Medium+ findings from Gauntlet), and positions the workflow in the broader system (Forge, Sentinel, Gauntlet). This is exemplary theory-of-mind guidance.

2. **Clear Stage Routing (SKILL.md Stages table, lines 106–114):** The 5×4 table is an excellent, scannable summary of what each stage does, who it coordinates with, where it exits, and where the implementation lives. This is proper progressive disclosure — the detailed stage prompts expand on this table.

3. **Unambiguous Progression Conditions (All Stage Prompts):** Every stage prompt has a "Stage Complete When" section with explicit checkboxes and routing logic. This is professional craft — no ambiguity about when a stage is done or where to go next.

4. **Proper Self-Containment (All Stage Prompts):** Stage prompts do not reference "as described in SKILL.md" or assume prior context. Each prompt is complete and can be read independently. The config header and progression conditions are self-contained.

5. **Principled Loop Architecture (SKILL.md lines 28–34, 131–145):** The loop cap logic is clearly justified: it prevents infinite regress, not quality lowering. The distinction between *transient* and *permanent* failures in subagent handling (lines 186–189) shows sophisticated error classification.

6. **Careful State Management (SKILL.md lines 75–102):** State is explicitly written at every stage transition and loop-back, making it possible to resume from crashes without losing work. This is a best practice for long-running workflows.

7. **Headless Mode Design (SKILL.md lines 35–46, 149–178):** The distinction between interactive (terse narrative) and headless (pure JSON) communication is thoughtful. The model knows exactly when to emit JSON and when to emit prose.

---

## Summary of Recommendations

| Finding | Severity | Location | Estimated Savings | Priority |
|---------|----------|----------|------------------|----------|
| Headless Output Contract too detailed | HIGH | SKILL.md:149–178 | ~400 tokens | Extract to separate spec file |
| State management commands over-specified | HIGH | SKILL.md:75–102 | ~200 tokens | Move to SCRIPTS.md reference |
| Defensive padding & meta-explanation | HIGH | SKILL.md:28–34, 122–129 | ~120 tokens | Tighten phrasing |
| Redundant stage success descriptions | MEDIUM | All stage prompts | ~100 tokens | Shorten "What Success Looks Like" |
| Error handling scaffolding verbose | MEDIUM | 02-development.md:16–27 | ~100 tokens | Condense to summary |
| Loop history JSON over-documented | MEDIUM | SKILL.md:116–120 | ~40 tokens | Move schema to comments |
| Coverage detection section verbose | LOW | 03-coverage-gate.md:14–29 | ~60 tokens | Tighten phrasing |
| Self-containment clarity | LOW | 03-coverage-gate.md:41 | Negligible | Add brief output description |

**Total Estimated Savings:** ~1,020 tokens (28% reduction) while preserving all essential information.

**Overall Craft Quality:** Excellent. The workflow demonstrates professional orchestration logic, clear progression, and proper scope. With the above pruning, it would be exemplary.

