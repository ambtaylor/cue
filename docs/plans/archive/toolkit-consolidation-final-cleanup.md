# IMPLEMENTATION PLAN: toolkit-consolidation-final-cleanup

> **REQUIRED AGENTS:** Spec -> Code -> Review
> **STATUS:** Complete
> **COMPLEXITY:** 4 — Complex
> **CATEGORY:** Operations / Cleanup
> **PARENT PLAN:** `~/.cursor/plans/toolkit_consolidation_cleanup_549ac707.plan.md` (Todos 6–9)

## 1. Context & Goal

The Toolkit Consolidation Cleanup plan successfully built 5 service toolkits (Steps 1–5) but left 4 pending todos (Steps 6–9) that created stale artifacts, dead code, and orphaned references across the cue project. This plan completes the cleanup by:

1. Deleting superseded scripts and directories
2. Retiring the `runbooks.yaml` registry
3. Removing the duplicate nested `cue/` directory
4. Updating all stale documentation and rule references
5. Creating a deprecation guard cursor rule

## 2. Architecture & Patterns

No new patterns introduced. This plan enforces the already-established Toolkit Pattern by removing the old patterns it replaced:

- **Old:** `scripts/aid_guides/*.py` → **New:** `aid-toolkit` + `prompt-store-toolkit` MCP tools
- **Old:** `scripts/test_*.py` → **New:** Toolkit MCP tools
- **Old:** `.cue/registry/runbooks.yaml` → **New:** `.cue/registry/skills.yaml`
- **Old:** `scripts/tools/*.py` → **New:** `.cursor/skills/*/tools/*.py`

## 2A. Complexity Assessment

| Factor | Score | Rationale |
|--------|-------|-----------|
| Files | 2 | 10+ files touched (deletions + edits) |
| Integration | 1 | Cursor rules + registry (no cross-system) |
| Service | 0 | No external service |
| Reversibility | 0 | All deletions recoverable via `git restore` |
| Impact | 1 | Multiple agents referenced |
| **Total** | **4** | **Complex** |

## 3. Proposed File Structure

### Deleted

- [x] `scripts/aid_guides/` (entire directory — `__init__.py`, `generate_prompts.py`, `ingest.py`, `push_prompts.py`, `push_prompts_aid.py`, `output/`)
- [x] `scripts/test_aid_sources_list.py`
- [x] `.cue/registry/runbooks.yaml`
- [x] `cue/` (entire nested directory — contains only `cue/.cue/registry/skills.yaml`, a duplicate)

### Updated

- [x] `.cursor/rules/cue-engineering.mdc` — §4.5: replace `runbooks.yaml` reference with `skills.yaml`
- [x] `docs/_ai_system/standards/tool-skill-promotion.md` — update `scripts/tools/` paths to `.cursor/skills/*/tools/`
- [x] `docs/_ai_system/agents/agent-ops-update.md` — remove `scripts/aid_guides/` from protected-files tables
- [x] `docs/_ai_system/agents/agent-review-cue.md` — update `scripts/tools/` paths
- [x] `docs/plans/active/cue-service-toolkit-phase-2.md` — add completion note header (historical record)

### New

- [x] `.cursor/rules/cue-no-standalone-scripts.mdc` — deprecation guard rule

## 3A. Bailout / Rollback Plan

All changes are either file deletions or text edits in documentation/rules. Full rollback:

```bash
git checkout -- scripts/aid_guides/ scripts/test_aid_sources_list.py .cue/registry/runbooks.yaml cue/
git checkout -- .cursor/rules/cue-engineering.mdc
git checkout -- docs/_ai_system/standards/tool-skill-promotion.md
git checkout -- docs/_ai_system/agents/agent-ops-update.md
git checkout -- docs/_ai_system/agents/agent-review-cue.md
git checkout -- docs/plans/active/cue-service-toolkit-phase-2.md
git rm .cursor/rules/cue-no-standalone-scripts.mdc
```

Risk: **Minimal.** No runtime code is modified. All deleted files are superseded by existing toolkit MCP tools.

## 4. Definition of Done

- [x] No `scripts/aid_guides/` directory exists
- [x] No `scripts/test_*.py` files exist in cue project
- [x] No `runbooks.yaml` file exists in `.cue/registry/`
- [x] No nested `cue/` directory exists at project root
- [x] Zero grep hits for `runbooks.yaml` in `.cursor/rules/` and `docs/_ai_system/agents/`
- [x] Zero grep hits for `scripts/tools/` in `docs/_ai_system/` (standards + agents)
- [x] Zero grep hits for `scripts/aid_guides` in `docs/_ai_system/agents/`
- [x] `cue-no-standalone-scripts.mdc` exists and triggers on `scripts/test_*.py` patterns
- [x] Parent Cursor plan updated to mark todos 6–9 as completed

## 5. Step-by-Step Execution

### Step 1: Delete superseded scripts (Findings 1 + 2)

```bash
git rm -r scripts/aid_guides/
git rm scripts/test_aid_sources_list.py
```

**Validation:** `ls scripts/` should show only `vault_installer/`, `lib/`, and the remaining utility scripts (`hydrate-vault.py`, `init-vault.py`, `install-cue.ts`, `map_api.py`, `push-feedback.sh`, `update-cue.ts`, `update-cue.mjs`).

### Step 2: Delete nested `cue/` directory (Finding 4)

```bash
git rm -r cue/
```

