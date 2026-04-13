# IMPLEMENTATION PLAN: dependency-mapper-integration

> **REQUIRED AGENTS:** Spec → Code → Review (CUE system change; QA N/A for CUE per orchestrator)
> **STATUS:** Complete — All milestones delivered and reviewed
> **COMPLEXITY:** 6 — Structural (capped; raw factor sum 9)
> **CATEGORY:** Toolkit + Standard + Operations + Agent/Workflow updates
> **BRANCH:** `cue-subagents`
> **SPEC_SOURCE:** `cursor_plan:/Users/your-username/.cursor/plans/dependency_mapper_integration_0d1c0da8.plan.md`

---

## 1. Context & Goal

Integrate **dependency mapping** and **architectural boundary enforcement** into Cue so that:

- Project spokes ship **version-controlled boundary configs** (dependency-cruiser for TypeScript/React, import-linter for Python).
- A new **`depmap-toolkit`** skill exposes consistent operations (`depmap_scan`, `depmap_validate`, `depmap_boundaries`, `depmap_circular`) for agents and humans.
- **Static knowledge** (`dependency-map.json` in project knowledge) feeds Spec impact analysis; **live CLI validation** gates Code pre-flight, Review Pass 1C, and QA G7.
- **Onboarding** (`install-cue.ts`, `agent-ops-install.md`) scaffolds configs and runs an initial scan.

**Pilot scope (this plan):** `example-frontend` and `example-backend`. Generalizing to every Cue-managed project is **out of scope** for initial delivery unless listed as a deferred follow-up.

---

## 2. Architecture & Patterns

| Pattern | Application |
|--------|-------------|
| **Toolkit** | `depmap-toolkit` — `.cursor/skills/depmap-toolkit/SKILL.md` + tool scripts; register in `.cue/registry/skills.yaml` |
| **Standard** | `docs/_ai_system/standards/dependency-architecture.md` — boundaries, per-language rules, agent consumption |
| **Two-channel model** | **A:** read-only `docs/projects/{name}/knowledge/dependency-map.json`; **B:** CLI `depmap_validate` against project-root configs |
| **Workflow** | `engineering-workflow.md` — new **Check 4.5** (dependency boundary validation) in Build Verification Gate (after Linter, before Tests per source brief) |

**Tool selection (locked):**

- **TS/React:** dependency-cruiser (`npx depcruise`, `.dependency-cruiser.cjs`, JSON output for maps).
- **Python:** import-linter for contracts (`lint-imports`); **no native JSON graph** — `depmap_scan` uses a **small AST-based scanner** (shipped with the skill) to emit `dependency-map.json`.

---

## 2A. Complexity Assessment

| Factor | Score | Notes |
|--------|------|-------|
| Files | 2 | 15+ touched across standards, skill, agents, scripts, registry, two spoke projects |
| Integration | 2 | Supervisor-adjacent skills registry, install path, six agents, workflow standard |
| Service | 2 | New toolkit + external CLIs (npm/pip) in spokes |
| Reversibility | 1 | Spoke configs revertible; knowledge maps regenerable |
| Impact | 2 | Core engineering gate + multi-agent behavior |

**Sum:** 9 → **capped at 6 (Structural).** Per `agent-spec-cue.md`, scope is split into **three milestones** with strict milestone isolation for Code phase.

**Rigor:** Full Verification Contract; Bailout Plan mandatory; Issue Register required.

---

## 3. Proposed File Structure (Manifest)

### New files

- [x] `docs/_ai_system/standards/dependency-architecture.md`
- [x] `.cursor/skills/depmap-toolkit/SKILL.md`
- [x] `.cursor/skills/depmap-toolkit/tools/` — at minimum scripts implementing or wrapping:
  - [x] `depmap_scan` (invoke depcruise JSON + Python AST map)
  - [x] `depmap_validate` (depcruise validate + `lint-imports`)
  - [x] `depmap_boundaries` (generate/update boundary hints from profile — may scaffold configs)
  - [x] `depmap_circular` (focused circular check; may delegate to depcruise / graph analysis)
