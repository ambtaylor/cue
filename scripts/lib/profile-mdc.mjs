/**
 * Shared module: project-profile.mdc generation (plain JS)
 *
 * Used by update-cue.mjs to generate .cursor/rules/project-profile.mdc
 * from a project's project-profile.md.
 */

import fs from 'fs';

export function extractFromProfile(profilePath) {
  const defaults = { language: 'TypeScript', framework: 'React 18', styling: '' };
  if (!fs.existsSync(profilePath)) return defaults;

  const content = fs.readFileSync(profilePath, 'utf-8');

  const langMatch = content.match(/\*\s*\*\*Language:\*\*\s*(.+)/);
  const fwMatch = content.match(/\*\s*\*\*Framework:\*\*\s*(.+)/);
  const styleMatch = content.match(/\*\s*\*\*Styling:\*\*\s*(.+)/);

  return {
    language: langMatch?.[1]?.trim() ?? defaults.language,
    framework: fwMatch?.[1]?.trim() ?? defaults.framework,
    styling: styleMatch?.[1]?.trim() ?? defaults.styling,
  };
}

export function detectPrimaryLanguage(language, framework) {
  const lower = `${language} ${framework}`.toLowerCase();
  if (lower.includes('python') || lower.includes('fastapi') || lower.includes('django') || lower.includes('flask')) return 'python';
  if (lower.includes('go') || lower.includes('golang')) return 'go';
  return 'react';
}

export function generateProjectProfileMdc(projectName, profilePath, hubRelPath) {
  const info = extractFromProfile(profilePath);
  const primary = detectPrimaryLanguage(info.language, info.framework);

  return `---
description: "Cue project profile for ${projectName} — loaded on every request"
alwaysApply: true
---

# ${projectName} — Project Profile

| Key | Value |
|-----|-------|
| **Language** | ${info.language} |
| **Framework** | ${info.framework} |
| **Styling** | ${info.styling || 'N/A'} |
| **Primary Language** | ${primary} |
| **Hub** | ${hubRelPath} |

## Cue Hub Resolution

This project is a Cue spoke. Agents, standards, and shared rules live in the hub at \`${hubRelPath}\`.
The Supervisor reads agents from \`${hubRelPath}/docs/_ai_system/agents/\` and standards from \`${hubRelPath}/docs/_ai_system/standards/\`.
Project-specific knowledge is in \`docs/_ai_system/knowledge/\` within this project.

## Project-Specific Rules

See \`docs/_ai_system/standards/project-profile.md\` for full project configuration.
`;
}
