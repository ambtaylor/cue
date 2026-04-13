# Project-level Cue state (`docs/projects/`)

This directory is the **canonical** place for workspace-specific Cue artifacts:

- **`plans/active`** / **`plans/archive`** — implementation plans for app repositories (not for hub-only meta work; the hub continues to use `cue/docs/plans/` for Cue-system plans).
- **`knowledge/`** — API maps and integration references for that project.
- **`rules/`** — project checklists and standards that are not hub-shared.
- **`architecture/`** — optional diagrams and design references.

## Working in a spoke

1. Open a **multi-root** workspace that includes this hub (`cue`) and the app repo.
2. Resolve plan paths using **`docs/_ai_system/standards/control-plane-paths.md`**.
3. Do **not** recreate full `docs/plans/` or `docs/_ai_system/agents/` trees in app repos; run `/install` from the hub to scaffold a **minimal** spoke only.

## Symlink policy

Symlinking `app/docs/plans/active` → hub `docs/projects/{app}/plans/active` is **not** required and can break on Windows. Prefer multi-root + explicit hub paths in agents.
