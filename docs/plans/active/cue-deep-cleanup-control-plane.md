---
name: Cue Deep Cleanup Control Plane
overview: "Four-phase plan: immediate cleanup (Go removal, plan archival, supervisor deep audit, comprehensive orphan sweep), scope restructuring (shared lifecycle, performance standards, routing fixes), central control plane with content classification (project detection, migration with full directory audit), then subagent Orchestrator layer for engineering flow only (React/Python/Angular). All work on a fresh cue-subagents branch from master."
todos:
  - id: branch-setup
    content: Create cue-subagents branch from master HEAD in the cue repo
    status: done
  - id: archive-plans
    content: Move 12 completed plans from docs/plans/active/ to docs/plans/archive/
    status: done
  - id: remove-go-agents
    content: Delete 3 Go agent files (agent-spec-go.md, agent-coding-go.md, agent-review-go.md)
    status: done
  - id: remove-go-routing
    content: Remove Go from .cursorrules, cue-supervisor.mdc, rule_registry.md, version.json, agent-cue-author.md
    status: done
  - id: supervisor-audit
    content: "Supervisor deep audit: trim .cursorrules from ~501 to ~280 lines, extract agent-level content, fix bugs in both supervisor files"
    status: done
  - id: orphan-sweep-batch1
    content: Sweep .cursor/rules/ (12 files) -- verify globs, references, add cue-vault-intake.mdc to registry
    status: done
  - id: orphan-sweep-batch2
    content: Sweep docs/_ai_system/agents/ (28 files) -- verify all agent references to standards/knowledge
    status: done
  - id: orphan-sweep-batch3
    content: Sweep docs/_ai_system/standards/ (11 files) -- verify references, add tool-skill-promotion.md to registry, delete ui-state-regression-checklist.md from hub
    status: done
  - id: orphan-sweep-batch4
    content: Sweep docs/_ai_system/knowledge/ (9 files) -- classify as hub-shared/project-specific/template, flag all 6 project-specific files for Phase 2
    status: done
  - id: orphan-sweep-batch5
    content: "Sweep docs/architecture/, docs/decisions/, docs/features/, docs/feedback/ -- check for project-specific content (known: dac design references/example-ml-app/)"
    status: done
  - id: orphan-sweep-batch6
    content: Cross-reference audit of rule_registry.md -- verify every file path points to a real file
    status: done
  - id: m1-shared-lifecycle
    content: "Phase 1 M1: Create agent-shared-lifecycle.md (including content extracted from .cursorrules) and update 9 agents to reference it"
    status: done
  - id: m2-react-perf
    content: "Phase 1 M2: Extract React performance standard from engineering-workflow.md"
    status: done
  - id: m3-python-perf
    content: "Phase 1 M3: Create Python performance standard (two-tier)"
    status: done
  - id: m5-routing-fixes
    content: "Phase 1 M5: Verify Architecture category routing fix from 0.4, simplify supervisor loading"
    status: done
  - id: m6-scope-correct
    content: "Phase 1 M6: Add Applies To headers to existing standards"
    status: done
  - id: m7-registry-update
    content: "Phase 1 M7: Update rule_registry.md with all new files"
    status: done
  - id: p2-content-classify
    content: "Phase 2 Step 0: Content Classification Audit -- walk every docs/ directory and classify each file as hub-shared, project-specific, or template"
    status: done
  - id: p2-dir-structure
    content: "Phase 2.3: Create docs/projects/ directory structure (5 projects, knowledge/rules/plans/architecture subdirs)"
    status: done
  - id: p2-file-migration
    content: "Phase 2.4: Migrate 6 project-specific knowledge files + example-ml-app dac design references to docs/projects/"
    status: done
  - id: p2-ref-updates
    content: "Phase 2.4b: Update references in design-principles.md, knowledge/README.md, project-profile.md, agent-shared-lifecycle.md, .cursorrules, cue-supervisor.mdc, rule_registry.md"
    status: done
  - id: p2-project-detect
    content: "Phase 2.1: Add Project Detection (Step 0.7) to supervisor"
    status: done
  - id: p2-branch-aware
    content: "Phase 2.2: Add Branch Awareness (Step 0.8) to supervisor"
    status: done
  - id: p2-install-rewrite
    content: "Phase 2.5: Rewrite /install for central-only pattern"
    status: done
  - id: p2-decision-block
    content: "Phase 2.6: Update Supervisor Decision Block format with project field"
    status: done
  - id: p2-spoke-cleanup
    content: "Phase 2.7: Clean spokes to minimal identity cards"
    status: done
  - id: p3-orchestrator-design
    content: "Phase 3.0: Create agent-orchestrator.md -- dormant lifecycle manager for engineering flow (React/Python/Angular spec/code/review + test + sec)"
    status: done
  - id: p3-supervisor-update
    content: "Phase 3.1: Update Supervisor routing to delegate engineering flow to Orchestrator; add --direct escape hatch"
    status: done
  - id: p3-subagent-contract
    content: "Phase 3.2: Define subagent interface contract (input/output/error spec) in agent-shared-lifecycle.md §12"
    status: done
  - id: p3-register-orchestrator
    content: "Phase 3.3: Register Orchestrator in rule_registry.md and version.json (v3.2)"
    status: done
  - id: p3-test-react-flow
    content: "Phase 3.4: End-to-end test with React (spec->code->review), then extend to Python and Angular"
    status: pending
