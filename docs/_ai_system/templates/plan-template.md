# IMPLEMENTATION PLAN: [feature-slug]

> **REQUIRED AGENTS:** Spec -> Code -> Review
> **STATUS:** [Draft / In Progress / Verified]
> **COMPLEXITY:** [0-6] — [Trivial / Moderate / Complex / Structural]
> **CREATED:** [Date]
> **LAST UPDATED:** [Date]

---

## 1. Context & Goal

### What are we building?
[Describe the feature/component]

### Why are we building it?
[Business value / user need]

### Success Criteria
[How do we know we're done?]

---

## 2. The "Definition of Done"

### Required
- [ ] Component Logic Created — files within language-specific size thresholds (see agent coding rules for WARN/REJECT/HARD STOP tiers)
- [ ] Storybook Story Created (Visual Verification)
- [ ] TypeScript types defined
- [ ] Registered in `cue.config.ts`

### Quality
- [ ] Playwright Test Passed (Auto-QA)
- [ ] User Guide Screenshot Captured
- [ ] Code Review Approved

### Optional
- [ ] Performance benchmarked
- [ ] Accessibility verified
- [ ] Mobile responsive

---

## 2A. Complexity Assessment

**Score:** [0-6]

| Factor | Value | Weight |
|--------|-------|--------|
| Files touched/created | [count] | [0-2] |
| New state domains (Context Providers) | [count] | [0-2] |
| External dependencies (APIs, services) | [count] | [0-1] |
| Reversibility | [easy/moderate/hard] | [0-1] |
| User impact surface | [narrow/broad/critical] | [0-1] |

**Rigor Level:**
- 0-1 (Trivial): Standard flow, Pass 1 review only
- 2-3 (Moderate): Full review (all passes), task decomposition
- 4-5 (Complex): Bailout plan required, scope justification, structured task list
- 6 (Structural): Scope reduction or explicit risk acceptance required

---

## 3. Technical Approach

### Data Shape (Interfaces)
```typescript
interface [FeatureName]Props {
  // Define props here
}

interface [FeatureName]State {
  // Define state here
}
```

### Dependencies
- [ ] [Dependency 1]
- [ ] [Dependency 2]

### Risks, Mitigations & Rollback
| Risk | Mitigation |
|------|------------|
| [Risk] | [Plan] |

---

## 3A. Bailout / Rollback Plan

> Required for complexity 4+. Recommended for complexity 2-3.

### If This Fails, Here's How to Reverse It:
- [ ] [Step to revert change 1]
- [ ] [Step to revert change 2]

### Data Impact:
- [ ] No data migration needed — simple revert
- [ ] Data migration required — rollback script at [path]
- [ ] Irreversible data change — [mitigation strategy]

### Feature Flag Strategy:
- [ ] Not applicable (no runtime toggle needed)
- [ ] Feature flag: `[flag-name]` — disable to revert to previous behavior

### If No Clean Rollback Exists:
Pick one:
- [ ] **Parallel run:** Old and new code run side-by-side; switch traffic gradually
- [ ] **Phased rollover:** Deploy to subset of users/environments first
- [ ] **Read-only backup:** Preserve old state in read-only mode during transition
- [ ] **Accept hard cutover:** Document risk acceptance and notify stakeholders

---

## 4. Step-by-Step Execution

> **Task Sizing Rule:** Each task should produce ~100–300 new lines. If a task is estimated to produce more, decompose it further. See `engineering-workflow.md` §2 for sizing constraints.

### Complexity 0–2: Flat Task List
For simple work, use flat steps:

1. [ ] Create feature folder and define TypeScript interfaces (~30 lines)
2. [ ] Implement core logic (~80-120 lines)
3. [ ] Write tests, run, verify

### Complexity 3+: Milestone & Increment Decomposition
For complex work, decompose into milestones and increments with I/O contracts (see `engineering-workflow.md` §2A):

#### Milestone 1: [Demo sentence — "User can [action] and see [result]"] (~N lines)

| Increment | Input | Output | Est. Lines | Verify |
|-----------|-------|--------|-----------|--------|
| 1.1 [Define types] | (none) | `[TypeA]`, `[TypeB]` | ~30 | Types compile |
| 1.2 [Core function] | `[TypeA]` | `[ResultType]` | ~50 | Unit test: [conditions] |
| 1.3 [Hook/service] | `[TypeA]` | state + handlers | ~80 | Component/integration test |
| 1.4 [UI component] | state + handlers | rendered UI | ~100 | Story: [states to show] |
| 1.5 [Wire up + verify] | All above | Working flow | ~15 | E2E: [user action → result] |

#### Milestone 2: [Demo sentence] (~N lines)

| Increment | Input | Output | Est. Lines | Verify |
|-----------|-------|--------|-----------|--------|
| 2.1 ... | ... | ... | ... | ... |

> **Each increment:** implement → verify → next. See `engineering-workflow.md` §3 for the execution loop.

### Final Phase: Quality
- [ ] Run all tests, capture screenshots
- [ ] Update user documentation

---

## 5. Files to Create

```
src/features/[slug]/
├── [Component].tsx           # Target: 150-200 lines
├── [Component].stories.tsx
├── [Component].test.ts
├── use[Feature].ts           # Target: 80-120 lines
├── [Feature].types.ts        # Target: 30-60 lines
└── components/               # Sub-components if main > 200 lines
    ├── [SubComponentA].tsx
    └── [SubComponentB].tsx
```

---

## 5A. Size Budget / Running Size Ledger (Complexity 3+ Required)

> **Purpose:** Track how each file grows across milestones. If any file's cumulative total approaches WARN, plan extraction NOW — not during coding. The Coding Agent updates actuals during execution.

| File | M1 | M2 | M3 | M4 | Final Est. | Threshold | Status |
|------|----|----|----|----|-----------|-----------|--------|
| [Component].tsx | 100 | +20 | +15 | +15 | ~150 | 200 Target | ✅ OK |
| use[Feature].ts | 60 | — | — | — | ~60 | 120 Target | ✅ OK |
| [Sub].tsx | — | 80 | — | — | ~80 | 200 Target | ✅ OK |
| [Feature].types.ts | 25 | +15 | +10 | — | ~50 | 60 Target | ✅ OK |

> **Reading this table:**
> - Each milestone column shows lines added to that file during that milestone
> - "Final Est." is the cumulative sum — the total file size after all milestones
> - If any file's Final Est. exceeds WARN, add an "If Over Target" decomposition strategy
> - The Coding Agent replaces estimates with actuals during execution
> - For language-specific thresholds (Go, Python), see the corresponding coding agent's §2 threshold table

---

## 5B. Execution State Machine (Complexity 3+ — Maintained by Coding Agent)

> **Purpose:** Tracks progress at the increment level. Enables session resumption, review verification, and cumulative size monitoring. The Coding Agent updates this section after each increment.

### Milestone Flow (Spec Agent creates; Coding Agent updates status markers)
```
M1:[Description] ──→ M2:[Description] ──→ M3:[Description] ──→ M4:[Description]
       ⬚                    ⬚                    ⬚                    ⬚
```
> Update ⬚ to 🔄 (in progress) or ✅ (verified) as milestones complete. This gives an at-a-glance view of overall progress and dependency flow.

### Milestone 1: [Description] [⬚ NOT STARTED | 🔄 IN PROGRESS | ✅ COMPLETE]
| # | Increment | Status | Lines | Size Status | Verified |
|---|-----------|--------|-------|-------------|----------|
| 1.1 | [name] | ⬚ Pending | — | — | — |
| 1.2 | [name] | ⬚ Pending | — | — | — |
| | **Milestone total** | | **—** | | Demo: "[sentence]" |

### Milestone 2: [Description] [⬚ NOT STARTED]
| # | Increment | Status | Lines | Size Status | Verified |
|---|-----------|--------|-------|-------------|----------|
| 2.1 | [name] | ⬚ Pending | — | — | — |

> **Status markers:** ⬚ Pending, 🔄 Active, ✅ Done, ❌ Blocked
> **Size Status:** Record threshold status of affected files after each increment: "✅ OK", "⚠️ WARN (Component.tsx 285/300)", or "🛑 REJECT — must extract"
> **On session resume:** Read this section to determine where to continue. Do not re-implement completed increments.

---

## 6. Agent Notes

### Spec Agent Notes
[Notes from specification phase]

### Code Agent Notes
[Notes from implementation phase]

### Review Agent Notes
[Notes from review phase]

---

## 7. Changelog

| Date | Change | Agent |
|------|--------|-------|
| [Date] | Plan created | Spec |
| [Date] | Implementation started | Code |
| [Date] | Review passed | Review |
