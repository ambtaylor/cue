# IMPLEMENTATION PLAN: interactive-vault-install

> **REQUIRED AGENTS:** Spec (Python) -> Code (Python) -> Review (Python)
> **STATUS:** Verified
> **CREATED:** 2026-02-18
> **LAST UPDATED:** 2026-02-18
> **LANGUAGE:** Python
> **PACKAGE:** `scripts/vault_installer/`, `lib/cue_vault/health.py`, `lib/cue_vault/sync.py`, `ADEv1/registry/services.yaml`
> **DEPENDS ON:** `shared-config-vault` (Verified — resolver library, exception hierarchy, model alias resolution already built)
> **ARCHITECTURE REF:** `.cursor/plans/interactive_vault_install_faf3c74e.plan.md`

---

## 1. Context & Goal

### Architecture Shift

The `shared-config-vault` plan established a **global** vault at `~/.ade/` shared across all projects. This plan pivots to a **per-project vault** architecture:

- **ADEv1 repo** becomes the master source for the service registry (what services exist, how to connect, how to health-check)
- **Each project** gets its own `.ade/vault/` during ADE install, containing only the services that project needs
- **Projects can extend** the service list with project-specific services via `services-local.yaml`
- **When ADEv1 adds a new service** to the master registry, running `/update-ade` or re-running the installer surfaces it as a new option

```
                    ADEv1 (Master)
                    ┌─────────────────────────┐
                    │ registry/services.yaml   │ ← canonical service catalog
                    │ lib/cue_vault/           │ ← resolver + health checks
                    │ scripts/init-vault.py    │ ← interactive installer
                    └──────┬──────────────┬────┘
                           │              │
            install --interactive    install --interactive
                           │              │
              ┌────────────▼───┐   ┌──────▼────────────┐
              │  example-backend │   │   ReportAgent      │
              │ .ade/vault/    │   │ .ade/vault/        │
              │  credentials   │   │  credentials       │
              │  manifest      │   │  manifest          │
              │ .env (synced)  │   │ .env (synced)      │
              └────────────────┘   └────────────────────┘
```

### Why Per-Project?

| Global Vault (previous) | Per-Project Vault (this plan) |
|--------------------------|-------------------------------|
| One `credentials.yaml` with ALL services for ALL projects | Each project stores only the credentials it uses |
| Cross-project secret sharing (single point of failure) | Each project owns its secrets (simpler security model) |
| Adding a service to vault exposes it to every project | Services are opt-in per project |
| No way to know which project needs which services | `manifest.yaml` explicitly declares service dependencies |
| `.env` must be manually kept in sync with vault | `--sync` rewrites vault-managed `.env` lines automatically |

### What Gets Built

1. **Master Service Registry** (`ADEv1/registry/services.yaml`) — single source of truth for all service definitions, with `fields`, `depends_on`, `health_check`, and `env_mapping`
2. **Per-Project Vault Structure** (`.ade/vault/`) — `credentials.yaml` + `manifest.yaml` + optional `services-local.yaml`
3. **Interactive Installer** (rewrite of `scripts/init-vault.py`) — service picker, dependency resolution, credential prompts, live health checks, env sync
4. **Health Check Module** (`lib/cue_vault/health.py`) — data-driven connectivity verification (HTTP, OAuth, MongoDB, Neo4j)
5. **Env Sync Module** (`lib/cue_vault/sync.py`) — bidirectional sync between vault and `.env` with managed-line markers
6. **Resolver Update** (`lib/cue_vault/resolver.py`) — read project-level `.ade/vault/` first, global `~/.ade/` as fallback

### Success Criteria

- [ ] `ADEv1/registry/services.yaml` is the single source of truth for service definitions (replaces scattered `SERVICE_SCHEMA` in `init-vault.py` and `apis.yaml` templates)
- [ ] `python scripts/init-vault.py --interactive` runs the full guided flow: select services, resolve dependencies, prompt credentials, run health checks, write vault, sync `.env`
- [ ] Per-project `.ade/vault/` contains `credentials.yaml` (0600 perms), `manifest.yaml` (selected services + sync tracking), and optional `services-local.yaml`
- [ ] Health checks are data-driven from `services.yaml` and support HTTP, OAuth token, MongoDB ping, and Neo4j strategies
- [ ] `--sync` mode re-writes vault-managed lines in `.env` without touching user-managed lines
- [ ] `--verify` re-runs health checks against an existing project vault
- [ ] Resolver reads project-level vault first, falls back to global `~/.ade/` for backward compatibility
- [ ] `install-ade.ts` copies `services.yaml` snapshot + `init-vault.py` into target project and prompts user to run interactive setup
- [ ] `/update-ade` re-copies `services.yaml` and notifies about new services
- [ ] Existing global vault projects continue to work (backward compatible)

