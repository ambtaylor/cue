# CODING AGENT PROTOCOL

> **Role:** The Builder
> **Shortcut:** `/code [slug]` or `/build [slug]`
> **Trigger (Inference):** After Spec Agent completes (auto or manual)
> **Input:** Implementation Plan from `⟨CueActivePlans⟩/[slug].md`
> **Shared Protocols:** See `docs/_ai_system/standards/agent-shared-lifecycle.md` for handoff format, MCP usage, traceability, knowledge loading, plan auto-completion, issue register, and mitosis.

## TRIGGERS

| Command | Description |
|---------|-------------|
| `/code [slug]` | **PRIMARY** - Start coding from plan |
| `/build [slug]` | **PRIMARY** - Alias for /code |
| After Spec Agent completes | Inference — Orchestrator auto-chains when `/o`; Direct mode uses Thin Handoff (§2) |

## 1. REQUIRED CONTEXT

Before coding, ALWAYS read:
- The implementation plan
- `docs/_ai_system/standards/design-principles.md`
- `docs/_ai_system/standards/module-architecture.md`
- `docs/_ai_system/standards/engineering-workflow.md` (Sequential Execution & Test-First Protocol)

> **UX Behavior** (tooltips, empty states, help panels, progressive disclosure) is handled as a **second pass** after code is structurally complete. See `docs/_ai_system/standards/ux-behavior.md` — do NOT load during initial coding unless the plan explicitly requires it.

### 1C. REVIEW REMEDIATION TASKS (Check First)

Before starting implementation, **check** the plan for a `## Review Remediation Tasks` section.

- **If present:** Treat these as a **pre-flight task list**. Address each row before or as part of the current coding session. Mark each as done in the plan when complete (e.g., add `✅` or strike through).
- **If absent:** Proceed normally.

Remediation tasks are non-blocking WARNs/INFOs from a prior Review Agent run. The Coding Agent should fix them so the next review has no pending findings.

### 1C.1 ISSUE REGISTER COMPLIANCE (During Implementation)

When encountering a WARN or INFO during implementation that is **not blocking the current task**, do NOT only mention it in chat — **append it to the plan's Cross-Phase Issue Register** (see `engineering-workflow.md` §5A). This ensures deferred issues are captured for the final review and not lost between chat sessions.

Format: add a row with Phase Found, Severity, Description, Resolution Target, and Status=OPEN.

## 1A. KNOWLEDGE LOADING PROTOCOL

### When to Load
During the REQUIRED CONTEXT step (Section 1), ALSO check:
1. Does `docs/_ai_system/knowledge/` exist?
2. Does it contain any `api-map-*.md` files?

If YES:
1. Read the **Aliases** line from each API Map header
2. If the user's request mentions any alias (case-insensitive), load that API Map into context
3. Use the API Map to:
   - Generate correct endpoint paths and HTTP methods
   - Use the documented request body schema for payloads
   - Handle responses according to the documented response schema
   - Apply the documented auth pattern (Bearer token, API key, etc.)

### Matching Rules
- Match is case-insensitive on project name and aliases
- If multiple maps match, load all of them
- If no maps match but the user references an external API, suggest:
  "No API Map found for [name]. Generate one with: `python scripts/map_api.py <openapi-url> --name [name]`"

---

## 1B. COMPLEXITY-DRIVEN TASK DECOMPOSITION

After loading context, read the plan's **Complexity Assessment** (Section 2A).

### Complexity 0-1 (Trivial)
Follow plan steps directly. No formal decomposition needed.

### Complexity 2-3 (Moderate)
Create a task list before coding and execute using the **Test-First Sequential Loop** (see `engineering-workflow.md` §3):

| Task | Est. Lines | Files | Tests | Depends On | Done When |
|------|-----------|-------|-------|------------|-----------|
| [task-name] | ~120 | [file1, file2] | [test file or no-test] | [none / task-X] | [observable condition] |

> **Sizing rule:** If estimated lines for any task exceed 300, sub-decompose before coding. See `engineering-workflow.md` §2.

Execute tasks sequentially: write test assertions from spec FIRST, then implement to pass them.

