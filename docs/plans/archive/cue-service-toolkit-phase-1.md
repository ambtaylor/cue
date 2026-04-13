# IMPLEMENTATION PLAN: cue-service-toolkit-phase-1

> **REQUIRED AGENTS:** Spec -> Code -> Review
> **STATUS:** Implementation Complete
> **COMPLEXITY:** 6 — Structural
> **CATEGORY:** Standard / Agent / Rule

## 1. Context & Goal
We are executing **Phase 1: Standards and Patterns** of the Cue Service Toolkit Architecture.
Currently, Cue relies on standalone scripts (`scripts/test_*.py`) for service interactions, which leads to fragmentation and "throwaway" code.
The goal is to establish the **Service Toolkit Pattern** as the definitive standard:
- One Toolkit Skill per external service.
- All operations implemented as reusable MCP tools.
- Toolkit-First testing mandated in engineering workflow.
- Elimination of script-first development.

This phase defines the rules and templates that subsequent phases (Toolkit Implementation) will follow.

## 2. Architecture & Patterns
- **Standard Pattern:** New standard `service-toolkit.md` defines the canonical structure.
- **Template Pattern:** Updated `SKILL.md` template reflects the toolkit structure.
- **Lifecycle Pattern:** `tool-skill-promotion.md` updated to "Toolkit-First" (discovery -> creation -> usage).
- **Workflow Pattern:** `engineering-workflow.md` enforces skill-first checks and prohibits standalone scripts.
- **Agent Pattern:** `agent-test-python.md` rewritten to use MCP tools exclusively.

## 2A. Complexity Assessment
**Score: 6 (Structural)**

| Factor | Score | Justification |
|---|---|---|
| **Files** | 2 | 5 core system files (`service-toolkit.md`, `SKILL.md`, `tool-skill-promotion.md`, `engineering-workflow.md`, `agent-test-python.md`) |
| **Integration** | 2 | Cross-system impact: Standards, Templates, Workflow, and Agents (Test Agent) |
| **Service** | 0 | No external service connection yet. |
| **Reversibility** | 1 | Hard to undo without version control; affects core system behavior. |
| **Impact** | 1 | Affects all future service integration work and testing. |

**Rigor Level:** Structural. Requires careful sequencing and validation. Max 3 goals rule applies (treated here as one cohesive "Phase 1" milestone).

## 3. Proposed File Structure
- [x] `docs/_ai_system/standards/service-toolkit.md` (New)
- [x] `cue/.cursor/skills/_template/SKILL.md` (Update)
- [x] `docs/_ai_system/standards/tool-skill-promotion.md` (Rewrite)
- [x] `docs/_ai_system/standards/engineering-workflow.md` (Update)
- [x] `docs/_ai_system/agents/agent-test-python.md` (Rewrite)

## 3A. Bailout / Rollback Plan
If the new standards break the agent workflow or cause confusion:
1. Revert `docs/_ai_system/agents/agent-test-python.md` to its previous state (script generation mode).
2. Revert `docs/_ai_system/standards/engineering-workflow.md` to remove the mandatory toolkit check.
3. Delete `docs/_ai_system/standards/service-toolkit.md`.
4. Restore `tool-skill-promotion.md` from git history.

## 4. Definition of Done
- [x] `service-toolkit.md` defines the Toolkit Skill structure and MCP tool requirements.
- [x] `_template/SKILL.md` matches the new standard (Operations Table, Env Targets).
- [x] `tool-skill-promotion.md` mandates Toolkit-First lifecycle (no probe scripts).
- [x] `engineering-workflow.md` includes "Skill-First Development" and "Toolkit-First Testing" gates.
- [x] `agent-test-python.md` logic updated to lookup/use toolkits instead of writing scripts.
- [x] Registry (`rule_registry.md`) updated to reflect new standard.

## 5. Step-by-Step Execution

### Step 1: Define the Standard (1A)
- Create `docs/_ai_system/standards/service-toolkit.md`.
- Define: Service Toolkit definition, SKILL.md structure, MCP tool requirements, Environment awareness.

### Step 2: Update the Template (1B)
- Update `cue/.cursor/skills/_template/SKILL.md`.
- Add "Operations Table" and "Environment Targets" sections.

### Step 3: Enforce Lifecycle (1C & 1D)
- Rewrite `docs/_ai_system/standards/tool-skill-promotion.md`.
- Remove "probe script" lifecycle; replace with "Toolkit-First".
- Update `docs/_ai_system/standards/engineering-workflow.md`.
- Add "Skill-First Development" and "Toolkit-First Testing" rules/gates.

### Step 4: Update Test Agent (1E)
- Rewrite `docs/_ai_system/agents/agent-test-python.md`.
- Change workflow from "generate script" to "lookup skill -> call tool".

## Coding Phase Task Log

| # | Task | Files (lines) | Tests | Status | Notes |
|---|------|---------------|-------|--------|-------|
| 1A | Create service-toolkit.md | service-toolkit.md (~165) | [no-test] | ✅ Done | New standard defining toolkit pattern |
| 1B | Update SKILL.md template | _template/SKILL.md (~30 added) | [no-test] | ✅ Done | Added Environment Targets + Operations Table |
| 1C | Rewrite tool-skill-promotion.md | tool-skill-promotion.md (~200) | [no-test] | ✅ Done | Toolkit-First lifecycle replaces probe-first |
| 1D | Update engineering-workflow.md | engineering-workflow.md (~50 added) | [no-test] | ✅ Done | Added §9 Skill-First + §10 Toolkit-First + enforcement rows |
| 1E | Rewrite agent-test-python.md | agent-test-python.md (~360) | [no-test] | ✅ Done | Explore mode uses toolkit MCP tools; Promote mode for legacy migration |
| REG | Update rule_registry.md | rule_registry.md (~5 added) | [no-test] | ✅ Done | Added service-toolkit.md entry + updated engineering-workflow description |

## Cross-Phase Issue Register

| # | Phase Found | Severity | Description | Resolution Target | Status | Resolved In |
|---|-------------|----------|-------------|-------------------|--------|-------------|
| *(none)* | | | | | | |

## 6. Cue Decision Trace
> Auto-generated — records the Cue routing and rules active during this spec's creation.

| File | Type | Purpose |
|------|------|---------|
| `.cursorrules` | Supervisor | Routing & language detection |
| `rule_registry.md` | Registry | System capabilities |
| `project-profile.md` | Standard | Technical constraints |
| `agent-spec-cue.md` | Agent | Spec Agent Protocol |
| `~/.cursor/plans/cue_service_toolkit_architecture_60298915.plan.md` | Cursor Plan | Architecture Source |

**Agent:** `agent-spec-cue.md`
**Language Context:** CUE

## Jira Tracking
- Epic: CUE-1 (Service Toolkit Architecture)
- Story: CUE-2 (Phase 1: Standards and Patterns)
