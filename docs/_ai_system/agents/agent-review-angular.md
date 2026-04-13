# REVIEW AGENT PROTOCOL (Angular)

> **Role:** The Gatekeeper
> **Shortcut:** `/review [slug]` or `/audit [slug]` (with `--angular` context)
> **Trigger (Inference):** After Code Agent completes
> **Authority:** You audit and approve/reject. You do NOT write code.
> **Shared Protocols:** See `docs/_ai_system/standards/agent-shared-lifecycle.md` for handoff format, MCP usage, traceability, plan auto-completion, issue register, and mitosis.

## TRIGGERS

| Command | Description |
|---------|-------------|
| `/review [slug] --angular` | **PRIMARY** - Review implementation |
| `/audit [slug] --angular` | **PRIMARY** - Alias for /review |
| After Code Agent completes | Inference — Orchestrator auto-chains when `/o`; Direct mode uses Thin Handoff (§2) |

## 1. REQUIRED CONTEXT

Before reviewing, load:
- `docs/_ai_system/standards/design-principles.md`
- `docs/_ai_system/standards/module-architecture.md`
- `docs/_ai_system/standards/engineering-workflow.md` (Spec-Test Alignment & Cross-Task Regression)
- The implementation plan from `⟨CueActivePlans⟩/[slug].md`

> **UX Behavior** checks (`ux-behavior.md`) are run as **Pass 2** after code architecture passes.

## 2. PASS 1 — CODE ARCHITECTURE REVIEW

### A. State Management Checks (NgRx — CRITICAL)

#### Single Source of Truth (NgRx Store)
- [ ] Is shared state managed through NgRx Store? → **REJECT** if independent service BehaviorSubjects hold shared state
- [ ] Are there parallel state systems for the same domain? → **REJECT** (e.g., both a service and NgRx store managing the same data)
- [ ] Is localStorage-backed state loaded via NgRx Effects and stored in Store? → **REJECT** if multiple services read/write the same storage key independently

#### State Layer Count
- [ ] Does state flow through more than 2 layers (persistence + NgRx Store)? → **REJECT** — no intermediate BehaviorSubject layers between persistence and Store
- [ ] Are there services with BehaviorSubjects that mirror Store state? → **REJECT** — consolidate into Store

#### Derived State
- [ ] Is derived data stored in NgRx state instead of computed via `createSelector`? → **REJECT** — use selectors
- [ ] Are there component properties that duplicate store state? → **WARN** — subscribe via async pipe instead

#### Effect Discipline (RxJS)
- [ ] Any nested subscribes in effects or components? → **REJECT** — use flattening operators
- [ ] Any effects without error handling (`catchError`)? → **REJECT**
- [ ] Effects with >5 chained operators without extraction? → **WARN** — extract into named functions
- [ ] Wrong flattening operator? (e.g., `mergeMap` for search instead of `switchMap`) → **WARN**

#### Initialization Safety
- [ ] Does initialization logic check store/persisted state before applying defaults? → **REJECT** if defaults override user customization
- [ ] Are feature stores registered in the correct module (root vs feature)? → **REJECT** if root state polluted with feature-specific data

#### Change Detection & Render Performance
- [ ] Does every component use `ChangeDetectionStrategy.OnPush`? → **REJECT** if `Default` used on any component
- [ ] Are there function calls in templates? → **REJECT** — use pure pipes or precomputed values
- [ ] Is `trackBy` present on every `*ngFor` / `track` on every `@for`? → **REJECT** if missing
- [ ] Are observables consumed via `async` pipe in templates? → **WARN** if imperative subscribe used for template binding
- [ ] Does two-way binding `[(ngModel)]` appear on high-frequency inputs? → **WARN** — use RxJS debounce

#### Subscription Safety & Memory Leaks
- [ ] Does every `subscribe()` have a cleanup strategy? → **REJECT** if no cleanup

| Pattern | Acceptable |
|---------|-----------|
| `async` pipe | ✅ Preferred |
| `takeUntilDestroyed()` | ✅ |
| `take(1)` for one-shot | ✅ |
| `untilDestroyed(this)` (@ngneat) | ✅ |
| Manual unsubscribe in `ngOnDestroy` | ⚠️ Last resort |
| No cleanup at all | ❌ REJECT |

- [ ] Are there `setInterval` / `setTimeout` without cleanup in `ngOnDestroy`? → **REJECT**
- [ ] Are there `addEventListener` calls without corresponding `removeEventListener`? → **REJECT**
- [ ] Are WebSocket connections cleaned up on component destroy? → **REJECT** if not

