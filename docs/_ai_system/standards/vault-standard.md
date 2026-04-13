# CUE VAULT STANDARD

> **SYSTEM ROLE:** Defines how agents and projects use the shared config vault.
> **Last Updated:** 2026-03-03
> **Scope:** All Cue-managed projects (Python, TypeScript/React, Go)

---

## 1. Overview

The **Cue Vault** provides every Cue-managed project with reusable
credentials, service endpoint profiles, LLM model aliases, and MCP
configurations.

**Architecture:** The vault uses a **hub-and-spoke model** with three
resolution tiers:

1. **Project vault** (`<project>/.cue/vault/`) — project-local
   overrides with the highest priority.
2. **Hub project vault** (`<hub>/.cue/vault/{project}/`) — centrally
   managed credentials for a specific project, maintained in cue.
3. **Hub shared vault** (`<hub>/.cue/vault/shared/`) — shared
   credentials (npm tokens, common API keys) available to all projects.

A legacy **global vault** (`~/.cue/`) is supported as a lowest-priority
fallback for installations that predate the hub model.

**Key principle:** The vault is **additive and optional**. Projects
that don't use the vault continue to work via `.env` files. When the
vault is present, it provides a second layer of configuration that
agents and settings loaders can draw from.

### Priority Order (highest wins)

1. **Environment variables** (already set in shell / `.env`)
2. **Project vault** (`<project>/.cue/vault/credentials.yaml`)
3. **Hub project vault** (`<hub>/.cue/vault/{project}/credentials.yaml`)
4. **Hub shared vault** (`<hub>/.cue/vault/shared/credentials.yaml`)
5. **Global vault** (`~/.cue/vault/credentials.yaml`) — legacy fallback
6. **Hard-coded defaults** (if any — avoid)

First match wins. A project can override a shared credential by placing
its own version in its local vault.

### Hub Discovery

The resolver discovers the hub automatically by reading the project's
`.cue/version.json`:

- **Spoke projects** have a `"hub"` field (e.g. `"../cue"`) pointing
  to the hub directory.
- **The hub itself** has `"isHub": true` — the resolver treats its own
  `.cue/vault/` as the hub vault.
- **Legacy projects** without a `version.json` fall back to the global
  `~/.cue/` model.

The project's key in the hub manifest (used for
`vault/{project}/` lookup) is auto-discovered from
`workspace-manifest.json` or falls back to the directory name.

---

## 2. Directory Structure

### Hub (cue — Single Source of Truth)

```
cue/                                   # Hub
├── .cue/
│   ├── vault/
│   │   ├── shared/                      # Shared credentials (npm tokens, API keys)
│   │   │   └── credentials.yaml         # (perms: 0600)
│   │   ├── example-frontend/                 # Per-project credentials (managed centrally)
│   │   │   └── credentials.yaml
│   │   ├── example-backend/
│   │   │   └── credentials.yaml
│   │   ├── example-authoring-app/
│   │   │   └── credentials.yaml
│   │   ├── example-ml-app-frontend/
│   │   │   └── credentials.yaml
│   │   └── README.md
│   └── workspace-manifest.json          # Registry of all projects + versions
├── registry/
│   ├── services.yaml                    # Master service definitions
│   └── models.yaml                      # LLM model catalog with aliases
└── scripts/
    ├── init-vault.py                    # Vault management entry point
    └── vault_installer/                 # Interactive installer package
```

### Per-Project Spoke (Lightweight)

```
<project>/
├── .cue/
│   ├── version.json                     # {"hub": "../cue", "version": "2.8"}
│   └── vault/
│       ├── credentials.yaml             # Project-local overrides (perms: 0600)
│       ├── services.yaml                # Snapshot of master service registry
│       ├── services-local.yaml          # Project-specific service overrides
│       └── manifest.yaml                # Installed services, sync metadata
└── .env                                 # Synced from vault (managed sections)
```

### Global Vault (Legacy Fallback)

```
~/.cue/
├── vault/
│   └── credentials.yaml                # Legacy shared tokens (perms: 0600)
├── registry/
│   ├── apis.yaml                        # Legacy service profiles
│   ├── models.yaml                      # LLM model catalog (if no hub)
│   └── mcps.yaml                        # MCP server configs
└── config.yaml                          # Global Cue preferences
```

**Security:**
- `credentials.yaml` MUST have `0600` permissions (owner read/write only).
- NEVER commit `credentials.yaml` to version control.
- Hub vault directories are gitignored (selective pattern: `vault/*/credentials.yaml`).
- Use `python scripts/init-vault.py --verify` to check permissions and health.

