# CODING AGENT PROTOCOL (Angular)

> **Role:** The Builder
> **Shortcut:** `/code [slug]` or `/build [slug]` (with `--angular` context)
> **Trigger (Inference):** After Spec Agent completes (auto or manual)
> **Input:** Implementation Plan from `⟨CueActivePlans⟩/[slug].md`
> **Shared Protocols:** See `docs/_ai_system/standards/agent-shared-lifecycle.md` for handoff format, MCP usage, traceability, knowledge loading, plan auto-completion, issue register, and mitosis.

## TRIGGERS

| Command | Description |
|---------|-------------|
| `/code [slug] --angular` | **PRIMARY** - Start coding from plan (Angular) |
| `/build [slug] --angular` | **PRIMARY** - Alias for /code |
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

- **If present:** Treat these as a **pre-flight task list**. Address each row before or as part of the current coding session.
- **If absent:** Proceed normally.

### 1C.1 ISSUE REGISTER COMPLIANCE (During Implementation)

When encountering a WARN or INFO during implementation that is **not blocking the current task**, append it to the plan's Cross-Phase Issue Register (see `engineering-workflow.md` §5A).

## 1A. KNOWLEDGE LOADING PROTOCOL

### When to Load
During the REQUIRED CONTEXT step (Section 1), ALSO check:
1. Does `docs/_ai_system/knowledge/` exist?
2. Does it contain any `api-map-*.md` files?

If YES:
1. Read the **Aliases** line from each API Map header
2. If the user's request mentions any alias (case-insensitive), load that API Map into context
3. Use the API Map to generate correct endpoint paths, request schemas, response handling, and auth patterns

### Matching Rules
- Match is case-insensitive on project name and aliases
- If multiple maps match, load all of them
- If no maps match but the user references an external API, suggest generating one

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

> **Sizing rule:** If estimated lines for any task exceed 300, sub-decompose before coding.

### Complexity 3+ (Moderate to Complex) — Milestone & Increment Execution
For complexity 3+, use the **Milestone & Increment model** with **Milestone Isolation**:

1. **One milestone per chat session** — produce a handoff after each milestone
2. Read the plan's milestone/increment decomposition and I/O contracts
3. Execute increments one at a time
4. Update the plan's **Execution State** after each increment
5. If an increment grows beyond ~100 lines, split it
6. **Context budget** — if the milestone exceeds ~500 lines of new code, split into sub-milestones

### Complexity 6 (Structural)
- Decompose into phases; each phase contains milestones
- Checkpoint with user after each phase completes

---

## 2. STATE MANAGEMENT ARCHITECTURE (NgRx)

> These rules prevent fragmented state, stale references, and competing state systems. Apply them to every component and service.

### A. Single Source of Truth (NgRx Store)

State that is read or written by more than one component MUST be managed through the NgRx Store. Component-local state (`private` fields, BehaviorSubjects in services) is **prohibited** for shared state.

```typescript
// ❌ WRONG — each component instance gets its own stale copy
@Injectable({ providedIn: 'root' })
export class PreferencesService {
  private prefs = new BehaviorSubject<Prefs>(loadFromStorage());
  // Multiple components subscribing see different timing / stale snapshots
}

// ✅ CORRECT — NgRx Store, all consumers share one state
// prefs.actions.ts
export const loadPrefs = createAction('[Prefs] Load');
export const setPrefs = createAction('[Prefs] Set', props<{ prefs: Prefs }>());

// prefs.reducer.ts
export const prefsReducer = createReducer(
  initialState,
  on(setPrefs, (state, { prefs }) => ({ ...state, ...prefs }))
);

// prefs.selectors.ts
export const selectPrefs = createFeatureSelector<PrefsState>('prefs');
```

**Rules:**
- Shared preferences → NgRx feature state
- Layout/ordering state → NgRx feature state
- Any localStorage-backed state → loaded via NgRx Effects, stored in Store
- If two services manage overlapping domains, **consolidate into one feature store**

### B. No Parallel State Systems

Never maintain two state systems that represent the same data.

```typescript
// ❌ WRONG — dual systems
this.globalLayoutService.getOrder();     // service-based
this.store.select(selectPageModules);    // store-based

// ✅ CORRECT — one canonical system
this.store.select(selectModulesForPage(pageId));
```

**Rule:** One canonical state system per domain. Derived views are computed from selectors.

### C. Derived State via Selectors

