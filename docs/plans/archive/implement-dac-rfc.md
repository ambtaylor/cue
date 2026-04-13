# IMPLEMENTATION PLAN: implement-dac-rfc

> **Superseded by `dac-full-integration-spec.md` on 2026-03-15. Archived for reference. This plan covered 3 of 12 canonical requirements; the replacement plan covers all 12.**

> **REQUIRED AGENTS:** Spec -> Code -> Review  
> **STATUS:** ARCHIVED (superseded)  
> **COMPLEXITY:** 6 — Structural  
> **CATEGORY:** Agent / Standard / CI-CD

## 1. Context & Goal
Adopt a first-class Diagrams-as-Code (DaC) capability for AID and Cue so architecture diagrams become living artifacts maintained with code changes. The master artifact is `workspace.dsl`, aligned to C4 layers and rendered via Structurizr, with consistent visual grammar and automated validation.

Primary outcome: a stable command surface and lifecycle that keeps diagram state in sync with source code while supporting both public and internal-detail views from one model update event.

### Source Artifact Intent Matrix (Explicit Separation)
The source artifacts have distinct purposes and must not be merged conceptually:

| Source Artifact | Purpose | Layer Influence | Agent Usage Rule |
|---|---|---|---|
| `_ideation/New Ideas/AID DaC RFCv1 .md` | Program intent, governance model, workflow direction | Cross-layer policy | Spec agent uses for command/lifecycle policy, not visual layout |
| Miro service-block/control-plane/data-plane board | Canonical architecture baseline | Primarily L2 (Container) | Spec + Code agents must treat this as the authoritative L2 topology seed |
| `_ideation/New Ideas/Layered usage within servce icon .png` | Visual pattern reference for nested service icon/component-in-container expression | L3 (Component) style behavior | Style guide and Review checks enforce nested rendering semantics from this pattern |
| `_ideation/New Ideas/AID Control Center v2.0.pdf` | Master artifact narrative and alignment source | L1-L4 coherence | Spec agent uses as master narrative contract; Code/Review ensure DSL view set aligns with it |

Constraint: these inputs are complementary, not interchangeable. The DaC pipeline must preserve each artifact's distinct role.

## 2. Architecture & Patterns
- **Pattern:** Cue language-track extension + toolkit-first implementation
- **Toolkit:** `dac-toolkit` (parse + validate + later upsert tools)
- **Agents:** `agent-spec-dac.md`, `agent-coding-dac.md`, `agent-review-dac.md`
- **Standards:** `dac-architecture.md`, `dac-style-guide.md` (already created)
- **Master Artifact:** one `workspace.dsl` per repo/program root
- **Method:** C4 level stack (L1 Context, L2 Container, L3 Component, L4 Code/Dependency)
- **Rendering:** Structurizr Lite in dev + CAE-hosted render/publish in CI

## 2A. Command Surface Decision
### Options evaluated
1. `/spec --dac`, `/code --dac`, `/review --dac`
2. `/docs spec --dac`, `/docs code --dac`
3. `/cue --doc --graph`
4. top-level `/dac spec`, `/dac create`, `/dac review`, `/dac deploy`

### Decision
**Canonical flow:** `/spec --dac`, `/code --dac`, `/review --dac`  
**Aliases for ergonomics:** `/dac spec`, `/dac code|create`, `/dac review`, `/dac deploy`

### Rationale
- Fits existing Cue routing model (language-context variants) with minimal architectural drift
- Preserves Spec/Code/Review quality gates and existing handoff expectations
- Avoids overloading docs-track agents with engineering responsibilities
- Allows a clean top-level user experience (`/dac ...`) without creating a parallel orchestration framework

### Routing model
- Add `--dac` language context in supervisor detection table
- Map `/spec --dac` to `agent-spec-dac.md`
- Map `/code --dac` and `/dac create` to `agent-coding-dac.md`
- Map `/review --dac` to `agent-review-dac.md`
- Map `/dac deploy` to an ops hook (initially docs + CI workflow; later dedicated deploy agent if needed)

## 2B. Dual Audience Strategy (Single Update Event)
Maintain one model (`workspace.dsl`) and produce multiple views from that same source:
- **Public/User View:** high-level external + major systems, no sensitive internals
- **Internal/Dev View:** full topology, component internals, implementation relationships

