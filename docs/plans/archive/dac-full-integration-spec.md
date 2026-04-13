# IMPLEMENTATION PLAN: dac-full-integration-spec

> **REQUIRED AGENTS:** Spec -> Code -> Review (per phase)
> **STATUS:** In Progress (Phase 0 + Phase 1 + Phase 2 + Phase 3 + Phase 4 complete)
> **COMPLEXITY:** 6 — Structural
> **CATEGORY:** Agent / Toolkit / Standard / Operations

## 1. Context & Goal

Integrate a production-grade Diagrams-as-Code (DaC) capability into the Cue system so that AID's architecture diagrams become living, version-controlled artifacts maintained autonomously by IDE agents. This plan supersedes the initial draft at `implement-dac-rfc.md` in scope by addressing:

1. **Routing architecture** — how DaC commands surface in the Cue Supervisor
2. **D4 layer model** — a four-layer diagram hierarchy (Context, Architecture, Components, Code) aligned to C4 but tailored to AID's Control Plane / Data Plane paradigm
3. **Dual-audience views** — public (stakeholder) and internal (dev/IP) views rendered from one DSL update event
4. **Agent skill suites** — three toolkits (dac-toolkit, dac-discovery-toolkit, structurizr-toolkit) with MCP-planned tools
5. **Lifecycle hooks** — when and how diagrams are created, updated, validated, and deployed during the engineering workflow
6. **Nested component strategy** — Layer 3 visual pattern from the referenced video where sub-components render inside a service icon boundary
7. **Dependencies and infrastructure** — Structurizr hosting on CAE, repo onboarding, CI/CD pipeline

### Gemini Artifact Cleanup (Phase 0)

A prior Gemini 3 Pro session produced `implement-dac-rfc.md` and a subsequent Code Agent session (cc5e3a83) built Phase 1 artifacts from it. These artifacts exist on disk but were built from an incomplete spec covering only 3 of 12 canonical requirements. **Phase 0** (Section 7) documents the full gap audit and sets dispositions (OVERWRITE / EXPAND / AUDIT+PATCH / ARCHIVE) for each artifact. Code Agents MUST consult the Phase 0 audit table before modifying any existing DaC file.

### Source Artifact Intent Matrix

Each input artifact has a distinct role. Agents must not conflate them:

| Source Artifact | Purpose | Layer Influence | Agent Usage Rule |
|---|---|---|---|
| `_ideation/New Ideas/AID DaC RFCv1 .md` | Program intent, governance model, workflow direction | Cross-layer policy | Spec agent uses for command/lifecycle policy, not visual layout |
| Miro service-block/control-plane/data-plane board | Canonical architecture baseline | Primarily L2 (Container) | Spec + Code agents treat as authoritative L2 topology seed |
| `_ideation/New Ideas/Layered usage within servce icon .png` | Visual pattern reference for nested component-in-container expression | L3 (Component) style | Style guide and Review checks enforce nested rendering semantics from this pattern |
| `_ideation/New Ideas/AID Control Center v2.0.pdf` | Master artifact narrative and alignment source | L1-L4 coherence | Spec agent uses as master narrative contract; Code/Review ensure DSL view set aligns |

---

## 2. Architecture & Patterns

### 2A. Command Surface Decision

**Options evaluated:**

| Option | Description | Verdict |
|--------|-------------|---------|
| A. `--dac` language flag | `/spec --dac`, `/code --dac`, `/review --dac` | Viable but semantically imprecise — DaC is not a programming language |
| B. Under docs track | `/docs spec --dac`, `/docs code --dac` | REJECT — conflates docs agents with engineering-grade lifecycle |
| C. Cue variant | `/cue --doc --graph` | REJECT — overloads Cue context (reserved for Cue system authoring) |
| D. Top-level `/dac` family | `/dac spec`, `/dac code`, `/dac review`, `/dac deploy` | Clean domain separation; extensible |

**Decision: Hybrid of A + D**

User-facing shortcuts are a `/dac` top-level family. Internal routing uses the polyglot pattern with `DAC` as a domain context (not a programming language). The Supervisor maps:

| User Shortcut | Alias | Routes To | Role Name |
|---------------|-------|-----------|-----------|
| `/dac spec [target]` | `/spec --dac [target]` | `agent-spec-dac.md` | The Cartographer |
| `/dac code [target]` | `/code --dac [target]` | `agent-coding-dac.md` | The Draftsman |
| `/dac review [target]` | `/review --dac [target]` | `agent-review-dac.md` | The Inspector |
| `/dac deploy` | *(no alias)* | `agent-ops-dac-deploy.md` | The Publisher |

**Rationale:**
- DaC is an artifact domain, not a programming language — giving it its own shortcut family avoids polluting language detection heuristics
- Aliases (`/spec --dac`) preserve discoverability for users familiar with the polyglot pattern
- The triplet (spec/code/review) inherits all engineering workflow gates (structured reasoning, build verification, handoff) without custom orchestration
- `/dac deploy` is unique to this domain — no other language track has a deploy verb