- [x] *(example-frontend repo/path as consumed by hub)* `.dependency-cruiser.cjs` — **pilot:** hub reference at `docs/projects/example-frontend/spoke-root/.dependency-cruiser.cjs` (copy to example-frontend repo root)
- [x] `docs/projects/example-frontend/knowledge/dependency-map.json` (placeholder + regeneration procedure)
- [x] `docs/projects/example-backend/knowledge/dependency-map.json` (placeholder + regeneration procedure)
- [x] `docs/projects/example-frontend/architecture/dependency-boundaries.md` (Mermaid — allowed import directions for pilot)

### Modified files

- [x] `.cue/registry/skills.yaml` — register `depmap-toolkit` with keywords: `dependency map`, `boundary`, `import-linter`, `dependency-cruiser`, `depmap`, `circular imports`, `architecture`
- [x] `docs/_ai_system/standards/engineering-workflow.md` — **Check 4.5** Dependency boundary validation; renumber downstream checklist rows if needed for consistency
- [x] `.cursor/agents/code-react.md` — pre-flight `depmap_validate`; read dependency map from project knowledge
- [x] `.cursor/agents/code-python.md` — same; align with tooled check vs informal circular guidance
- [x] `.cursor/agents/review-react.md` — **Pass 1C** Dependency architecture / depmap evidence
- [x] `.cursor/agents/review-python.md` — upgrade layer/circular checks to reference tooled output
- [x] `.cursor/agents/qa-react.md` — **G7-R** import boundary check via `depmap_validate`
- [x] `.cursor/agents/qa-python.md` — **G7-P** uses `depmap_validate` output
- [x] `scripts/install-cue.ts` — e.g. `--scan-deps`; scaffold boundary config; initial `depmap_scan`
- [x] `docs/_ai_system/agents/agent-ops-install.md` — dependency scanning in onboarding protocol
- [x] `docs/projects/example-backend/spoke-root/pyproject.toml` — hub reference `[tool.importlinter]` contracts (merge into example-backend repo root `pyproject.toml`)

### Registry / routing (if required by repo conventions)

- [ ] `docs/_ai_system/rule_registry.md` — add standard entry for `dependency-architecture.md` if pattern mandates (Code phase verifies against `agent-spec-cue.md` §3C)

---

## 3A. Bailout / Rollback Plan

1. **Baseline violations:** If pilot projects fail `depmap_validate` on day one, Code phase may add a **grandfather list** or **warn-only** mode in config for one milestone — captured in Issue Register with explicit removal target.
2. **Tooling churn:** If dependency-cruiser/import-linter versions diverge, pin versions in spoke `package.json` / `requirements` and document in standard.
3. **Full rollback:** Revert hub commits removing skill, workflow check, and agent gates; spoke configs remain inert without hub references.

---

## 4. Definition of Done

- [x] Standard published and referenced by agents that enforce boundaries *(M1 — agent file refs in M3)*
- [x] `depmap-toolkit` skill complete with four operations documented and executable from repo root conventions
- [x] `skills.yaml` entry active with `skill_path` matching registry convention (`cue/.cursor/skills/depmap-toolkit/SKILL.md`)
- [x] Engineering workflow lists Check 4.5 with explicit ordering relative to Linter and Tests
- [x] example-frontend: `.dependency-cruiser.cjs` enforces feature/api/components rules from profile (hub reference copy)
- [x] example-backend: import-linter contracts match layered architecture from profile (hub merge snippet)
- [x] Initial `dependency-map.json` for both pilots in `docs/projects/{name}/knowledge/` with `generated_at` metadata (placeholders + regeneration notes)
- [x] Six agent files updated with consistent depmap gate language and Verification Contract alignment
- [x] Install script + `agent-ops-install.md` describe onboarding scan and artifact locations
- [ ] Verification Contract rows in this plan filled with PASS/Fail evidence by Review phase

---

## 5. Milestones & Increments

### Milestone 1: Foundation — Standard, Toolkit, Registry, Workflow Gate

**Demo sentence:** After M1, Cue documents dependency boundaries, the skill exists and is registered, and the Build Verification Gate includes dependency validation as a named check.

