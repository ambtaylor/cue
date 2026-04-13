# Service Toolkit Standard

> **SYSTEM ROLE:** Defines the canonical pattern for integrating external services into Cue.
> **Applies To:** All Languages
> **Referenced By:** `agent-coding-cue.md`, `agent-test-python.md`, `tool-skill-promotion.md`, `engineering-workflow.md`

---

## 1. OVERVIEW

A **Service Toolkit** is Cue's unit of external service integration. Every service that Cue interacts with (ExternalCRM, ContentPlatform, ML platform, Jira, etc.) is wrapped in exactly one toolkit.

### Core Principles

1. **One Toolkit Per Service** — each external service gets one toolkit skill and N MCP tools
2. **Skills Orchestrate, Tools Execute** — skills define *what* to do; MCP tools handle *how*
3. **Toolkit-First** — needing a service interaction triggers toolkit creation, not a one-off script
4. **Discovery Before Creation** — always check `skills.yaml` before building anything new

### What a Toolkit Contains

```
cue/.cursor/skills/<service>-toolkit/
├── SKILL.md              # Orchestration instructions (required)
├── reference.md          # API patterns, schemas, auth flows (required)
└── tools/                # Python MCP tool scripts (co-located)
    ├── _<service>_auth.py    # Shared auth helper (if needed)
    ├── <service>_<op_a>.py   # One file per MCP tool
    └── <service>_<op_b>.py   # One file per MCP tool
```

Shared utilities used by ALL toolkits live in `cue/.cursor/mcp-server/lib/` (e.g., `_vault.py`).
Core Cue tools (not service-specific) live in `cue/.cursor/mcp-server/core/`.
The MCP server (`.cursor/mcp-server/server.py`) auto-discovers tools from skill folders and `.cursor/mcp-server/core/`.

---

## 2. TOOLKIT SKILL STRUCTURE

Every toolkit SKILL.md follows this structure. Fields marked **(toolkit)** are additions beyond the base skill template.

### Required Sections

| Section | Purpose |
|---------|---------|
| **Metadata** | Name, description, triggers, version |
| **Service** **(toolkit)** | Service name, base URLs per environment, auth method |
| **Environment Targets** **(toolkit)** | Prod, stage, dev configuration and credential paths |
| **Operations Table** **(toolkit)** | Every MCP tool this toolkit exposes, with parameters and return types |
| **Prerequisites** | Required MCP tools, credentials, knowledge files |
| **Workflow** | Step-by-step instructions per operation |
| **Error Handling** | Recovery actions per failure point |
| **Reference Files** | Pointer to `reference.md` and any API maps |

### Environment Targets Section

```markdown
## Environment Targets

| Environment | Base URL | Credential Path | Auth Method |
|-------------|----------|-----------------|-------------|
| `prod` | `https://api.service.com` | `service.api_token` | OAuth / API Key |
| `stage` | `https://stage.service.com` | `service.stage_token` | API Key |
| `dev` | `http://localhost:8080` | (none) | None |
```

### Operations Table Section

```markdown
## Operations

| Operation | MCP Tool | Parameters | Returns | Env |
|-----------|----------|------------|---------|-----|
| Read article | `service_read` | `id: str, env: str` | `{status, data: {title, body, ...}}` | prod, stage |
| Write article | `service_write` | `payload: dict, env: str` | `{status, id, url}` | prod, stage |
| Search | `service_search` | `query: str, limit: int, env: str` | `{status, results: [...]}` | prod, stage |
```

---

## 3. MCP TOOL REQUIREMENTS

Each discrete API operation is implemented as a separate MCP tool, co-located in the toolkit's `tools/` subfolder (e.g., `cue/.cursor/skills/<service>-toolkit/tools/`).

### Mandatory Rules

1. **`register(mcp)` pattern** — every tool module exports a `register(mcp: FastMCP)` function
2. **`env` parameter** — every tool accepts `env: str` (default `"prod"`) for environment-aware credential resolution
3. **Vault resolution** — credentials loaded via `_vault.get_resolver()`; never hardcoded
4. **Structured return** — always return `dict` with `"status"` key and either `"data"` or `"error"`
5. **Type hints** — all function signatures fully typed
6. **Logging** — use `logging.getLogger(__name__)`, not `print()`
7. **Timeouts** — HTTP calls use 30s timeout by default
8. **Credential isolation** — the agent calling the tool never sees raw secrets

### Tool Module Template

```python
from __future__ import annotations