**Context:** The nested `cue/.cue/registry/skills.yaml` (172 lines, richer schema) is a duplicate of the root `.cue/registry/skills.yaml` (98 lines, simpler schema). The root version is canonical — it's what the Supervisor Step 0.6 scans, and it already includes all 6 skills (including `cue-example-app-e2e` which the nested version lacks). The richer parameter schemas in the nested version are informational only; MCP tools define their own parameters at runtime.

### Step 3: Retire `runbooks.yaml` (Finding 3)

```bash
git rm .cue/registry/runbooks.yaml
```

**Context:** All 8 runbook entries are superseded by toolkit registrations in `skills.yaml`. Two entries (`crm-article-creation` at line 41, `crm-knowledge-demo` at line 61) reference scripts that never existed. One entry (`example-app-feedback-compare` at line 91) references the deleted `scripts/tools/` path.

### Step 4: Update `cue-engineering.mdc` §4.5 (Finding 5)

Replace the current section:

```markdown
## 4.5 Runbook Registry Check (Test Agent — Before New Scripts)

Before generating a new probe script, the `/test` agent MUST check `cue/.cue/registry/runbooks.yaml` for an existing runbook matching the user's target keywords. If found, run the existing runbook. If not found, proceed to generate a new probe. See `agent-test-python.md` §2.5.
```

With:

```markdown
## 4.5 Skill Registry Check (Test Agent — Before New Scripts)

Before generating a new probe script, the `/test` agent MUST check `cue/.cue/registry/skills.yaml` for an existing toolkit matching the user's target keywords. If found, use the toolkit's MCP tool instead of creating a new script. If not found, proceed to generate a new probe. See `agent-test-python.md` §2.5.
```

### Step 5: Update `tool-skill-promotion.md` (Finding 6)

Update all `cue/scripts/tools/<tool_name>.py` path references to `.cursor/skills/<service>-toolkit/tools/<tool_name>.py`. Update `server.py` references from `cue/scripts/tools/server.py` to `.cursor/mcp-server/server.py`.

Affected sections: §3 (New Toolkit, New Operation) and §4 (MCP Tool Pattern / File Location).

### Step 6: Update `agent-ops-update.md` (Finding 1 stale ref)

Remove `scripts/aid_guides/**` from the protected-files table (line 105) and from the "Never overwrite" list (line 169). The `aid_guides/` directory no longer exists; its functionality lives in the `aid-toolkit` and `prompt-store-toolkit` skills.

### Step 7: Update `agent-review-cue.md` (Finding 6)

Update `scripts/tools/` path references to `.cursor/skills/*/tools/`.

### Step 8: Add completion note to `cue-service-toolkit-phase-2.md` (Historical)

Add a note at the top of the file:

```markdown
> **NOTE:** This plan is complete. MCP tools were relocated from `scripts/tools/` to `.cursor/skills/*/tools/` during the MCP server consolidation. See `mcp-server-consolidation.md` and `toolkit-consolidation-final-cleanup.md` for the follow-up cleanup.
```

### Step 9: Create deprecation guard rule (Finding 7)

Create `.cursor/rules/cue-no-standalone-scripts.mdc`:

```markdown
---
description: Prevent creation of standalone test scripts — use toolkit MCP tools instead
globs: scripts/test_*.py, scripts/**/test_*.py
---

# No Standalone Test Scripts

Do NOT create standalone test scripts in `scripts/`. All service interactions must go through toolkit MCP tools registered in `.cue/registry/skills.yaml`.

## Instead of creating a script:
1. Check `skills.yaml` for an existing toolkit covering the target service
2. Use the toolkit's MCP tool (via the skill's SKILL.md instructions)
3. If no toolkit exists, create one following `tool-skill-promotion.md`

## Why:
- Standalone scripts accumulate and become stale
- They bypass credential resolution (vault chain)
- They duplicate logic already in MCP tools
- They are not discoverable by agents
```

### Step 10: Update parent Cursor plan

Mark todos `archive-scripts`, `retire-runbooks`, `skill-discovery`, and `deprecation-rule` as completed in the parent plan at `~/.cursor/plans/toolkit_consolidation_cleanup_549ac707.plan.md`.

**Note on Skill Discovery (original Step 8):** The Supervisor already implements skill discovery via Step 0.6 (`skills.yaml` keyword matching). Adding a redundant "Skill Discovery" section to every agent protocol would be over-engineering. The Supervisor handles routing; agents receive matched skills via context. This todo is marked complete with the Supervisor's existing coverage as justification.

## 6. Cue Decision Trace

| File | Type | Purpose |
|------|------|---------|
| `.cursorrules` | Supervisor | Routing & language detection |
| `rule_registry.md` | Registry | System capabilities |
| `skills.yaml` | Registry | Existing toolkits (canonical, root-level) |
| `cue-engineering.mdc` | Rule | Engineering workflow (§4.5 stale ref) |
| `tool-skill-promotion.md` | Standard | Toolkit lifecycle (stale paths) |
| `agent-ops-update.md` | Agent | Update agent (stale aid_guides ref) |
| `agent-review-cue.md` | Agent | Review agent (stale scripts/tools ref) |
| `agent-spec-cue.md` | Agent | This spec's protocol |
| `toolkit_consolidation_cleanup_549ac707.plan.md` | Cursor Plan | Parent plan with pending todos |

**Agent:** `agent-spec-cue.md`
**Language Context:** CUE

## Jira Tracking

Jira payload generation deferred — this is a cleanup task completing an existing story. If needed, run `/jira sync` to generate.