---

## 2. Package Structure

### New Files in ADEv1

```
ADEv1/
├── registry/
│   └── services.yaml                 # NEW — Master service catalog (replaces scattered definitions)
├── lib/cue_vault/
│   ├── health.py                     # NEW — Per-service connectivity checks
│   ├── sync.py                       # NEW — .env ↔ vault sync with managed-line markers
│   ├── resolver.py                   # MODIFIED — project-level vault lookup first
│   ├── exceptions.py                 # MODIFIED — new exceptions for health/sync
│   └── (existing files unchanged)
├── scripts/
│   ├── init-vault.py                 # REWRITTEN — interactive installer (entry point)
│   ├── vault_installer/              # NEW — installer package
│   │   ├── __init__.py
│   │   ├── cli.py                    # argparse, mode dispatch
│   │   ├── prompts.py                # Interactive prompt primitives
│   │   ├── service_picker.py         # Multi-select service menu + dependency resolution
│   │   ├── health_runner.py          # Orchestrate health checks during install
│   │   ├── env_sync.py               # .env sync orchestration for install flow
│   │   ├── renderer.py               # ANSI colors, tables, banners
│   │   ├── vault_io.py               # YAML read/write, permissions, backup
│   │   └── constants.py              # Paths, defaults
│   └── install-ade.ts                # MODIFIED — copies services.yaml + init-vault.py to project
└── tests/
    ├── test_vault_installer/         # NEW — installer tests
    │   ├── conftest.py
    │   ├── test_service_picker.py
    │   ├── test_env_sync.py
    │   └── test_vault_io.py
    ├── test_vault/
    │   ├── test_health.py            # NEW — health check tests (mocked HTTP)
    │   ├── test_sync.py              # NEW — .env sync tests
    │   └── test_resolver.py          # MODIFIED — add project-level lookup tests
    └── (existing test files unchanged)
```

### Per-Project Structure (created by interactive installer)

```
project-root/
└── .ade/
    └── vault/
        ├── credentials.yaml           # This project's secrets (permissions: 0600, gitignored)
        ├── manifest.yaml              # Which services selected, sync tracking
        └── services-local.yaml        # (Optional) Project-specific service extensions
```

---

## 3. Data Models

### A. Master Service Registry (`ADEv1/registry/services.yaml`)

