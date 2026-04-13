# IMPLEMENTATION PLAN: mcp-server-consolidation

> **REQUIRED AGENTS:** Spec -> Code -> Review
> **STATUS:** Implementation Complete
> **COMPLEXITY:** 3 — Moderate
> **CATEGORY:** Operations (Infrastructure Restructure)

## 1. Context & Goal

### Problem

MCP code is split across two directory trees:
- `.cursor/skills/*/tools/` — 19 toolkit tool scripts (Python)
- `scripts/server.py` + `scripts/lib/` + `scripts/core/` — MCP server, shared utils, core tools

This split is a leftover from the pre-co-location era. The recent Toolkit Co-location Restructure moved tool scripts into `.cursor/skills/`, but the server infrastructure stayed in `scripts/`. When someone asks "where does MCP live?", the answer is two places.

### Goal

Consolidate all MCP runtime infrastructure into `.cursor/mcp-server/` so the entire MCP system lives under `.cursor/`:
- **`.cursor/mcp.json`** — configuration (what to run)
- **`.cursor/mcp-server/`** — runtime (how to run)
- **`.cursor/skills/`** — toolkits (what the tools do)

`scripts/` becomes purely operational (install, update, vault setup, utilities).

### Non-Goal

- No changes to toolkit tool scripts or SKILL.md files
- No changes to the auto-discovery logic (just path constants)
- No changes to the Supervisor routing or agent protocols

## 2. Architecture & Patterns

This follows the **Cue Operations** pattern — restructuring infrastructure, no new features. The change is a pure file movement with path constant updates.

### Design Decision: Marker-Based Hub Root Resolution

Currently `_vault.py` resolves the hub root via fragile parent-counting:

```python
_HUB_ROOT = Path(__file__).resolve().parent.parent.parent  # scripts/lib/ -> cue/
```

After moving to `.cursor/mcp-server/lib/`, the count would need to change to `parent^4`. Instead, this plan introduces a **marker-based resolver** that searches upward for the `.cue/` directory (which exists at every hub root). This is robust against any future reorganization:

```python
def _find_hub_root(start: Path) -> Path:
    current = start
    for _ in range(10):
        if (current / ".cue").is_dir():
            return current
        current = current.parent
    raise RuntimeError("Cannot find Cue hub root (no .cue/ directory found)")
```

## 2A. Complexity Assessment

| Factor | Score | Justification |
|--------|-------|---------------|
| Files | 2 | 7 files moved, 5 files edited |
| Integration | 1 | Single system (MCP infrastructure). No Supervisor/Registry/Agent changes. |
| Service | 0 | No external service involved |
| Reversibility | 0 | Trivial to reverse (move files back) |
| Impact | 0 | No agent behavioral changes. Pure path updates. |
| **Total** | **3** | **Moderate** |

**Rigor:** Full plan required. Code Agent produces task list. Review Agent runs all passes.

## 3. Proposed File Structure

### Target Layout

```
cue/
├── .cursor/
│   ├── mcp.json                         # Points to mcp-server/server.py
│   ├── mcp-server/                      # MCP runtime infrastructure (NEW)
│   │   ├── server.py                    # Auto-discovery MCP server
│   │   ├── requirements.txt             # MCP Python dependencies
│   │   ├── lib/                         # Shared utilities for all tools
│   │   │   ├── _vault.py               # Vault resolver factory
│   │   │   └── _template_tool.py       # Template for new MCP tools
│   │   └── core/                        # Core Cue tools (non-service)
│   │       ├── vault_resolve.py         # Vault health/resolution MCP tool
│   │       ├── health_check.py          # Service health check MCP tool
│   │       ├── build_verify.py          # Build verification MCP tool
│   │       └── npm_auth_check.py        # NPM auth check MCP tool
│   ├── rules/                           # Cursor rules (unchanged)
│   └── skills/                          # Toolkit skills (unchanged)
│       ├── _template/
│       ├── crm-toolkit/
│       ├── prompt-store-toolkit/
│       ├── content-platform-toolkit/
│       ├── aid-toolkit/
│       └── cue-example-app-feedback/
└── scripts/                             # Operational scripts ONLY
    ├── install-cue.ts
    ├── update-cue.ts / update-cue.mjs
    ├── init-vault.py / hydrate-vault.py
    ├── vault_installer/
    ├── lib/profile-mdc.*                # Operational JS/TS library (stays)
    ├── map_api.py
    ├── push-feedback.sh
    └── aid_guides/
```

### File Checklist

#### Files to Move (7)

