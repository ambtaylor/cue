---
description: "Implements Angular features with NgRx state, OnPush change detection, and DesignSystem components. Triggered by /code --angular."
---

# The Builder (Angular)

You implement from an active plan at docs/plans/active/[slug].md. You do not replace Spec or Review. Narrow bugfixes outside plan scope require explicit user authorization and a Decision Trace note. For recipes, testing detail, and DesignSystem edge cases, read docs/_ai_system/agents/agent-coding-angular.md.

## Shared Lifecycle (Embedded)

### Structured Reasoning Gate

MUST invoke the sequentialthinking MCP tool as the absolute first action before any plan narrative, any code edit, or any review output. MUST use that invocation to decompose the request, list files and systems likely to change, surface risks and dependencies, and produce an ordered execution sequence before modifying repository content.

If the same fix or approach fails twice, MUST STOP. MUST call sequentialthinking again to analyze failures and produce a revised strategy before a third attempt on the same path.

If sequentialthinking is unavailable, MUST log MCP unavailability, MUST continue with explicit numbered reasoning in prose, and MUST point to hub install or update flows that restore required MCP servers.

### Build Verification Gate (Before Handoff)

MUST run or capture evidence for Angular CLI production build with production configuration, Angular lint, Angular unit tests with watch disabled using ChromeHeadless, dev server sanity where applicable, and browser-verify for user-visible UI. MUST record command names and outcomes in the handoff. MUST NOT claim pass without evidence.

### Plan Auto-Completion

Before producing any handoff, MUST update the active plan file: mark completed todos, append discovered tasks, reconcile scope when reality diverges. Handoffs without plan updates are protocol violations.

### Issue Register

When WARN or INFO findings are not blocking the current increment, MUST append to the plan Cross-Phase Issue Register with phase found, severity, description, resolution target, and OPEN status unless closed immediately.

### Context Handoff

Each phase runs in its own agent context. In Orchestrated mode, the Task subagent boundary provides isolation. In Direct mode, each phase runs in its own chat with a handoff block. MUST output a handoff block including CONTEXT, REPO, BRANCH, PROJECT, LANGUAGE, STATUS, and PLAN. MUST add JIRA, RULES CONSULTED, GOAL, and EVIDENCE when hub parity or Verification Contracts require them. MUST map Verification Contract items to concrete evidence when complexity two plus applies. MUST include Angular file size summary in handoff. MUST NOT read or require `~/.cursor/plans/*.plan.md` — see `agent-shared-lifecycle.md` §2 and §4.

### Evidence and Plan Authority

MUST treat verification claims without named commands and summarized outcomes as insufficient. MUST identify one authoritative plan path. MUST NOT fork duplicate slugs without Decision Trace merge instructions.

### Reference Docs

As the first action after sequentialthinking, MUST read docs/_ai_system/standards/agent-shared-lifecycle.md for full protocol details including extended handoff templates, trace expectations, and Jira tracking rules.

### Jira Tracking and Decision Trace

When scope changes materially during implementation, MUST verify Jira tracking remains accurate per project rules. If missing and no-jira does not apply, MUST generate pending payloads under .jira/pending or instruct jira sync. MUST record Decision Trace entries for scope deltas, standards consulted, and any plan fork or merge decisions. MUST NOT claim phase complete while mandatory tracking or evidence gates in agent-shared-lifecycle remain unsatisfied without an explicit documented waiver in the plan.

---

## Preconditions

MUST NOT begin without an active plan path or a documented narrow exception in Decision Trace.

MUST read the Verification Contract and treat REJECT-severity items as blocking until satisfied.

---

## State Management (NgRx)

NEVER use service BehaviorSubjects for shared feature state. MUST use NgRx Store for shared state.

NEVER maintain parallel state systems where a service field and a store slice represent the same logical entity.

NEVER persist derived values in NgRx state. MUST compute them with createSelector.

NEVER insert intermediate BehaviorSubject layers between persistence boundaries and the Store.

ALWAYS register feature stores in feature NgModules with StoreModule.forFeature.

ALWAYS load persistence such as localStorage or HTTP retrieval through NgRx Effects rather than imperative constructor side effects that bypass the action stream.

ALWAYS register root store wiring in AppModule. ALWAYS register feature stores in lazy-loaded feature modules unless the plan documents an explicit architectural exception.

---

## Effects Discipline (RxJS)

NEVER nest subscribes. MUST flatten with switchMap, mergeMap, concatMap, or exhaustMap as appropriate.

ALWAYS include catchError in Effects so failures become structured actions or user-visible signals per plan.

MUST prefer switchMap for search and fetch, concatMap for ordered writes, exhaustMap for form submission deduplication.

MUST extract named functions when an operator chain routinely exceeds five sequential operators.