```yaml
version: 2

services:
  crm:
    name: "ExternalCRM (ExternalCRM Proxy)"
    description: "Case data, notes, attachments via ExternalCRM proxy"
    category: data
    depends_on: [duo]
    auth_type: duo_oauth + api_token
    fields:
      - {name: api_token, prompt: "ExternalCRM API Token", secret: true}
      - {name: proxy_url, prompt: "ExternalCRM Proxy URL", secret: false, default: "https://quicker-crm-proxy.example.com/v1/crm/query"}
    env_mapping:
      ExternalCRM_API_TOKEN: crm.api_token
      DUO_CLIENT_ID: duo.client_id
      DUO_CLIENT_SECRET: duo.client_secret
      DUO_TOKEN_URL: duo.token_url
    health_check:
      strategy: http
      method: GET
      url_template: "{crm.proxy_url}"
      auth: duo_oauth
      expect_status: [200, 401]

  duo:
    name: "DUO OAuth"
    description: "SSO token service for ExternalCRM and other HTTP APIs"
    category: auth
    fields:
      - {name: client_id, prompt: "DUO Client ID", secret: false}
      - {name: client_secret, prompt: "DUO Client Secret", secret: true}
      - {name: token_url, prompt: "DUO Token URL", secret: false, default: "https://cloudsso.example.com/as/token.oauth2"}
    env_mapping:
      DUO_CLIENT_ID: duo.client_id
      DUO_CLIENT_SECRET: duo.client_secret
      DUO_TOKEN_URL: duo.token_url
    health_check:
      strategy: oauth_token
      url_field: duo.token_url
      client_id_field: duo.client_id
      client_secret_field: duo.client_secret

  cx_playground:
    name: "CX AI Playground"
    description: "Unified LLM proxy (OpenAI/Anthropic/Google APIs)"
    category: ai
    auth_type: bearer_jwt
    fields:
      - {name: api_key, prompt: "CX Playground API Key (JWT)", secret: true}
      - {name: endpoint, prompt: "CX Playground Endpoint", secret: false, default: "https://cxai-playground.example.com"}
    env_mapping:
      OPENAI_API_KEY: cx_playground.api_key
      CXGENAI_PLAGROUND_KEY: cx_playground.api_key
      CXPLAYGROUND_ENDPOINT: cx_playground.endpoint
    health_check:
      strategy: http
      method: GET
      url_template: "{cx_playground.endpoint}/health"
      expect_status: [200]

  prompt-store:
    name: "PromptStore"
    description: "LangChain prompt versioning and tracing"
    category: ai
    auth_type: api_key
    fields:
      - {name: api_key, prompt: "PromptStore API Key", secret: true}
      - {name: endpoint, prompt: "PromptStore Endpoint", secret: false, default: "https://prompt-store.prod.usw2.plat.cxp.csco.cloud/api"}
      - {name: project, prompt: "PromptStore Project Name", secret: false, default: "ccw_author"}
    env_mapping:
      LANGCHAIN_API_KEY: prompt-store.api_key
      LANGCHAIN_ENDPOINT: prompt-store.endpoint
      LANGCHAIN_TRACING_V2: "true"
      LANGCHAIN_PROJECT: prompt-store.project
    health_check:
      strategy: http
      method: GET
      url_template: "{prompt-store.endpoint}/info"
      headers: {x-api-key: "{prompt-store.api_key}"}
      expect_status: [200]

  aid:
    name: "AI Document (AID / Neo4j)"
    description: "Neo4j-backed knowledge graph for article search and indexing"
    category: data
    auth_type: basic
    fields:
      - {name: api_base, prompt: "AID API Base URL", secret: false}
      - {name: ingest_base, prompt: "AID Ingest Base URL", secret: false}
      - {name: neo4j_uri, prompt: "Neo4j URI", secret: false}
      - {name: neo4j_uri_poc, prompt: "Neo4j URI (PoC)", secret: false}
      - {name: username, prompt: "Neo4j Username", secret: false}
      - {name: password, prompt: "Neo4j Password", secret: true}
      - {name: db_bugs, prompt: "Neo4j DB Name (bugs)", secret: false}
      - {name: db_docs, prompt: "Neo4j DB Name (docs)", secret: false}
    env_mapping:
      AID_API_BASE: aid.api_base
      AID_API_INGEST_BASE: aid.ingest_base
      AID_URI: aid.neo4j_uri
      AID_OLD_URI: aid.neo4j_uri_poc
      AID_USER: aid.username
      AID_PASSWORD: aid.password
      DB_BUGS: aid.db_bugs
      DB_DOCS: aid.db_docs
    health_check:
      strategy: neo4j
      uri_field: aid.neo4j_uri
      username_field: aid.username
      password_field: aid.password

  content-platform:
    name: "ContentPlatform"
    description: "Article publishing and search platform"
    category: data
    auth_type: session_key
    fields:
      - {name: api_base, prompt: "ContentPlatform API Base URL", secret: false}
      - {name: search_url, prompt: "ContentPlatform Search URL", secret: false}
      - {name: auth_url, prompt: "ContentPlatform Auth URL", secret: false}
      - {name: client_id, prompt: "ContentPlatform Client ID", secret: false}
      - {name: client_secret, prompt: "ContentPlatform Client Secret", secret: true}
      - {name: kcs_user, prompt: "ContentPlatform KCS User", secret: false}
      - {name: kcs_pass, prompt: "ContentPlatform KCS Password", secret: true}
    env_mapping:
      TZ_API_BASE: content-platform.api_base
      TZ_SEARCH_URL: content-platform.search_url
      TZ_AUTH_URL: content-platform.auth_url
      TZ_CLIENT_ID: content-platform.client_id
      TZ_CLIENT_SECRET: content-platform.client_secret
      TZ_KCS_USER: content-platform.kcs_user
      TZ_KCS_PASS: content-platform.kcs_pass
    health_check:
      strategy: http
      method: GET
      url_template: "{content-platform.api_base}/health"
      expect_status: [200, 403]

  mongodb:
    name: "MongoDB"
    description: "Document database for persistence"
    category: data
    auth_type: connection_string
    fields:
      - {name: uri, prompt: "MongoDB Connection URI", secret: true}
      - {name: database, prompt: "MongoDB Database Name", secret: false}
    env_mapping:
      MONGO_URI: mongodb.uri
      MONGO_DB: mongodb.database
    health_check:
      strategy: mongodb
      uri_field: mongodb.uri

  jira:
    name: "Jira (Atlassian)"
    description: "Project management and ticket tracking"
    category: devops
    auth_type: pat
    fields:
      - {name: url, prompt: "Jira Base URL", secret: false, default: "https://example-org.atlassian.net"}
      - {name: email, prompt: "Jira Email", secret: false}
      - {name: api_token, prompt: "Jira API Token / PAT", secret: true}
      - {name: project_key, prompt: "Default Jira Project Key", secret: false, default: "ExampleApp"}
    env_mapping:
      JIRA_BASE_URL: jira.url
      JIRA_TOKEN: jira.api_token
      JIRA_EMAIL: jira.email
    health_check:
      strategy: http
      method: GET
      url_template: "{jira.url}/rest/api/3/myself"
      auth: basic
      auth_user_field: jira.email
      auth_token_field: jira.api_token
      expect_status: [200]

  atlassian:
    name: "Atlassian (Confluence)"
    description: "Documentation wiki"
    category: devops
    auth_type: pat
    fields:
      - {name: url, prompt: "Confluence Base URL", secret: false, default: "https://example-org.atlassian.net"}
      - {name: email, prompt: "Confluence Email", secret: false}
      - {name: api_token, prompt: "Confluence API Token / PAT", secret: true}
    env_mapping:
      CONFLUENCE_URL: atlassian.url
      CONFLUENCE_EMAIL: atlassian.email
      CONFLUENCE_API_TOKEN: atlassian.api_token
    health_check:
      strategy: http
      method: GET
      url_template: "{atlassian.url}/wiki/rest/api/user/current"
      auth: basic
      auth_user_field: atlassian.email
      auth_token_field: atlassian.api_token
      expect_status: [200]
```

