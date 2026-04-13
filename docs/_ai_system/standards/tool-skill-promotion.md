# Tool & Skill Promotion Standard (Toolkit-First)

> **SYSTEM ROLE:** Codifies the lifecycle for creating and promoting service integrations into reusable MCP tools and toolkit skills.
> **Applies To:** All Languages
> **Referenced By:** `agent-test-python.md`, `cue-engineering.mdc` §4.5, `engineering-workflow.md`, `service-toolkit.md`

---

## 1. OVERVIEW

Cue follows a **Toolkit-First** lifecycle for external service integrations.
When any agent needs to interact with an external service, the first action is
to check the skill registry — not generate a script. If no toolkit exists,
one is created before proceeding.

### Toolkit-First Lifecycle

```
Need to interact with an external service?
    │
    ├── 1. DISCOVER: Check skills.yaml for existing toolkit
    │       ├── Toolkit found + operation exists → USE the MCP tool
    │       ├── Toolkit found + operation missing → CREATE tool, register, use
    │       └── No toolkit found ─┐
    │                             │
    ├── 2. CREATE: Build toolkit  ←┘
    │       ├── /code --cue skill [service] → SKILL.md + reference.md
    │       ├── /code --cue tool [operation] → MCP tool Python module
    │       └── Register in skills.yaml
    │
    └── 3. USE: Call MCP tool(s) via the toolkit
            └── Agent receives structured response; never sees raw credentials
```

### What Replaced the Old Model

The previous lifecycle started with probe scripts (`scripts/test_*.py`) and
optionally promoted them to tools. This created fragmentation: scripts
accumulated, were never promoted, and agents couldn't discover existing
capabilities.

**Old:** Probe script → Evaluate → Maybe promote → Maybe register
**New:** Check registry → Use existing OR create toolkit → Always registered

Standalone service scripts are prohibited. See §6 for the legacy migration path.

---

## 2. DISCOVERY PROTOCOL (Step 1)

Before any service interaction, the agent MUST check the skill registry.

### Procedure

1. **READ** `cue/.cue/registry/skills.yaml`
2. **MATCH** the target service against registry `keywords` (case-insensitive)
3. **IF match found**, check whether the specific operation exists in the toolkit's `operations` list
4. **IF operation exists**, call the MCP tool directly with the appropriate parameters
5. **IF toolkit exists but operation missing**, trigger `/code --cue tool [service]_[operation]`
6. **IF no toolkit found**, trigger `/code --cue skill [service]-toolkit`

### Match Priority

When multiple toolkits match the user's keywords:
- Prefer `status: active` over `status: planned`
- Prefer toolkits whose `service` matches the target service name
- If ambiguous, present options to the user

### Registry Not Found

If `skills.yaml` does not exist, this is a system configuration issue.
Suggest: `"Skill registry not found. Run /update to configure."`

---

## 3. TOOLKIT CREATION PROTOCOL (Step 2)

When discovery fails (no toolkit or missing operation), creation is mandatory
before proceeding with the user's request.

### New Toolkit (Service Not Covered)

1. Create the skill directory: `cue/.cursor/skills/<service>-toolkit/`
2. Create `SKILL.md` from the template (`cue/.cursor/skills/_template/SKILL.md`)
   using the toolkit variant (with Environment Targets and Operations Table)
3. Create `reference.md` with API patterns, auth flows, and schemas
4. Create at least one MCP tool in `.cursor/skills/<service>-toolkit/tools/<operation>.py`
5. Register in `.cursor/mcp-server/server.py`
6. Register in `cue/.cue/registry/skills.yaml`
7. Proceed with the original user request using the new tool

### New Operation (Toolkit Exists, Operation Missing)

1. Create the MCP tool: `.cursor/skills/<service>-toolkit/tools/<operation>.py`
2. Register in `.cursor/mcp-server/server.py`
3. Update the toolkit's `SKILL.md` Operations Table
4. Update the toolkit's entry in `skills.yaml`
5. Proceed with the original user request

---

## 4. MCP TOOL PATTERN

### File Location

```
.cursor/skills/<service>-toolkit/tools/<tool_name>.py
```

### Required Structure

Every MCP tool module follows the `register(mcp)` pattern established
by existing tools (see toolkit tools in `.cursor/skills/*/tools/`):

```python
from __future__ import annotations

import logging
from mcp.server.fastmcp import FastMCP
from _vault import get_resolver, redact

logger = logging.getLogger(__name__)


def register(mcp: FastMCP) -> None:
    """Register <tool_name> tools on the MCP server."""

    @mcp.tool()
    def tool_name(
        param1: str,
        env: str = "prod",
    ) -> dict:
        """One-line description of what this tool does.

        Args:
            param1: Description.
            env: Target environment (prod, stage).

        Returns:
            A dict with structured results.
        """
        resolver = get_resolver()
        cred = resolver.get_credential(f"service.api_token_{env}")
        # ... tool logic ...
        return {"status": "ok", "data": result}
```

