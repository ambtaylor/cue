#!/usr/bin/env npx tsx

/**
 * Cue Update Script (v3.1 — Hub control plane)
 *
 * Syncs all registered spoke projects from the hub. Run from the hub
 * directory (where .cue/workspace-manifest.json lives).
 *
 * For each spoke:
 *   1. Regenerates .cursor/rules/project-profile.mdc from project-profile.md
 *   2. Updates .cue/version.json to match hub version
 *   3. Syncs .cue/vault/services.yaml from master registry
 *
 * **Plans and project knowledge** live under `docs/projects/{project}/` on the
 * hub — this script does not sync or rewrite those trees.
 *
 * Also ensures Cursor MCP servers are configured.
 *
 * Usage (from hub root):
 *   npx tsx scripts/update-cue.ts              # Update all spokes
 *   npx tsx scripts/update-cue.ts example-frontend   # Update one spoke
 *
 * Never touches: project-profile.md, hub docs/projects/, vault credentials, .jira/
 */

import * as fs from 'fs';
import * as path from 'path';
import { fileURLToPath } from 'url';
import { generateProjectProfileMdc } from './lib/profile-mdc.ts';
import { ensureCursorMcpConfig } from './lib/ensure-cursor-mcp.ts';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const CUE_ROOT = path.resolve(__dirname, '..');

// ───────────────────────────────────────────────────────────────────────────
// Types
// ───────────────────────────────────────────────────────────────────────────

interface ProjectEntry {
  path: string;
  language: string;
  description?: string;
  installed?: string;
}

interface WorkspaceManifest {
  hub: { name: string; cueVersion: string; updated: string };
  projects: Record<string, ProjectEntry>;
  vaultResolution?: unknown;
}

interface SpokeVersion {
  version?: string;
  installed?: string;
  updated?: string;
  source?: string;
  hub?: string;
  features?: string[];
  [key: string]: unknown;
}

// ───────────────────────────────────────────────────────────────────────────
// Helpers
// ───────────────────────────────────────────────────────────────────────────

function ensureDir(dir: string): void {
  if (!fs.existsSync(dir)) {
    fs.mkdirSync(dir, { recursive: true });
  }
}

function compareVersions(a: string, b: string): number {
  const pa = a.split('.').map(Number);
  const pb = b.split('.').map(Number);
  const len = Math.max(pa.length, pb.length);
  for (let i = 0; i < len; i++) {
    if ((pa[i] ?? 0) > (pb[i] ?? 0)) return 1;
    if ((pa[i] ?? 0) < (pb[i] ?? 0)) return -1;
  }
  return 0;
}

// ───────────────────────────────────────────────────────────────────────────
// Cursor MCP auto-configuration → scripts/lib/ensure-cursor-mcp.ts
// ───────────────────────────────────────────────────────────────────────────

// ───────────────────────────────────────────────────────────────────────────
// Spoke sync
// ───────────────────────────────────────────────────────────────────────────