isProject: false
---

# Cue Deep Cleanup, Scope Restructuring, Central Control Plane, and Orchestrator

## Ordering Rationale

1. **Cleanup first** (Phase 0) -- Remove dead weight, archive stale plans, audit supervisor, fix orphaned references. Reduces noise for everything after.
2. **Scope Restructuring second** (Phase 1, adapted from Plan 1) -- Clean internal quality of standards/agents before centralizing them.
3. **Central Control Plane third** (Phase 2, from Plan 2) -- Move clean, deduplicated content into hub with full content classification. No point centralizing messy files.
4. **Orchestrator and Subagents fourth** (Phase 3) -- Build the lifecycle orchestration layer on the optimized, centralized Cue.

**Plan 1 adaptations:** M4 (Go Performance) eliminated. M1 scope reduced (6+3 agents). M5 simplified (no Go routing). M7 simplified (no Go performance to register).

**Spec skip rationale:** This plan serves as the spec. The engineering workflow requires a plan to exist before `/code` -- this plan satisfies that. Formal `/spec` would duplicate this content. Copy this plan to `docs/plans/active/cue-deep-cleanup-control-plane.md` on the new branch, then invoke `/code` against it. Run `/review` after Phase 0 and Phase 1.

---

## Branch Strategy

- **Create fresh `cue-subagents` branch from current master** -- The existing `subagents` branch is 3 commits behind master, contains stale `scripts/aid_guides/ade_guides_*` files, and has massive incompatible deletions. Starting fresh.
- Master stays untouched until validated.

---

## Phase 0: Immediate Cleanup

### 0.1 Branch Setup

Create `cue-subagents` branch from master HEAD.

### 0.2 Archive Completed Plans

Move 12 completed plans from `docs/plans/active/` to `docs/plans/archive/`:
- `cue-example-app-e2e-skill.md`, `cue-service-toolkit-phase-1.md`, `cue-service-toolkit-phase-2.md`, `cue-system-health-check.md`, `dac-example-ml-app-v2-layer-diagram.md`, `dac-library-remediation.md`, `incremental-size-enforcement.md`, `mcp-server-consolidation.md`, `milestone-execution-loop.md`, `test-agent.md`, `toolkit-consolidation-final-cleanup.md`, `dac-full-integration-spec.md`

Remaining active: ~5 plans.

### 0.3 Remove Go Language Support

**Delete 3 files:** `agent-spec-go.md`, `agent-coding-go.md`, `agent-review-go.md`

**Edit files:** [`.cursorrules`](.cursorrules) (remove Go column, `--go` flag, Go detection signal, Go examples, fallback shortcuts), [`cue-supervisor.mdc`](.cursor/rules/cue-supervisor.mdc) (remove Go row, Go column, `--go` modifier), [`rule_registry.md`](docs/_ai_system/rule_registry.md) (remove 3 Go agent rows, Go capability keywords, `--go` modifier), [`.cue/version.json`](.cue/version.json) (remove `"go-expert"` feature), [`agent-cue-author.md`](docs/_ai_system/agents/agent-cue-author.md) (remove Go references)

### 0.4 Supervisor Deep Audit

**Goal:** Trim [`.cursorrules`](.cursorrules) from ~501 to ~280 lines. Move agent-level content to `agent-shared-lifecycle.md` (feeds Phase 1 M1).

**Delete from `.cursorrules`:**
- Section 6 (lines 406-429) -- 100% duplicate of HARD STOP checklist
- Section 5 (lines 383-403) -- Maintenance docs, not routing. Move "How to add a language" to `rule_registry.md`

