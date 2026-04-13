# IMPLEMENTATION PLAN: api-knowledge-ingestion

> **REQUIRED AGENTS:** Spec (Python) -> Code (Python) -> Review (Python)
> **STATUS:** Verified (Code + Review complete — 47 tests pass, 0 REJECT, 1 advisory WARN)
> **LANGUAGE:** Python
> **PACKAGE:** `scripts/`, `docs/_ai_system/knowledge/`, agent upgrades

## 1. Context & Goal

### Problem
When building integrations with external APIs (ML platform APIs, identity providers, ExternalCRM, etc.), the Cue Coding Agents have zero knowledge of those APIs. The user must paste raw documentation into chat, manually explain endpoints, and hope the agent infers the correct payloads. This is slow, error-prone, and wastes context window space.

### Solution
Create a **Knowledge Ingestion** capability for the Cue hub that:
1. Establishes a convention for storing structured API documentation ("API Maps") in the Cue hub
2. Provides an automation script that converts OpenAPI/Swagger specs into API Maps
3. Upgrades the Coding Agents (Python and React) to automatically load relevant API Maps when a user references a known project or external API

### Why It Matters
- **Accuracy:** Agent generates correct HTTP methods, paths, request payloads, and response handling
- **Speed:** No need to paste docs into chat — the agent already knows the API
- **Consistency:** All generated client code follows the same patterns for a given API
- **Reusability:** One API Map serves every engineer on the project across all chat sessions

---

## 2. Package Structure

### New Files & Directories

```
docs/_ai_system/knowledge/
├── README.md                            # Convention docs, how to add new maps
└── api-map-[project-slug].md            # One per external API (e.g., api-map-ml-api.md)

scripts/
└── map_api.py                           # OpenAPI → API Map generator
```

### Modified Files

```
docs/_ai_system/agents/
├── agent-coding-python.md               # Add Knowledge Loading section
└── agent-coding.md                      # Add Knowledge Loading section (React)

docs/_ai_system/agents/agent-coding-go.md  # Add Knowledge Loading section (Go)

scripts/install-cue.ts                   # Add knowledge/ to DOCS_DIRS_TO_CREATE + copy script

.cursorrules                             # Add knowledge mention detection hint (optional)

docs/_ai_system/rule_registry.md         # Update Standards table with Knowledge convention
```

---

## 3. Data Models

### A. API Map Metadata (parsed by `map_api.py`)

```python
from dataclasses import dataclass, field
from enum import StrEnum


class HttpMethod(StrEnum):
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    PATCH = "PATCH"
    DELETE = "DELETE"


@dataclass(frozen=True)
class EndpointParam:
    """A single query/path/header parameter."""
    name: str
    location: str          # "path" | "query" | "header"
    type: str              # JSON Schema type string
    required: bool = False
    description: str = ""


@dataclass(frozen=True)
class EndpointSpec:
    """One API endpoint distilled to what a Coding Agent needs."""
    method: HttpMethod
    path: str
    summary: str
    description: str = ""
    parameters: tuple[EndpointParam, ...] = ()
    request_body_schema: dict | None = None
    response_schema: dict | None = None
    auth_required: bool = True
    tags: tuple[str, ...] = ()


@dataclass
class CapabilityDomain:
    """A group of related endpoints (derived from OpenAPI tags)."""
    name: str
    description: str = ""
    intents: list["UserIntent"] = field(default_factory=list)


@dataclass
class UserIntent:
    """A human-readable action mapped to an endpoint."""
    intent: str               # e.g., "Fetch case details by ID"
    endpoint: EndpointSpec
    example_payload: str = ""  # JSON string, optional


@dataclass
class ApiMap:
    """The top-level structure of a generated API Map."""
    project_name: str
    base_url: str
    version: str
    auth_scheme: str           # e.g., "Bearer token", "OAuth2", "API Key"
    auth_header: str           # e.g., "Authorization: Bearer {token}"
    domains: list[CapabilityDomain] = field(default_factory=list)
    generated_from: str = ""   # Source URL or file path
    generated_at: str = ""     # ISO timestamp
```

### B. Knowledge Index (in-memory, built by Coding Agent on load)