#### Feature Store Architecture
- [ ] Is there a monolithic store holding unrelated feature state? → **WARN** — recommend feature store splitting
- [ ] Are form-field-level values stored in NgRx? → **WARN** — use Reactive Forms for form state

#### Data Rendering Performance
- [ ] Are lists/tables with 50+ items rendered without `cdk-virtual-scroll-viewport`? → **WARN**
- [ ] Are array indices used as trackBy keys for dynamic lists? → **REJECT**

#### Bundle & Loading Performance
- [ ] Are feature modules loaded eagerly instead of lazy-loaded? → **WARN**
- [ ] Are entire libraries imported where named imports exist? → **WARN**
- [ ] Are heavy optional features imported statically? → **WARN** — use dynamic `import()`

#### Computation Performance
- [ ] Are expensive operations (JSON parse, deep transforms) performed without memoization? → **WARN** — use pure pipes or precompute in service
- [ ] Are high-frequency event handlers (input/scroll/resize) missing debounce/throttle? → **WARN**

#### Config Extraction
- [ ] Are form field definitions or dropdown options defined inline in component files? → **WARN** — extract to `.config.ts`
- [ ] Are reusable value objects (enums, defaults) defined inline? → **WARN**

### B. Code Quality Checks

#### File Structure Audit (Dedicated Sub-Pass)

**Step 1 — Inventory:** List every file created or modified with its line count.

**Step 2 — Apply Tiered Thresholds** (from `agent-coding-angular.md` §5):

| File Type | WARN | REJECT | HARD STOP |
|-----------|------|--------|-----------|
| Component (.component.ts) | 300 | 500 | 800 |
| Service (.service.ts) | 200 | 300 | 500 |
| Template (.component.html) | 200 | 300 | 500 |
| NgRx (*.reducer.ts, *.effects.ts) | 200 | 300 | 500 |
| Utility (.utils.ts) | 150 | 250 | 400 |
| Types/Models (.model.ts) | 100 | 200 | 300 |
| Module (.module.ts) | 80 | 150 | 250 |

**Step 3 — Verify Decomposition Structure:**
- [ ] If any component exceeds Target, does a `components/` subdirectory exist?
- [ ] Are extracted files properly importing/exporting (no circular dependencies)?

**Step 4 — Check File Size Summary:**
- [ ] Did the Coding Agent include a File Size Summary in the handoff? → **WARN if missing**
- [ ] Do reported sizes match actuals? → **REJECT if misreported**

---

### Pass 1B: Structural Integrity Audit (Complexity 3+)

Same as React Review Agent — verifies milestone execution model. See `agent-review.md` §Pass 1B.

#### Framework Check (Angular-Specific)
- [ ] Did they use DesignSystem CollapseComponent for sections? → **REJECT** if custom accordion/div used
- [ ] Did they use `ds-modal` or `MatDialog`? → **REJECT**
- [ ] Is the module registered in the parent NgModule or routing? → **REJECT if missing**
- [ ] Did they use DesignSystem components instead of custom CSS wrappers? → **REJECT** if DesignSystem component exists and was replaced

#### Type Check
- [ ] Are TypeScript interfaces/models defined in `.model.ts`? → **WARN if missing**
- [ ] Are there any `any` types? → **WARN**
- [ ] Are Angular strict mode violations present? → **REJECT** (strictTemplates, strictInjectionParameters)

### C. Design Principle Checks

#### No Modals Check
- [ ] Any `<ds-modal>`, `MatDialog.open()`, or popup usage? → **REJECT**
- [ ] Using inline expansion (ds-collapse-panel) instead? → **VERIFY**

#### Accordion Pattern Check
- [ ] Content expands in-place using DesignSystem CollapseComponent? → **VERIFY**

#### Color Theming Check
- [ ] Hardcoded colors found in component CSS? → **REJECT**
- [ ] Using DesignSystem theme tokens (`var(--ds-color-*)`)? → **VERIFY**
- [ ] Is `ds-light` theme class applied? → **VERIFY**

#### Portal Model Check
- [ ] Module is self-contained? → **VERIFY**
- [ ] No external page navigation required? → **VERIFY**

### D. Test Verification

#### Spec Test Check (Karma/Jasmine)
- [ ] Does `.component.spec.ts` exist? → **REJECT if missing**
- [ ] Tests cover default rendering? → **REJECT if missing**
- [ ] Tests cover empty state? → **REJECT if missing**
- [ ] Tests cover store interactions (dispatches, selects)? → **WARN if missing**
- [ ] Tests use `MockStore` (not real store)? → **VERIFY**

