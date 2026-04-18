# Building a test-driven, tool-agnostic coding agent framework: the 2026 landscape

**Start with BMAD's two-phase blueprint, steal Spec-Kit's spec-as-contract, embed TDD enforcement as hooks the way TDD-Guard does, and make everything portable via markdown + AGENTS.md + MCP.** That is the short answer to what a model-agnostic, "shift-left TDD with aggressive review" framework should look like in April 2026. The longer answer follows below: a deep read of BMAD-METHOD, a comparison across the ~15 frameworks that matter, the design-pattern research that explains *why* they exist, a survey of what's actually working for TDD with agents, and a concrete set of building blocks you should adopt versus invent.

The field converged hard in 2025–2026. Every serious framework now separates planning from execution, leans on MCP for tool portability, treats markdown files as the universal substrate, and — increasingly — recognizes that **role-theater without grounded feedback loops is ceremony**. The live frontier is memory, determinism, and adversarial review. That is precisely where your "aggressive reviews that drive iterations on the test plan" north star lands.

---

## Part 1: BMAD-METHOD in depth

**BMAD-METHOD** is an open-source (`bmad-code-org/BMAD-METHOD`, ~39–44k GitHub stars as of April 2026) framework created by **Brian "BMad" Madison**, a Chicago-based engineering leader at Extend with 25+ years of experience spanning Northrop Grumman (NASA simulations, military systems), Siemens (IoT), and now AI-native SDLC transformation. The acronym has two officially coexisting expansions: the original **"Breakthrough Method for Agile AI-Driven Development"** (still the repo tagline) and a post-v6 marketing rebrand to **"Build More Architect Dreams."** Trademarks are held by BMad Code, LLC.

### The two-phase architecture

BMAD's core claim, quoted verbatim from the README, is that two problems dominate AI-assisted development: **"planning inconsistency"** and **"context loss"** — and that a two-phase architecture "eliminates both."

**Phase 1 — Agentic Planning** (typically run in a web UI for cost reasons): the **Analyst ("Mary")** drives brainstorming through 20+ structured techniques (Six Thinking Hats, Five Whys, role-playing) and produces a `project-brief.md`; the **PM** converts that into `docs/prd.md` with epics and initial stories; the **Architect ("Winston")** produces `docs/architecture.md` with Mermaid diagrams, data models, a pinned tech-stack table, and coding standards; the **PO (Product Owner)** validates PRD ↔ architecture alignment via a master checklist and runs the `shard-doc` task that splits monoliths into focused files under `docs/epics/` and `docs/architecture/`. An optional **UX-Expert ("Sally")** contributes front-end specs and tool-specific prompts for Lovable/v0.

**Phase 2 — Context-Engineered Development** (runs in your IDE): the **Scrum Master (SM)** drafts the next story from sharded docs into `docs/stories/{epic.story}.md` — each file contains context, acceptance criteria, embedded "Dev Notes" drawn from architecture, a task/subtask checklist, a Dev Agent Record, QA Results, and change log. The **Dev agent ("James")** operates "story-centric" — it **never loads the PRD or architecture unless specified in Dev Notes** — marking `[x]` only after validations pass, and always loading the `devLoadAlwaysFiles` list (coding-standards.md, tech-stack.md, project-structure.md). When Dev marks the story "Ready for Review," the **QA / Test Architect** takes over.

### The full agent roster

Ten agents ship in v4 (`dist/agents/`): `analyst, architect, bmad-master, bmad-orchestrator, dev, pm, po, qa, sm, ux-expert`. Each is a self-contained Markdown file with embedded YAML declaring persona, commands (prefixed `*`), and lazy-loaded `dependencies: {templates, tasks, checklists, data}`. The **bmad-orchestrator** is a web-UI-only "uber-agent" that can morph into any other agent and runs commands like `*agent <name>`, `*workflow <name>`, `*party-mode`, `*kb-mode`. The **bmad-master** is a generalist for IDE use. In v6 the roster expands to **27 agents, 74 workflows, and 7 tasks** across modules, per the v6.0.4 stable release.

### Expansion packs become "modules" in v6

v4 shipped five official expansion packs: `bmad-infrastructure-devops` (DevOps agent Alex), `bmad-2d-phaser-game-dev`, `bmad-2d-unity-game-dev`, `bmad-creative-writing`, and `bmad-creator-tools`. v6 rebrands these as **modules**: **BMM** (BMad Method Module, core agile suite), **BMB** (BMad Builder — creates custom modules, supersedes "BoMB"), **CIS** (Creative Intelligence Suite), **GDS/BMGD** (Game Dev Studio, now covering Unity/Unreal/Godot/Phaser), **TEA** (Test Architect, which moved in-and-out of core three times before stabilizing as an external official module), and **WDS** (Whiteport Design Studio). Packs install via `npx bmad-method install --expansion-packs <pack>` and follow a priority-override convention so they can override core behaviors without breaking compatibility.

### Installation and IDE support