Key additions vs. previous `apis.yaml` / `SERVICE_SCHEMA`:
- `fields` array (migrated from `init-vault.py`) — single source of truth for prompts
- `depends_on` — auto-include dependencies (ExternalCRM pulls in DUO)
- `health_check` — data-driven connectivity verification per service
- `default` values on fields — pre-fill known URLs
- `category` — for grouping in the service picker UI

### B. Manifest (`project/.ade/vault/manifest.yaml`)

```yaml
ade_version: "2.1"
created: "2026-02-18T14:30:00Z"
last_synced: "2026-02-18T14:30:00Z"

selected_services: [crm, duo, cx_playground, prompt-store, jira]

configured_files:
  - path: ".env"
    vault_vars:
      ExternalCRM_API_TOKEN: crm.api_token
      DUO_CLIENT_ID: duo.client_id
      DUO_CLIENT_SECRET: duo.client_secret
      DUO_TOKEN_URL: duo.token_url
      OPENAI_API_KEY: cx_playground.api_key
      LANGCHAIN_API_KEY: prompt-store.api_key
      LANGCHAIN_ENDPOINT: prompt-store.endpoint
      LANGCHAIN_TRACING_V2: "true"
      LANGCHAIN_PROJECT: prompt-store.project
      JIRA_BASE_URL: jira.url
      JIRA_TOKEN: jira.api_token
      JIRA_EMAIL: jira.email
    non_vault_vars: [DEBUG, LOG_LEVEL]
```

### C. Health Check Result

```python
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class HealthStatus(Enum):
    PASS = "pass"
    FAIL = "fail"
    SKIP = "skip"


@dataclass(frozen=True)
class HealthResult:
    service: str
    status: HealthStatus
    status_code: int | None = None
    latency_ms: int | None = None
    error: str | None = None
```

---

## 4. Protocol Contracts

### A. HealthChecker Protocol

```python
from typing import Protocol


class HealthChecker(Protocol):
    """Runs a connectivity check for a single service."""

    def check(
        self,
        service_key: str,
        health_config: dict[str, object],
        credentials: dict[str, object],
    ) -> HealthResult:
        """Execute the health check strategy defined in services.yaml.

        Args:
            service_key: e.g. "crm"
            health_config: the health_check block from services.yaml
            credentials: resolved credential values for URL template interpolation

        Returns:
            HealthResult with status, latency, and error details.
        """
        ...
```

### B. EnvSyncer Protocol

```python
class EnvSyncer(Protocol):
    """Syncs vault credentials into a project's .env file."""

    def sync(
        self,
        env_path: Path,
        manifest: dict[str, object],
        credentials: dict[str, object],
    ) -> SyncResult:
        """Read .env, update vault-managed lines, preserve user lines.

        Returns:
            SyncResult with counts of added, updated, and preserved lines.
        """
        ...

    def read_user_vars(self, env_path: Path) -> list[str]:
        """Return non-vault-managed variable names from .env."""
        ...
```

### C. ServiceRegistry Protocol

```python
class ServiceRegistry(Protocol):
    """Reads the master service catalog + optional project extensions."""

    def load(self, master_path: Path, local_path: Path | None = None) -> None:
        """Load master services.yaml, optionally merge services-local.yaml."""
        ...

    def get_service(self, key: str) -> dict[str, object] | None: ...
    def list_services(self) -> list[str]: ...
    def resolve_dependencies(self, selected: list[str]) -> list[str]:
        """Expand selected services to include their depends_on chains."""
        ...
```

---

## 5. Custom Exceptions (additions to `lib/cue_vault/exceptions.py`)

