# Cue Design Principles

> **Applies To:** React / Angular / Frontend projects (skip for Python / CUE / Backend-only)
> **Referenced By:** `agent-coding.md`, `agent-coding-angular.md`, `agent-review.md`, `agent-review-angular.md`, Supervisor Context Loading (UI work)
> **SYSTEM ROLE:** Core UX/UI design rules that all Agents must follow in **any frontend project that uses Cue** (not tied to a single app).
> **Philosophy:** "Code is Design" - Playwright validates visual design, not external tools.

---

## 0. Use Design System Components — No Custom Replacements

> **When a project uses a designated component library (e.g. your design system, MUI, Chakra), Agents MUST use that library's components for layout and chrome. Do NOT create custom CSS or custom wrapper components that duplicate what the design system provides.**

- **Creating or adding an element:** The first step is to find the design-system component that matches (e.g. Container, Card, Panel, Button). Use it. Only if no component exists may you use native HTML and project-specific CSS.
- **Containers, cards, action bars, panels:** Use the library's container/card/panel component, not a custom `<div>` + custom class that replicates the same look.
- **Spec, Code, and Review agents:** When implementing or reviewing UI, verify that design-system components are used where applicable; flag custom wrappers or custom CSS that replace an available library component.

```tsx
// ✅ CORRECT - Use design system component (e.g. Container from your design system)
import { Container } from '@your-design-system/container';
<Container variant="card">...</Container>

// ❌ WRONG - Custom wrapper + custom CSS instead of design system
<Flex className="my-app-card">...</Flex>  // PROHIBITED when Container exists
```

- **Project-specific overrides:** Design principles in the project (e.g. `docs/_ai_system/standards/design-principles.md`) may restrict which library is allowed (e.g. "your design system only") and reinforce this rule; follow those first.

### Icon Libraries

- **Allowed:** `@your-design-system/icons` (Phosphor-based), Phosphor icons directly (`@phosphor-icons/react`), and the `<Icon>` component from `@your-design-system/nav`
- **Forbidden:** `lucide-react`, Font Awesome, Hero Icons, or any other icon library outside your design system / Phosphor. If found in `package.json`, remove it.
- **Nav icons are restricted:** The `<Icon>` from `@your-design-system/nav` only accepts a fixed set of ~98 kinds (see `docs/projects/example-frontend/knowledge/your-design-system-nav-icons.md`). Do NOT use `@your-design-system/icons` names or Phosphor names in `<Nav.Item icon="...">` — they are different sets.
- **Never cast icon kinds with `as any`** — if TypeScript rejects an icon name, it is not valid for that component. Look up the correct kind from the knowledge file or choose a different valid kind.
- **General page content** (buttons, cards, tables, headings) should use `@your-design-system/icons` or Phosphor imports — not the nav `Icon` component.

### Design system MCP (`@your-design-system/mcp`)

When your design system's MCP server (`@your-design-system/mcp`) is enabled, agents SHOULD use it to validate component names, package imports, and non-obvious props before asserting design-system API details in code or review. If the MCP is unavailable or returns an error, fall back to `node_modules` TypeScript types and project knowledge files. The MCP does **not** replace Cue UX standards (accordion-first portals, no modals, portal model, progressive disclosure) in Cue rules and the rest of this document.

---

## Core Principle: Accordion-First, Portal-Based Architecture

The foundational interaction pattern is the **Portal Model**:
- Each section is a self-contained **Portal** to detailed functionality
- Portals expand/collapse in-place without page navigation
- Users stay anchored in their workspace while accessing deep features

### Portal Terminology (Canonical)

> **CRITICAL:** In Cue, the collapse/accordion sections are always called **Portals**. Use this term in specs, tickets, and agent instructions. Portal **names and count are app-specific** (e.g. one app might have Create, Manage, Ingest; another might have Search, Templates, Settings).

- **Portal** = A top-level collapsible section that acts as a "door" to a focused area of functionality (forms, lists, tools). One Portal per concern; the concerns and labels are defined by each project that uses Cue.
- **Do not** use generic terms like "collapse component section," "accordion section," or "panel" when referring to these top-level sections—use **Portal**.