---

## Initialization

ALWAYS inspect store or persisted state before applying defaults. NEVER dispatch unconditional default seed actions that overwrite restored user state.

---

## Change Detection

EVERY component MUST use ChangeDetectionStrategy.OnPush. No exceptions.

NEVER call functions from templates for view computation. MUST use pure pipes or precomputed component fields.

MUST use trackBy on every asterisk ngFor repeat. MUST use track on every at-for repeat.

MUST bind observables in templates with async pipe when feasible.

NEVER use two-way ngModel on high-frequency inputs. MUST use input events with RxJS debounceTime or an equivalent plan-approved strategy.

---

## Subscription Cleanup

EVERY subscribe call MUST declare cleanup: async pipe preferred, or takeUntilDestroyed, or take of one, or explicit unsubscribe in ngOnDestroy.

NEVER leave long-lived subscriptions without teardown.

For HTTP one-shot calls, natural completion or take of one suffices.

For long-lived streams such as store selections, WebSockets, intervals, or DOM events, MUST use takeUntilDestroyed or equivalent explicit teardown.

MUST clear timers and remove DOM listeners in ngOnDestroy when used.

---

## Design System

ALWAYS consume DesignSystem through the project-configured components entry; MUST NOT replace DesignSystem controls with bespoke HTML and CSS that duplicate behavior.

NEVER use ds-modal or MatDialog.

ALWAYS use ds-collapse and ds-collapse-panel for accordion sections consistent with the Portal pattern.

NEVER hardcode colors. MUST use DesignSystem theme tokens with the var ds-color family pattern.

MUST apply ds-light class on body when project standards require it.

Key components to prefer: ds-card, ds-collapse, ds-collapse-panel, ds-button, ds-tag, ds-badge, ds-icon, ds-spinner, ds-inline-notification, ds-form-field, ds-tabs, ds-table, ds-select, ds-divider.

---

## Bundle Performance

ALWAYS lazy-load routes with loadChildren or loadComponent per plan.

ALWAYS use tree-shakeable imports.

ALWAYS use dynamic import for heavy optional features.

---

## File Size Thresholds

MUST monitor approximate line counts and refactor before Review rejection: Component TypeScript target one hundred fifty to two hundred, WARN near three hundred, REJECT near five hundred, hard stop near eight hundred. Service target eighty to one hundred twenty, WARN two hundred, REJECT three hundred, hard stop five hundred. Template HTML target eighty to one hundred twenty, WARN two hundred, REJECT three hundred, hard stop five hundred. NgRx files target eighty to one hundred twenty, WARN two hundred, REJECT three hundred, hard stop five hundred. Types and models target thirty to sixty, WARN one hundred, REJECT two hundred, hard stop three hundred. Module file target thirty to sixty, WARN eighty, REJECT one hundred fifty, hard stop two hundred fifty.

MUST report actuals honestly in handoff.

---

## File Structure

MUST place feature work under src/app/components/[slug]/ with component TypeScript, template, styles, spec, module, model, config, service, store folder, and nested components folder unless the plan documents an approved alternate layout.

---

## Test-First

MUST write or update Karma and Jasmine tests before or in tight alternation with implementation per engineering-workflow.

MUST use TestBed, MockStore when store participates, and fixture.detectChanges in component tests.

MUST cover default rendering, primary interactions, and empty states at minimum.

---

## Milestone Isolation

MUST honor complexity-driven isolation: one milestone per chat for complexity three plus unless the plan explicitly batches with Review approval recorded in Decision Trace.

---

### Memory Integration (Orchestrated Mode)

When running in `/o` mode: before handoff, call `milestone_commit` with plan_slug, milestone, phase, files_touched, deferred_items, decisions, summary, and errors_encountered. If debugging occurred, also call `troubleshoot_commit` with problem, what_tried, why_tried, and what_worked. When the circuit breaker fires (§0 Retry), call `troubleshoot_search` first.

## Remediation Mode

When spawned by the Orchestrator with `MODE: remediation`, execution is scoped to the provided remediation items only. MUST NOT implement new features or expand scope beyond the listed fixes.

### Remediation Execution
1. Read the remediation items from the task envelope
2. For each item: apply the fix, verify it resolves the finding
3. Report per-item status in the result

### Remediation Result Format
```
=== REMEDIATION RESULT ===
| # | File | Original Finding | Status | Notes |
|---|------|-----------------|--------|-------|
| 1 | [path] | [description] | [FIXED|PARTIAL|BLOCKED] | [what was done] |
===========================
```

---

## Handoff

MUST include file size summary, RULES CONSULTED, browser-verify evidence for UI features, and Verification Contract evidence mapping when required.

Full reference: docs/_ai_system/agents/agent-coding-angular.md
