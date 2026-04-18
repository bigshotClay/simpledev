# Workflow Integrity Analysis — shift-left-dev

**Scanner:** WorkflowIntegrityBot
**Skill:** `/Users/clay/Development/simpledev/skills/shift-left-dev`
**Date:** 2026-04-18

---

## Assessment

`shift-left-dev` is a well-structured complex workflow with a clear orchestration model and a solid five-stage progression. The core structural skeleton is sound — all five stages exist, are numbered sequentially, and carry explicit progression conditions. One critical discrepancy exists between the SKILL.md stage references and where the files actually live: SKILL.md references `references/01-entry-gate.md` (correct path) but the pre-pass scanner flagged both referenced stages as missing because it was looking at the skill root rather than `references/` — this is a pre-pass tooling issue, not a skill defect. The skill has two genuine structural findings worth addressing.

---

## Key Findings

### CRITICAL

None.

---

### HIGH

**1. Stages 3–5 referenced in the table but not loaded in On Activation instructions**
- File: `SKILL.md`, line 36
- The `On Activation` section tells the executor to "load `references/01-entry-gate.md`" and later says to "load the stage file for that stage number (e.g., `references/02-development.md` for Stage 2)." The load-path pattern is established by example, but stages 3–5 are never explicitly named in the load instruction. The example uses only Stage 2, leaving the executor to infer the naming pattern for `references/03-coverage-gate.md`, `references/04-review.md`, and `references/05-merge-close.md`. This is fine in practice because the stage files themselves contain the `load references/0N-*.md` forward-links — but the On Activation routing description is incomplete on its own.
- Fix: Change the Stages section load instruction to enumerate all five paths, or at minimum state the pattern explicitly: "Load `references/0{N}-{slug}.md` where N is the stage number and slug matches the table above."

**2. `--start-stage` flag declared but no guard against skipping the Entry Gate**
- File: `SKILL.md`, lines 22–23
- The `--start-stage` arg allows resuming from any stage (1–5). Stage 1 (Entry Gate) is the prerequisite validator — jumping past it to Stage 2+ without validation could start development against missing artifacts. There is no instruction to re-run the Entry Gate checks or verify prerequisites when using `--start-stage 2` or higher.
- Fix: Add a note that `--start-stage` values ≥2 assume prerequisites have already been verified; if in doubt, run Stage 1 manually first. Alternatively, add a lightweight prerequisite check at the top of `02-development.md` when a re-entry reason is not present (i.e., not a loop-back).

---

### MEDIUM

**3. Pre-pass scanner false positive — stages live in `references/`, not root**
- File: `SKILL.md`, lines 24 and 36; pre-pass report
- The pre-pass flagged `01-entry-gate.md` and `02-development.md` as missing because it searched the skill root (`shift-left-dev/`) rather than `references/`. All five stage files exist at `references/`. The SKILL.md references are correctly written (`references/01-entry-gate.md`). This is a scanner configuration issue but it produces misleading critical findings in the pre-pass report.
- Fix (tooling): Update `prepass-workflow-integrity.py` to search `references/` in addition to the skill root when checking for complex workflow stage files. No change to the skill itself is required.

**4. `{loop_count}` placeholder used in progress prefix but not initialized in On Activation**
- File: `SKILL.md`, line 40
- The progress prefix `[Shift-Left | Stage {stage}/5 | Loop {loop_count}]` uses `{loop_count}` as a runtime variable. The loop iteration cap section (line 38) states "Track a `{loop_count}` starting at 1," but this initialization instruction lives in the loop cap block — not in On Activation. An executor that reads On Activation and jumps to Stage 1 without reading the full Stages section may not initialize `{loop_count}` before the first progress prefix is emitted.
- Fix: Move the `{loop_count}` initialization sentence ("Track a `{loop_count}` starting at 1. Increment on every Stage 2 re-entry.") into the On Activation section, just before or after the issue number prompt.

**5. Stage 3 `diff-cover` fallback uses hardcoded `main` branch**
- File: `references/03-coverage-gate.md`, line 43
- The legacy coverage debt check runs `diff-cover coverage.xml --compare-branch=main`. This hardcodes `main` as the base branch. Projects using `master`, `develop`, or a custom default branch will produce incorrect diff-cover results.
- Fix: Use `{base_branch}` config variable if defined, or detect the default branch via `gh repo view --json defaultBranchRef --jq '.defaultBranchRef.name'` before running the command.

**6. Stage 5 completion JSON uses `{YYYY-MM-DD}` as a literal placeholder**
- File: `references/05-merge-close.md`, line 36
- The completion summary template shows `"merged_at": "{YYYY-MM-DD}"`. This is a format hint, not a config variable — the executor must substitute the actual date. However, the surrounding instructions do not tell the executor to substitute this with the actual merge date. Without explicit instruction, some executors may emit the literal string `{YYYY-MM-DD}`.
- Fix: Change to: `"merged_at": "{today's date in YYYY-MM-DD format}"` or add an explicit instruction: "Substitute `{YYYY-MM-DD}` with today's date."

---

### LOW

**7. Stages table column header "Coordinates With" is mildly inconsistent with the stage file language**
- File: `SKILL.md`, line 30
- The table uses "Coordinates With" for the agent column, but the stage files use "Invoke" and "Handoff to." This is a minor framing inconsistency that doesn't affect correctness.
- Fix (optional): Rename the column to "Invokes" to match stage file language.

**8. Subagent Failure Handling section could name the Stage 3 and Stage 5 agents**
- File: `SKILL.md`, lines 43–47
- The failure handling section lists three agent names (`agent-dev`, `agent-shift-left`, `agent-code-review-gauntlet`), but Stages 3 and 5 don't invoke any subagents — scripts do the work. This is accurate but could be clearer by noting that script failures (not just agent failures) in Stages 3 and 5 also warrant a halt.
- Fix (optional): Add a brief note: "Script failures in Stages 3 and 5 (coverage tooling, issue-close verification) should also halt with the stage number and script name reported."

---

## Strengths

- **Stage files are complete and fully cover all five stages.** Numbered sequentially (`01` through `05`), descriptively named, and all present in `references/`. No orphaned or missing files.
- **Every stage has explicit, testable progression conditions.** Each stage file's routing logic is concrete: script exit codes, file existence checks (`ls planning/shadows/...`), and numeric thresholds (≥70%). This is exactly the kind of specificity the scanner calls for.
- **Config headers are present in all five stage files.** Every stage carries `> Config: Use {communication_language}` at the top — correct use of runtime config variables.
- **Loop cap and loop-back mechanics are well-specified.** The three-loop convergence cap with a specific halt message and the `--start-stage` resume path are both clearly defined, preventing runaway loops and giving users a clear recovery path.
- **Headless mode is properly handled.** The `--headless` / `-H` flag is declared in On Activation, headless behavior is defined per-stage where relevant (Stage 5 emits JSON to stdout), and user interaction in Stage 3 has a documented fallback path.
- **Frontmatter is clean and correctly formatted.** Name matches folder name (`shift-left-dev`), description is two-part with quoted specific trigger phrases, no extra frontmatter fields present.
- **No template artifacts.** No orphaned `{if-complex-workflow}` blocks, bare `{displayName}` or `{skillName}` placeholders, or other build residue.
- **Over-specification is absent.** Stage files focus on outcomes and decision points, not mechanical LLM procedures. The scripts do the heavy lifting for language detection and coverage parsing — the AI's job is routing, not reinventing tooling.
