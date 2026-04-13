# DaC Toolkit

## Metadata

- **Name:** `dac-toolkit`
- **Description:** Read, parse, validate, and mutate Structurizr DSL workspace files for Diagrams-as-Code architecture management.
- **Triggers:** dac, architecture diagram, workspace.dsl, structurizr, c4 model, architecture state
- **Version:** 3.0

## Operations

| Operation | MCP Tool | Parameters | Returns |
|-----------|----------|------------|---------|
| Read architecture state | `dac_read_state` | `file_path: str` | `{status, data: {workspace, containers, components, relationships, views, tags}}` |
| Validate DSL | `dac_validate` | `file_path: str` | `{status, data: {valid, errors, warnings}}` |
| Upsert container | `dac_upsert_container` | `file_path, variable, name, description, technology, tags, group?` | `{status, data: {action, variable}}` |
| Upsert component | `dac_upsert_component` | `file_path, container_variable, variable, name, description, technology, tags` | `{status, data: {action, variable}}` |
| Define relationship | `dac_define_relationship` | `file_path, source, destination, description, technology` | `{status, data: {action, source, destination}}` |
| Remove element | `dac_remove_element` | `file_path, element_type, variable` | `{status, data: {action, element_type, variable, lines_removed, relationships_removed}}` |
| Diff DSL | `dac_diff` | `file_path_a, file_path_b` | `{status, data: {summary, delta}}` |

## Prerequisites

### Structurizr CLI (Recommended)

The toolkit delegates structural validation, reading, and diffing to the **Structurizr CLI** for authoritative DSL parsing. Install via:

```bash
npm install -g @structurizr/cli
```