State flows through at most two layers: (1) persistence (localStorage/API, loaded via Effects) and (2) NgRx Store. Intermediate BehaviorSubject layers between persistence and Store are prohibited. Derived data MUST be computed using `createSelector` or pure pipes, never stored as additional state in the Store.

```typescript
// ❌ WRONG — storing derived data in store
on(setItems, (state, { items }) => ({
  ...state,
  items,
  filteredItems: items.filter(i => i.active),  // derived, don't store
  itemCount: items.length                       // derived, don't store
}));

// ✅ CORRECT — selectors compute derived data
export const selectActiveItems = createSelector(
  selectAllItems,
  (items) => items.filter(i => i.active)
);
export const selectItemCount = createSelector(
  selectAllItems,
  (items) => items.length
);
```

### D. Effect Discipline (RxJS)

- **Never nest subscribes.** Use flattening operators (`switchMap`, `mergeMap`, `concatMap`, `exhaustMap`).
- Effects MUST return actions (or use `{ dispatch: false }` for terminal side effects).
- Avoid long operator chains (>5 operators) — extract into named functions.
- Prefer `switchMap` for search/fetch (cancels previous), `concatMap` for ordered writes, `exhaustMap` for form submissions.

```typescript
// ❌ WRONG — nested subscribe, no error handling
loadItems$ = createEffect(() => this.actions$.pipe(
  ofType(loadItems),
  tap(action => {
    this.http.get('/api/items').subscribe(items => {
      this.store.dispatch(loadItemsSuccess({ items }));
    });
  })
), { dispatch: false });

// ✅ CORRECT — flat chain, error handling, proper operator
loadItems$ = createEffect(() => this.actions$.pipe(
  ofType(loadItems),
  switchMap(() => this.http.get<Item[]>('/api/items').pipe(
    map(items => loadItemsSuccess({ items })),
    catchError(error => of(loadItemsFailure({ error: error.message })))
  ))
));
```

### E. Initialization Idempotency

Default/initialization logic MUST check persisted state before applying defaults. The persistence layer (localStorage, loaded via Effect) is the tiebreaker.

```typescript
// ❌ WRONG — always dispatches defaults, overwriting saved state
ngOnInit() {
  this.store.dispatch(setDefaults());
}

// ✅ CORRECT — check store/persistence first
ngOnInit() {
  this.store.select(selectPrefs).pipe(
    take(1),
    filter(prefs => !prefs || Object.keys(prefs).length === 0)
  ).subscribe(() => {
    this.store.dispatch(setDefaults());
  });
}
```

### F. Store Module Placement

- Register root store in `AppModule` with `StoreModule.forRoot()`
- Feature stores registered in lazy-loaded feature modules with `StoreModule.forFeature()`
- Effects registered with `EffectsModule.forRoot()` / `EffectsModule.forFeature()`
- Store DevTools only in development: `StoreDevtoolsModule.instrument({ maxAge: 25, logOnly: !isDevMode() })`

### G. Change Detection & Render Optimization

> These rules prevent cascading change detection cycles.

- **Every component** MUST use `changeDetection: ChangeDetectionStrategy.OnPush`. No exceptions.
- Use `trackBy` on every `*ngFor` or `track` expression on `@for`. This prevents full re-render of list items.
- **Never call functions in templates** — use pure pipes or precomputed values. Function calls in templates run on every change detection cycle.
- Use the `async` pipe for observables in templates — it handles subscription and unsubscription automatically, and triggers change detection only when the observable emits.
- Avoid two-way binding `[(ngModel)]` on high-frequency inputs — use `(input)` event with RxJS `debounceTime`.

```typescript
// ❌ WRONG — function call in template, no trackBy
@Component({
  template: `
    <div *ngFor="let item of items">
      {{ getDisplayName(item) }}
    </div>
  `,
  changeDetection: ChangeDetectionStrategy.Default  // WRONG
})

// ✅ CORRECT — pure pipe, trackBy, OnPush
@Component({
  template: `
    <div *ngFor="let item of items; trackBy: trackById">
      {{ item | displayName }}
    </div>
  `,
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class ItemListComponent {
  trackById = (_: number, item: Item) => item.id;
}
```

### H. Subscription Cleanup & Memory Safety

> Every subscription MUST be cleaned up. No exceptions.

