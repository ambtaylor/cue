#!/usr/bin/env npx tsx

/**
 * Cue Installation Script (v3.1 — Hub control plane + minimal spoke)
 *
 * Creates a **minimal** spoke in the target app repo. Agents, standards,
 * shared `.cursor/rules/*.mdc` (except `project-profile.mdc`), and
 * **project plans / knowledge / project rules** live on the **hub** under
 * `docs/projects/{project}/`.
 *
 * The spoke receives:
 *
 *   .cue/version.json                    — pointer to hub + version
 *   .cursor/rules/project-profile.mdc    — project config (Cursor rule)
 *   docs/_ai_system/standards/project-profile.md — full project config (spoke-local)
 *   .jira/pending|processed/             — optional Jira payloads (local)
 *   .cue/vault/                          — project-specific credentials
 *
 * NEVER-DELETE GUARD: project-profile.md, vault, jira (when present),
 * and user-editable paths are preserved.
 *
 * Usage:
 *   npx tsx scripts/install-cue.ts /path/to/target [--language react|python|go] [--include-core] [--project-key <hub-key>] [--scan-deps]
 *
 * Use `--project-key` when the repo folder name differs from the hub `docs/projects/{key}/` tree
 * (e.g. `.../example-ml-app-frontend` with hub state under `docs/projects/example-ml-app/`).
 */

import * as fs from 'fs';
import * as path from 'path';
import { spawnSync } from 'child_process';
import { fileURLToPath } from 'url';
import { generateProjectProfileMdc } from './lib/profile-mdc.ts';
import { ensureCursorMcpConfig } from './lib/ensure-cursor-mcp.ts';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const CUE_ROOT = path.resolve(__dirname, '..');

// ───────────────────────────────────────────────────────────────────────────
// Spoke directory structure
// ───────────────────────────────────────────────────────────────────────────

/** Minimal spoke allowlist — no per-spoke `docs/plans/`, no hub agent mirrors. */
const SPOKE_DIRS = [
  '.cue/vault',
  '.cue/traces',
  '.cursor/rules',
  'docs/_ai_system/standards',
  '.jira/pending',
  '.jira/processed',
];

const GITKEEP_DIRS = ['.jira/pending', '.jira/processed'];

// Core framework directories (React only, --include-core)
const CORE_DIRS = [
  'src/_cue_core/components',
  'src/_cue_core/hooks',
  'src/_cue_core/registry',
  'src/_cue_core/layout',
];

const CORE_FILES = [
  'src/_cue_core/index.ts',
  'src/_cue_core/layout/CueLayout.tsx',
  'src/_cue_core/layout/CueSection.tsx',
  'src/_cue_core/hooks/useCueState.ts',
  'src/_cue_core/hooks/useLayoutState.ts',
  'src/_cue_core/hooks/usePreferences.ts',
  'src/_cue_core/registry/CueRegistry.ts',
  'src/_cue_core/registry/moduleRegistry.ts',
  'src/_cue_core/components/CueModule.tsx',
  'src/_cue_core/components/CueDynamicLayout.tsx',
];

// ───────────────────────────────────────────────────────────────────────────
// Helpers
// ───────────────────────────────────────────────────────────────────────────

function ensureDir(dir: string): void {
  if (!fs.existsSync(dir)) {
    fs.mkdirSync(dir, { recursive: true });
    console.log(`  📁 ${path.relative(process.cwd(), dir)}`);
  }
}

function writeIfMissing(filePath: string, content: string): boolean {
  if (fs.existsSync(filePath)) {
    console.log(`  ⏭ Preserved ${path.relative(process.cwd(), filePath)}`);
    return false;
  }
  ensureDir(path.dirname(filePath));
  fs.writeFileSync(filePath, content);
  console.log(`  ✓ ${path.relative(process.cwd(), filePath)}`);
  return true;
}

function copyFromHub(src: string, dest: string): void {
  const srcFull = path.join(CUE_ROOT, src);
  if (!fs.existsSync(srcFull)) {
    console.log(`  ⚠ Skipped ${src} (not in hub)`);
    return;
  }
  ensureDir(path.dirname(dest));
  fs.copyFileSync(srcFull, dest);
  console.log(`  ✓ ${path.relative(process.cwd(), dest)}`);
}

