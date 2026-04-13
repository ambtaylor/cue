# 📖 CUE RULE REGISTRY

> **SYSTEM ROLE:** The "Phonebook" of Agent Capabilities.
> **MAINTENANCE:** Agents MUST register new files here immediately after Mitosis (file splitting).
> **VERSION:** 3.0 (Polyglot)

## How This Works

1. **Supervisor reads this file** to find the correct agent for user intent
2. **Language Context** (from Supervisor Step 0.5) determines which language variant to load
3. **Agents update this file** when they split (Mitosis Protocol)
4. **Capabilities are keywords** that help match user requests to agents

---

## Core Engineering Agents (Polyglot)

> **Language Resolution:** The Supervisor detects language context (Step 0.5) and loads the correct variant from the table below.

| Agent | Shortcut | Language | Capability / Topic | File Path | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Supervisor** | *(routes all)* | All | Routing, Intent Detection, Language Detection, --trace Flag | `.cursorrules` | ✅ Active |
| **Orchestrator** | *(auto via Supervisor)* | React/Python/Angular | Lifecycle coordination, subagent spawning, phase chaining, milestone isolation, handoff management | `docs/_ai_system/agents/agent-orchestrator.md` | ✅ Active |
| **Spec** | `/spec` | React (Default) | Architecture, Planning, Diagrams, Visual Analysis, Adoption, **Jira Lifecycle Hook**, Complexity Scoring, Bailout Plan | `docs/_ai_system/agents/agent-spec.md` | ✅ Active |
| **Code** | `/code` | React (Default) | React, TypeScript, Components, Hooks, State Architecture, Task Decomposition, Complexity-Driven Rigor | `docs/_ai_system/agents/agent-coding.md` | ✅ Active |
| **Review** | `/review` | React (Default) | Quality Gate, State Architecture Audit, UX Behavior Scorecard, Observable Verification, Mitosis | `docs/_ai_system/agents/agent-review.md` | ✅ Active |
| **Spec** | `/spec --python` | Python | Python Architecture, Package Design, Protocols, Pydantic, DI, **Jira Lifecycle Hook** | `docs/_ai_system/agents/agent-spec-python.md` | ✅ Active |
| **Code** | `/code --python` | Python | Python Services, Type Hints, pytest, Exception Handling, Async | `docs/_ai_system/agents/agent-coding-python.md` | ✅ Active |
| **Review** | `/review --python` | Python | Python Quality Gate, Type Safety, Pitfall Detection, Test Quality | `docs/_ai_system/agents/agent-review-python.md` | ✅ Active |
| **Spec** | `/spec --angular` | Angular | Angular Architecture, NgModule Design, NgRx Store Shape, DesignSystem Components, **Jira Lifecycle Hook** | `docs/_ai_system/agents/agent-spec-angular.md` | ✅ Active |
| **Code** | `/code --angular` | Angular | Angular Components, NgRx, OnPush, RxJS, DesignSystem, Subscription Hygiene | `docs/_ai_system/agents/agent-coding-angular.md` | ✅ Active |
| **Review** | `/review --angular` | Angular | Angular Quality Gate, OnPush Audit, Subscription Safety, NgRx Patterns | `docs/_ai_system/agents/agent-review-angular.md` | ✅ Active |
| **Security** | `/sec` | All | SAST, SCA, Infra Scan, Security Report, Deploy Gate, CSDL | `docs/_ai_system/agents/agent-security.md` | ✅ Active |
| **Test** | `/test` | Python | Explore APIs, Probe Services, Integration Tests, Codify, Connectivity, Live Testing | `docs/_ai_system/agents/agent-test-python.md` | ✅ Active |
| **Spec** | `/spec --cue` | Cue | System Architecture, Toolkit Design, Agent Protocol Design, Rule Authoring | `docs/_ai_system/agents/agent-spec-cue.md` | ✅ Active |
| **Code** | `/code --cue` | Cue | System Implementation, Toolkit Skills, MCP Tools, Rules, Standards | `docs/_ai_system/agents/agent-coding-cue.md` | ✅ Active |
| **Review** | `/review --cue` | Cue | System Audit, Registry Integrity, Pattern Consistency, Toolkit Completeness | `docs/_ai_system/agents/agent-review-cue.md` | ✅ Active |

