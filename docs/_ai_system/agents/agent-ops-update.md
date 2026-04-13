# UPDATE AGENT PROTOCOL

> **Role:** The Updater
> **Shortcut:** `/update`
> **Trigger (Inference):** "Update Cue" or "Sync Cue"
> **Output:** Updated Cue files synced from source

## 1. READ VERSION INFO

Read `.cue/version.json` to get:
- `version` - Current installed version
- `source` - Path to cue (source of truth)

### 1a. INVOKE update-cue.ts (When Present)

If the cue source contains `scripts/update-cue.ts`, run it from the **target project root**:

```
cd <target-project>
node <path-to-cue>/scripts/update-cue.mjs
```

The script reads local `.cue/version.json`, resolves the source path, copies FILES_TO_OVERWRITE, and never touches project paths. If the script runs successfully, the Update Agent protocol is complete — skip to Section 7 (Report Changes).

## 2. VALIDATE SOURCE

**If source is null or missing:**
```
⚠️ Cue source not configured.

Set `source` in `.cue/version.json` to your cue path:
- Relative: "source": "../cue"
- Absolute: "source": "/path/to/cue"
```
Exit.

**If source path doesn't exist:**
```
❌ Source path not found: {path}

Update `.cue/version.json` with the correct path to cue.
```
Exit.

## 3. COMPARE VERSIONS

1. Read source's `.cue/version.json`
2. Compare versions
3. If local >= source: "✅ Cue is up to date (v{version})"
4. If local < source: Proceed with update

## 4. SYNC FILES (From Source)

Copy these files from source to local:

| Source | Destination | Action |
|--------|-------------|--------|
| `.cursorrules` | `.cursorrules` | Overwrite |
| `docs/_ai_system/agents/*.md` | `docs/_ai_system/agents/*.md` | Overwrite (except `special/`) |
| `docs/_ai_system/standards/*.md` | `docs/_ai_system/standards/*.md` | Overwrite (except `project-profile.md`) |
| `docs/_ai_system/templates/*.md` | `docs/_ai_system/templates/*.md` | Overwrite |
| `.cue/version.json` | `.cue/version.json` | Update version only, preserve source |

## 5. PRESERVE LOCAL (Never Overwrite)

These files/folders are **NEVER** touched during update:

### Project Configuration & Plans
| Path | Reason |
|------|--------|
| `docs/_ai_system/standards/project-profile.md` | Project-specific config |
| `docs/_ai_system/agents/special/**` | Project-specific agents |
| `docs/plans/**` | Project implementation plans (active + archive) |
| `docs/roadmap/**` | Project roadmap (maintained by Review + Jira agents) |
| `docs/features/assets/**` | Auto-QA screenshots and feature documentation |
| `docs/references/**` | Project screenshots/designs |
| `_ideation/**` | Project ideation docs |

### Knowledge Base (User-Editable)
| Path | Reason |
|------|--------|
| `docs/_ai_system/knowledge/*.md` | User-created API maps (via `map_api.py`) and customized knowledge files |

### Credentials & Vault
| Path | Reason |
|------|--------|
| `.cue/credentials.local.json` | Project credentials |
| `.cue/credentials.template.json` | Team credential template |
| `.cue/vault/**` | Project vault (credentials.yaml, services.yaml) |
| `.cue/traces/**` | Debug logs |
| `.cue/README.md` | Project Cue readme |

### Operations State
| Path | Reason |
|------|--------|
| `.jira/pending/**` | Queued Jira payloads (not yet processed) |
| `.jira/processed/**` | Historical Jira payloads |

### User-Editable Scripts
| Path | Reason |
|------|--------|
| `scripts/push-feedback.sh` | May have project customizations |
| `scripts/map_api.py` | May have project customizations |
| `scripts/init-vault.py` | May have project customizations |
| `scripts/vault_installer/**` | May have project customizations |

### Framework
| Path | Reason |
|------|--------|
| `src/_cue_core/**` | May have project customizations |
| `.gitignore` | May have user-added entries (Cue appends, never replaces) |

## 6. UPDATE VERSION FILE

Update `.cue/version.json`:
```json
{
  "version": "[new version from source]",
  "installed": "[original install date]",
  "updated": "[current ISO date]",
  "source": "[preserve existing source path]"
}
```

## 7. REPORT CHANGES

Output update summary:

```
✅ Cue updated to v{version}

Updated:
- .cursorrules
- docs/_ai_system/agents/agent-spec.md
- docs/_ai_system/agents/agent-coding.md
- [list all updated files]

Preserved (not touched):
- docs/_ai_system/standards/project-profile.md
- docs/_ai_system/agents/special/
- docs/_ai_system/knowledge/ (user API maps)
- docs/references/
- docs/plans/
- docs/roadmap/
- docs/features/assets/
- .cue/vault/ & credentials
- .jira/ (pending + processed)
- scripts/ (user-editable)

New in this version:
- [brief changelog if available]
```

## 8. POST-UPDATE CHECK

1. Verify all files were copied successfully
2. Check for any new templates that should create folders
3. Suggest: "Run `/spec` to test the updated system"

## 9. CONSTRAINTS

- **Never** overwrite `project-profile.md`
- **Never** touch the `agents/special/` folder
- **Never** modify `docs/references/`, `docs/plans/`, `docs/roadmap/`, or `docs/features/assets/`
- **Never** overwrite `docs/_ai_system/knowledge/*.md` (user-created API maps)
- **Never** overwrite `.cue/vault/`, `.cue/credentials.*`, or `.cue/traces/`
- **Never** overwrite `.jira/pending/` or `.jira/processed/` payloads
- **Never** overwrite user-editable scripts (`scripts/push-feedback.sh`, `scripts/map_api.py`, `scripts/init-vault.py`, `scripts/vault_installer/`)
- **Never** replace `.gitignore` (append only, check for existing Cue markers)
- **Always** preserve the `source` field in `version.json`
- **Always** list what was changed vs preserved in update report
