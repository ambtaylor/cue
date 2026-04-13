# Architecture Decision Record: Dynamic Module System

> **Applies To:** React / Angular / Frontend projects (skip for Python / CUE / Backend-only)
> **Referenced By:** `agent-coding.md`, `agent-coding-angular.md`, `agent-review.md`, `agent-review-angular.md`, Supervisor Context Loading (UI work)

---
id: cue-adr-001
date: 2026-02-02
type: Architecture Decision Record (ADR)
tags: [react, ui-architecture, dynamic-layout, personalization]
status: accepted
---

## 1. Problem Statement

Modern UIs need to support:
1. **Modularity:** Sections are independent, self-contained instances
2. **Focus Reordering:** Interacting with a module uses **portal focus-to-top** behavior (the active module moves to the focus position)
3. **Persistence:** User layout preferences survive sessions
4. **Portability:** Modules can move between pages or navigation positions
5. **Decoupling:** High-level organization separate from low-level capabilities

---

## 2. Decision

Implement the **Component Registry Pattern** with **portal focus-to-top layout** behavior.

---

## 3. Technical Architecture

### A. The Component Registry Pattern

Decouple string identifiers (saved in preferences) from React components:

```typescript
// src/_cue_core/registry/moduleRegistry.ts

import { ComponentType } from 'react';

export interface ModuleDefinition {
  id: string;
  label: string;
  component: ComponentType;
  icon?: ComponentType;
  category: 'workspace' | 'tools' | 'settings' | 'operations';
  defaultOrder: number;
  metadata?: {
    description?: string;
    helpContent?: string;
    requiredPermissions?: string[];
  };
}

export const MODULE_REGISTRY: Map<string, ModuleDefinition> = new Map();

export function registerModule(definition: ModuleDefinition): void {
  MODULE_REGISTRY.set(definition.id, definition);
}

export function getModule(id: string): ModuleDefinition | undefined {
  return MODULE_REGISTRY.get(id);
}

export function getAllModules(): ModuleDefinition[] {
  return Array.from(MODULE_REGISTRY.values());
}
```

### B. Layout State Management

Track ordered array of module instances:

```typescript
// src/_cue_core/hooks/useLayoutState.ts

interface LayoutState {
  order: string[];           // Module IDs in display order
  collapsed: Set<string>;    // Which modules are collapsed
  focusedModule: string | null;
}

interface UserPreferences {
  dynamicReorder: boolean;   // Enable portal focus-to-top reordering
  viewDensity: 'comfortable' | 'compact' | 'dense';
  layoutOrder: string[];     // Persisted order
  theme: 'light' | 'dark' | 'system';
}
```

### C. Portal Focus-to-Top Logic

When user expands a section, hoist it to position 0:

```typescript
const handleFocus = (moduleId: string) => {
  if (!userPreferences.dynamicReorder) return;

  setLayout((prevLayout) => {
    const itemIndex = prevLayout.order.findIndex(id => id === moduleId);
    if (itemIndex <= 0) return prevLayout; // Already at top

    const newOrder = [...prevLayout.order];
    newOrder.splice(itemIndex, 1);  // Remove from current spot
    newOrder.unshift(moduleId);     // Add to top
    
    return { ...prevLayout, order: newOrder };
  });
};
```

### D. Persistence Strategy

Store preferences in localStorage (or backend API):

```typescript
// src/_cue_core/hooks/usePreferences.ts

const STORAGE_KEY = 'cue_user_preferences_v1';

interface StoredPreferences {
  version: number;
  preferences: UserPreferences;
  lastUpdated: string;
}

export function savePreferences(prefs: UserPreferences): void {
  const stored: StoredPreferences = {
    version: 1,
    preferences: prefs,
    lastUpdated: new Date().toISOString(),
  };
  
  // Local storage (immediate)
  localStorage.setItem(STORAGE_KEY, JSON.stringify(stored));
  
  // Backend sync (optional, async)
  if (window.CUE_CONFIG?.backendSync) {
    syncToBackend(stored);
  }
}

export function loadPreferences(): UserPreferences | null {
  try {
    const stored = localStorage.getItem(STORAGE_KEY);
    if (!stored) return null;
    
    const parsed: StoredPreferences = JSON.parse(stored);
    return parsed.preferences;
  } catch {
    return null;
  }
}
```

---

## 4. Module Portability

Modules can be rendered in different contexts:

### A. Page Layouts

```tsx
// Home page - shows workspace modules
<CueDynamicLayout category="workspace" />

// Tools page - shows tool modules  
<CueDynamicLayout category="tools" />
```

### B. Navigation Modes

```typescript
interface NavigationConfig {
  mode: 'accordion' | 'tabs' | 'pages';
  
  // Accordion: All modules on one page, expand/collapse
  // Tabs: Modules as horizontal tabs
  // Pages: Each module is its own route in left nav
}
```