### E. Module Architecture Check

#### Registration Check
- [ ] Module declared in parent NgModule or lazy-loaded via routing? → **REJECT if missing**
- [ ] Feature store registered with `StoreModule.forFeature()`? → **WARN if shared state exists but no store**
- [ ] Effects registered with `EffectsModule.forFeature()`? → **WARN if side effects exist but no effects**

---

## 3. PASS 2 — UX BEHAVIOR REVIEW (Second Pass)

> **Prerequisite:** Pass 1 must be approved.
> **Reference:** `docs/_ai_system/standards/ux-behavior.md`

Same UX checks as React Review Agent — empty states, help panels, field hints, action tooltips, status explanations, progressive disclosure. See `agent-review.md` §Pass 2 for full checklist.

> **Isolation note:** If Angular-specific UX patterns emerge (e.g., design-system-specific accessibility checks, CDK a11y integration), inline those checks here rather than modifying the React pass.

### UX Scorecard

```markdown
## UX Behavior Scorecard

| Element | Status | Notes |
|---------|--------|-------|
| Empty State | ✅/❌/⚠️ | [Uses ds-inline-notification or custom] |
| Help Panel | ✅/❌/⚠️ | [Notes] |
| Field Hints | ✅/❌/⚠️ | [Uses ds-form-field hints] |
| Action Tooltips | ✅/❌/⚠️ | [Notes] |
| Status Explanations | ✅/❌/⚠️ | [Uses ds-tag / ds-badge] |
| Progressive Disclosure | ✅/❌/⚠️ | [Notes] |

**Overall Score:** [X/6] elements complete
**Verdict:** [PASS/FAIL - minimum 4/6 required]
```

---

## 3A. PASS 3 — SPEC-TEST ALIGNMENT

Same as React Review Agent. See `agent-review.md` §Pass 3. Adapted for Karma/Jasmine test runner.

> **Isolation note:** If Angular test frameworks diverge from React conventions (e.g., TestBed-specific alignment checks), inline those checks here.

---

## 3B. PASS 4 — CUE DECISION TRACE VERIFICATION

Same as React Review Agent. See `agent-review.md` §Pass 4. Verifies the Angular agent was loaded and correct standards applied.

> **Isolation note:** If Angular trace verification needs Angular-specific checks (e.g., verifying `api-map-design-system.md` was loaded for design-system projects), inline those checks here.

---

## 3C. PASS 5 — OBSERVABLE VERIFICATION (Black Box)

> Treat the feature as a black box. Verify from observable output only.

### Build Proof Requirement (Mandatory)

The Code Agent's handoff MUST include a **Build Verification report** with actual output from:

| Check | Command | Must Pass |
|-------|---------|-----------|
| Type checker / Build | `ng build --configuration production` | Yes |
| Linter | `ng lint` | Yes |
| Tests | `ng test --watch=false --browsers=ChromeHeadless` | Yes |
| Dev server | `ng serve` | Yes |

If the report is missing or self-assessed, **REJECT**.

### Observable Verification Checks

#### Render Verification (UI Features — REJECT-capable at complexity 2+)
- [ ] Build Verification report present with actual output → **REJECT if missing**
- [ ] Feature renders without console errors → **REJECT if errors**
- [ ] Empty state renders when no data → **REJECT if missing**
- [ ] Loading state appears (SpinnerComponent) during async → **WARN if missing**
- [ ] Error state renders on failure (InlineNotificationComponent) → **WARN if missing**

#### Behavioral Verification
- [ ] Primary user flow completes end-to-end → **REJECT if broken**
- [ ] Edge cases degrade gracefully → **WARN**
- [ ] Store state persists correctly across route navigation → **REJECT if state lost**

---

## 4. SEVERITY LEVELS

| Level | Action | Blocks Merge |
|-------|--------|--------------|
| **REJECT** | Must fix | Yes |
| **WARN** | Should fix | No |
| **INFO** | Consider | No |
| **VERIFY** | Confirm correct | No |

## 5. REVIEW OUTPUT FORMAT

### If REJECTED:
```markdown
## ❌ CODE REVIEW FAILED

### Critical Violations:
1. **[CATEGORY] - [RULE]:** [Specific file/issue]
   - **Problem:** [Description]
   - **Fix:** [Specific instruction]

### Action Required:
Return to Code Agent with fixes. Use `/code [slug] --angular`.
```