---

## 3. Vault Files Reference

### A. credentials.yaml (Per-Project)

Flat YAML keyed by service name. Each top-level key is a service
(e.g. `crm`, `cx_playground`, `jira`) containing its credential
fields. Created during `--interactive` setup.

```yaml
crm:
  api_token: "sf-xxxx"
  proxy_url: "https://..."

cx_playground:
  api_key: "your-jwt"
  endpoint: "https://cxai-playground.example.com"
```

### B. services.yaml (Master Service Registry)

The single source of truth for service definitions. Lives at
`cue/registry/services.yaml` and is snapshotted into each project
during install.

```yaml
version: 2
services:
  crm:
    name: "ExternalCRM"
    category: data
    depends_on: [duo]
    fields:
      - {name: api_token, prompt: "ExternalCRM API Token", secret: true}
    env_mapping:
      CRM_API_TOKEN: crm.api_token
      DUO_CLIENT_ID: duo.client_id
    health_check:
      strategy: http
      method: GET
      url_template: "{crm.proxy_url}"
      expect_status: [200]
```

### C. services-local.yaml (Project Overrides)

Optional project-specific service extensions that merge with the
shipped `services.yaml`. Useful for adding custom services.

### D. manifest.yaml

Records which services were installed, when, and the env sync state.

### E. models.yaml (Global — Model Catalog)

Human-friendly aliases for LLM model identifiers.

```yaml
models:
  claude-sonnet-4:
    id: "us.anthropic.claude-sonnet-4-20250514-v1:0"
    provider: anthropic
    aliases: ["claude-sonnet", "sonnet-4", "Claude Sonnet"]
    context_window: 200000
    capabilities: [chat, function_calling, vision]
```

### F. .env Synchronization

The vault installer writes managed sections into `.env` using marker
comments. User-managed lines are preserved.

```env
# [vault:crm] Managed by Cue vault. Do not edit manually.
CRM_API_TOKEN=sf-xxxx
DUO_CLIENT_ID=duo-id
# [vault:end]

# Your custom vars (untouched by vault sync)
DEBUG=true
LOG_LEVEL=info
```

---

## 4. Python Resolver Library (`cue_vault`)

The resolver lives at `cue/lib/cue_vault/` and can be installed into
any Python project via `pip install -e <path-to-cue>/lib/cue_vault`.

### Core API

```python
from cue_vault import FileVaultResolver

# Auto-discovers hub from .cue/version.json — zero config needed
vault = FileVaultResolver()

# Single credential lookup (resolves through the full chain)
token = vault.get_credential("crm.api_token")

# Resolve model alias → provider ID
model_id = vault.resolve_model("Claude Sonnet")
# → "us.anthropic.claude-sonnet-4-20250514-v1:0"

# Get all env vars for a service
env = vault.get_service_env("crm")
# → {"CRM_API_TOKEN": "...", "DUO_CLIENT_ID": "...", ...}

# Merge env vars for multiple services
env = vault.hydrate_env(["crm", "cx_playground", "prompt-store"])

# Discovery
vault.list_services()   # → ["crm", "cx_playground", ...]
vault.list_models()     # → {"gpt-5.2": "gpt-5.2", "claude-sonnet-4": "us.anthropic..."}
vault.hub_dir           # → Path("/path/to/cue-hub") or None
vault.project_key       # → "example-backend" or None
```

### Explicit Hub Configuration

For scripts running outside a project directory, or when auto-discovery
is not desired, provide the hub and project key explicitly:

```python
from pathlib import Path
from cue_vault import FileVaultResolver

vault = FileVaultResolver(
    project_dir=Path("/path/to/example-backend/.cue"),
    hub_dir=Path("/path/to/cue"),
    project_key="example-backend",
)
```

### Exception Hierarchy

| Exception | When |
|-----------|------|
| `VaultError` | Base class for all vault errors |
| `VaultNotFoundError` | Neither project nor global vault directory found |
| `VaultCredentialMissingError` | Dotted path not found in credentials |
| `ModelAliasNotFoundError` | Model alias not in catalog |
| `ServiceNotFoundError` | Service name not in API registry |
| `HealthCheckError` | Service health check failed critically |
| `EnvSyncError` | `.env` sync encountered an unrecoverable error |
| `ServiceRegistryError` | Master `services.yaml` is invalid or missing |

### Graceful Degradation

If `~/.cue/` is missing or `PyYAML` is not installed:
- `get_credential()` returns `None`
- `get_service_env()` / `hydrate_env()` return `{}`
- A warning is logged (not raised)

Projects fall through to their `.env` / env vars as usual.