// ───────────────────────────────────────────────────────────────────────────
// project-profile.md template (only created if missing)
// ───────────────────────────────────────────────────────────────────────────

function generateProjectProfileMd(projectName: string, language: string): string {
  const isReact = language === 'react';
  const isPython = language === 'python';

  const techStack = isReact
    ? `* **Language:** TypeScript 5.0
* **Framework:** React 18 (Vite)
* **Styling:** [TODO: Your styling solution]
* **State:** React Context + LocalStorage
* **Animation:** Framer Motion
* **Testing:** Playwright (E2E)`
    : isPython
      ? `* **Language:** Python 3.11+
* **Framework:** FastAPI
* **Styling:** N/A
* **State:** N/A
* **Testing:** pytest`
      : `* **Language:** Go 1.22+
* **Framework:** [TODO: net/http, Gin, Echo, etc.]
* **Styling:** N/A
* **State:** N/A
* **Testing:** go test`;

  return `# PROJECT TECHNICAL PROFILE: ${projectName}

> **SYSTEM ROLE:** Defines the constraints for all Agents.
> **Last Updated:** ${new Date().toISOString().split('T')[0]}

## 1. THE TECH STACK

${techStack}

## 2. CUE OPERATION MODE

* **Orchestrated flow:** \`/orchestrate\` (\`/o\`) auto-chains phases and milestones by default. The **\`--pause\` flag** on \`/o\` is the only supported way to stop between phases or milestones for user inspection (hub \`agent-orchestrator.md\` §4).

## 3. ARCHITECTURE RULES

* **Pattern:** FEATURE-BASED folders
${isReact ? '* **UI Framework:** Must use `src/_cue_core/` (CueModule, CueDynamicLayout).\n* **Design:** Story-First. All components must have `.stories.tsx`.\n* **Modules:** Every section is a self-contained "Portal" module.' : ''}

## 4. CODE CONSTRAINTS

### File Size Limits
| Type | Max Lines |
|------|-----------|
${isReact ? '| Component | 150 |\n| Hook | 100 |\n| Utility | 75 |\n| Types | 50 |' : '| Module | 200 |\n| Handler/Router | 150 |\n| Utility | 100 |\n| Types | 60 |'}

## 5. PROJECT-SPECIFIC RULES

<!-- Add your project-specific rules here -->

* Rule 1: [Description]
* Rule 2: [Description]
`;
}

// ───────────────────────────────────────────────────────────────────────────
// Workspace manifest registration
// ───────────────────────────────────────────────────────────────────────────

function registerInManifest(targetPath: string, language: string, projectName: string): void {
  const manifestPath = path.join(CUE_ROOT, '.cue', 'workspace-manifest.json');
  let manifest: Record<string, unknown> = {};

  if (fs.existsSync(manifestPath)) {
    try {
      manifest = JSON.parse(fs.readFileSync(manifestPath, 'utf-8'));
    } catch {
      console.log('  ⚠ Could not parse workspace-manifest.json — will create fresh');
    }
  }

  if (!manifest.projects || typeof manifest.projects !== 'object') {
    manifest = {
      $schema: 'cue-workspace-manifest',
      manifestVersion: '1.0',
      hub: { name: 'cue', cueVersion: '3.0', updated: new Date().toISOString().split('T')[0] },
      projects: {},
      vaultResolution: {
        order: ['project .cue/vault/', 'hub .cue/vault/{project}/', 'hub .cue/vault/shared/'],
        description: 'Credentials are resolved in this priority order. First match wins.',
      },
    };
  }

  const relPath = path.relative(CUE_ROOT, targetPath);
  const projects = manifest.projects as Record<string, Record<string, string>>;

  if (projects[projectName]) {
    console.log(`  ⏭ ${projectName} already registered in workspace-manifest.json`);
    return;
  }

  projects[projectName] = {
    path: relPath.startsWith('.') ? relPath : `../${projectName}`,
    language,
    description: `[TODO: describe ${projectName}]`,
    installed: new Date().toISOString().split('T')[0],
  };

  (manifest as Record<string, unknown>).hub = {
    ...(manifest.hub as Record<string, unknown> || {}),
    updated: new Date().toISOString().split('T')[0],
  };

  fs.writeFileSync(manifestPath, JSON.stringify(manifest, null, 2) + '\n');
  console.log(`  ✓ Registered ${projectName} in workspace-manifest.json`);
}

