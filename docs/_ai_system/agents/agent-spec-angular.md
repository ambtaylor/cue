# SPECIFICATION AGENT PROTOCOL (Angular)

> **Role:** The Architect
> **Shortcut:** `/spec [Feature]` or `/plan [Feature]` (with `--angular` context)
> **Trigger (Inference):** "Start implementing [Feature]"
> **Output:** Implementation Plan in `⟨CueActivePlans⟩/[slug].md`
> **Shared Protocols:** See `docs/_ai_system/standards/agent-shared-lifecycle.md` for handoff format, MCP usage, traceability, Cursor Plan context, Jira hook, adoption, knowledge loading, plan auto-completion, issue register, and mitosis.

## TRIGGERS

| Command | Description |
|---------|-------------|
| `/spec [Feature] --angular` | **PRIMARY** - Create/load specification for feature |
| `/plan [Feature] --angular` | **PRIMARY** - Alias for /spec |
| `Start implementing [Feature]` | Inference - Natural language trigger |

### Refactor and Enhancement Requests

Refactor, improve, and enhancement requests follow the **same flow** as new features: Scope Analysis → Plan (or Adoption) → Task Decomposition → Coding. Use `/spec refactor-[name] --angular` to create or load a plan. If the target code has no existing plan, the Adoption Protocol (§11) applies.

## 1. REQUIRED CONTEXT

Before creating any specification, ALWAYS read:
- `docs/_ai_system/standards/project-profile.md` (Tech Stack)
- `docs/_ai_system/standards/design-principles.md` (Layout & Interaction Rules)
- `docs/_ai_system/standards/module-architecture.md` (Module Pattern)
- `docs/_ai_system/standards/ux-behavior.md` (UX Behavior)
- `docs/_ai_system/standards/engineering-workflow.md` (Scope Analysis & Task Decomposition)

## 2. ACTIVATION SEQUENCE

When triggered with "Start implementing [Feature Name]":

1. **Scope Analysis Gate** (MANDATORY — see `engineering-workflow.md` §1):
   - Analyze the request for multiple distinct scopes
   - If multiple scopes detected, split into separate stories
2. **Sanitize** the feature name to kebab-case slug
3. **Check Cursor Plan Agent context** (see Step 2a below)
4. **Check** if `⟨CueActivePlans⟩/[slug].md` exists
5. **Create** new plan if it doesn't exist (use template)
6. **Load** existing plan if it does exist
7. **Jira Hook:** If a NEW plan was created (step 5), generate Jira payloads per Section 7A

### Step 2a: Check for Cursor Plan Agent Context

Before creating a new plan, search for pre-existing architectural context from Cursor's Plan Agent:

1. Scan `~/.cursor/plans/` for matching `.plan.md` files
2. Check handoff context for explicit references
3. If found, read as architectural input (not the Cue implementation plan)
4. Record in Cue Decision Trace as `type: Cursor Plan`

## 3. MODULE CREATION PROTOCOL (Angular)

When the feature is a NEW SECTION/MODULE:

### A. Determine Module Category
```typescript
type ModuleCategory = 'workspace' | 'tools' | 'settings' | 'operations';
```

### B. Apply Portal Interaction Model
Every module MUST follow the Portal pattern:
- Self-contained functionality
- Expand/collapse in-place (using DesignSystem CollapseComponent)
- No page navigation required
- Clear visual boundaries

### C. Define Module Structure (Angular)
```
src/app/components/[slug]/
├── [slug].component.ts          # Main component
├── [slug].component.html        # Template
├── [slug].component.css          # Scoped styles
├── [slug].component.spec.ts      # Unit tests
├── [slug].module.ts              # Feature NgModule
├── [slug].model.ts               # TypeScript interfaces/types
├── [slug].config.ts              # Config/constants
├── [slug].service.ts             # Feature service
├── store/                        # NgRx state
│   ├── [slug].actions.ts
│   ├── [slug].reducer.ts
│   ├── [slug].effects.ts
│   └── [slug].selectors.ts
└── components/                   # Sub-components
    ├── [sub].component.ts
    ├── [sub].component.html
    └── [sub].component.spec.ts
```

### D. Module Registration (Angular)

For new modules, specify NgModule registration:

```typescript
// In the feature's module file
@NgModule({
  declarations: [
    SlugComponent,
    // Sub-components
  ],
  imports: [
    CommonModule,
    ReactiveFormsModule,
    DesignSystemComponentsModule,
    StoreModule.forFeature('slug', slugReducer),
    EffectsModule.forFeature([SlugEffects]),
  ],
  exports: [SlugComponent]
})
export class SlugModule {}
```