**Example phrasing for specs and prompts:**
- ✅ "Create a new **portal** that shows a list of search results and actions such as View to load one of these results into the editor."
- ✅ "Add a Portal for 'Templates' with a table and Edit/Delete actions."
- ❌ "Add a collapse section for search results…" (use "Portal" instead)

---

## 1. Hierarchical Accordion Structure

All content uses a 4-level nested accordion hierarchy:

```
Level 1: Portals (app-defined, e.g. Search, Templates, …)
  └─ Level 2: Section Content (Forms, Tables, Tools)
       └─ Level 3: Expandable Rows (Table rows, list items)
            └─ Level 4: Inline Details (Actions, sub-forms)
```

### Implementation Rules:
- Level 1 accordions use `size="lg"` for visual prominence
- Level 2+ accordions use default sizing
- Each level has consistent expand/collapse indicators
- Only ONE Level 1 Portal open at a time (default behavior)

---

## 2. NO MODALS / NO POPUPS

> **CRITICAL RULE:** Never use modals, dialogs, or popups for options, forms, confirmations, or content display.

### Why:
- Modals break user flow and context
- Inline expansion keeps users anchored
- Progressive disclosure > modal interruption

### Instead:
- **Forms:** Expand inline below the trigger element
- **Confirmations:** Use inline confirmation with undo option
- **Options:** Expand as accordion content
- **Details:** Show in expandable rows

### Exception:
- System-level alerts (auth failures, critical errors) may use toast notifications

---

## 3. Progressive Disclosure Pattern

Features are enabled only when prerequisites are met. For **what to present and when** (content depth tiers, enable conditions, summary vs detail), follow **UX Behavior Standards:** load `docs/_ai_system/standards/ux-behavior.md`.

### Visual States:
```tsx
// Disabled state (prerequisites not met)
<Button disabled opacity={0.5}>
  <span className="text-muted">Run Analysis</span>
  <Tooltip>Complete setup first</Tooltip>
</Button>

// Enabled state (ready to use)
<Button>Run Analysis</Button>
```

### Implementation:
- Disabled elements use reduced opacity (0.5)
- Helper text explains what's needed
- Visual flow indicators show sequence
- Enable immediately when conditions met

---

## 4. Portal Interaction Model

Each Portal is a self-contained module to detailed content without page navigation.

### Benefits:
- Access deep functionality in-place
- Stay anchored in primary workspace
- No context loss from page transitions
- Self-evident order of operations

### Portals Are Modular and User-Reorderable

- Portals are **modular**: each can be added, removed, or reordered independently. Which Portals exist is **defined by each project** that uses Cue.
- Users may **reorder Portals** in the UI (e.g. drag-and-drop or move up/down). Their **preferred order is persisted** in the user preference schema.
- When the user reorders Portals, the new order is stored and restored on next visit. See **User preference schema (portal order)** below.

### Structure:
```tsx
<CueModule id="search" label="Search">
  {/* Level 2: Forms, tools; id and label are project-specific */}
  <CueSection label="Filters">
    {/* Level 3: Fields, controls */}
  </CueSection>
</CueModule>
```

### User Preference Schema (Portal Order)

Preferred Portal order is stored in a small user-preference payload. Any project using Cue MUST support this schema (or a superset):

```ts
// Portal layout preferences (subset of UserPreferences)
interface PortalLayoutPreferences {
  /** Ordered list of Portal IDs, app-defined (e.g. ["search", "templates", "settings"]). Defines display order. */
  portalOrder: string[];
  /** If true, interacting with a Portal can move it to focus (dynamic reorder). */
  dynamicReorder?: boolean;
}
```

- **portalOrder** (or **layoutOrder** in code): Array of Portal IDs (project-defined) in the order the user wants them. New Portals append to default order if not present.
- **dynamicReorder**: Optional; when true, expanding/focusing a Portal may animate it to the top and persist the new order (focus reordering).
- Store with other user preferences (e.g. `cue_user_preferences_v1`). Merge with defaults so new Portals appear for users who haven’t set order yet.

