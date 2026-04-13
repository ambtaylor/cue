# Cue Control Plane — Paths (v3.1)

> **SYSTEM ROLE:** Canonical locations for **plans**, **project knowledge**, and **project rules** when using the hub as the single control plane.

## 1. Principles

- **Hub repository** (`cue`): hosts shared agents, standards, registry, and **`docs/projects/{project}/`** for every registered workspace project.
- **Spoke repositories** (app repos): **minimal** Cue footprint — identity card (`.cue/version.json`, `.cursor/rules/project-profile.mdc`, `docs/_ai_system/standards/project-profile.md`, vault, optional `.jira/`). They do **not** own `docs/plans/` or hub knowledge trees.
- **`{project}`** is the workspace manifest key / repo folder name (e.g. `example-frontend`, `example-ml-app`). Known projects: `example-frontend`, `example-backend`, `example-ml-app`, `example-authoring-app`, `example-angular-app`, and the hub itself is **`cue`**.

## 2. Active Cue plans (implementation specs)

**Notation:** In agent protocols, **`⟨CueActivePlans⟩`** means the directory resolved from this table (no trailing ambiguity — always include `/` when concatenating paths).

| Where you are working | `⟨CueActivePlans⟩` |
|----------------------|---------------------|
| **Inside the `cue` hub repo** (meta/tooling work) | `docs/plans/active` |
| **Inside any app spoke** (multi-root workspace with hub) | `<hubRoot>/docs/projects/{project}/plans/active` |

`<hubRoot>` is the absolute or workspace-relative path to the `cue` repo (from `project-profile.mdc` **Hub** column or `.cue/version.json` `hub` / `source`).

**Archive:** Same subtree with `archive` instead of `active`.

## 3. Project knowledge (API maps, integration docs)

| Location | Path |
|----------|------|
| Per-project maps & guides | `<hubRoot>/docs/projects/{project}/knowledge/` |
| Hub-shared templates & multi-project maps | `docs/_ai_system/knowledge/` (only files that are explicitly shared — e.g. templates, `api-map-litellm.md`) |

When loading API maps for coding: prefer `docs/projects/{active-project}/knowledge/`, then fall back to hub-shared `docs/_ai_system/knowledge/`.

## 4. Project rules (checklists, project-only standards)

| Location | Path |
|----------|------|
| Per-project rules | `<hubRoot>/docs/projects/{project}/rules/` |

## 5. Resolving `{active-project}` (Supervisor Step 0.7)

1. **`--project <name>`** in the user message (if present).
2. **`REPO`** / **project** field in a handoff block.
3. **Open-file heuristic:** path segment under `CursorProjects/` matching a known `docs/projects/{name}` entry.
4. **`workspace-manifest.json`:** `projects` keys.
5. **Default:** if working directory is the hub repo → treat as **`cue`** (use `docs/plans/active/`); else use repo folder name **if** it exists under `docs/projects/`.

## 6. Jira / local automation (unchanged for now)

- Spokes may still keep **`.jira/pending`** and **`.jira/processed`** for payloads. Plan files referenced in payloads must use the **resolved** plan path (hub `docs/projects/...` for app work).

## 7. Migration

See `docs/projects/MANIFEST.md` for the migration manifest and source → destination map.