### C. Module-to-Page Promotion

Users can "pin" a module to left navigation:

```typescript
interface PinnedModule {
  moduleId: string;
  navPosition: number;
  isPage: boolean; // true = separate page, false = accordion
}
```

---

## 5. Schema Definition

### User Preferences Schema (for Backend/LocalStorage)

```typescript
interface AdeUserSchema {
  version: number;
  userId?: string;
  
  layout: {
    order: string[];                    // Module display order
    pinned: PinnedModule[];             // Modules pinned to nav
    collapsed: string[];                // Default collapsed modules
  };
  
  preferences: {
    dynamicReorder: boolean;            // Portal focus-to-top reordering
    viewDensity: ViewDensity;           // comfortable/compact/dense
    theme: 'light' | 'dark' | 'system';
    animationsEnabled: boolean;
    keyboardShortcutsEnabled: boolean;
  };
  
  tour: {
    hasCompletedOnboarding: boolean;
    dismissedTips: string[];
  };
  
  metadata: {
    createdAt: string;
    updatedAt: string;
    schemaVersion: number;
  };
}
```

---

## 6. Animation Strategy

Use Framer Motion for smooth reordering:

```tsx
import { AnimatePresence, motion, Reorder } from 'framer-motion';

<Reorder.Group axis="y" values={layout.order} onReorder={setOrder}>
  {layout.order.map((moduleId) => {
    const module = getModule(moduleId);
    if (!module) return null;
    
    return (
      <Reorder.Item key={moduleId} value={moduleId}>
        <motion.div layout transition={{ duration: 0.3 }}>
          <CueModule definition={module} />
        </motion.div>
      </Reorder.Item>
    );
  })}
</Reorder.Group>
```

---

## 7. Consequences

### Pros
- Users customize UI to their workflow
- Modules are truly independent and reusable
- Supports future features (drag-drop, multi-page)
- Clean separation of concerns
- Preferences survive across sessions

### Cons
- More complex than static layout
- Animation can cause performance issues if misused (see Performance subsection below)
- Need to handle edge cases (deleted modules in saved order)
- Backend sync requires API endpoint

### Performance Considerations

> **Reference:** `engineering-workflow.md` §7 for the full React Performance Standard.

**Module Memoization:** Modules rendered via the Component Registry MUST be wrapped in `React.memo` to prevent re-renders when sibling modules change state. When one module expands or updates its internal state, other modules in the layout should not re-render.

```tsx
// ✅ CORRECT — each module is memoized, siblings don't re-render
const MemoizedModule = React.memo(function ModuleWrapper({ definition }: { definition: ModuleDefinition }) {
  const Module = definition.component;
  return <Module />;
});

// In the layout renderer:
{layout.order.map(moduleId => {
  const module = getModule(moduleId);
  if (!module) return null;
  return (
    <Reorder.Item key={moduleId} value={moduleId}>
      <MemoizedModule definition={module} />
    </Reorder.Item>
  );
})}
```

**Stable Keys and Callbacks:** The `Reorder.Item` wrapper should use stable keys (module IDs, not array indices). Callbacks passed from the layout system to module components (e.g., `onFocus`, `onToggle`) MUST be stabilized with `useCallback` so they don't break the module's `React.memo` boundary.

**Layout Virtualization:** For layouts rendering more than ~10 modules simultaneously, consider virtualizing the module list so off-screen modules are not mounted. This is especially relevant when modules contain complex content (tables, forms, charts).

**Conditional Content Rendering:** Collapsed modules should render only their header/chrome. The module body should use conditional rendering (`{isExpanded && <Body />}`), not CSS hiding, to avoid keeping complex content in the reconciliation tree when not visible.

---

## 8. Implementation Checklist

### Core System
- [ ] Module Registry with registration API
- [ ] Layout state hook with reorder logic
- [ ] Preferences persistence (localStorage)
- [ ] Animation system (Framer Motion)

### Module Features
- [ ] Each module self-contained
- [ ] Module metadata (help, description)
- [ ] Module-level collapse state
- [ ] Module category assignment

### User Controls
- [ ] Settings panel for preferences
- [ ] Drag-and-drop reorder (optional)
- [ ] Reset to default layout
- [ ] Pin module to navigation

### Backend Integration (Optional)
- [ ] API endpoint for preferences sync
- [ ] Conflict resolution strategy
- [ ] Schema versioning and migration

---

## 9. References

- Notion: Expandable blocks, single-page experience
- Linear: Minimal design with keyboard navigation
- Vercel: Card-based expandable layout
- Airtable: Multiple views, user density preferences
- Stripe: Accordion transaction details