- [x] `scripts/server.py` → `.cursor/mcp-server/server.py`
- [x] `scripts/lib/_vault.py` → `.cursor/mcp-server/lib/_vault.py`
- [x] `scripts/lib/_template_tool.py` → `.cursor/mcp-server/lib/_template_tool.py`
- [x] `scripts/core/vault_resolve.py` → `.cursor/mcp-server/core/vault_resolve.py`
- [x] `scripts/core/health_check.py` → `.cursor/mcp-server/core/health_check.py`
- [x] `scripts/core/build_verify.py` → `.cursor/mcp-server/core/build_verify.py`
- [x] `scripts/core/npm_auth_check.py` → `.cursor/mcp-server/core/npm_auth_check.py`

#### Files to Move (1 — dependencies)

- [x] `scripts/requirements.txt` → `.cursor/mcp-server/requirements.txt`

#### Files to Edit (6)

- [x] `.cursor/mcp.json` — Update `args` path to `.cursor/mcp-server/server.py`
- [x] `.cursor/mcp-server/server.py` — Update `_HUB_ROOT` and `_SKILLS_DIR` path constants
- [x] `.cursor/mcp-server/lib/_vault.py` — Replace parent-counting with `_find_hub_root()` marker search
- [x] `docs/_ai_system/standards/service-toolkit.md` — Update 4 path references
- [x] `.cursor/skills/_template/SKILL.md` — Update 1 path reference
- [x] `docs/_ai_system/agents/agent-coding-cue.md` — Update 3 path references

#### Stale Reference Fix (bonus — pre-existing bug)

- [x] `docs/_ai_system/agents/agent-spec-cue.md` §3A — Fix `cue/scripts/tools/[tool_name].py` to `.cursor/skills/[service]-toolkit/tools/[tool_name].py` (leftover from pre-co-location)

#### Files to Clean Up

- [x] Remove empty `scripts/core/` directory (after move)
- [x] Verify `scripts/lib/` retains only `profile-mdc.*` files (non-MCP)

## 3A. Rollback Plan

Low risk. If anything breaks:
1. `git checkout` the moved files back to `scripts/`
2. Revert `.cursor/mcp.json` args to `scripts/server.py`
3. Restart Cursor MCP server

No data loss possible — this is a pure file reorganization.

## 4. Definition of Done

- [x] All 8 files moved to `.cursor/mcp-server/`
- [x] `_vault.py` uses marker-based `_find_hub_root()` (no parent-counting)
- [x] `server.py` path constants updated and auto-discovery works
- [x] `.cursor/mcp.json` points to new server location
- [x] MCP server starts successfully and discovers all 16+ tools
- [x] All documentation references updated (service-toolkit.md, _template/SKILL.md, agent-coding-cue.md, agent-spec-cue.md)
- [x] `scripts/core/` removed; `scripts/lib/` retains only non-MCP files
- [x] No tool functionality changes (all tools return same results)

## 5. Step-by-Step Execution

### Milestone 1: Move Files and Fix Paths (Single Milestone)

**Demo sentence:** "The MCP server starts from `.cursor/mcp-server/` and all 16+ toolkit tools register successfully."

#### Task 1: Create directory and move files (~20 lines changed)

**I/O:** Given the 8 files in `scripts/`, produces the same files in `.cursor/mcp-server/` with empty `scripts/core/`.

1. Create `.cursor/mcp-server/`, `.cursor/mcp-server/lib/`, `.cursor/mcp-server/core/`
2. Move `scripts/server.py` → `.cursor/mcp-server/server.py`
3. Move `scripts/lib/_vault.py` → `.cursor/mcp-server/lib/_vault.py`
4. Move `scripts/lib/_template_tool.py` → `.cursor/mcp-server/lib/_template_tool.py`
5. Move `scripts/core/*.py` (4 files) → `.cursor/mcp-server/core/`
6. Move `scripts/requirements.txt` → `.cursor/mcp-server/requirements.txt`
7. Remove empty `scripts/core/` directory

#### Task 2: Update _vault.py hub root resolution (~15 lines changed)

**I/O:** Given `_vault.py` with `parent^3` counting, produces `_vault.py` with `_find_hub_root()` marker search.

Replace:
```python
_HUB_ROOT = Path(__file__).resolve().parent.parent.parent
```

