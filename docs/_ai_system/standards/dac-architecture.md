# Diagrams-as-Code (DaC) Architecture Standard

> **SYSTEM ROLE:** Defines the methodology, artifact structure, and lifecycle rules for autonomous architecture diagramming.
> **Applies To:** All Languages (DaC track)
> **Referenced By:** `agent-spec-dac.md`, `agent-coding-dac.md`, `agent-review-dac.md`, `dac-toolkit`

---

## 1. OVERVIEW

Diagrams-as-Code (DaC) treats architecture documentation as source code. A single `workspace.dsl` file serves as the **Single Source of Truth** for a project's architecture. IDE agents maintain this file in tandem with application code, ensuring zero drift between deployed systems and documentation.

### Core Principles

1. **Architecture as Code** — architecture lives in version-controlled DSL, not in static image tools
2. **Code and Diagram in Tandem** — when a service, container, or relationship changes in code, the DSL must update in the same PR
3. **D4 Model** — all architectures use the application-tailored D4 abstraction levels (Context, Architecture, Components, Code/Dependency)
4. **Structurizr DSL** — the canonical language for declaring architecture
5. **Agent-Maintained** — DaC agents read code, update DSL, and validate consistency autonomously
6. **Dual-Audience** — one model produces both public (stakeholder) and internal (dev) views via tag filtering

---

## 2. D4 MODEL LEVELS

The reference architecture maps to four diagram layers. D4 extends the C4 model with application-specific semantics.

| D4 Layer | C4 Equivalent | What It Shows | DSL Construct | View Naming | Audience |
|----------|---------------|---------------|---------------|-------------|----------|
| **L1: System Context** | C4 Level 1 | Primary system as a block; external inputs (site types, files); consumption channels (public assistants, docs portals, support tools) | `softwareSystem`, `person` | `L1_{System}_Context` | Public + Dev |
| **L2: Architecture** | C4 Level 2 | Control Plane / Data Plane hierarchy; main services; signaling layer. Seeded from Miro board. | `container` grouped by layer | `L2_{System}_Architecture` | Public (filtered) + Dev (full) |
| **L3: Service Components** | C4 Level 3 | Sub-components within each service. Nested visual pattern — agents, pipelines, handlers live visually inside the service container boundary. | `component` inside `container` | `L3_{ServiceName}_Components` | Dev only |
| **L4: Code/Dependency** | C4 Code (extended) | Library usage, API contracts, inter-service dependency graphs. Auto-generated from code analysis. | Custom views, deployment views | `L4_{ServiceName}_Dependencies` | Dev only |

### Layer Defaults

- Agents default to **L2 (Architecture)** level for new projects.
- **L3 (Components)** is added when a container exceeds the nested component threshold (Section 9).
- **L4 (Code/Dependency)** is generated from code analysis tooling, not manual DSL authoring.

### Layer Source-of-Truth

| Layer | Primary Source | Secondary Source |
|-------|----------------|------------------|
| **L1** | Control center architecture PDF (example) | RFC (external actors and consumption channels) |
| **L2** | Miro board (Control Plane / Data Plane service blocks) | Repository structure analysis |
| **L3** | Service code boundaries | `Layered usage within servce icon .png` pattern reference |
| **L4** | Repository code analysis (requirements.txt, package.json, imports, API routes) | — |

---

## 3. MASTER ARTIFACT: workspace.dsl

Every project that adopts DaC has exactly one `workspace.dsl` at `docs/architecture/workspace.dsl`. This file is the relational database of the architecture.

### Directory Structure

```
docs/architecture/
├── workspace.dsl         # Master DSL (single source of truth)
├── exports/              # Rendered PNG/SVG/PDF outputs (generated, do not edit)
│   └── README.md
├── references/           # Design reference images and PDFs (source artifacts)
│   └── README.md
```

### Required Structure

