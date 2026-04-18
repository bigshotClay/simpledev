# Prompt Craft Analysis — shift-left-dev

**Scanner:** PromptCraftBot
**Date:** 2026-04-18
**Skill:** `/Users/clay/Development/simpledev/skills/shift-left-dev`

---

## Assessment

**Skill type:** Complex multi-stage workflow with branching, subagent orchestration, and interactive/headless dual-mode execution. This is the most context-demanding skill type — outcome + rationale + selective HOW is the right balance, and this skill delivers it.

**Overview quality:** The Overview (9 lines) is well-constructed. It establishes mission, names the three subagents and their roles, states the loop invariant with precision, and defines workflow position relative to upstream producers. This is load-bearing context, not padding — the agent needs to understand the conductor role, the quality gates, and the upstream/downstream relationships to make good routing decisions throughout the loop. Not excessive for a skill of this complexity.

**Progressive disclosure:** Excellent. SKILL.md (149 lines, ~2,956 tokens) stays well within the multi-branch guideline of ~250 lines. All detailed stage logic is deferred to `references/` files loaded on demand. The Stages table is the right abstraction — it gives the agent a unified map of the skill's structure without inlining stage procedures. HEADLESS-SPEC.md is similarly extracted rather than embedded.

**Overall synthesis:** This is a well-crafted orchestration skill. The SKILL.md correctly separates global concerns (identity, principles, state management, failure handling, activation) from per-stage concerns (deferred to references). The stage prompt files are procedurally dense by design — the skill IS the procedure — and each correctly includes a config header, a "What Success Looks Like" framing block, and explicit completion conditions. The main finding is a self-containment gap: stage prompts reference SKILL.md concepts by variable (`{project-root}`, subagent failure handling policy) without providing fallback context. For a long-running multi-loop workflow, context compaction is a realistic risk.

---

## Prompt Health Summary

| File | Config Header | Progression Conditions | Self-Contained |
|------|:---:|:---:|:---:|
| `SKILL.md` | N/A (not a stage prompt) | Yes | N/A |
| `references/01-entry-gate.md` | Yes | Yes | Mostly |
| `references/02-development.md` | Yes | Yes | Mostly |
| `references/03-coverage-gate.md` | Yes | Yes | Mostly |
| `references/04-review.md` | Yes | Yes | Mostly |
| `references/05-merge-close.md` | Yes | Yes | Yes (context guard present) |
| `references/HEADLESS-SPEC.md` | N/A (reference spec) | N/A | Yes |

**Notes:**
- All five stage prompts have config headers (`> Config: Use {communication_language}...`) and explicit "Stage Complete When" checklists — this is good craft throughout.
- `05-merge-close.md` uniquely includes a **Context Guard** section that re-reads state from file if variables are missing. This is the right pattern and is notably absent from other stages.
- Pre-pass detected 0 stage prompts at root (all are in `references/`) — these are loaded on demand, which is correct for this design.

---

## Key Findings

### MEDIUM — Self-Containment Gap: Stages 1–4 Reference SKILL.md Policy Without a Fallback

**Affected files:**
- `references/02-development.md` line 26: `"...treat as transient subagent failure and halt per the Subagent Failure Handling policy in SKILL.md."`
- `references/03-coverage-gate.md` line 63: `"...halt per Subagent Failure Handling policy."`
- `references/04-review.md` lines 38–40: Back-references to SKILL.md for both `no_report` failure handling paths

**What's wrong:** Three stage files delegate the failure-handling procedure to "the policy in SKILL.md" without restating the essential action. If context compacts during a long multi-loop run (Stage 3 or 4 on loop 2 or 3), SKILL.md may no longer be active context. The agent will encounter a failure condition and have no instruction to fall back on.

**Why it matters:** This workflow is explicitly designed for multi-loop execution that can run for an extended period. Context compaction during Stage 3/4 on loop 2+ is not a hypothetical — it is a likely operational scenario. When the policy reference breaks, the agent has no guidance: it may silently continue, ask the user, or produce inconsistent output.

**`05-merge-close.md` is the exception:** It includes a Context Guard that restores state from file — this is the correct pattern and demonstrates the design team knows about this failure mode.

**Fix:** In each stage file that says "halt per the Subagent Failure Handling policy in SKILL.md," add a one-sentence inline summary of the essential action. Example for `02-development.md` line 26:
```
Treat as transient subagent failure: write state file, then halt (Headless: emit {"status":"failed","exit_reason":"subagent_failure",...}; Interactive: report agent, stage, and recovery steps).
```
This doesn't need to duplicate the full policy — just enough that the agent can execute correctly without SKILL.md in context.

---

### MEDIUM — `04-review.md`: Subagent Return Contract Not Specified for Gauntlet

**Affected file:** `references/04-review.md` lines 16–23

**What's wrong:** The Sentinel invocation in Stage 4 (shadow path, line 44–48) correctly specifies the exact JSON Sentinel must return. The Gauntlet invocation (lines 16–23) does not specify a return contract. The prompt says "the Gauntlet reads the issue, design, test plan, and PR diff, and produces [artifacts]" but does not specify what format the Gauntlet returns to the conductor, nor what the conductor should do if the Gauntlet returns unexpected output or no signal.