### Native Cursor subagents (Orchestrator — Task tool)

> **Purpose:** Audit aid and human lookup. The Orchestrator maps engineering phases to Task `subagent_type`; streamlined prompts live under `.cursor/agents/`. Canonical behavior and contracts remain in `docs/_ai_system/agents/` for `--direct` routing and documentation.

| `subagent_type` | Streamlined prompt | Reference agent (same phase / language) |
| :--- | :--- | :--- |
| `spec-react` | `.cursor/agents/spec-react.md` | `agent-spec.md` |
| `code-react` | `.cursor/agents/code-react.md` | `agent-coding.md` |
| `review-react` | `.cursor/agents/review-react.md` | `agent-review.md` |
| `spec-python` | `.cursor/agents/spec-python.md` | `agent-spec-python.md` |
| `code-python` | `.cursor/agents/code-python.md` | `agent-coding-python.md` |
| `review-python` | `.cursor/agents/review-python.md` | `agent-review-python.md` |
| `spec-angular` | `.cursor/agents/spec-angular.md` | `agent-spec-angular.md` |
| `code-angular` | `.cursor/agents/code-angular.md` | `agent-coding-angular.md` |
| `review-angular` | `.cursor/agents/review-angular.md` | `agent-review-angular.md` |
| `security-auditor` | `.cursor/agents/security-auditor.md` | `agent-security.md` |
| `verifier` | `.cursor/agents/verifier.md` | *(build gate — see `cue-engineering.mdc`)* |

**Not native-mapped here:** `/test` (`agent-test-python.md`), CUE agents (`agent-*-cue.md`), DaC agents (`agent-*-dac.md`, deploy), Excalidraw DaC (`agent-excalidraw-dac.md`) — Orchestrator uses `generalPurpose` + “read reference agent” per `agent-orchestrator.md` §3.

---

## DaC Track (Diagrams-as-Code)

> **Domain agents** for architecture diagram lifecycle. Routed via `/dac` shortcut family or `--dac` flag. Append **`--excalidraw`** or **`--e`** to `/dac spec|code|review` for the **Excalidraw JSON** track (`agent-excalidraw-dac.md`). Not a language variant — DaC is an artifact domain with its own spec/code/review/deploy pipeline (deploy is Structurizr-only).

| Agent | Shortcut | Role | Capability / Topic | File Path | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **DaC Spec** | `/dac spec` | The Cartographer | Architecture discovery, D4 layer assignment, DSL change specification, audience classification | `docs/_ai_system/agents/agent-spec-dac.md` | ✅ Active |
| **DaC Code** | `/dac code` | The Draftsman | Structurizr DSL editing, container/component upsert, view generation, dual-audience maintenance | `docs/_ai_system/agents/agent-coding-dac.md` | ✅ Active |
| **DaC Review** | `/dac review` | The Inspector | DSL validation (structural, architectural, style, audience, legend), spec-to-DSL alignment | `docs/_ai_system/agents/agent-review-dac.md` | ✅ Active |
| **DaC Deploy** | `/dac deploy` | The Publisher | Structurizr instance push, static image rendering, dual-instance deployment | `docs/_ai_system/agents/agent-ops-dac-deploy.md` | ✅ Active |
| **Excalidraw DaC** | `/dac spec --excalidraw` / `/dac code --excalidraw` / `/dac review --excalidraw` (alias `--e`) | Cartographer / Draftsman / Inspector (unified protocol) | Valid `.excalidraw` JSON, layout/style per `excalidraw-dac-style.md`; slim `.cursor/agents/excalidraw-dac.md` | `docs/_ai_system/agents/agent-excalidraw-dac.md` | ✅ Active |

---

## Skills / Toolkits

> **Purpose:** Service integrations and reusable capability sets.
> **Location:** `.cursor/skills/` (Toolkits) and `.cue/registry/skills.yaml` (Registry).
> **Note:** Entries are added here as Toolkits are built.

