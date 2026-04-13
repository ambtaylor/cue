# Cue control plane Phase 2 — hub migration (complete)

> **Status:** Complete on `master`. All project state is canonical on the hub at `docs/projects/{project}/`. Spokes carry only `.cursor/rules/project-profile.mdc`, `.cue/version.json`, and vault.
> **Cursor plan:** `~/.cursor/plans/cue_deep_cleanup_control_plane_2e97bf24.plan.md`
> **Spec:** `docs/_ai_system/standards/control-plane-paths.md`, `docs/projects/MANIFEST.md`

## Done

- Migrated hub knowledge + `ui-state-regression-checklist` into `docs/projects/...`
- Copied `example-frontend` active plans from spoke into `docs/projects/example-frontend/plans/active/`
- Introduced `⟨CueActivePlans⟩` in agents + workflow; updated `.cursorrules` / `cue-supervisor.mdc`
- `install-cue.ts` v3.1 minimal spoke + hub `docs/projects/{name}/` scaffold
- `profile-mdc.ts` points at hub project trees
- **Manifest naming:** ✅ `workspace-manifest.json` uses hub key **`example-ml-app`** with path `../example-ml-app/example-ml-app-frontend`; `install-cue.ts` supports **`--project-key example-ml-app`**; `update-cue.ts` skips entries with no `.cue/version.json`
- **Spoke migration (Mar 2026):** Copied example-backend (16 plans + 3 knowledge) and example-angular-app (6 plans) to hub
- **Spoke legacy cleanup (Mar 2026):** Removed `docs/plans/` and `docs/_ai_system/knowledge/` from all 4 spokes (example-frontend, example-backend, example-angular-app, example-authoring-app). Removed stale `ui-state-regression-checklist.md` from example-frontend spoke.

## Follow-ups

- **Phase 3.4:** Orchestrator E2E (`p3-test-react-flow` in Cursor plan YAML) — ready now that Phase 2 is stable on `master`.
- **Optional spoke installs:** `example-ml-app-frontend` (`--project-key example-ml-app`) and `example-angular-app` (`--language angular`) can be installed as minimal spokes.

## Jira Tracking

*(Run `/jira sync` if formal tickets are required.)*
