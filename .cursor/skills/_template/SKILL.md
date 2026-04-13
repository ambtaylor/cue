# <Skill Name>

> Copy this template to `cue/.cursor/skills/<skill-name>/SKILL.md` and fill
> in the sections below. See `docs/_ai_system/standards/tool-skill-promotion.md` §5
> for the full Skill pattern, and `docs/_ai_system/standards/service-toolkit.md`
> for the Toolkit variant.

## Metadata

- **Name:** `<skill-name>`
- **Description:** One-line summary of what this skill does.
- **Service:** `<service-name>` *(toolkit only — omit for non-toolkit skills)*
- **Triggers:** keyword1, keyword2, keyword3
- **Version:** 1.0

## Environment Targets

> *Toolkit skills only.* Omit this section for non-toolkit skills.

| Environment | Base URL | Credential Path | Auth Method |
|-------------|----------|-----------------|-------------|
| `prod` | `https://api.service.com` | `service.api_token` | OAuth / API Key |
| `stage` | `https://stage.service.com` | `service.stage_token` | API Key |
| `dev` | `http://localhost:8080` | *(none)* | None |

## Operations

> *Toolkit skills only.* Lists every MCP tool this toolkit exposes.
> Omit for non-toolkit skills.

| Operation | MCP Tool | Parameters | Returns | Env |
|-----------|----------|------------|---------|-----|
| Read resource | `service_read` | `id: str, env: str` | `{status, data: {...}}` | prod, stage |
| Write resource | `service_write` | `payload: dict, env: str` | `{status, id, url}` | prod, stage |

## Prerequisites

### Required MCP Tools

| Tool | Purpose |
|------|---------|
| `tool_name` | What this tool provides to the workflow |

### Required Credentials

| Service | Credential Path | Notes |
|---------|----------------|-------|
| `service_name` | `service.api_token` | Resolved via vault chain |

### Required Knowledge

- `docs/_ai_system/knowledge/<api-map>.md` — API map for the target service

## Workflow

### Step 1: <Step Name>

**What:** Description of what happens in this step.

**Tool call:**
```
tool_name(param1="value", param2="value")
```

**Expected output:** Description of what the tool returns.

**On failure:** Recovery action (retry, ask user, skip).

### Step 2: <Step Name>

**What:** Description of what happens in this step.

**Input:** Output from Step 1.

**Tool call:**
```
another_tool(data=step1_output)
```

**Expected output:** Description.

### Step 3: <Report / Final Output>

**What:** Compile results and present to the user.

**Output format:**
```
<Skill Name> Results:
- [key finding 1]
- [key finding 2]

Artifacts:
- [URL or file path to generated output]
```

## Output Format

Describe the complete output structure:

```json
{
  "summary": "One-line result",
  "details": { ... },
  "artifacts": ["url1", "path2"]
}
```

## Error Handling

| Failure Point | Recovery |
|---------------|----------|
| Credential not found | Report missing service; suggest `python scripts/init-vault.py` |
| API timeout | Retry once with 60s timeout; report if still failing |
| Tool returns error | Log the error; skip step or ask user depending on severity |

## Reference Files

- `reference.md` — Domain-specific knowledge (schemas, API patterns, report formats)
- `tools/` — Co-located MCP tool scripts (auto-discovered by `.cursor/mcp-server/server.py`)