| Skill | Service | Capabilities | Status |
| :--- | :--- | :--- | :--- |
| `crm-toolkit` | ExternalCRM | Knowledge article CRUD, case query, case notes | ✅ Active |
| `ml-toolkit` | ML platform | Knowledge graph query, ingest, sources, prompts | ✅ Active |
| `content-platform-toolkit` | ContentPlatform | Article CRUD, LiQL search, tags, image upload | ✅ Active |
| `prompt-store-toolkit` | PromptStore | Prompt push, pull, list | ✅ Active |
| `cue-example-app-feedback` | ExampleApp | Feedback comparison, article regeneration, section diff | ✅ Active |
| `cue-example-app-e2e` | ExampleApp | E2E read article, E2E create pipeline + ExternalCRM stage writes | ✅ Active |
| `dac-toolkit` | DaC (Local) | Read/parse workspace.dsl, validate DSL, upsert containers/components, define relationships, remove elements, diff DSL | ✅ Active |
| `dac-discovery-toolkit` | DaC (Local) | Scan repo for services, APIs, inter-service dependencies, external integrations | ✅ Active |
| `structurizr-toolkit` | Structurizr | Push workspace to instance, render DSL to PNG/SVG, health check | ✅ Active |
| `browser-verify` | Local (Playwright) | Browser verification: screenshots, network capture, console errors, DOM assertions, Auto-QA | ✅ Active |

---

## Documentation Agents

| Agent | Shortcut | Capability / Topic | File Path | Status |
| :--- | :--- | :--- | :--- | :--- |
| **User Guide** | `/docs-user` | User Manuals, Screenshots | `docs/_ai_system/agents/agent-docs-user.md` | ✅ Active |
| **Dev Doc** | `/docs-dev` | API Docs, Architecture | `docs/_ai_system/agents/agent-docs-dev.md` | ✅ Active |
| **Roadmap** | `/roadmap` | Changelog, Release Notes, **Lifecycle Hooks** (auto-updates from Jira/Review) | `docs/_ai_system/agents/agent-docs-roadmap.md` | ✅ Active |

---

## Operations Agents

| Agent | Shortcut | Capability / Topic | File Path | Status |
| :--- | :--- | :--- | :--- | :--- |
| **Install** | `/install` | Cue Installation, Project Setup | `docs/_ai_system/agents/agent-ops-install.md` | ✅ Active |
| **Update** | `/update` | Cue Updates, Version Sync | `docs/_ai_system/agents/agent-ops-update.md` | ✅ Active |
| **Jira** | `/jira` | Tickets, Project Management, **Lifecycle Hooks** (auto Story + Sub-tasks on new plans) | `docs/_ai_system/agents/agent-ops-jira.md` | ✅ Active |
| **Feedback** | `/feedback` | System Evolution, Meta-Feedback | `docs/_ai_system/agents/agent-meta-feedback.md` | ✅ Active |
| **Check** | `/check` | System Health Check, Hub/Spoke Validation, MCP Connectivity, Vault Resolution, Registry Consistency | `docs/_ai_system/agents/agent-ops-check.md` | ✅ Active |
| **Cue Author** | `/cue-author` | Agent Authoring, Cursor Rules, Registry Updates, Knowledge Files, Language Variants | `docs/_ai_system/agents/agent-cue-author.md` | ✅ Active |

---

## Specialized Agents (Created via Mitosis)

> When an agent splits, it registers here with: **What the file does** and **what it creates/handles**

| Agent | Shortcut | Handles | Creates/Outputs | File Path | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Jira-Payloads** | *(ref)* | JSON payload templates, field mapping | Epic/Story/Task/Enhancement payloads | `docs/_ai_system/agents/agent-ops-jira-payloads.md` | ✅ Active |

### Registration Examples:
```markdown
| Code-Rust | /code --rust | Rust, Systems, CLI | Rust services, CLI tools | agent-coding-rust.md | ✅ Active |
| Spec-Mobile | /spec-mobile | Mobile App, iOS, Android | Mobile specifications | agent-spec-mobile.md | ✅ Active |
```

---

## Cursor Rules (.mdc — Glob-Activated)

> **Purpose:** Replace monolithic `.cursorrules` with targeted rules that activate based on file type. Visible in Cursor Settings > Rules.
> **Location:** `.cursor/rules/*.mdc` in the hub. Spokes get a subset via install/update.

