#!/usr/bin/env npx tsx
/**
 * Regression tests for applyCueRequiredMcpServers (alwaysAllow merge).
 * Run: npx tsx scripts/verify-mcp-merge.ts
 */

import assert from 'node:assert/strict';
import { applyCueRequiredMcpServers } from './lib/ensure-cursor-mcp.ts';

function run() {
  // 1) Missing server → added with alwaysAllow
  const a = applyCueRequiredMcpServers({ mcpServers: {} });
  assert.equal(a.changedCount, 1);
  assert.deepEqual(a.merged.mcpServers?.['sequential-thinking']?.alwaysAllow, ['sequentialthinking']);

  // 2) Empty alwaysAllow [] (common after Cursor resets) → merged
  const b = applyCueRequiredMcpServers({
    mcpServers: {
      'sequential-thinking': {
        command: 'npx',
        args: ['-y', '@modelcontextprotocol/server-sequential-thinking'],
        alwaysAllow: [],
      },
    },
  });
  assert.equal(b.changedCount, 1);
  assert.deepEqual(b.merged.mcpServers?.['sequential-thinking']?.alwaysAllow, ['sequentialthinking']);

  // 3) Missing alwaysAllow key → merged
  const c = applyCueRequiredMcpServers({
    mcpServers: {
      'sequential-thinking': {
        command: 'npx',
        args: ['-y', '@modelcontextprotocol/server-sequential-thinking'],
      },
    },
  });
  assert.equal(c.changedCount, 1);
  assert.deepEqual(c.merged.mcpServers?.['sequential-thinking']?.alwaysAllow, ['sequentialthinking']);

  // 4) Partial list → merged (keeps existing + adds required)
  const d = applyCueRequiredMcpServers({
    mcpServers: {
      'sequential-thinking': {
        command: 'npx',
        args: ['-y', '@modelcontextprotocol/server-sequential-thinking'],
        alwaysAllow: ['someOtherTool'],
      },
    },
  });
  assert.equal(d.changedCount, 1);
  assert.ok(d.merged.mcpServers?.['sequential-thinking']?.alwaysAllow?.includes('sequentialthinking'));
  assert.ok(d.merged.mcpServers?.['sequential-thinking']?.alwaysAllow?.includes('someOtherTool'));

  // 5) Already correct → no change
  const e = applyCueRequiredMcpServers({
    mcpServers: {
      'sequential-thinking': {
        command: 'npx',
        args: ['-y', '@modelcontextprotocol/server-sequential-thinking'],
        alwaysAllow: ['sequentialthinking'],
      },
    },
  });
  assert.equal(e.changedCount, 0);
  assert.deepEqual(e.merged.mcpServers?.['sequential-thinking']?.alwaysAllow, ['sequentialthinking']);

  console.log('verify-mcp-merge: all assertions passed (5 cases).');
}

run();