// ───────────────────────────────────────────────────────────────────────────
// Hub vault per-project directory scaffolding
// ───────────────────────────────────────────────────────────────────────────

function scaffoldHubVaultDir(projectName: string): void {
  const hubVaultDir = path.join(CUE_ROOT, '.cue', 'vault', projectName);
  ensureDir(hubVaultDir);
  const gk = path.join(hubVaultDir, '.gitkeep');
  if (!fs.existsSync(gk)) fs.writeFileSync(gk, '');
  console.log(`  ✓ Hub vault directory: .cue/vault/${projectName}/`);
}

/** Ensure hub control-plane dirs exist for this project (plans, knowledge, rules). */
function scaffoldHubProjectStateDirs(projectName: string): void {
  const sub = ['plans/active', 'plans/archive', 'knowledge', 'rules'] as const;
  for (const s of sub) {
    const dir = path.join(CUE_ROOT, 'docs', 'projects', projectName, s);
    ensureDir(dir);
    const gk = path.join(dir, '.gitkeep');
    if (!fs.existsSync(gk)) fs.writeFileSync(gk, '');
  }
  console.log(`  ✓ Hub project state: docs/projects/${projectName}/ (plans, knowledge, rules)`);
}

/**
 * Optional: scaffold boundary config, run initial depmap_scan, write hub knowledge map.
 * See docs/_ai_system/standards/dependency-architecture.md and agent-ops-install.md.
 */
function runDependencyScanDeps(targetPath: string, language: string, projectName: string): void {
  if (language === 'go') {
    console.log('\n📦 --scan-deps: skipped for language go');
    return;
  }

  const toolsDir = path.join(CUE_ROOT, '.cursor/skills/depmap-toolkit/tools');
  const boundariesScript = path.join(toolsDir, 'depmap_boundaries');
  const scanScript = path.join(toolsDir, 'depmap_scan');

  if (!fs.existsSync(scanScript)) {
    console.log('\n  ⚠ depmap-toolkit scripts not found under hub — skipping --scan-deps');
    return;
  }

  console.log('\n📦 Dependency boundary onboarding (--scan-deps)...');
  console.log(`   Toolkit: ${path.relative(CUE_ROOT, toolsDir)}`);

  if (language === 'react') {
    const dcPath = path.join(targetPath, '.dependency-cruiser.cjs');
    if (!fs.existsSync(dcPath)) {
      const bw = spawnSync('bash', [boundariesScript, targetPath, '--write'], { stdio: 'inherit', encoding: 'utf-8' });
      if (bw.status !== 0) {
        console.log('  ⚠ depmap_boundaries --write did not complete (see messages above)');
      }
    } else {
      console.log('  ⏭ .dependency-cruiser.cjs already exists — not overwriting');
    }
  } else if (language === 'python') {
    console.log('  ℹ Python: merge import-linter contracts from depmap_boundaries into pyproject.toml (snippet on stdout)');
    spawnSync('bash', [boundariesScript, targetPath], { stdio: 'inherit', encoding: 'utf-8' });
  }

  const hubMapRel = path.join('docs', 'projects', projectName, 'knowledge', 'dependency-map.json');
  const hubMapPath = path.join(CUE_ROOT, hubMapRel);
  ensureDir(path.dirname(hubMapPath));

  const env = { ...process.env, DEPMAP_OUT: hubMapPath };
  const scan = spawnSync('bash', [scanScript, targetPath], { stdio: 'inherit', encoding: 'utf-8', env });
  if (scan.status === 0) {
    console.log(`  ✓ Initial dependency map (hub): ${hubMapRel}`);
    console.log('    Refresh with depmap_scan after import changes; path is Channel A per dependency-architecture.md');
  } else {
    console.log('  ⚠ depmap_scan failed — install dependency-cruiser in the spoke (npm) or fix Python src roots; see .cursor/skills/depmap-toolkit/SKILL.md');
  }
}

// ───────────────────────────────────────────────────────────────────────────
// Global vault bootstrap (preserved from original)
// ───────────────────────────────────────────────────────────────────────────

