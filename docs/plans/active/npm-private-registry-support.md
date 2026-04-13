# IMPLEMENTATION PLAN: npm-private-registry-support

> **REQUIRED AGENTS:** Spec -> Code -> Review
> **STATUS:** Draft
> **COMPLEXITY:** 5 — Complex
> **CATEGORY:** Standard + Toolkit Extension
> **LANGUAGE:** CUE

## 1. Context & Goal

**What:** Add first-class npm private registry support to the Cue system so agents configure `.npmrc` from the vault instead of creating stub packages when `npm install` fails for scoped dependencies.

**Why:** Cue agents currently have zero guidance on private npm registries. When `npm install` fails with 401/403/E404 for scoped packages like `@your-design-system` or `@your-design-system`, agents fall back to creating local stub packages (`_stubs/`) that:
- Break the UI (stubs are empty shells, not real components)
- Create 4000+ line PR diffs (40+ files of noise)
- Entangle dev infrastructure with feature work
- Make branches unrebaseable against master

The vault already stores both Artifactory credentials (`artifactory` for design system registry, `artifactory_cx_platform` for DesignSystem) in `cue/.cue/vault/shared/credentials.yaml`, but nothing connects them to agent behavior. The MCP tool `npm_auth_check.py` can READ `.npmrc` files but cannot WRITE them.

**Proof target:** `example-angular-app` project currently has `_stubs/` replacing real `@your-design-system` packages. After this plan, stubs are removed and real packages resolve from Artifactory.

## 2. Architecture & Patterns

This plan uses three Cue patterns:

| Pattern | What | Files |
|---------|------|-------|
| **Service Definition** | Add `npm_design_system` + `npm_design_system` to `registry/services.yaml` | 1 file |
| **Toolkit Extension** | Extend `npm_auth_check.py` MCP tool with `npm_registry_init` | 1 file |
| **Standard / Rule** | Add anti-stub rule to `cue-engineering.mdc` + update coding agents | 3-4 files |

The existing `npm_auth_check.py` MCP tool already handles READ; we extend it with WRITE. This avoids creating a new skill directory (the tool file already exists and is registered with the MCP server).

### Vault Credential Flow

```
Vault (shared/credentials.yaml)
  npm_design_system: { registry, username, password_b64, scopes }
  npm_design_system: { registry, username, password_b64, scopes }
        │
        ▼
npm_registry_init (MCP tool)
  1. Read vault npm_* entries
  2. Read project package.json scopes
  3. Match scopes → registries
  4. Write .npmrc
        │
        ▼
Project .npmrc (generated)
  @your-design-system:registry=https://artifactory.devhub-cloud.example.com/...
  //<host>/:_password=<from_vault>
  //<host>/:username=your-username
  //<host>/:always-auth=true
```

## 2A. Complexity Assessment

| Factor | Score | Rationale |
|--------|-------|-----------|
| Files | 2 | 7 cue system files + 3 example-angular-app files |
| Integration | 2 | Cross-system: rules + registry + agents + MCP tool + vault |
| Service | 1 | Extending existing MCP tool; new service defs in existing registry |
| Reversibility | 0 | All additive; `git revert` restores everything |
| Impact | 0 | Coding agents get a small pre-step; no behavioral change for existing working projects |
| **Total** | **5** | **Complex** — Bailout Plan required |

## 3. Proposed File Structure

### Milestone 1: Cue System Changes (~150 lines)

- [ ] `cue/registry/services.yaml` — Add `npm_design_system` and `npm_design_system` service definitions
- [ ] `cue/.cue/vault/shared/credentials.yaml` — Rename keys: `artifactory` → `npm_design_system`, `artifactory_cx_platform` → `npm_design_system`
- [ ] `cue/.cursor/rules/cue-engineering.mdc` — Add §4.6 Private Registry Resolution
- [ ] `cue/.cursor/mcp-server/core/npm_auth_check.py` — Add `npm_registry_init` tool
- [ ] `cue/.cue/registry/skills.yaml` — Register npm-registry skill entry
- [ ] `cue/docs/_ai_system/agents/agent-coding.md` — Add Dependency Resolution pre-step
- [ ] `cue/docs/_ai_system/agents/agent-coding-angular.md` — Add Dependency Resolution pre-step