---

## 5. Color-Coded Section Theming

Each major Portal can have a distinct color identity defined in centralized constants. Keys are **project-specific** (one project might use `create`, `manage`, `ingest`; another might use `search`, `templates`).

### Pattern:
```tsx
// src/constants/sectionColors.ts — keys match Portal IDs for this project
export const SECTION_COLORS: Record<string, { border: string; text: string; bg: string }> = {
  search: { border: 'blue-500', text: 'blue-700', bg: 'blue-50' },
  templates: { border: 'green-500', text: 'green-700', bg: 'green-50' },
  settings: { border: 'purple-500', text: 'purple-700', bg: 'purple-50' },
};
```

### Rules:
- Border + text color always paired
- Background uses 50-shade of primary
- Never hardcode colors in components
- Always reference centralized constants

---

## 6. Compact & Dense Design

Prioritize information density while maintaining scannability.

### Spacing Guidelines:
| Element | Guideline |
|---------|-----------|
| Padding | `py-2` to `py-3` (not `py-4+`) |
| Gaps | `gap-4` preferred over `gap-8+` |
| Font sizes | `p3`, `p4` for body; reserve `h3+` for major headings |
| Icons | `12px-16px` inline; `20px+` only for primary indicators |
| Buttons | `size="sm"` for toolbars and actions |

### Density Toggle:
Users can choose their preferred density:
```tsx
type ViewDensity = 'comfortable' | 'compact' | 'dense';
```

---

## 7. Table Rows as Accordions

Table rows expand to show details, actions, and sub-content.

### Pattern:
```
┌──────────────────────────────────────────────────────────┐
│ Name          │ Status   │ Actions     │ [▶ Expand]     │
├──────────────────────────────────────────────────────────┤
│ My Use Case   │ ● Active │ Edit Delete │ [▼]            │
│ ┌────────────────────────────────────────────────────┐   │
│ │ Details Panel (expanded)                           │   │
│ │ • Created: Jan 28, 2026                           │   │
│ │ • Documents: 47                                    │   │
│ │ [Configure] [View Logs] [Delete]                  │   │
│ └────────────────────────────────────────────────────┘   │
└──────────────────────────────────────────────────────────┘
```

---

## 8. State Indication

All stateful elements show clear visual indicators.

### Status Patterns:
| State | Visual |
|-------|--------|
| Active/Success | `●` Green dot + "Active" text |
| Warning/Pending | `●` Yellow dot + "Pending" text |
| Error/Failed | `●` Red dot + "Error" text |
| Disabled/Inactive | `○` Gray outline + "Inactive" text |

### Tags & Badges:
- Use badges for counts: `<Badge>12 items</Badge>`
- Use tags for categories: `<Tag color="blue">TypeScript</Tag>`
- Position consistently (usually right-aligned in rows)

---

## 9. Form Layout Patterns

### Horizontal Layout (Default):
```
┌─────────────────────────────────────────────────────────┐
│ Label *                    │ Select Option          [▾] │
│ Helper text here           │                            │
└─────────────────────────────────────────────────────────┘
```

### Vertical Layout (Long forms):
```
┌─────────────────────────────────────────────────────────┐
│ Label *                                                 │
│ ┌─────────────────────────────────────────────────────┐ │
│ │ Input field                                         │ │
│ └─────────────────────────────────────────────────────┘ │
│ Helper text here                                        │
└─────────────────────────────────────────────────────────┘
```

### Rules:
- Required fields marked with `*`
- Helper text below inputs
- Error messages replace helper text (red)
- Submit buttons right-aligned

---

## 10. Whitespace as Feature

> **Design Truth:** "White space is not wasted space"

### Why Whitespace Matters:
- Increases comprehension by ~20%
- Creates premium, professional feel
- Reduces visual fatigue
- Improves scanability

### Guidelines:
- Don't fill space just because you can
- Group related items with proximity
- Separate sections with generous margins
- Let content breathe

---