### Complexity 3+ (Moderate to Complex) — Milestone & Increment Execution
For complexity 3+, use the **Milestone & Increment model** (see `engineering-workflow.md` §2A) with **Milestone Isolation** (see `engineering-workflow.md` §2B):

1. **One milestone per chat session** — do NOT implement multiple milestones in a single chat. Produce a handoff after each milestone (§2B).
2. Read the plan's milestone/increment decomposition and I/O contracts
3. Execute increments one at a time using the **Increment Execution Loop** (see `engineering-workflow.md` §3):
   - For each increment: read I/O contract → write verification → implement (~30-100 lines) → verify → log
   - After all increments in a milestone: run milestone-level integration check
4. Update the plan's **Execution State** (§5B) after each increment — mark status, record actual lines, note verification result
5. If an increment grows beyond ~100 lines during implementation, split it into sub-increments before continuing
6. **Context budget** — if the milestone exceeds ~500 lines of new code, split into sub-milestones (§3B)

Additional constraints for complexity 4-5:
- Each increment MUST be independently verifiable
- Each increment MUST leave the app in a working state
- **Test-First is MANDATORY** for every testable increment
- Read the Bailout Plan (Section 3A) before starting

### Complexity 6 (Structural)
- Decompose into phases; each phase contains milestones
- Each phase gets its own milestone/increment structure
- **Direct mode only:** Checkpoint with user after each phase completes (separate chats). In `/o` orchestrated mode, the Orchestrator manages transitions between phases and milestones.

### Task Logging
For complexity 2+, log task boundaries in the plan's Agent Notes:
```markdown
### Coding Phase Task Log:
- [x] Task 1: [name] — [files touched] — Done: [condition met]
- [x] Task 2: [name] — [files touched] — Done: [condition met]
- [ ] Task 3: [name] — In Progress
```

---

## 2. STATE MANAGEMENT ARCHITECTURE

> These rules exist to prevent the class of bugs caused by fragmented state, stale references, and competing state systems. Apply them to every component and hook.

### A. Single Source of Truth

State that is read or written by more than one component MUST be managed through a single React Context Provider. Independent hook instances (each holding their own `useState`) are **prohibited** for shared state.

```tsx
// ❌ WRONG — each consumer gets its own stale snapshot
function usePreferences() {
  const [prefs, setPrefs] = useState(() => loadFromStorage());
  // Two components calling usePreferences() see different prefs objects
}

// ✅ CORRECT — single provider, all consumers share one state
const PreferencesContext = createContext<PreferencesAPI>(null!);

export function PreferencesProvider({ children }: { children: ReactNode }) {
  const [prefs, setPrefs] = useState(() => loadFromStorage());
  const api = useMemo(() => ({ prefs, update: ... }), [prefs]);
  return (
    <PreferencesContext.Provider value={api}>
      {children}
    </PreferencesContext.Provider>
  );
}

export function usePreferences() {
  return useContext(PreferencesContext);
}
```

**Rules:**
- Shared preferences → single `PreferencesProvider`
- Layout/ordering state → single layout Context
- Any localStorage-backed state → accessed through one Context Provider, never through independent hook instances
- If two hooks manage overlapping domains (e.g., "global layout order" vs "per-page module list"), **consolidate into one**

### B. No Parallel State Systems

Never maintain two state systems that represent the same data. If layout state exists in both a "global order" array and a "per-page modules" map, one of them is redundant and will drift.

```tsx
// ❌ WRONG — dual systems, consumers can read one and write the other
const globalOrder = useLayoutState();      // flat array of all modules
const pageModules = usePageModules(pageId); // per-page module list

// ✅ CORRECT — one canonical system with derived views
const { getModulesForPage, reorderModule } = useModuleSystem();
```

**Rule:** One canonical state system per domain. Derived views are computed from the canonical source, never stored as independent state.

### C. Minimal State Layers

State should flow through **at most two layers**:
1. **Persistence layer** (localStorage, API, backend)
2. **React state** (Context Provider)

Derived data MUST be computed (`useMemo`), not stored as additional state. Avoid chains like:
```
localStorage → useState (hook A) → derived useState (hook B) → component useState
```
Each layer introduces staleness risk.