**Why it matters:** The conductor relies on `gauntlet-verify.py` to determine success/failure rather than parsing Gauntlet output directly — and the script handles all routing. However, there's no instruction for what happens if the Gauntlet hangs, returns a non-JSON structure, or otherwise gives an ambiguous signal before `gauntlet-verify.py` runs. This is a minor gap given the script-mediated routing, but differs from the explicit return contracts used for Sentinel (Stage 3 line 67, Stage 4 line 44).

**Fix:** Add a one-sentence note after the Gauntlet invocation: "After the Gauntlet completes (or times out), proceed directly to **Route the Verdict** — do not inspect Gauntlet output directly." This closes the ambiguity without adding significant tokens.

---

### LOW — `SKILL.md` State Writes Section: Suggestive `--help` Reference

**Affected file:** `SKILL.md` line 97

**What's wrong:** "Run `scripts/state.py write --help` for all optional flags." This is a suggestive reference — the agent may or may not consult it, and there's no context for when consulting it is needed.

**Why it matters:** Minor. The agent can likely determine what flags to pass from context. However, if the agent does run `--help` when it shouldn't (e.g., in headless mode where extra stdout output could corrupt the JSON stream), this could cause a subtle issue.

**Fix:** Either enumerate the key optional flags inline (coverage_pct, loop_count, last_re_entry_reason) or make it mandatory: "Run `python3 scripts/state.py write --help` to confirm available flags before first use." As written, it's soft guidance that the agent may silently skip.

---

### LOW — `SKILL.md` Headless Output Contract Section: Summary vs. Spec Mismatch Risk

**Affected file:** `SKILL.md` lines 135–137

**What's wrong:** The SKILL.md section titled "Headless Output Contract" says "Load `references/HEADLESS-SPEC.md` for the full JSON schema. Summary: [abbreviated schema description]." The summary in SKILL.md is accurate but abbreviated — it omits substep heartbeat types and the `artifacts` block on success exits. If HEADLESS-SPEC.md is not loaded (or context compacts), the agent will emit incomplete headless output.

**Why it matters:** The summary is a soft fallback, not a complete spec. The instruction to load the spec is correctly placed, but there's no enforcement mechanism. In headless mode, malformed output breaks downstream callers silently.

**Fix:** Strengthen the load instruction to mandatory language: "At skill activation in headless mode, load `references/HEADLESS-SPEC.md` immediately after loading this file." Currently this is conditional on the caller asking for headless — make it a precondition of entering headless mode.

---

### NOTE — SKILL.md Identity and Communication Style Sections Are Well-Positioned

**Files:** `SKILL.md` lines 18–26

These sections (8 lines combined) are appropriate for an orchestration skill with dual interactive/headless modes. The Identity section prevents the agent from overstepping (writing code), and the Communication Style section shapes output format for both modes. This is not verbosity — it is load-bearing role definition that would be expensive to lose to compaction. Worth preserving.

---

### NOTE — Principles Section Is Genuinely Load-Bearing

**File:** `SKILL.md` lines 28–34

Four principles, each with a rationale clause. The rationale for principle 4 ("The loop cap exists to prevent infinite regress, not to lower the quality bar") directly prevents a foreseeable agent failure mode: reaching the cap and responding by relaxing thresholds to exit. This is textbook design rationale that prevents the agent from undermining a non-obvious constraint. Do not cut.

---

### NOTE — Stage Reference Files Use Consistent Structure Throughout

All five stage files follow the same structure: YAML frontmatter → config header → "What Success Looks Like" → procedures → "Stage Complete When" checklist → Routing note. This consistency is a craft strength — the agent can orient quickly in any stage file regardless of whether SKILL.md is in context.

---

## Strengths

1. **Progressive disclosure is correct throughout.** SKILL.md is 149 lines for a 5-stage looping multi-subagent workflow — this is disciplined. All detail lives in `references/`.

2. **Script-mediated routing.** Deterministic decisions (coverage threshold check, PR state, Gauntlet verdict routing) are delegated to Python scripts that return structured JSON. This is excellent intelligence placement — the agent handles judgment, scripts handle deterministic operations.

3. **Explicit return contracts for Sentinel.** Both Stage 3 (line 67) and Stage 4 (line 44) specify exactly what JSON Sentinel must return and instruct Sentinel to return nothing else. This prevents the conductor from having to parse narrative output from a subagent.

4. **`05-merge-close.md` Context Guard.** The context guard pattern (restore state from file if variables are missing) is the right answer to context compaction in the final stage. It should be adopted in earlier stages as well — but its presence in Stage 5 shows the design is aware of the problem.

5. **Failure classification taxonomy.** The `failure_class: transient | permanent | unknown` taxonomy (SKILL.md lines 145–148) is specific and actionable — callers can decide whether to retry without prompting. This is not something the agent would produce correctly without the taxonomy being explicit.

6. **Loop cap with surface-and-halt semantics.** The loop cap correctly surfaces findings rather than silently dropping the quality bar. The rationale note in Principle 4 reinforces this — the agent will not "optimize" toward convergence by relaxing thresholds.

7. **`{loop_history}` carries forward correctly.** The loop-back instruction (SKILL.md line 113) specifies exactly what to append to `{loop_history}` and distinguishes between coverage-gap and shadow-findings as re-entry sources. This preserves the convergence summary correctly across all exit paths.