function bootstrapGlobalVault(): void {
  const homeDir = process.env.HOME || process.env.USERPROFILE || '';
  if (!homeDir) {
    console.log('  ⚠ Could not determine home directory — skipping vault bootstrap');
    return;
  }

  const cueGlobal = path.join(homeDir, '.cue');
  if (fs.existsSync(path.join(cueGlobal, 'vault', 'credentials.yaml'))) {
    console.log('  ✓ Global vault exists at ~/.cue/');
    return;
  }

  console.log('Bootstrapping global vault at ~/.cue/ ...');
  for (const dir of ['vault', 'registry']) {
    ensureDir(path.join(cueGlobal, dir));
  }

  const credsPath = path.join(cueGlobal, 'vault', 'credentials.yaml');
  if (!fs.existsSync(credsPath)) {
    fs.writeFileSync(credsPath, `# ~/.cue/vault/credentials.yaml
# All secrets — NEVER commit. File permissions: 600 (owner-only read/write).
# Populate interactively with: python scripts/init-vault.py

crm:
  api_token: ""
  proxy_url: ""

duo:
  client_id: ""
  client_secret: ""
  token_url: ""

cx_playground:
  api_key: ""
  endpoint: ""

prompt-store:
  api_key: ""
  endpoint: ""
  project: ""

aid:
  api_base: ""
  ingest_base: ""
  neo4j_uri: ""
  username: "neo4j"
  password: ""
  database: ""

jira:
  url: ""
  email: ""
  api_token: ""
  project_key: ""

mongodb:
  uri: ""
  database: ""

webex_bot:
  bot_token: ""
  bot_email: ""
  webhook_secret: ""
  aid_database: ""
`);
    fs.chmodSync(credsPath, 0o600);
    console.log(`  ✓ Created credentials.yaml (permissions: 600)`);
  }

  const configPath = path.join(cueGlobal, 'config.yaml');
  if (!fs.existsSync(configPath)) {
    fs.writeFileSync(configPath, `# ~/.cue/config.yaml
# Global Cue preferences.

cue_source: "${CUE_ROOT}"
default_language: python
default_llm_provider: cx_playground
vault_version: 1
`);
    console.log('  ✓ Created config.yaml');
  }

  console.log('  ✅ Global vault bootstrap complete.\n');
}

// ───────────────────────────────────────────────────────────────────────────
// Cursor MCP auto-configuration → scripts/lib/ensure-cursor-mcp.ts
// ───────────────────────────────────────────────────────────────────────────

// ───────────────────────────────────────────────────────────────────────────
// Project vault setup
// ───────────────────────────────────────────────────────────────────────────

function setupProjectVault(targetPath: string): void {
  const vaultDir = path.join(targetPath, '.cue', 'vault');
  ensureDir(vaultDir);

  const registrySrc = path.join(CUE_ROOT, 'registry', 'services.yaml');
  const registryDest = path.join(vaultDir, 'services.yaml');

  if (!fs.existsSync(registrySrc)) {
    console.log('  ⚠ registry/services.yaml not found in hub');
  } else if (fs.existsSync(registryDest)) {
    console.log(`  ⏭ Preserved .cue/vault/services.yaml`);
  } else {
    fs.copyFileSync(registrySrc, registryDest);
    console.log('  ✓ Copied services.yaml to .cue/vault/');
  }
}

// ───────────────────────────────────────────────────────────────────────────
// .gitignore update
// ───────────────────────────────────────────────────────────────────────────

function updateGitignore(targetPath: string): void {
  const gitignorePath = path.join(targetPath, '.gitignore');
  const marker = '# Cue system state';
  const cueBlock = `
${marker}
.cue/traces/
.cue/vault/credentials.yaml
`;

  if (fs.existsSync(gitignorePath)) {
    const content = fs.readFileSync(gitignorePath, 'utf-8');
    if (!content.includes(marker)) {
      fs.appendFileSync(gitignorePath, cueBlock);
      console.log('  ✓ Updated .gitignore');
    }
  } else {
    fs.writeFileSync(gitignorePath, cueBlock.trim() + '\n');
    console.log('  ✓ Created .gitignore');
  }
}

