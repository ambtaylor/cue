# API Knowledge Base

> **Purpose:** Stores structured API Maps that Coding Agents reference when generating integration code.

## How It Works

1. Generate an API Map from an OpenAPI spec:
   ```bash
   python scripts/map_api.py <openapi-url-or-file> --name <project-name> --aliases "Alias1,Alias2"
   ```

2. Prefer landing project-specific maps in **`docs/projects/{project}/knowledge/api-map-<name>.md`** on the hub. Hub-shared templates may still use this directory.

3. When you tell the Coding Agent to "call the [ProjectName] API", it automatically:
   - Scans **`docs/projects/{active-project}/knowledge/`** first, then this directory
   - Loads the relevant map into context
   - Generates code with correct endpoints, payloads, and auth patterns

See **`docs/_ai_system/standards/control-plane-paths.md`**.

## Adding Maps Manually

If you don't have an OpenAPI spec, create `api-map-<name>.md` following the format in any existing map file.

**Required header fields:**
- `Project Name` — The canonical name
- `Base URL` — The API base URL
- `Auth` — Authentication pattern
- `Aliases` — Comma-separated names the user might say

## Hub-shared files in this directory

| File | API | Notes |
|------|-----|-------|
| `api-map-litellm.md` | LiteLLM | Multi-project |
| `api-map-sample-legacy-crm.md` | Sample | Template |
| `api-map-sample-orders.md` | Sample | Template |
| `api-map-sample-support.md` | Sample | Template |
| `specs/` | OpenAPI fragments | Templates |

Project-specific maps (**ML platform**, **ExternalCRM proxy**, **design-system nav**, **DesignSystem**, etc.) are under **`docs/projects/{project}/knowledge/`** — see **`docs/projects/MANIFEST.md`**.