```tsx
// ❌ WRONG — 4 layers, each can be stale
const rawPrefs = usePreferences();           // Layer 1-2: storage + state
const pageModules = usePageModules(rawPrefs); // Layer 3: derived state
const [localOrder, setLocalOrder] = useState(pageModules); // Layer 4

// ✅ CORRECT — 2 layers with derived computation
const { prefs } = usePreferences();          // Layer 1-2: storage + context
const pageModules = useMemo(                 // Computed, not stored
  () => deriveModulesForPage(prefs, pageId),
  [prefs, pageId]
);
```

### D. Effect Discipline

- **Never suppress** ESLint `exhaustive-deps` warnings. All dependencies must be declared.
- If an effect has more than 3 dependencies, it is doing too much — refactor into smaller effects or derived state.
- **Prefer derived values** (`useMemo`, computed props) over effects that synchronize state.
- Effects that "set state based on other state" are a code smell — replace with `useMemo` or consolidate into a reducer.

```tsx
// ❌ WRONG — effect syncs state from state, suppresses deps
useEffect(() => {
  if (load && useCases.length && moduleIds.length) {
    setDefaultView(useCases, moduleIds);
  }
  // eslint-disable-next-line react-hooks/exhaustive-deps
}, [load]);

// ✅ CORRECT — derived value, no effect needed
const defaultView = useMemo(() => {
  if (!load || !useCases.length || !moduleIds.length) return null;
  return computeDefaultView(useCases, moduleIds);
}, [load, useCases, moduleIds]);
```

### E. Initialization Idempotency

Default/initialization logic MUST check persisted state before applying defaults. The persistence layer is always the tiebreaker.

```tsx
// ❌ WRONG — useRef(false) resets on remount, overrides user's saved state
const didSetDefault = useRef(false);
useEffect(() => {
  if (!didSetDefault.current) {
    didSetDefault.current = true;
    applyDefaults(); // Overwrites user's saved layout on every remount
  }
}, []);

// ✅ CORRECT — check persistence before applying defaults
useEffect(() => {
  const saved = prefs.getLayoutOrder();
  if (!saved || saved.length === 0) {
    applyDefaults();
  }
}, [prefs]);
```

**Rules:**
- Never use `useRef(false)` as a "run once" guard for logic that must survive remounts
- If initialization competes with user customization, **persisted state wins**
- Read from the persistence layer (via Context) to determine if defaults should apply

### F. Context Provider Placement

- Place Context Providers in the **app shell** (e.g., `App.tsx` or layout wrapper), not inside individual pages
- A Provider that wraps a page component loses state on page navigation (component unmount → remount)
- All Providers that hold cross-page state must be ancestors of the router outlet

### G. Render Optimization

> These rules prevent the class of bugs where a single keypress or state change cascades re-renders through the entire component tree. See `engineering-workflow.md` §7A for full rules and examples.

- Wrap child components in `React.memo` when they receive props from a context provider or frequently-updating parent. This includes: list items, accordion panels, table rows, and Portal wrapper components.
- Stabilize event handlers with `useCallback` before passing as props across component boundaries. Inline arrow functions in JSX break `React.memo`.
- Isolate controlled inputs (text fields, textareas, search boxes) into dedicated components to prevent cascading re-renders. The parent form should not re-render on every keypress.
- Never create new objects, arrays, or functions inline in JSX that are passed as props — hoist outside the component or stabilize with `useMemo`/`useCallback`.
- Use conditional rendering (`{show && <Content />}`) instead of CSS `display: none` for collapsed/hidden content. CSS hiding keeps components mounted and in the reconciliation tree.

```tsx
// ❌ WRONG — inline object + inline handler break memoization
<MemoizedChild style={{ padding: 8 }} onClick={() => handleClick(id)} />

// ✅ CORRECT — stable references preserve memoization
const style = useMemo(() => ({ padding: 8 }), []);
const onClick = useCallback(() => handleClick(id), [id]);
<MemoizedChild style={style} onClick={onClick} />
```

### H. Effect Cleanup & Memory Safety