**Extract from `.cursorrules` to `agent-shared-lifecycle.md`:**
- Section 8 (lines 469-500): "Why no threshold" rationale, "How to invoke" params, "Continued use" guidance, anti-pattern detail. Keep only: "Every agent MUST begin with a sequentialthinking call. If unavailable, fall back to inline reasoning."
- Section 3 (lines 298-334): Full handoff format template, Cursor Plan integration details. Keep only: "Each phase runs in its own chat. See agent-shared-lifecycle.md for handoff format."
- Section 7 (lines 450-455): "Every agent MUST..." traceability responsibilities. Keep only: the Supervisor Decision block requirement.
- Lines 185-189: Legacy/Adoption Protocol detail (Spec Agent behavior, not routing)
- Lines 269-287: Full Lifecycle explanation (user documentation)
- Line 239: DaC lifecycle hook note (Code Agent behavior)

**Fix bugs in both files:**
- Architecture category (`.cursorrules` line 97, `.mdc` line 91): Make language-aware -- skip UI standards for Python Architecture requests
- Path bug: `cue/.cue/registry/skills.yaml` -> `.cue/registry/skills.yaml`
- `.mdc` routing table column alignment: Cue column bleeding into Constraint column (lines 63-65)
- Remove Go from both files (overlap with 0.3)

### 0.5 Deep Orphan Sweep (Iterative, 2-3 files per batch)

**Registry gaps (files exist but not registered):**
- `cue-vault-intake.mdc` -- add to `rule_registry.md` Cursor Rules table
- `tool-skill-promotion.md` -- add to `rule_registry.md` Standards table

**Hub files that are project-specific (flag for Phase 2 migration):**

- `docs/_ai_system/standards/ui-state-regression-checklist.md` -- example-frontend -> `docs/projects/example-frontend/rules/`
- `docs/_ai_system/knowledge/design-system-nav-icons.md` -- example-frontend -> `docs/projects/example-frontend/knowledge/`
- `docs/_ai_system/knowledge/api-map-crm-proxy.md` -- example-backend -> `docs/projects/example-backend/knowledge/`
- `docs/_ai_system/knowledge/aid-guides-config.md` -- example-ml-app -> `docs/projects/example-ml-app/knowledge/`
- `docs/_ai_system/knowledge/api-map-aid-ingest.md` -- example-ml-app -> `docs/projects/example-ml-app/knowledge/`
- `docs/_ai_system/knowledge/api-map-aid-retrieval.md` -- example-ml-app -> `docs/projects/example-ml-app/knowledge/`
- `docs/architecture/dac design references/example-ml-app/` -- example-ml-app -> `docs/projects/example-ml-app/architecture/dac-design-references/`

**Hub files that correctly stay shared:**
- `api-map-litellm.md` (multi-project), `api-map-sample-*.md` (templates), `specs/*.json` (templates)

**Historical artifacts (leave as-is):**
- `.jira/processed/create-story-ade-*` files -- legacy naming, harmless
- `_ideation/` -- brainstorming PDFs/docs with "ADE" naming, historical

**Sweep batches:**
- Batch 1: `.cursor/rules/` (12 files) -- verify globs, references, existence
- Batch 2: `docs/_ai_system/agents/` (28 files after Go removal) -- verify all referenced standards/knowledge exist
- Batch 3: `docs/_ai_system/standards/` (11 files) -- verify each is referenced by agent or rule; delete `ui-state-regression-checklist.md` from hub
- Batch 4: `docs/_ai_system/knowledge/` (9 files) -- classify each as hub-shared, project-specific, or template; flag all 6 project-specific files for Phase 2
- Batch 5: `docs/architecture/`, `docs/decisions/`, `docs/features/`, `docs/feedback/` -- check for project-specific content in non-standard locations (known: `dac design references/example-ml-app/`)
- Batch 6: Cross-reference audit of `rule_registry.md` -- verify every file path points to a real file

---

## Phase 1: Scope Restructuring (Adapted Plan 1)

### M1: Extract Shared Agent Lifecycle Standard

Create [`docs/_ai_system/standards/agent-shared-lifecycle.md`](docs/_ai_system/standards/agent-shared-lifecycle.md) containing:
- Cursor Plan Context (Step 2a)
- Jira Lifecycle Hook (Section 7A)
- Adoption Protocol
- Mitosis Protocol
- Knowledge Loading Protocol
- Plan Auto-Completion
- Handoff Protocol (format template extracted from `.cursorrules` Section 3)
- Cue Decision Trace
- MCP Tool Usage Guide (detail extracted from `.cursorrules` Section 8)
- Agent Traceability Responsibilities (extracted from `.cursorrules` Section 7)