| Rule File | Activation | Scope | Replaces |
| :--- | :--- | :--- | :--- |
| `cue-supervisor.mdc` | alwaysApply | Thin router, shortcuts, language detection | `.cursorrules` (condensed) |
| `cue-engineering.mdc` | alwaysApply | Scope analysis, decomposition, build gates, context budget | `engineering-workflow.md` §0–6 |
| `cue-react-coding.mdc` | `**/*.tsx,**/*.ts,**/*.jsx` | State management, async data hygiene, imports/dead exports, file thresholds, story-first | `agent-coding.md` §2–8 (summary) |
| `cue-python-coding.mdc` | `**/*.py` | Type hints, FastAPI, Pydantic, pytest | `agent-coding-python.md` §2–5 (summary) |
| `cue-react-performance.mdc` | `**/*.tsx,**/*.ts,**/*.jsx` | Render optimization, memory safety, bundle splitting | `performance-react.md` (summary) |
| `cue-python-performance.mdc` | `**/*.py` | Async I/O, connection pooling, memory, query efficiency, response time targets | `performance-python.md` (summary) |
| `cue-angular-coding.mdc` | `**/*.ts,**/*.html,**/*.component.ts,**/*.service.ts,**/*.module.ts` | NgRx state management, OnPush, subscription hygiene, DesignSystem | `agent-coding-angular.md` §2–8 (summary) |
| `cue-angular-performance.mdc` | `**/*.ts,**/*.html,**/*.component.ts` | OnPush change detection, trackBy, pure pipes, lazy routes, RxJS discipline | `engineering-workflow.md` §7–8 (Angular) |
| `cue-author.mdc` | `docs/_ai_system/**/*.md,.cursor/rules/*.mdc` | Pattern consistency, token budget, registry updates | `agent-cue-author.md` (summary) |
| `cue-design-principles.mdc` | `**/*.tsx,**/*.css` | Portal architecture, no modals, design system | `design-principles.md` (summary) |
| `cue-ux-behavior.mdc` | `**/*.tsx` | Self-describing UI, empty states, progressive disclosure | `ux-behavior.md` (summary) |
| `cue-module-architecture.mdc` | `**/*.tsx` | Component registry, portal focus-to-top layout, persistence | `module-architecture.md` (summary) |
| `cue-no-standalone-scripts.mdc` | `scripts/test_*.py, scripts/**/test_*.py` | Deprecation guard: blocks standalone test scripts, enforces toolkit-first | New (cleanup) |
| `cue-vault-intake.mdc` | alwaysApply | Credential intake protocol: detects credentials in conversation, routes to vault storage | `vault-standard.md` §8 |

> **Key benefit:** When editing a `.py` file, only `cue-supervisor.mdc` + `cue-engineering.mdc` + `cue-python-coding.mdc` + `cue-python-performance.mdc` load. React performance, design, UX, and module rules are never injected. This replaces the manual "MUST LOAD / SKIP" logic in the old `.cursorrules` Section 1.

---

## Standards & Protocols