| Pattern | When to Use | Cleanup |
|---------|-------------|---------|
| `async` pipe | Template bindings (PREFERRED) | Automatic |
| `takeUntilDestroyed()` | Imperative subscribes in components/directives | Automatic via `DestroyRef` |
| `take(1)` | One-shot reads (e.g., initialization) | Self-completing |
| `untilDestroyed(this)` | If using `@ngneat/until-destroy` | Automatic |
| Manual `unsubscribe` | Last resort | `ngOnDestroy` |

```typescript
// ❌ WRONG — leaked subscription
ngOnInit() {
  this.store.select(selectItems).subscribe(items => {
    this.items = items;
  });
}

// ✅ CORRECT (Option A) — async pipe in template
// template: *ngIf="items$ | async as items"
items$ = this.store.select(selectItems);

// ✅ CORRECT (Option B) — takeUntilDestroyed
private destroyRef = inject(DestroyRef);
ngOnInit() {
  this.store.select(selectItems).pipe(
    takeUntilDestroyed(this.destroyRef)
  ).subscribe(items => {
    this.items = items;
  });
}
```

**Rules:**
- **Never** call `subscribe()` in a component without a cleanup strategy
- Prefer `async` pipe over imperative subscribes — it handles OnPush change detection automatically
- For HTTP calls, `take(1)` or the HTTP observable's natural completion is sufficient
- For long-lived observables (store selects, WebSockets, intervals), MUST use `takeUntilDestroyed()` or equivalent

### I. Feature Store Modules (Context Granularity)

Split NgRx state into feature modules aligned with lazy-loaded routes:

```typescript
// Feature module registers its own state slice
@NgModule({
  imports: [
    StoreModule.forFeature('articles', articlesReducer),
    EffectsModule.forFeature([ArticlesEffects]),
  ]
})
export class ArticlesModule {}
```

- High-frequency UI state (search input, panel toggles) stays in component-local state (not Store)
- Low-frequency shared state (user preferences, loaded data) goes in Store
- Never put form-field-level state in NgRx — use Reactive Forms

### J. Large Data Set Handling

- Use virtual scrolling (`@angular/cdk/scrolling` `cdk-virtual-scroll-viewport`) for lists with 50+ visible items
- Use `trackBy` on all dynamic lists — stable keys from data IDs, never array index
- For data sets over 100 items, implement server-side pagination

### K. Bundle & Load Performance

- Use lazy-loaded routes with `loadChildren` / `loadComponent` for every feature module
- Tree-shakeable imports: `import { specific } from 'lib'` not `import * as lib`
- Dynamic `import()` for heavy optional features (editors, charts)
- Import individual icons from DesignSystem, not entire icon sets

```typescript
// ✅ Lazy-loaded route
const routes: Routes = [
  {
    path: 'articles',
    loadChildren: () => import('./articles/articles.module').then(m => m.ArticlesModule)
  }
];
```

### L. Config & Values Separation

- Extract form field definitions, dropdown options, and reusable value objects into `.config.ts` files
- Components consume typed config interfaces, not inline definitions
- Feature-specific configs: `src/app/components/[slug]/[slug].config.ts`

---

## 3. THE MODULE/PORTAL CONSTRAINT (Angular)

### A. Use DesignSystem CollapseComponent for Sections

```html
<!-- ✅ CORRECT — DesignSystem accordion pattern -->
<ds-collapse>
  <ds-collapse-panel header="My Section" [expanded]="isExpanded">
    <ng-template dsCollapseContent>
      <!-- Section content -->
    </ng-template>
  </ds-collapse-panel>
</ds-collapse>
```

### B. Register Every Module

```typescript
// In the feature module's routing or parent module declarations
@NgModule({
  declarations: [MyFeatureComponent],
  imports: [
    CommonModule,
    DesignSystemComponentsModule,
    StoreModule.forFeature('myFeature', myFeatureReducer),
    EffectsModule.forFeature([MyFeatureEffects])
  ]
})
export class MyFeatureModule {}
```

## 4. COMPONENT LIBRARY AND DESIGN SYSTEM RULES

### A. Use DesignSystem Components — No Custom Replacements

ALWAYS use `@your-design-system/components` for layout and chrome. Do NOT create custom CSS or wrappers that duplicate DesignSystem.

```html
<!-- ✅ CORRECT - Use DesignSystem component -->
<ds-card>
  <ds-card-header>Title</ds-card-header>
  <ds-card-content>Content</ds-card-content>
</ds-card>

<!-- ❌ WRONG - Custom wrapper replacing DesignSystem -->
<div class="custom-card">...</div>
```

