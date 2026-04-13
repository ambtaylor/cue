# Cue System Manifesto

> **Cue — control plane for Cursor**  
> Portable agents, standards, and **hub-resident project state** (`docs/projects/{project}/`) with mandatory structured reasoning, verification gates, and MCP/toolkit integrations.  
> **Canonical paths:** [`standards/control-plane-paths.md`](standards/control-plane-paths.md)

## System Overview

Cue is designed to be a complete development workflow system that:

1. **Routes Intent** — The Supervisor uses `rule_registry.md` to find the right agent (and loads the **Orchestrator** into the main chat for React/Python/Angular engineering).
2. **Detects Language** — Polyglot router resolves language from flags, inference, or project profile (`docs/projects/{...}/profile.md` where applicable).
3. **Resolves Project Context** — Active-project detection (Supervisor Step 0.7) + **hub paths** for plans/knowledge/rules per `control-plane-paths.md`.
4. **Loads Context** — Language agents, `.cursor/agents` streamlined Task prompts, and standards load per routing.
5. **Orchestrates Phases** — The Orchestrator runs in the main chat and spawns each phase (Spec, Code, Review, QA) as a direct Task subagent. Auto-chains milestones by default.
6. **Maintains Quality** — Review checklists, verification contract, Auto-QA (L1 baseline + L2 resilience).
7. **Self-Evolves** — Mitosis for oversized agents; Feedback Agent captures improvements.
8. **Tracks Work** — Jira lifecycle hooks generate Story + Sub-task payloads when plans change.

## Core Components

### The Supervisor (`.cursorrules`)
The traffic controller that routes user intent to the correct language-specific agent. Detects language via explicit flags (`--python`, `--react`, `--angular`), prompt inference, or project profile defaults.

### The Brain (`docs/_ai_system/`)
Contains all agent protocols, standards, and templates. Now organized by language expertise.

### The UI Framework (`src/_cue_core/`)
Read-only layout system that React features must use.

### User Land (`src/features/`)
Where your actual feature code lives.

## Agent Roster (v2.5 — Polyglot)

### Engineering Agents

| Agent | Role | React (Default) | Python | Angular |
|-------|------|------------------|--------|---------|
| Spec | Architect | `agent-spec.md` | `agent-spec-python.md` | `agent-spec-angular.md` |
| Code | Builder | `agent-coding.md` | `agent-coding-python.md` | `agent-coding-angular.md` |
| Review | Gatekeeper | `agent-review.md` | `agent-review-python.md` | `agent-review-angular.md` |

### Documentation & Operations Agents

| Agent | Role | Shortcut | Semantic Trigger |
|-------|------|----------|------------------|
| `agent-docs-user.md` | Tech Writer | `/docs-user`, `/guide` | "Update User Guide" |
| `agent-docs-dev.md` | System Architect | `/docs-dev`, `/arch` | "Document Architecture" |
| `agent-docs-roadmap.md` | Product Manager | `/roadmap`, `/releases` | "Update Roadmap" |
| `agent-ops-jira.md` | Project Manager | `/jira`, `/ticket` | "Sync Jira" |
| `agent-ops-jira-payloads.md` | Payload Reference | *(loaded by Jira Agent)* | N/A |
| `agent-meta-feedback.md` | Evolver | `/feedback`, `/send feedback` | "Cue Feedback:" |
| `agent-ops-install.md` | Installer | `/install` | "Add Cue into..." |
| `agent-ops-update.md` | Updater | `/update` | "Update Cue" |

Agents can self-divide via the **Mitosis Protocol** when they exceed ~5000 tokens or introduce new domains. New agents are registered in `rule_registry.md`.

> See `rule_registry.md` for the complete capability mapping and routing keywords.

## Language Expert Summaries

### React Expert (Default)
- Portal/Module architecture, Self-Describing UI, Story-First
- Tiered file thresholds: Component 150-200 target, 300 WARN, 500 REJECT, 800 HARD STOP
- Accordion-first, no modals, 5-point Self-Describing UI Scorecard

### Python Expert
- `src` layout (PEP 621), type hints everywhere, `typing.Protocol` contracts
- Exception chaining, Pydantic BaseSettings, pytest parametrize
- Tiered file thresholds: Service 200-350 target, 450 WARN, 600 REJECT, 800 HARD STOP
- No `utils.py` / `helpers.py`, 7-point Python Idiom Scorecard

### Milestone Execution (Complexity 3+)
- Two-tier decomposition: Milestones (200-600 lines, shippable) → Increments (30-100 lines, I/O contracts)
- 8-step increment loop: verify input → write test → implement → verify output → verify integration → size check → log → advance
- Execution State Machine for visual progress tracking and session resumption
- Running Size Ledger tracks cumulative file growth across milestones

## Lifecycle Hooks

Cue agents are connected via automatic lifecycle hooks that trigger cross-agent actions:

| Event | Source Agent | Auto-Triggers |
|-------|-------------|---------------|
| New plan created | Spec Agent (any language) | Jira Story + Sub-tasks generated |
| Code complete | Coding Agent (any language) | Jira status updated to "In Progress" |
| Review approved | Review Agent (any language) | Jira status updated to "Done", Roadmap updated |
| Jira payloads generated | Jira Agent | Roadmap auto-updated |

## Orchestrated Flow

`/orchestrate` (`/o`) auto-chains phases and milestones by default. The Supervisor loads the Orchestrator rules into the **main chat** (not as a subagent), then the Orchestrator spawns each phase as a direct Task subagent. The **`--pause` flag** on `/o` is the only way to stop between phases for user inspection. See `agents/agent-orchestrator.md` §1–4.

## Global Modifiers

| Flag | Effect |
|------|--------|
| `--trace` | Enable debug protocol |
| `--pause` | When used with `/o`: stop after each phase for inspection |
| `--no-standards` | Skip standards loading |
| `--no-jira` | Skip auto Jira payload generation |
| `--python` | Set language context to Python |
| `--react` | Set language context to React (default) |
| `--angular` | Set language context to Angular |

## Adding a New Language

To add support for a new language (e.g., Rust, Java):

1. Create 3 agent files: `agent-spec-[lang].md`, `agent-coding-[lang].md`, `agent-review-[lang].md`
2. Update `.cursorrules` — add flag, detection signals, routing column
3. Register in `rule_registry.md`
4. Update `install-cue.ts` file copy list

See `.cursorrules` Section 5 and `rule_registry.md` "Adding a New Language Expert" for the full protocol.

## Philosophy

> "If you can't see it, it doesn't exist."

Cue enforces Story-First design for UI and Spec-First development for all languages. Every feature has a plan. Every change is reviewed. Every language has its own expert.
