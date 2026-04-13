# React Performance Standard

> **Applies To:** React / TypeScript / Frontend projects
> **Referenced By:** `agent-coding.md`, `agent-review.md`, `cue-react-performance.mdc`
> **Purpose:** Prevent performance degradation at scale with hard gates for render efficiency, memory safety, context architecture, data rendering, bundle size, and main-thread responsiveness.

---

## 1. Render Optimization (Re-render Prevention)

**Render Boundary Principle:** Every component that receives props from a parent context or state provider MUST be evaluated for memoization. The expanded child should re-render, not the entire tree.

**Controlled Input Isolation:** Form fields that trigger `onChange` on every keypress MUST be isolated in their own component (or use `useCallback` + `React.memo`) so that typing does not propagate re-renders up or sideways through the tree. Search inputs that trigger data fetching or expensive filtering MUST be debounced (150–300ms).

```tsx
// BAD — typing re-renders the entire parent and all siblings
function ManagePanel() {
  const [name, setName] = useState('');
  return (
    <div>
      <input value={name} onChange={e => setName(e.target.value)} />
      <ExpensiveSiblingA />
      <ExpensiveSiblingB />
    </div>
  );
}

// GOOD — input isolated, siblings unaffected
const NameInput = React.memo(function NameInput({ value, onChange }: Props) {
  return <input value={value} onChange={onChange} />;
});

function ManagePanel() {
  const [name, setName] = useState('');
  const handleChange = useCallback((e: ChangeEvent<HTMLInputElement>) => {
    setName(e.target.value);
  }, []);
  return (
    <div>
      <NameInput value={name} onChange={handleChange} />
      <ExpensiveSiblingA />
      <ExpensiveSiblingB />
    </div>
  );
}
```

**Memoization Discipline:**
- `React.memo()` — wrap child components that receive props from a parent that re-renders frequently (list items, accordion panels, table rows, portal wrappers)
- `useCallback()` — stabilize event handlers passed as props across component boundaries
- `useMemo()` — for derived/computed data

**Reference Stability:** Never create new objects, arrays, or inline arrow functions in JSX that are passed as props to memoized children. These break `React.memo` because they fail referential equality on every render.

```tsx
// BAD — new object on every render breaks React.memo on Child
<Child style={{ padding: 8 }} onClick={() => handleClick(id)} />

// GOOD — stable references
const style = useMemo(() => ({ padding: 8 }), []);
const handleClick = useCallback(() => doSomething(id), [id]);
<Child style={style} onClick={handleClick} />
```

**Conditional Rendering over CSS Hiding:** Use conditional rendering (`{isOpen && <Content />}`) instead of `display: none` or `visibility: hidden` for collapsed/hidden content. CSS hiding keeps components mounted and in the reconciliation tree.

**Re-render Scope Rule:** When a Portal/module expands, only the expanded content should re-render. Sibling portals and parent layout containers MUST NOT re-render. Enforce via `React.memo` on portal wrapper components.

---

## 2. Memory Leak Prevention

**Effect Cleanup Discipline:** Every `useEffect` that creates a subscription, event listener, timer, WebSocket connection, or AbortController MUST return a cleanup function that tears it down.

| Side Effect | Setup | Required Cleanup |
|-------------|-------|-----------------|
| Event listener | `addEventListener(...)` | `removeEventListener(...)` |
| Timer | `setTimeout` / `setInterval` | `clearTimeout` / `clearInterval` |
| WebSocket | `new WebSocket(url)` | `.close()` in cleanup |
| Subscription | `.subscribe(...)` | `.unsubscribe()` in cleanup |
| Fetch/async | `fetch(url, { signal })` | `controller.abort()` in cleanup |

```tsx
// AbortController prevents setState on unmounted component
useEffect(() => {
  const controller = new AbortController();
  fetchData(id, { signal: controller.signal })
    .then(data => setResult(data))
    .catch(err => {
      if (!controller.signal.aborted) setError(err);
    });
  return () => controller.abort();
}, [id]);
```

**Stale Closure Guard:** Never call `setState` inside an async callback without first verifying the component is still mounted. Prefer the `AbortController` pattern (abort in cleanup) over `useRef(isMounted)`.

**Closure Capture Warning:** Avoid closures that capture large data structures (arrays, maps, DOM node trees) in long-lived callbacks (timers, event listeners). Extract the minimum needed value before the closure boundary.

**Ref Cleanup:** DOM refs attached to elements that may unmount (conditional rendering, portals) must be cleaned up. Use callback refs when attaching imperative listeners to ref targets.

---

## 3. Context Architecture at Scale