```python
class HealthCheckError(VaultError):
    """Raised when a health check fails critically."""

    def __init__(self, service: str, reason: str) -> None:
        super().__init__(f"Health check failed for '{service}': {reason}")
        self.service = service
        self.reason = reason


class EnvSyncError(VaultError):
    """Raised when .env sync encounters an unrecoverable error."""

    def __init__(self, env_path: Path, reason: str) -> None:
        super().__init__(f"Env sync failed for {env_path}: {reason}")
        self.env_path = env_path
        self.reason = reason


class ServiceRegistryError(VaultError):
    """Raised when the master services.yaml is invalid or missing."""

    def __init__(self, path: Path, reason: str) -> None:
        super().__init__(f"Service registry error at {path}: {reason}")
        self.path = path
        self.reason = reason
```

---

## 6. CLI Surface

```
Usage:
  python scripts/init-vault.py --interactive           # Full guided setup (new default)
  python scripts/init-vault.py --verify                # Re-run health checks on existing vault
  python scripts/init-vault.py --sync                  # Re-sync vault credentials to .env
  python scripts/init-vault.py --check                 # Local health (files, perms, field counts)
  python scripts/init-vault.py --add-service <name>    # Add a service to existing project vault
  python scripts/init-vault.py --list-services         # List available services from registry

Options:
  --vault-dir DIR          Override project vault directory (default: .ade/vault)
  --registry PATH          Override master services.yaml path
  --no-color               Disable ANSI color output
  --yes                    Skip confirmation prompts
  --no-health              Skip health checks during interactive setup
  --verbose                Show debug output
```

### Mode Descriptions

| Mode | Flag | Description |
|------|------|-------------|
| **Interactive** | `--interactive` | Full guided setup: select services, resolve deps, prompt credentials, health check, write vault, sync `.env` |
| **Verify** | `--verify` | Re-run health checks against an existing project vault |
| **Sync** | `--sync` | Re-sync vault credentials into `.env` using manifest tracking |
| **Check** | `--check` | Local file health: vault exists, permissions, field counts (backward compat with current behavior) |
| **Add Service** | `--add-service KEY` | Add/update a single service without full setup |
| **List** | `--list-services` | Print all services from registry with descriptions |

---

## 7. Interactive Setup Flow

```
$ python scripts/init-vault.py --interactive

=== ADE Vault Setup (Project: example-backend) ===

Which systems does this project need?
  [x] ExternalCRM (ExternalCRM Proxy) — Case data, notes, attachments
  [ ] CX AI Playground — Unified LLM proxy
  [x] PromptStore — Prompt versioning and tracing
  [ ] AI Document (AID) — Neo4j knowledge graph
  [x] ContentPlatform — Article publishing
  [ ] MongoDB — Document database
  [x] Jira (Atlassian) — Project management
  [ ] Atlassian (Confluence) — Documentation wiki

Note: ExternalCRM requires DUO OAuth. DUO will be configured automatically.

--- DUO OAuth ---
  DUO Client ID: my-client-id
  DUO Client Secret: ****
  DUO Token URL [https://cloudsso.example.com/as/token.oauth2]:
  Verifying DUO... OK (200, 340ms)

--- ExternalCRM (ExternalCRM Proxy) ---
  ExternalCRM API Token: ****
  ExternalCRM Proxy URL [https://quicker-crm-proxy.example.com/v1/crm/query]:
  Verifying ExternalCRM... OK (200, 520ms)

--- PromptStore ---
  PromptStore API Key: ****
  PromptStore Endpoint [https://prompt-store.prod.usw2.plat.cxp.csco.cloud/api]:
  PromptStore Project Name [ccw_author]:
  Verifying PromptStore... OK (200, 180ms)

--- ContentPlatform ---
  ...
  Verifying ContentPlatform... OK (200, 410ms)

--- Jira (Atlassian) ---
  ...
  Verifying Jira... OK (200, 290ms)

=== Results ===
  DUO OAuth:     PASS (200, 340ms)
  ExternalCRM Proxy:    PASS (200, 520ms)
  PromptStore:     PASS (200, 180ms)
  ContentPlatform:      PASS (200, 410ms)
  Jira:          PASS (200, 290ms)

Vault saved to .ade/vault/credentials.yaml (permissions: 600)
Manifest saved to .ade/vault/manifest.yaml
Synced 14 vars to .env

Done! Your project vault is ready.
```

### Step-by-step internal flow:

1. **Detect project context** — resolve project name from cwd, check for existing `.ade/vault/`
2. **Load service registry** — read `services.yaml` (shipped with project or from ADEv1) + optional `services-local.yaml`
3. **Service picker** — multi-select with descriptions; grouped by category (auth, ai, data, devops)
4. **Dependency resolution** — expand selection (ExternalCRM → auto-include DUO), notify user
5. **Order by dependency** — configure dependency services first (DUO before ExternalCRM)
6. **Per-service credential prompts** — show fields with defaults pre-filled; secrets use getpass
7. **Per-service health check** — immediately after each service's credentials are entered, run the health check strategy; show PASS/FAIL/SKIP with latency
8. **Summary** — aggregate results table
9. **Write vault** — `credentials.yaml` (0600 perms), `manifest.yaml`
10. **Sync `.env`** — write vault-managed lines with `# [vault:svc]` markers, preserve user lines