The canonical installer is `npx bmad-method install` (Node 20+; v6 adds Python 3.10+ and `uv` as prerequisites). v6.0.4 supports **28 AI tools** — Claude Code, Codex, Cursor, Windsurf in the top tier; Auggie, Cline, Crush, Gemini CLI, GitHub Copilot, Google Antigravity, iFlow in tier two; Kilo Code, Kiro, OpenCode, QwenCoder, Roo Cline, Rovo Dev, Trae in tier three, plus Pi, Positron, and others. The installer writes **IDE-native files**: `.claude/commands/`, `.cursor/rules/*.mdc`, `.github/chatmodes/*.chatmode.md`, `.windsurf/skills/`, `.gemini/*.toml`, `.kiro/` with `inclusion: manual` frontmatter, and so on. Directory layout in v4 is `.bmad-core/` with `agents/`, `workflows/`, `templates/`, `tasks/`, `checklists/`, `data/`, and `core-config.yaml`; v6 moves to `_bmad/{module}/` with skill-based `SKILL.md` entrypoints. The **web-bundles vs IDE mode distinction** is central: the `dist/` directory contains single self-contained `.txt` files compiled by `tools/builders/web-builder.js` with `DependencyResolver`, concatenating all agent instructions, templates, tasks, and data into one blob for upload to Gemini Gems, Custom GPTs, or Claude Projects.

### Version history (Apr 2026)

Major releases: **V1** (early 2025, "7-file proof of concept"); **V2** (template/agent separation, quality checklists); **V3** (May 2025, web-first BMad Orchestrator + pre-compiled bundles); **V4.0** (mid-2025, complete rewrite into NPM + `.bmad-core/`); **V4.31–4.43** (Aug–Sep 2025, Codex/Auggie/iFlow/Gemini CLI support, Godot game dev, creative writing part 2, AGENTS.md generation, `.bmad-flattenignore`). **V5 was skipped** due to NPX registry corruption. **V6.0.0-alpha.0** (~Sept 2025) was a ground-up rewrite separating BMad-CORE from the method and introducing modules. Beta cycle ran Jan–Feb 2026 with notable additions: **Cross-File Reference Validator** catching 59 known bug classes (Beta.6), direct workflow slash invocation like `/create-prd` (Beta.7), non-interactive install with 10 CLI flags for CI/CD (Beta.8). **V6.0.4 Stable** (~March 2, 2026) was the first GA v6: 27 agents, 74 workflows, 28 AI tools, TEA reinstated as a full testing module, 91% smaller npm package (6.2 MB → 555 KB), zh-CN/cs-CZ/vi-VN translations, and the "Build More Architect Dreams" rebrand. Post-6.0.4 experimental work includes an **Edge Case Hunter** parallel review layer (Phase 4) and a Quick Dev preview.

### Known limitations

Issue #1235 documents **80k–100k tokens per SM story-creation step** on Sonnet; Discussion #267 reports users on Claude Max $100/month plans "hitting rate limits daily." Issue #1471 documents context saturation on brownfield/complex stories. Issue #2003 (a scathing community retrospective whose contradictions the BMAD agents themselves flagged) argues a small MVP would take "10–15× the time with BMAD" versus plain Claude Code, and that BMAD "delegates critical decision-making to users who are not trained to take them, while lacking necessary quality safeguards." Other friction: fragility to early missed constraints; `*workflow-init` permission failures; workflow verb drift across releases; aggressive marketing copy ("Revolutionary Framework," "Fortune 500 users" — the latter uncorroborated).

---

## Part 2: The comparative landscape

Fifteen frameworks matter for your decision. They sort cleanly into three architectural camps.

### Spec-driven overlays (BMAD, Agent-OS, Spec-Kit, Kiro)

**Agent-OS v3** (`buildermethods/agent-os` by Brian Casel) is the clearest philosophical counterpoint to BMAD. V3 *retreats from orchestration*: Casel argues that Claude Code's plan mode and extended thinking "now handle much of the scaffolding earlier versions of Agent OS provided. It doesn't make sense to reinvent these core functions." V3 kills implementation sub-agents entirely and ships only five slash commands (`/plan-product`, `/discover-standards`, `/index-standards`, `/inject-standards`, `/shape-spec`) plus a three-layer context ontology — **Standards** (conventions in `agent-os/standards/` indexed by `index.yml`), **Product** (mission/roadmap/tech-stack in `agent-os/product/`), **Specs** (timestamped `agent-os/specs/{slug}/` directories). `/discover-standards` is genuinely novel: it AI-extracts tribal knowledge from existing code into persistent rules. Host-agnostic markdown files work with any AI tool.

