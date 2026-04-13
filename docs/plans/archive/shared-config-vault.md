# IMPLEMENTATION PLAN: shared-config-vault

> **REQUIRED AGENTS:** Spec -> Code -> Review (multi-language: TypeScript install script + Python resolver library)
> **STATUS:** Verified
> **CREATED:** 2026-02-13
> **LAST UPDATED:** 2026-02-18
> **SCOPE:** ADE Core infrastructure — cross-project credential vault, API registry, model catalog, MCP registry

---

## 1. Context & Goal

### What are we building?

A **shared configuration vault** that lives at `~/.ade/` (user's home directory) and provides every ADE-managed project with:

1. **Credential Vault** (`~/.ade/vault/credentials.yaml`) — Reusable tokens/keys/secrets for systems used across projects: ExternalCRM, ContentPlatform, CX Playground, DUO, ML platform, PromptStore, MongoDB, Jira, Atlassian
2. **API Registry** (`~/.ade/registry/apis.yaml`) — Endpoint URLs and connection profiles for services, with env-var mappings so any project can say "I need ExternalCRM" and get the right env vars injected
3. **Model Catalog** (`~/.ade/registry/models.yaml`) — CX Playground model names with human-friendly aliases. Say "use GPT-5.2" or "use Claude Sonnet" and the hub resolves the correct provider-prefixed model identifier
4. **MCP Registry** (`~/.ade/registry/mcps.yaml`) — MCP server configurations for Cursor IDE, reusable across workspaces
5. **Python Resolver Library** (`cue-vault`) — A small Python package that any Python project can import to read from the vault, resolve model aliases, and hydrate env vars
6. **Install/Init Tooling** — Updated `install-ade.ts` to bootstrap `~/.ade/` on first install; `init-vault` interactive script for populating credentials

### Why are we building it?

- Multiple projects (example-backend, example-backend-v2, example-frontend, example-ml-app, ReportAgent, example-prompt-wizard) all need the same ExternalCRM tokens, DUO credentials, CX Playground keys, and ML platform configs
- Currently, each project has its own `.env` with copy-pasted credentials — error-prone, tedious to rotate, and easy to forget one
- Model names are long, provider-prefixed strings that are hard to remember (`us.anthropic.claude-sonnet-4-20250514-v1:0`)
- When starting a new project, there's no way to say "I need ExternalCRM and CX Playground" and have credentials + endpoints wired automatically
- MCP configs get manually re-created per workspace in Cursor
- ADE agents have no awareness of what services/models are available — they can't help you configure a new project

### Success Criteria

- [ ] `~/.ade/` exists as a persistent, cross-project configuration directory
- [ ] Any ADE-managed project can read credentials from the vault without copying them into its own `.env`
- [ ] Model aliases work: "GPT-5.2" resolves to `gpt-5.2`, "Claude Sonnet" resolves to `us.anthropic.claude-sonnet-4-20250514-v1:0`
- [ ] `hydrate_env(['external_crm', 'cx_playground', 'duo'])` returns a complete env dict
- [ ] Vault is optional and additive: projects without vault still work via `.env`
- [ ] ADE install script creates `~/.ade/` structure on first run
- [ ] A new ADE standard documents vault usage for all agents

---

## 2. Package Structure

### `~/.ade/` Global Directory

```
~/.ade/
├── vault/
│   ├── credentials.yaml          # All tokens, keys, secrets (file permissions: 600)
│   └── credentials.schema.yaml   # Schema for validation (optional, future)
├── registry/
│   ├── apis.yaml                 # Service endpoint profiles + env var mappings
│   ├── models.yaml               # CX Playground model catalog with aliases
│   └── mcps.yaml                 # MCP server configurations for Cursor
├── config.yaml                   # Global ADE preferences
└── README.md                     # Setup instructions
```

### Cue hub changes

```
scripts/
├── install-ade.ts                # MODIFIED — creates ~/.ade/ on first install
└── init-vault.py                 # NEW — interactive vault initialization

docs/_ai_system/
├── standards/
│   └── vault-standard.md         # NEW — ADE standard for vault usage across projects
└── agents/
    └── (existing agents gain vault awareness via the standard)

lib/
└── cue_vault/                    # NEW — Python resolver library (pip-installable)
    ├── __init__.py
    ├── resolver.py               # VaultResolver implementation
    ├── models.py                 # Model alias resolution
    ├── exceptions.py             # VaultError hierarchy
    └── py.typed                  # PEP 561 marker
```

### Per-Project Integration (e.g., example-backend-v2)

Each consuming project adds minimal glue code:
```
src/config/
├── settings.py                   # MODIFIED — vault as Pydantic custom settings source
└── (no vault_resolver.py needed — import from cue_vault)
```

---

## 3. Data Models

### A. Credential Vault (`~/.ade/vault/credentials.yaml`)

```yaml
# ~/.ade/vault/credentials.yaml
# All secrets — NEVER commit. File permissions: 600 (owner-only read/write).

external_crm:
  api_token: "sf-xxxx-yyyy"
  proxy_url: "https://external-crm-proxy.example.com/v1/external-crm/query"

duo:
  client_id: "duo-client-id"
  client_secret: "duo-client-secret"
  token_url: "https://auth.example.com/as/token.oauth2"

cx_playground:
  api_key: "your-jwt-token"
  endpoint: "https://cxai-playground.example.com"

prompt_store:
  api_key: "ls-key"
  endpoint: "https://prompt-store.example.com/api"
  project: "demo_author"

ml_platform:
  api_base: "https://ml-api-url"
  ingest_base: "https://ml-ingest-url"
  neo4j_uri: "neo4j+s://..."
  neo4j_uri_poc: "neo4j+s://..."
  username: "neo4j-user"
  password: "neo4j-pass"
  db_bugs: "bug-db-name"
  db_docs: "docs-db-name"

content_platform:
  api_base: "https://content-api-url"
  search_url: "https://content-search-url"
  auth_url: "https://content-auth-url"
  client_id: "content-client"
  client_secret: "content-secret"
  kcs_user: "kcs-user"
  kcs_pass: "kcs-pass"

mongodb:
  uri: "mongodb+srv://..."
  database: "kcs-db"

jira:
  url: "https://your-domain.atlassian.net"
  email: "your-email@example.com"
  api_token: "jira-pat-token"
  project_key: "DEMO"

atlassian:
  url: "https://your-domain.atlassian.net"
  email: "your-email@example.com"
  api_token: "atlassian-pat"
```

### B. Model Catalog (`~/.ade/registry/models.yaml`)

```yaml
# ~/.ade/registry/models.yaml
# Human-friendly aliases → CX Playground model identifiers

provider: cx_playground
endpoint: "https://cxai-playground.example.com"

models:
  # --- OpenAI ---
  gpt-5.2:
    id: "gpt-5.2"
    provider: openai
    aliases: ["gpt5.2", "gpt52", "GPT-5.2", "GPT5.2"]
    context_window: 128000
    capabilities: [chat, function_calling, vision]

  gpt-4.1:
    id: "gpt-4.1"
    provider: openai
    aliases: ["gpt41", "GPT-4.1", "GPT41"]
    context_window: 128000
    capabilities: [chat, function_calling, vision]

  gpt-4o:
    id: "gpt-4o"
    provider: openai
    aliases: ["gpt4o", "GPT-4o", "GPT4o", "4o"]
    context_window: 128000
    capabilities: [chat, function_calling, vision]

  gpt-4o-mini:
    id: "gpt-4o-mini"
    provider: openai
    aliases: ["gpt4o-mini", "4o-mini", "mini"]
    context_window: 128000
    capabilities: [chat, function_calling]

  # --- Anthropic (via CX Playground) ---
  claude-sonnet-4:
    id: "us.anthropic.claude-sonnet-4-20250514-v1:0"
    provider: anthropic
    aliases: ["claude-sonnet", "sonnet-4", "sonnet4", "Claude Sonnet 4", "claude sonnet"]
    context_window: 200000
    capabilities: [chat, function_calling, vision]

  claude-opus-4:
    id: "us.anthropic.claude-opus-4-20250514-v1:0"
    provider: anthropic
    aliases: ["claude-opus", "opus-4", "opus4", "Claude Opus 4"]
    context_window: 200000
    capabilities: [chat, function_calling, vision]

  claude-haiku-3.5:
    id: "us.anthropic.claude-3-5-haiku-20241022-v1:0"
    provider: anthropic
    aliases: ["haiku", "claude-haiku", "haiku-3.5"]
    context_window: 200000
    capabilities: [chat]

  # --- Google (via CX Playground) ---
  gemini-2.5-pro:
    id: "google/gemini-2.5-pro"
    provider: google
    aliases: ["gemini-pro", "gemini25pro", "Gemini 2.5 Pro", "gemini pro"]
    context_window: 1000000
    capabilities: [chat, function_calling, vision]

  gemini-2.5-flash:
    id: "google/gemini-2.5-flash"
    provider: google
    aliases: ["gemini-flash", "flash", "gemini25flash"]
    context_window: 1000000
    capabilities: [chat, function_calling]

# Default model by task type (ADE agents can reference these)
defaults:
  chat: gpt-4o
  summarization: gpt-5.2
  authoring: claude-sonnet-4
  validation: gemini-2.5-pro
  code_generation: claude-sonnet-4
```

### C. API Registry (`~/.ade/registry/apis.yaml`)

```yaml
# ~/.ade/registry/apis.yaml
# Reusable service connection profiles.
# env_mapping: vault dotted-path → env var name that projects expect.

services:
  external_crm:
    name: "ExternalCRM (via proxy)"
    description: "Case data, notes, attachments via ExternalCRM proxy"
    auth_type: duo_oauth + api_token
    required_credentials: [external_crm.api_token, duo.client_id, duo.client_secret]
    env_mapping:
      EXTERNAL_CRM_API_TOKEN: external_crm.api_token
      DUO_CLIENT_ID: duo.client_id
      DUO_CLIENT_SECRET: duo.client_secret
      DUO_TOKEN_URL: duo.token_url

  cx_playground:
    name: "CX AI Playground"
    description: "Unified LLM proxy (OpenAI/Anthropic/Google APIs)"
    auth_type: bearer_jwt
    required_credentials: [cx_playground.api_key]
    env_mapping:
      OPENAI_API_KEY: cx_playground.api_key
      CXGENAI_PLAGROUND_KEY: cx_playground.api_key
      CXPLAYGROUND_ENDPOINT: cx_playground.endpoint

  ml_platform:
    name: "ML platform (document graph)"
    description: "Neo4j-backed knowledge graph for article search and indexing"
    auth_type: basic
    required_credentials: [ml_platform.api_base, ml_platform.username, ml_platform.password]
    env_mapping:
      ML_API_BASE: ml_platform.api_base
      ML_API_INGEST_BASE: ml_platform.ingest_base
      ML_URI: ml_platform.neo4j_uri
      ML_OLD_URI: ml_platform.neo4j_uri_poc
      ML_USER: ml_platform.username
      ML_PASSWORD: ml_platform.password
      DB_BUGS: ml_platform.db_bugs
      DB_DOCS: ml_platform.db_docs

  content_platform:
    name: "ContentPlatform"
    description: "Article publishing and search platform"
    auth_type: session_key
    required_credentials: [content_platform.client_id, content_platform.client_secret]
    env_mapping:
      CONTENT_API_BASE: content_platform.api_base
      CONTENT_SEARCH_URL: content_platform.search_url
      CONTENT_AUTH_URL: content_platform.auth_url
      CONTENT_CLIENT_ID: content_platform.client_id
      CONTENT_CLIENT_SECRET: content_platform.client_secret
      CONTENT_KCS_USER: content_platform.kcs_user
      CONTENT_KCS_PASS: content_platform.kcs_pass

  prompt_store:
    name: "PromptStore"
    description: "Prompt versioning and tracing"
    auth_type: api_key
    required_credentials: [prompt_store.api_key]
    env_mapping:
      LANGCHAIN_API_KEY: prompt_store.api_key
      LANGCHAIN_ENDPOINT: prompt_store.endpoint
      LANGCHAIN_TRACING_V2: "true"
      LANGCHAIN_PROJECT: prompt_store.project

  jira:
    name: "Jira (Atlassian)"
    description: "Project management and ticket tracking"
    auth_type: pat
    required_credentials: [jira.api_token, jira.email]
    env_mapping:
      JIRA_BASE_URL: jira.url
      JIRA_TOKEN: jira.api_token
      JIRA_EMAIL: jira.email

  atlassian:
    name: "Atlassian (Confluence)"
    description: "Documentation wiki"
    auth_type: pat
    required_credentials: [atlassian.api_token, atlassian.email]
    env_mapping:
      CONFLUENCE_URL: atlassian.url
      CONFLUENCE_EMAIL: atlassian.email
      CONFLUENCE_API_TOKEN: atlassian.api_token

  mongodb:
    name: "MongoDB"
    description: "Document database for persistence"
    auth_type: connection_string
    required_credentials: [mongodb.uri]
    env_mapping:
      MONGO_URI: mongodb.uri
```

### D. MCP Registry (`~/.ade/registry/mcps.yaml`)

```yaml
# ~/.ade/registry/mcps.yaml
# MCP server configurations for Cursor IDE.
# Credential references resolve from vault/credentials.yaml.

servers:
  jira:
    name: "Jira MCP"
    command: "npx"
    args: ["-y", "@anthropic/mcp-jira"]
    env_mapping:
      JIRA_URL: jira.url
      JIRA_EMAIL: jira.email
      JIRA_API_TOKEN: jira.api_token

  confluence:
    name: "Confluence MCP"
    command: "npx"
    args: ["-y", "@anthropic/mcp-confluence"]
    env_mapping:
      CONFLUENCE_URL: atlassian.url
      CONFLUENCE_EMAIL: atlassian.email
      CONFLUENCE_API_TOKEN: atlassian.api_token

  # Extend as you add more MCPs
```

### E. Global Config (`~/.ade/config.yaml`)

```yaml
# ~/.ade/config.yaml
# Global ADE preferences

ade_source: "/path/to/cue-hub"
default_language: python
default_llm_provider: cx_playground
vault_version: 1
```

---

## 4. Protocol Contracts (Python Resolver Library)

### A. VaultResolver Protocol

```python
from typing import Protocol

class VaultResolver(Protocol):
    """Resolves credentials and config from ~/.ade/vault/."""

    def get_credential(self, path: str) -> str | None:
        """Get a single credential by dotted path.
        E.g. 'external_crm.api_token' → 'sf-xxxx-yyyy'
        """
        ...

    def get_service_env(self, service: str) -> dict[str, str]:
        """Get all env vars for a named service.
        E.g. 'external_crm' → {'EXTERNAL_CRM_API_TOKEN': '...', 'DUO_CLIENT_ID': '...', ...}
        """
        ...

    def resolve_model(self, alias: str) -> str:
        """Resolve a human-friendly model alias to CX Playground model ID.
        E.g. 'GPT-5.2' → 'gpt-5.2'
        E.g. 'Claude Sonnet' → 'us.anthropic.claude-sonnet-4-20250514-v1:0'
        """
        ...

    def get_model_info(self, alias: str) -> dict | None:
        """Get full model metadata (provider, context_window, capabilities)."""
        ...

    def hydrate_env(self, services: list[str]) -> dict[str, str]:
        """Given service names, return merged env dict.
        E.g. hydrate_env(['external_crm', 'cx_playground', 'duo']) → {all env vars}
        """
        ...

    def list_services(self) -> list[str]:
        """List all available service names from the API registry."""
        ...

    def list_models(self) -> dict[str, str]:
        """List all model aliases → model IDs."""
        ...
```

### B. FileVaultResolver (Concrete Implementation)

```python
class FileVaultResolver:
    """Reads YAML files from ~/.ade/ to resolve credentials and configs.

    Graceful degradation: if ~/.ade/ is missing, all methods return
    None/empty dicts and log a warning. Projects fall through to .env.
    """

    def __init__(self, vault_dir: Path | None = None) -> None:
        self._vault_dir = vault_dir or Path.home() / ".ade"
        self._credentials: dict | None = None  # Lazy-loaded
        self._apis: dict | None = None          # Lazy-loaded
        self._models: dict | None = None        # Lazy-loaded
```

---

## 5. Custom Exceptions

```python
class VaultError(Exception):
    """Base for all vault-related errors."""

class VaultNotFoundError(VaultError):
    def __init__(self) -> None:
        super().__init__(
            "ADE vault not found at ~/.ade/vault/. "
            "Run 'ade init-vault' or create ~/.ade/vault/credentials.yaml manually."
        )

class VaultCredentialMissingError(VaultError):
    def __init__(self, path: str) -> None:
        super().__init__(f"Credential not found in vault: {path}")
        self.path = path

class ModelAliasNotFoundError(VaultError):
    def __init__(self, alias: str, available: list[str]) -> None:
        super().__init__(
            f"Model alias '{alias}' not found. "
            f"Available: {', '.join(sorted(available))}"
        )
        self.alias = alias
        self.available = available

class ServiceNotFoundError(VaultError):
    def __init__(self, service: str, available: list[str]) -> None:
        super().__init__(
            f"Service '{service}' not in API registry. "
            f"Available: {', '.join(sorted(available))}"
        )
        self.service = service
        self.available = available
```

---

## 6. Definition of Done

### ADE Core (this plan)
- [ ] `~/.ade/` directory structure created with all YAML files
- [ ] `lib/cue_vault/` Python resolver library with full type hints
- [ ] Resolver handles: credentials, model aliases, service env mapping, hydration
- [ ] Graceful degradation when `~/.ade/` is missing (warning, not crash)
- [ ] File permissions enforced: `0600` on `credentials.yaml`
- [ ] `scripts/install-ade.ts` updated to bootstrap `~/.ade/` on first install
- [ ] `scripts/init-vault.py` interactive setup script
- [ ] `docs/_ai_system/standards/vault-standard.md` ADE standard document
- [ ] Unit tests for resolver (pytest, parametrize)
- [ ] README.md in `~/.ade/` with usage instructions

### Per-Project Integration (documented, not built here)
- [ ] Integration guide in vault-standard.md explains how any project wires vault into its settings
- [ ] Example for Pydantic BaseSettings custom source (Python projects)
- [ ] Example for dotenv override (Node/React projects)

---

## 7. Step-by-Step Execution

### Phase 1: Create `~/.ade/` Vault Structure

1. [x] Create directory tree: `~/.ade/vault/`, `~/.ade/registry/`
2. [x] Write `~/.ade/vault/credentials.yaml` (template with placeholders — populate with real values)
3. [x] Write `~/.ade/registry/models.yaml` (from Section 3B)
4. [x] Write `~/.ade/registry/apis.yaml` (from Section 3C)
5. [x] Write `~/.ade/registry/mcps.yaml` (from Section 3D)
6. [x] Write `~/.ade/config.yaml` (from Section 3E)
7. [x] Write `~/.ade/README.md` with setup and usage instructions
8. [x] Set permissions: `chmod 600 ~/.ade/vault/credentials.yaml`

### Phase 2: Build Python Resolver Library (`lib/cue_vault/`)

9. [x] Create `lib/cue_vault/__init__.py` — public API re-exports
10. [x] Create `lib/cue_vault/resolver.py` — `FileVaultResolver` implementation
11. [x] Implement `get_credential()` — dotted-path YAML lookup
12. [x] Implement `resolve_model()` — case-insensitive alias matching
13. [x] Implement `get_service_env()` — service name → env var dict
14. [x] Implement `hydrate_env()` — multi-service merge
15. [x] Implement `list_services()` and `list_models()` — discovery helpers
16. [x] Create `lib/cue_vault/models.py` — model alias resolution helpers
17. [x] Create `lib/cue_vault/exceptions.py` — VaultError hierarchy
18. [x] Create `lib/cue_vault/py.typed` — PEP 561 marker

### Phase 3: Tests for Resolver

19. [x] Create `tests/test_vault/conftest.py` — temp `~/.ade/` fixture with sample YAML
20. [x] Create `tests/test_vault/test_resolver.py` — credential lookup, missing paths, graceful fallback
21. [x] Create `tests/test_vault/test_models.py` — alias resolution (exact, fuzzy, case-insensitive, unknown)
22. [x] Hydrate env tests included in `test_resolver.py` (TestHydrateEnv class)

### Phase 4: ADE Tooling Updates

23. [x] Update `scripts/install-ade.ts` — add `~/.ade/` bootstrap step (create dirs, write README, skip if exists)
24. [x] Create `scripts/init-vault.py` — interactive prompts to populate credentials.yaml
25. [x] Create `docs/_ai_system/standards/vault-standard.md` — how agents and projects use the vault

### Phase 5: Documentation & Agent Awareness

26. [x] Update Cue hub `project-profile.md` with vault section
27. [x] Update `rule_registry.md` to register vault standard
28. [x] Add integration examples to vault-standard.md (Pydantic BaseSettings, dotenv, Node)

---

## 8. Risks & Mitigations

| Risk | Mitigation |
|------|------------|
| YAML credentials in plaintext at `~/.ade/vault/` | File permissions `0600`; future: encrypt with `age`/`sops` |
| Breaking existing `.env`-based workflow | Vault is additive fallback — `.env` always wins (highest priority) |
| Model alias collisions | Case-insensitive match, but exact match wins; aliases are unique per model |
| `~/.ade/` doesn't exist on CI/CD | Graceful degradation — falls through to env vars; CI uses env vars directly |
| Library versioning across projects | Resolver is simple enough to vendor or install via `pip install -e /path/to/cue-hub/lib/cue_vault` |
| Non-Python projects can't use the resolver | They use `.env` hydration via `ade inject` CLI or manual copy; vault-standard.md documents alternatives |

---

## 9. Consuming Projects

The following projects should integrate with the vault (each gets its own slim integration plan):

| Project | Language | Integration |
|---------|----------|-------------|
| **example-backend-v2** | Python | Pydantic custom settings source + vault resolver import |
| **example-backend** (v1) | Python | Optional; still uses `.env` (legacy, not migrating) |
| **example-frontend** | TypeScript | Reads `.env` hydrated by `ade inject` or manual |
| **example-ml-app** | TypeScript | Same as example-frontend |
| **ReportAgent** | Python | Pydantic custom settings source + vault resolver import |
| **example-prompt-wizard** | Python | Same as ReportAgent |

> **See:** `example-backend-v2/docs/plans/active/vault-integration.md` for the first consumer integration plan.

---

## 10. Agent Notes

### Spec Agent Notes
- This plan is **Cue hub infrastructure** that lives in the hub repository. Consuming projects get slim integration plans that reference this.
- The Python resolver library lives at `/path/to/cue-hub/lib/cue_vault/` and is installed into projects via `pip install -e` (editable) or copied.
- Model IDs in the catalog are based on what's currently used in example-backend-v2's `settings.py` and `example_env.txt`. Validate against the actual CX Playground API.
- Encryption of `credentials.yaml` (via `age` or `sops`) is a natural Phase 2 enhancement — NOT in scope for this plan.
- MCP registry is informational for now; automation to configure Cursor's MCP settings from it is a future enhancement.

---

## 11. Jira Tracking

| Payload | File | Status |
|---------|------|--------|
| Story + 7 Tasks | `.jira/pending/create-story-shared-config-vault-1771020424.json` | Pending |

Run `/jira check` to review before syncing.

---

## 12. Changelog

| Date | Change | Agent |
|------|--------|-------|
| 2026-02-13 | Plan created (originally in example-backend-v2, moved to the Cue hub as primary location) | Spec (Python) |
| 2026-02-18 | Phases 4-5 implemented: install-ade.ts bootstrap, init-vault.py, vault-standard.md, project-profile + registry updates | Code (Python) |
| 2026-02-18 | **Architecture pivot:** Vault extended from global-only (`~/.ade/`) to two-tier per-project (`<project>/.ade/vault/`) + global fallback. See `interactive-vault-install.md` for the full per-project spec. New modules: `health.py` (data-driven health checks), `sync.py` (.env synchronization with vault markers), `vault_io.py`, `service_picker.py`, `renderer.py`. Master service registry at `/path/to/cue-hub/registry/services.yaml`. Resolver updated to prioritize project-level vault. 105 tests passing. | Code (Python) |