### Rules

1. **Credential isolation** — the tool resolves credentials internally via
   `_vault.get_resolver()`. The agent never receives raw secrets.
2. **Environment parameter** — every service tool accepts `env: str` with
   default `"prod"` for environment-aware credential resolution.
3. **Structured return** — always return a `dict` with predictable keys.
   Include `"status"` and either `"data"` or `"error"`.
4. **Registration** — tools are auto-discovered by `.cursor/mcp-server/server.py`
   from toolkit `tools/` directories.
5. **Logging** — use `logging.getLogger(__name__)`, not `print()`.
6. **Type hints** — all function signatures fully typed.
7. **Timeouts** — HTTP calls use a 30s timeout by default.

### Auto-Discovery

Tools placed in `.cursor/skills/<toolkit>/tools/` are auto-discovered by
`.cursor/mcp-server/server.py`. No manual registration is needed.

### Boilerplate

Copy from `.cursor/mcp-server/lib/_template_tool.py` and fill in the blanks.

---

## 5. SKILL PATTERN

### File Location

```
cue/.cursor/skills/<skill-name>/
├── SKILL.md          # Workflow instructions (required)
├── reference.md      # Domain knowledge (required for toolkits)
└── scripts/          # Helper scripts (optional)
```

### SKILL.md Structure

For toolkit skills, use the full template from `cue/.cursor/skills/_template/SKILL.md`
which includes **Environment Targets** and **Operations Table** sections.

For non-toolkit skills (pure orchestration/judgment), the minimal structure:

```markdown
# <Skill Name>

## Metadata
- **Name:** <skill-name>
- **Description:** One-line summary
- **Triggers:** keyword1, keyword2, keyword3

## Prerequisites
- Required MCP tools: [list tools this skill calls]
- Required credentials: [list services needed]

## Workflow
1. **Step name** — Description of what happens.
   - Tool call: `tool_name(param1, param2)`
   - Expected output: description
2. **Step name** — ...

## Output Format
Describe what the skill produces (report, staging URL, summary, etc.)

## Error Handling
- If step N fails: [recovery action]
```

### Rules

1. **Skills orchestrate, tools execute** — skills describe the *what* and
   *when*; they call MCP tools for the *how*.
2. **No embedded credentials** — skills reference tools that handle
   credentials. A skill never contains API keys or connection strings.
3. **Trigger integration** — add skill keywords to the relevant agent's
   mode table (e.g., `agent-test-python.md` §2 mode detection).
4. **Registry entry** — add to `cue/.cue/registry/skills.yaml` with
   service name, keywords, and operations list.
5. **Reference file** — toolkit skills MUST have a `reference.md` with
   API patterns, auth flows, and response schemas.

### Boilerplate

Copy from `cue/.cursor/skills/_template/SKILL.md` and fill in the blanks.

---

## 6. LEGACY MIGRATION

### Existing Standalone Scripts

Scripts in `scripts/test_*.py` that interact with external services should be
migrated into toolkit tools. The migration path:

1. **Identify** which service the script targets
2. **Check** if a toolkit exists for that service
3. **If yes:** Port the script's logic into a new MCP tool within the existing toolkit
4. **If no:** Create the toolkit, then port the logic
5. **Archive** the original script to `scripts/_archive/`
6. **Verify** the toolkit entry in `skills.yaml` covers the script's capabilities

### Probe Scripts After Migration

After all service toolkits are created (Phase 2+), the Explore mode in
`agent-test-python.md` no longer generates standalone scripts. All service
testing goes through toolkit MCP tools.

### Transition Period

During the transition (toolkits being built), the Test Agent may still
generate temporary exploration scripts for services that lack toolkits.
These scripts:
- Live for one session only
- Are NOT committed to version control
- MUST trigger a toolkit creation request before the session ends

---

## 7. ENFORCEMENT

| Rule | Enforced By | Gate |
|------|-------------|------|
| Registry check before new service interaction | All Agents + `cue-engineering.mdc` | Mandatory |
| Toolkit-First lifecycle (no standalone scripts for services) | Test Agent + Code Agent | REJECT if standalone script for known service |
| Tool follows `register(mcp)` pattern | Review Agent | WARN if non-conformant |
| Skill follows SKILL.md pattern (with toolkit sections for service skills) | Review Agent | WARN if non-conformant |
| Registry updated after toolkit creation | Code Agent | Mandatory (REJECT if missing) |
| Environment parameter on service tools | Review Agent | REJECT if missing |
| reference.md present for toolkit skills | Review Agent | WARN if missing |