```python
@dataclass
class KnowledgeEntry:
    """Registry entry mapping project names/aliases to their API Map file."""
    project_name: str
    aliases: tuple[str, ...]    # e.g., ("ML API", "ml-api", "Knowledge Service")
    map_file: str               # Relative path: "docs/_ai_system/knowledge/api-map-ml-api.md"
```

---

## 4. Protocol Contracts

### A. API Map Generator (`scripts/map_api.py`)

```python
from typing import Protocol
from pathlib import Path


class OpenApiSource(Protocol):
    """Reads an OpenAPI spec from URL or file."""
    def load(self) -> dict:
        """Return parsed OpenAPI JSON as a dict."""
        ...


class ApiMapRenderer(Protocol):
    """Renders an ApiMap into Markdown."""
    def render(self, api_map: ApiMap) -> str:
        """Return the complete Markdown string for the API Map."""
        ...


class ApiMapGenerator(Protocol):
    """Orchestrates: load spec → parse → render → write."""
    def generate(
        self,
        source: str,
        project_name: str,
        output_dir: Path,
    ) -> Path:
        """Generate API Map file. Returns path to the created .md file."""
        ...
```

### B. Knowledge Loader (embedded in Coding Agent logic, not a separate service)

```python
class KnowledgeLoader(Protocol):
    """Scans knowledge/ directory and matches project references."""
    def scan(self, knowledge_dir: Path) -> list[KnowledgeEntry]:
        """Discover all API Maps and build the index."""
        ...

    def match(self, user_text: str, index: list[KnowledgeEntry]) -> list[str]:
        """Return paths to API Map files whose project name/alias appears in user_text."""
        ...
```

> **Note:** The KnowledgeLoader protocol is defined for spec clarity. In practice, the Coding Agent loads maps by reading the knowledge/ directory and scanning file headers — this is instruction-based, not code-based.

---

## 5. Custom Exceptions

```python
class KnowledgeError(Exception):
    """Base for all knowledge ingestion errors."""


class OpenApiParseError(KnowledgeError):
    """Failed to parse the OpenAPI/Swagger spec."""
    def __init__(self, source: str, reason: str) -> None:
        super().__init__(f"Failed to parse OpenAPI spec from {source}: {reason}")
        self.source = source
        self.reason = reason


class UnsupportedSpecVersionError(KnowledgeError):
    """OpenAPI spec version is not supported."""
    def __init__(self, version: str) -> None:
        super().__init__(f"Unsupported OpenAPI version: {version}. Supported: 3.0.x, 3.1.x, 2.0 (Swagger)")
        self.version = version


class ApiMapWriteError(KnowledgeError):
    """Failed to write the API Map file."""
    def __init__(self, path: str, reason: str) -> None:
        super().__init__(f"Failed to write API Map to {path}: {reason}")
        self.path = path
        self.reason = reason
```

---

## 6. API Map Format (The Standard)

This is the Markdown format that `map_api.py` produces and Coding Agents consume.

### Template

```markdown
# API KNOWLEDGE BASE: [Project Name]

> **Base URL:** `https://api.example.com`
> **Version:** v1.0.0
> **Auth:** Bearer token via `Authorization: Bearer {token}`
> **Source:** [OpenAPI spec URL or file path]
> **Generated:** [ISO timestamp]
> **Aliases:** [comma-separated names the user might say — e.g., "ML API, Knowledge Service, ml-api"]

---

## [Capability Domain] (from OpenAPI tags)

### [User Intent] (from operation summary/description)

* **Endpoint:** `METHOD /path/{param}`
* **Auth:** Required | Optional | None
* **Parameters:**
  | Name | In | Type | Required | Description |
  |------|----|------|----------|-------------|
  | param | path | string | Yes | Description |

* **Request Body:**
```json
{
  "field": "type — description"
}
```

* **Response (200):**
```json
{
  "data": { ... },
  "meta": { ... }
}
```

* **Errors:**
  | Code | Meaning |
  |------|---------|
  | 404 | Resource not found |
  | 422 | Validation error |

---
```

### Example (Partial — for a hypothetical ML platform API)

```markdown
# API KNOWLEDGE BASE: ML API