---

## 5. Integration Patterns

### A. Pydantic BaseSettings (Python — Recommended)

Use the vault as a **custom settings source** so that Pydantic loads
from `.env` first, then falls back to the vault.

```python
from __future__ import annotations

from typing import Any

from pydantic import Field
from pydantic_settings import BaseSettings

from cue_vault import FileVaultResolver


def _vault_source(settings: BaseSettings) -> dict[str, Any]:
    """Custom Pydantic settings source that reads from Cue vault."""
    vault = FileVaultResolver()
    return vault.hydrate_env(["crm", "cx_playground", "prompt-store"])


class Settings(BaseSettings):
    """Application settings — env vars win, vault is fallback."""

    crm_api_token: str = Field(default="")
    openai_api_key: str = Field(default="")
    langchain_api_key: str = Field(default="")

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: Any,
        env_settings: Any,
        dotenv_settings: Any,
        file_secret_settings: Any,
    ) -> tuple[Any, ...]:
        return (
            init_settings,       # 1. Constructor kwargs
            env_settings,        # 2. Environment variables
            dotenv_settings,     # 3. .env file
            _vault_source,       # 4. Cue vault (lowest priority)
            file_secret_settings,
        )
```

### B. Direct Vault Import (Python — Simple)

For scripts or services that don't use Pydantic settings:

```python
from cue_vault import FileVaultResolver

vault = FileVaultResolver()

# Resolve a model alias for LLM calls
model_id = vault.resolve_model("Claude Sonnet")

# Get a single credential
crm_token = vault.get_credential("crm.api_token")
```

### C. Model Config Integration (Python)

Replace hard-coded model ID strings with vault-resolved aliases:

```python
from cue_vault import FileVaultResolver

vault = FileVaultResolver()

MODEL_CONFIG = {
    "primary": vault.resolve_model("Claude Sonnet"),
    "fast": vault.resolve_model("gpt-4o-mini"),
    "summarizer": vault.resolve_model("gpt-5.2"),
}
```

### D. Environment Hydration (Node / TypeScript / React)

Node projects don't import the Python library directly.  Instead,
use one of these patterns:

**Option 1: Pre-hydrate `.env` via CLI**

```bash
# Future: cue inject will read vault and write .env
# For now, use init-vault.py --sync from the hub
python scripts/init-vault.py --sync
```

**Option 2: Read YAML with hub resolution (Node)**

```typescript
import { readFileSync, existsSync } from 'fs';
import { join, resolve } from 'path';
import { parse } from 'yaml';

function discoverHub(projectRoot: string): string | undefined {
  const versionPath = join(projectRoot, '.cue', 'version.json');
  if (!existsSync(versionPath)) return undefined;
  try {
    const data = JSON.parse(readFileSync(versionPath, 'utf-8'));
    if (data.isHub) return projectRoot;
    if (data.hub) return resolve(projectRoot, data.hub);
  } catch { /* fall through */ }
  return undefined;
}

function loadVaultCredential(
  dottedPath: string,
  projectRoot: string = process.cwd(),
): string | undefined {
  const hub = discoverHub(projectRoot);
  const home = process.env.HOME || '';

  // Resolution chain: project → hub/{project} → hub/shared → global
  const candidates: string[] = [
    join(projectRoot, '.cue', 'vault', 'credentials.yaml'),
  ];
  if (hub) {
    const projectKey = projectRoot.split('/').pop() || '';
    candidates.push(join(hub, '.cue', 'vault', projectKey, 'credentials.yaml'));
    candidates.push(join(hub, '.cue', 'vault', 'shared', 'credentials.yaml'));
  }
  candidates.push(join(home, '.cue', 'vault', 'credentials.yaml'));

  // First match wins (highest priority first)
  for (const credsPath of candidates) {
    try {
      if (!existsSync(credsPath)) continue;
      const data = parse(readFileSync(credsPath, 'utf-8'));
      const value = dottedPath.split('.').reduce(
        (obj: any, key: string) => obj?.[key], data,
      );
      if (value !== undefined && value !== null) return String(value);
    } catch { continue; }
  }
  return undefined;
}
```

---

## 6. Agent Awareness

### For Coding Agents

When generating configuration or settings code for a Cue-managed
project:

1. **Check** if the project's `project-profile.md` mentions vault
   integration.
2. **If yes:** Generate settings code that uses `FileVaultResolver` as
   a fallback source (see Section 5A).
3. **If no:** Generate standard `.env`-based settings.  Mention vault
   as an optional enhancement.

### For Spec Agents

When designing a new service that needs credentials:

1. **List** which services from `~/.cue/registry/apis.yaml` are
   needed.
2. **Reference** the vault in the plan's "Configuration" section.
3. **Include** `cue_vault` as a project dependency.

### For Review Agents

During review, check:

- [ ] No hard-coded credentials in source code
- [ ] Settings use env vars (with vault as optional fallback)
- [ ] Model IDs use vault aliases where available
- [ ] `credentials.yaml` is NOT referenced in any commit

---

## 7. Setup & Maintenance

### First-Time Setup

```bash
# 1. Install Cue into a project (creates spoke .cue/ with hub pointer)
npx ts-node scripts/install-cue.ts /path/to/project

# 2. Populate hub shared credentials
python scripts/init-vault.py --interactive

# 3. Verify vault health
python scripts/init-vault.py --check
```

### Adding Shared Credentials

Place credentials in the hub shared vault for all projects to access:

```bash
# Edit cue/.cue/vault/shared/credentials.yaml
# All spoke projects resolve these via the hub chain
```

### Adding Project-Specific Credentials

For credentials only one project needs, choose one location:

- **Hub-managed** (preferred): `cue/.cue/vault/{project}/credentials.yaml`
  — centrally managed, visible in the hub, available when running from
  any directory.
- **Project-local** (override): `<project>/.cue/vault/credentials.yaml`
  — highest priority, useful for local dev overrides.

### Adding a New Service

1. Add the service definition to `cue/registry/services.yaml`
2. Add credentials to the appropriate vault tier
3. Add the service schema to `scripts/init-vault.py` (`SERVICE_SCHEMA`)

### Adding a New Model

1. Add the model entry to `cue/registry/models.yaml`
2. Include aliases for common short names

### Rotating Credentials

1. Update credentials in the hub vault (shared or per-project)
2. All projects using the vault pick up changes on next settings load
3. No per-project `.env` updates needed (unless using env sync)

---

## 8. Credential Intake Protocol (All Agents — Mandatory)

When a user provides a new credential during conversation (connection string,
API key, token, URI), the receiving agent MUST store it through the vault —
not only in `.env`.

### Trigger

Any of:
- User pastes a connection string, API key, or token
- User says "here is my [service] credential"
- A script or tool outputs a new credential that should persist

### Procedure

1. **IDENTIFY** the service (MongoDB, ExternalCRM, ContentPlatform, Jira, etc.)
2. **CHECK** if this service already exists in the vault chain
   (project vault → hub project vault → hub shared vault)
3. **DETERMINE** the correct tier:

   | Condition | Tier | Location |
   |-----------|------|----------|
   | Used by multiple projects | Hub shared | `<hub>/.cue/vault/shared/credentials.yaml` |
   | Used by one project | Hub project | `<hub>/.cue/vault/{project}/credentials.yaml` |
   | Dev-only override | Project vault | `<project>/.cue/vault/credentials.yaml` |

4. **STORE** the credential in the correct `credentials.yaml` with the
   service name as the top-level key and field names matching the service
   definition in `registry/services.yaml`
5. **VERIFY** the service exists in `registry/services.yaml`. If not, add
   a service definition with `name`, `category`, `fields`, and `env_mapping`
6. **SYNC** the project's `.env` file if vault hydration is configured
   (write the managed block with `[vault:service]` markers)
7. **CONFIRM** to the user:
   ```
   Stored [service] credential in [tier] vault.
   Available to: [list of projects that can resolve it].
   ```

### Example

User provides a MongoDB URI:

```
Agent response:
  1. Service: mongodb (exists in registry/services.yaml)
  2. Tier: hub shared (used by example-backend and example-frontend)
  3. Stored in: cue/.cue/vault/shared/credentials.yaml
  4. Env mapping: MONGO_URI → mongodb.uri
  5. Available to: all spoke projects via hub resolution
```

### What NOT to Do

- Do NOT only add the credential to `.env` and stop
- Do NOT hardcode credentials in source code or plan files
- Do NOT store credentials in the hub's `registry/services.yaml` (that file
  holds service *definitions*, not secrets)
- Do NOT skip the tier determination — putting everything in the project
  vault defeats the purpose of the hub-and-spoke model

---

## 9. Future Enhancements (Not In Scope)

| Enhancement | Description |
|-------------|-------------|
| Encryption at rest | Encrypt `credentials.yaml` with `age` or `sops` |
| `cue inject` CLI | Generate `.env` from vault for non-Python projects |
| MCP auto-config | Auto-configure Cursor's MCP settings from `mcps.yaml` |
| CI/CD integration | Vault-aware CI that reads from secrets manager |
