# Structurizr Toolkit

## Metadata

- **Name:** `structurizr-toolkit`
- **Description:** Manage interaction with Structurizr instances — push workspaces, render DSL to images, and check instance health.
- **Triggers:** structurizr, deploy diagram, render dsl, push workspace, structurizr health
- **Version:** 2.0

## Operations

| Operation | MCP Tool | Parameters | Returns |
|-----------|----------|------------|---------|
| Push workspace | `structurizr_push` | `file_path: str, instance_url: str, api_key?: str, workspace_id?: int` | `{status, data: {pushed, url}}` |
| Health check | `structurizr_health` | `instance_url: str` | `{status, data: {healthy, version?, detail?}}` |
| Render to image | `structurizr_render` | `file_path: str, output_dir: str, format?: str` | `{status, data: {files, output_dir}}` |

## Prerequisites

### Structurizr CLI (Required for push and render)

This toolkit uses the shared CLI helper (`_structurizr_cli.py` from dac-toolkit) for CLI binary discovery and invocation. Install the CLI via:

```bash
npm install -g @structurizr/cli
```

Or download the JAR from [structurizr/cli releases](https://github.com/structurizr/cli/releases).

**Push behavior:** On-Premises push delegates to the CLI `push` command. If the CLI is not installed, falls back to a raw HTTP PUT via `urllib.request`. Lite push relies on Docker volume mount auto-reload (no CLI needed).

**Render behavior:** Rendering requires the CLI — there is no fallback for image export.

**vNext migration:** The Structurizr CLI was archived Feb 2026 (latest: v2025.11.09). Its successor "Structurizr vNext" provides the same commands. All CLI invocation is centralized in `dac-toolkit/tools/_structurizr_cli.py` — migrating to vNext requires only updating the binary name in that single file.

### Required MCP Tools

| Tool | Purpose |
|------|---------|
| `structurizr_push` | Push workspace.dsl to a Structurizr Lite/On-Premises instance (CLI with urllib fallback) |
| `structurizr_health` | Check Structurizr instance availability and version |
| `structurizr_render` | Render DSL to PNG/SVG via Structurizr CLI (no fallback) |

### Required Dependencies

| Dependency | Purpose | Install |
|------------|---------|---------|
| Structurizr CLI | Push (On-Premises) and rendering | `npm install -g @structurizr/cli` or download JAR |
| Docker (optional) | Running Structurizr Lite locally | `docker pull structurizr/lite` |

### Required Credentials

| Credential | Source | When Needed |
|------------|--------|-------------|
| `structurizr.api_key` | Vault | Only for Structurizr On-Premises push (not Lite) |
| `structurizr.workspace_id` | Vault or parameter | Only for On-Premises push |

## Workflow

### Push Workspace

**What:** Push a workspace.dsl file to a Structurizr instance (Lite or On-Premises). For Lite instances, this confirms the Docker volume mount is live (auto-reload). For On-Premises, this delegates to the CLI `push` command with a `urllib.request` HTTP PUT fallback if the CLI is absent.

**Tool call:**
```
structurizr_push(
    file_path="/path/to/workspace.dsl",
    instance_url="http://localhost:8080"
)
```

### Health Check

**What:** Verify a Structurizr instance is running and responsive.

**Tool call:**
```
structurizr_health(instance_url="http://localhost:8080")
```

### Render to Image

**What:** Render workspace.dsl to static images (PNG or SVG) using Structurizr CLI. Requires the CLI to be installed (no fallback). Uses the shared CLI helper for binary discovery with `shell=False` subprocess invocation.

**Tool call:**
```
structurizr_render(
    file_path="/path/to/workspace.dsl",
    output_dir="/path/to/output",
    format="png"
)
```

### Typical Agent Workflow

1. **Publisher Agent:** Calls `structurizr_health` to verify instances are up, then `structurizr_render` for archival images, then `structurizr_push` to deploy to both public and internal instances.

## Output Format

All tools return `{status, data}` or `{status, error}`.

## Error Handling

| Failure Point | Recovery |
|---------------|----------|
| Instance unreachable | Return error; suggest checking Docker/URL |
| CLI not installed (push) | Fall back to `urllib.request` HTTP PUT for On-Premises; Lite does not need CLI |
| CLI not installed (render) | Return error with install instructions (no fallback) |
| CLI timeout | Return error; suggest checking DSL file size and CLI installation |
| Render fails | Return CLI stderr for diagnosis |
| API key missing | Return error; suggest vault configuration |

## Internal Architecture

| Module | Purpose |
|--------|---------|
| `dac-toolkit/tools/_structurizr_cli.py` | Shared CLI helper — used by push and render for binary discovery and invocation |

Push and render import `_structurizr_cli` for `find_cli()` and `cli_push()`. All subprocess calls use `shell=False` with argument lists.

## Reference Files

- `docs/_ai_system/standards/dac-architecture.md` — Presentation layer, deployment targets
- `docs/plans/active/dac-library-remediation.md` — CLI delegation plan and I/O contracts
- `tools/` — Co-located MCP tool scripts
