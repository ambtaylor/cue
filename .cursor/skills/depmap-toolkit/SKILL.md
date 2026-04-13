# depmap-toolkit

## Metadata

- **Name:** `depmap-toolkit`
- **Description:** Scan and validate intra-project import boundaries using dependency-cruiser (TypeScript/React/Angular) and import-linter (Python), plus a Python AST graph generator for `dependency-map.json`.
- **Triggers:** dependency map, boundary, import-linter, dependency-cruiser, depmap, circular imports, architecture
- **Version:** 1.1

## Standard

- `docs/_ai_system/standards/dependency-architecture.md` — two-channel model, staleness, agent usage.

## Operations

| Operation | Script | Purpose |
|-----------|--------|---------|
| `depmap_scan` | `tools/depmap_scan` | Emit full dependency graph JSON (depcruise or `python_ast_map.py`). |
| `depmap_validate` | `tools/depmap_validate` | Enforce boundaries (`depcruise --validate`, `lint-imports`). |
| `depmap_boundaries` | `tools/depmap_boundaries` | Print or scaffold starter boundary configs from detected language / profile. |
| `depmap_circular` | `tools/depmap_circular` | Report circular dependency clusters (Tarjan SCC on graph JSON). |

## Prerequisites

| Stack | CLI | Notes |
|-------|-----|--------|
| TS/React/Angular | `npm install --save-dev dependency-cruiser` | **Must be installed locally** in the project (not via `npx --yes`). See Troubleshooting. Config `.dependency-cruiser.cjs` for validate. |
| Python | `pip install import-linter` | `lint-imports` or `python -m lint_imports`. |
| Python map | Python 3.9+ | AST scanner has no extra pip deps. |

> **Critical (TS/Angular):** `npx --yes dependency-cruiser` installs to a temp cache directory that **cannot see the project's TypeScript**. The scan silently returns 0 modules with exit code 0. Always install dependency-cruiser as a local devDependency. You can uninstall after scanning if desired.

## Language detection

1. `project-profile.md` or `profile.md` at **project root** — `**Language:**` / `Language:` lines (Python vs TypeScript/React/Angular).
2. `angular.json` → TypeScript (Angular).
3. `package.json` → TypeScript; `pyproject.toml` → Python.
4. `requirements.txt` or `src/**/*.py` → Python (heuristic fallback).

Angular keywords in profile (`Angular`, `NgModule`, `NgRx`, `.component.ts`) are also detected.

Override by exporting `DEPMAP_LANG=typescript|python` before running tools (optional; not implemented in v1 — rely on profile files).

## Usage (from repo)

```bash
# Project root = spoke app (e.g. example-frontend checkout)
.cursor/skills/depmap-toolkit/tools/depmap_scan .
DEPMAP_OUT=dependency-map.json .cursor/skills/depmap-toolkit/tools/depmap_scan .

.cursor/skills/depmap-toolkit/tools/depmap_validate .

.cursor/skills/depmap-toolkit/tools/depmap_boundaries .
.cursor/skills/depmap-toolkit/tools/depmap_boundaries /path/to/project --write   # TS: writes starter .dependency-cruiser.cjs if missing

.cursor/skills/depmap-toolkit/tools/depmap_circular .
```

When Cue is the hub and the spoke lives elsewhere, pass the **absolute path to the spoke root** as the first argument.

## Outputs

- **depmap_scan:** JSON to stdout, or file when `DEPMAP_OUT` is set. Both Python and TS/Angular maps include `generated_at`, `tool`, `project`, `summary` envelope (v1.1+). Python maps additionally include `modules` and `edges` arrays; TS maps include raw dependency-cruiser `modules` with the envelope merged on top.
- **depmap_circular:** JSON `{ "circular": [ [...SCC] ], "count": N }`.

## Workflow

### Onboarding / refresh

1. Ensure profile exists (`project-profile.md` or `profile.md`).
2. `depmap_boundaries --write` (TypeScript) or paste Python snippet from `depmap_boundaries` into `pyproject.toml`.
3. `depmap_validate` until clean (or document baseline WARN in plan).
4. `depmap_scan` → copy `dependency-map.json` to `docs/projects/{name}/knowledge/` on the hub.

### Code pre-flight

Run `depmap_validate` after lint and before tests per `engineering-workflow.md` Check 4.5. Attach stdout to the plan Verification Contract. (Raw TS equivalent: `npx depcruise --config .dependency-cruiser.cjs src --output-type err`.)

### Debug cycles

Run `depmap_circular` for a focused SCC list without full rule validation noise.

## Troubleshooting

| Symptom | Likely cause | Action |
|---------|--------------|--------|
| `depcruise` not found | DevDependency missing | `npm install --save-dev dependency-cruiser` in spoke |
| **Scan returns 0 modules / 0 deps (TS/Angular)** | **dependency-cruiser installed via `npx --yes` cannot see project's TypeScript** | **Install locally: `npm install --save-dev dependency-cruiser`. Verify: `npx dependency-cruiser --info` should show `✔ typescript`.** |
| Scan returns 0 modules even with local install | `moduleResolution: "bundler"` in tsconfig | Add `--ts-pre-compilation-deps` flag (already included in toolkit v1.1+) |
| Language detected as "unknown" | No `profile.md`, `package.json`, `pyproject.toml`, or `requirements.txt` | Create a `profile.md` with `**Language:** Python` (or TypeScript) at project root |
| `lint-imports` not found | import-linter not installed | `pip install import-linter` in spoke venv |
| Empty or tiny JSON map (Python) | Wrong `src` root | Pass correct package root to `python_ast_map.py` |
| Validate passes but map shows unexpected edges | Test-only imports included | Align AST `src` roots with production packages per profile |
| SCC report noisy | Third-party paths in graph | Exclude `node_modules` / vendor paths in depcruise options |

Escalate persistent mismatch between **import-linter** and **AST map** to the Issue Register (see plan **R2**).

## Limitations

- Python AST map resolves modules to **logical dotted names**, not filesystem paths for all dynamic imports.
- `depmap_boundaries` starter rules are minimal; pilot projects must align rules with real `src/` trees (see Milestone 2 in the dependency-mapper plan).
- Angular projects with `moduleResolution: "bundler"` require `--ts-pre-compilation-deps` for dependency-cruiser to resolve imports (handled automatically in v1.1+).
