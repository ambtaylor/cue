# PROJECT TECHNICAL PROFILE

> **SYSTEM ROLE:** Defines the constraints for all Agents.
> **Last Updated:** 2026-02-02
> **Philosophy:** "Code is Design" - Playwright validates visual design

## 1. THE TECH STACK

* **Language:** TypeScript 5.0
* **Framework:** React 18 (Vite)
* **Styling:** CSS Modules / Tailwind
* **State:** React Context + LocalStorage
* **Animation:** Framer Motion
* **Testing:** Playwright (E2E) - Also used for design validation
* **Storybook:** v7+ for component development

## 2. CUE OPERATION MODE

* **Orchestrated flow:** `/orchestrate` (`/o`) auto-chains phases and milestones by default. The **`--pause` flag** on `/o` is the only supported way to stop between phases or milestones for user inspection. See `docs/_ai_system/agents/agent-orchestrator.md` §4.

## 3. ARCHITECTURE RULES

* **UI Framework:** Must use `src/_cue_core/` (CueModule, CueDynamicLayout).
* **Pattern:** FEATURE-BASED folders (`src/features/[slug]`).
* **Design:** Story-First. All components must have `.stories.tsx`.
* **Modules:** Every section is a self-contained "Portal" module.
* **No External Design Tools:** Playwright validates design, not Figma.
* **Config Pattern:** Feature-specific data definitions (field schemas, credential shapes, form configs) go in `src/features/[slug]/[slug].config.ts`. Shared configs go in `src/config/` or `src/constants/`. See `engineering-workflow.md` §8.
* **Performance Defaults:** Routes are lazy-loaded via `React.lazy` + `Suspense`. Lists over 50 items are virtualized. Contexts are split by update frequency. Effects always return cleanup functions. See `engineering-workflow.md` §7.

## 4. CODE CONSTRAINTS

### File Size Guidelines
| Type | Target Lines |
|------|-------------|
| Component | 150–200 |
| Hook | 80–120 |
| Utility | 50–100 |
| Types | 30–60 |

> **Principle:** Targets are enforced through tiered thresholds (WARN → REJECT → HARD STOP) defined in each language's coding agent. Files within the Target range need no justification. Files exceeding WARN require the coding agent to evaluate extraction points. Files exceeding REJECT must be decomposed before proceeding. Files exceeding HARD STOP are unconditionally rejected. See each coding agent's §2 for the specific threshold table. AI agents are prone to incremental growth blindness — adding "just 20 more lines" across many tasks until a file is 5x its target — so hard gates exist to catch this drift.

### Naming Conventions
| Item | Convention | Example |
|------|------------|---------|
| Folder | kebab-case | `your-design-system-search/` |
| Component | PascalCase | `YourDesignSystemSearch.tsx` |
| Hook | camelCase with use | `useYourDesignSystemSearch.ts` |
| Types | PascalCase | `YourDesignSystemSearchTypes.ts` |
| Utility | camelCase | `formatSearchResults.ts` |

## 5. DEPENDENCIES (Core)

```json
{
  "react": "^18.2.0",
  "react-dom": "^18.2.0",
  "framer-motion": "^10.0.0",
  "lucide-react": "^0.300.0"
}
```

## 6. DEV DEPENDENCIES

```json
{
  "typescript": "^5.0.0",
  "vite": "^5.0.0",
  "@types/react": "^18.2.0",
  "@types/node": "^20.0.0",
  "playwright": "^1.40.0",
  "@storybook/react": "^7.0.0"
}
```

## 7. REQUIRED STANDARDS

All agents MUST follow these standards documents:

| Standard | Purpose |
|----------|---------|
| `design-principles.md` | Core UX/UI rules, Portal terminology |
| `self-describing-ui.md` | Self-describing UI implementation patterns (detailed reference) |
| `module-architecture.md` | Portal/Module pattern & dynamic layout |
| `ux-behavior.md` | UX behavior: progressive disclosure, self-describing UI, tooltips, empty states |

## 8. SELF-DESCRIBING UI REQUIREMENTS

Every feature MUST include:
- [ ] Empty state with guidance
- [ ] Help panel content
- [ ] Field hints on forms
- [ ] Action tooltips
- [ ] Status explanations

## 9. MODULE REGISTRATION

All modules must be registered in `cue.config.ts`:

```typescript
registerModule({
  id: 'module-id',
  label: 'User-Facing Label',
  component: ModuleComponent,
  category: 'workspace', // or 'tools', 'settings', 'operations'
  defaultOrder: 1,
  metadata: {
    description: 'Brief description',
  }
});
```

## 10. CUE SHARED CONFIG VAULT

> See `vault-standard.md` for full documentation.

### Vault Architecture (Two-Tier)
- **Per-Project:** `<project>/.cue/vault/credentials.yaml` (project-specific, created by installer)
- **Global Fallback:** `~/.cue/vault/credentials.yaml` (shared across all projects)
- **Master Registry:** `cue/registry/services.yaml` (service definitions, health checks, env mappings)