### Milestone 2: example-angular-app Remediation (~20 lines changed + deletions)

- [ ] `example-angular-app/.npmrc` — Regenerated with full auth from vault
- [ ] `example-angular-app/package.json` — Restore real `@your-design-system/components: "3.1"` and `@your-design-system/styles: "^1.1.0"`
- [ ] `example-angular-app/_stubs/` — Delete entire directory (6 files)
- [ ] Verify: `npm install` resolves real packages; `npx ng build` passes

## 3A. Bailout / Rollback Plan

All changes are additive or key renames. Rollback procedure:

1. **Cue system:** `git checkout HEAD~1 -- registry/services.yaml .cursor/rules/cue-engineering.mdc .cursor/mcp-server/core/npm_auth_check.py .cue/registry/skills.yaml docs/_ai_system/agents/agent-coding.md docs/_ai_system/agents/agent-coding-angular.md`
2. **Vault:** Rename keys back: `npm_design_system` → `artifactory`, `npm_design_system` → `artifactory_cx_platform`
3. **example-angular-app:** `git checkout HEAD~1 -- .npmrc package.json` + restore `_stubs/` from git history

No schema migrations, no database changes, no external system modifications.

## 4. Definition of Done

### Milestone 1 (Cue System)
- [ ] `npm_design_system` and `npm_design_system` service definitions exist in `registry/services.yaml`
- [ ] Vault credentials renamed to match service keys
- [ ] `npm_registry_init` MCP tool implemented and callable
- [ ] Anti-stub rule §4.6 exists in `cue-engineering.mdc`
- [ ] Coding agents (React + Angular) reference §4.6 in pre-implementation step
- [ ] `npm-registry` registered in `skills.yaml` with correct keywords
- [ ] `npm_auth_check` still works (no regression)

### Milestone 2 (example-angular-app Proof)
- [ ] `_stubs/` directory deleted
- [ ] `package.json` references real `@your-design-system` versions from Artifactory
- [ ] `.npmrc` has full auth (scope + registry + password + username + always-auth)
- [ ] `npm install` resolves real `@your-design-system/components` and `@your-design-system/styles`
- [ ] `npx ng build` passes with 0 errors

## 5. Step-by-Step Execution

### Milestone 1: Cue System Changes

#### Task 1: Add service definitions to services.yaml (~30 lines)
**File:** `cue/registry/services.yaml`
**I/O:** Given existing services.yaml → append two new service blocks at the end

Add `npm_design_system` and `npm_design_system` following the existing service schema:

```yaml
npm_design_system:
  name: "DesignSystem registry (Artifactory)"
  description: "Design system npm packages (@your-design-system, @your-design-system-ui)"
  category: devops
  auth_type: npm_basic
  fields:
    - {name: registry, prompt: "Artifactory Registry URL", secret: false, default: "https://engci-maven.example.com/artifactory/api/npm/design-system-npm/"}
    - {name: username, prompt: "Artifactory Username", secret: false}
    - {name: password_b64, prompt: "Artifactory Password (base64)", secret: true}
    - {name: scopes, prompt: "npm scopes (comma-separated)", secret: false, default: "@your-design-system,@your-design-system-ui"}
  env_mapping:
    NPM_DESIGN_SYSTEM_REGISTRY: npm_design_system.registry

npm_design_system:
  name: "DesignSystem Artifactory (CX Platform)"
  description: "DesignSystem design system npm packages (@your-design-system)"
  category: devops
  auth_type: npm_basic
  fields:
    - {name: registry, prompt: "Artifactory Registry URL", secret: false, default: "https://artifactory.devhub-cloud.example.com/artifactory/api/npm/npm-cx-platform"}
    - {name: username, prompt: "Artifactory Username", secret: false}
    - {name: password_b64, prompt: "Artifactory Password (base64)", secret: true}
    - {name: scopes, prompt: "npm scopes (comma-separated)", secret: false, default: "@your-design-system"}
  env_mapping:
    NPM_DESIGN_SYSTEM_CX_REGISTRY: npm_design_system.registry
```

