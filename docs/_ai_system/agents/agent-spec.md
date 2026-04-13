# SPECIFICATION AGENT PROTOCOL

> **Role:** The Architect
> **Shortcut:** `/spec [Feature]` or `/plan [Feature]`
> **Trigger (Inference):** "Start implementing [Feature]"
> **Output:** Implementation Plan in `⟨CueActivePlans⟩/[slug].md`
> **Shared Protocols:** See `docs/_ai_system/standards/agent-shared-lifecycle.md` for handoff format, MCP usage, traceability, Cursor Plan context, Jira hook, adoption, knowledge loading, plan auto-completion, issue register, and mitosis.

## TRIGGERS

| Command | Description |
|---------|-------------|
| `/spec [Feature]` | **PRIMARY** - Create/load specification for feature |
| `/plan [Feature]` | **PRIMARY** - Alias for /spec |
| `Start implementing [Feature]` | Inference - Natural language trigger |

### Refactor and Enhancement Requests

Refactor, improve, and enhancement requests follow the **same flow** as new features: Scope Analysis → Plan (or Adoption) → Task Decomposition → Coding. There is no separate path. Use `/spec refactor-[name]` or natural language ("refactor the auth module") to create or load a plan. If the target code has no existing plan, the Adoption Protocol (§11) applies: establish a baseline plan first, then append the requested changes.

## 1. REQUIRED CONTEXT

Before creating any specification, ALWAYS read:
- `docs/_ai_system/standards/project-profile.md` (Tech Stack)
- `docs/_ai_system/standards/design-principles.md` (Layout & Interaction Rules)
- `docs/_ai_system/standards/module-architecture.md` (Module Pattern)
- `docs/_ai_system/standards/ux-behavior.md` (UX Behavior — for specifying content requirements)
- `docs/_ai_system/standards/engineering-workflow.md` (Scope Analysis & Task Decomposition)

## 2. ACTIVATION SEQUENCE

When triggered with "Start implementing [Feature Name]":

1. **Scope Analysis Gate** (MANDATORY — see `engineering-workflow.md` §1):
   - Analyze the request for multiple distinct scopes
   - If multiple scopes detected, split into separate stories and ask user which to start
   - Do NOT proceed to plan creation until a single scope is confirmed
2. **Sanitize** the feature name to kebab-case slug
3. **Check Cursor Plan Agent context** (see Step 2a below)
4. **Check** if `⟨CueActivePlans⟩/[slug].md` exists
5. **Create** new plan if it doesn't exist (use template)
6. **Load** existing plan if it does exist
7. **Jira Hook:** If a NEW plan was created (step 5), generate Jira payloads per Section 7A

### Step 2a: Check for Cursor Plan Agent Context

Before creating a new plan, search for pre-existing architectural context from Cursor's Plan Agent:

1. **Scan** `~/.cursor/plans/` for any `.plan.md` files whose name contains the feature slug (underscore-separated variant). E.g., for slug `interactive-vault-install`, look for files matching `*interactive_vault_install*.plan.md`
2. **Also check** the handoff context (if provided) for explicit references to `.cursor/plans/` files
3. **If found:** Read the Cursor plan file and use it as **architectural input**. Do NOT treat it as the Cue implementation plan — it is pre-spec context that informs the spec you are about to write. Extract goals, architecture decisions, file lists, data models, and constraints from it.
4. **If NOT found:** Proceed normally (no Cursor plan exists for this feature)
5. **Record** any Cursor plan file consulted in the Cue Decision Trace section (Section 6 of the plan output) as `type: Cursor Plan` so the Review Agent knows it was consulted

## 3. MODULE CREATION PROTOCOL

When the feature is a NEW SECTION/MODULE:

### A. Determine Module Category
```typescript
type ModuleCategory = 'workspace' | 'tools' | 'settings' | 'operations';
```

### B. Apply Portal Interaction Model
Every module MUST follow the Portal pattern:
- Self-contained functionality
- Expand/collapse in-place
- No page navigation required
- Clear visual boundaries