```
workspace "[Project Name]" "[Description]" {
    model {
        // 1. Software systems and external actors
        // 2. Containers grouped by architectural layer
        // 3. Components nested inside containers (L3)
        // 4. Relationships between all elements
    }
    views {
        // L1 - System Context views (Public + Dev)
        // L2 - Architecture views (Public filtered + Dev full)
        // L3 - Component views (Dev only, per service)
        // L4 - Dependency views (Dev only, auto-generated)
        theme <url>
        styles { ... }
    }
}
```

### Architectural Layers (Groups)

Projects following the reference enterprise pattern use these four layer groups:

| Layer | Group Name | Purpose | Tag | Tier |
|-------|-----------|---------|-----|------|
| **Control Plane** | `"Control Plane"` | Identity, orchestration, token management, routing | `ControlPlane` | T2 (Upper) |
| **Internal Services** | `"Internal Services"` | Decoupled business logic services | `Service` | T3 (Middle) |
| **Signaling Layer** | `"Signaling Layer"` | Event buses, message brokers, change streams | `EventBus` | T3 (Middle) |
| **Data Plane** | `"Data Plane"` | Heavy compute, data pipelines, retrieval workers | `DataPlane` | T4 (Lower) |

Not all projects require all four layers. Agents include only the layers that exist in the codebase.

---

## 4. RELATIONSHIP RULES

Relationships are the physics of the system. They declare how elements communicate.

### Format

```
source -> destination "Description" "Technology/Protocol"
```

### Mandatory Fields

- **Description:** What flows between elements (e.g., "Emits change event intent")
- **Technology:** The protocol or transport (e.g., "HTTPS/REST", "gRPC", "Change Stream Sub", "BSON/Async")

### Architectural Constraints (SDN Decoupling)

Agents enforcing strict decoupling must validate:

1. Internal Services communicate via the Signaling Layer, not directly to the Data Plane
2. The Control Plane programs the Data Plane; external actors do not command Data Plane directly
3. External actors authenticate through the Control Plane before accessing Data Plane services
4. No direct `Internal` -> `DataPlane` bypass without Control Plane mediation

---

## 5. LIFECYCLE: WHEN TO UPDATE

| Trigger | Action |
|---------|--------|
| New service/container added | Add `container` declaration + relationships |
| Service removed | Remove `container` and all referencing relationships |
| New API endpoint between services | Add or update relationship with protocol |
| Service renamed | Update `container` name and all references |
| New external actor/integration | Add `person` or `softwareSystem` + relationships |
| Technology stack change (e.g., REST to gRPC) | Update relationship technology field |
| New internal module added to service | Add `component` if L3 threshold met (Section 9) |

### Tandem Rule

The DaC Code Agent (`/dac code`) updates `workspace.dsl` as the **final step** of any code change that alters architecture. The PR includes both application code and DSL changes.

---

## 6. LIFECYCLE HOOKS (Engineering Workflow Integration)

DaC operates in two modes: **standalone** (user invokes `/dac`) and **lifecycle-hooked** (automatic triggers during engineering workflow).

### Standalone Mode

| Command | When Used | Output |
|---------|-----------|--------|
| `/dac spec [target]` | Initial setup, major arch changes, new repo onboarding | DSL change specification |
| `/dac code [target]` | After spec approved | Updated `workspace.dsl` |
| `/dac review [target]` | After code | Validation report |
| `/dac deploy` | After review approved | Published to Structurizr instances |

### Lifecycle-Hooked Mode

| Trigger | Hook Point | Action |
|---------|------------|--------|
| `/code` adds/removes a service | Post-code, pre-handoff | Architecture Check: if code touched `src/services/`, `src/api/routers/`, or `Dockerfile`, flag for DaC update |
| `/spec` creates a plan introducing new service | Post-spec | Spec Agent notes `Architecture Impact: YES` in the plan |
| PR merged to main | CI/CD | Pipeline runs `dac_validate` and `structurizr_render`, deploys to instances |
| New team repo cloned | On-demand | `/dac spec [repo]` to generate initial L3 for that service |

### Build Verification Gate Addition