#### Task 2: Rename vault credential keys (~4 lines changed)
**File:** `cue/.cue/vault/shared/credentials.yaml`
**I/O:** Rename `artifactory:` → `npm_design_system:`, `artifactory_cx_platform:` → `npm_design_system:`

This aligns vault keys with the new service definitions so `get_resolver().get_credential("npm_design_system.registry")` works.

#### Task 3: Add anti-stub rule to engineering workflow (~15 lines)
**File:** `cue/.cursor/rules/cue-engineering.mdc`
**I/O:** Insert new section §4.6 after existing §4.5

```markdown
## 4.6 Private Registry Resolution (Mandatory -- All Code Agents)

When `npm install` fails with 401, 403, E404, or ETARGET for scoped packages:

1. **NEVER create stub packages** for dependencies from private registries. Stubs mask the real problem, break the UI, and create massive PR noise.
2. **Check vault:** Call `npm_auth_check` MCP tool to diagnose. The vault stores registry credentials under `npm_*` service keys.
3. **Generate .npmrc:** If vault has credentials but `.npmrc` is missing or incomplete, call `npm_registry_init` to write it.
4. **If vault has no credentials:** STOP and ask the user to provide them. Do not work around the problem.

Anti-pattern -- FORBIDDEN:
Creating `_stubs/`, `file:_stubs/*`, or any local package that mimics a private registry package is prohibited. If you encounter existing stubs, flag them for removal and configure the real registry instead.
```

#### Task 4: Extend npm_auth_check.py with npm_registry_init (~80 lines)
**File:** `cue/.cursor/mcp-server/core/npm_auth_check.py`
**I/O:** Given `project: str` → reads vault `npm_*` entries, reads `package.json`, writes `.npmrc`, returns `{ written, path, scopes_configured, scopes_unresolved }`

Add new function `npm_registry_init` registered as `@mcp.tool()`:

1. Use `get_resolver(project_dir=project)` to load merged vault
2. Iterate vault keys starting with `npm_` — each has `registry`, `username`, `password_b64`, `scopes`
3. Read `{project}/package.json`, collect all `@scope/` prefixes from `dependencies` + `devDependencies`
4. For each vault entry whose comma-split scopes intersect with project scopes, generate `.npmrc` lines:
   ```
   @scope:registry=<registry_url>
   //<registry_host_path>/:_password=<password_b64>
   //<registry_host_path>/:username=<username>
   //<registry_host_path>/:always-auth=true
   ```
5. Also add existing `.npmrc` content that is not scope-registry related (e.g., `legacy-peer-deps=true`)
6. Write to `{project}/.npmrc`
7. Return structured result

Also update `_check_npmrc_auth` to detect `_password=` in addition to `_authToken=` and `_auth=` (the DesignSystem `.npmrc` uses `_password` not `_authToken`).

#### Task 5: Update coding agents (~5 lines each)
**Files:** `cue/docs/_ai_system/agents/agent-coding.md`, `cue/docs/_ai_system/agents/agent-coding-angular.md`
**I/O:** Insert dependency resolution block in pre-implementation section

Add before the first implementation step in each agent:

```markdown
### Dependency Resolution (Before First npm install)

Before running `npm install`, check that private registry auth is configured:
1. Run `npm_auth_check` MCP tool against the project
2. If `.npmrc` is missing or has unresolved scopes, run `npm_registry_init`
3. NEVER create stub packages for private registry dependencies (see engineering-workflow §4.6)
```

#### Task 6: Register skill in skills.yaml (~10 lines)
**File:** `cue/.cue/registry/skills.yaml`
**I/O:** Append npm-registry skill entry

```yaml
- name: npm-registry
  description: Check and configure npm private registry authentication from the Cue vault.
  keywords: [npm, npmrc, registry, artifactory, design-system, content-platform, private packages, npm auth]
  operations:
    - name: npm_auth_check
      description: Check if npm authentication is configured for private registries
    - name: npm_registry_init
      description: Generate .npmrc from vault registry credentials for a project
  skill_path: cue/.cursor/mcp-server/core/npm_auth_check.py
  status: active
```

### Milestone 2: example-angular-app Remediation

#### Task 7: Generate proper .npmrc
Run `npm_registry_init` against `example-angular-app` project path. Expected output: `.npmrc` with `@your-design-system` scope pointing to CX Platform Artifactory with full auth.

#### Task 8: Restore real DesignSystem in package.json (~2 lines)
**File:** `example-angular-app/package.json`
Change:
```json
"@your-design-system/components": "file:_stubs/ds-components",
"@your-design-system/styles": "file:_stubs/ds-styles",
```
To:
```json
"@your-design-system/components": "3.1",
"@your-design-system/styles": "^1.1.0",
```

#### Task 9: Delete _stubs/ directory
Remove `example-angular-app/_stubs/` (6 files: 2 package.json, 1 stub.d.ts, 1 stub.js, 1 index.js, 1 main.css).

#### Task 10: Verify build
- `npm install` — real DesignSystem packages resolve from Artifactory
- `npx ng build` — build passes with 0 errors
- No `file:_stubs` references remain in lock file or node_modules

## 6. Estimated Line Counts

| # | Task | Files | Lines | Tests |
|---|------|-------|-------|-------|
| 1 | Service definitions | `services.yaml` | ~30 | Manual: `init-vault.py --list-services` |
| 2 | Vault key rename | `credentials.yaml` | ~4 | Manual: `npm_auth_check` resolves |
| 3 | Anti-stub rule | `cue-engineering.mdc` | ~15 | Review: rule present |
| 4 | MCP tool extension | `npm_auth_check.py` | ~80 | Manual: call `npm_registry_init` |
| 5 | Agent updates | 2 agent files | ~10 | Review: section present |
| 6 | Skill registration | `skills.yaml` | ~10 | Supervisor: keyword scan |
| 7-10 | example-angular-app remediation | 3 files + deletes | ~5 + deletions | `npm install` + `ng build` |
| **Total** | | **9 files** | **~155** | **Manual + build** |

## 7. Cross-Phase Issue Register

| ID | Severity | Description | Status |
|----|----------|-------------|--------|
| ISS-1 | INFO | The `npm_auth_check.py` currently checks for `npm.auth_token` in vault — this dotted path won't match the new `npm_design_system.*` / `npm_design_system.*` structure. The tool needs updating to scan for `npm_*` prefixed keys. | OPEN |
| ISS-2 | INFO | example-angular-app `.npmrc` is currently tracked in git and has `always-auth=true` but no `_password`. The generated `.npmrc` will contain `_password` — ensure `.npmrc` is in `.gitignore` or that the team accepts committed auth. | OPEN |
| ISS-3 | WARN | Other coding agents (Go, Python, Cue) should also get the §4.6 reference for completeness, but npm is only relevant to React/Angular. Scope to those two agents for now. | NOTED |

## 8. Cue Decision Trace

| File | Type | Purpose |
|------|------|---------|
| `.cursorrules` | Supervisor | Routing & language detection |
| `cue-supervisor.mdc` | Rule | Thin router protocol |
| `cue-engineering.mdc` | Rule | Scope analysis, decomposition, build gates |
| `agent-spec-cue.md` | Agent | Cue Spec Agent protocol |
| `rule_registry.md` | Registry | Agent capability lookup |
| `skills.yaml` | Registry | Existing toolkits |
| `tool-skill-promotion.md` | Standard | Toolkit lifecycle rules |
| `engineering-workflow.md` | Standard | Mandatory reasoning gate, build verification |
| `vault-standard.md` | Standard | Credential intake protocol |
| `services.yaml` | Registry | Service definitions |
| `npm_auth_check.py` | MCP Tool | Existing npm auth check implementation |
| `cue_npm_registry_fix_20e85ecb.plan.md` | Cursor Plan | Architectural input from Plan mode |

**Agent:** `agent-spec-cue.md`
**Language Context:** CUE