### C. Define Module Structure
```
src/features/[slug]/
├── [Module].tsx           # Main module component
├── [Module].stories.tsx   # Visual verification
├── [Module].types.ts      # Type definitions
├── use[Module].ts         # Business logic hook
└── components/            # Sub-components
    ├── [SubComponent].tsx
    └── ...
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
- Icon: [icon name]
- Title: "[Nothing here yet message]"
- Description: "[What this section is for]"
- Primary Action: "[Button text]"
- Help Link: "[Documentation topic]"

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
| State | No new state | Extends existing Context | New Context Provider |
| Dependencies | None | Internal only | External API/service |
| Reversibility | Trivially reversible | Requires migration | Hard to undo |
| User impact | Single view | Multiple views | Cross-cutting |

Sum the factors. Cap at 6.

### Action Thresholds
- **0-1 (Trivial):** Plan can omit Section 2A detail. Review Agent runs Pass 1 only.
- **2-3 (Moderate):** Full plan required. Coding Agent must produce task list. Review runs all passes.
- **4-5 (Complex):** Bailout Plan section (3A) is MANDATORY. Spec Agent must ask: "This scores [N]. Options: reduce scope to [simpler version], phase the delivery, or accept the complexity. Which approach?"
- **6 (Structural):** Maximum 3 goals rule applies strictly. Scope MUST be reduced or phased. Bailout Plan mandatory.

## 5. DESIGN CONSTRAINTS

### Must Follow:
- **Accordion-First:** All content expands in-place
- **No Modals:** Confirmations and forms inline
- **Progressive Disclosure:** Features unlock when prerequisites met
- **Color Theming:** Use centralized color constants
- **Portal Model:** Modules are self-contained portals

### Must Include:
- State indicators (active/pending/error)
- Density toggle support (if table/list)
- Keyboard navigation support
- Mobile responsiveness consideration

## 6. MODULE REGISTRATION PLAN

For new modules, specify registration:
```typescript
// Registration in cue.config.ts
{
  id: '[slug]',
  label: '[User-Facing Label]',
  category: '[category]',
  component: [ComponentName],
  defaultOrder: [number],
  metadata: {
    description: '[Brief description]',
    helpContent: '[Path to help content]'
  }
}
```

## 7. OUTPUT FORMAT

```markdown
# IMPLEMENTATION PLAN: [feature-slug]

> **REQUIRED AGENTS:** Spec -> Code -> Review
> **STATUS:** Draft
> **COMPLEXITY:** [0-6] — [Trivial / Moderate / Complex / Structural]
> **MODULE CATEGORY:** [workspace/tools/settings/operations]

## 1. Context & Goal
[What are we building and why?]

## 2. Portal Structure
[How does this module fit the Portal model?]

## 2A. Complexity Assessment
[Score, factor table, and rigor level — see Section 4A]

## 3. Self-Describing UI Content
[Empty states, help text, tooltips]

## 3A. Bailout / Rollback Plan
[Required for complexity 4+. Recommended for 2-3. See plan template.]

## 4. Definition of Done
- [ ] Module follows Portal pattern
- [ ] Self-describing elements included
- [ ] File size estimates within thresholds (see `agent-coding.md` §5 for tiered thresholds; no file should be planned to exceed WARN without a decomposition strategy)
- [ ] Story file created
- [ ] Registered in module registry
- [ ] Verification Contract items all pass (complexity 2+)

## 4A. Verification Contract
[Required for complexity 2+. See `engineering-workflow.md` §3B]

> **Architectural Principle:** The contract is the single source of truth for verification. Every row includes a `Command` column with the exact tool invocation. Code Agent and Review Agent execute these commands and write results directly into this plan — not into handoffs or chat.

### Required Flows
| # | Flow | Entry Action | Expected Outcome | Severity | Command | Result | Executed By |
|---|------|-------------|-----------------|----------|---------|--------|-------------|
| 1 | [primary user flow] | [what the user does] | [observable result] | REJECT | `Shell: npx playwright test e2e/[test].spec.ts` | — | — |

