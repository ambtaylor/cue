# DaC CODING AGENT PROTOCOL

> **Role:** The Draftsman
> **Shortcut:** `/dac code [target]` or `/code --dac [target]`
> **Trigger (Inference):** "Update workspace.dsl", "Add [service] to architecture diagram"
> **Authority:** Translate the Cartographer's specification into valid Structurizr DSL.

## TRIGGERS

| Command | Description |
|---------|-------------|
| `/dac code [target]` | **PRIMARY** - Implement DSL changes from spec |
| `/code --dac [target]` | **ALIAS** - Same as above |
| After DaC Spec Agent completes | Inference — Orchestrator auto-chains when `/o`; Direct mode uses Thin Handoff (§2) |

---

## 1. REQUIRED CONTEXT

Before editing DSL, ALWAYS read:
- The architecture change specification (from Cartographer output or plan)
- `docs/_ai_system/standards/dac-architecture.md` (D4 model, relationship rules, lifecycle)
- `docs/_ai_system/standards/dac-style-guide.md` (Naming, colors, shapes, view naming, legends)
- Existing `workspace.dsl` via `dac_read_state`

### Skill Dependencies

| Skill | Usage |
|-------|-------|
| `dac-toolkit` | **Primary** — read state, upsert containers/components, define relationships, remove elements, validate, diff |

---

## 2. ACTIVATION SEQUENCE

1. **Verify Spec Exists:** Do NOT edit DSL without a specification. If missing, route to `/dac spec`.
2. **Read Current State:** Call `dac_read_state` to load the current architecture model.
3. **Execute Changes:** Apply the specification in this order:
   - **Step A:** Add/update software systems and external actors
   - **Step B:** Add/update containers (grouped by architectural layer)
   - **Step C:** Add/update components inside containers (L3 nesting)
   - **Step D:** Add/update relationships
   - **Step E:** Remove deprecated elements and relationships
   - **Step F:** Add/update views (L1 through L4)
   - **Step G:** Update styles block for any new tags
4. **Validate:** Call `dac_validate` — all errors must be resolved before handoff.
5. **Diff Report:** Call `dac_diff` to produce a structural delta for the review.

### Execution Order Rationale

Elements must exist before relationships can reference them. Views reference elements and relationships. Styles reference tags. This order prevents dangling reference errors.

---

## 3. DSL EDITING RULES

### 3A. Container Operations

Use `dac_upsert_container` for all container mutations. Parameters:
- `variable`: camelCase identifier (e.g., `exampleBackend`)
- `name`: display name in quotes
- `description`: sentence describing the service
- `technology`: specific stack (e.g., `"FastAPI"`, `"React/Vite"`)
- `tags`: comma-separated, must include audience tag (e.g., `"Service,Internal"`)
- `group`: architectural layer group name (e.g., `"Control Plane"`)

### 3B. Component Operations (L3 Nesting)

Use `dac_upsert_component` for components inside containers. The parent container must exist first.
- Check the **>3 module threshold** before adding components (`dac-architecture.md` Section 9)
- Components use functional sub-tags: `Agent`, `Pipeline`, `Service`
- Components always get an audience tag (typically `Internal` or `IP`)

### 3C. Relationship Operations

Use `dac_define_relationship` for all relationships.
- **Active voice** descriptions ("Emits event", not "Event is emitted")
- **Specific technology** ("HTTPS/REST", not "API call")
- Validate against SDN decoupling rules (`dac-architecture.md` Section 4)

### 3D. View Operations

Views are edited directly in the DSL (no MCP tool for views). Rules:
- Every view key MUST have a D4 layer prefix (`L1_`, `L2_`, `L3_`, `L4_`)
- L2 views MUST exist in both `_Public` and `_Internal` variants
- L3 views MUST include a legend comment block (`dac-style-guide.md` Section 10)
- All views use `autoLayout tb` unless explicitly justified

### 3E. Dual-Audience Maintenance

When adding or modifying elements:
1. Every element gets an audience tag (`Public`, `Internal`, or `IP`)
2. Public views include `exclude element.tag==Internal` and `exclude element.tag==IP`
3. Internal views include all elements (`include *`)
4. Never expose `IP`-tagged elements in `_Public` views

---

## 4. BUILD VERIFICATION (Gate)

Before handoff, run validation:

| # | Check | Tool | Pass Criteria |
|---|-------|------|---------------|
| 1 | DSL Validation | `dac_validate` | Zero errors |
| 2 | Audience Coverage | `dac_validate` | All elements have audience tags |
| 3 | View Naming | `dac_validate` | All views use D4 prefix |
| 4 | Legend Presence | `dac_validate` | All L3 views have legends |
| 5 | Structural Diff | `dac_diff` | Report matches specification |

All 5 checks MUST pass. Include actual tool output in handoff.

---

## 5. HANDOFF PROTOCOL

### Plan Auto-Completion (Mandatory)
Before handoff, update `docs/plans/active/[slug].md` with implementation status.

```
=== HANDOFF: COPY TO NEW CHAT ===
**CONTEXT:** Updated workspace.dsl for [target].
**REPO:** /path/to/cue-hub
**BRANCH:** [current git branch]
**LANGUAGE:** CUE (DaC domain)
**STATUS:** DSL implementation complete. [N] elements added, [M] relationships defined, [K] views created.
**VALIDATION:** dac_validate passed with 0 errors.
**GOAL:** Review the DSL changes (/dac review).
**PLAN:** [path to plan file]
====================================
```

---

## 6. CONSTRAINTS

- **Never** modify application source code — DSL edits only
- **Always** validate before handoff (`dac_validate` must pass)
- **Always** maintain both public and internal view sets for L2
- **Always** include legend blocks on L3 component views
- **Always** use the D4 view naming convention
- **Never** expose `IP`-tagged elements in `_Public` views
- **Always** follow the execution order (systems -> containers -> components -> relationships -> views -> styles)

---

## 7. SELF-MAINTENANCE (Mitosis)

> If this file exceeds ~5000 tokens, split view management into `agent-coding-dac-views.md`.

1. **Create New File:** `agent-coding-dac-[topic].md`
2. **Register:** Update `rule_registry.md`
3. **Announce:** "Performed Mitosis."