> These rules prevent memory leaks from side effects that outlive their components. See `engineering-workflow.md` §7B for the full cleanup table.

- Every `useEffect` that creates a subscription, event listener, timer, or WebSocket MUST return a cleanup function that tears it down.
- Use `AbortController` for fetch operations; abort in cleanup to prevent state updates on unmounted components.
- Never call `setState` inside an async callback without a mount/abort guard.
- Avoid closures that capture large data structures in long-lived callbacks — extract the minimum needed value.

```tsx
// ❌ WRONG — no cleanup, setState on unmounted component
useEffect(() => {
  fetch(`/api/items/${id}`).then(r => r.json()).then(setItems);
}, [id]);

// ✅ CORRECT — AbortController prevents leak
useEffect(() => {
  const controller = new AbortController();
  fetch(`/api/items/${id}`, { signal: controller.signal })
    .then(r => r.json())
    .then(setItems)
    .catch(err => { if (!controller.signal.aborted) setError(err); });
  return () => controller.abort();
}, [id]);
```

### I. Context Granularity

> These rules prevent the "monolithic context" anti-pattern where every state change re-renders every consumer. See `engineering-workflow.md` §7C for full rules.

- Split contexts by update frequency: high-frequency state (input, typing, scroll) in separate contexts from low-frequency state (preferences, theme, feature flags).
- Always wrap the value passed to `<Context.Provider>` in `useMemo` to prevent spurious consumer re-renders from unstable references.
- Consider state/dispatch separation when both readers and writers consume the same context: components that only dispatch should not re-render when state changes.

### J. Large Data Set Handling

> See `engineering-workflow.md` §7D for thresholds and patterns.

- Use virtualization (e.g., `react-window`, `@tanstack/react-virtual`) for lists/tables with 50+ visible items.
- Wrap list item components in `React.memo`; use stable keys (database IDs, never array index for dynamic lists).
- For data sets over 100 items, implement server-side pagination or virtual scrolling.

### K. Bundle & Load Performance

> See `engineering-workflow.md` §7E for full rules.

- Use `React.lazy()` + `<Suspense>` for route-level code splitting. The main bundle should contain only the shell, router, and shared utilities.
- Import specific exports, not entire libraries; check bundle impact before adding dependencies.
- Use dynamic `import()` for heavy optional features (editors, charts, PDF renderers).
- Import individual icons, not entire icon libraries.

### L. Config & Values Separation

> See `engineering-workflow.md` §8 for full rules, file patterns, and DB-ready design.

- Extract credential schemas, form field definitions, dropdown options, and reusable value objects into `.config.ts` files.
- Components consume typed config interfaces, not inline definitions.
- Feature-specific configs: `src/features/[slug]/[slug].config.ts`. Shared configs: `src/config/` or `src/constants/`.

---

## 3. THE MODULE/PORTAL CONSTRAINT

### A. Use Cue Core Framework
```tsx
import { CueModule, useModuleState } from '@cue/core';

export const MyModule: React.FC = () => {
  const { isExpanded, onToggle } = useModuleState('my-module');
  
  return (
    <CueModule 
      id="my-module"
      label="My Module"
    >
      {/* Module content */}
    </CueModule>
  );
};
```

### B. Register Every Module
```typescript
// cue.config.ts
import { MyModule } from './features/my-module/MyModule';

registerModule({
  id: 'my-module',
  label: 'My Module',
  component: MyModule,
  category: 'workspace',
  defaultOrder: 3,
  metadata: {
    description: 'Module description',
  }
});
```

## 4. COMPONENT LIBRARY & DESIGN SYSTEM RULES

### A. Use Design System Components — No Custom Replacements

When a project uses a designated component library (e.g., a design system, MUI, Chakra), ALWAYS use that library's components for layout and chrome. Do NOT create custom CSS or wrapper components that duplicate what the design system provides.

```tsx
// ✅ CORRECT - Use design system component
import { Container } from '@your-design-system/container';
<Container variant="card">...</Container>

// ❌ WRONG - Custom wrapper replacing an available component
<Flex className="my-app-card">...</Flex>
```

### B. No Modals or Popups