| Standard | Purpose | Applies To | File Path | Status |
| :--- | :--- | :--- | :--- | :--- |
| **Agent Shared Lifecycle** | Handoff protocol, MCP reasoning, traceability, Cursor Plan context, Jira hook, adoption, knowledge loading, plan auto-completion, issue register, mitosis | All Languages | `docs/_ai_system/standards/agent-shared-lifecycle.md` | ✅ Active |
| **Project Profile** | Tech stack, constraints, language config | All Languages | `docs/_ai_system/standards/project-profile.md` | ✅ Active |
| **Control Plane Paths** | `⟨CueActivePlans⟩`, `docs/projects/{project}/`, hub vs spoke resolution | All Languages | `docs/_ai_system/standards/control-plane-paths.md` | ✅ Active |
| **Design Principles** | UX/UI rules, accordion-first | React / Frontend | `docs/_ai_system/standards/design-principles.md` | ✅ Active |
| **Module Architecture** | Portal pattern, dynamic layout | React / Frontend | `docs/_ai_system/standards/module-architecture.md` | ✅ Active |
| **Self-Describing UI** | Empty states, help panels (detailed reference) | React / Frontend | `docs/_ai_system/standards/self-describing-ui.md` | ✅ Active |
| **UX Behavior** | Progressive disclosure, self-describing UI, tooltips, empty states (second-pass standard) | React / Frontend | `docs/_ai_system/standards/ux-behavior.md` | ✅ Active |
| **Engineering Workflow** | Scope Analysis, Test-First Sequential Execution, Spec-Test Alignment, Skill-First Development, Toolkit-First Testing | All Languages | `docs/_ai_system/standards/engineering-workflow.md` | ✅ Active |
| **Dependency Architecture** | Dependency mapping, boundary enforcement (dependency-cruiser, import-linter), static maps, depmap toolkit | All Languages | `docs/_ai_system/standards/dependency-architecture.md` | ✅ Active |
| **React Performance** | Render optimization, memory leak prevention, context architecture, bundle splitting, config extraction | React / Frontend | `docs/_ai_system/standards/performance-react.md` | ✅ Active |
| **Python Performance** | Async I/O discipline, connection pooling, memory management, query efficiency, response time targets | Python / Backend | `docs/_ai_system/standards/performance-python.md` | ✅ Active |
| **Service Toolkit** | Toolkit pattern, MCP tool requirements, environment awareness, discovery contract, toolkit-first rule | All Languages | `docs/_ai_system/standards/service-toolkit.md` | ✅ Active |
| **Debug Protocol** | --trace flag, waterfall logging | All Languages | `docs/_ai_system/standards/debug-protocol.md` | ✅ Active |
| **Vault Standard** | Shared credentials, model aliases, service registry | All Languages | `docs/_ai_system/standards/vault-standard.md` | ✅ Active |
| **Knowledge Base (Hub)** | Hub-shared API Maps and templates | All Languages | `docs/_ai_system/knowledge/README.md` | ✅ Active |
| **Knowledge Base (Projects)** | Project-specific API maps, icons, domain references | Per-Project | `docs/projects/{name}/knowledge/` | ✅ Active |
| **Tool-Skill Promotion** | Graduation criteria for promoting test scripts to toolkit skills | All Languages | `docs/_ai_system/standards/tool-skill-promotion.md` | ✅ Active |
| **DaC Architecture** | C4 model, master artifact, lifecycle rules for Diagrams-as-Code | DaC Track | `docs/_ai_system/standards/dac-architecture.md` | ✅ Active |
| **DaC Style Guide** | Visual rules, naming, colors, shapes, formatting for Structurizr DSL | DaC Track | `docs/_ai_system/standards/dac-style-guide.md` | ✅ Active |
| **Excalidraw DaC Style** | Palette, layout, frames, edges, labeling for `.excalidraw` JSON under Cue | Excalidraw DaC Track | `docs/_ai_system/standards/excalidraw-dac-style.md` | ✅ Active |

---

## MCP Dependencies

> MCP servers that Cue requires for full functionality. Auto-configured in `~/.cursor/mcp.json` by `/install` and `/update`.

| MCP Server | Package | Tool Provided | Required By | Auto-configured |
| :--- | :--- | :--- | :--- | :--- |
| **sequential-thinking** | `@modelcontextprotocol/server-sequential-thinking` | `sequentialthinking` | **All agents — every activation** (Spec, Code, Review, Security). No complexity threshold. | ✅ Yes |

> **Registry File:** `~/.cue/registry/mcps.yaml` contains the full MCP server catalog including optional servers (e.g., Jira MCP).

---

## Installation Templates

> Templates used during `/install` to create project-specific folders.

| Template | Creates | Location in Target Project |
| :--- | :--- | :--- |
| `agents-special-README.md` | README for project-specific agents | `docs/_ai_system/agents/special/README.md` |
| `references-legacy-README.md` | README for legacy screenshots | `docs/references/legacy/README.md` |
| `references-design-README.md` | README for design mockups | `docs/references/design/README.md` |
| `traces-README.md` | README for debug traces | `.cue/traces/README.md` |

---

## Capability Keywords

> **PRIORITY:** Match shortcuts FIRST, then language flags, then inference keywords.