### 2B. D4 Layer Model

AID's architecture maps to four diagram layers:

| D4 Layer | C4 Equivalent | What It Shows | DSL Construct | View Naming | Audience |
|----------|---------------|---------------|---------------|-------------|----------|
| **L1: System Context** | C4 Level 1 | AID as a block; external inputs (site types, files); consumption channels (Public assistants, support and analytics channels) | `softwareSystem`, `person` | `L1_{System}_Context` | Public + Dev |
| **L2: Architecture** | C4 Level 2 | Control Plane / Data Plane hierarchy; main services; signaling layer. Seeded from Miro board. | `container` grouped by layer | `L2_{System}_Architecture` | Public (filtered) + Dev (full) |
| **L3: Service Components** | C4 Level 3 | Sub-components within each service. Nested visual pattern from the video — agents, pipelines, handlers live visually inside the service container boundary. | `component` inside `container` | `L3_{ServiceName}_Components` | Dev only |
| **L4: Code/Dependency** | C4 Code (extended) | Library usage, API contracts, inter-service dependency graphs. Auto-generated from code analysis. | Custom views, deployment views | `L4_{ServiceName}_Dependencies` | Dev only |

**Layer Source-of-Truth:**
- **L1:** AID Control Center v2.0.pdf + RFC (external actors and consumption channels)
- **L2:** Miro board (primary) — Control Plane / Data Plane service blocks
- **L3:** Service code boundaries + `Layered usage within servce icon .png` pattern
- **L4:** Repository code analysis (requirements.txt, package.json, imports, API routes)

### 2C. Dual-Audience Strategy (Single Update Event)

One `workspace.dsl` model produces both public and internal views using tag-based filtering:

**Classification Tags:**

| Tag | Meaning | Included In Public Views | Included In Internal Views |
|-----|---------|--------------------------|---------------------------|
| `Public` | Safe for stakeholder consumption | Yes | Yes |
| `Internal` | Contains implementation detail | No | Yes |
| `IP` | Contains intellectual property | No | Yes |

**View generation pattern:**

```
views {
    # L1 - Public
    systemContext aidPlatform "L1_AID_Context" {
        include *
        autoLayout tb
    }

    # L2 - Public (filtered)
    container aidPlatform "L2_AID_Architecture_Public" {
        include *
        exclude element.tag==Internal
        exclude element.tag==IP
        autoLayout tb
    }

    # L2 - Dev (full)
    container aidPlatform "L2_AID_Architecture_Internal" {
        include *
        autoLayout tb
    }

    # L3 - Dev only (per service)
    component example-appBackend "L3_ExampleApp_Backend_Components" {
        include *
        autoLayout tb
    }
}
```

**Deployment separation:**
- Public Structurizr instance: configured to render only views with `_Public` or `_Context` suffix
- Internal Structurizr instance: renders all views
- Both consume the same Git-hosted `workspace.dsl` — one update propagates to both

### 2D. Nested Component Strategy (Layer 3)

From the referenced video and screenshot: a service icon (e.g., AWS Lambda) contains nested sub-components visually inside the parent boundary.

**DSL implementation:**

```
example-appBackend = container "ExampleApp Backend" "Knowledge article pipeline" "FastAPI" "Service,Internal" {
    authorAgent = component "Author Agent" "Generates KCS articles from case data" "LangGraph" "Agent,IP"
    postValAgent = component "Post-Validation Agent" "Validates article quality" "LangGraph" "Agent,IP"
    improvementAgent = component "Improvement Agent" "Refines articles via feedback" "LangGraph" "Agent,IP"
    crmPipeline = component "ExternalCRM Pipeline" "Reads/writes ExternalCRM articles" "Python" "Pipeline"
    summaryService = component "Summary Service" "Generates article summaries" "Python" "Service"
}
```

**Style guide rules for nesting:**
- **Threshold:** A container with >3 distinct internal modules gets a Layer 3 component view
- **View naming:** `L3_{ServiceName}_Components`
- **Internal relationships:** Components within a container use direct arrows (no Event Bus mediation within a single container)
- **Shape hierarchy:** Containers use `RoundedBox`, components use `Box` (smaller, distinct)
- **Legend:** Component views include a legend block explaining arrow semantics

### 2E. Lifecycle Integration

DaC operates in two modes: **standalone** (user invokes `/dac`) and **lifecycle-hooked** (automatic triggers during engineering workflow).

**Standalone mode:**

| Command | When Used | Output |
|---------|-----------|--------|
| `/dac spec [target]` | Initial setup, major arch changes, new repo onboarding | DSL change specification |
| `/dac code [target]` | After spec approved | Updated `workspace.dsl` |
| `/dac review [target]` | After code | Validation report |
| `/dac deploy` | After review approved | Published to Structurizr instances |

**Lifecycle-hooked mode:**