> **Base URL:** `https://ml-api.example.com/api`
> **Version:** v2.0.0
> **Auth:** Bearer token via `Authorization: Bearer {token}`
> **Source:** `https://ml-api.example.com/api/openapi.json`
> **Generated:** 2026-02-17T12:00:00Z
> **Aliases:** ML API, Knowledge Service, ml-api, example-ml-app

---

## Document Ingestion

### Ingest a new document into the knowledge base

* **Endpoint:** `POST /v2/documents/ingest`
* **Auth:** Required
* **Request Body:**
```json
{
  "source_url": "string — URL to the document",
  "collection_id": "string — Target collection UUID",
  "metadata": {
    "title": "string — Document title",
    "tags": ["string — Categorization tags"]
  }
}
```

* **Response (201):**
```json
{
  "data": {
    "document_id": "string",
    "status": "processing",
    "created_at": "2026-02-17T12:00:00Z"
  },
  "meta": {
    "request_id": "string"
  }
}
```

---

## Document Query

### Search documents by semantic query

* **Endpoint:** `POST /v2/documents/query`
* **Auth:** Required
* **Request Body:**
```json
{
  "query": "string — Natural language question",
  "collection_id": "string — Collection to search",
  "top_k": "integer — Number of results (default: 5)",
  "filters": {
    "tags": ["string — Filter by tags"]
  }
}
```

* **Response (200):**
```json
{
  "data": {
    "results": [
      {
        "document_id": "string",
        "chunk_text": "string — Relevant excerpt",
        "score": 0.95,
        "metadata": { "title": "string", "source_url": "string" }
      }
    ]
  },
  "meta": {
    "request_id": "string",
    "total_count": 42
  }
}
```
```

---

## 7. `scripts/map_api.py` — Script Specification

### Purpose
CLI tool that reads an OpenAPI/Swagger spec and produces a structured Markdown API Map.

### Interface

```
Usage:
    python scripts/map_api.py <source> --name <project-name> [options]

Arguments:
    source              URL or local file path to OpenAPI/Swagger JSON

Options:
    --name, -n          Project name (used in header and filename)
    --output, -o        Output directory (default: docs/_ai_system/knowledge/)
    --aliases, -a       Comma-separated project aliases (e.g., "ML API,Knowledge Service")
    --format            Output format: "markdown" (default) | "json" (future)
    --version           Show script version
    --help              Show help

Examples:
    python scripts/map_api.py https://api.example.com/openapi.json --name ml-api --aliases "ML API,Knowledge Service"
    python scripts/map_api.py ./docs/references/design/openapi.json --name example-backend
```

### Processing Pipeline

1. **Load** — Fetch from URL (`httpx`) or read from local file (`pathlib`)
2. **Validate** — Check OpenAPI version (support 2.0/Swagger, 3.0.x, 3.1.x)
3. **Parse** — Extract:
   - Server base URL
   - Security schemes → auth_scheme, auth_header
   - Paths + operations → group by tag into CapabilityDomains
   - Operation summary → UserIntent.intent
   - Request body `$ref` → resolve and flatten to JSON example
   - Response `$ref` → resolve and flatten to JSON example
   - Parameters → EndpointParam list
4. **Render** — Apply the API Map Markdown template (Section 6)
5. **Write** — Save to `{output_dir}/api-map-{slugified-name}.md`

### Dependencies (for `map_api.py`)

```
httpx>=0.27,<1.0         # HTTP client for URL fetching (async-capable, modern)
```

> No other external dependencies. Uses stdlib `json`, `pathlib`, `argparse`, `datetime`, `re`.

### Module Layout (within `scripts/`)

```
scripts/
└── map_api.py            # Single-file script (~300-350 lines)
```

> **Rationale:** This is a developer tool, not a service. A single well-structured file is appropriate. If it grows beyond 400 lines, split into `scripts/map_api/` package.

---

## 8. Coding Agent Integration — Knowledge Loading Protocol

### The Rule (added to all Coding Agents)

The following section will be added to `agent-coding-python.md`, `agent-coding.md` (React), and `agent-coding-go.md`:

```markdown
## [NEW SECTION]. KNOWLEDGE LOADING PROTOCOL

### When to Load
During the REQUIRED CONTEXT step (Section 1), ALSO check:
1. Does `docs/_ai_system/knowledge/` exist?
2. Does it contain any `api-map-*.md` files?