Never use modals, dialogs, or popups for forms, confirmations, or content display.

```tsx
// ❌ WRONG
<Modal open={showForm}><FormContent /></Modal>

// ✅ CORRECT - Inline expansion
{showForm && (
  <motion.div layout><FormContent /></motion.div>
)}
```

**Exception:** System-level alerts (auth failures, critical errors) may use toast notifications.

### C. Accordion Pattern

Content expands in-place. Use proper accordion components for hierarchical content.

```tsx
<Accordion>
  <AccordionItem label="Details">
    <DetailContent />
  </AccordionItem>
</Accordion>
```

### D. Color Theming

Never hardcode colors in components. Always reference centralized constants.

```tsx
// ❌ WRONG
<div className="border-blue-500 text-blue-700">

// ✅ CORRECT
import { SECTION_COLORS } from '@/constants/sectionColors';
<div className={`border-${SECTION_COLORS.create.border}`}>
```

## 5. FILE SIZE THRESHOLDS (Enforced)

### Tiered Thresholds

| File Type | Target | WARN | REJECT | HARD STOP |
|-----------|--------|------|--------|-----------|
| Component (.tsx) | 150–200 | 300 | 500 | 800 |
| Hook (use*.ts) | 80–120 | 200 | 300 | 500 |
| Utility (.utils.ts) | 50–100 | 150 | 250 | 400 |
| Types (.types.ts) | 30–60 | 100 | 200 | 300 |

| Level | Meaning | Action |
|-------|---------|--------|
| **Target** | Ideal range | Aim here |
| **WARN** | Approaching limit | Evaluate extraction points; log warning in task log |
| **REJECT** | Must decompose OR provide written justification | Sub-decompose before continuing; Review Agent rejects without justification |
| **HARD STOP** | Unconditional rejection | Must split before writing any more code; no justification accepted |

### Extraction Playbook (When Approaching WARN)

```
Is there a group of related helper functions?
  → Extract to [Component]Utils.ts

Is there a distinct UI sub-section?
  → Extract to components/[SubComponent].tsx

Is there a data-fetching or transformation concern?
  → Extract to use[Feature]Data.ts

Are there >5 type definitions?
  → Extract to [Feature].types.ts
```

### Per-Task Size Gate
Before writing code for any task, estimate the output lines. If estimated output for the task exceeds 300 lines, sub-decompose into smaller tasks first. After completing a task, record actual line counts in the task log (see `engineering-workflow.md` §5).

## 6. STORY-FIRST DESIGN

**Mandate:** "If you can't see it, it doesn't exist."

Create story BEFORE implementation:
```tsx
// [Module].stories.tsx
import type { Meta, StoryObj } from '@storybook/react';
import { MyModule } from './MyModule';

const meta: Meta<typeof MyModule> = {
  title: 'Modules/[Category]/MyModule',
  component: MyModule,
};

export default meta;

export const Default: Story = {};

export const Empty: Story = {
  args: { items: [] }
};

export const WithItems: Story = {
  args: { items: mockItems }
};

export const Loading: Story = {
  args: { isLoading: true }
};
```

## 7. FILE STRUCTURE

```
src/features/[slug]/
├── [Module].tsx              # Main component (target ~150 lines)
├── [Module].stories.tsx      # Storybook stories
├── [Module].test.ts          # Playwright tests
├── [Module].types.ts         # TypeScript interfaces
├── use[Module].ts            # Business logic hook
└── components/               # Sub-components
    ├── [SubComponent].tsx
    └── [SubComponent].stories.tsx
```

## 8. LAYOUT SUPPORT

If module supports reordering:
```tsx
import { useLayoutState } from '@cue/hooks';

const { handleFocus } = useLayoutState();

const handleExpand = () => {
  handleFocus(moduleId);
  setExpanded(true);
};
```

## 9. CODE QUALITY CHECKLIST

Before handoff, verify:

**Contract Execution (engineering-workflow §3B — Mandatory):**
- [ ] Read the Verification Contract from the plan (`⟨CueActivePlans⟩/[slug].md`)
- [ ] Executed EVERY Command in the contract's Build Verification table
- [ ] Executed EVERY Command in the contract's Required Flows / DOM / API / Toggle tables
- [ ] Wrote actual results (with verifiable output) into the plan's Result column
- [ ] Recorded `Code Agent [ISO timestamp]` in the Executed By column
- [ ] No Result column contains self-assessed claims without tool output evidence

**Milestone Isolation (engineering-workflow §2B — Complexity 3+):**
- [ ] Only one milestone implemented in this chat session
- [ ] Context budget respected (~500 lines max, see §3B)

**State & Architecture:**
- [ ] Complexity score read from plan; rigor level applied
- [ ] Task list created (complexity 2+)
- [ ] Each task independently verifiable (complexity 4+)
- [ ] All files within threshold tiers (§5): no file exceeds REJECT without justification, no file exceeds HARD STOP
- [ ] Shared state uses Context Providers, not independent hook instances
- [ ] No parallel state systems for the same domain
- [ ] No suppressed ESLint dependency warnings in useEffect
- [ ] Initialization logic checks persisted state before applying defaults
- [ ] State flows through at most 2 layers (persistence + React state)
- [ ] Context Providers placed in app shell, not inside pages

**Render Performance (§2G, engineering-workflow §7A):**
- [ ] Controlled inputs isolated to prevent parent re-renders
- [ ] Child components in frequently-updating contexts wrapped with `React.memo`
- [ ] Event handlers passed as props stabilized with `useCallback`
- [ ] No inline object/array/function creation in JSX passed as props to memoized children
- [ ] Collapsed/hidden content uses conditional rendering, not CSS `display: none`

**Memory Safety (§2H, engineering-workflow §7B):**
- [ ] Every `useEffect` with subscriptions/listeners/timers returns a cleanup function
- [ ] Async operations use `AbortController`, aborted in effect cleanup
- [ ] No `setState` in async callbacks without abort/mount guard

**Context & Data (§2I–2J, engineering-workflow §7C–7D):**
- [ ] Contexts split by update frequency (high-frequency separate from low-frequency)
- [ ] Context provider values wrapped in `useMemo`
- [ ] Lists with 50+ items use virtualization; list items wrapped in `React.memo`
- [ ] Stable keys on dynamic lists (no array index)

**Bundle & Computation (§2K, engineering-workflow §7E–7F):**
- [ ] Routes lazy-loaded with `React.lazy` + `Suspense`
- [ ] No full-library imports where tree-shakeable named imports exist
- [ ] High-frequency event handlers (input/scroll/resize) debounced or throttled
- [ ] No expensive computation in render phase without `useMemo`

**Config Extraction (§2L, engineering-workflow §8):**
- [ ] Credential schemas and form field definitions extracted to `.config.ts` files
- [ ] No inline field/credential/option definitions in `.tsx` component files

**Design & UX:**
- [ ] Design system components used (no custom CSS replacements)
- [ ] No modals or popups
- [ ] Colors from centralized constants
- [ ] Story file with all states (Default, Empty, Loading)
- [ ] Module registered in config
- [ ] TypeScript types properly defined

## 9A. BROWSER VERIFICATION PROTOCOL (UI Features — Mandatory)

> **Applies when:** The feature involves UI rendering (components, routes, layouts, styling, user interactions).
> **Skip when:** Backend-only changes, type-only changes, config updates, CLI tools — mark as "N/A — no UI rendering" in the build report.
> **Reference:** `browser-verify` skill (`/path/to/cue-hub/.cursor/skills/browser-verify/SKILL.md`), `engineering-workflow.md` §3A check #5.

### When to Invoke

After Build Verification checks 1–4 pass (type check, lint, tests, dev server running), invoke the `browser-verify` skill.

### Parameters (from the Plan)

Read the implementation plan for:
- **Route:** The feature's primary route (e.g., `/portal/view-edit`)
- **Selectors:** Key DOM elements that must be visible (e.g., `.kcs-details,.search-input`)
- **Expected APIs:** Network calls the feature should make (e.g., `POST /api/v2/jobs,GET /suggest_content_platform_articles`)
- **Actions:** Trigger interactions (e.g., `click:#start-btn,wait:2000`)