| # | Check | All Languages |
|---|-------|---------------|
| 5 | Architecture Check | `dac_validate workspace.dsl` (if DSL was modified in this task) |

---

## 7. PRESENTATION LAYER

The DSL file is rendered into interactive visualizations via **Structurizr Lite** (Docker) or exported to static images.

### Local Development

```bash
docker run -it --rm -p 8080:8080 -v $(pwd)/docs/architecture:/usr/local/structurizr structurizr/lite
```

### CI/CD Integration

On merge to main, a pipeline renders the DSL and publishes to the team's documentation platform. Two deployment targets:

- **Public Structurizr instance:** renders only views with `_Public` or `_Context` suffix
- **Internal Structurizr instance:** renders all views

Both consume the same Git-hosted `workspace.dsl` — one update propagates to both.

---

## 8. DUAL-AUDIENCE MODEL

One `workspace.dsl` model produces both public and internal views using tag-based filtering.

### Classification Tags

| Tag | Meaning | Included In Public Views | Included In Internal Views |
|-----|---------|--------------------------|---------------------------|
| `Public` | Safe for stakeholder consumption | Yes | Yes |
| `Internal` | Contains implementation detail | No | Yes |
| `IP` | Contains intellectual property | No | Yes |

Every element MUST have at least one audience tag. Elements without audience tags are a review failure.

### View Generation Pattern

```
views {
    # L1 - Public (all elements visible at system level)
    systemContext exampleAppPlatform "L1_ExampleApp_Context" {
        include *
        autoLayout tb
    }

    # L2 - Public (filtered: no Internal or IP elements)
    container exampleAppPlatform "L2_ExampleApp_Architecture_Public" {
        include *
        exclude element.tag==Internal
        exclude element.tag==IP
        autoLayout tb
    }

    # L2 - Dev (full topology)
    container exampleAppPlatform "L2_ExampleApp_Architecture_Internal" {
        include *
        autoLayout tb
    }

    # L3 - Dev only (per service, nested components)
    component exampleBackend "L3_Example_Backend_Components" {
        include *
        autoLayout tb
    }
}
```

### Deployment Separation

- **Public instance:** configured to render only views with `_Public` or `_Context` suffix
- **Internal instance:** renders all views
- Both consume the same `workspace.dsl`

---

## 9. NESTED COMPONENT STRATEGY (Layer 3)

A service icon contains nested sub-components visually inside the parent boundary, following the pattern from the referenced architecture video.

### DSL Implementation

```
exampleBackend = container "Example Backend" "Knowledge article pipeline" "FastAPI" "Service,Internal" {
    authorAgent = component "Author Agent" "Generates knowledge articles" "LangGraph" "Agent,IP"
    postValAgent = component "Post-Validation Agent" "Validates article quality" "LangGraph" "Agent,IP"
    improvementAgent = component "Improvement Agent" "Refines articles via feedback" "LangGraph" "Agent,IP"
    crmPipeline = component "ExternalCRM Pipeline" "Reads/writes ExternalCRM articles" "Python" "Pipeline"
    summaryService = component "Summary Service" "Generates article summaries" "Python" "Service"
}
```

### Threshold Rule

A container with **>3 distinct internal modules** gets a Layer 3 component view. Containers with 3 or fewer modules are documented at L2 only.

### Nesting Rules

- **View naming:** `L3_{ServiceName}_Components`
- **Internal relationships:** Components within a container use direct arrows (no Event Bus mediation within a single container)
- **Shape hierarchy:** Containers use `RoundedBox`, components use `Box` (smaller, distinct)
- **Legend:** Component views MUST include a legend block explaining arrow semantics

---

## 10. RELATIONSHIP TO OTHER STANDARDS

| Standard | Relationship |
|----------|-------------|
| `dac-style-guide.md` | Visual rules for DSL: colors, shapes, naming, layout, view classification, legends |
| `engineering-workflow.md` | Architecture Check added as build verification step (row 5) |
| `service-toolkit.md` | DaC toolkit follows the standard toolkit pattern |