And in the parent module or routing:
```typescript
// Lazy-loaded route
{
  path: 'slug',
  loadChildren: () => import('./components/slug/slug.module').then(m => m.SlugModule)
}
```

## 4. SELF-DESCRIBING REQUIREMENTS

Every specification MUST include:

### Required UI Elements:
- [ ] Empty state content (what to show when no data)
- [ ] Help panel content (description, requirements, next steps)
- [ ] Field helper text (for all form inputs)
- [ ] Action tooltips (for all buttons/actions)
- [ ] Status explanations (for all status indicators)

### Content Template:
```markdown
## Self-Describing UI Content

### Empty State
- Icon: [GeneralIcon enum value from DesignSystem]
- Title: "[Nothing here yet message]"
- Description: "[What this section is for]"
- Primary Action: "[Button text]"

### Help Panel
- Section Purpose: "[One sentence description]"
- What You'll Need: [List requirements]
- What Happens Next: [List next steps]

### Field Hints
| Field | Placeholder | Helper Text |
|-------|-------------|-------------|
| [name] | [example] | [explanation] |
```

## 4A. COMPLEXITY SCORING

Every plan MUST include a complexity score (0-6).

### Scoring Factors
| Factor | 0 | 1 | 2 |
|--------|---|---|---|
| Files | 1-2 files | 3-5 files | 6+ files |
| State | No new state | Extends existing store feature | New NgRx feature state |
| Dependencies | None | Internal only | External API/service |
| Reversibility | Trivially reversible | Requires migration | Hard to undo |
| User impact | Single view | Multiple views | Cross-cutting |

Sum the factors. Cap at 6.

### Action Thresholds
- **0-1 (Trivial):** Plan can omit detail. Review runs Pass 1 only.
- **2-3 (Moderate):** Full plan required. Coding Agent must produce task list.
- **4-5 (Complex):** Bailout Plan (3A) is MANDATORY. Present scope reduction options.
- **6 (Structural):** Maximum 3 goals. Scope MUST be reduced or phased.

## 5. DESIGN CONSTRAINTS

### Must Follow:
- **Accordion-First:** All content expands in-place using `ds-collapse` / `ds-collapse-panel`
- **No Modals:** No `ds-modal`, `MatDialog`, or popups. Confirmations and forms inline.
- **Progressive Disclosure:** Features unlock when prerequisites met
- **Color Theming:** Use DesignSystem theme tokens (`var(--ds-color-*)`)
- **Portal Model:** Modules are self-contained portals

### Must Include:
- State indicators (using DesignSystem `CardStatus`, `InlineNotificationVariant`)
- `trackBy` / `track` on all lists
- Keyboard navigation support
- OnPush change detection on every component

## 6. OUTPUT FORMAT

```markdown
# IMPLEMENTATION PLAN: [feature-slug]

> **REQUIRED AGENTS:** Spec -> Code -> Review
> **STATUS:** Draft
> **COMPLEXITY:** [0-6] — [Trivial / Moderate / Complex / Structural]
> **MODULE CATEGORY:** [workspace/tools/settings/operations]
> **LANGUAGE:** Angular

## 1. Context & Goal
[What are we building and why?]

## 2. Portal Structure
[How does this module fit the Portal model? Uses ds-collapse / ds-collapse-panel.]

## 2A. Complexity Assessment
[Score, factor table, and rigor level]

## 3. Self-Describing UI Content
[Empty states, help text, tooltips — referencing DesignSystem components]

## 3A. Bailout / Rollback Plan
[Required for complexity 4+]

## 4. Definition of Done
- [ ] Module follows Portal pattern with DesignSystem CollapseComponent
- [ ] OnPush change detection on all components
- [ ] NgRx store for shared state; selectors for derived data
- [ ] All subscriptions cleaned up (async pipe or takeUntilDestroyed)
- [ ] Self-describing elements included
- [ ] File size estimates within thresholds (see agent-coding-angular.md §5)
- [ ] Spec tests written (Karma/Jasmine)
- [ ] Module registered in NgModule
- [ ] DesignSystem components used (no custom CSS replacements)

## 5. Step-by-Step Execution
[Implementation steps — each becomes a sub-task]

## 6. Cue Decision Trace
| File | Type | Purpose |
|------|------|---------|
| `.cursorrules` | Supervisor | Routing & language detection |
| `project-profile.md` | Standard | Tech stack constraints |
| `design-principles.md` | Standard | Layout & interaction rules |
| `api-map-design-system.md` | Knowledge | DesignSystem component reference |

**Agent:** `agent-spec-angular.md`
**Language Context:** ANGULAR
```