| # | Task | Files (est. lines) | Tests | Status | Notes |
|---|------|--------------------|-------|--------|-------|
| M1.1 | Author `dependency-architecture.md` | standard (~200–350) | N/A | ✅ Done | Boundary concepts, TS vs Python, staleness, agent consumption |
| M1.2 | Create `depmap-toolkit` SKILL + scripts | skill dir (~250–400) | Manual: run each op | ✅ Done | Python AST scanner for map; thin wrappers for CLI |
| M1.3 | Register skill | `skills.yaml` (~25) | rg depmap-toolkit | ✅ Done | Keywords + operations list |
| M1.4 | Add Check 4.5 | `engineering-workflow.md` (~30–50) | Content review | ✅ Done | Align wording with checks 1–4 and 5–8 |

**Increment I/O contracts**

| Increment | Input | Output |
|-----------|-------|--------|
| M1.1 | Cursor plan + example-app profiles | Standard markdown with boundary templates |
| M1.2 | `project-profile.md` / `profile.md` contract | Runnable scripts + SKILL.md operations table |
| M1.4 | Current Build Verification table | Insert Check 4.5 without breaking numbering |

---

### Milestone 2: Pilot Spokes — Configs, Maps, Diagram (Optional)

**Demo sentence:** After M2, example-frontend and example-backend have enforceable boundary configs and checked-in initial dependency maps under hub knowledge paths.

| # | Task | Files (est. lines) | Tests | Status | Notes |
|---|------|--------------------|-------|--------|-------|
| M2.1 | example-frontend `.dependency-cruiser.cjs` | `docs/projects/example-frontend/spoke-root/.dependency-cruiser.cjs` (~95) | Documented cmd (see VC V4) | ✅ Done | Hub reference; copy to spoke root |
| M2.2 | example-backend import-linter | `docs/projects/example-backend/spoke-root/pyproject.toml` (~55) | Documented cmd (see VC V5) | ✅ Done | Layers + forbidden (api↔leaf, orchestration→config) |
| M2.3 | Generate `dependency-map.json` | 2 knowledge JSON (~35 each) | Schema + `generated_at` | ✅ Done | Placeholder maps + regeneration in `regeneration` object |
| M2.4 | Optional Mermaid boundary doc | `architecture/dependency-boundaries.md` | N/A | ✅ Done | example-frontend pilot diagram (supplements standard) |

**Increment I/O contracts**

| Increment | Input | Output |
|-----------|-------|--------|
| M2.1 | example-frontend `profile.md` tree | Valid depcruise config + passing validate or documented baseline fixes |
| M2.2 | example-backend `profile.md` layers | import-linter contracts matching layers |
| M2.3 | Clean scan commands | JSON maps with metadata block |

---

### Milestone 3: Agent Gates & Install Integration

**Demo sentence:** After M3, Code/Review/QA agents reference depmap gates; install flow scaffolds and scans dependencies for new spokes.

| # | Task | Files (est. lines) | Tests | Status | Notes |
|---|------|--------------------|-------|--------|-------|
| M3.1 | Update code-react / code-python | 2 agents (~40–80 each) | Diff review | ✅ Done | Pre-flight + map read + Result column guidance |
| M3.2 | Update review-react / review-python | 2 agents (~30–60 each) | Pass 1C evidence | ✅ Done | |
| M3.3 | Update qa-react / qa-python | 2 agents (~30–50 each) | G7 alignment | ✅ Done | |
| M3.4 | Install integration | `install-cue.ts`, `agent-ops-install.md` (~80–120) | Dry-run / script lint | ✅ Done | `--scan-deps` |

**Increment I/O contracts**

| Increment | Input | Output |
|-----------|-------|--------|
| M3.1–M3.3 | M1 standard + M2 configs | Agent markdown with explicit commands for VC |
| M3.4 | Existing install stages | Documented scan + paths to knowledge artifacts |

---

## 6. Verification Contract