| Trigger | Hook Point | Action |
|---------|------------|--------|
| `/code` adds/removes a service | Post-code, pre-handoff | Engineering Workflow "Architecture Check": if code touched `src/services/`, `src/api/routers/`, or `Dockerfile`, flag for DaC update |
| `/spec` creates a plan introducing new service | Post-spec | Spec Agent notes `Architecture Impact: YES` in the plan |
| PR merged to main | CI/CD | Pipeline runs `dac_validate` and `structurizr_render`, deploys to instances |
| New team repo cloned | On-demand | `/dac spec [repo]` to generate initial L3 for that service |

**Engineering workflow addition** (new row in Build Verification Gate):

| # | Check | All Languages |
|---|-------|---------------|
| 5 | Architecture Check | `dac_validate workspace.dsl` (if DSL was modified in this task) |

---

## 2F. Complexity Assessment

| Factor | Score | Justification |
|--------|-------|---------------|
| **Files** | 2 | 15+ files: 4 agents, 3 toolkits (SKILL.md + tools), 2 standards updates, supervisor, registry, workflow, CI |
| **Integration** | 2 | Cross-system: Supervisor + Registry + Agents + Toolkits + Engineering Workflow + CI/CD |
| **Service** | 2 | New service integration: Structurizr Lite/CLI, discovery tools, CAE hosting |
| **Reversibility** | 1 | Requires cleanup of routing, agents, toolkits, but no schema migration |
| **Impact** | 2 | Core Supervisor routing table + Engineering Workflow gates |
| **Total** | 9 → capped at **6** |

**Action:** Structural (6). Maximum 3 goals per phase. Bailout plan mandatory. Phase-gated rollout.

---

## 3. Agent Skill Suites (Primary Focus)

### 3A. Toolkit 1: `dac-toolkit` (EXISTING — expand)

**Current capabilities:** `dac_read_state`, `dac_validate`

**New operations:**

| Operation | MCP Tool Name | Purpose | Parameters |
|-----------|---------------|---------|------------|
| Upsert container | `dac_upsert_container` | Add or update a container declaration in DSL | `file_path`, `variable`, `name`, `description`, `technology`, `tags`, `group` |
| Upsert component | `dac_upsert_component` | Add or update a component inside a container | `file_path`, `container_variable`, `variable`, `name`, `description`, `technology`, `tags` |
| Define relationship | `dac_define_relationship` | Add or update a relationship between elements | `file_path`, `source`, `destination`, `description`, `technology` |
| Remove element | `dac_remove_element` | Remove a container, component, or relationship | `file_path`, `element_type`, `variable` |
| Diff DSL | `dac_diff` | Compare two DSL file versions, report additions/removals/changes | `file_path_a`, `file_path_b` |

**Implementation:** Python scripts in `cue/.cursor/skills/dac-toolkit/tools/`, matching existing tool pattern. Each tool reads, parses, modifies, and writes the DSL file with structural validation.

### 3B. Toolkit 2: `dac-discovery-toolkit` (NEW)

The Cartographer's primary skill. Answers: "What services exist and how do they connect?"

| Operation | MCP Tool Name | Purpose | Parameters |
|-----------|---------------|---------|------------|
| Scan services | `dac_scan_services` | Discover services from repo structure (Dockerfiles, main entry points, package manifests) | `repo_path` |
| Scan APIs | `dac_scan_apis` | Find API boundaries (FastAPI `@router` decorators, Express routes, gRPC proto files) | `repo_path`, `framework_hint` |
| Scan dependencies | `dac_scan_deps` | Discover inter-service dependencies from imports, env vars, config files | `repo_path` |
| Scan external integrations | `dac_scan_external` | Find external service integrations (connection strings, SDK imports, env var patterns) | `repo_path` |

