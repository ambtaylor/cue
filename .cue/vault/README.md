# Cue Hub Vault

Centralized credential store for all Cue-managed projects.

## Structure

```
vault/
├── shared/                 # Shared credentials (npm tokens, common API keys)
├── example-frontend/       # example-frontend specific credentials
├── example-backend/        # example-backend specific credentials
├── example-authoring-app/  # example-authoring-app specific credentials
├── example-ml-app-frontend/  # example-ml-app frontend specific credentials
├── example-ml-app-backend/   # example-ml-app backend specific credentials
└── README.md               # This file
```

## Resolution Order

When an agent or MCP tool needs credentials, the vault resolution chain is:

1. **Project `.cue/vault/`** — project-local overrides (highest priority)
2. **Hub `.cue/vault/{project}/`** — centrally-managed project credentials
3. **Hub `.cue/vault/shared/`** — shared credentials (npm tokens, common API keys)

First match wins. This means a project can override a shared credential by placing
its own version in its local vault.

## Security

- All credential files should have permissions `0600` (owner read/write only)
- Never commit credential files to version control
- The `.cue/` directory is gitignored by default
- Use `python scripts/init-vault.py --interactive` to populate credentials