**Context Splitting by Update Frequency:** Do NOT put all application state into a single monolithic context. Split contexts so that high-frequency state changes (form input, typing indicators, scroll position) are in separate contexts from low-frequency state (user preferences, theme, feature flags). A notification badge update should not re-render components that only read theme data.

```tsx
// BAD — monolithic context, typing in search re-renders theme consumers
const AppContext = createContext<{
  theme: Theme;
  searchQuery: string;
  notifications: Notification[];
  setSearchQuery: (q: string) => void;
}>(null!);

// GOOD — split by update frequency
const ThemeContext = createContext<Theme>(null!);           // rarely changes
const SearchContext = createContext<SearchState>(null!);    // changes on every keypress
const NotificationContext = createContext<NotifState>(null!); // changes occasionally
```

**State/Dispatch Separation:** When a context provides both state and dispatch/actions, consider splitting into two contexts: a `StateContext` (read) and a `DispatchContext` (write). Components that only call actions (e.g., a "Save" button) should not re-render when the state they write to changes.

**Context Value Stability:** Always wrap the value passed to `<Context.Provider>` in `useMemo`. Inline objects (`value={{ foo, bar }}`) create a new reference on every render, causing all consumers to re-render even when the underlying data has not changed.

```tsx
// BAD — new object on every render
<MyContext.Provider value={{ items, addItem, removeItem }}>

// GOOD — stable reference
const contextValue = useMemo(() => ({ items, addItem, removeItem }), [items, addItem, removeItem]);
<MyContext.Provider value={contextValue}>
```

**Selective Consumption:** If a context holds multiple fields and a consumer only needs one, extract a selector pattern or split the context. The entire consumer tree re-renders when any field in the context changes.

---

## 4. Large List & Data Set Rendering

**Virtualization Threshold:** Lists or tables rendering more than ~50 visible items at once MUST use virtualization (e.g., `react-window`, `@tanstack/react-virtual`, or equivalent). Rendering 500+ DOM nodes for a scrollable list is a performance bug.

**Pagination vs. Infinite Scroll:** For data sets over 100 items, implement either server-side pagination or virtual scrolling. Never render the entire data set into the DOM at once.

**List Item Memoization:** Every list item component MUST be wrapped in `React.memo`. List re-renders (from sorting, filtering, or appending) should only affect changed items, not the entire list.

**Stable Keys:** Use stable, unique identifiers as `key` props (e.g., database IDs). Never use array index as key for lists that can be reordered, filtered, or have items inserted/removed.

```tsx
// BAD — index keys cause incorrect reconciliation on reorder
{items.map((item, index) => <ItemRow key={index} item={item} />)}

// GOOD — stable ID keys
{items.map(item => <ItemRow key={item.id} item={item} />)}
```

---

## 5. Bundle Size & Code Splitting

**Route-Level Splitting:** Each top-level route/page MUST use `React.lazy()` + `<Suspense>` to defer loading until navigated to. The main bundle should contain only the shell, router, and shared utilities.

```tsx
const ManagePage = lazy(() => import('./pages/ManagePage'));
const CreatePage = lazy(() => import('./pages/CreatePage'));

<Suspense fallback={<PageSkeleton />}>
  <Routes>
    <Route path="/manage" element={<ManagePage />} />
    <Route path="/create" element={<CreatePage />} />
  </Routes>
</Suspense>
```

**Heavy Dependency Awareness:** Before adding a new dependency, check its bundle size impact. Prefer:
- Tree-shakeable imports (`import { specific } from 'lib'`) over namespace imports (`import * as lib`)
- Lightweight alternatives (e.g., `date-fns` over `moment`, `clsx` over `classnames`)
- Native browser APIs over polyfill libraries where browser support is sufficient

**Dynamic Import for Heavy Features:** Features that include heavy libraries (code editors, chart libraries, PDF renderers) MUST use dynamic `import()` so the library is not included in the main bundle.

**Icon Import Discipline:** Import individual icons, not entire icon libraries.
```tsx
// BAD — pulls entire library into bundle
import * as Icons from '@phosphor-icons/react';

// GOOD — tree-shakeable named import
import { MagnifyingGlass } from '@phosphor-icons/react';
```

---

## 6. Main Thread & Computation

**No Expensive Work in Render:** Functions called during the render phase (including those inline in JSX) MUST NOT perform expensive operations: parsing large JSON, complex data transformations, deep cloning, or regex over large strings. Move these to `useMemo` with appropriate dependencies, or compute once outside the component.

**Debounce/Throttle High-Frequency Events:** Event handlers for `onChange` (text input driving filter/search), `onScroll`, `onResize`, and `onMouseMove` MUST be debounced or throttled when they trigger state updates or expensive operations.