Or download the JAR from [structurizr/cli releases](https://github.com/structurizr/cli/releases).

**Fallback behavior:** All tools work without the CLI installed. When absent, tools fall back to built-in regex parsing and emit a warning suggesting CLI installation. The CLI provides higher-fidelity parsing (handles `!include`, `!const`, escaped quotes, multi-line descriptions) that regex cannot match.

**vNext migration:** The Structurizr CLI was archived Feb 2026 (latest: v2025.11.09). Its successor "Structurizr vNext" provides the same commands. All CLI invocation is centralized in `_structurizr_cli.py` — migrating to vNext requires only updating the binary name in that single file.

### Required MCP Tools

| Tool | Purpose |
|------|---------|
| `dac_read_state` | Parse a workspace.dsl via CLI JSON export (regex fallback) and return structured architecture state |
| `dac_validate` | Validate DSL structure via CLI (regex fallback) + Cue style-guide checks via regex |
| `dac_upsert_container` | Add or update a container declaration, with post-mutation CLI validation |
| `dac_upsert_component` | Add or update a component inside a parent container, with post-mutation CLI validation |
| `dac_define_relationship` | Add or update a relationship, with post-mutation CLI validation |
| `dac_remove_element` | Remove a container, component, or relationship, with post-mutation CLI validation |
| `dac_diff` | Compare two DSL files via CLI JSON export (regex fallback) and report structural delta |

### Required Credentials

None. DaC operates on local files only.

### Required Knowledge

- `docs/_ai_system/standards/dac-architecture.md` — D4 model, master artifact structure, lifecycle rules, dual-audience model, nested component strategy
- `docs/_ai_system/standards/dac-style-guide.md` — Visual rules, naming, colors, shapes, view classification, legends

## Workflow

### Read Architecture State

**What:** Parse a project's `workspace.dsl` file via CLI JSON export (with regex fallback) and return a structured summary of all architectural elements: containers, components, relationships, groups, views, and tags. Components are linked to their parent container.

**Tool call:**
```
dac_read_state(file_path="/path/to/project/workspace.dsl")
```

**Expected output:**
```json
{
  "status": "ok",
  "data": {
    "workspace": {"name": "Enterprise Architecture", "description": "..."},
    "containers": [
      {"variable": "controlCenter", "name": "Control Center", "description": "...", "technology": "FastAPI", "tags": ["ControlPlane", "Public"], "audience": ["Public"], "group": "Control Plane"}
    ],
    "components": [
      {"variable": "authorAgent", "name": "Author Agent", "description": "...", "technology": "LangGraph", "tags": ["Agent", "IP"], "audience": ["IP"], "parent_container": "exampleBackend"}
    ],
    "relationships": [
      {"source": "changeDetect", "destination": "eventBus", "description": "Emits change event intent", "technology": "BSON/Async"}
    ],
    "views": ["L1_ExampleApp_Context", "L2_ExampleApp_Architecture_Public"],
    "tags_used": ["Agent", "ControlPlane", "IP", "Public"],
    "tags_styled": ["Agent", "ControlPlane"]
  }
}
```

### Validate DSL

**What:** Check a `workspace.dsl` file for structural correctness and Cue style-guide compliance. Structural checks delegate to the Structurizr CLI when available; style-guide checks always use regex.

**Tool call:**
```
dac_validate(file_path="/path/to/project/workspace.dsl")
```

**Checks performed:**
- Structural (CLI or regex fallback): workspace/model/views sections, balanced braces, valid DSL syntax
- Audience: every element has at least one audience tag (Public/Internal/IP)
- View naming: all view keys use D4 prefix (L1_/L2_/L3_/L4_)
- Legend: L3 component views have a LEGEND comment block
- Style: tag-to-style alignment, camelCase identifiers, autoLayout tb, active voice relationships, 4-space indentation

### Upsert Container

**What:** Add a new container or update an existing one in the model section. Optionally places the container inside a named group.

**Tool call:**
```
dac_upsert_container(
    file_path="/path/to/workspace.dsl",
    variable="ingestService",
    name="Ingest Service",
    description="Monitors source systems for data mutations",
    technology="Python",
    tags="DataPlane,Internal",
    group="Data Plane"
)
```

### Upsert Component

**What:** Add a new component inside an existing container, or update if it already exists. The parent container must exist.

**Tool call:**
```
dac_upsert_component(
    file_path="/path/to/workspace.dsl",
    container_variable="exampleBackend",
    variable="authorAgent",
    name="Author Agent",
    description="Generates KCS articles from case data",
    technology="LangGraph",
    tags="Agent,IP"
)
```

### Define Relationship

**What:** Add a new relationship or update an existing one between two elements.

**Tool call:**
```
dac_define_relationship(
    file_path="/path/to/workspace.dsl",
    source="controlCenter",
    destination="ingestService",
    description="Commands ingestion execution",
    technology="gRPC"
)
```

### Remove Element

**What:** Remove a container, component, or relationship from the DSL. For containers and components, all referencing relationships are also removed.

**Tool call:**
```
dac_remove_element(
    file_path="/path/to/workspace.dsl",
    element_type="container",
    variable="legacyService"
)
```

For relationships, use `"source->destination"` as the variable:
```
dac_remove_element(
    file_path="/path/to/workspace.dsl",
    element_type="relationship",
    variable="controlCenter->legacyService"
)
```

### Diff DSL

**What:** Compare two DSL file versions via CLI JSON export (with regex fallback) and report structural additions, removals, and changes at the container, component, and relationship level.

**Tool call:**
```
dac_diff(
    file_path_a="/path/to/workspace.dsl.bak",
    file_path_b="/path/to/workspace.dsl"
)
```

### Typical Agent Workflow

1. **Spec Agent (Cartographer):** Reads the codebase via dac-discovery-toolkit, identifies architectural elements, outputs a spec of required DSL changes.
2. **Code Agent (Draftsman):** Calls `dac_read_state` to understand current state, uses `dac_upsert_container`/`dac_upsert_component`/`dac_define_relationship` to apply changes, calls `dac_validate` to verify.
3. **Review Agent (Inspector):** Calls `dac_validate` to confirm compliance, `dac_diff` to compare against baseline, cross-references DSL against the spec.

## Output Format

All tools return a dict with `status` ("ok" or "error") and either `data` or `error`:

```json
{
  "status": "ok",
  "data": { "...tool-specific fields..." }
}
```

## Error Handling

| Failure Point | Recovery |
|---------------|----------|
| File not found | Report the missing path; suggest checking `workspace.dsl` location |
| Malformed DSL (unbalanced braces) | Report line number and context; return partial parse results |
| CLI not installed | Fall back to regex parsing with a warning; suggest `npm install -g @structurizr/cli` |
| CLI timeout | Return error; suggest checking DSL file size and CLI installation |
| Post-mutation validation failure | Return as warnings in the response (non-blocking); agent decides whether to fix |
| Unknown tag in styles | Return as warning; agent decides whether to fix |
| Missing required section | Return as error; DSL is incomplete |
| Element not found for update/remove | Return error with element details |
| Missing audience tag on element | Return as error during validation |
| View key missing D4 prefix | Return as error during validation |
| L3 view missing legend | Return as error during validation |

## Internal Architecture

| Module | Purpose |
|--------|---------|
| `tools/_structurizr_cli.py` | Shared CLI helper — `find_cli()`, `cli_validate()`, `cli_export_json()`, `cli_push()`, `post_mutation_validate()` |
| `tools/_dsl_parser.py` | Mutation utilities — `read_dsl()`, `write_dsl()`, `find_model_section()`, `find_container_block()`, `find_element_line()`, `find_relationship_line()`, `collect_relationships_for()`, `detect_indent()` |

Reading tools (`dac_read_state`, `dac_validate`, `dac_diff`) delegate to the CLI via `_structurizr_cli.py`. Mutation tools (`dac_upsert_*`, `dac_define_relationship`, `dac_remove_element`) use `_dsl_parser.py` for text-level DSL editing and `_structurizr_cli.post_mutation_validate()` for post-write verification.

## Reference Files

- `docs/_ai_system/standards/dac-architecture.md` — D4 model, master artifact, lifecycle, dual-audience, nested components
- `docs/_ai_system/standards/dac-style-guide.md` — Colors, shapes, naming, formatting, view classification, legends
- `docs/plans/active/dac-library-remediation.md` — CLI delegation plan and I/O contracts
- `tools/` — Co-located MCP tool scripts (auto-discovered by `.cursor/mcp-server/server.py`)