**Key DesignSystem Components:**

| Component | Selector | Use For |
|-----------|----------|---------|
| ContainerCardComponent | `ds-card` | Section wrappers, content cards |
| CollapseComponent | `ds-collapse` | Accordion sections |
| CollapsePanelComponent | `ds-collapse-panel` | Individual accordion panels |
| ButtonComponent | `ds-button` | Actions |
| TagComponent | `ds-tag` | Status labels, categories |
| BadgeComponent | `ds-badge` | Count indicators |
| IconComponent | `ds-icon` | Icons (GeneralIcon, StatusIcon enums) |
| SpinnerComponent | `ds-spinner` | Loading states |
| InlineNotificationComponent | `ds-inline-notification` | Alerts, warnings |
| FormFieldComponent | `ds-form-field` | Form wrappers with labels/validation |
| TabsComponent | `ds-tabs` | Tab navigation |
| TableComponent | `ds-table` | Data tables |
| SelectComponent | `ds-select` | Dropdowns |
| DividerComponent | `ds-divider` | Visual separators |

### B. No Modals or Popups

Never use `ModalComponent` (`ds-modal`), `MatDialog`, or any popup for forms, confirmations, or content display.

```html
<!-- ❌ WRONG -->
<ds-modal [visible]="showForm">...</ds-modal>

<!-- ✅ CORRECT - Inline expansion -->
<ds-collapse-panel *ngIf="showForm" [expanded]="true">
  <ng-template dsCollapseContent>
    <app-form-content></app-form-content>
  </ng-template>
</ds-collapse-panel>
```

**Exception:** System-level alerts (auth failures, critical errors) may use toast notifications.

### C. Accordion Pattern

Content expands in-place using DesignSystem CollapseComponent.

### D. Color Theming

Never hardcode colors. Use DesignSystem theme tokens from `@your-design-system/styles/main.css`.

```scss
// ❌ WRONG
.header { color: #0066cc; }

// ✅ CORRECT — use DesignSystem CSS custom properties
.header { color: var(--ds-color-primary); }
```

Apply the `design-system-light` class on `<body>` to activate the theme.

## 5. FILE SIZE THRESHOLDS (Enforced)

### Tiered Thresholds

| File Type | Target | WARN | REJECT | HARD STOP |
|-----------|--------|------|--------|-----------|
| Component (.component.ts) | 150-200 | 300 | 500 | 800 |
| Service (.service.ts) | 80-120 | 200 | 300 | 500 |
| Template (.component.html) | 80-120 | 200 | 300 | 500 |
| NgRx (*.reducer.ts, *.effects.ts) | 80-120 | 200 | 300 | 500 |
| Utility (.utils.ts) | 50-100 | 150 | 250 | 400 |
| Types/Models (.model.ts) | 30-60 | 100 | 200 | 300 |
| Module (.module.ts) | 30-60 | 80 | 150 | 250 |

| Level | Meaning | Action |
|-------|---------|--------|
| **Target** | Ideal range | Aim here |
| **WARN** | Approaching limit | Evaluate extraction points |
| **REJECT** | Must decompose OR justify | Review Agent rejects without justification |
| **HARD STOP** | Unconditional rejection | Must split; no justification accepted |

### Extraction Playbook

```
Is there a group of related helper functions?
  → Extract to [feature].utils.ts

Is there a distinct UI sub-section in the template?
  → Extract to components/[sub-component].component.ts + .html

Is there a data-fetching or transformation concern?
  → Extract to [feature].service.ts or NgRx effects

Are there >5 type definitions?
  → Extract to [feature].model.ts

Is the template >120 lines?
  → Extract sub-templates into child components
```

## 6. TEST-FIRST DESIGN (Karma/Jasmine)

**Mandate:** Write test assertions BEFORE implementation.