| Event | Recommended Delay | Technique |
|-------|-------------------|-----------|
| Text input → filter/search | 150–300ms | Debounce |
| Text input → local state only | No delay needed | Direct setState (but isolate component) |
| Scroll/resize | 100ms | Throttle |
| Mouse move (tracking) | 50–100ms | Throttle |

**Web Worker Offload** (complexity 4+ only): For computations exceeding ~50ms (large data transformations, search indexing, CSV parsing), move work to a Web Worker to keep the main thread responsive.

**Interaction to Next Paint (INP):** State updates triggered by user interaction (click, keypress) should resolve to a visible UI change within 200ms. If a handler requires an async operation before showing feedback, show an optimistic or loading state immediately, then reconcile when the operation completes.

---

## 7. Config & Values Extraction

> **Purpose:** Ensure data definitions are reusable, importable, and DB-ready by separating them from rendering logic.

### Principle

Data definitions (field schemas, credential shapes, dropdown options, form configurations, default values) MUST be separated from rendering logic. Components import configs; they do not define them inline.

### Extraction Triggers

Extract to a config or constants file when ANY of the following apply:
- Credential or connection schemas used by more than one component
- Form field definitions (labels, types, validation rules, placeholders) that could be reused or stored in a DB
- Static option lists, enum mappings, status definitions
- Default values or initial state shapes
- Any typed object that describes "what fields exist" rather than "how to render"

### File Patterns

| Scope | Location | Contents |
|-------|----------|----------|
| Feature-specific config | `src/features/[slug]/[slug].config.ts` | Field definitions, credential schemas, form configs for this feature |
| Shared constants | `src/constants/` | Colors, labels, enum maps, status definitions used across features |
| Shared config | `src/config/` | Runtime-variable configs that could come from a DB or API |

These files export typed objects/arrays. No JSX.

```tsx
// BAD — credential shape defined inline in component
function CredentialForm() {
  const fields = [
    { name: 'apiKey', label: 'API Key', type: 'password', required: true },
    { name: 'endpoint', label: 'Endpoint URL', type: 'url', required: true },
  ];
  return <DynamicForm fields={fields} />;
}

// GOOD — config extracted, importable by any component
// manage-usecase.config.ts
export const CREDENTIAL_FIELDS: FieldDefinition[] = [
  { name: 'apiKey', label: 'API Key', type: 'password', required: true },
  { name: 'endpoint', label: 'Endpoint URL', type: 'url', required: true },
];

// CredentialForm.tsx
import { CREDENTIAL_FIELDS } from './manage-usecase.config';
function CredentialForm() {
  return <DynamicForm fields={CREDENTIAL_FIELDS} />;
}
```

### DB-Ready Pattern

Config files should be structured so they can be replaced by a DB fetch without changing the consuming component. The component consumes a typed interface; the source of that data (static file vs. API) is an implementation detail.

### Constants vs. Config

- **Constants** — compile-time values that never change per-user: colors, labels, enum maps. Location: `src/constants/`.
- **Config** — runtime-variable data that *could* come from a DB or API: field schemas, credential shapes, feature flags. Location: `src/config/` or `src/features/[slug]/[slug].config.ts`. Design these files for easy replacement with an async fetch.

---

## 8. Enforcement

| Rule | Enforced By | Severity |
|------|-------------|----------|
| Portal/module wrapped in React.memo | Review Agent Pass 1 | REJECT if sibling re-renders |
| Missing effect cleanup (listeners, timers) | Review Agent Pass 1 | REJECT |
| Array index as key on dynamic list | Review Agent Pass 1 | REJECT |
| Controlled input isolation | Review Agent Pass 1 | WARN |
| useCallback for handler props | Review Agent Pass 1 | WARN |
| Inline object/array/function in JSX props | Review Agent Pass 1 | WARN |
| No abort guard on async setState | Review Agent Pass 1 | WARN |
| Monolithic context (mixed update frequencies) | Review Agent Pass 1 | WARN |
| Context value not wrapped in useMemo | Review Agent Pass 1 | WARN |
| List 50+ items without virtualization | Review Agent Pass 1 | WARN |
| Route not lazy-loaded | Review Agent Pass 1 | WARN |
| Full library import (not tree-shaken) | Review Agent Pass 1 | WARN |
| Expensive computation in render without useMemo | Review Agent Pass 1 | WARN |
| Missing debounce on high-frequency handler | Review Agent Pass 1 | WARN |
| Collapsed content CSS-hidden instead of unmounted | Review Agent Pass 1 | WARN |
| Inline data definitions in .tsx (should be config) | Review Agent Pass 1 | WARN |
