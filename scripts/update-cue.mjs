#!/usr/bin/env node

/**
 * Cue Update Script (v3.0 — Hub-Centric, plain JS)
 *
 * Syncs all registered spoke projects from the hub. Run from the hub
 * directory (where .cue/workspace-manifest.json lives).
 *
 * Usage (from hub root):
 *   node scripts/update-cue.mjs              # Update all spokes
 *   node scripts/update-cue.mjs example-frontend   # Update one spoke
 *
 * Never touches: project-profile.md, plans, vault credentials, jira, knowledge
 */

import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { generateProjectProfileMdc } from './lib/profile-mdc.mjs';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const CUE_ROOT = path.resolve(__dirname, '..');

// ─── Helpers ─────────────────────────────────────────────────────────────

function ensureDir(dir) {
  if (!fs.existsSync(dir)) fs.mkdirSync(dir, { recursive: true });
}

function compareVersions(a, b) {
  const pa = a.split('.').map(Number);
  const pb = b.split('.').map(Number);
  const len = Math.max(pa.length, pb.length);
  for (let i = 0; i < len; i++) {
    if ((pa[i] ?? 0) > (pb[i] ?? 0)) return 1;
    if ((pa[i] ?? 0) < (pb[i] ?? 0)) return -1;
  }
  return 0;
}

// ─── Cursor MCP ──────────────────────────────────────────────────────────

const CUE_REQUIRED_MCP_SERVERS = {
  'sequential-thinking': {
    command: 'npx',
    args: ['-y', '@modelcontextprotocol/server-sequential-thinking'],
    alwaysAllow: ['sequentialthinking'],
  },
};

function ensureCursorMcpConfig() {
  const homeDir = process.env.HOME || process.env.USERPROFILE || '';
  if (!homeDir) return;

  const mcpJsonPath = path.join(homeDir, '.cursor', 'mcp.json');
  let existing = {};

  if (fs.existsSync(mcpJsonPath)) {
    try { existing = JSON.parse(fs.readFileSync(mcpJsonPath, 'utf-8')); } catch { existing = {}; }
  } else {
    ensureDir(path.join(homeDir, '.cursor'));
  }

  if (!existing.mcpServers) existing.mcpServers = {};

  let changed = 0;
  for (const [name, config] of Object.entries(CUE_REQUIRED_MCP_SERVERS)) {
    if (!existing.mcpServers[name]) {
      existing.mcpServers[name] = config;
      changed++;
    } else if (config.alwaysAllow && !existing.mcpServers[name].alwaysAllow) {
      existing.mcpServers[name].alwaysAllow = config.alwaysAllow;
      changed++;
    }
  }

  if (changed > 0) {
    fs.writeFileSync(mcpJsonPath, JSON.stringify(existing, null, 2) + '\n');
    console.log(`  ✅ Cursor MCP config updated (${changed} server(s))`);
  }
}

// ─── Spoke sync ──────────────────────────────────────────────────────────