function syncSpoke(
  projectName: string,
  entry: ProjectEntry,
  hubVersion: string,
): { ok: boolean; message: string } {
  const spokePath = path.resolve(CUE_ROOT, entry.path);

  if (!fs.existsSync(spokePath)) {
    return { ok: false, message: `Path not found: ${spokePath}` };
  }

  const versionPath = path.join(spokePath, '.cue', 'version.json');
  if (!fs.existsSync(versionPath)) {
    return { ok: false, message: '.cue/version.json missing — run install first' };
  }

  let spokeVersion: SpokeVersion;
  try {
    spokeVersion = JSON.parse(fs.readFileSync(versionPath, 'utf-8'));
  } catch {
    return { ok: false, message: 'Invalid .cue/version.json' };
  }

  const localVer = spokeVersion.version ?? '0';
  const needsUpdate = ['unknown', '0', ''].includes(localVer) || compareVersions(localVer, hubVersion) < 0;

  // 1. Regenerate project-profile.mdc (always — captures profile changes)
  const profileMdPath = path.join(spokePath, 'docs/_ai_system/standards/project-profile.md');
  const hubRelPath = path.relative(spokePath, CUE_ROOT);
  const mdcPath = path.join(spokePath, '.cursor', 'rules', 'project-profile.mdc');

  ensureDir(path.dirname(mdcPath));
  fs.writeFileSync(mdcPath, generateProjectProfileMdc(projectName, profileMdPath, hubRelPath));

  // 2. Sync services.yaml from master registry
  const registrySrc = path.join(CUE_ROOT, 'registry', 'services.yaml');
  const registryDest = path.join(spokePath, '.cue', 'vault', 'services.yaml');
  if (fs.existsSync(registrySrc)) {
    ensureDir(path.dirname(registryDest));
    fs.copyFileSync(registrySrc, registryDest);
  }

  // 3. Update version.json
  const newVersion: SpokeVersion = {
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

// ───────────────────────────────────────────────────────────────────────────
// Runbook registry aggregation
// ───────────────────────────────────────────────────────────────────────────

function aggregateRunbookRegistries(manifest: WorkspaceManifest): void {
  const hubRegistryPath = path.join(CUE_ROOT, '.cue', 'registry', 'runbooks.yaml');
  if (!fs.existsSync(hubRegistryPath)) return;

  let hubRaw: string;
  try {
    hubRaw = fs.readFileSync(hubRegistryPath, 'utf-8');
  } catch {
    return;
  }

  const hubNames = new Set<string>();
  const hubLines = hubRaw.split('\n');
  for (const line of hubLines) {
    const match = line.match(/^\s+-\s+name:\s+(.+)$/);
    if (match) hubNames.add(match[1].trim().replace(/^["']|["']$/g, ''));
  }

  let appended = 0;
  const newEntries: string[] = [];

  for (const [, entry] of Object.entries(manifest.projects)) {
    const spokeRegistryPath = path.resolve(CUE_ROOT, entry.path, '.cue', 'registry', 'runbooks.yaml');
    if (!fs.existsSync(spokeRegistryPath)) continue;

    let spokeRaw: string;
    try {
      spokeRaw = fs.readFileSync(spokeRegistryPath, 'utf-8');
    } catch {
      continue;
    }

    const spokeEntryBlocks = spokeRaw.split(/\n(?=\s+-\s+name:)/);
    for (const block of spokeEntryBlocks) {
      const nameMatch = block.match(/name:\s+(.+)/);
      if (!nameMatch) continue;
      const name = nameMatch[1].trim().replace(/^["']|["']$/g, '');
      if (hubNames.has(name)) continue;

      hubNames.add(name);
      newEntries.push(block.trim());
      appended++;
    }
  }

  if (appended > 0) {
    const appendText = newEntries
      .map((e) => {
        const stripped = e.replace(/^-\s*/, '');
        return '\n  - ' + stripped.replace(/\n\s{4}/g, '\n    ');
      })
      .join('');
    fs.appendFileSync(hubRegistryPath, appendText + '\n');
    console.log(`  ✅ Runbook registry: ${appended} new entries aggregated from spokes`);
  } else {
    console.log('  ✅ Runbook registry: up to date (no new spoke entries)');
  }
}

// ───────────────────────────────────────────────────────────────────────────
// Main
// ───────────────────────────────────────────────────────────────────────────

function main(): void {
  const manifestPath = path.join(CUE_ROOT, '.cue', 'workspace-manifest.json');

  if (!fs.existsSync(manifestPath)) {
    console.error('❌ .cue/workspace-manifest.json not found.');
    console.error('Run from the Cue hub directory, or use install-cue.ts to register projects first.');
    process.exit(1);
  }

  let manifest: WorkspaceManifest;
  try {
    manifest = JSON.parse(fs.readFileSync(manifestPath, 'utf-8'));
  } catch {
    console.error('❌ Invalid workspace-manifest.json');
    process.exit(1);
  }

  const hubVersionPath = path.join(CUE_ROOT, '.cue', 'version.json');
  let hubVersion = '3.0';
  if (fs.existsSync(hubVersionPath)) {
    try {
      hubVersion = JSON.parse(fs.readFileSync(hubVersionPath, 'utf-8')).version ?? '3.0';
    } catch { /* use default */ }
  }

  // Determine which projects to sync
  const filterProject = process.argv[2];
  const projectEntries = Object.entries(manifest.projects);

  if (filterProject) {
    if (!manifest.projects[filterProject]) {
      console.error(`❌ Project "${filterProject}" not found in workspace manifest.`);
      console.error(`Available: ${Object.keys(manifest.projects).join(', ')}`);
      process.exit(1);
    }
  }

  const targets = filterProject
    ? [[filterProject, manifest.projects[filterProject]] as [string, ProjectEntry]]
    : projectEntries as [string, ProjectEntry][];

  console.log(`\n🔄 Cue Hub Update — syncing ${targets.length} project(s) to v${hubVersion}\n`);

  // Sync MCP config
  console.log('Syncing Cursor MCP servers...');
  ensureCursorMcpConfig({ logWhenUnchanged: false });

  // Sync each spoke
  const results: { name: string; ok: boolean; message: string }[] = [];

  for (const [name, entry] of targets) {
    process.stdout.write(`  ${name}: `);
    const spokePath = path.resolve(CUE_ROOT, entry.path);
    if (!fs.existsSync(spokePath)) {
      const result = { ok: false, message: `Path not found: ${spokePath}` };
      console.log(`❌ ${result.message}`);
      results.push({ name, ...result });
      continue;
    }
    const versionPath = path.join(spokePath, '.cue', 'version.json');
    if (!fs.existsSync(versionPath)) {
      const msg = 'skipped — no minimal spoke (.cue/version.json missing; run install-cue.ts)';
      console.log(`⏭ ${msg}`);
      results.push({ name, ok: true, message: msg });
      continue;
    }
    const result = syncSpoke(name, entry, hubVersion);
    console.log(result.ok ? `✅ ${result.message}` : `❌ ${result.message}`);
    results.push({ name, ...result });
  }

  // Aggregate runbook registries from spokes into hub
  console.log('\nAggregating runbook registries...');
  aggregateRunbookRegistries(manifest);

  // Update hub manifest timestamp
  manifest.hub.updated = new Date().toISOString().split('T')[0];
  manifest.hub.cueVersion = hubVersion;
  fs.writeFileSync(manifestPath, JSON.stringify(manifest, null, 2) + '\n');

  // Summary
  const ok = results.filter((r) => r.ok).length;
  const fail = results.filter((r) => !r.ok).length;
  const skipped = results.filter((r) => r.ok && r.message.startsWith('skipped')).length;
  const synced = ok - skipped;

  console.log(`\n${'═'.repeat(50)}`);
  console.log(`✅ ${ok} project(s) processed (${synced} synced, ${skipped} skipped) — Cue v${hubVersion}`);
  if (fail > 0) {
    console.log(`❌ ${fail} project(s) failed:`);
    results.filter((r) => !r.ok).forEach((r) => console.log(`   - ${r.name}: ${r.message}`));
  }
  console.log(`${'═'.repeat(50)}\n`);

  console.log('What was synced per spoke:');
  console.log('  - .cursor/rules/project-profile.mdc  (regenerated from project-profile.md)');
  console.log('  - .cue/version.json                  (version bumped)');
  console.log('  - .cue/vault/services.yaml           (master registry snapshot)');
  console.log('  - .cue/registry/runbooks.yaml        (aggregated into hub registry)\n');
  console.log('What was NOT touched:');
  console.log('  - project-profile.md, hub docs/projects/, vault/credentials, .jira/\n');

  if (fail > 0) process.exit(1);
}

main();