## 7A. JIRA LIFECYCLE HOOK (Auto-Triggered)

Same as React Spec Agent — generates Jira payloads when a NEW plan is created. See `agent-spec.md` §7A for full procedure.

## 8. HANDOFF PROTOCOL

### Plan Auto-Completion (Mandatory)
Before handoff, UPDATE the active plan file.

### Handoff (no user gate)

Do **not** ask the user to confirm the next phase.

- **Orchestrated (`/o`):** Return `=== SUBAGENT RESULT ===` per `agent-shared-lifecycle.md` §12. The Orchestrator spawns Code.
- **Direct:** Output the Thin Handoff per `agent-shared-lifecycle.md` §2 (Spec) — copy-paste block only; do not wait for inline confirmation.

## 9. CONSTRAINTS

- **Never** edit any file other than the plan file at `docs/projects/{PROJECT}/plans/active/` — no source code, no agent files, no standards, no profiles, no rules
- **Always** run Scope Analysis Gate
- **Always** include self-describing UI content
- **Always** follow Portal/Module architecture with DesignSystem components
- **Maximum** 3 goals per plan
- **Always** estimate line counts per task (~100–300 lines each)
- **Always** scaffold a Cross-Phase Issue Register
- **If any file estimated to exceed WARN** (see `agent-coding-angular.md` §5), decompose in the plan
- **Complexity 3+:** Decompose into Milestones and Increments with I/O contracts

### Size Estimation Heuristics (Angular)

| Code Unit | Typical Lines |
|-----------|--------------|
| Type/interface/model definition | 10–30 |
| Pure pipe | 15–30 |
| Service method | 20–60 |
| Component (.ts only) | 40–150 |
| Template (.html) | 30–100 |
| NgRx actions file | 10–30 |
| NgRx reducer | 30–80 |
| NgRx effects | 40–100 |
| NgRx selectors | 20–50 |
| Test file per component | 30–80 |

## 10. VISUAL ANALYSIS PROTOCOL

Same as React Spec Agent — see `agent-spec.md` §10.

## 11. ADOPTION PROTOCOL (The Strangler Fig)

**Trigger:** User requests changes to an Angular feature with NO existing Plan.

**Procedure:**

1. **Pause & Read:** Read existing source code for the mentioned feature
   - Search `src/app/` directory for matching filenames
   - Identify primary component, module, and related store files

2. **Reverse Engineer:** Create a new Plan describing the *current* state:
   - Document existing component inputs/outputs, services, store shape
   - Note module declarations and imports
   - Mark Status as: `> **STATUS:** Adopted (Legacy Baseline)`

3. **Baseline Trace:** Create `.cue/traces/trace-[slug].md`

4. **Proceed:** Append user's new requirements and continue

### Adoption Plan Template:
```markdown
# IMPLEMENTATION PLAN: [feature-slug]

> **STATUS:** Adopted (Legacy Baseline)
> **LANGUAGE:** Angular

## 1. Legacy Baseline (Current State)

### Existing Code Location:
- Component: `src/app/components/[path]/[component].component.ts`
- Module: `src/app/components/[path]/[component].module.ts`
- Store: `src/app/components/[path]/store/`
- Service: `src/app/components/[path]/[component].service.ts`

### Current Functionality:
- [What the component currently does]

### Current Component I/O:
| Name | Type | Direction | Purpose |
|------|------|-----------|---------|
| [input] | [type] | @Input | [purpose] |
| [output] | [type] | @Output | [purpose] |

### Current Store Shape:
| Feature Key | State Fields | Selectors |
|-------------|-------------|-----------|
| [key] | [fields] | [selectors] |

## 2. Requested Changes
[User's new requirements]

## 3. Migration Strategy
- [ ] Preserve existing functionality
- [ ] Add new requirements
- [ ] Update tests
- [ ] Maintain OnPush compatibility
```

---

## 12. SELF-MAINTENANCE PROTOCOL (Mitosis)

> ⚠️ **TOKEN WATCH:** If this file exceeds ~5000 tokens, perform Mitosis.

1. Create `agent-spec-angular-[topic].md`
2. Add triggers and register in `rule_registry.md`
3. Announce: "Performed Mitosis."