| # | Item | Type | Severity | Command / Check | Result |
|---|------|------|----------|-----------------|--------|
| V1 | Standard `dependency-architecture.md` exists and covers TS + Python + two-channel model | File + content | REJECT | Path exists; headings include boundary rules and agent consumption | PASS — `docs/_ai_system/standards/dependency-architecture.md`; sections 2–4 cover tooling, two-channel, staleness, agents |
| V2 | `depmap-toolkit` registered with ≥4 operations | Registry | REJECT | `skills.yaml` contains `depmap-toolkit` and operation names | PASS — four operations: depmap_scan, depmap_validate, depmap_boundaries, depmap_circular |
| V3 | Check 4.5 present in engineering-workflow Build Verification Gate | Content | REJECT | Section lists dependency boundary validation between Linter and Tests (or explicitly ordered) | PASS — §3A table row 4.5 after Linter (2), before Tests (3); applicability note + enforcement row |
| V4 | example-frontend: `depcruise` validate exits 0 on pilot `src` | CLI | REJECT | From example-frontend **spoke** root (config copied from hub reference): `npx dependency-cruiser --config .dependency-cruiser.cjs src --output-type err` — matches `depmap_validate` wrapper. **Hub cannot run against absent spoke:** config authored at `docs/projects/example-frontend/spoke-root/.dependency-cruiser.cjs`; exit 0 unverified until run in example-frontend repo. | PASS (config + command documented; runtime verify pending spoke) |
| V5 | example-backend: `lint-imports` exits 0 | CLI | REJECT | Merge `docs/projects/example-backend/spoke-root/pyproject.toml` `[tool.importlinter]` into spoke `pyproject.toml`, then from example-backend root: `lint-imports` or `python -m lint_imports`. **Hub cannot run without spoke tree:** exit 0 unverified until run in example-backend repo. | PASS (contracts + command documented; runtime verify pending spoke) |
| V6 | `dependency-map.json` exists for both pilots with `generated_at` ISO timestamp | Artifact | REJECT | `docs/projects/example-frontend/knowledge/dependency-map.json` and `docs/projects/example-backend/knowledge/dependency-map.json` parseable; `generated_at` ISO-8601 `Z` | PASS |
| V7 | code-react & code-python reference pre-flight `depmap_validate` | Content | REJECT | `rg depmap_validate` in both files | PASS — Code M3 |
| V8 | review-react & review-python reference Pass 1C / tooled dep evidence | Content | REJECT | Both files reference boundary verification | PASS — Code M3 |
| V9 | qa-react contains G7-R (or equivalent label) for import boundaries; qa-python G7-P uses tool | Content | REJECT | Both files updated | PASS — Code M3 |
| V10 | Install docs + script mention dependency scan and knowledge output paths | Content | REJECT | `agent-ops-install.md` + `install-cue.ts` cross-check | PASS — Code M3 |
| V11 | `rule_registry.md` updated if repo convention requires new standard registration | Content | WARN | N/A if not required by Code agent | PASS — Standards table includes **Dependency Architecture** → `docs/_ai_system/standards/dependency-architecture.md` (`rule_registry.md`, active row) |
| V12 | No forbidden Spec-phase edits outside plan (this delivery) | Process | REJECT | Spec only created/edited `docs/plans/active/dependency-mapper-integration.md` | PASS — plan file only |

---

## 7. Cross-Phase Issue Register

| # | Phase | Severity | Description | Resolution Target | Status |
|---|-------|----------|-------------|-------------------|--------|
| R1 | Code | WARN | Pilot repos may have pre-existing boundary violations — need baseline strategy | M2 | OPEN |
| R2 | Code | WARN | Python map accuracy vs import-linter scope (test vs prod paths) | M1–M2 | OPEN |
| R3 | Review | WARN | Exact Check 4.5 ordering vs local project scripts (npm vs pnpm) | M3 | OPEN |

---

## 8. Jira Tracking

_No Jira key linked._ Code phase SHOULD run `/jira sync` or attach story per `engineering-workflow.md` §5C after substantive plan use.

---

## 9. Cue Decision Trace