### Global Modifiers
| Flag | Effect | Loads |
|------|--------|-------|
| `--trace` | Enable waterfall logging | `debug-protocol.md` |
| `--no-jira` | Skip auto Jira generation on new plans | Spec Agent skip flag |
| `--direct` | Bypass Orchestrator for engineering requests | Language agent loaded directly |
| `--python` | Set language context to Python | Python-specific agents |
| `--react` | Set language context to React (default) | React-specific agents |
| `--angular` | Set language context to Angular | Angular-specific agents |
| `--dac` | Route to DaC Track (Structurizr DSL default) | `agent-spec-dac.md` / `agent-coding-dac.md` / `agent-review-dac.md` / deploy |
| `--excalidraw` | With `/dac spec|code|review`, use Excalidraw JSON protocol | `docs/_ai_system/agents/agent-excalidraw-dac.md` (via `.cursor/agents/excalidraw-dac.md`) |
| `--e` | Alias for `--excalidraw` | Same as `--excalidraw` |

### Engineering Track (React — Default)
| Shortcut | Inference Keywords | Agent |
|----------|-------------------|-------|
| `/spec` | `implement`, `create`, `build`, `feature`, `plan`, `adopt`, `migrate`, `refactor`, `improve`, `enhance`, `complexity`, `bailout`, `rollback` | Spec Agent (React) |
| `/code` | `code`, `component`, `hook`, `tsx`, `typescript`, `task decomposition`, `refactor`, `improve` | Coding Agent (React) |
| `/review` | `review`, `check`, `audit`, `approve`, `observable verification`, `black box` | Review Agent (React) |

### Engineering Track (Python)
| Shortcut | Inference Keywords | Agent |
|----------|-------------------|-------|
| `/spec --python` | `python service`, `FastAPI`, `Django`, `Flask`, `python api`, `python backend`, `refactor`, `improve`, `enhance` | Spec Agent (Python) |
| `/code --python` | `python code`, `python implement`, `pytest`, `pydantic`, `python package`, `refactor`, `improve` | Coding Agent (Python) |
| `/review --python` | `python review`, `python audit`, `python check` | Review Agent (Python) |

### Engineering Track (Angular)
| Shortcut | Inference Keywords | Agent |
|----------|-------------------|-------|
| `/spec --angular` | `angular service`, `NgModule`, `angular component`, `angular feature`, `design system`, `refactor`, `improve`, `enhance` | Spec Agent (Angular) |
| `/code --angular` | `angular code`, `angular implement`, `NgRx`, `angular component`, `.component.ts`, `design system`, `refactor`, `improve` | Coding Agent (Angular) |
| `/review --angular` | `angular review`, `angular audit`, `angular check` | Review Agent (Angular) |

### Engineering Track (Cue)
| Shortcut | Inference Keywords | Agent |
|----------|-------------------|-------|
| `/spec --cue` | `cue system`, `toolkit design`, `agent protocol`, `cursor rule`, `registry update`, `skill architecture` | Spec Agent (Cue) |
| `/code --cue` | `cue code`, `toolkit implement`, `mcp tool`, `skill`, `standard`, `new agent`, `new rule` | Coding Agent (Cue) |
| `/review --cue` | `cue review`, `cue audit`, `registry check`, `toolkit verify` | Review Agent (Cue) |

### DaC Track (Diagrams-as-Code)
| Shortcut | Inference Keywords | Agent |
|----------|-------------------|-------|
| `/dac spec` | `architecture diagram`, `workspace.dsl`, `structurizr`, `c4 model`, `dac spec`, `diagram spec`, `discover architecture` | DaC Spec (Cartographer) |
| `/dac code` | `dac code`, `update dsl`, `edit workspace.dsl`, `add container`, `add component`, `dsl edit` | DaC Code (Draftsman) |
| `/dac review` | `dac review`, `review diagram`, `validate dsl`, `check architecture`, `dsl audit` | DaC Review (Inspector) |
| `/dac deploy` | `dac deploy`, `publish diagram`, `push structurizr`, `render diagram` | DaC Deploy (Publisher) |
| `/dac spec --excalidraw` | `excalidraw`, `.excalidraw`, `whiteboard json`, `excalidraw diagram spec`, `cue excalidraw dac` | Excalidraw DaC (Spec — `agent-excalidraw-dac.md`) |
| `/dac code --excalidraw` | `edit excalidraw`, `update .excalidraw`, `excalidraw json` | Excalidraw DaC (Code — `agent-excalidraw-dac.md`) |
| `/dac review --excalidraw` | `review excalidraw`, `validate excalidraw json`, `excalidraw audit` | Excalidraw DaC (Review — `agent-excalidraw-dac.md`) |