**Implementation:** Python scripts with language-specific parsers. Start with Python/FastAPI parser (AID's primary stack), extend to Node/React and Go later.

### 3C. Toolkit 3: `structurizr-toolkit` (NEW)

The Publisher's primary skill. Manages interaction with Structurizr instances.

| Operation | MCP Tool Name | Purpose | Parameters |
|-----------|---------------|---------|------------|
| Push workspace | `structurizr_push` | Push workspace.dsl to a Structurizr instance | `file_path`, `instance_url` |
| Health check | `structurizr_health` | Check Structurizr instance status | `instance_url` |
| Render to image | `structurizr_render` | Render DSL to PNG/SVG via Structurizr CLI | `file_path`, `output_dir`, `format` |
| Export views | `structurizr_export` | Export views to formats (PlantUML, Mermaid, PNG) | `file_path`, `output_dir`, `format`, `view_filter` |

**Implementation:** Python wrappers around Structurizr CLI (Java) and Structurizr Lite API. Requires Docker or the CLI JAR as runtime dependencies.

### 3D. Agent Protocol Summaries

**Agent: `agent-spec-dac.md` (The Cartographer)**
- **Role:** Discover architecture from code repositories and reference artifacts; produce a DSL change specification
- **Primary skill:** `dac-discovery-toolkit`
- **Secondary skill:** `dac-toolkit` (read current state)
- **Inputs:** RFC, Miro L2 model, AID Control Center PDF, repo clone paths, existing `workspace.dsl`
- **Outputs:** Architecture spec with: elements to add/update/remove, relationships, layer assignments, audience tags
- **Constraints:** Spec files ONLY. No DSL edits. No code modifications.

**Agent: `agent-coding-dac.md` (The Draftsman)**
- **Role:** Translate Cartographer's spec into valid Structurizr DSL
- **Primary skill:** `dac-toolkit` (read, upsert, validate)
- **Inputs:** Cartographer's spec, existing `workspace.dsl`
- **Outputs:** Updated `workspace.dsl` with new elements, relationships, views, styles
- **Constraints:** DSL edits ONLY. Must pass `dac_validate` before handoff. Must maintain both public and internal view sets.

**Agent: `agent-review-dac.md` (The Inspector)**
- **Role:** Validate DSL against architectural constraints, style guide, and audience classification
- **Primary skill:** `dac-toolkit` (validate, diff)
- **Review passes:**
  1. **Structural:** All elements have tags; all tags have styles; no orphan relationships
  2. **Architectural:** SDN decoupling rules (no direct Internal→DataPlane bypass); Control Plane mediation
  3. **Style:** Naming, colors, shapes, layout, formatting per `dac-style-guide.md`
  4. **Audience:** IP-tagged elements never appear in `_Public` views; classification tags present on all elements
  5. **Legend:** Component views include mandatory legend block
- **Constraints:** Review report ONLY. No DSL edits unless fixing review findings.

**Agent: `agent-ops-dac-deploy.md` (The Publisher)**
- **Role:** Deploy validated workspace.dsl to Structurizr instances
- **Primary skill:** `structurizr-toolkit`
- **Operations:**
  1. Render DSL to static images (PNG/SVG) for archival
  2. Push to internal Structurizr instance (all views)
  3. Push to public Structurizr instance (filtered views)
  4. Report deployment URLs
- **Constraints:** Read-only on DSL. Deployment operations only.

---

## 4. Dependencies & How to Meet Them

| Dependency | What | Why Needed | How to Meet | Priority | Owner |
|------------|------|------------|-------------|----------|-------|
| **Structurizr Lite** | Docker container (`structurizr/lite`) | Interactive local viewing + CAE-hosted rendering | Request CAE compute. Minimal: 1 container, 512MB RAM, volume mount for DSL | P0 (blocks `/dac deploy`) | Platform/DevEx |
| **Structurizr CLI** | Java JAR or npm package | CI/CD rendering and export to PNG/SVG | `npm install -g @structurizr/cli` or download JAR. Runs in CI runner. | P0 (blocks CI/CD) | Platform |
| **Docker/Podman** | Container runtime | Local Structurizr instance for dev | Already available on CAE dev machines. Document setup. | P0 | Dev |
| **Repository access** | Clone URLs for all AID team repos | Initial L2-L4 architecture scan | User collecting from all devs. Need read access. | P1 (blocks initial `/dac spec`) | All devs |
| **Miro board export** | Architecture diagram from collaborative Miro session | L2 seed data (Control Plane / Data Plane topology) | Manual export as reference. Cartographer consumes as architectural input. | P1 | Architecture lead |
| **Icon library** | Consistent icon set for diagrams | Visual coherence across all layers | Structurizr default theme + custom AID theme JSON. Define in style guide. | P1 | Design/Architecture |
| **CAE hosting** | Production Structurizr instance (public + internal) | Org-wide access to rendered architecture | Request CAE allocation. Two instances or one with access controls. | P1 | Platform |
| **CI/CD pipeline** | Validate + render + deploy on merge | Automated architecture deployment | GitLab CI or GitHub Actions step in each repo that has `workspace.dsl` | P2 | Platform |

---

## 5. Proposed File Structure

### New Files

- [x] `docs/_ai_system/agents/agent-spec-dac.md` — ✅ The Cartographer protocol (Phase 3)
- [x] `docs/_ai_system/agents/agent-coding-dac.md` — ✅ The Draftsman protocol (Phase 3)
- [x] `docs/_ai_system/agents/agent-review-dac.md` — ✅ The Inspector protocol (Phase 3)
- [x] `docs/_ai_system/agents/agent-ops-dac-deploy.md` — ✅ The Publisher protocol (Phase 3)
- [x] `.cursor/skills/dac-discovery-toolkit/SKILL.md` — ✅ Discovery toolkit skill file (Phase 2)
- [x] `.cursor/skills/dac-discovery-toolkit/tools/scan_services.py` — ✅ Service discovery tool (Phase 2)
- [x] `.cursor/skills/dac-discovery-toolkit/tools/scan_apis.py` — ✅ API boundary scanner (Phase 2)
- [x] `.cursor/skills/dac-discovery-toolkit/tools/scan_deps.py` — ✅ Dependency scanner (Phase 2)
- [x] `.cursor/skills/dac-discovery-toolkit/tools/scan_external.py` — ✅ External integration scanner (Phase 2)
- [x] `.cursor/skills/structurizr-toolkit/SKILL.md` — ✅ Structurizr service toolkit skill file (Phase 2)
- [x] `.cursor/skills/structurizr-toolkit/tools/push_workspace.py` — ✅ Push DSL to instance (Phase 2)
- [x] `.cursor/skills/structurizr-toolkit/tools/render_dsl.py` — ✅ Render DSL to images (Phase 2)
- [x] `.cursor/skills/structurizr-toolkit/tools/health_check.py` — ✅ Instance health check (Phase 2)

### Expanded Files

- [x] `.cursor/skills/dac-toolkit/tools/upsert_container.py` — ✅ Container mutation tool (Phase 2)
- [x] `.cursor/skills/dac-toolkit/tools/upsert_component.py` — ✅ Component mutation tool (Phase 2)
- [x] `.cursor/skills/dac-toolkit/tools/define_relationship.py` — ✅ Relationship mutation tool (Phase 2)
- [x] `.cursor/skills/dac-toolkit/tools/remove_element.py` — ✅ Element removal tool (Phase 2)
- [x] `.cursor/skills/dac-toolkit/tools/diff_dsl.py` — ✅ DSL diff comparison tool (Phase 2)
- [x] `.cursor/skills/dac-toolkit/tools/_dsl_parser.py` — ✅ Shared DSL parsing module (Phase 2)

### Updated Files

- [x] `.cursorrules` — ✅ Added `/dac` shortcut family, `--dac` modifier, DaC Track routing block, fallback display (Phase 4)
- [x] `.cursor/rules/cue-supervisor.mdc` — ✅ Added `/dac` routing parity (Phase 4)
- [x] `docs/_ai_system/rule_registry.md` — ✅ Toolkits registered (Phase 2); DaC agents + DaC Track keywords added (Phase 4)
- [x] `.cue/registry/skills.yaml` — ✅ Registered `dac-discovery-toolkit`, `structurizr-toolkit`, expanded `dac-toolkit` (Phase 2)
- [x] `docs/_ai_system/standards/dac-architecture.md` — ✅ Overwritten with D4 layers, lifecycle hooks, dual-audience model, nested component threshold (Phase 1)
- [x] `docs/_ai_system/standards/dac-style-guide.md` — ✅ Overwritten with view classification rules, nested component styling, legend requirements, icon library (Phase 1)
- [x] `docs/_ai_system/standards/engineering-workflow.md` — ✅ Added Architecture Check (row 6) to Build Verification Gate, enforcement rule, handoff report format (Phase 4)

### Existing Files (No Changes Needed)

- [x] `docs/_ai_system/standards/dac-architecture.md` — exists (will be updated, not created)
- [x] `docs/_ai_system/standards/dac-style-guide.md` — exists (will be updated, not created)
- [x] `.cursor/skills/dac-toolkit/SKILL.md` — exists (will be updated)
- [x] `.cursor/skills/dac-toolkit/tools/read_architecture_state.py` — exists
- [x] `.cursor/skills/dac-toolkit/tools/validate_dsl.py` — exists

---

## 5A. Bailout / Rollback Plan

**Trigger conditions:**
- Supervisor routing instability caused by `/dac` shortcut additions
- DaC agents producing incorrect or noisy DSL output that blocks development workflow
- CI pipeline false positives from architecture validation gate
- Structurizr infrastructure unavailable or unreliable on CAE

**Rollback steps (ordered):**

1. Revert `.cursorrules` and `cue-supervisor.mdc` to remove `/dac` routing and `--dac` detection
2. Revert `rule_registry.md` to remove DaC agent registrations
3. Revert `engineering-workflow.md` to remove Architecture Check gate (row 5)
4. Keep `dac-toolkit`, `dac-discovery-toolkit`, `structurizr-toolkit` files in place (no harm if unrouted)
5. Keep `dac-architecture.md` and `dac-style-guide.md` standards in place (reference only)
6. Keep agent protocol files in place but unregistered (can be re-enabled later)
7. Fall back to manual `/spec --cue` with DaC section until issues are resolved

**Recovery path:** Fix the specific issue, re-register only the affected components, and re-test with a pilot repo before full re-enable.

---

## 5B. Cross-Phase Issue Register

| # | Issue | Severity | Phase Found | Status | Resolution |
|---|-------|----------|-------------|--------|------------|
| | *(populated during execution)* | | | | |

---

## 6. Definition of Done

- [x] 4 DaC agent protocol files created and registered in `rule_registry.md` (Phase 3 + Phase 4)
- [x] 3 toolkits operational (dac-toolkit expanded, dac-discovery-toolkit, structurizr-toolkit) and registered in `skills.yaml` (Phase 2)
- [x] Supervisor routes `/dac spec|code|review|deploy` and `--dac` aliases correctly (Phase 4)
- [x] `dac-architecture.md` updated with D4 layers, dual-audience model, lifecycle hooks (Phase 1)
- [x] `dac-style-guide.md` updated with nested component rules, view classification, legend requirements (Phase 1)
- [x] Engineering workflow contains Architecture Check step (row 6) (Phase 4)
- [ ] Dual-view generation (public + internal) demonstrated from one model
- [ ] CI validates and publishes artifacts to CAE target (or documented CI config ready)
- [ ] At least one pilot repo passes `/dac spec -> /dac code -> /dac review` end-to-end

---

## 7. Step-by-Step Execution

### Phase 0 — Gemini Artifact Cleanup (est. 0 lines of code)

**Goal:** Audit existing DaC artifacts built from the superseded `implement-dac-rfc.md` plan (Gemini 3 Pro session, Code Agent chat cc5e3a83), document coverage gaps, set dispositions, and archive the superseded plan. This ensures subsequent phases know exactly what to overwrite, expand, or patch rather than building on incomplete foundations.

**Prerequisite for all subsequent phases:** Code Agents MUST consult the audit table below before touching any existing DaC artifact.

#### Gemini Artifact Audit Table

| File | Lines | What Gemini Built | Gap vs. Canonical Plan | Disposition | Target Phase |
|------|-------|-------------------|------------------------|-------------|-------------|
| `dac-architecture.md` | 135 | C4 L1-L3 model, 4 layer groups, relationship rules, lifecycle basics (6 triggers), presentation layer | Missing: D4 L4 (Code/Dependency) layer, dual-audience model (Public/Internal/IP tags), lifecycle hooks (engineering workflow integration), nested component threshold rule | **OVERWRITE** | Phase 1 |
| `dac-style-guide.md` | 167 | Layout (autoLayout tb), naming conventions, color palette (7 tags), relationship style, group strategy, DSL formatting, theme, enforcement table | Missing: view classification rules (L1_/L2_/L3_/L4_ naming convention), nested component styling (shape hierarchy, threshold), mandatory legend block, icon library definition, audience tag definitions (Public/Internal/IP) | **OVERWRITE** | Phase 1 |
| `dac-toolkit/SKILL.md` | 119 | 2 operations: `dac_read_state`, `dac_validate`. Workflow section, error handling, reference files | Needs 5 additional operations: `dac_upsert_container`, `dac_upsert_component`, `dac_define_relationship`, `dac_remove_element`, `dac_diff` | **EXPAND** | Phase 2 |
| `dac-toolkit/tools/read_architecture_state.py` | 181 | Parses: containers, softwareSystems, people, relationships, groups, views, styled tags. Tracks brace depth for group scoping. | Missing: component parsing (critical for D4 L3 nested strategy), multi-tag parsing (regex captures only first tag string), audience tag extraction, no container→component parent tracking | **AUDIT+PATCH** | Phase 2 |
| `dac-toolkit/tools/validate_dsl.py` | 170 | Validates: workspace/model/views sections, balanced braces, tag↔style alignment, camelCase identifiers, autoLayout tb, passive voice detection, tab indentation | Missing: audience tag validation (Public/Internal/IP), view naming convention check (L1_/L2_/L3_/L4_ prefix), legend presence check, component nesting rules, D4 layer compliance | **AUDIT+PATCH** | Phase 2 |
| `.cue/registry/skills.yaml` (dac-toolkit entry) | 13 lines | 2 operations registered with parameters | Needs 5 more operations on dac-toolkit + 2 entirely new toolkit entries (dac-discovery-toolkit, structurizr-toolkit) | **VERIFY+EXPAND** | Phase 2 / Phase 4 |
| `rule_registry.md` (DaC entries) | ~4 rows | dac-toolkit in Skills table, dac-architecture + dac-style-guide in Standards table | Missing: 4 DaC agent entries (Cartographer, Draftsman, Inspector, Publisher), 2 new toolkit entries, DaC Track section in Engineering table, DaC inference keywords | **VERIFY+EXPAND** | Phase 4 |
| `implement-dac-rfc.md` | 227 | Full draft plan covering 3/12 canonical requirements | Superseded by this plan (12/12 requirements). Jira payload at `.jira/pending/create-story-implement-dac-rfc-1773587993.json` is orphaned. | **ARCHIVE** | Phase 0 |

#### Phase 0 Tasks

0.1. ~~**Archive superseded plan:**~~ ✅ Done (2026-03-15). Moved to `docs/plans/archive/implement-dac-rfc.md` with superseded header.

0.2. ~~**Orphaned Jira payload:**~~ ✅ Documented (2026-03-15). `.jira/pending/create-story-implement-dac-rfc-1773587993.json` references the archived plan. User may delete or reconcile via `/jira sync`.

0.3. **Audit table is the Phase 0 deliverable.** ✅ Complete. The table above IS the output — Code Agents in Phases 1-4 reference it to determine whether to overwrite, expand, or patch each artifact.

---

### Phase 1 — Standards Expansion (est. ~200 lines) ✅ COMPLETE

**Goal:** Codify D4 layers, dual-audience rules, nested component strategy, and legend requirements into the existing standards.

1. ~~Update `dac-architecture.md`~~ ✅ Done (2026-03-15). Overwritten with: D4 layer table (§2), layer source-of-truth (§2), lifecycle hooks (§6), dual-audience model (§8), nested component threshold (§9). ~200 lines.
2. ~~Update `dac-style-guide.md`~~ ✅ Done (2026-03-15). Overwritten with: view classification rules (§8), nested component styling (§9), mandatory legend block (§10), icon library definition (§11), audience tag definitions (§3). ~220 lines.
3. ~~Validate both standards~~ ✅ Done. Both aligned to RFC, Miro topology seed, Control Center PDF narrative, and nested component pattern reference.

### Phase 2 — Toolkit Expansion (est. ~500 lines across all tools) ✅ COMPLETE

**Goal:** Build the three toolkit skill suites that agents depend on.

**Milestone 2A: dac-toolkit expansion (~200 lines)** ✅
4. ~~Create `upsert_container.py`~~ ✅ Done (2026-03-15). Parses DSL, finds or creates container with group support.
5. ~~Create `upsert_component.py`~~ ✅ Done (2026-03-15). Parses DSL, finds parent container, adds/updates component. Auto-converts inline containers to block form.
6. ~~Create `define_relationship.py`~~ ✅ Done (2026-03-15). Adds/updates relationship lines near existing relationships.
7. ~~Create `remove_element.py`~~ ✅ Done (2026-03-15). Removes element + all referencing relationships. Handles container blocks with children.
8. ~~Create `diff_dsl.py`~~ ✅ Done (2026-03-15). Compares two DSL files, reports structural delta at container/component/relationship level.
9. ~~Update `dac-toolkit/SKILL.md`~~ ✅ Done (2026-03-15). Expanded from 2 to 7 operations with full workflow docs.
10. ~~Register expanded operations in `skills.yaml`~~ ✅ Done (2026-03-15). All 7 operations registered with parameters.

**Additionally completed (AUDIT+PATCH from Phase 0 table):**
- ~~Patch `read_architecture_state.py`~~ ✅ Added: component parsing, multi-tag (comma-split), audience tag extraction, container→component parent tracking.
- ~~Patch `validate_dsl.py`~~ ✅ Added: audience tag validation (Public/Internal/IP on every element), D4 view naming check (L1_/L2_/L3_/L4_ prefix), L3 legend presence check, component identifier tracking.
- ~~Create `_dsl_parser.py`~~ ✅ Shared DSL parsing module for mutation tools (find_model_section, find_container_block, detect_indent, etc.).

**Milestone 2B: dac-discovery-toolkit (~200 lines)** ✅
11. ~~Create `SKILL.md` for dac-discovery-toolkit~~ ✅ Done (2026-03-15).
12. ~~Create `scan_services.py`~~ ✅ Done (2026-03-15). Walks repo for Dockerfiles, main entry points, package manifests.
13. ~~Create `scan_apis.py`~~ ✅ Done (2026-03-15). Finds FastAPI routers, Express routes, gRPC protos.
14. ~~Create `scan_deps.py`~~ ✅ Done (2026-03-15). Analyzes Python imports, env vars, YAML configs for inter-service references.
15. ~~Create `scan_external.py`~~ ✅ Done (2026-03-15). Pattern-matches 20+ external service signatures (MongoDB, Redis, ExternalCRM, OpenAI, LangChain, etc.).
16. ~~Register in `skills.yaml`~~ ✅ Done (2026-03-15). 4 operations registered.

**Milestone 2C: structurizr-toolkit (~100 lines)** ✅
17. ~~Create `SKILL.md` for structurizr-toolkit~~ ✅ Done (2026-03-15).
18. ~~Create `push_workspace.py`~~ ✅ Done (2026-03-15). Supports Lite (volume mount) and On-Premises (API push).
19. ~~Create `render_dsl.py`~~ ✅ Done (2026-03-15). Invokes Structurizr CLI; auto-discovers CLI via PATH or npx.
20. ~~Create `health_check.py`~~ ✅ Done (2026-03-15). HTTP GET health probe.
21. ~~Register in `skills.yaml`~~ ✅ Done (2026-03-15). 3 operations registered.

### Phase 3 — Agent Creation (est. ~400 lines across 4 agents) ✅ COMPLETE

**Goal:** Create the four DaC agent protocol files.

22. ~~Create `agent-spec-dac.md` (The Cartographer)~~ ✅ Done (2026-03-15). ~120 lines. Discovery workflow with dac-discovery-toolkit, architecture spec output template, D4 layer assignment, audience classification.
23. ~~Create `agent-coding-dac.md` (The Draftsman)~~ ✅ Done (2026-03-15). ~120 lines. DSL editing workflow with ordered execution (systems→containers→components→relationships→views→styles), dual-view maintenance, 5-point build verification gate.
24. ~~Create `agent-review-dac.md` (The Inspector)~~ ✅ Done (2026-03-15). ~140 lines. 5 review passes (Structural, Architectural, Style, Audience, Legend), severity levels, spec-to-DSL alignment check, REJECT/APPROVE output templates.
25. ~~Create `agent-ops-dac-deploy.md` (The Publisher)~~ ✅ Done (2026-03-15). ~90 lines. Pre-flight validation, static image rendering, dual-instance push (internal first), deployment report format, error handling table.

### Phase 4 — Supervisor Integration (est. ~100 lines of changes) ✅ COMPLETE

**Goal:** Wire DaC agents into the Cue routing system and engineering workflow.

26. ~~Update `.cursorrules`~~ ✅ Done (2026-03-16). Added `/dac` to recognized shortcuts, `--dac` to Global Modifiers, DaC Track routing block (after Security Track), DaC context loading rule, fallback shortcuts display.
27. ~~Update `.cursor/rules/cue-supervisor.mdc`~~ ✅ Done (2026-03-16). Added `/dac` to shortcuts, `--dac` to modifiers, DaC Track routing subsection, DaC context loading.
28. ~~Update `rule_registry.md`~~ ✅ Done (2026-03-16). Added 4 DaC agents in new DaC Track section, DaC Track capability keywords with inference triggers.
29. ~~Update `engineering-workflow.md`~~ ✅ Done (2026-03-16). Added Architecture Check (row 6) to Build Verification Gate, enforcement rule, severity entry, handoff report format row, DaC lifecycle hook policy (Architecture Impact flagging).

### Phase 5 — Master Artifact Creation (est. ~150 lines DSL)

**Goal:** Create the initial `workspace.dsl` for the AID platform.

30. Run `/dac spec aid-platform` against collected repos and Miro export
31. Build L1 (System Context): AID block, external actors, consumption channels
32. Build L2 (Architecture): Control Plane, Data Plane, Signaling Layer, Internal Services from Miro
33. Build L3 (Components): nested components for 2-3 pilot services (e.g., ExampleApp Backend, Control Center)
34. Generate public + internal view sets
35. Validate with `/dac review aid-platform`

### Phase 6 — CI/CD Pipeline (est. ~50 lines config)

**Goal:** Automate validation and deployment on merge.

36. Create CI config (GitLab CI or GitHub Actions) for repos with `workspace.dsl`:
    - Step 1: `dac_validate workspace.dsl` — fail on errors
    - Step 2: `structurizr-cli export` — render to PNG/SVG
    - Step 3: Push to CAE-hosted Structurizr instances
37. Configure public and internal Structurizr instance access
38. Document deployment URLs and access controls

---

## 8. Future Compatibility

- **Cue v4 / Sub-Agents:** DaC agents are standard markdown protocols (`agent-*-dac.md`). They will be drop-in compatible with the future `.cursor/agents/` sub-agent system.
- **MCP server consolidation:** All three toolkits wrap Python scripts following the Cue MCP tool pattern. A future `dac-mcp-server` can expose all tools over a single MCP endpoint.
- **Multi-repo workspace.dsl:** For programs with many repos, a "federation" pattern can merge per-repo DSL fragments into a master DSL. This is a Phase 5+ concern.
- **Role-based views:** The dual-audience pattern (public/internal) scales to additional roles (exec, security, ops) by adding new classification tags without model branching.

---

## 9. Cue Decision Trace

| File | Type | Purpose |
|------|------|---------|
| `.cursorrules` | Supervisor | Routing & language detection |
| `.cursor/rules/cue-supervisor.mdc` | Rule | Fast-path routing parity |
| `docs/_ai_system/rule_registry.md` | Registry | System capabilities |
| `docs/_ai_system/agents/agent-spec-cue.md` | Agent | Spec generation protocol (used to create this plan) |
| `docs/_ai_system/standards/dac-architecture.md` | Standard | C4 and lifecycle contract |
| `docs/_ai_system/standards/dac-style-guide.md` | Standard | Visual and syntax constraints |
| `.cursor/skills/dac-toolkit/SKILL.md` | Skill | Toolkit interface contract |
| `.cue/registry/skills.yaml` | Registry | Existing skill catalog |
| `docs/_ai_system/standards/engineering-workflow.md` | Standard | Scope analysis, build verification |
| `docs/_ai_system/standards/project-profile.md` | Standard | Tech stack, Jira project key |
| `_ideation/New Ideas/AID DaC RFCv1 .md` | RFC input | Proposal baseline |
| `_ideation/New Ideas/AID Control Center v2.0.pdf` | Reference | Master artifact narrative |
| `_ideation/New Ideas/Layered usage within servce icon .png` | Reference | Nested component visual pattern |

**Agent:** `agent-spec-cue.md`
**Language Context:** CUE

## Jira Tracking

- **Story:** Pending — payload to be generated at `.jira/pending/create-story-dac-full-integration-spec-{timestamp}.json`