// ───────────────────────────────────────────────────────────────────────────
// Main install flow
// ───────────────────────────────────────────────────────────────────────────

function install(targetPath: string, language: string, includeCore: boolean, cueProjectKey?: string, scanDeps?: boolean): void {
  const folderName = path.basename(targetPath);
  const projectName = cueProjectKey?.trim() || folderName;
  if (cueProjectKey && !/^[-a-z0-9_]+$/i.test(projectName)) {
    console.error(`❌ Invalid --project-key "${projectName}" (use letters, numbers, hyphen, underscore only).`);
    process.exit(1);
  }
  const hubRelPath = path.relative(targetPath, CUE_ROOT);

  console.log(`\n🚀 Installing Cue v3.1 (control plane + minimal spoke) into: ${folderName}${cueProjectKey ? ` (hub key: ${projectName})` : ''}\n`);
  console.log(`   Language: ${language}`);
  console.log(`   Hub: ${CUE_ROOT}`);
  console.log(`   Core framework: ${includeCore ? 'yes' : 'no'}\n`);

  // 1. Global vault + MCP
  bootstrapGlobalVault();
  console.log('Configuring Cursor MCP servers...');
  ensureCursorMcpConfig({ logWhenUnchanged: true });

  // 2. Create spoke directories
  console.log('\nCreating spoke directories...');
  for (const dir of SPOKE_DIRS) {
    ensureDir(path.join(targetPath, dir));
  }
  for (const dir of GITKEEP_DIRS) {
    const gk = path.join(targetPath, dir, '.gitkeep');
    if (!fs.existsSync(gk)) fs.writeFileSync(gk, '');
  }

  // 3. Create .cue/version.json
  const versionPath = path.join(targetPath, '.cue', 'version.json');
  if (fs.existsSync(versionPath)) {
    console.log('  ⏭ Preserved .cue/version.json');
  } else {
    const hubVersion = (() => {
      try {
        return JSON.parse(fs.readFileSync(path.join(CUE_ROOT, '.cue', 'version.json'), 'utf-8')).version ?? '3.0';
      } catch { return '3.0'; }
    })();

    fs.writeFileSync(versionPath, JSON.stringify({
      version: hubVersion,
      installed: new Date().toISOString().split('T')[0],
      updated: new Date().toISOString().split('T')[0],
      source: hubRelPath,
      hub: hubRelPath,
    }, null, 2) + '\n');
    console.log('  ✓ Created .cue/version.json');
  }

  // 4. Create project-profile.md (never overwritten)
  const profileMdPath = path.join(targetPath, 'docs/_ai_system/standards/project-profile.md');
  writeIfMissing(profileMdPath, generateProjectProfileMd(projectName, language));

  // 5. Generate .cursor/rules/project-profile.mdc (always regenerated — hub-managed)
  const mdcPath = path.join(targetPath, '.cursor', 'rules', 'project-profile.mdc');
  const mdcContent = generateProjectProfileMdc(projectName, profileMdPath, hubRelPath);
  ensureDir(path.dirname(mdcPath));
  fs.writeFileSync(mdcPath, mdcContent);
  console.log('  ✓ Generated .cursor/rules/project-profile.mdc');

  // 6. Project vault
  console.log('\nSetting up project vault...');
  setupProjectVault(targetPath);

  // 7. .gitignore
  updateGitignore(targetPath);

  // 8. Register in workspace manifest
  console.log('\nRegistering in workspace manifest...');
  registerInManifest(targetPath, language, projectName);

  // 8b. Scaffold hub-side per-project vault + docs/projects/{name}/ trees
  console.log('\nScaffolding hub project directories...');
  scaffoldHubVaultDir(projectName);
  scaffoldHubProjectStateDirs(projectName);

  // 8c. Optional: dependency boundary scaffold + initial map on hub
  if (scanDeps) {
    runDependencyScanDeps(targetPath, language, projectName);
  }

  // 9. Optional: copy core framework (React only)
  if (includeCore) {
    console.log('\nCopying core framework...');
    for (const dir of CORE_DIRS) {
      ensureDir(path.join(targetPath, dir));
    }
    for (const file of CORE_FILES) {
      copyFromHub(file, path.join(targetPath, file));
    }
  }

  // Done
  console.log('\n✅ Cue v3.1 minimal spoke installation complete!\n');
  console.log('What was created (minimal spoke):');
  console.log('  - .cue/version.json                    → hub pointer');
  console.log('  - .cursor/rules/project-profile.mdc   → project config (Cursor rule)');
  console.log('  - docs/_ai_system/standards/project-profile.md → full config');
  console.log('  - .jira/                               → optional Jira payloads');
  console.log('  - .cue/vault/                          → project-specific credentials\n');
  console.log('What was created on the HUB for this project:');
  console.log(`  - docs/projects/${projectName}/plans/active/`);
  console.log(`  - docs/projects/${projectName}/plans/archive/`);
  console.log(`  - docs/projects/${projectName}/knowledge/`);
  console.log(`  - docs/projects/${projectName}/rules/\n`);
  if (scanDeps) {
    console.log(`  - docs/projects/${projectName}/knowledge/dependency-map.json  → initial scan when --scan-deps used`);
  }
  console.log('What lives in the hub (shared, NOT copied to spokes):');
  console.log('  - Agents (docs/_ai_system/agents/)');
  console.log('  - Standards (docs/_ai_system/standards/)');
  console.log('  - Shared .cursor/rules/*.mdc');
  console.log('  - .cursorrules');
  console.log('  - docs/projects/{project}/  — plans, knowledge, rules\n');
  console.log('Next steps:');
  console.log('  1. Customize docs/_ai_system/standards/project-profile.md');
  console.log('  2. Add this app + the cue hub to the same Cursor workspace');
  console.log('  3. Use ⟨CueActivePlans⟩ on the hub (see control-plane-paths.md)');
  console.log('  4. Run /spec [feature] to start building\n');
}

