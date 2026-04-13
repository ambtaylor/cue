# Diagrams-as-Code (DaC) Style Guide

> **SYSTEM ROLE:** Visual and syntactic rules for Structurizr DSL authoring.
> **Applies To:** All DaC track agents
> **Referenced By:** `agent-coding-dac.md`, `agent-review-dac.md`, `dac-toolkit`
> **Authoritative DSL Reference:** [Structurizr DSL Language Reference](https://docs.structurizr.com/dsl/language) | [GitHub: structurizr/dsl](https://github.com/structurizr/dsl)

---

## 1. LAYOUT STANDARD

### 1A. Layout Direction Rule

All views use `autoLayout tb` (top-to-bottom) as the default layout direction unless an explicit override is justified and documented in the view's comment block.

### 1B. Tier Ordering Standard

Groups and elements MUST be declared in their intended vertical tier order. Structurizr's auto-layout uses declaration order as a positioning heuristic.

The canonical tier hierarchy (north to south):

| Tier | Position | Groups | DSL Declaration Order |
|------|----------|--------|-----------------------|
| T1 | Top | External Actors (outside system boundary) | Declared before `softwareSystem` |
| T2 | Upper | Control Plane | 1st group inside system |
| T3 | Middle | Internal Services, Signaling Layer | 2nd–3rd groups |
| T4 | Lower | Data Plane | 4th group |
| T5 | Bottom | Data Stores | 5th group |

Not all projects require all tiers. Omit tiers that have no containers, but preserve the relative ordering of those present.

### 1C. Visual Symmetry Requirements

- Elements at the same architectural tier MUST render on the same horizontal band
- The primary flow axis (User -> Control Plane -> Data Plane -> Data Stores) MUST be visually centered
- Peer elements within a tier SHOULD be evenly spaced
- Missing relationships between vertically adjacent tiers break the auto-layout depth chain and cause asymmetry — ensure every tier has at least one relationship to its adjacent tier

### 1D. DSL Declaration Ordering

Groups and elements MUST be declared in their intended top-to-bottom, left-to-right visual order:

1. External actors first (above system boundary)
2. Groups in tier order (T2 through T5)
3. Within each group, containers in dependency order (upstream first)
4. Relationships ordered by flow section (User, Control Plane Internal, Data Plane, Signaling, Data Stores)

### 1E. autoLayout Parameters

Default to `autoLayout tb 400 250` (400px rank separation, 250px node separation). This gives each tier its own visual band and prevents horizontal crowding.

Tuning is permitted — document overrides in the view's comment block:

```
# autoLayout tuned: 500 300 for wider layout with many containers
autoLayout tb 500 300
```

### 1F. Manual Layout Guidance

`autoLayout` is a starting point for agent-authored DSL. For presentation-quality diagrams, manual layout via the Structurizr Lite UI is the expected finishing step.

When manual layout is applied, omit the `autoLayout` directive from that view so Structurizr preserves the manual positions. Document this in the view's comment block:

```
# Manual layout applied via Structurizr Lite (autoLayout omitted)
```

---

## 2. ELEMENT NAMING

### DSL Identifiers

| Element Type | Convention | Example |
|-------------|-----------|---------|
| Variables | `camelCase` | `controlCenter`, `eventBus`, `ingestService` |
| Groups | Quoted `"Title Case"` | `"Internal Services"`, `"Control Plane"` |
| Descriptions | Quoted sentence | `"Monitors source systems for data mutations"` |
| Technology | Quoted, specific | `"Python"`, `"FastAPI"`, `"MongoDB Change Streams"` |

### Tag Names

Tags are `PascalCase` with no spaces: `ControlPlane`, `DataPlane`, `EventBus`, `Service`, `External`, `Public`, `Internal`, `IP`.

---

## 3. COLOR PALETTE & SHAPES

### Standard Tag-to-Style Mapping

| Tag | Background | Text Color | Shape | Usage |
|-----|-----------|------------|-------|-------|
| `ControlPlane` | `#1168bd` | `#ffffff` | `RoundedBox` | Identity, orchestration, routing services |
| `DataPlane` | `#999999` | `#ffffff` | `RoundedBox` | Compute workers, pipelines, retrieval |
| `EventBus` | `#f28022` | `#ffffff` | `Pipe` | Message brokers, event streams, change streams |
| `Service` | `#438dd5` | `#ffffff` | `RoundedBox` | General internal services |
| `External` | `#08427b` | `#ffffff` | `Person` | External actors, client applications |
| `Database` | `#438dd5` | `#ffffff` | `Cylinder` | Data stores, caches |
| `Frontend` | `#438dd5` | `#ffffff` | `WebBrowser` | Web applications, SPAs |
| `Agent` | `#6b21a8` | `#ffffff` | `Box` | LLM agents, autonomous processors (L3) |
| `Pipeline` | `#059669` | `#ffffff` | `Box` | Data pipelines, ETL processors (L3) |

### Audience Classification Tags (No Visual Style)

These tags control view filtering, not visual appearance:

| Tag | Meaning | View Inclusion |
|-----|---------|----------------|
| `Public` | Safe for stakeholder consumption | Public + Internal views |
| `Internal` | Contains implementation detail | Internal views only |
| `IP` | Contains intellectual property | Internal views only |

Every element MUST have at least one audience tag in addition to its functional tag. Example: `"Service,Internal"` or `"ControlPlane,Public"`.

### Custom Tags

Projects may define additional tags. Each custom tag MUST have a corresponding entry in the `styles` block. Undeclared tags are a review failure.

---

## 4. RELATIONSHIP STYLE

### Description Format

Relationship descriptions use active voice, present tense:
- "Emits change event intent" (not "Change event is emitted")
- "Commands ingestion execution" (not "Ingestion is commanded")
- "Requests session token" (not "Session token is requested by")

### Technology Format

Specify the actual protocol/transport, not generic terms:
- "HTTPS/REST", "gRPC", "WSS", "BSON/Async", "Change Stream Sub"
- Avoid: "API call", "network", "sends data"

---

## 5. GROUP STRATEGY

### Nesting Rules

1. **Top-level groups** correspond to architectural layers (see `dac-architecture.md` Section 3)
2. **Containers within groups** are listed in dependency order (upstream first)
3. **No empty groups** — if a layer has no containers, omit the group

### Group Declaration

```
group "Layer Name" {
    containerA = container "Display Name" "Description" "Technology" "Tag,AudienceTag"
    containerB = container "Display Name" "Description" "Technology" "Tag,AudienceTag"
}
```

---

## 6. DSL FORMATTING

### Indentation

- 4 spaces per level (no tabs)
- `workspace` at level 0
- `model` / `views` at level 1
- `group` / `container` / view blocks at level 2
- Components / relationships / includes at level 3 (inside containers or groups)

### Comments

Use `#` for section headers within the DSL. Group related elements with comment blocks:

```
# --- 1. Internal Decoupled Services ---
group "Internal Services" { ... }

# --- 2. The Signaling Layer (Event Bus) ---
group "Signaling Layer" { ... }
```

### Relationship Sections

Separate relationship blocks by flow type with comment headers:

```
# ==========================================
# RELATIONSHIPS (The Physics of the System)
# ==========================================

# Internal Signaling Flow (Decoupled via Event Bus)
changeDetect -> eventBus "Emits change event intent" "BSON/Async"

# Control Plane Programming the Data Plane
controlCenter -> ingestService "Commands ingestion execution" "gRPC"
```

---

## 7. THEME

All workspaces include the default Structurizr theme, declared directly inside the `views` block:

```
views {
    ...
    theme https://static.structurizr.com/themes/default/theme.json
    styles { ... }
}
```

> **DSL Grammar Note:** `theme` is a direct child of `views`, not wrapped in a `configuration` block. The `configuration` block is a sibling of `views` at the `workspace` level and serves a different purpose (workspace-level settings). See the [official Structurizr DSL reference](https://docs.structurizr.com/dsl/language).

Projects may add additional themes (e.g., a custom branded theme) but MUST NOT remove the default theme.

---

## 8. VIEW NAMING CONVENTION

### D4 Layer Prefix

All view keys MUST use the D4 layer prefix to identify their abstraction level:

| Prefix | Layer | Example |
|--------|-------|---------|
| `L1_` | System Context | `L1_ExampleApp_Context` |
| `L2_` | Architecture | `L2_ExampleApp_Architecture_Public`, `L2_ExampleApp_Architecture_Internal` |
| `L3_` | Service Components | `L3_Example_Backend_Components` |
| `L4_` | Code/Dependency | `L4_Example_Backend_Dependencies` |

### Audience Suffix

Views targeting specific audiences use a suffix:

| Suffix | Audience | Deployment Target |
|--------|----------|-------------------|
| `_Public` | Stakeholders, external consumers | Public Structurizr instance |
| `_Internal` | Developers, architecture team | Internal Structurizr instance |
| `_Context` | All audiences (L1 views) | Both instances |
| *(no suffix)* | Default: internal only | Internal Structurizr instance |

### View Key Format

```
L{layer}_{SystemOrServiceName}_{ViewType}[_{Audience}]
```

Examples:
- `L1_ExampleApp_Context` — L1 system context, all audiences
- `L2_ExampleApp_Architecture_Public` — L2 architecture, public view
- `L2_ExampleApp_Architecture_Internal` — L2 architecture, full dev view
- `L3_Example_Backend_Components` — L3 service internals, dev only

---

## 9. NESTED COMPONENT STYLING (Layer 3)

### Shape Hierarchy

L3 component views use a distinct shape hierarchy to differentiate containers from their nested components:

| Element | Shape | Size | Usage |
|---------|-------|------|-------|
| Container (parent) | `RoundedBox` | Standard | The service boundary being decomposed |
| Component (child) | `Box` | Smaller | Internal modules, agents, pipelines |

### Component Tag Styling

Components use functional sub-tags for visual differentiation:

| Component Tag | Background | Shape | Usage |
|---------------|-----------|-------|-------|
| `Agent` | `#6b21a8` | `Box` | LLM agents, autonomous processors |
| `Pipeline` | `#059669` | `Box` | Data pipelines, ETL, transformers |
| `Service` | `#438dd5` | `Box` | Internal sub-services, handlers |

### Internal Relationship Rules

- Components within the same container use **direct arrows** (no Event Bus mediation)
- Cross-container component relationships route through the parent container's external interface
- Arrow descriptions follow the same active-voice rule as container relationships

---

## 10. MANDATORY LEGEND BLOCK

Every L3 (Component) view MUST include a legend explaining arrow semantics. The legend is declared as a `description` property on the view or as a comment block.

### Required Arrow Types in Legend

| Arrow Style | Meaning | Example |
|-------------|---------|---------|
| Solid line | Synchronous call | `"Calls"`, `"Queries"` |
| Dashed line | Asynchronous / event-driven | `"Emits event"`, `"Publishes"` |
| Dotted line | Data flow / pipeline | `"Pipes data"`, `"Streams"` |

### Legend Template

```
# LEGEND
# ------
# Solid arrow  = Synchronous call (request/response)
# Dashed arrow = Asynchronous event (fire-and-forget or pub/sub)
# Dotted arrow = Data pipeline flow (batch or stream)
#
# Tag colors:
#   Purple (Agent)   = LLM-powered autonomous processor
#   Green (Pipeline)  = Data pipeline or ETL
#   Blue (Service)    = Internal handler or sub-service
```

L2 and L1 views do not require legends (arrow semantics are described in relationship annotations).

---

## 11. ICON LIBRARY

### Default Theme

All workspaces use the Structurizr default theme as a base (inside `views`):

```
theme https://static.structurizr.com/themes/default/theme.json
```

### Custom theme (optional)

Projects may extend with a custom theme JSON for consistent iconography:

```
theme https://static.structurizr.com/themes/default/theme.json
theme [CUSTOM_THEME_URL]
```

The custom theme defines icons for application-specific element types (agents, pipelines, control plane services). The theme file is maintained in your infrastructure repo and referenced by URL.

### Icon Assignment Rules

- Icons are assigned via tags in the `styles` block
- Each functional tag (ControlPlane, DataPlane, Agent, etc.) MAY have an associated icon
- Icons are informational — they augment, not replace, the shape and color system
- Icon availability depends on the rendering target (Structurizr Lite supports SVG icons)

---

## 12. ENFORCEMENT

| Rule | Enforced By | Gate |
|------|-------------|------|
| `autoLayout tb` with rank/node params present | Review Agent | WARN if missing |
| Group declaration order matches tier hierarchy (T1-T5) | Review Agent | WARN if misordered |
| All tags have styles | Review Agent | REJECT if undeclared tag |
| camelCase identifiers | Review Agent | WARN on violation |
| Active voice relationships | Review Agent | WARN on passive voice |
| No empty groups | Review Agent | WARN if found |
| 4-space indentation | Validate DSL tool | WARN on tab or wrong indent |
| Default theme included | Review Agent | WARN if missing |
| D4 view naming prefix (`L1_`/`L2_`/`L3_`/`L4_`) | Review Agent | REJECT if missing |
| Audience tag on every element | Review Agent | REJECT if missing |
| Legend present on L3 views | Review Agent | REJECT if missing |
| IP-tagged elements excluded from `_Public` views | Review Agent | REJECT if exposed |
| Component shape hierarchy (Box for components) | Review Agent | WARN if wrong shape |
| Audience suffix on view keys | Review Agent | WARN if ambiguous |
