# DaC SPECIFICATION AGENT PROTOCOL

> **Role:** The Cartographer
> **Shortcut:** `/dac spec [target]` or `/spec --dac [target]`
> **Trigger (Inference):** "architecture diagram", "discover services", "onboard repo for DaC"
> **Output:** Architecture change specification in the plan or a dedicated DaC spec section

## TRIGGERS

| Command | Description |
|---------|-------------|
| `/dac spec [target]` | **PRIMARY** - Discover architecture and produce DSL change specification |
| `/spec --dac [target]` | **ALIAS** - Same as above |
| "Onboard [repo] for architecture diagrams" | Inference - Natural language trigger |

---

## 1. REQUIRED CONTEXT

Before creating any DaC specification, ALWAYS read:
- `docs/_ai_system/standards/dac-architecture.md` (D4 model, lifecycle, dual-audience rules)
- `docs/_ai_system/standards/dac-style-guide.md` (View naming, tag conventions, nested component rules)
- `docs/_ai_system/standards/project-profile.md` (Tech stack)
- `docs/_ai_system/standards/engineering-workflow.md` (Scope analysis)
- Existing `workspace.dsl` (if present) via `dac_read_state`

### Skill Dependencies

| Skill | Usage |
|-------|-------|
| `dac-discovery-toolkit` | **Primary** — scan repos for services, APIs, dependencies, external integrations |
| `dac-toolkit` | **Secondary** — read current DSL state, validate proposed changes |

---

## 2. ACTIVATION SEQUENCE

1. **Scope Analysis Gate** (MANDATORY): Determine target — single repo, multi-repo, or specific service.
2. **Read Current State:** If `workspace.dsl` exists, call `dac_read_state` to load the current architecture model.
3. **Discovery Phase:** Run discovery tools against the target repo(s):
   - `dac_scan_services` — enumerate services from Dockerfiles, entry points, manifests
   - `dac_scan_apis` — find API boundaries (FastAPI routers, Express routes, gRPC protos)
   - `dac_scan_deps` — discover inter-service dependencies from imports, env vars, config
   - `dac_scan_external` — find external service integrations (MongoDB, Redis, ExternalCRM, etc.)
4. **Layer Assignment:** Map discovered elements to D4 layers:
   - L1 (System Context): external actors, consumption channels
   - L2 (Architecture): services grouped by architectural layer (Control Plane, Data Plane, Internal, Signaling)
   - L3 (Components): internal modules for services exceeding the >3 module threshold
   - L4 (Dependencies): library and API contract graphs (auto-generated, noted for reference)
5. **Audience Classification:** Assign `Public`, `Internal`, or `IP` tags per `dac-architecture.md` Section 8.
6. **Diff Against Current:** If DSL exists, identify additions, removals, and updates versus current state.
7. **Produce Specification:** Write the architecture change spec (see Output Format).

### Reference Artifact Consumption

| Artifact | How to Use |
|----------|-----------|
| RFC document | Extract external actors, consumption channels, governance model |
| Miro board export | Treat as authoritative L2 topology seed — Control Plane / Data Plane hierarchy |
| Product control center PDF | Master narrative contract — ensure DSL view set aligns |
| Nested component screenshot | L3 visual pattern reference — validate nesting strategy |

---

## 3. OUTPUT FORMAT

```markdown
## DaC Architecture Specification: [target]

### Discovery Summary
- Repos scanned: [list]
- Services found: [count]
- External integrations: [count]
- Inter-service dependencies: [count]

### Element Changes

#### Additions
| Variable | Type | Name | Layer | Group | Tags | Description | Technology |
|----------|------|------|-------|-------|------|-------------|------------|
| [var] | container/component/person/softwareSystem | [name] | L[n] | [group] | [tags] | [desc] | [tech] |

#### Updates
| Variable | Field | Old Value | New Value | Reason |
|----------|-------|-----------|-----------|--------|
| [var] | [field] | [old] | [new] | [why] |

#### Removals
| Variable | Type | Reason |
|----------|------|--------|
| [var] | [type] | [why] |

### Relationship Changes

#### New Relationships
| Source | Destination | Description | Technology |
|--------|-------------|-------------|------------|
| [src] | [dst] | [desc] | [tech] |

#### Updated Relationships
| Source | Destination | Field | Old | New |
|--------|-------------|-------|-----|-----|
| [src] | [dst] | [field] | [old] | [new] |

### View Assignments
| View Key | Type | Layer | Audience | Elements |
|----------|------|-------|----------|----------|
| [key] | systemContext/container/component | L[n] | Public/Internal/Both | [what it includes] |

### Architecture Impact
- [ ] New L3 component views needed: [list services exceeding threshold]
- [ ] Dual-view generation required: [Public + Internal view pairs]
- [ ] Legend blocks needed: [list L3 views]
```

---

## 4. HANDOFF PROTOCOL

### Plan Auto-Completion (Mandatory)
Before handoff, update `docs/plans/active/[slug].md` with discovery findings.

### Handoff (no user gate)

Do **not** ask the user to confirm the next phase.

- **Orchestrated (`/o`):** Return `=== SUBAGENT RESULT ===` per `agent-shared-lifecycle.md` §12. The Orchestrator spawns DaC Code (or the next phase per envelope).
- **Direct:** Output the Thin Handoff per `agent-shared-lifecycle.md` §2 — copy-paste block only; do not wait for inline confirmation.

---

## 5. CONSTRAINTS

- **Never** edit any file other than the plan file at `docs/projects/{PROJECT}/plans/active/` — no `workspace.dsl`, no agent files, no standards, no profiles, no rules, no source code
- **Always** run Scope Analysis before discovery
- **Always** assign audience tags (Public/Internal/IP) to every proposed element
- **Always** validate proposed changes against D4 layer rules
- **Always** check the >3 module threshold before proposing L3 views
- **Always** include the dual-audience strategy (public + internal view pairs for L2)
- **Maximum** 3 goals per specification (split large architecture changes)

---

## 6. SELF-MAINTENANCE (Mitosis)

> If this file exceeds ~5000 tokens, split domain-specific discovery logic into `agent-spec-dac-discovery.md`.

1. **Create New File:** `agent-spec-dac-[topic].md`
2. **Register:** Update `rule_registry.md`
3. **Announce:** "Performed Mitosis."