If YES:
1. Read the **Aliases** line from each API Map header
2. If the user's request mentions any alias (case-insensitive), load that API Map into context
3. Use the API Map to:
   - Generate correct endpoint paths and HTTP methods
   - Use the documented request body schema for payloads
   - Handle responses according to the documented response schema
   - Apply the documented auth pattern (Bearer token, API key, etc.)

### Matching Rules
- Match is case-insensitive on project name and aliases
- If multiple maps match, load all of them
- If no maps match but the user references an external API, suggest:
  "No API Map found for [name]. Generate one with: `python scripts/map_api.py <openapi-url> --name [name]`"

### Example
User says: "Write a function that fetches case details from the ML API"
1. Agent scans knowledge/ → finds `api-map-ml-api.md` (Aliases: ML API, Knowledge Service)
2. Agent loads the Document Query domain
3. Agent generates code using the exact endpoint, payload, and response structure from the map
```

### Supervisor Hint (Optional Enhancement)

Add a note to `.cursorrules` Section 1 (Context Loading):

```markdown
### Knowledge Loading (All Languages)
If the user references an external API or project name:
* **CHECK:** `docs/_ai_system/knowledge/` for matching API Maps
* **LOAD:** Matching map files into Coding Agent context
```

---

## 9. Install Script Updates

### Changes to `scripts/install-cue.ts`

**1. Add knowledge directory to `DOCS_DIRS_TO_CREATE`:**

```typescript
const DOCS_DIRS_TO_CREATE = [
  'docs/_ai_system/agents',
  'docs/_ai_system/standards',
  'docs/_ai_system/templates',
  'docs/_ai_system/knowledge',        // <-- NEW
  'docs/plans/active',
  'docs/plans/archive',
  'docs/features/assets',
  '.jira/pending',
  '.jira/processed',
];
```

**2. Add knowledge README and script to `FILES_TO_COPY`:**

```typescript
// In FILES_TO_COPY array:

// Brain - Knowledge
{ src: 'docs/_ai_system/knowledge/README.md', dest: 'docs/_ai_system/knowledge/README.md' },

// Scripts
{ src: 'scripts/map_api.py', dest: 'scripts/map_api.py' },
```

**3. Add knowledge directory `.gitkeep`:**

```typescript
createGitkeep(path.join(targetPath, 'docs/_ai_system/knowledge'));
```

---

## 10. Knowledge Directory README

Create `docs/_ai_system/knowledge/README.md`:

```markdown
# API Knowledge Base

> **Purpose:** Stores structured API Maps that Coding Agents reference when generating integration code.

## How It Works

1. Generate an API Map from an OpenAPI spec:
   ```bash
   python scripts/map_api.py <openapi-url-or-file> --name <project-name> --aliases "Alias1,Alias2"
   ```

2. The generated file lands here as `api-map-<project-name>.md`

3. When you tell the Coding Agent to "call the [ProjectName] API", it automatically:
   - Scans this directory for matching API Maps
   - Loads the relevant map into context
   - Generates code with correct endpoints, payloads, and auth patterns

## Adding Maps Manually

If you don't have an OpenAPI spec, create `api-map-<name>.md` following the format in any existing map file.

**Required header fields:**
- `Project Name` — The canonical name
- `Base URL` — The API base URL
- `Auth` — Authentication pattern
- `Aliases` — Comma-separated names the user might say

## Files in This Directory