import logging
from mcp.server.fastmcp import FastMCP
from _vault import get_resolver

logger = logging.getLogger(__name__)


def register(mcp: FastMCP) -> None:
    """Register <service>_<operation> tools on the MCP server."""

    @mcp.tool()
    def service_operation(
        param1: str,
        env: str = "prod",
    ) -> dict:
        """One-line description.

        Args:
            param1: Description.
            env: Target environment (prod, stage).

        Returns:
            A dict with status and structured data.
        """
        resolver = get_resolver()
        cred = resolver.get_credential(f"service.api_token_{env}")
        # ... tool logic ...
        return {"status": "ok", "data": result}
```

### Auto-Registration via server.py

Tools are auto-discovered by `.cursor/mcp-server/server.py` — no manual import needed. The server scans:
1. `.cursor/mcp-server/core/` for core tools
2. `.cursor/skills/*/tools/` for toolkit tools

Any `.py` file (not starting with `_`) that exports a `register(mcp)` function is loaded automatically.

---

## 4. DISCOVERY CONTRACT

Every toolkit MUST be registered in `cue/.cue/registry/skills.yaml` so agents can discover it.

### Registry Entry Format

```yaml
skills:
  - name: service-toolkit
    service: ServiceName
    description: One-line description of what this toolkit provides
    keywords: [service, api, keyword1, keyword2]
    operations:
      - name: service_read
        description: Read a resource from the service
        parameters:
          id: { type: string, description: "Resource identifier" }
          env: { type: string, description: "prod or stage", default: "prod" }
      - name: service_write
        description: Write a resource to the service
        parameters:
          payload: { type: object, description: "Resource payload" }
          env: { type: string, description: "prod or stage", default: "prod" }
    skill_path: cue/.cursor/skills/service-toolkit/SKILL.md
    status: active
```

### Discovery Flow

```
User request mentions "service" or "operation"
  → Supervisor Step 0.6: scans skills.yaml for keyword match
  → Match found: agent receives toolkit context
  → No match: agent triggers toolkit creation
```

---

## 5. TOOLKIT-FIRST RULE

### The Rule

All external service interactions MUST go through toolkit MCP tools. Standalone scripts (`scripts/test_*.py`) are prohibited for service interactions.

### Decision Flow

```
Need to interact with an external service?
  │
  ├── Check skills.yaml
  │     ├── Toolkit exists + operation exists → USE the MCP tool
  │     ├── Toolkit exists + operation missing → CREATE the missing tool, then use it
  │     └── No toolkit → CREATE the toolkit, then use it
  │
  └── NEVER: generate a standalone scripts/test_*.py for service interaction
```

### Temporary Exploration Exception

A developer may write a one-off exploration script to understand an unfamiliar API. This script:
- Lives for one session only (not committed)
- MUST be converted into a toolkit tool before the session ends
- Is NOT an alternative to toolkit creation

---

## 6. ENFORCEMENT

| Rule | Enforced By | Gate |
|------|-------------|------|
| One toolkit per service | Code Agent + Review Agent | WARN if duplicate toolkit for same service |
| `env` parameter on all tools | Review Agent | REJECT if missing |
| Vault credential resolution | Review Agent | REJECT if hardcoded credentials |
| Registration in skills.yaml | Code Agent + Review Agent | REJECT if unregistered |
| Toolkit-First (no standalone scripts for service ops) | Test Agent + Review Agent | REJECT if `scripts/test_*.py` generated for known service |
| Structured return format | Review Agent | WARN if non-standard return shape |
| reference.md present | Review Agent | WARN if missing |

---

## 7. RELATIONSHIP TO OTHER STANDARDS

| Standard | Relationship |
|----------|-------------|
| `tool-skill-promotion.md` | Defines the promotion lifecycle; toolkits are the primary promotion target |
| `engineering-workflow.md` | §9 (Skill-First Development) and §10 (Toolkit-First Testing) reference this standard |
| `agent-test-python.md` | Test Agent uses toolkits for all service testing |
| `agent-coding-cue.md` | Code Agent creates toolkits via `/code --cue skill` and `/code --cue tool` |
| `vault-standard.md` | Toolkits resolve credentials via the vault chain |