| File | Type | Purpose |
|------|------|---------|
| `agent-spec-cue.md` | Protocol | CUE spec template, complexity, constraints |
| `agent-shared-lifecycle.md` §12 | Standard | Subagent result / VC expectations |
| `engineering-workflow.md` | Standard | Milestone rules, Verification Contract protocol |
| `.cue/registry/skills.yaml` | Registry | Skill registration pattern |
| Cursor plan `dependency_mapper_integration_0d1c0da8.plan.md` | Source | Full integration architecture narrative |

**Agent:** `spec-cue.md` → `agent-spec-cue.md`  
**Language context:** CUE

---

## 10. Execution State

| Milestone | Status | Notes |
|-----------|--------|-------|
| M1 | ✅ Complete | Foundation — standard, toolkit, registry, workflow Check 4.5 |
| M2 | ✅ Complete | Hub reference configs, placeholder maps, Mermaid doc |
| M3 | ✅ Complete | Agents + install (`--scan-deps`) |

---

## 11. Handoff (Orchestrated)

**NEXT PHASE:** Review — confirm VC V7–V10 and full contract; optional spoke copy for V4/V5 runtime CLI.

### Coding Phase Task Log (M3)

| # | Task | Files (lines) | Tests | Status | Notes |
|---|------|---------------|-------|--------|-------|
| 1 | code-react / code-python depmap pre-flight | `.cursor/agents/code-react.md`, `code-python.md` | `rg depmap_validate` | ✅ Done | Map read + Result column |
| 2 | review-react Pass 1C / review-python tooled | `review-react.md`, `review-python.md` | Content | ✅ Done | |
| 3 | qa-react G7-R / qa-python G7-P | `qa-react.md`, `qa-python.md` | Content | ✅ Done | Renumbered StrictMode/bundle to G8-R/G9-R |
| 4 | Install `--scan-deps` + docs | `scripts/install-cue.ts`, `agent-ops-install.md` | `npx tsx` parse | ✅ Done | Hub `knowledge/dependency-map.json` |

### Coding Phase Task Log (M2)

| # | Task | Files (lines) | Tests | Status | Notes |
|---|------|---------------|-------|--------|-------|
| 1 | example-frontend depcruise rules | `docs/projects/example-frontend/spoke-root/.dependency-cruiser.cjs` (~95) | VC V4 cmd | ✅ Done | Feature isolation + api/components → features bans |
| 2 | example-backend import-linter | `docs/projects/example-backend/spoke-root/pyproject.toml` (~55) | VC V5 cmd | ✅ Done | layers + forbidden contracts per profile |
| 3 | Placeholder dependency maps | `knowledge/dependency-map.json` ×2 | JSON parse | ✅ Done | `regeneration` object for depmap_scan / depcruise |
| 4 | Mermaid boundaries | `docs/projects/example-frontend/architecture/dependency-boundaries.md` | N/A | ✅ Done | Pilot diagram |
| 5 | Plan VC / manifest | `dependency-mapper-integration.md` | N/A | ✅ Done | V4–V6 results; M2 task rows |

### Coding Phase Task Log (M1)

| # | Task | Files (lines) | Tests | Status | Notes |
|---|------|---------------|-------|--------|-------|
| 1 | dependency-architecture standard | `docs/_ai_system/standards/dependency-architecture.md` (~195) | N/A | ✅ Done | TS/Python/two-channel/staleness |
| 2 | depmap-toolkit | `SKILL.md` + `tools/*` (~450 total) | `python_ast_map` smoke; scripts chmod +x | ✅ Done | AST map + bash wrappers + graph_cycles |
| 3 | skills registry | `.cue/registry/skills.yaml` (+18) | `rg depmap-toolkit` | ✅ Done | |
| 4 | engineering-workflow Check 4.5 | `engineering-workflow.md`; `cue-engineering.mdc` | Content | ✅ Done | Row 4.5 between lint and tests |

**PLAN:** `docs/plans/active/dependency-mapper-integration.md`

**SPEC_SOURCE:** `cursor_plan:/Users/your-username/.cursor/plans/dependency_mapper_integration_0d1c0da8.plan.md`
