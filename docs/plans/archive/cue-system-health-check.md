# IMPLEMENTATION PLAN: cue-system-health-check

> **REQUIRED AGENTS:** Spec -> Code -> Review
> **STATUS:** Implementation Complete — Ready for Review
> **COMPLEXITY:** 3 — Moderate
> **CATEGORY:** Operations
> **PARENT PLAN:** `~/.cursor/plans/cue_system_health_check_67bff9fb.plan.md`

## 1. Context & Goal

Cue currently lacks a proactive system integrity check. Users discover configuration errors (stale paths, missing files, broken vault resolution, unregistered agents) reactively during feature work, requiring "on-the-fly" debugging that derails productive sessions.

This plan adds a `/check` Operations shortcut that validates the entire Cue system before any feature work begins. It runs 6 categories of read-only checks across the hub and all spoke projects.

## 2. Architecture & Patterns

Follows the established Operations Agent pattern (`/install`, `/update`, `/jira`):
- Standalone shortcut in the Operations Track
- Thin agent protocol (`agent-ops-check.md`) orchestrates the MCP tool
- Core MCP tool (`cue_system_check.py`) in `.cursor/mcp-server/core/`
- No plan/slug required — operates on live system state

```
User: /check  →  Supervisor  →  agent-ops-check.md  →  cue_system_check() MCP tool
                                                         ├── Hub checks
                                                         ├── Spoke checks
                                                         ├── MCP checks
                                                         ├── Vault checks
                                                         ├── Registry checks
                                                         └── Cross-ref checks
                                                         → Health Report
```

## 2A. Complexity Assessment

| Factor | Score | Rationale |
|--------|-------|-----------|
| Files | 1 | 3 new files, 3 edits |
| Integration | 1 | MCP server + routing files |
| Service | 0 | No external service (read-only filesystem) |
| Reversibility | 0 | Additive-only — no existing files broken |
| Impact | 1 | Supervisor routing table changes |
| **Total** | **3** | **Moderate** |

## 3. Proposed File Structure

### New

- [x] `.cursor/mcp-server/core/cue_system_check.py` — MCP tool with 6 check categories
- [x] `docs/_ai_system/agents/agent-ops-check.md` — Agent protocol for `/check`

### Updated

- [x] `.cursorrules` — Add `/check` to Operations Track (§2), recognized shortcuts (§0.0), fallback menu (§4)
- [x] `.cursor/rules/cue-supervisor.mdc` — Add `/check` to shortcut scan, Other Agents table
- [x] `docs/_ai_system/rule_registry.md` — Add `agent-ops-check.md` row to Operations Agents table, add Operations Track keywords

## 3A. Bailout / Rollback Plan

All changes are additive. Full rollback:

```bash
git rm .cursor/mcp-server/core/cue_system_check.py
git rm docs/_ai_system/agents/agent-ops-check.md
git checkout -- .cursorrules
git checkout -- .cursor/rules/cue-supervisor.mdc
git checkout -- docs/_ai_system/rule_registry.md
```

Risk: **Minimal.** No existing functionality is modified.

## 4. Definition of Done

- [x] `cue_system_check.py` exists in `.cursor/mcp-server/core/` and follows the `register(mcp)` pattern
- [x] Tool covers 6 check categories: hub, spokes, mcp, vault, registry, cross-refs
- [x] Tool returns structured `{ status, summary, categories }` output
- [x] Tool is read-only — never modifies any files
- [x] `agent-ops-check.md` exists with `/check` shortcut and inference triggers
- [x] `/check` is registered in `.cursorrules` §0.0, §2, §4
- [x] `/check` is registered in `cue-supervisor.mdc` shortcut scan and Other Agents table
- [x] `/check` is registered in `rule_registry.md` Operations Agents table and keywords
- [x] Running `/check` against live Cue system produces a valid health report (111/111 pass, 0 warn, 0 fail)

## 5. Step-by-Step Execution

### Step 1: Create MCP tool (`cue_system_check.py`)

Implement 6 check categories:

1. **Hub Structure** — Verify required directories/files exist
2. **Spoke Alignment** — Discover spokes, verify project-profile, hub path, vault structure
3. **MCP Connectivity** — Verify server.py parseable, tools importable, mcp.json correct
4. **Vault Resolution** — Verify services.yaml valid, credential files exist, resolver importable
5. **Registry Consistency** — Every agent in rule_registry has a file on disk; every skill in skills.yaml has a SKILL.md
6. **Cross-References** — Standards referenced in agents exist; no stale path patterns

### Step 2: Create agent protocol (`agent-ops-check.md`)

Thin orchestrator: invokes `cue_system_check` MCP tool and formats results.

### Step 3: Register `/check` in routing

Update `.cursorrules`, `cue-supervisor.mdc`, and `rule_registry.md`.

## 6. Cue Decision Trace

| File | Type | Purpose |
|------|------|---------|
| `.cursorrules` | Supervisor | Routing table update |
| `cue-supervisor.mdc` | Rule | Shortcut scan update |
| `rule_registry.md` | Registry | Agent registration |
| `agent-ops-install.md` | Agent | Template reference |
| `agent-ops-update.md` | Agent | Template reference |
| `server.py` | MCP Server | Auto-discovery (no edit needed) |
| `_vault.py` | Library | Hub root discovery helper |

**Agent:** `agent-coding-cue.md`
**Language Context:** CUE

## Jira Tracking

Jira payload generation deferred. Run `/jira sync` to generate.