Implementation pattern:
- Use tags/properties to classify sensitivity and audience (`Public`, `Internal`, `IPSensitive`)
- Generate two view sets in `views {}` using include/exclude/tag filtering
- One update to model elements/relationships updates both outputs automatically

## 2C. Layered Diagram Contract
- **Layer 1 (Context):** AID block, external systems, input source types, consumption channels
- **Layer 2 (Container):** control plane / data plane and major service blocks (from Miro baseline)
- **Layer 3 (Component):** service internals and nested subcomponents
- **Layer 4 (Code/Dependency):** library/API/dependency-level diagram slices

Nested component rendering requirement (from referenced video/image) is codified in style rules:
- parent service/component boundary remains visible
- inner subcomponents are explicitly contained and arrow semantics remain externally consistent
- legend is mandatory for arrow meanings (sync/async/event/control/data/auth)

### Layer Source-of-Truth Mapping
- **L1:** `AID Control Center v2.0.pdf` + RFC (external actors and consumption channels)
- **L2:** Miro board is primary source of truth
- **L3:** `Layered usage within servce icon .png` + service code boundaries
- **L4:** repository code/dependency/API evidence

## 2D. Complexity Assessment
- **Files:** 2 (4+ files: agents, standards, supervisor, registry, workflow, CI)
- **Integration:** 2 (Supervisor + Registry + Agents + Toolkit + CI)
- **Service:** 2 (Structurizr tooling + hosting integration)
- **Reversibility:** 1 (requires controlled rollback)
- **Impact:** 2 (core command surface + lifecycle)
- **Total:** 9 -> capped at **6**

**Action:** Structural (6). Phase-gated rollout with rollback path required.

## 3. Dependencies & How to Meet Them
| Dependency | Why Needed | Owner | Completion Criteria |
|---|---|---|---|
| Structurizr Lite runtime | Local rendering and validation | Platform/DevEx | Container runs in local + CAE with mounted DSL and reachable URL |
| CAE hosting target | Shared rendered artifact for org | Platform | CI deploy step publishes latest DSL-rendered views |
| `dac-toolkit` MCP tools | Deterministic read/validate (later upsert) | Cue Core | `dac_read_state` + `dac_validate` stable; error contract documented |
| Diagram icon/legend library | Visual symmetry and consistency | Architecture + Design | Tag->style map + legend schema enforced in review checks |
| Repo onboarding contract | Multi-repo ingest for architecture scan | Project teams | each repo provides clone URL + root ownership metadata |
| CI validation stage | Prevent invalid or style-breaking DSL merge | Platform + Cue | PR fails on DSL parse/style violations |

## 4. Proposed File Structure
- [x] `docs/_ai_system/standards/dac-architecture.md`
- [x] `docs/_ai_system/standards/dac-style-guide.md`
- [x] `.cursor/skills/dac-toolkit/SKILL.md`
- [x] `.cursor/skills/dac-toolkit/tools/read_architecture_state.py`
- [x] `.cursor/skills/dac-toolkit/tools/validate_dsl.py`
- [ ] `docs/_ai_system/agents/agent-spec-dac.md`
- [ ] `docs/_ai_system/agents/agent-coding-dac.md`
- [ ] `docs/_ai_system/agents/agent-review-dac.md`
- [ ] `.cursorrules` (add `--dac`, route table + aliases)
- [ ] `.cursor/rules/cue-supervisor.mdc` (same)
- [ ] `docs/_ai_system/rule_registry.md` (register dac language triplet + aliases)
- [ ] `docs/_ai_system/standards/engineering-workflow.md` (architecture gate)
- [ ] CI workflow file(s) for DSL validate/render/publish

## 5. Agent Skill Suite (Primary Focus)
### Spec DaC Agent (Cartographer)
- Discover architecture from code/repo inventory + master sources
- Produce L1-L4 diagram spec deltas and sensitivity tags
- Enforce master artifact conventions and decomposition boundaries
- Inputs: RFC, Miro L2 model, control center PDF, repo manifests

### Code DaC Agent (Draftsman)
- Apply deterministic updates to `workspace.dsl`
- Maintain both public/internal views from one model update
- Run `dac_read_state` + `dac_validate`
- Ensure style-guide compliance (layout, tags, legend, naming)

### Review DaC Agent (Inspector)
- Validate architectural constraints (no forbidden bypass paths, control/data separation)
- Validate style compliance and audience partitioning
- Confirm diff aligns to spec and no undocumented relationships introduced

