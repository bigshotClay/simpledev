---
name: entry-gate
description: Validates all prerequisites are in place before development begins
---

# Entry Gate

## Config

Use `{communication_language}` for all output. Format responses as markdown. In headless mode, all non-JSON output goes to stderr.

## What Success Looks Like

Issue `{n}` is open on GitHub and every required artifact exists.

## Validation

Run the prerequisites script:
```
python3 scripts/check-prerequisites.py --issue {n} --project-root {project-root} --skills-root {project-root}/skills --check-plan-content
```

**`{"status": "pass"}`** → if a `warnings` array is present and non-empty, print each element of `warnings` verbatim as a soft notice. Then load `references/02-development.md`.

**`{"status": "fail", "missing": [...]}`** →
- **Headless:** emit and stop: `{"status": "halted", "exit_reason": "entry_gate_failure", "issue": "{n}", "stage": 1, "loop_iterations": 1, "missing": [<array from script>]}`
- **Interactive:** halt and report each entry in `missing`:
  - `check: "issue"` → "Issue #{n} not found or already closed. Verify the issue number and rerun."
  - `check: "design"` AND `check: "test_plan"` both missing → emit first-run orientation: "Both upstream artifacts are missing. This skill runs after the Architect and Sentinel have prepared the issue. **Step 1:** run `agent-architect --issue {n}` to generate the design doc. **Step 2:** run `agent-shift-left --issue {n}` to generate the test plan. Then rerun this skill."
  - `check: "design"` (alone) → "Architecture design not found at `planning/designs/issue-{n}-design.md`. **Next step:** run `agent-architect --issue {n}` to generate the design, then rerun this skill."
  - `check: "test_plan"` (alone) → "Test plan not found at `planning/test-plans/issue-{n}-plan.md`. **Next step:** run `agent-shift-left --issue {n}` to generate the test plan, then rerun this skill."
  - `check: "test_plan_content"` → "Test plan exists but has no test cases. Run `agent-shift-left --issue {n}` to populate `planning/test-plans/issue-{n}-plan.md`, then rerun."
  - `check: "required_agent"` → halt with: "Required agent `{name}` is not installed at `{project-root}/skills/{name}/SKILL.md`. Install it before running shift-left-dev. See the `message` field in the missing entry for details."

## Stage Complete When

All of the following are true:
- [ ] `check-prerequisites.py` returned `{"status": "pass"}`
- [ ] Any `warnings` entries have been printed as soft notices
- [ ] `references/02-development.md` is loaded and active

**Routing:** When all prerequisites are validated, proceed to Stage 2. If any prerequisite check fails, halt — do not advance.