Update 9 agents (React/Python/Angular x spec/code/review + Cue spec/code/review) to reference it.

### M2: Extract React Performance Standard (Two-Tier)

- Create [`docs/_ai_system/standards/performance-react.md`](docs/_ai_system/standards/performance-react.md) from `engineering-workflow.md` sections 7-8
- Update `cue-react-performance.mdc` reference
- Clean `engineering-workflow.md` (remove sections 7-8, ~313 lines)

### M3: Create Python Performance Standard (Two-Tier)

- Create [`docs/_ai_system/standards/performance-python.md`](docs/_ai_system/standards/performance-python.md)
- Create [`.cursor/rules/cue-python-performance.mdc`](.cursor/rules/cue-python-performance.mdc) (glob `**/*.py`)

### M5: Fix Routing and Loading

- Fix Architecture category to be language-aware (already done in 0.4 -- verify)
- Simplify supervisor performance loading (globs handle auto-loading)

### M6: Scope-Correct Existing Standards

- Add `Applies To` headers to `design-principles.md`, `module-architecture.md`, `self-describing-ui.md`, `ux-behavior.md`

### M7: Update Registry

- Register all new files in `rule_registry.md`
- Update Angular slot documentation

**Dependency order:** M1 -> M2/M3 (parallel) -> M5 -> M6 -> M7

---

## Phase 2: Central Control Plane (Plan 2)

### 2.0 Content Classification Audit (Pre-Migration Gate)

Before any migration, walk EVERY directory under `cue/docs/` and classify each file:

- **Hub-shared** -- Stays in current location. Examples: Agents, standards, templates, `workspace.dsl`, `api-map-litellm.md`
- **Project-specific** -- Moves to `docs/projects/{name}/`. Examples: `design-system-nav-icons.md`, `api-map-crm-proxy.md`, `dac design references/example-ml-app/`
- **Template/sample** -- Stays as template. Examples: `api-map-sample-*.md`, `specs/*.json`
- **Historical/archive** -- Leave as-is. Examples: `.jira/processed/`, `_ideation/`

This produces a migration manifest that Phase 2 steps 3-4 execute against.

### 2.1 Project Detection (Step 0.7 in `.cursorrules`)

Supervisor identifies active project from workspace context.

### 2.2 Branch Awareness (Step 0.8 in `.cursorrules`)

Supervisor detects git branch to load branch-specific rules/plans.

### 2.3 Create `cue/docs/projects/` Directory Structure

```
docs/projects/
  example-frontend/
    rules/          # ui-state-regression-checklist.md
    knowledge/      # design-system-nav-icons.md
    plans/          # (migrated from spoke)
  example-backend/
    knowledge/      # api-map-crm-proxy.md
    plans/
  example-ml-app/
    knowledge/      # aid-guides-config.md, api-map-aid-ingest.md, api-map-aid-retrieval.md
    architecture/   # dac-design-references/ (from docs/architecture/dac design references/example-ml-app/)
    plans/
  example-authoring-app/
    plans/
  example-angular-app/
    knowledge/      # api-map-design-system.md (currently in spoke)
    plans/
```

### 2.4 Per-Project Migration

For each project: copy project-specific content from both the hub (flagged in 0.5) and the spoke repos into `docs/projects/{name}/`. Delete hub originals. Update all references in agents/standards.

### 2.5 Rewrite `/install` for Central-Only Pattern

### 2.6 Update Supervisor Decision Block Format

### 2.7 Clean Spokes to Minimal Identity Cards

---

## Phase 3: Orchestrator and Subagent Layer

### Architecture

```
User Request
    |
    v
Supervisor (Thin Router)
    |
    +--> [Non-engineering] --> Direct Agent (docs, ops, jira, dac, cue-author)
    |
    +--> [Engineering flow] --> Orchestrator Agent
                                    |
                                    +--> Spawn: Spec Subagent (React/Python/Angular)
                                    +--> Spawn: Code Subagent (React/Python/Angular)
                                    +--> Spawn: Review Subagent (React/Python/Angular)
                                    +--> Spawn: Test Subagent
                                    +--> Spawn: Security Subagent
```