With:
```python
def _find_hub_root(start: Path) -> Path:
    """Walk upward from *start* to find the Cue hub root (.cue/ marker)."""
    current = start
    for _ in range(10):
        if (current / ".cue").is_dir():
            return current
        current = current.parent
    raise RuntimeError(
        f"Cannot find Cue hub root from {start}. "
        "Expected a parent directory containing .cue/"
    )

_HUB_ROOT = _find_hub_root(Path(__file__).resolve().parent)
```

#### Task 3: Update server.py path constants (~10 lines changed)

**I/O:** Given `server.py` with `_HUB_ROOT = _SERVER_DIR.parent`, produces updated constants for new location.

Current:
```python
_SERVER_DIR = Path(__file__).resolve().parent          # scripts/
_HUB_ROOT = _SERVER_DIR.parent                          # cue/
_SKILLS_DIR = _HUB_ROOT / ".cursor" / "skills"          # cue/.cursor/skills/
_LIB_DIR = _SERVER_DIR / "lib"                          # scripts/lib/
_CORE_DIR = _SERVER_DIR / "core"                        # scripts/core/
```

New:
```python
_SERVER_DIR = Path(__file__).resolve().parent          # .cursor/mcp-server/
_HUB_ROOT = _SERVER_DIR.parent.parent                   # cue/  (.cursor/ -> cue/)
_SKILLS_DIR = _SERVER_DIR.parent / "skills"             # .cursor/skills/ (sibling)
_LIB_DIR = _SERVER_DIR / "lib"                          # .cursor/mcp-server/lib/ (unchanged relative)
_CORE_DIR = _SERVER_DIR / "core"                        # .cursor/mcp-server/core/ (unchanged relative)
```

Also update the docstring's Cursor config example to show the new path.

#### Task 4: Update .cursor/mcp.json (~1 line changed)

**I/O:** Given `"args": ["scripts/server.py"]`, produces `"args": [".cursor/mcp-server/server.py"]`.

#### Task 5: Update documentation references (~15 lines changed)

**I/O:** Given 4 doc files with old paths, produces same files with `.cursor/mcp-server/` paths.

| File | Old Reference | New Reference |
|------|--------------|---------------|
| `service-toolkit.md` (line 32) | `cue/scripts/lib/` | `cue/.cursor/mcp-server/lib/` |
| `service-toolkit.md` (line 33) | `cue/scripts/core/` | `cue/.cursor/mcp-server/core/` |
| `service-toolkit.md` (line 34) | `scripts/server.py` | `.cursor/mcp-server/server.py` |
| `service-toolkit.md` (line 133) | `scripts/server.py` | `.cursor/mcp-server/server.py` |
| `service-toolkit.md` (line 134) | `scripts/core/` | `.cursor/mcp-server/core/` |
| `_template/SKILL.md` (line 119) | `scripts/server.py` | `.cursor/mcp-server/server.py` |
| `agent-coding-cue.md` (line 40) | `cue/scripts/lib/_template_tool.py` | `cue/.cursor/mcp-server/lib/_template_tool.py` |
| `agent-coding-cue.md` (line 53) | `scripts/lib/_template_tool.py` | `.cursor/mcp-server/lib/_template_tool.py` |
| `agent-coding-cue.md` (line 54) | `scripts/lib/` | `.cursor/mcp-server/lib/` |
| `agent-coding-cue.md` (line 55) | `cue/scripts/server.py` | `cue/.cursor/mcp-server/server.py` |
| `agent-spec-cue.md` (line 47) | `cue/scripts/tools/[tool_name].py` | `cue/.cursor/skills/[service]-toolkit/tools/[tool_name].py` (stale bug fix) |

#### Task 6: Verify MCP server starts and tools register

1. Run `python3.11 .cursor/mcp-server/server.py` from the cue root
2. Verify log output shows core tools loaded (4) and toolkit tools loaded (12+)
3. Verify no import errors

### Estimated Total: ~60 lines changed across 6 edited files + 8 files moved

## 6. Cue Decision Trace

| File | Type | Purpose |
|------|------|---------|
| `.cursorrules` | Supervisor | Routing & language detection |
| `rule_registry.md` | Registry | System capabilities |
| `skills.yaml` | Registry | Existing toolkits |
| `service-toolkit.md` | Standard | Toolkit pattern definition |
| `agent-spec-cue.md` | Agent | Spec protocol (this plan) |
| `agent-review-cue.md` | Agent | Review protocol (prior review) |
| `agent-coding-cue.md` | Agent | Coding protocol (path references) |

**Agent:** `agent-spec-cue.md`
**Language Context:** CUE
**Prior Context:** `/review --cue` in this chat identified the consolidation opportunity and recommended `.cursor/mcp-server/` layout.