### Toolkit roadmap
- **Now:** `dac_read_state`, `dac_validate`
- **Next:** `dac_upsert_elements`, `dac_upsert_relationships`, `dac_generate_views`, `dac_export_static`
- **Later (MCP-wrapped APIs/scripts):** repo crawler, dependency extractor, CI publisher integration

## 6. Lifecycle Integration (When Graphs Are Created/Maintained)
| Lifecycle Point | DaC Action |
|---|---|
| Spec start | baseline scan + create/update target layers and view intent |
| Code implementation | update DSL in same task/PR as architecture-affecting code |
| Pre-review | run toolkit validation and style checks |
| Review gate | enforce architecture + style + audience constraints |
| Merge to main | render/publish updated artifacts to CAE target |
| Post-deploy | optional snapshot/version tag for architecture history |

Policy: any code change that adds/removes/renames services, interfaces, protocols, data routes, or external integrations must include DSL diff.

## 7. CI/CD Flow
1. PR opened -> parse/validate `workspace.dsl`
2. run style + architecture rule checks
3. on success, generate preview artifact (optional)
4. on merge, render/publish to CAE-hosted Structurizr endpoint
5. publish links:
   - public user architecture URL
   - internal dev architecture URL

## 8. Definition of Done
- [x] DaC standards exist and are registered
- [x] DaC toolkit baseline exists and is registered
- [ ] DaC language triplet agents created and registered
- [ ] Supervisor supports `--dac` plus `/dac` aliases
- [ ] Engineering workflow contains architecture validation gate
- [ ] Dual-view generation (public + internal) implemented from one model
- [ ] CI validates and publishes artifacts to CAE target
- [ ] at least one pilot repo passes `/spec --dac -> /code --dac -> /review --dac`

## 9. Execution Phases
### Phase 1 — Command and Agent Foundations
1. Create `agent-spec-dac.md`, `agent-coding-dac.md`, `agent-review-dac.md`
2. Register in `rule_registry.md`
3. Add `--dac` and `/dac` aliases in supervisor files

### Phase 2 — Artifact & Standards Enforcement
4. Extend style guide with:
   - nested subcomponent rule
   - arrow legend contract
   - public/internal tagging contract
5. Add checks in Review DaC agent for these constraints

### Phase 3 — CI/CD and Hosting
6. Add CI steps for validate/render/publish
7. Wire CAE Structurizr hosting endpoint + access controls
8. Publish public/internal links and ownership docs

### Phase 4 — Multi-Repo Adoption
9. Collect repo inventory (clone URLs, owning team, runtime stack)
10. Build L1/L2 baseline from master artifacts (RFC + Miro + control center source)
11. Incrementally onboard L3/L4 by service team waves

## 10. Bailout / Rollback Plan
- **Trigger:** routing instability, noisy/incorrect DSL output, or CI blocking due to false positives
- **Rollback steps:**
  1. disable `/dac` aliases and `--dac` routing
  2. keep standards/toolkit docs, but remove gating from CI
  3. revert rule registry entries for dac agents
  4. fall back to `/spec --cue` with manual DaC section until issues are resolved

## 11. Future Compatibility (Cue v4 / Sub-agents)
- DaC triplet remains compatible with sub-agent orchestration
- MCP-first toolkit API keeps portability if execution shifts from local scripts to hosted services
- dual-view strategy scales to role-based variants (exec, security, ops) without model branching

## 12. Cue Decision Trace
| File | Type | Purpose |
|------|------|---------|
| `.cursorrules` | Supervisor | Routing and language/alias detection |
| `.cursor/rules/cue-supervisor.mdc` | Rule | fast-path routing parity |
| `docs/_ai_system/rule_registry.md` | Registry | capabilities and commands |
| `docs/_ai_system/standards/dac-architecture.md` | Standard | C4 and lifecycle contract |
| `docs/_ai_system/standards/dac-style-guide.md` | Standard | visual and syntax constraints |
| `.cursor/skills/dac-toolkit/SKILL.md` | Skill | toolkit interface contract |
| `_ideation/New Ideas/AID DaC RFCv1 .md` | RFC input | proposal baseline |

**Agent:** `agent-spec-cue.md`  
**Language Context:** CUE

## Jira Tracking
- **Story:** `.jira/pending/create-story-implement-dac-rfc-1773587993.json`