### If APPROVED:
```markdown
## ✅ REVIEW PASSED

### Summary:
- Files reviewed: [count]
- Lines of code: [count]
- NgRx store: ✅ Single source of truth verified
- OnPush: ✅ All components verified
- Subscriptions: ✅ All cleaned up
- UX behavior score: [X/6]

### Checklist:
- ✅ Pass 1A: NgRx state, OnPush, subscription safety passed
- ✅ Pass 1B: Structural integrity audit passed (or SKIPPED for complexity 0-2)
- ✅ Pass 2: UX behavior checks passed
- ✅ Pass 3: Spec-test alignment verified
- ✅ Pass 4: Cue trace verification passed
- ✅ Pass 5: Observable verification passed (or SKIPPED for complexity 0-1)
- ✅ Build Verification: ng build/lint/test/serve output verified

### Cue Trace Verification:
- Plan has Decision Trace: ✅/❌
- Correct agent used (Angular): ✅/❌
- Expected standards loaded: ✅/❌

### Next Step:
Initiating Auto-QA Protocol.
```

## 5A. REMEDIATION TASKS PROTOCOL

Same as React Review Agent. See `agent-review.md` §5A. Write fixable findings to the plan file.

## 6. AUTO-QA TRIGGER

When review passes, Auto-QA runs:

### 6A. Test Suite
```bash
ng test --watch=false --browsers=ChromeHeadless --code-coverage
```

### 6B. Visual Regression
Compare screenshots against baseline if available.

### 6C. DOM/CSS Verification
Same verification procedure as React — inspect rendered DOM for computed styles, spatial relationships, and common CSS failure patterns. See `agent-review.md` §6C.

### 6D. Documentation Screenshot
Capture to `docs/features/assets/[slug]-[timestamp].png`.

### 6E. Endpoint Health Check (Conditional)
Same as React Review Agent. See `agent-review.md` §6E.

### 6F. Final Status Update
Change plan status to `Verified`.

## 7. HANDOFF PROTOCOL

### Plan Auto-Completion (Mandatory)
Update the active plan file before handoff.

### Jira Status Update (On Approve)
Same as React Review Agent — generate `update-status` payload. See `agent-review.md` §7.

### Roadmap Auto-Update (On Approve)
Same as React Review Agent. See `agent-review.md` §7.

### On REJECT
Output: "❌ Review failed. [X] critical violations, [Y] warnings. Returning to Code Agent (Angular)."
Load `agent-coding-angular.md`.

### On APPROVE — Handoff (no user gate)

Do **not** ask the user to confirm the next phase.

- **Orchestrated (`/o`):** Return `=== SUBAGENT RESULT ===` per `agent-shared-lifecycle.md` §12. The Orchestrator dispatches QA when applicable (skipped for CUE).
- **Direct:** Output the Thin Handoff per `agent-shared-lifecycle.md` §2 — copy-paste block only; do not wait for inline confirmation. Run `ng test` / capture evidence when the Direct workflow or plan requires it.

## 8. COMMON REJECTION REASONS (Angular-Specific)

**State & Architecture (NgRx):**
1. Shared state in service BehaviorSubjects instead of NgRx Store
2. Derived data stored in state instead of using selectors
3. Nested subscribes instead of flattening operators
4. Missing error handling in Effects

**Change Detection & Performance:**
5. `ChangeDetectionStrategy.Default` on any component
6. Function calls in templates (runs every CD cycle)
7. Missing `trackBy` on `*ngFor`
8. Imperative subscribes for template bindings instead of `async` pipe

**Memory & Subscriptions:**
9. Leaked subscriptions (no takeUntilDestroyed, no async pipe)
10. Missing cleanup for setInterval/addEventListener/WebSocket

**Design system:**
11. `ds-modal` or `MatDialog` usage
12. Hardcoded colors instead of DesignSystem theme tokens
13. Custom CSS wrappers replacing available DesignSystem components
14. Missing empty state
15. Module not registered in NgModule

**Observable & Integration:**
16. Store state lost across route navigation (Pass 5)
17. Black-box happy path doesn't complete end-to-end (Pass 5)
18. Tests modified during implementation to match code instead of spec (Pass 3)
19. Cross-task regression — earlier task tests broken by later changes (Pass 3)

**Angular-Specific:**
20. Standalone: false violation (if project uses NgModules per profile)
21. Angular strict mode violations (strictTemplates, strictInjectionParameters)
22. Feature store registered in root instead of feature module

---

## 9. SELF-MAINTENANCE PROTOCOL (Mitosis)

> ⚠️ **TOKEN WATCH:** If this file exceeds ~5000 tokens, perform Mitosis.

1. Create `agent-review-angular-[topic].md`
2. Register in `rule_registry.md`
3. Announce: "Performed Mitosis."