---

## 8. Health Check Module (`lib/cue_vault/health.py`)

### Strategies

| Strategy | How It Works | Graceful Skip |
|----------|-------------|---------------|
| `http` | Generic HTTP request with method, URL template (interpolated from creds), optional auth headers, expected status codes | Network error → FAIL with message |
| `oauth_token` | POST to token URL with `client_credentials` grant, check for `access_token` in response JSON | Network error → FAIL |
| `mongodb` | `pymongo` client `admin.command("ping")` | `pymongo` not installed → SKIP |
| `neo4j` | `neo4j` driver `verify_connectivity()` | `neo4j` not installed → SKIP |

Each strategy:
- Has a 5-second timeout
- Returns `HealthResult(service, status, status_code, latency_ms, error)`
- Never raises — failures are captured in the result object
- URL templates support `{service.field}` interpolation from resolved credentials

---

## 9. Env Sync Module (`lib/cue_vault/sync.py`)

### Sync Behavior

The `--sync` command reads the manifest to know which services and env vars are vault-managed:

1. Read `.ade/vault/manifest.yaml` → `selected_services` + `configured_files[].vault_vars`
2. Read `.ade/vault/credentials.yaml` → current credential values
3. Read existing `.env` → identify vault-managed lines (between `# [vault:svc]` markers) vs. user lines
4. Rewrite `.env` with updated vault values, preserving user lines and comments
5. Update `last_synced` in manifest

### Managed-line markers in `.env`

```env
# [vault:crm] Managed by ADE vault. Do not edit manually.
ExternalCRM_API_TOKEN=sf-xxxx-yyyy
DUO_CLIENT_ID=my-client-id
DUO_CLIENT_SECRET=****
DUO_TOKEN_URL=https://cloudsso.example.com/as/token.oauth2
# [vault:end]

# [vault:prompt-store] Managed by ADE vault. Do not edit manually.
LANGCHAIN_API_KEY=ls-key
LANGCHAIN_ENDPOINT=https://prompt-store.prod.usw2.plat.cxp.csco.cloud/api
LANGCHAIN_TRACING_V2=true
LANGCHAIN_PROJECT=ccw_author
# [vault:end]

# User-managed variables below
DEBUG=true
LOG_LEVEL=info
```

---

## 10. Resolver Update (`lib/cue_vault/resolver.py`)

### New Resolution Order

1. **Project-level** `.ade/vault/credentials.yaml` (relative to working directory) — **primary**
2. **Global** `~/.ade/vault/credentials.yaml` — fallback for backward compatibility
3. **Environment variables** — always highest priority (unchanged, handled by Pydantic/dotenv)

### Changes to `FileVaultResolver.__init__`

```python
class FileVaultResolver:
    def __init__(
        self,
        vault_dir: Path | None = None,
        *,
        project_dir: Path | None = None,
    ) -> None:
        self._project_dir = project_dir or Path.cwd() / ".ade"
        self._global_dir = vault_dir or Path.home() / ".ade"
```

### API Registry Source

The resolver also reads `services-local.yaml` from the project vault to merge project-specific services into the service registry. The `_api_registry` property changes to:

1. Load project-level `.ade/vault/services-local.yaml` (if exists)
2. Load master `services.yaml` (shipped with project during install)
3. Merge (project-local wins on key collision)

---

## 11. Install Script Integration (`scripts/install-ade.ts`)

### During `/install`

1. Create `.ade/vault/` directory in the target project
2. Copy `ADEv1/registry/services.yaml` → target project `.ade/vault/services.yaml` (snapshot of available services at install time)
3. Copy `init-vault.py` to `scripts/init-vault.py` in the target project
4. Print: "Run `python scripts/init-vault.py --interactive` to set up your project vault"

### During `/update-ade`

1. Re-copy `registry/services.yaml` → `.ade/vault/services.yaml` to bring in any new services
2. Diff old vs new service keys
3. If new services found: "New services available: [list]. Run `--interactive` or `--add-service` to configure."

---

## 12. Definition of Done