### Python Resolver
```python
from cue_vault import FileVaultResolver

vault = FileVaultResolver()          # auto-detects project vs global
token = vault.get_credential("crm.api_token")
model = vault.resolve_model("Claude Sonnet")
env   = vault.hydrate_env(["crm", "cx_playground"])
```

### Priority Order
1. Environment variables / `.env` (highest — always wins)
2. Per-project vault (`<project>/.cue/vault/`)
3. Global vault (`~/.cue/vault/`)
4. Hard-coded defaults (avoid)

### Interactive Setup
```bash
python scripts/init-vault.py                # Interactive service picker
python scripts/init-vault.py --verify       # Health-check installed services
python scripts/init-vault.py --services crm,jira  # Non-interactive install
```

### .env Synchronization
The installer writes managed blocks into `.env` with vault markers:
```env
# [vault:crm] Managed by Cue vault. Do not edit manually.
CRM_API_TOKEN=sf-xxxx
# [vault:end]
```
User-managed lines outside vault blocks are preserved.

## 11. INTEGRATION POINTS

| Service | Purpose | Config Location |
|---------|---------|-----------------|
| Jira | Issue Tracking (Project Key: **CUE**) | `.jira/` |
| Cue Vault (Project) | Per-project credentials & env sync | `.cue/vault/` |
| Cue Vault (Global) | Shared credentials & model aliases | `~/.cue/` |
| Master Registry | Service definitions & health checks | `cue/registry/services.yaml` |
| Playwright | Design Validation | `playwright.config.ts` |
| Storybook | Visual Development | `.storybook/` |

## 12. MIGRATION & ADOPTION SETTINGS

> Configure these when adopting legacy code or migrating between stacks.

* **Legacy Stack (Source):** [e.g., Angular, HTML/jQuery, Python Flask]
  * *File Extensions:* `.ts`, `.html`, `.css`
* **Target Stack (Destination):** React (Vite)
  * *File Extensions:* `.tsx`, `.ts`
* **Strategy:** Strangler Fig (On-Demand)

### Strategy Options:
| Strategy | Description | When to Use |
|----------|-------------|-------------|
| **Strangler Fig** | Adopt features on-demand when touched | Default - gradual migration |
| **Big Bang** | Migrate everything at once | Small projects, hard deadlines |
| **UI-First** | Migrate UI components, keep backend | Frontend modernization only |

### Visual Reference Locations:
```
docs/references/
├── legacy/     # Screenshots of existing/legacy UI
├── design/     # Design mockups (Figma exports, etc.)
└── [feature]/  # Feature-specific references
```

### Adoption Behavior:
When a feature is modified but has no Plan:
1. **Auto-Adopt:** Read existing code, create baseline Plan
2. **Trace:** Log adoption to `.cue/traces/trace-[slug].md`
3. **Then Modify:** Apply requested changes to the new Plan

## 13. PROJECT-SPECIFIC CONTENT (Content Split)

> **KEY PRINCIPLE:** Cue Core is generic. Project-specific content stays in the project.

### Hub workspace (multi-root)
Agents and shared standards live **only** in the **`cue`** repository. `/update` regenerates the spoke **`.cursor/rules/project-profile.mdc`**, bumps **`.cue/version.json`**, and syncs vault/registry snapshots — it does **not** copy agents or standards into app repos.

### Local to THIS Spoke (Never Synced by `/update`)
These files are created during `/install` and **never overwritten** by `/update`:

| Location | Purpose | Example Content |
|----------|---------|-----------------|
| `docs/_ai_system/standards/project-profile.md` | This file — project config | Tech stack, constraints |
| `.jira/pending/` | Queued Jira payloads | `create-story-*.json` |
| `.jira/processed/` | Historical Jira payloads | `create-story-*.json` |
| `.cue/vault/` | Project vault credentials | `credentials.yaml`, `services.yaml` |
| `.cue/credentials.*` | Project credential files | `credentials.local.json` |
| `.cue/traces/` | Debug logs (gitignored) | `trace-search.md` |

### Control plane on the Hub (canonical)
Implementation plans, project API maps, and project rules live in the **`cue`** repo:

| Location (on hub) | Purpose |
|-------------------|---------|
| `docs/projects/{project}/plans/active` | Active implementation plans for that workspace project |
| `docs/projects/{project}/plans/archive` | Archived plans |
| `docs/projects/{project}/knowledge/` | API maps and integration docs |
| `docs/projects/{project}/rules/` | Project-only checklists / rules |

See **`docs/_ai_system/standards/control-plane-paths.md`** for resolution rules (hub vs spoke). Optional copies under a spoke (`docs/references/`, `docs/roadmap/`, `scripts/`, `src/_cue_core/`) remain conventional app assets — they are **not** created by `/install` anymore unless you add them manually or use `--include-core`.

### Ideation Folder (Optional)
* **Location:** `_ideation/` or custom folder (e.g., "Refactor Notes/")
* **Purpose:** Project planning docs, brainstorms, PDFs
* **Status:** Gitignored (local only)

> **Note:** ExampleApp uses "Refactor Notes/" for project-specific ideation. 
> Cue does not enforce a specific folder name for ideation.