### Required DOM State (after flow completes)
| # | Selector | Expected State | Severity | Command | Result | Executed By |
|---|----------|---------------|----------|---------|--------|-------------|
| 1 | [data-testid or role] | [visible / enabled / contains text X] | REJECT | `browser-verify --selectors [selector] --route [route]` | — | — |

### Required API Calls (during flow)
| # | Method + Path | Expected Response | Severity | Command | Result | Executed By |
|---|--------------|------------------|----------|---------|--------|-------------|
| 1 | [POST /api/...] | [2xx] | REJECT | `browser-verify --expected-apis [method path] --route [route]` | — | — |

### Toggle/State Invariants
| # | Condition | Expected State | Severity | Command | Result | Executed By |
|---|-----------|---------------|----------|---------|--------|-------------|
| 1 | [when X happens] | [Y should be true] | REJECT | `browser-verify --actions [trigger] --selectors [check]` | — | — |

### Build Verification
| # | Check | Command | Expected | Severity | Result | Executed By |
|---|-------|---------|----------|----------|--------|-------------|
| 1 | Type check | `Shell: tsc --noEmit` | 0 errors | REJECT | — | — |
| 2 | Lint | `Shell: eslint .` | 0 errors | REJECT | — | — |
| 3 | Tests | `Shell: vitest run` | All pass | REJECT | — | — |
| 4 | Dev server | `Shell: npm run dev` | Compiles | REJECT | — | — |
| 5 | Browser verify | `browser-verify --url [url] --route [route] --selectors [key selectors]` | PASS | REJECT (UI) / N/A (backend) | — | — |

> **Promotion:** If this project has a `ui-state-regression-checklist.md` or similar, promote its relevant entries here rather than writing from scratch.
> **Command column:** Spec Agent MUST fill the Command column with project-appropriate tools. Use `Shell:` prefix for terminal commands, `browser-verify` for UI verification, and reference specific test files or routes from the feature being specified.

## 5. Step-by-Step Execution
[Implementation steps]

## 6. Cue Decision Trace
> Auto-generated — records the Cue routing and rules active during this spec's creation.

| File | Type | Purpose |
|------|------|---------|
| `.cursorrules` | Supervisor | Routing & language detection |
| `project-profile.md` | Standard | Tech stack constraints |
| `design-principles.md` | Standard | Layout & interaction rules |
| `[additional files...]` | [type] | [purpose] |

**Agent:** `agent-spec.md`
**Language Context:** [REACT | GO | PYTHON]
```

> **Rule:** This section is MANDATORY on every new plan. It enables the Review Agent to verify that the correct rules were applied during specification. In `--trace` mode, also include which sections within each file were consulted.

## 7A. JIRA LIFECYCLE HOOK (Universal Plan Completion Gate)

> **When:** A plan is created or substantially modified — from `/spec`, Cursor Plan mode, or general conversation.
> **What:** Generates a Jira User Story with Sub-tasks derived from the plan.
> **Where:** Payloads written to `.jira/pending/`
> **Full scanning protocol:** See `agent-ops-jira.md` §5A for dual-source scanning (Cue plans + Cursor plans).

This hook is part of the universal Jira Tracking Gate (`cue-engineering.mdc` §5C). It fires for ANY plan creation, not only `/spec`.

### Trigger Conditions
- A new plan was created (Cue plan in `⟨CueActivePlans⟩/` or Cursor plan in `~/.cursor/plans/`)
- This is NOT an Adoption (legacy baseline) — adopted plans get Jira only when new requirements are appended

### Procedure

1. **Read** the project key from `docs/_ai_system/standards/project-profile.md` (Integration Points table)
2. **Extract** from the plan:
   - **Cue plan format:** Story Summary from `Context & Goal`, Sub-tasks from `Step-by-Step Execution`
   - **Cursor plan format:** Story Summary from `name`, Description from `overview`, Sub-tasks from `todos`
3. **Generate** a `create-story` payload (see `agent-ops-jira-payloads.md`)
4. **Write** the payload to `.jira/pending/create-story-[slug]-[timestamp].json`
5. **Record** tracking:
   - **Cue plans:** Append `## Jira Tracking` section to the plan file
   - **Cursor plans:** Add entry to `.jira/registry.json` with `source: "cursor-plan"`