- [ ] `ADEv1/registry/services.yaml` created with all 9 services, fields, depends_on, health_check
- [ ] `lib/cue_vault/health.py` — health check strategies (http, oauth_token, mongodb, neo4j)
- [ ] `lib/cue_vault/sync.py` — .env sync with managed-line markers
- [ ] `lib/cue_vault/resolver.py` — project-level vault lookup first, global fallback
- [ ] `lib/cue_vault/exceptions.py` — new exception types (HealthCheckError, EnvSyncError, ServiceRegistryError)
- [ ] `scripts/vault_installer/` package — all modules from Section 2
- [ ] `scripts/init-vault.py` rewritten with --interactive, --verify, --sync, --check, --add-service modes
- [ ] Interactive flow: service picker → dependency resolution → credential prompts → health checks → write vault → sync .env
- [ ] Per-project `.ade/vault/` structure: credentials.yaml (0600), manifest.yaml, services-local.yaml
- [ ] `install-ade.ts` updated: copies services.yaml snapshot + init-vault.py to target project
- [ ] Backward compatible: global `~/.ade/` still works as fallback
- [ ] Type hints on ALL function signatures
- [ ] Dependency injection (no module-level singletons)
- [ ] Tests: health checks (mocked HTTP), resolver project-level lookup, sync logic
- [ ] No utils.py / helpers.py / common.py
- [ ] Zero new pip dependencies beyond PyYAML (stdlib only; pymongo/neo4j optional for health checks)

---

## 13. Step-by-Step Execution

### Phase 1: Master Service Registry

1. Create `ADEv1/registry/services.yaml` — full service catalog with all 9 services, fields, depends_on, health_check config, env_mapping (from Section 3A)
2. Migrate field definitions from `init-vault.py` `SERVICE_SCHEMA` into `services.yaml` (single source of truth)

### Phase 2: Health Check Module

3. Create `lib/cue_vault/health.py` — `HealthResult` dataclass, strategy dispatcher
4. Implement `http` strategy — configurable method, URL template interpolation, auth headers, expected status codes, 5s timeout
5. Implement `oauth_token` strategy — POST with `client_credentials` grant, check for `access_token`
6. Implement `mongodb` strategy — `pymongo` ping with graceful skip if not installed
7. Implement `neo4j` strategy — driver `verify_connectivity()` with graceful skip
8. Add `HealthCheckError` to `lib/cue_vault/exceptions.py`

### Phase 3: Env Sync Module

9. Create `lib/cue_vault/sync.py` — `SyncResult` dataclass, managed-line parser, `.env` rewriter
10. Implement marker-based `.env` parsing — identify `# [vault:svc]` / `# [vault:end]` blocks
11. Implement `.env` rewrite — update vault-managed blocks, preserve user lines/comments
12. Implement manifest `last_synced` update
13. Add `EnvSyncError` to `lib/cue_vault/exceptions.py`

### Phase 4: Resolver Update

14. Modify `FileVaultResolver.__init__` — accept `project_dir` parameter, default to `Path.cwd() / ".ade"`
15. Update `_creds` property — try project-level first, fall back to global
16. Update `_api_registry` property — merge `services-local.yaml` with shipped `services.yaml`
17. Update `__init__.py` docstring to reflect per-project usage

### Phase 5: Interactive Installer Package

18. Create `scripts/vault_installer/__init__.py` — public API
19. Create `scripts/vault_installer/constants.py` — paths, defaults
20. Create `scripts/vault_installer/vault_io.py` — YAML read/write, 0600 permissions, backup, manifest read/write
21. Create `scripts/vault_installer/renderer.py` — ANSI colors, tables, banners, result formatting
22. Create `scripts/vault_installer/prompts.py` — `prompt_text()`, `prompt_secret()`, `prompt_multi_select()`, `prompt_confirm()`
23. Create `scripts/vault_installer/service_picker.py` — load registry, multi-select UI, dependency resolution (`depends_on` expansion), dependency ordering
24. Create `scripts/vault_installer/health_runner.py` — orchestrate per-service health checks using `lib/cue_vault/health.py`, format results
25. Create `scripts/vault_installer/env_sync.py` — orchestrate `.env` sync using `lib/cue_vault/sync.py` during install flow
26. Create `scripts/vault_installer/cli.py` — argparse, mode dispatch (--interactive, --verify, --sync, --check, --add-service, --list-services)

### Phase 6: Rewrite Entry Point

27. Rewrite `scripts/init-vault.py` — thin wrapper importing `vault_installer.cli.main()`, backward-compat `--check` mode preserved

### Phase 7: Install Script Integration

28. Update `scripts/install-ade.ts` — copy `registry/services.yaml` to target `.ade/vault/services.yaml`, copy `init-vault.py` to target `scripts/`, update next-steps messaging

### Phase 8: Tests