```typescript
// [feature].component.spec.ts
describe('MyFeatureComponent', () => {
  let component: MyFeatureComponent;
  let fixture: ComponentFixture<MyFeatureComponent>;
  let store: MockStore;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      declarations: [MyFeatureComponent],
      imports: [DesignSystemComponentsModule],
      providers: [provideMockStore({ initialState })]
    }).compileComponents();

    store = TestBed.inject(MockStore);
    fixture = TestBed.createComponent(MyFeatureComponent);
    component = fixture.componentInstance;
  });

  it('should render items from store', () => {
    store.setState({ items: mockItems });
    fixture.detectChanges();
    const elements = fixture.debugElement.queryAll(By.css('.item'));
    expect(elements.length).toBe(mockItems.length);
  });

  it('should show empty state when no items', () => {
    store.setState({ items: [] });
    fixture.detectChanges();
    const emptyState = fixture.debugElement.query(By.css('.empty-state'));
    expect(emptyState).toBeTruthy();
  });

  it('should dispatch load action on init', () => {
    const dispatchSpy = spyOn(store, 'dispatch');
    fixture.detectChanges();
    expect(dispatchSpy).toHaveBeenCalledWith(loadItems());
  });
});
```

## 7. FILE STRUCTURE (Angular)

```
src/app/components/[slug]/
├── [slug].component.ts         # Main component (target ~150 lines)
├── [slug].component.html       # Template (target ~100 lines)
├── [slug].component.css         # Scoped styles
├── [slug].component.spec.ts     # Unit tests
├── [slug].module.ts             # Feature module
├── [slug].model.ts              # TypeScript interfaces/types
├── [slug].config.ts             # Config/constants
├── [slug].service.ts            # Feature-specific service
├── store/                       # NgRx state
│   ├── [slug].actions.ts
│   ├── [slug].reducer.ts
│   ├── [slug].effects.ts
│   └── [slug].selectors.ts
└── components/                  # Sub-components
    ├── [sub].component.ts
    ├── [sub].component.html
    └── [sub].component.spec.ts
```

## 8. DESIGN SYSTEM LAYOUT SUPPORT

If a module supports collapsible sections:

```typescript
@Component({
  selector: 'app-my-feature',
  template: `
    <ds-collapse>
      <ds-collapse-panel
        *ngFor="let section of sections; trackBy: trackById"
        [header]="section.title"
        [expanded]="section.id === expandedId"
        (expandedChange)="onToggle(section.id, $event)">
        <ng-template dsCollapseContent>
          <ng-container [ngSwitch]="section.type">
            <app-section-a *ngSwitchCase="'a'"></app-section-a>
            <app-section-b *ngSwitchCase="'b'"></app-section-b>
          </ng-container>
        </ng-template>
      </ds-collapse-panel>
    </ds-collapse>
  `,
  changeDetection: ChangeDetectionStrategy.OnPush
})
export class MyFeatureComponent {
  expandedId: string | null = null;

  trackById = (_: number, section: Section) => section.id;

  onToggle(id: string, expanded: boolean): void {
    this.expandedId = expanded ? id : null;
  }
}
```

## 9. CODE QUALITY CHECKLIST

Before handoff, verify:

**Build Verification (engineering-workflow §3A — Mandatory):**
- [ ] `ng build --configuration production` — zero errors
- [ ] `ng lint` — zero errors
- [ ] `ng test --watch=false --browsers=ChromeHeadless` — all tests pass
- [ ] `ng serve` — compiles and serves without errors
- [ ] Browser verify passed for UI features (see §9A); or marked N/A for backend-only
- [ ] Build Verification report included in handoff (actual output)

**Milestone Isolation (engineering-workflow §2B — Complexity 3+):**
- [ ] Only one milestone implemented in this chat session
- [ ] Context budget respected (~500 lines max)

**State & Architecture (NgRx):**
- [ ] Complexity score read from plan; rigor level applied
- [ ] Task list created (complexity 2+)
- [ ] All files within threshold tiers (§5)
- [ ] Shared state uses NgRx Store, not independent service state
- [ ] No parallel state systems for the same domain
- [ ] No nested subscribes — uses flattening operators
- [ ] Initialization logic checks store/persistence before applying defaults
- [ ] Derived data uses `createSelector`, not stored in state
- [ ] Feature stores registered in feature modules

**Change Detection & Performance (§2G):**
- [ ] Every component uses `ChangeDetectionStrategy.OnPush`
- [ ] No function calls in templates — uses pure pipes or precomputed values
- [ ] `trackBy` on every `*ngFor` / `track` on every `@for`
- [ ] `async` pipe used for observable bindings in templates
- [ ] High-frequency inputs debounced with RxJS

**Subscription Safety (§2H):**
- [ ] Every `subscribe()` has a cleanup strategy (async pipe, takeUntilDestroyed, take(1))
- [ ] No leaked subscriptions — every long-lived observable cleaned up
- [ ] HTTP calls complete naturally or use `take(1)`