## 11. Focus reordering

When users interact with a Portal, it can move to the focus position.

### Behavior:
1. User expands/interacts with a Portal
2. Portal animates to top of layout
3. Previous top Portal animates down
4. Portal order persists to user preferences (see **User Preference Schema (Portal Order)** in §4)

### User Control:
Use the same schema as in §4: `portalOrder` (or `layoutOrder`) holds **Portal IDs** (project-defined) in display order; `dynamicReorder` enables/disables focus reordering behavior.

---

## 12. Section Progress Indicators

Show completion state for multi-step sections.

### Pattern:
```
┌─────────────────────────────────────────────────────────┐
│ Setup Progress                                    60%   │
│ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━     │
│                                                         │
│ ✅ Step 1: Created                                      │
│ ✅ Step 2: Configured                                   │
│ ⏳ Step 3: Processing...                                │
│ ○ Step 4: Ready to use                                 │
└─────────────────────────────────────────────────────────┘
```

### Rules:
- Show progress only for multi-step flows
- Don't force linear progression (allow skipping)
- Use icons: ✅ complete, ⏳ in-progress, ○ pending

---

## 13. Performance-Aware UI Patterns

> **Reference:** `engineering-workflow.md` §7 for detailed rules and code examples.

### Portal Isolation
Each Portal MUST be wrapped in `React.memo`. Expanding one Portal MUST NOT trigger re-render of sibling Portals. The layout container renders Portal wrappers; each wrapper is memoized so only the expanded Portal's content re-renders.

### Input Field Isolation
Form inputs that fire `onChange` on every keypress MUST be isolated components. The parent form/portal should only re-render on blur/submit, not on every character typed. Search inputs that trigger filtering or data fetching MUST be debounced (150–300ms).

### Accordion Render Scope
Only the expanded accordion content should mount/render. Collapsed accordion bodies MUST NOT be in the render tree. Use conditional rendering (`{isExpanded && <Content />}`), not CSS `display: none` or `visibility: hidden`. CSS hiding keeps components mounted, participating in reconciliation, and holding memory.

### Table & List Virtualization
Tables and lists expected to display more than ~50 rows MUST use virtual scrolling or server-side pagination. The design should account for this from the start — adding virtualization retroactively requires significant refactoring. Every list item component MUST be wrapped in `React.memo`.

### Loading States for Lazy Content
Lazy-loaded routes and dynamically imported features MUST have a visible loading/skeleton state via `<Suspense fallback={...}>`. Users should never see a blank screen during chunk loading.

### Debounced Interactions
Any user interaction that triggers expensive operations (search, filter, data fetch) MUST have a debounce or throttle layer. Raw event handlers on text inputs can fire 30–60 times per second and overwhelm the render pipeline.

---

## Design Review Checklist

All implementations must pass these checks:

**Layout & UX:**
- [ ] No modals or popups used
- [ ] Accordion pattern followed (Portals at Level 1)
- [ ] Colors from centralized constants
- [ ] Spacing within guidelines
- [ ] Progressive disclosure implemented (see ux-behavior.md)
- [ ] States clearly indicated
- [ ] Portal model maintained; "Portal" terminology used
- [ ] Whitespace preserved
- [ ] Density toggle supported (if table)
- [ ] Portal order persisted when user reorders (portalOrder/layoutOrder)
- [ ] Icons from `@your-design-system/icons` or Phosphor only — no Lucide, Font Awesome, or Hero Icons
- [ ] Nav sidebar icons use only valid `NavIconsKind` values (see knowledge file)
- [ ] No `as any` casts on icon kind props

**Performance (§13, engineering-workflow §7):**
- [ ] Portals wrapped in `React.memo` (sibling isolation)
- [ ] Form inputs isolated from parent re-render cycle
- [ ] Search inputs debounced (150–300ms)
- [ ] Collapsed accordion content not mounted (conditional render, not CSS hide)
- [ ] Tables/lists with 50+ rows use virtualization or pagination
- [ ] Lazy-loaded routes have loading/skeleton fallback via `<Suspense>`
