# DaC Discovery Toolkit

## Metadata

- **Name:** `dac-discovery-toolkit`
- **Description:** Discover architectural elements from repository structure — services, APIs, dependencies, and external integrations — for DaC Spec Agent consumption.
- **Triggers:** scan services, discover architecture, scan apis, scan dependencies, repo scan, architecture discovery
- **Version:** 1.0

## Operations

| Operation | MCP Tool | Parameters | Returns |
|-----------|----------|------------|---------|
| Scan services | `dac_scan_services` | `repo_path: str` | `{status, data: {services: [{name, path, technology, entry_point}]}}` |
| Scan APIs | `dac_scan_apis` | `repo_path: str, framework_hint?: str` | `{status, data: {api_boundaries: [{file, framework, routes}]}}` |
| Scan dependencies | `dac_scan_deps` | `repo_path: str` | `{status, data: {internal_deps: [{source, target, evidence}]}}` |
| Scan external integrations | `dac_scan_external` | `repo_path: str` | `{status, data: {externals: [{name, type, evidence}]}}` |

## Prerequisites

### Required MCP Tools

| Tool | Purpose |
|------|---------|
| `dac_scan_services` | Discover services from Dockerfiles, main entry points, package manifests |
| `dac_scan_apis` | Find API boundaries from framework decorators and route definitions |
| `dac_scan_deps` | Discover inter-service dependencies from imports, env vars, config files |
| `dac_scan_external` | Find external service integrations (SDKs, connection strings, env vars) |

### Required Credentials

None. Discovery operates on local file system only.

### Required Knowledge

- `docs/_ai_system/standards/dac-architecture.md` — D4 model, layer assignment rules

## Workflow

### Scan Services

**What:** Walk a repository to discover distinct services by looking for Dockerfile, main entry points (main.py, index.ts, main.go), and package manifests (requirements.txt, package.json, go.mod).

**Tool call:**
```
dac_scan_services(repo_path="/path/to/project")
```

**Expected output:**
```json
{
  "status": "ok",
  "data": {
    "services": [
      {"name": "example-backend", "path": "src/", "technology": "Python/FastAPI", "entry_point": "src/api/app.py"}
    ]
  }
}
```

### Scan APIs

**What:** Find API boundary definitions — FastAPI routers, Express routes, gRPC proto files — to identify container interfaces for relationship mapping.

**Tool call:**
```
dac_scan_apis(repo_path="/path/to/project", framework_hint="fastapi")
```

### Scan Dependencies

**What:** Analyze imports, environment variable references, and configuration files to discover inter-service dependencies (e.g., one service calling another's API).

**Tool call:**
```
dac_scan_deps(repo_path="/path/to/project")
```

### Scan External Integrations

**What:** Find external service integrations by detecting SDK imports, connection string patterns, and environment variable naming conventions (e.g., `MONGODB_URI`, `EXTERNALCRM_*`).

**Tool call:**
```
dac_scan_external(repo_path="/path/to/project")
```

### Typical Agent Workflow

1. **Spec Agent (Cartographer):** Runs all four scans against target repo(s), aggregates results into a DSL change specification.
2. The scan results provide raw data; the Cartographer applies D4 layer assignment rules and audience classification before producing the spec.

## Output Format

All tools return `{status, data}` or `{status, error}`.

## Error Handling

| Failure Point | Recovery |
|---------------|----------|
| Repo path not found | Return error with path details |
| No services detected | Return empty list with warning |
| Unknown framework | Fall back to generic pattern matching |

## Reference Files

- `docs/_ai_system/standards/dac-architecture.md` — D4 model, layer assignment
- `tools/` — Co-located MCP tool scripts