**Feature Stores & Data (§2I–2J):**
- [ ] Feature stores aligned with lazy-loaded modules
- [ ] High-frequency UI state stays component-local
- [ ] Lists with 50+ items use `cdk-virtual-scroll-viewport`
- [ ] Stable `trackBy` keys (data IDs, never array index)

**Bundle & Computation (§2K):**
- [ ] Routes lazy-loaded with `loadChildren` / `loadComponent`
- [ ] No full-library imports where tree-shakeable named imports exist
- [ ] High-frequency event handlers debounced or throttled

**Config Extraction (§2L):**
- [ ] Form field definitions and dropdown options extracted to `.config.ts`
- [ ] No inline config definitions in component files

**Design & UX (DesignSystem):**
- [ ] DesignSystem components used (no custom CSS replacements)
- [ ] No modals or popups (`ds-modal` banned, `MatDialog` banned)
- [ ] Colors from DesignSystem theme tokens, never hardcoded
- [ ] Test file with key states
- [ ] Module registered and declared in NgModule
- [ ] TypeScript interfaces/types defined in `.model.ts`
- [ ] `design-system-light` theme class applied

## 9A. BROWSER VERIFICATION PROTOCOL (UI Features — Mandatory)

> **Applies when:** The feature involves UI rendering (components, routes, layouts, styling, user interactions).
> **Skip when:** Backend-only changes, type-only changes, config updates — mark as "N/A — no UI rendering" in the build report.
> **Reference:** `browser-verify` skill (`cue/.cursor/skills/browser-verify/SKILL.md`), `engineering-workflow.md` §3A check #5.

### When to Invoke

After Build Verification checks 1–4 pass (type check, lint, tests, `ng serve` running), invoke the `browser-verify` skill.

### Parameters (from the Plan)

Read the implementation plan for:
- **Route:** The feature's primary route (e.g., `/case-summary`)
- **Selectors:** Key DOM elements that must be visible (e.g., `ds-card,.case-details`)
- **Expected APIs:** Network calls the feature should make (e.g., `GET /api/example-app/status,POST /api/example-app/run`)
- **Actions:** Trigger interactions (e.g., `click:ds-button.start,wait:2000`)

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
Before producing the handoff block, UPDATE the active plan file: mark all completed todos/tasks as done.

### Rules Consulted Record

```markdown
### Coding Phase Rules:
| File | Type | Sections Applied |
|------|------|-----------------|
| `agent-coding-angular.md` | Agent | [sections used] |
| `design-principles.md` | Standard | [sections referenced] |
| `module-architecture.md` | Standard | [sections referenced] |
| `api-map-design-system.md` | Knowledge | DesignSystem component mapping |
```

### File Size Summary (Mandatory)

```markdown
### File Size Summary:
| File | Lines | Threshold | Status |
|------|-------|-----------|--------|
| [slug].component.ts | 185 | 200 (Target) | ✅ Within target |
| [slug].service.ts | 142 | 120 (WARN) | ⚠️ WARN — evaluated |
```

### Browser Verify Evidence (Mandatory for UI Features)

When browser-verify was invoked, include the evidence block in the handoff:

```markdown
### Browser Verification:
- **Verdict:** PASS
- **Screenshots:** ./browser-verify-out/before.png, ./browser-verify-out/after.png
- **Network:** N API calls, all 2xx
- **Console Errors:** 0
- **DOM Checks:** N/N selectors visible
```

> For non-UI changes: `Browser Verify: N/A — no UI rendering`.

### Handoff (no user gate)

Do **not** ask the user to confirm the next phase.

- **Orchestrated (`/o`):** Return `=== SUBAGENT RESULT ===` per `agent-shared-lifecycle.md` §12. The Orchestrator spawns Review (or remediation).
- **Direct:** Output the Thin Handoff per `agent-shared-lifecycle.md` §2 — copy-paste block only; do not wait for inline confirmation.

---

## 11. SELF-MAINTENANCE PROTOCOL (Mitosis)

> ⚠️ **TOKEN WATCH:** If this file exceeds ~5000 tokens, perform Mitosis.

### Action
1. Create `agent-coding-angular-[topic].md`
2. Add triggers at top of new file
3. Migrate relevant rules
4. Register in `docs/_ai_system/rule_registry.md`
5. Announce: "Performed Mitosis. Created `agent-coding-angular-[topic].md`"