**Supervisor vs. Orchestrator -- separation of concerns:**
- **Supervisor** = Intent detection and agent selection. Stateless thin router. Runs on every request.
- **Orchestrator** = Lifecycle management and subagent coordination. Stateful within a session. Only invoked for engineering flow. Owns the spec->code->review chain, handoff management, and context isolation between phases.

### Scoping Decisions

**In scope for Orchestrator/subagents:**
- `/spec` -- React, Python, Angular
- `/code` -- React, Python, Angular
- `/review` -- React, Python, Angular
- `/test` -- Language-agnostic
- `/sec` -- Language-agnostic

**Out of scope (remain as direct single-shot agents):**
- `/docs-user`, `/docs-dev`, `/roadmap` -- Simple documentation, no multi-step orchestration
- `/jira`, `/feedback`, `/tune` -- Ops tools, not coding flow
- `/install`, `/update`, `/check` -- System maintenance
- `/cue-author` -- Meta/system authoring
- `/dac spec/code/review/deploy` -- Separate DaC track; can be added later if needed
- CUE language context -- Internal system authoring, rarely invoked

This means: 3 languages x 3 phases = 9 engineering subagent combinations + test + sec = 11 total subagent types.

### 3.0 Orchestrator Agent Design

Create [`docs/_ai_system/agents/agent-orchestrator.md`](docs/_ai_system/agents/agent-orchestrator.md):
- **Dormant by default** -- Not loaded unless Supervisor explicitly routes to it
- **Activation trigger** -- Supervisor detects engineering flow request (spec/code/review for React/Python/Angular, or test/sec) and routes to Orchestrator instead of directly to the language agent
- **Responsibilities:**
  - Load the correct language-specific subagent via Cursor's Task tool
  - Manage the lifecycle chain: determine whether spec, code, review, or all three are needed
  - Handle context handoffs between subagent phases (carry plan paths, branch names, language context)
  - Enforce milestone isolation rules from `engineering-workflow.md`
  - Aggregate results and present handoff summaries to the user
  - Decide when to auto-chain (e.g., spec->code) vs. when to pause for user input (PAUSE handoff mode)
- **Does NOT own:** Intent detection (Supervisor's job), agent behavioral rules (each subagent owns its own), build verification (subagent responsibility)

### 3.1 Supervisor Routing Update

Update [`.cursorrules`](.cursorrules) and [`cue-supervisor.mdc`](.cursor/rules/cue-supervisor.mdc):
- Add Orchestrator as the routing target for engineering flow requests
- Keep direct routing for non-engineering agents (no change for docs/ops/dac)
- Add `--direct` flag to bypass Orchestrator and route directly to a language agent (escape hatch for simple tasks)

### 3.2 Subagent Interface Contract

Define the interface that all subagents must implement:
- Input: plan path, language context, milestone scope, prior phase results
- Output: completion status, files changed, test results, handoff payload
- Error: structured failure reporting back to Orchestrator

### 3.3 Register Orchestrator

- Add `agent-orchestrator.md` to `rule_registry.md`
- Update version.json features: add `"orchestrator"`, `"subagents"`
- Update Supervisor Decision block format to include Orchestrator routing

### 3.4 Test Orchestrator with Single Language

- Implement and validate with React (spec->code->review) as the first end-to-end flow
- Then extend to Python and Angular

**Dependency order:** 3.0 -> 3.1/3.2 (parallel) -> 3.3 -> 3.4

---

## Summary: File Count Impact

- **Agent files:** 31 -> 28 (Phase 0, -3 Go) -> 28 (Phase 1) -> 28 (Phase 2) -> 29 (Phase 3, +1 Orchestrator)
- **Active plans:** 17 -> 5 (Phase 0, -12 archived) -> 5 -> 5 -> 5
- **Standards:** 11 -> 10 (Phase 0, -1 moved) -> 14 (Phase 1, +3 perf + lifecycle) -> 14 -> 14
- **Cursor rules:** 12 -> 12 -> 13 (Phase 1, +1 python-perf) -> 13 -> 13
- **`.cursorrules` lines:** ~501 -> ~280 (Phase 0 audit) -> ~280 -> ~300 (Phase 2, +project detection) -> ~310 (Phase 3, +Orchestrator routing)
- **version.json features:** 11 -> 10 (Phase 0, -go-expert) -> 10 -> 10 (hub-and-spoke -> control-plane) -> 12 (+orchestrator, +subagents)
- **Project-specific files in hub:** 7 -> 7 (flagged) -> 7 (flagged) -> 0 (all migrated) -> 0