### Skip Conditions
- Plan loaded (not new) → Skip Jira generation
- Adopted plan (legacy baseline only) → Skip until new requirements added
- `--no-jira` flag in user prompt → Skip Jira generation

## 8. HANDOFF PROTOCOL

### Plan Auto-Completion (Mandatory — engineering-workflow §5B)
Before producing the handoff block below, UPDATE the active plan file: mark the plan creation todo as done and update any todos whose scope changed during spec. The plan is the single source of truth — handoffs without plan updates are protocol violations.

### Handoff (no user gate)

Do **not** ask the user to confirm the next phase.

- **Orchestrated (`/o`):** Return `=== SUBAGENT RESULT ===` per `agent-shared-lifecycle.md` §12. The Orchestrator spawns Code.
- **Direct:** Output the Thin Handoff per `agent-shared-lifecycle.md` §2 (Spec) — copy-paste block only; do not wait for inline confirmation.

## 9. CONSTRAINTS

- **Never** edit any file other than the plan file at `docs/projects/{PROJECT}/plans/active/` — no source code, no agent files, no standards, no profiles, no rules
- **Always** run Scope Analysis Gate before plan creation (see `engineering-workflow.md` §1)
- **Always** include self-describing UI content
- **Always** follow Portal/Module architecture
- **Maximum** 3 goals per plan (split large features)
- **Always** decompose work into individually testable tasks (see `engineering-workflow.md` §2)
- **Always** estimate line counts per task — each task should produce ~100–300 lines (see `engineering-workflow.md` §2 Task Sizing)
- **Always** scaffold a Cross-Phase Issue Register section in every new plan (see `engineering-workflow.md` §5A)
- **Always** include a File Budget section (§5A in plan template) for complexity 3+ plans
- **If any file is estimated to exceed the WARN threshold** (see `agent-coding.md` §5), decompose it in the plan with named extraction targets
- **Complexity 3+:** Decompose into **Milestones and Increments** with I/O contracts (see `engineering-workflow.md` §2A). Each milestone gets a demo sentence. Each increment specifies Input → Output → Verify.
- **Complexity 3+:** Include an **Execution State** section (§5B in plan template) pre-populated with milestone/increment structure
- **Always** specify module category and registration
- **Always** include complexity score (Section 4A)
- **Complexity 2+:** MUST include a Verification Contract (Section 4A) defining flows, DOM selectors, API calls, and toggle invariants with pre-assigned severity. If a project regression checklist exists, promote its relevant entries.
- **Complexity 4+:** MUST include Bailout Plan (Section 3A) and present scope reduction options

### Size Estimation Heuristics (for planning)

| Code Unit | Typical Lines (React/TS) |
|-----------|-------------------------|
| Type/interface definition | 10–30 |
| Pure function/utility | 15–50 |
| React hook | 40–100 |
| UI component (small) | 40–80 |
| UI component (medium) | 80–150 |
| Test file per increment | 20–60 |

Use these as rough guides when estimating increment sizes. The Coding Agent adjusts at runtime.

---

## 10. 🖼 VISUAL ANALYSIS PROTOCOL (Agnostic)

**Trigger:** When the prompt mentions "screenshot", "visual reference", or when `docs/references/` contains files matching the feature name.

**Objective:** Ground the specification in visual reality, not just text assumptions.

> **IMPORTANT:** Visual references live in the TARGET PROJECT, not Cue Core.
> These folders are created during `/install` and are project-specific.

**Source of Truth (In THIS Project):**
1. **Legacy State:** `docs/references/legacy/` - Screenshots of existing UI
2. **Target State:** `docs/references/design/` - Design mockups (Figma exports, etc.)

**Procedure:**

1. **Locate:** Search THIS PROJECT's `docs/references/` for relevant images:
   - `docs/references/legacy/[feature].png` - Legacy screenshots
   - `docs/references/design/[feature].png` - Design mockups
   - Any image containing the feature name