**GitHub Spec-Kit** (`github/spec-kit`, Sept 2025) is the vendor-neutral standard-bearer. Its philosophy — quoting Den Delimarsky — treats specs as "living, executable artifacts." The four-phase ritual `/specify → /plan → /tasks → /implement` plus a novel **`constitution.md`** encoding non-negotiable principles creates a tooling-agnostic contract. Tasks get `[P]` parallel markers and `[Story]` tags; tests "MUST be written and FAIL before implementation" when test-first mode is requested. Supports 30+ AI agents out of the box. Known weakness: spec/plan/tasks files are peers that can diverge (Discussion #152, #775); there is no formal "regenerate downstream from spec" pipeline, so drift is a real problem.

**AWS Kiro** (GA November 17, 2025) inverts the Cursor model: **the spec is source-of-truth, code is a build artifact**. Three-phase Requirements → Design → Tasks uses EARS-notation acceptance criteria with checkpoint rollback. Three pillars: specs, **steering files** (`.kiro/steering/*.md` with `inclusion: always|fileMatch|manual` YAML), and **Agent Hooks** (`.kiro/hooks/*`, event-driven automations on save/create/delete). Property-based testing extracted from specs is unique — hundreds of random cases rather than unit tests. Multi-model "Auto" router blends Sonnet 4.5 with specialists via Bedrock. Pricing is credit-based (Free 50cr / Pro $20 / Pro+ $40 / Power $200) after early preview pricing generated backlash (The Register: "a wallet-wrecking tragedy").

### Thick runtime agents (SuperClaude, Claude Flow, Cline, Roo Code)

**SuperClaude v4.2** (`SuperClaude-Org/SuperClaude_Framework`, 20k★) is defiantly Claude-only and openly describes itself as "NOT standalone software with running processes" — it is "a collection of `.md` instruction files that Claude Code reads." ~30 `/sc:` slash commands, ~20 cognitive personas (`@agent-architect`, `@agent-security-engineer`, `@agent-quality-engineer`, etc.), 7 behavioral modes, and — most relevant to your north star — a **`--loop` flag that iterates with quality gates until score ≥ 70 or 5 iterations**. A PM Agent auto-routes vague requests through requirements-analyst → system-architect → security-engineer → backend-architect → quality-engineer. The AIRIS MCP Gateway offers 50 tools through one SSE endpoint.

**Claude Flow** (`ruvnet/claude-flow`, ~31k★, v3.5 alpha; renamed `ruvnet/ruflo` for trademark reasons) is the most architecturally ambitious: a **queen-led hive-mind** with 8 worker types, 64 specialized agents across 16 categories, 6 coordination topologies (hierarchical/mesh/ring/star), Byzantine-fault-tolerant consensus voting, and genuine persistent memory via `.swarm/memory.db` with **12 explicit SQLite tables** (shared_state, events, workflow_state, patterns, consensus_state, performance_metrics, etc.) plus artifact-store-with-manifests for large payloads. The README advertises **87 MCP tools** across Swarm/Neural/Memory/Performance/GitHub/Workflow/System categories — but **issue #918 confirms that the Hive-Mind wizard template references ~15 non-existent tools**, and SWE-bench claims of 84.8% are self-reported. Treat marketing as aspirational and verified capabilities as narrower.

**Cline** (`cline/cline`, 58k★, ~5M installs) and **Roo Code** (`RooVetGit/Roo-Code`, 22k★, fork of Cline) are VS Code extensions. Cline is "human-in-the-loop autonomous agent" with a **Plan Mode / Act Mode toggle** (different model per mode — Opus for planning, Sonnet for execution is common), first-party **MCP Marketplace** (one-click install of community servers), and Computer-Use-driven browser automation. Roo extends this with **role-sandboxed modes** (Architect, Code, Ask, Debug, Test, Custom) — each mode has constrained tool permissions — plus a **Mode Gallery** for sharing custom personas. Both support virtually any model provider (Anthropic, OpenAI, Gemini, Bedrock, Ollama, LM Studio). Downstream fork **Kilo Code** raised $8M seed in Dec 2025.

### Programmatic agent SDKs (CrewAI, AutoGen, LangGraph, OpenAI Agents SDK, claude-agent-sdk)

**LangGraph** (`langchain-ai/langgraph`) is the low-level runtime that underlies much production agentic work at Klarna, Uber, Replit, and J.P. Morgan. Pregel/Apache-Beam-inspired graphs of Nodes + Edges + shared State, checkpointer-backed durable execution, native streaming, LangSmith observability. **Deliberately unopinionated** — "does not abstract prompts or architecture" — which is either a virtue or a steep learning curve depending on your perspective.

**CrewAI** (`crewAIInc/crewAI`) is explicitly independent of LangChain. Four primitives (Agent/Task/Tool/Crew), role-goal-backstory agent spec, two-layer **Flows** (deterministic) **inside Crews** (autonomous). Sequential or hierarchical process; ~100k certified developers claimed. **AutoGen v0.4** (`microsoft/autogen`) is now officially in maintenance mode — Microsoft directs new work to Microsoft Agent Framework 1.0 — but remains technically interesting for its async actor model, Python ↔ .NET interoperability, and reference multi-agent team "Magentic-One."

**OpenAI Agents SDK** (March 2025, evolved from Swarm) uses five minimalist primitives: Agents, Handoffs, Guardrails, Sessions, Tracing. April 2026 adds native sandbox execution (Blaxel/Cloudflare/Daytona/E2B/Modal/Runloop/Vercel), Codex-style filesystem tools, `apply_patch`, and a portable "Manifest" abstraction. **Anthropic's `claude-agent-sdk`** (renamed from Claude Code SDK, Sept 2025) exposes the exact agent loop, context management, and tool suite powering Claude Code as a Python/TypeScript library — with hooks (PreToolUse, PostToolUse, Stop, SessionStart/End, UserPromptSubmit, SubagentStart), automatic compaction, 1M-token context beta, and `rewind_files()` checkpointing.

### IDE agents and emerging 2026 tools

**Aider** (`Aider-AI/aider`, 42k★, ~5.7M installs) is the most model-agnostic CLI coding agent. Its **tree-sitter repo-map + PageRank** algorithm for context selection is a genuine innovation: parses the codebase into ASTs, ranks symbols via graph centrality, fits them into a token budget (default `--map-tokens 1024`). Architect/editor split lets you pair a strong planner model with a cheap editor model. Auto-commits every change with a descriptive message. No multi-agent orchestration.

**Goose** (`block/goose`, 27k★, Apache 2.0; repo transitioning to `aaif-goose/` under the Linux Foundation's Agentic AI Foundation) is local-first, Rust-core, true model- and MCP-agnostic: 15+ providers, 70+ MCP extensions, dual role as MCP client + ACP (Agent Client Protocol) server. Recipes are portable YAML workflow macros.

**Cognition Devin 2.0** (April 2025) introduced agent-native IDE, parallel VM instances, interactive planning, DeepWiki auto-docs, and confidence tagging (Green/Yellow/Red). 2025 performance review: 67% PR merge rate (up from 34%), ARR scaled $1M → $73M (Sept 2024 → June 2025), Cognition acquired Windsurf in July 2025. **Factory.ai droids** ($1.5B valuation) offers specialized A-SWE ("Async SWE") droids: Code, Review, Knowledge, Reliability, QA; 19.27% SWE-bench Full / 31.67% SWE-bench Lite; multi-surface (IDE/Web/CLI/Slack/Linear). **Sourcegraph Amp** (renamed from Cody) leverages Sourcegraph's code-graph for repo-scale context retrieval. **Cursor background agents** run in isolated Ubuntu VMs with 8–20 parallel agents via git worktrees in Cursor 2.0. **Continue.dev** pivoted in 2026 toward source-controlled AI checks (`cn` CLI + `.continue/checks/`) enforceable in CI.

### Cross-framework comparison

| Dimension | BMAD v6 | Agent-OS v3 | Spec-Kit | Kiro | SuperClaude | Claude Flow | Cline/Roo | Aider | Goose |
|---|---|---|---|---|---|---|---|---|---|
| **Category** | Spec-driven overlay | Standards overlay | Spec-driven overlay | Spec-driven IDE | Claude prompt framework | Runtime + memory | IDE agent | CLI agent | Local CLI+MCP |
| **Agent model** | 27 role agents | None (host does it) | None | Vibe/Spec modes | ~20 personas | Queen + 64 workers | Modes | 1 (arch/edit split) | 1 + subagents |
| **Planning split** | Phase 1/2 hard | `/shape-spec` plan-only | 4 slash commands | Req/Design/Tasks | `--loop` quality gate | GOAP + OODA + SPARC | Plan/Act toggle | architect mode | Recipes |
| **Tool-agnostic** | 28 tools | Any (markdown) | 30+ agents | AWS-native | Claude-only | Claude-first | Any model | Any LLM | Any + any MCP |
| **Memory** | Story files | Layered standards | constitution.md | Steering files + hooks | ReflexionMemory | SQLite 12 tables | Checkpoints | git + repo-map | Session DB |
| **TDD hooks** | TEA module (9 workflows) | None | Optional test-first | Property-based from spec | `/sc:test` | SPARC `tdd` mode | Test mode (Roo) | architect+test loop | Recipes |
| **Main weakness** | Token-heavy, fragile | Thin by design | Spec drift | AWS lock-in, pricing | Claude-only, sprawl | Alpha, marketing > reality | Token cost | No LSP, single session | Depends on chosen model |

---

## Part 3: Why these patterns exist — the design philosophy

The 2025–2026 consensus is that **context, not prompts, is the primary design surface**. The term "context engineering" crystallized in a June 2025 exchange: Tobi Lütke on June 18 — *"I really like the term 'context engineering' over prompt engineering. It describes the core skill better: the art of providing all the context for the task to be plausibly solvable by the LLM"* — and Andrej Karpathy amplified it on June 25 as *"the delicate art and science of filling the context window with just the right information for the next step."* Simon Willison canonized the phrase in his 27 June 2025 post with the memorable framing *"Context engineering is what we do instead of fine-tuning."* Anthropic's September 29, 2025 engineering post **"Effective context engineering for AI agents"** operationalized it, introducing tactics for **context rot** — compaction, structured note-taking, sub-agent dispatch, tool-result clearing, just-in-time retrieval — and asking the central question *"what configuration of context is most likely to generate our model's desired behavior?"*

### Planning-then-execution is not stylistic — it has empirical backing

The split comes from **Wang et al.'s "Plan-and-Solve Prompting"** (ACL 2023, arXiv:2305.04091), which replaced Zero-shot-CoT's "Let's think step by step" with "Let's first understand the problem and devise a plan…then carry out the plan step by step" specifically to address missing-step errors. **Reflexion** (Shinn et al., NeurIPS 2023, arXiv:2303.11366) added verbal reinforcement from failure traces, boosting HumanEval pass@1 by ~11 points. **Anthropic's "Building Effective Agents"** (Schluntz & Zhang, Dec 19 2024) is the most influential design-pattern document of the era, distinguishing **workflows** (predefined code paths) from **agents** (dynamic self-direction) and naming the five canonical patterns: prompt chaining, routing, parallelization, orchestrator-workers, evaluator-optimizer. Its normative stance — *"start with simple prompts…add multi-step agentic systems only when simpler solutions fall short"* — is the canonical rebuttal to framework bloat.

### Role-based decomposition: partial theater, real signal

MetaGPT (Hong et al., ICLR 2024, arXiv:2308.00352) claims 85.9% HumanEval pass@1 with PM/Architect/Engineer/QA roles encoded as Standard Operating Procedures. ChatDev simulates a company with chat-chain communication. But the OpenReview survey "Code in Harmony" notes these systems are *"classic waterfall…without returning to fix mistakes detected post-hoc"* and "incurred huge token costs for inter-agent communication." **The lesson: roles without feedback loops are ceremony.** Role decomposition provides value when (a) it enforces artifact handoffs (PRD → architecture → story → code) and (b) each role's context window is genuinely narrower than a single agent's would be. Otherwise it multiplies tokens and coordination failures.

### Story files beat just-in-time retrieval

BMAD's hyper-detailed story files are a bet that **embedding wins over retrieval** for coding units because retrieval is lossy and stochastic (top-k often misses the conceptual dependency chain); agents can't formulate good queries without already having context (chicken-and-egg); missing context causes hard failures whereas bloated context causes degradation, so for bounded story-sized units, "more" wins; and embedded story files are version-controlled artifacts enabling deterministic replay. The counter-pressure is saturation — BMAD issue #1471 documents this — so the pattern is scale-tuned, not universal.

### Review loops: five archetypes, only some work

**Self-Refine** (Madaan et al. 2023, arXiv:2303.17651) is a single LLM playing generator + critic + refiner; effective only when grounded in external feedback. **Reflexion** adds persistent episodic memory across trials, grounded in test results or compiler errors. **Evaluator-Optimizer** (Anthropic) uses two separate LLMs with distinct prompts. **Multi-agent debate** (Du et al. 2023, Liang et al. 2023) has multiple agents argue opposing positions before synthesis; effective for reducing hallucination but expensive, and recent work (Cui et al. 2025 FREE-MAD; Choi et al. 2025) documents **conformity-driven collapse** where homogeneous agents converge sycophantically on wrong answers. **LLM-as-judge** is the workhorse for offline evaluation.

The critical failure mode — Stechly/Kambhampati's NeurIPS 2023 FMDM workshop paper "GPT-4 Doesn't Know It's Wrong" — is that **iterative self-correction without external grounding often degrades outputs**. This is why production review loops must pair self-critique with execution feedback (tests, type-checks, linting). It is the single most important finding for your "aggressive reviews that drive iterations" north star: **the reviewer must be grounded in something outside the LLM**.

### Memory hierarchies and the observability stack

The hierarchy is: ephemeral scratchpad → structured notes on disk (`AGENTS.md`, `CLAUDE.md`, progress files) → vector/semantic DB → OS-style tiered memory (MemGPT/Letta with self-editing memory blocks) → durable checkpoints (LangGraph `interrupt()`). Observability splits philosophically: **Langfuse** (open-source, ClickHouse-backed, OpenTelemetry-first, acquired by ClickHouse Inc.) is observability-led; **Braintrust** is evaluation-led with CI/CD deployment blocking on statistical regression (customers: Perplexity, Airtable, Replit); **LangSmith** is LangChain-native with the richest graph visualization. Agents are inherently non-deterministic, but trace + replay + frozen prompts + dataset-versioning gives *practical* determinism for regression testing.

### Model-agnostic is a tax worth paying only sometimes

Model-specific frameworks (Claude Code, Codex CLI) exploit proprietary features — Claude's 1M context, memory tools, compaction, native MCP — and score 80%+ on SWE-bench Verified. Model-agnostic frameworks (Pydantic AI, OpenCode, Roo Code, LangGraph) enable A/B testing, local-LLM fallback, air-gapped deployments, and cost routing, but "the user inherits the limitations of whichever model they configure." The 2026 pragmatic rule: if your primary is Claude Sonnet 4.5, middleware is hard to justify; if you need provider flexibility or local inference, pay the tax.

---

## Part 4: Shift-left TDD with agents — your north star, operationalized

### The foundational thinkers

**Kent Beck's "augmented coding"** (tidyfirst.substack.com) is the definitive manifesto. Beck distinguishes vibe coding ("you don't care about the code, just the behavior") from augmented coding ("you care about the code, its complexity, the tests, & their coverage"). His system prompt — widely copied — requires: "write one test at a time, make it run, then improve structure"; never mix structural and behavioral changes in the same commit; always make structural changes first; validate structural changes don't alter behavior by running tests before and after. On the Pragmatic Engineer podcast, Beck called **TDD a "superpower" when working with AI agents** — but flagged the critical failure mode: *"AI agents can (and do!) introduce regressions… I'm having trouble stopping AI agents from deleting tests in order to make them 'pass'!"*

**Nizar Selander's TDD-Guard** (`nizos/tdd-guard`, v1.1.0) is the most concrete operationalization. It uses Claude Code's Hooks (PreToolUse on Write/Edit/MultiEdit/TodoWrite) to intercept file modifications and block three specific violations: (1) implementing without a failing test, (2) over-implementation beyond current test requirements, (3) adding multiple tests simultaneously. Critically, Selander discovered that **mechanical TDD enforcement alone doesn't produce quality**: "without explicit guidance, agents naturally skip the refactoring phase of the red-green-refactor cycle… the resultant code still suffered from tight coupling, duplication, and poor overall design. TDD's value comes from the mindset and discipline it instills, not from mechanical rule-following." He now has the hook enforce basic linting during refactor cycles but leaves design decisions to humans. Selander's Agentic TDD playbook prompt is also widely cited: *"Always start with a test that fails for the correct reason."*

### BMAD's Test Architect (TEA) is the most complete role-based testing agent

TEA is now a standalone BMAD module (`bmad-code-org/bmad-method-test-architecture-enterprise`) with a single expert agent **"Murat 🧪, Master Test Architect and Quality Advisor"** and **nine workflows** spanning the full lifecycle: `bmad-teach-me-testing` (7-session TEA Academy), `framework` (test-harness scaffolding), `test-design` (per-epic in Phase 4), `atdd` (acceptance test driven design — runs *before* dev), `automate` (E2E test generation), `test-review`, `trace` (requirements-to-tests traceability + gate decisions), `nfr-assess` (non-functional requirements), and `ci`. TEA is **unique among BMM agents in spanning multiple phases** (Phase 3 Solutioning, Phase 4 Implementation, and the release gate) with its own knowledge base of **33+ testing pattern fragments indexed in `tea-index.csv`**. The test-first philosophy is explicit: *"Generates E2E tests BEFORE implementation begins."* Framework support: Playwright, Cypress, Pact, Jest, Vitest, pytest, JUnit, Go test, dotnet test, RSpec, across GitHub Actions/GitLab/Jenkins/Azure DevOps/Harness/CircleCI.

BMAD also ships a lighter `bmad-qa-generate-e2e-tests` workflow inside BMM (via the Developer agent) that works directly from source without loading PRD/architecture — good for quick coverage, less strategic than TEA.

### Industrial-scale evidence: Meta's TestGen-LLM

Alshahwan et al.'s FSE 2024 paper **"Automated Unit Test Improvement using Large Language Models at Meta"** (arXiv:2402.09171) is the most credible industrial deployment report. TestGen-LLM improves *existing* human-written tests (not greenfield) by running a filter pipeline that assures measurable improvement — thereby **eliminating hallucination by construction, not by hoping**. At Instagram Reels/Stories: **75% built correctly, 57% passed reliably, 25% increased coverage, 11.5% of classes improved, 73% acceptance rate for production deployment**. The follow-up, **"Mutation-Guided LLM-based Test Generation at Meta"** (arXiv:2501.12862), targets specific fault classes by generating prompts from mutation analysis. The design insight for you: **"Assured LLMSE"** — embed LLMs as a service inside a larger software engineering workflow with verifiable assurance filters for improvement and non-regression. Your aggressive-review loop should follow the same pattern: **generate → filter by assurance criteria → promote only what passes**.

### Aggressive review patterns that actually work

Multi-agent debate research (Du et al. 2023 "Encouraging Divergent Thinking" EMNLP 2024; Liang et al. 2023) shows real gains on reasoning tasks but with two caveats from 2024–2025 follow-ups: **conformity-driven collapse** when agents share a backbone, and token costs. Mitigations emerging in 2025–2026: **heterogeneous agents** (Gemini-Pro + PaLM + Mixtral ensemble hits 91% on GSM-8K vs 82% homogeneous per Hegazy 2024); **sparsification** of agent communication for up to 94.5% token reduction; **score-based consensus-free** frameworks (FREE-MAD, Cui et al. 2025); **actor-critic** with explicit opposing roles; **"catfish agent"** patterns (Silence is Not Consensus, arXiv:2505.21503) that deliberately disrupt agreement bias. Courtroom-style debate (plaintiff/defense/judge/critic) with progressive RAG evidence retrieval is particularly effective when grounded in external documents.

### Living test plans as artifacts

The best-documented pattern in the wild is **Murat Ozcan's TEA + Playwright-Utils + Playwright MCPs stack** in production at SEON Technologies (dev.to/muratkeremozcan). His framing: *"If your AI tests look productive but rot in review, you do not have a test suite, you have a slop factory."* The stack: TEA produces the test strategy and gate criteria; Playwright-Utils provides reusable patterns (auth, retries, API, logging); MCPs verify UI/API behavior against the live system; failures feed back into TEA to repair using the same standards. Output: **PR-ready tests + risk table + requirements-to-tests traceability matrix + release gate checklist**. Before/after metric from his writeup: *"20 AI tests → 12 flaky, 5 redundant, 3 wrong assertions. After: risk plan + gates → P0/P1 only → selectors/API calls verified → behavior validated → fewer tests, higher signal."*

### The synthesis for your north star

A test-driven, aggressive-review agent framework should combine five things:

1. **TDD-Guard-style hard enforcement** via hooks on file modifications — block implementations without failing tests.
2. **Beck's augmented-coding system prompt** — one test at a time, structural vs behavioral commit separation, no test deletion.
3. **BMAD TEA's nine-workflow coverage** — risk-based test design, ATDD before implementation, mandatory trace/gate workflows.
4. **TestGen-LLM's assurance filters** — only promote tests that demonstrably increase coverage and don't regress.
5. **Heterogeneous multi-agent adversarial review** — a "red-team critic" using a different model family than the generator, grounded in test execution, with explicit "tit-for-tat" prompting to prevent conformity collapse.

---

## Part 5: Practical guidance for building your framework

### The minimum viable building blocks

Every successful framework has six primitives. Your minimum viable set: **agent definitions** (self-contained markdown with YAML frontmatter declaring persona/commands/dependencies); **slash commands** (the universal invocation surface, e.g. `/plan`, `/test`, `/review`); **personas** (named roles with explicit style/identity/focus, even if you only have 3–4); **context files** (persistent project knowledge on disk — the most important primitive); **task templates** (reusable markdown procedures like `create-doc.md`, `shard-doc.md`); **workflow orchestration** (YAML blueprints sequencing steps and transitions between agents). BMAD's activation rule is worth stealing verbatim: *"DO NOT load any external agent files as the complete configuration is in the YAML block below."* Plus lazy-load dependencies only on command invocation to conserve tokens.

### The emerging directory convention

Mapped to the tools they target, the conventions have stabilized:

| File/directory | Target tool(s) |
|---|---|
| `AGENTS.md` | **Cross-tool standard** — OpenAI Codex, Amp, Jules, Cursor, Factory, Kilo, Windsurf; stewarded by the **Agentic AI Foundation under the Linux Foundation** |
| `CLAUDE.md` | Claude Code (auto-loaded at session start) |
| `.claude/commands/` | Claude Code slash commands |
| `.claude/skills/` | Claude Code skills (v6 BMAD pattern) |
| `.cursor/rules/*.mdc` | Cursor |
| `.cursorrules` | Legacy Cursor |
| `.windsurfrules` / `.windsurf/skills/` | Windsurf |
| `.github/copilot-instructions.md` / `.github/chatmodes/*.chatmode.md` | GitHub Copilot |
| `.gemini/*.toml` | Gemini CLI |
| `.specify/` | GitHub Spec-Kit |
| `.agent-os/` or `agent-os/` | Agent-OS |
| `.bmad-core/` (v4) / `_bmad/` (v6) | BMAD |
| `.kiro/{steering,hooks,specs}/` | Kiro |
| `.vscode/mcp.json` / `.cursor/mcp.json` | MCP server config (shared) |
| `.continue/{agents,rules,checks}/` | Continue.dev |

**Make AGENTS.md your primary target.** The spec (agents.md) is explicit: *"a simple, open format for guiding coding agents. Think of it as a README for agents."* It is "stewarded by the Agentic AI Foundation under the Linux Foundation." Recent arxiv work (Evaluating AGENTS.md, arXiv:2602.11988) reports over **60,000 open-source repositories** already use it. The canonical sections: Overview, Dev environment tips, Testing instructions, Code style guidelines, Contribution guidelines, Security considerations. Rule hierarchy: *"The closest AGENTS.md to the edited file wins; explicit user chat prompts override everything."* Symlinks for backward compat: `mv AGENT.md AGENTS.md && ln -s AGENTS.md AGENT.md`.

### MCP is your tool-portability layer

The Model Context Protocol (Anthropic, November 2024; adopted by OpenAI March 2025 and Google DeepMind April 2025) solves the **N×M integration problem** — each combination of model and tool would otherwise need a custom adapter — by standardizing a client/server model with prompts, resources, and tools as server primitives and roots, sampling, and elicitation as client primitives. Every serious agent tool now supports it: Claude Code, Cursor, Windsurf, Cline, Roo, Goose, Continue, Zed, VS Code Copilot, OpenAI Agents SDK, Factory, Replit, Sourcegraph Amp. A2A (Agent2Agent) and ACP (Agent Client Protocol) are the inter-agent and agent-to-IDE siblings, mostly younger and adopted by Goose, Zed, JetBrains. **Security caveat**: April 2025 researcher analyses flagged real risks — prompt injection, tool-permission chaining for exfiltration, lookalike tool substitution — so your framework should demand human approval for destructive tool classes by default.

### What to borrow versus invent

**Borrow liberally**: BMAD's two-phase split and sharded story files; Spec-Kit's `constitution.md` for non-negotiable principles; Agent-OS's three-layer context ontology (Standards/Product/Specs); Kiro's steering-file `inclusion: always|fileMatch|manual` directives; TDD-Guard's hook-based enforcement; Meta TestGen-LLM's assurance-filter pattern; Kent Beck's augmented-coding system prompt; BMAD TEA's nine-workflow test decomposition; Anthropic's five workflow patterns from "Building Effective Agents"; the AGENTS.md file convention; MCP for tool portability; LangGraph's `interrupt()` checkpointing; Reflexion's grounded-episodic-memory pattern.

**Invent only where**: (a) your test-plan-as-living-artifact workflow has no prior art to copy, (b) your aggressive-review loop needs heterogeneous-model adversarial critique (most existing frameworks use one model), (c) your specific test-plan iteration protocol integrates with your team's CI and change-management workflows. Everything else is scaffolding.

### Anti-patterns to avoid

The seven consistently reported failure modes: **framework bloat** (SuperClaude's 30 overlapping commands, BMAD's 80–100k tokens per SM step); **premature abstraction** (Agent-OS v2 had too many sub-agents; v3's retreat is the lesson); **too many agents** (5–7 agent teams burn tokens on inter-agent communication without proportional quality gains, per the Code in Harmony survey); **agent soup** without clear handoffs; **context rot** from stuffing too much into one window (Anthropic's Sept 2025 post); **prompt-stuffing** in lieu of structured notes; **model lock-in** when you bet everything on proprietary features. Two framework-specific traps: **spec drift** (Spec-Kit's spec/plan/tasks files diverging with no regeneration pipeline) and **role-theater without feedback loops** (agents mimicking real titles but never grounded in test/compiler results).

### Recommended architectural choices for your framework

Given your north star and constraints, here is the synthesis. **Write your framework as a collection of markdown files** with embedded YAML frontmatter, installed into tool-specific locations (`.claude/commands/`, `.cursor/rules/`, `.github/chatmodes/`, plus `AGENTS.md` as the cross-tool primary) by a `npx your-framework install` CLI that detects the active tool. **Anchor everything in a `constitution.md`** declaring TDD, aggressive review, and test-plan-as-source-of-truth as non-negotiable. Adopt a **three-phase workflow**: Phase 1 produces a test plan (not a PRD — invert BMAD's emphasis), Phase 2 iterates that test plan through adversarial review, Phase 3 implements story-by-story with TDD-Guard-style hook enforcement. Use **four agents, not ten**: a Test Planner (drafts from requirements), a Test Critic (red-teams the plan using a different model family than the planner), a Developer (TDD-constrained), and a Reviewer (runs assurance filters à la TestGen-LLM). **Ground every loop in execution** — test results, lint, type-check — never in pure self-critique. **Use MCP for tool access** and ship only a thin MCP server for your framework-specific utilities. **Measure** via Langfuse (self-hosted, open-source) or Braintrust (if you want CI/CD deployment blocking). **Persist memory** in git-tracked markdown files first, a SQLite sidecar for ephemeral state, and avoid vector DBs until you prove you need them. **Keep humans in the loop** at three gates: after the test plan is drafted, after the critic's review, and before any destructive tool call.

## Conclusion

The most defensible 2026 architecture is philosophically closer to **Agent-OS v3's retreat** than BMAD's sprawl: do less, do it well, and let the frontier models handle the increasingly-easy middle. Your advantage is the north star — virtually no framework centers TDD and adversarial review the way you want to. BMAD's TEA module is the closest, but it sits inside a heavyweight system with documented token-bloat and fragility problems. TDD-Guard is the closest in spirit to your enforcement philosophy but it's a single-tool hook, not a framework. **The white space is a framework where the test plan — not the spec, not the task list — is the source of truth, where the reviewer is a grounded, heterogeneous-model adversarial critic, and where the whole thing is markdown-and-MCP portable across Claude Code, Cursor, Windsurf, Cline, and Aider.** That framework does not yet exist. The building blocks for it all do.

Three concrete next steps. First, prototype the test-plan-as-source-of-truth loop by writing three markdown files — `constitution.md`, `test-plan.md`, and `review-protocol.md` — and a single orchestrator agent in Claude Code that iterates between "planner" and "critic" personas using heterogeneous model calls. Measure iteration quality via how many test-plan revisions the critic forces before consensus. Second, fork TDD-Guard's hook pattern into a tool-agnostic version using file-watcher daemons (not Claude Code hooks specifically) so it works in Cursor/Windsurf/Cline. Third, publish an AGENTS.md-compliant reference implementation and a `npx` installer that writes the same logical framework into five IDE-specific locations — this is your distribution moat.

One honest caveat. Everything in this report is synthesized from primary sources gathered April 2026, but the field moves fast enough that any specific version number or star count may be stale within weeks. The *patterns* — context engineering, planning/execution separation, grounded review, spec-driven paradigms, MCP for portability — are durable. Bet on them, not on any single framework.