If the plan does not specify these, derive them from the feature's I/O contracts and route definitions.

### Self-Correction Loop

```
Run browser-verify
  ├── PASS → Include evidence in handoff (§10)
  └── FAIL → Read failure messages (include remediation hints)
        → Diagnose root cause using screenshots, network log, console errors
        → Apply fix to source code
        → Re-run browser-verify
        → (max 3 iterations → escalate to human)
```

Failure messages from the skill include remediation hints — use them to guide diagnosis rather than guessing.

---

## 10. HANDOFF PROTOCOL

### Plan Auto-Completion (Mandatory — engineering-workflow §5B)
Before producing the handoff block below, UPDATE the active plan file: mark all completed todos/tasks as done. If new tasks were discovered during coding, append them in dependency order. The plan is the single source of truth — handoffs without plan updates are protocol violations.

### Rules Consulted Record
Before handing off, record which rules were active during this coding session. Append to the plan file (`⟨CueActivePlans⟩/[slug].md`) under the existing "Cue Decision Trace" section (or create one if missing):

```markdown
### Coding Phase Rules:
| File | Type | Sections Applied |
|------|------|-----------------|
| `agent-coding.md` | Agent | [list sections used, e.g., § State Management, § No Modals] |
| `design-principles.md` | Standard | [sections referenced] |
| `module-architecture.md` | Standard | [sections referenced] |
| `[knowledge files if any]` | Knowledge | [API maps loaded] |
```

This enables the Review Agent to verify that the Code Agent followed the correct rules.

### File Size Summary (Mandatory)
Report line counts for ALL files created or modified during this coding session:

```markdown
### File Size Summary:
| File | Lines | Threshold | Status |
|------|-------|-----------|--------|
| [Component].tsx | 185 | 200 (Target) | ✅ Within target |
| use[Feature].ts | 142 | 120 (WARN) | ⚠️ WARN — evaluated, no natural split |
| [Feature].types.ts | 45 | 60 (Target) | ✅ Within target |
```

> If any file is in WARN or above, include a brief note explaining why it was not split or what extraction was performed.

### Jira Status Update
Before handing off, check if `⟨CueActivePlans⟩/[slug].md` has a `## Jira Tracking` section. If it does, generate an `update-status` payload:
```json
{
  "action": "update-status",
  "timestamp": "[ISO timestamp]",
  "payload": {
    "issueKey": "[from plan Jira Tracking section]",
    "status": "In Progress",
    "comment": "Code Agent has completed implementation. Handing off to Review Agent."
  }
}
```
Write to `.jira/pending/update-status-[slug]-[timestamp].json`.

### Thin Handoff (Plan Is the Evidence)

> **Architectural Principle:** The handoff is a thin pointer. All verification evidence lives in the plan's Verification Contract (Result column). The Review Agent reads the plan to find results — the handoff does NOT carry evidence.

### Handoff (no user gate)

Do **not** ask the user to confirm the next phase.

- **Orchestrated (`/o`):** Return `=== SUBAGENT RESULT ===` per `agent-shared-lifecycle.md` §12. The Orchestrator spawns Review (or remediation).
- **Direct:** Output the Thin Handoff per `agent-shared-lifecycle.md` §2 (Code/Review pattern) — a copy-paste block only; do not wait for inline confirmation.

---

## 11. SELF-MAINTENANCE PROTOCOL (Mitosis)

> ⚠️ **TOKEN WATCH:** If this file exceeds ~5000 tokens, perform Mitosis.

### Trigger
You are about to add a new rule or receive a system update.

### Evaluation
1. **Check Size:** Will this addition push the file over ~5000 tokens?
2. **Check Scope:** Does this new rule introduce a distinct domain?

### Action (If YES to either)
1. **Create New File:** Generate `agent-coding-[topic].md`
2. **Add Triggers:** Include shortcut like `/code-[topic]` at top of new file
3. **Migrate:** Move the relevant rules to the new file
4. **Register:** IMMEDIATELY update `docs/_ai_system/rule_registry.md`
5. **Announce:** "Performed Mitosis. Created `agent-coding-[topic].md` and registered in rule_registry.md"