function syncSpoke(projectName, entry, hubVersion) {
  const spokePath = path.resolve(CUE_ROOT, entry.path);

  if (!fs.existsSync(spokePath)) {
    return { ok: false, message: `Path not found: ${spokePath}` };
  }

  const versionPath = path.join(spokePath, '.cue', 'version.json');
  if (!fs.existsSync(versionPath)) {
    return { ok: false, message: '.cue/version.json missing — run install first' };
  }

  let spokeVersion;
  try { spokeVersion = JSON.parse(fs.readFileSync(versionPath, 'utf-8')); } catch {
    return { ok: false, message: 'Invalid .cue/version.json' };
  }

  const localVer = spokeVersion.version ?? '0';
  const needsUpdate = ['unknown', '0', ''].includes(localVer) || compareVersions(localVer, hubVersion) < 0;

  // 1. Regenerate project-profile.mdc
  const profileMdPath = path.join(spokePath, 'docs/_ai_system/standards/project-profile.md');
  const hubRelPath = path.relative(spokePath, CUE_ROOT);
  const mdcPath = path.join(spokePath, '.cursor', 'rules', 'project-profile.mdc');

  ensureDir(path.dirname(mdcPath));
  fs.writeFileSync(mdcPath, generateProjectProfileMdc(projectName, profileMdPath, hubRelPath));

  // 2. Sync services.yaml
  const registrySrc = path.join(CUE_ROOT, 'registry', 'services.yaml');
  const registryDest = path.join(spokePath, '.cue', 'vault', 'services.yaml');
  if (fs.existsSync(registrySrc)) {
    ensureDir(path.dirname(registryDest));
    fs.copyFileSync(registrySrc, registryDest);
  }

  // 3. Update version.json
  const newVersion = {
    ...spokeVersion,
    version: hubVersion,
    updated: new Date().toISOString().split('T')[0],
    source: spokeVersion.source ?? hubRelPath,
    hub: spokeVersion.hub ?? hubRelPath,
    installed: spokeVersion.installed ?? spokeVersion.updated,
  };
  fs.writeFileSync(versionPath, JSON.stringify(newVersion, null, 2) + '\n');

  const verb = needsUpdate ? `updated v${localVer} → v${hubVersion}` : `refreshed (already v${hubVersion})`;
  return { ok: true, message: verb };
}

// ─── Main ────────────────────────────────────────────────────────────────

function main() {
  const manifestPath = path.join(CUE_ROOT, '.cue', 'workspace-manifest.json');

  if (!fs.existsSync(manifestPath)) {
    console.error('❌ .cue/workspace-manifest.json not found.');
    console.error('Run from the Cue hub directory, or use install-cue.ts to register projects first.');
    process.exit(1);
  }

  let manifest;
  try { manifest = JSON.parse(fs.readFileSync(manifestPath, 'utf-8')); } catch {
    console.error('❌ Invalid workspace-manifest.json');
    process.exit(1);
  }

  const hubVersionPath = path.join(CUE_ROOT, '.cue', 'version.json');
  let hubVersion = '3.0';
  if (fs.existsSync(hubVersionPath)) {
    try { hubVersion = JSON.parse(fs.readFileSync(hubVersionPath, 'utf-8')).version ?? '3.0'; } catch { /* default */ }
  }

  const filterProject = process.argv[2];
  if (filterProject && !manifest.projects[filterProject]) {
    console.error(`❌ Project "${filterProject}" not found in workspace manifest.`);
    console.error(`Available: ${Object.keys(manifest.projects).join(', ')}`);
    process.exit(1);
  }

  const targets = filterProject
    ? [[filterProject, manifest.projects[filterProject]]]
    : Object.entries(manifest.projects);

  console.log(`\n🔄 Cue Hub Update — syncing ${targets.length} project(s) to v${hubVersion}\n`);

  console.log('Syncing Cursor MCP servers...');
  ensureCursorMcpConfig();

  const results = [];
  for (const [name, entry] of targets) {
    process.stdout.write(`  ${name}: `);
    const result = syncSpoke(name, entry, hubVersion);
    console.log(result.ok ? `✅ ${result.message}` : `❌ ${result.message}`);
    results.push({ name, ...result });
  }

  manifest.hub.updated = new Date().toISOString().split('T')[0];
  manifest.hub.cueVersion = hubVersion;
  fs.writeFileSync(manifestPath, JSON.stringify(manifest, null, 2) + '\n');

  const ok = results.filter((r) => r.ok).length;
  const fail = results.filter((r) => !r.ok).length;

  console.log(`\n${'═'.repeat(50)}`);
  console.log(`✅ ${ok} project(s) synced to Cue v${hubVersion}`);
  if (fail > 0) {
    console.log(`❌ ${fail} project(s) failed:`);
    results.filter((r) => !r.ok).forEach((r) => console.log(`   - ${r.name}: ${r.message}`));
  }
  console.log(`${'═'.repeat(50)}\n`);

  if (fail > 0) process.exit(1);
}

main();