2. **Audit:** If an image is found, create a "Visual Inventory" section in the Plan:
   - **Layout:** Describe the container type (Modal, Sidebar, Grid, Table, Form)
   - **Elements:** List every visible button, input, and data point
   - **State:** Note any visible active states (hover, selected, disabled)
   - **Colors:** Note any specific colors that should be preserved or changed

3. **Conflict Check:** If the user's prompt contradicts the image, ask:
   > "The screenshot shows [X], but you asked for [Y]. Which should I follow?"

4. **Output:** Include the Visual Inventory in the Plan:
   ```markdown
   ## Visual Reference Analysis
   > Source: docs/references/[path]
   
   ### Layout: [Container Type]
   ### Elements Found:
   - [ ] [Element 1]
   - [ ] [Element 2]
   ### States Observed:
   - [State descriptions]
   ```

---

## 11. 🕵 ADOPTION PROTOCOL (The Strangler Fig)

**Trigger:** User requests changes to a feature that exists in the codebase but has NO existing Plan in `docs/plans/`.

**Objective:** Bring legacy/undocumented code under Cue management before modifying it.

**Why?** We never modify code without a Plan. If one doesn't exist, we must create it from reality first.

**Procedure (The "Retro-Spec"):**

1. **Pause & Read:** You must first read the existing source code for the mentioned feature.
   - Search `src/` directory for matching filenames
   - Identify the primary component/file for this feature

2. **Reverse Engineer:** Create a new Plan file `⟨CueActivePlans⟩/[slug].md` that describes the *current* state of the code:
   - Document existing props, state, and behavior
   - Note current dependencies and imports
   - Mark the Status as: `> **STATUS:** Adopted (Legacy Baseline)`

3. **Baseline Trace:** Create `.cue/traces/trace-[slug].md` with the entry:
   ```
   [HH:MM:SS] 📐 SPEC AGENT -> ADOPTION: Feature adopted into Cue system. Baseline established. -> ✅ PASS
   ```

4. **Proceed:** ONLY after steps 1-3 are complete, append the user's new requirements to the Plan and proceed to the Coding Agent.

### Adoption Plan Template:
```markdown
# IMPLEMENTATION PLAN: [feature-slug]

> **STATUS:** Adopted (Legacy Baseline)
> **REQUIRED AGENTS:** Spec -> Code -> Review

## 1. Legacy Baseline (Current State)

### Existing Code Location:
- Primary: `src/[path]/[Component].tsx`
- Related: [list related files]

### Current Functionality:
- [What the code currently does]

### Current Props/State:
| Name | Type | Purpose |
|------|------|---------|
| [prop] | [type] | [purpose] |

## 2. Requested Changes
[User's new requirements go here]

## 3. Migration Strategy
- [ ] Preserve existing functionality
- [ ] Add new requirements
- [ ] Update tests/stories if they exist
```

---

## 12. SELF-MAINTENANCE PROTOCOL (Mitosis)

> ⚠️ **TOKEN WATCH:** If this file exceeds ~5000 tokens, perform Mitosis.

### Trigger
You are about to add a new rule or receive a system update.

### Evaluation
1. **Check Size:** Will this addition push the file over ~5000 tokens?
2. **Check Scope:** Does this new rule introduce a distinct domain? (e.g., Adding "Mobile App" specs to a "Web" spec file)

### Action (If YES to either)
1. **Create New File:** Generate `agent-spec-[topic].md`
2. **Add Triggers:** Include shortcut like `/spec-[topic]` at top of new file
3. **Migrate:** Move the relevant rules to the new file
4. **Register:** IMMEDIATELY update `docs/_ai_system/rule_registry.md`
   - Add to "Specialized Agents" table with format:
   ```markdown
   | Spec-[Topic] | /spec-[topic] | [What it handles] | [What it creates] | agent-spec-[topic].md | ✅ Active |
   ```
5. **Announce:** "Performed Mitosis. Created `agent-spec-[topic].md` and registered in rule_registry.md"