### Security Track
| Shortcut | Inference Keywords | Agent |
|----------|-------------------|-------|
| `/sec` | `security`, `audit`, `vulnerability`, `scan`, `SAST`, `SCA`, `CVE`, `bandit`, `safety`, `security scan`, `check security` | Security Agent |

### Testing Track
| Shortcut | Inference Keywords | Agent |
|----------|-------------------|-------|
| `/test` | `test api`, `probe`, `connectivity`, `integration test`, `explore api`, `codify`, `live test`, `feedback`, `article quality`, `knowledge article compare` | Test Agent (Python) |

### Documentation Track
| Shortcut | Inference Keywords | Agent |
|----------|-------------------|-------|
| `/docs-user` | `user guide`, `manual`, `tutorial`, `help` | User Guide Agent |
| `/docs-dev` | `api`, `architecture`, `technical docs`, `developer` | Dev Doc Agent |
| `/roadmap` | `changelog`, `roadmap`, `release`, `version` | Roadmap Agent |

### Operations Track
| Shortcut | Inference Keywords | Agent |
|----------|-------------------|-------|
| `/install` | `install cue`, `add cue`, `setup cue` | Install Agent |
| `/update` | `update cue`, `sync cue`, `upgrade cue` | Update Agent |
| `/jira` | `jira`, `ticket`, `story`, `sprint` | Jira Agent |
| `/feedback` | `feedback`, `suggestion`, `improve cue`, `system feedback` | Feedback Agent |
| `/check` | `system check`, `health check`, `validate cue`, `check system`, `cue health` | Check Agent |
| `/cue-author` | `create agent`, `add language`, `write rule`, `update registry`, `knowledge file`, `language variant`, `cursor rule`, `new agent` | Cue Author Agent |

---

## Adding a New Language Expert

> **Polyglot Expansion Protocol:** Follow these steps to add support for a new language (e.g., Rust, Java, C#).

### 1. Create Agent Files
For language `[LANG]`, create these three files in `docs/_ai_system/agents/`:
- `agent-spec-[lang].md` — Architecture & planning rules for that language
- `agent-coding-[lang].md` — Coding idioms, patterns, and testing rules
- `agent-review-[lang].md` — Quality gate and common pitfalls

### 2. Register in This File
Add entries to the **Core Engineering Agents** table with the language column filled.
Add inference keywords to the **Engineering Track ([LANG])** section.

### 3. Update the Supervisor
In `.cursorrules`:
- Add `--[lang]` to Global Modifiers
- Add detection signals to Step 0.5
- Add column to Engineering Track routing table

### 4. Update the Install Script
Add new agent files to `FILES_TO_COPY` in `scripts/install-cue.ts`.

---

## Mitosis Registration Protocol

> **AGENT RESPONSIBILITY:** Each agent handles its own Mitosis. The Supervisor does NOT manage file splitting.

When an agent splits into a new file:

1. **Create** the new agent file with appropriate rules
2. **Add entry** to the appropriate table above with:
   - **Agent Name:** e.g., `Code-Go-gRPC`
   - **Shortcut:** e.g., `/code --python` (with topic qualifier)
   - **Language:** The language context
   - **Handles:** What this file is responsible for
   - **File Path:** Full path to the new file
   - **Status:** Set to `✅ Active`
3. **Update** Capability Keywords table if new keywords apply
4. **Announce:** "Performed Mitosis. Registered `[file]` in rule_registry.md"

### Registration Template:
```markdown
| **[Agent]-[Specialty]** | /[shortcut] | [Language] | [What it handles] | `agent-[name]-[specialty].md` | ✅ Active |
```