| File | API | Last Updated |
|------|-----|-------------|
| *(auto-populated as maps are added)* | | |
```

---

## 11. Rule Registry Update

Add to the **Standards & Protocols** table in `docs/_ai_system/rule_registry.md`:

```markdown
| **Knowledge Base** | API Maps for Coding Agent context | All Languages | `docs/_ai_system/knowledge/README.md` | ✅ Active |
```

---

## 12. Definition of Done

- [ ] `docs/_ai_system/knowledge/` directory convention established with README.md
- [ ] API Map Markdown format defined and documented (Section 6)
- [ ] `scripts/map_api.py` implemented:
  - [ ] Accepts URL or local file path for OpenAPI/Swagger JSON
  - [ ] Supports OpenAPI 2.0 (Swagger), 3.0.x, and 3.1.x
  - [ ] Groups endpoints by tags into Capability Domains
  - [ ] Maps operation summaries to User Intents
  - [ ] Resolves `$ref` in request/response schemas
  - [ ] Generates Markdown API Map matching the defined format
  - [ ] CLI interface with `--name`, `--output`, `--aliases` options
  - [ ] Type hints on ALL function signatures
  - [ ] Dependency injection (source loader is protocol-based)
  - [ ] Custom exceptions defined (Section 5)
  - [ ] No `utils.py` / `helpers.py`
- [ ] `agent-coding-python.md` updated with Knowledge Loading Protocol
- [ ] `agent-coding.md` (React) updated with Knowledge Loading Protocol
- [ ] `agent-coding-go.md` updated with Knowledge Loading Protocol
- [ ] `scripts/install-cue.ts` updated:
  - [ ] `knowledge/` added to `DOCS_DIRS_TO_CREATE`
  - [ ] Knowledge README added to `FILES_TO_COPY`
  - [ ] `map_api.py` added to `FILES_TO_COPY`
- [ ] `docs/_ai_system/rule_registry.md` updated with Knowledge Base entry
- [ ] `.cursorrules` updated with knowledge loading hint in Context Loading section
- [ ] Configuration via CLI args (no hardcoded URLs or project names)
- [ ] Tests planned (pytest, fixtures, parametrize):
  - [ ] Test OpenAPI 2.0, 3.0, 3.1 parsing
  - [ ] Test `$ref` resolution (nested, circular-safe)
  - [ ] Test Markdown rendering output
  - [ ] Test CLI argument parsing
  - [ ] Test alias matching logic

---

## 13. Step-by-Step Execution

### Phase 1: Foundation (Knowledge Directory)
1. Create `docs/_ai_system/knowledge/README.md` with convention documentation
2. Update `docs/_ai_system/rule_registry.md` with Knowledge Base entry in Standards table

### Phase 2: API Map Generator Script
3. Create `scripts/map_api.py` with the full processing pipeline:
   - OpenAPI source loading (URL via httpx, local file via pathlib)
   - Spec version detection and validation
   - Path/operation parsing with tag-based grouping
   - `$ref` resolution for request body and response schemas
   - Markdown rendering using the API Map template
   - CLI interface via argparse
4. Create `tests/unit/test_map_api.py` with parametrized tests for:
   - OpenAPI 2.0, 3.0, 3.1 parsing
   - `$ref` resolution (simple, nested)
   - Markdown output validation
   - CLI argument parsing
   - Error handling (bad URLs, malformed JSON, unsupported versions)

### Phase 3: Coding Agent Upgrades
5. Add Knowledge Loading Protocol section to `agent-coding-python.md`
6. Add Knowledge Loading Protocol section to `agent-coding.md` (React)
7. Add Knowledge Loading Protocol section to `agent-coding-go.md`

### Phase 4: Infrastructure Updates
8. Update `scripts/install-cue.ts`:
   - Add `docs/_ai_system/knowledge` to `DOCS_DIRS_TO_CREATE`
   - Add knowledge README to `FILES_TO_COPY`
   - Add `map_api.py` to `FILES_TO_COPY`
   - Add `.gitkeep` for knowledge directory
9. Update `.cursorrules` Section 1 with knowledge loading hint

### Phase 5: Validation
10. Generate a test API Map from an existing OpenAPI spec (e.g., `example-backend/docs/references/design/openapi.json`) to validate the full pipeline
11. Verify Coding Agent can find and reference the generated map

---

## 14. Risk & Considerations

| Risk | Mitigation |
|------|-----------|
| Large OpenAPI specs produce huge Markdown files that blow context windows | Add `--max-endpoints` flag to cap output; prioritize by tags the user specifies |
| `$ref` resolution hits circular references | Implement depth limit (max 10 levels); replace cycles with `"[circular ref]"` |
| User says an API name that matches multiple maps | Load all matches; Coding Agent prefixes output with which map it used |
| OpenAPI spec has no tags | Fall back to grouping by first path segment (e.g., `/users/*` → "Users") |
| Script requires network access for URL sources | Document that `httpx` is needed; local file path always works offline |

---

## Jira Tracking

*(Auto-generated by Spec Agent — see `.jira/pending/create-story-api-knowledge-ingestion-*.json`)*