29. Create `tests/test_vault/test_health.py` — mocked HTTP for each strategy, timeout, graceful skip
30. Create `tests/test_vault/test_sync.py` — marker parsing, .env rewrite, user line preservation
31. Update `tests/test_vault/test_resolver.py` — project-level lookup, fallback to global, merge behavior
32. Create `tests/test_vault_installer/conftest.py` — temp project fixture with `.ade/vault/`, sample services.yaml
33. Create `tests/test_vault_installer/test_service_picker.py` — dependency resolution, selection expansion
34. Create `tests/test_vault_installer/test_env_sync.py` — install-flow sync orchestration
35. Create `tests/test_vault_installer/test_vault_io.py` — YAML write, permissions, backup

### Phase 9: Documentation Updates

36. Update `docs/_ai_system/standards/vault-standard.md` — per-project vault structure, updated integration patterns
37. Update `docs/_ai_system/standards/project-profile.md` — update vault section for per-project usage
38. Update `docs/plans/active/shared-config-vault.md` — add changelog entry noting architecture pivot to per-project

---

## 14. Risks & Mitigations

| Risk | Mitigation |
|------|------------|
| Breaking existing global vault users | Global `~/.ade/` stays as fallback; resolver checks project-level first |
| Health checks blocked by VPN/firewall | Health checks run but failures are warnings, not blockers; `--no-health` flag to skip entirely |
| `pymongo`/`neo4j` drivers not installed | Graceful SKIP — never crash, just report "skipped (driver not installed)" |
| `.env` rewrite corrupts user variables | Marker-based sections (`# [vault:svc]` / `# [vault:end]`) isolate vault-managed lines; user lines are never inside markers |
| `services.yaml` snapshot gets stale in projects | `/update-ade` re-copies the latest `services.yaml` and notifies about new services |
| Dependency cycles in `depends_on` | Cycle detection during resolution — raise error with the cycle path |
| Terminal compatibility (Windows, dumb terminals) | `--no-color` flag; detect `TERM` and `NO_COLOR` env vars; fallback to plain text |

---

## 15. Design Decisions

### Per-project, not global
Each project owns its credentials. No cross-project secret sharing (simpler security model, no single point of failure). The global vault remains as a backward-compatible fallback.

### ADEv1 is the registry, not the vault
The repo defines *what services exist* (field schemas, health checks, env mappings). Projects define *which services they use* and store their own credentials.

### `services.yaml` ships with ADE
When you add a new service definition to `ADEv1/registry/services.yaml` and run `/update-ade`, every project gets the updated catalog and can configure the new service.

### `.env` sync is additive
The sync command only touches lines it manages (marked with `# [vault:...]` comments). User-added lines are preserved verbatim.

### Stdlib-only (no `rich`, `click`, `questionary`)
PyYAML is already a dependency. The `renderer.py` module provides ANSI colors and table formatting with no external deps. `pymongo` and `neo4j` are optional — health checks gracefully skip if not installed.

---

## 16. ADE Decision Trace

| File | Type | Purpose |
|------|------|---------|
| `.cursorrules` | Supervisor | Routing & language detection |
| `project-profile.md` | Standard | Tech stack & Python config |
| `vault-standard.md` | Standard | Vault usage patterns, file structure |
| `agent-spec-python.md` | Agent | Python specification protocol |
| `rule_registry.md` | Registry | Agent capability lookup |
| `shared-config-vault.md` | Plan (Verified) | Existing vault infrastructure — dependency |
| `.cursor/plans/interactive_vault_install_faf3c74e.plan.md` | Cursor Plan | Per-project architecture reference |

**Agent:** `agent-spec-python.md`
**Language Context:** PYTHON

---

## 17. Jira Tracking

| Payload | File | Status |
|---------|------|--------|
| Story + 9 Tasks | `.jira/pending/create-story-interactive-vault-install-1771447312.json` | Pending |

Run `/jira check` to review before syncing.

---

## 18. Changelog

| Date | Change | Agent |
|------|--------|-------|
| 2026-02-18 | Plan created (global vault approach) | Spec (Python) |
| 2026-02-18 | **REVISED** — pivoted to per-project vault architecture per `.cursor/plans/interactive_vault_install_faf3c74e.plan.md`. Added health check module, env sync, resolver update, master service registry, install script integration. | Spec (Python) |
| 2026-02-18 | **CODE COMPLETE** — All 9 phases implemented. 105 tests passing (0 failures). Phases 1-9 executed: master registry, health module, env sync, resolver update, installer package, entry point rewrite, install-ade.ts integration, tests, documentation updates. Bug fix in `sync.py` regex ordering (`_VAULT_END_RE` before `_VAULT_START_RE`). Root `conftest.py` created for pytest path discovery. | Code (Python) |
| 2026-02-18 | **REVIEW PASSED** — Python Review Agent approved. 152 tests passing (0 failures). Idiom scorecard: 7/7 applicable checks. 0 critical violations, 0 warnings. Type safety, exception handling, architecture, testing all verified. Status updated to Verified. | Review (Python) |