// ───────────────────────────────────────────────────────────────────────────
// CLI
// ───────────────────────────────────────────────────────────────────────────

const args = process.argv.slice(2);
if (args.length === 0) {
  console.log('Cue Installation Script v3.1 (control plane + minimal spoke)\n');
  console.log('Usage: npx tsx scripts/install-cue.ts <target-path> [options]\n');
  console.log('Options:');
  console.log('  --language <react|python|go>   Primary language (default: react)');
  console.log('  --include-core                 Copy src/_cue_core/ (React only)');
  console.log('  --project-key <name>           Hub docs/projects/{name}/ + manifest key (default: folder name)');
  console.log('  --scan-deps                    Scaffold boundary config + run depmap_scan → hub knowledge map\n');
  console.log('Examples:');
  console.log('  npx tsx scripts/install-cue.ts ../my-app');
  console.log('  npx tsx scripts/install-cue.ts ../my-api --language python');
  console.log('  npx tsx scripts/install-cue.ts ../my-app --language react --include-core');
  console.log('  npx tsx scripts/install-cue.ts ../example-ml-app/example-ml-app-frontend --project-key example-ml-app');
  console.log('  npx tsx scripts/install-cue.ts ../my-app --scan-deps');
  process.exit(1);
}

let targetPath = '';
let language = 'react';
let includeCore = false;
let scanDeps = false;
let cueProjectKey: string | undefined;
for (let i = 0; i < args.length; i++) {
  const a = args[i];
  if (a === '--language') {
    language = args[++i] ?? language;
    continue;
  }
  if (a === '--project-key') {
    cueProjectKey = args[++i];
    continue;
  }
  if (a === '--include-core') {
    includeCore = true;
    continue;
  }
  if (a === '--scan-deps') {
    scanDeps = true;
    continue;
  }
  if (a.startsWith('-')) {
    console.error(`❌ Unknown option: ${a}`);
    process.exit(1);
  }
  if (!targetPath) targetPath = path.resolve(a);
  else {
    console.error('❌ Multiple target paths provided.');
    process.exit(1);
  }
}

if (!targetPath) {
  console.error('❌ Target path is required.');
  process.exit(1);
}

if (!['react', 'python', 'go'].includes(language)) {
  console.error(`❌ Unknown language: ${language}. Use react, python, or go.`);
  process.exit(1);
}

if (!fs.existsSync(targetPath)) {
  console.error(`❌ Target path does not exist: ${targetPath}`);
  process.exit(1);
}

install(targetPath, language, includeCore, cueProjectKey, scanDeps);
