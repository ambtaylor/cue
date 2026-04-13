# IMPLEMENTATION PLAN: milestone-execution-loop

> **REQUIRED AGENTS:** Spec -> Code -> Review
> **STATUS:** Implemented
> **COMPLEXITY:** 5 — Complex (system-wide execution model change, all agents affected)
> **CREATED:** 2026-02-23
> **LAST UPDATED:** 2026-02-23
> **LANGUAGE:** N/A (Meta — Cue system rules, all languages affected)
> **DEPENDS ON:** `incremental-size-enforcement` (must be applied first)

---

## 1. Context & Goal

### What are we building?
A milestone-based incremental execution model for the Cue coding pipeline. This replaces the current "flat task list" approach with a two-tier structure:

- **Milestones** — Shippable capabilities (e.g., "File upload form works end-to-end")
- **Increments** — Tiny, verifiable code units within a milestone (e.g., "Create `validateFile()` function, returns `ValidationResult`")

Each increment follows a strict **implement → define expected output → test → verify → next** cycle, mimicking how a human developer works function-by-function.

### Why are we building it?
The `incremental-size-enforcement` spec solved "how big can files get?" but didn't address "how should work actually flow?". The current system has these gaps:

1. **Tasks are too coarse.** A plan step like "Implement main component" can hide 500+ lines of work with no intermediate verification. A human would never write 500 lines before checking if anything works.

2. **No I/O contracts between tasks.** Task 2 might depend on Task 1's output, but there's no explicit specification of what that output shape is. This causes interface mismatches caught only at review time.

3. **No execution state visibility.** The plan has no way to visualize where the coding agent is, what's been verified, and what remains. When a session is interrupted and resumed, context is lost.

4. **Tests are written per-task, not per-function.** The current test-first loop (engineering-workflow.md §3) writes tests for an entire task at once. For a task producing 200 lines across 3 functions, this means no verification of individual functions in isolation.

### Success Criteria
1. Every plan includes a Milestone → Increment decomposition with I/O contracts
2. The coding agent verifies output after every increment (not just every task)
3. Plans include an Execution State Machine showing flow between milestones
4. Review agents verify that increment-level I/O contracts were honored
5. The model works consistently across React, Go, and Python pipelines

---

## 2. The "Definition of Done"

### Required (All Must Pass)
- [ ] Engineering workflow defines the Milestone/Increment model with clear terminology
- [ ] Plan template includes Execution State Machine section and I/O contract format
- [ ] All 3 coding agents implement the increment-level verify loop
- [ ] All 3 spec agents require milestone decomposition with I/O contracts for complexity 3+
- [ ] All 3 review agents verify I/O contract adherence
- [ ] Existing test-first protocol (§3) is preserved and extended, not replaced
- [ ] No contradictions with `incremental-size-enforcement` rules

### Quality
- [ ] The model is practical — doesn't add ceremony for trivial (complexity 0-1) work
- [ ] Examples are concrete enough that an AI agent can follow them without ambiguity
- [ ] Terminology is consistent across all files

---

## 2A. Complexity Assessment

**Score:** 5/6

| Factor | Value | Weight |
|--------|-------|--------|
| Files touched/created | 10 files | 2 |
| New state domains | 1 (execution state model) | 1 |
| External dependencies | 0 | 0 |
| Reversibility | Easy (git revert, md files only) | 0 |
| User impact surface | System-wide (all agents) | 2 |

**Rigor Level:** Complex — bailout plan required, structured task list mandatory.

---

## 3. Technical Approach

### 3.1 The Two-Tier Model: Milestones and Increments

#### Milestone
A **shippable capability** — a feature or sub-feature that works end-to-end when completed. Corresponds roughly to a current "task" but with explicit entry/exit criteria.

Properties:
- Has a clear "demo sentence" — "After this milestone, you can [action] and see [result]"
- Produces one or more testable artifacts
- May contain 3–8 increments
- Estimated at 200–600 total lines across all increments

#### Increment
A **tiny, verifiable code unit** — typically one function, one type definition, one handler, or one small UI piece. This is the atomic unit of work.

Properties:
- Produces ~30–100 lines of new code (rarely more)
- Has a single, clear I/O contract: "Given [input], produces [output]"
- Is verified immediately after implementation (compile + test or manual check)
- Takes an AI coding agent one focused pass to complete

#### Relationship

```
Feature
├── Milestone 1: "User can upload a file"
│   ├── Increment 1.1: Define FileUpload types (I/O: none → FileUploadProps, FileState)
│   ├── Increment 1.2: Create validateFile() (I/O: File → ValidationResult)
│   ├── Increment 1.3: Create useFileUpload hook (I/O: FileUploadProps → FileState + handlers)
│   ├── Increment 1.4: Create FileDropZone UI (I/O: FileState → rendered drop zone)
│   └── Increment 1.5: Wire up and verify end-to-end
│
├── Milestone 2: "Upload shows progress"
│   ├── Increment 2.1: Add ProgressBar component (I/O: percent → rendered bar)
│   ├── Increment 2.2: Extend useFileUpload with progress tracking
│   └── Increment 2.3: Connect ProgressBar to upload state
│
└── Milestone 3: "Upload handles errors gracefully"
    ├── Increment 3.1: Define error types and messages
    ├── Increment 3.2: Add error handling to useFileUpload
    └── Increment 3.3: Create ErrorDisplay component
```

### 3.2 I/O Contracts

Every increment specifies what it consumes and what it produces. This is the mechanism that prevents interface mismatches.

Format in the plan:
```markdown
| Increment | Input | Output | Verify |
|-----------|-------|--------|--------|
| 1.1 Define types | (none) | `FileUploadProps`, `FileState`, `ValidationResult` types | Types compile, no errors |
| 1.2 `validateFile()` | `File` object | `ValidationResult` | Unit test: valid file → ok, too large → error, wrong type → error |
| 1.3 `useFileUpload` hook | `FileUploadProps` | `FileState` + `{ upload, cancel, reset }` handlers | Component test: renders without crash, state transitions correct |
| 1.4 `FileDropZone` UI | `FileState` + handlers | Rendered drop zone with drag/drop | Story shows all states: idle, dragging, uploading, complete |
| 1.5 Integration | All above | Working upload flow | E2E: select file → progress → success message |
```

#### I/O Contract Rules
1. **Types must be defined before they're consumed.** If Increment 1.3 needs `FileUploadProps`, then Increment 1.1 (which defines it) must come first.
2. **Output of one increment becomes input to the next.** The chain must be explicit — no hidden dependencies.
3. **The "Verify" column defines the test.** This replaces writing all tests upfront for a task; instead, each increment gets its own targeted verification.
4. **"Wire up" increments** (like 1.5) are integration checkpoints where everything is connected and verified end-to-end.

### 3.3 The Increment Execution Loop

This extends the existing test-first loop (engineering-workflow.md §3) to operate at the increment level:

```
For each Milestone:
  ┌─────────────────────────────────────────────────────────────┐
  │ For each Increment in this Milestone:                       │
  │                                                             │
  │  1. READ increment spec (I/O contract + verify condition)   │
  │  2. CHECK: Are input dependencies satisfied?                │
  │     ↳ If NO → preceding increment incomplete, fix first     │
  │  3. WRITE the verification (test/assertion/story)           │
  │     ↳ Based on the "Verify" column, not implementation      │
  │  4. IMPLEMENT the increment (~30-100 lines)                 │
  │  5. VERIFY:                                                 │
  │     ↳ Does it compile/parse without errors?                 │
  │     ↳ Does the test/story pass?                             │
  │     ↳ Does the output match the I/O contract?               │
  │  6. If VERIFY fails → fix implementation (not the contract) │
  │  7. LOG: Record in execution state (increment done, lines)  │
  │                                                             │
  │ After all increments:                                       │
  │  8. MILESTONE CHECK: Does the demo sentence work?           │
  │     ↳ Run milestone-level integration test                  │
  │     ↳ Verify all I/O contracts chain correctly              │
  │  9. LOG: Milestone complete in execution state               │
  └─────────────────────────────────────────────────────────────┘
```

### 3.4 Execution State Machine (Plan Visualization)

The plan includes a visual state machine that tracks progress. This serves three purposes:
1. **Resume context** — If a session is interrupted, the next session can see exactly where work stopped
2. **Review verification** — The review agent can trace the execution path and verify each step was done
3. **Dependency clarity** — Shows which increments feed into others

Format in the plan (maintained by the coding agent during execution):

```markdown
## Execution State

### Milestone 1: User can upload a file [✅ COMPLETE]
| # | Increment | Status | Lines | Verified |
|---|-----------|--------|-------|----------|
| 1.1 | Define FileUpload types | ✅ Done | 35 | Types compile |
| 1.2 | Create validateFile() | ✅ Done | 52 | 3/3 unit tests pass |
| 1.3 | Create useFileUpload hook | ✅ Done | 88 | Component renders, state transitions verified |
| 1.4 | Create FileDropZone UI | ✅ Done | 124 | Story: idle, dragging, uploading, complete states |
| 1.5 | Wire up + E2E verify | ✅ Done | 18 | E2E: file upload flow works |
| | **Milestone total** | | **317** | Demo: "User can drag a file, see it validate, and upload" ✅ |

### Milestone 2: Upload shows progress [🔄 IN PROGRESS]
| # | Increment | Status | Lines | Verified |
|---|-----------|--------|-------|----------|
| 2.1 | Add ProgressBar component | ✅ Done | 65 | Story: 0%, 50%, 100% states |
| 2.2 | Extend useFileUpload with progress | 🔄 Active | — | — |
| 2.3 | Connect ProgressBar to upload state | ⬚ Pending | — | — |

### Milestone 3: Upload handles errors [⬚ NOT STARTED]
(increments listed but not started)
```

### 3.5 When the Model Applies

| Complexity | Decomposition Level | State Machine |
|------------|--------------------|--------------:|
| 0-1 (Trivial) | Flat steps — no milestones/increments needed | No |
| 2 (Low Moderate) | Tasks with I/O contracts — single-tier, no milestones | Optional |
| 3 (Moderate) | Milestones with increments recommended | Recommended |
| 4-5 (Complex) | Milestones with increments required; I/O contracts mandatory | Required |
| 6 (Structural) | Milestones with increments required; each milestone phased | Required |

This avoids adding ceremony to trivial work while ensuring complex work gets the full treatment.

### 3.6 Size Estimation Heuristics (for Spec Agent)

When the Spec Agent creates milestones and increments, it estimates line counts using these heuristics:

| Code Unit | Typical Lines (React) | Typical Lines (Go) | Typical Lines (Python) |
|-----------|----------------------|--------------------|-----------------------|
| Type/interface definition | 10–30 | 15–40 | 10–25 |
| Pure function/utility | 15–50 | 20–60 | 15–50 |
| React hook | 40–100 | N/A | N/A |
| HTTP handler/route | 30–80 | 40–100 | 30–80 |
| Service method | 30–80 | 40–120 | 30–100 |
| UI component (small) | 40–80 | N/A | N/A |
| UI component (medium) | 80–150 | N/A | N/A |
| Test file per increment | 20–60 | 30–80 | 20–60 |

These are rough guides. The Coding Agent adjusts at runtime and sub-decomposes if an increment grows beyond ~100 lines.

---

## 3A. Bailout / Rollback Plan

### If This Fails:
- [ ] `git revert` the commit — all changes are `.md` files, no runtime impact
- [ ] Falls back cleanly to the flat task list model (which still works, just less rigorously)

---

## 4. Step-by-Step Execution

### Phase 1: Core Model in engineering-workflow.md

**Step 1:** Add §2A "Milestone & Increment Model" defining terminology, the two-tier structure, and applicability by complexity level.

**Done when:** §2A exists with Milestone/Increment definitions, relationship diagram, and complexity gating table.

**Step 2:** Extend §3 "Sequential Execution" to describe the increment-level verify loop (the 9-step loop from §3.3 above), alongside the existing task-level loop.

**Done when:** §3 contains both the existing task-level loop AND the new increment-level loop, with clear guidance on when each applies.

### Phase 2: Plan Template

**Step 3:** Add §4A "Execution State Machine" section template showing the milestone/increment tracking format.

**Done when:** §4A exists with the state machine table format and status markers.

**Step 4:** Add I/O Contract table format to §4 Step-by-Step Execution, showing how increments define their inputs and outputs.

**Done when:** §4 shows the I/O contract table as part of the milestone/increment decomposition example.

### Phase 3: Coding Agents

**Step 5:** Update `agent-coding.md` §1B to reference milestone/increment model for complexity 3+ and add increment execution instructions.

**Done when:** §1B references milestones/increments for complexity 3+, includes increment-level verify loop, and describes execution state updates.

**Step 6:** Update `agent-coding-go.md` with equivalent changes.

**Done when:** Go coding agent references milestones/increments for complexity 3+.

**Step 7:** Update `agent-coding-python.md` with equivalent changes.

**Done when:** Python coding agent references milestones/increments for complexity 3+.

### Phase 4: Spec Agents

**Step 8:** Update `agent-spec.md` §9 Constraints to require milestone decomposition with I/O contracts for complexity 3+, and include size estimation heuristics.

**Done when:** §9 has milestone/increment requirement, I/O contract format, and estimation heuristic table.

**Step 9:** Update `agent-spec-go.md` §9 with equivalent constraints.

**Done when:** Go spec agent requires milestone decomposition with I/O contracts for complexity 3+.

**Step 10:** Update `agent-spec-python.md` §9 with equivalent constraints.

**Done when:** Python spec agent requires milestone decomposition with I/O contracts for complexity 3+.

### Phase 5: Review Agents

**Step 11:** Update `agent-review.md` to include I/O contract verification and execution state audit.

**Done when:** Review agent checks that I/O contracts were honored and execution state was maintained.

**Step 12:** Update `agent-review-go.md` with equivalent verification.

**Done when:** Go review agent verifies I/O contracts and execution state.

**Step 13:** Update `agent-review-python.md` with equivalent verification.

**Done when:** Python review agent verifies I/O contracts and execution state.

---

## 5. Files to Modify

```
docs/_ai_system/standards/
├── engineering-workflow.md          # Steps 1-2

docs/_ai_system/templates/
├── plan-template.md                # Steps 3-4

docs/_ai_system/agents/
├── agent-coding.md                 # Step 5
├── agent-coding-go.md              # Step 6
├── agent-coding-python.md          # Step 7
├── agent-spec.md                   # Step 8
├── agent-spec-go.md                # Step 9
├── agent-spec-python.md            # Step 10
├── agent-review.md                 # Step 11
├── agent-review-go.md              # Step 12
├── agent-review-python.md          # Step 13
```

---

## 5A. File Budget

| File | Estimated New Lines | Notes |
|------|-------------------|-------|
| engineering-workflow.md | ~60 | New §2A + extend §3 |
| plan-template.md | ~50 | New §4A + I/O contract example |
| agent-coding.md | ~30 | Extend §1B |
| agent-coding-go.md | ~25 | Extend §1B equivalent |
| agent-coding-python.md | ~25 | Extend §1B equivalent |
| agent-spec.md | ~35 | Extend §9 + heuristics |
| agent-spec-go.md | ~20 | Extend §9 |
| agent-spec-python.md | ~20 | Extend §9 |
| agent-review.md | ~25 | New sub-pass |
| agent-review-go.md | ~20 | New sub-pass |
| agent-review-python.md | ~20 | New sub-pass |

---

## 6. Cue Decision Trace

| File | Type | Purpose |
|------|------|---------|
| `engineering-workflow.md` | Standard | Core execution model |
| `plan-template.md` | Template | Plan structure |
| `agent-coding.md` | Agent | React coding execution |
| `agent-coding-go.md` | Agent | Go coding execution |
| `agent-coding-python.md` | Agent | Python coding execution |
| `agent-spec.md` | Agent | React spec decomposition |
| `agent-spec-go.md` | Agent | Go spec decomposition |
| `agent-spec-python.md` | Agent | Python spec decomposition |
| `agent-review.md` | Agent | React review verification |
| `agent-review-go.md` | Agent | Go review verification |
| `agent-review-python.md` | Agent | Python review verification |
| `incremental-size-enforcement.md` | Plan (dependency) | Size thresholds referenced |

---

## 7. Changelog

| Date | Change | Agent |
|------|--------|-------|
| 2026-02-23 | Plan created from prior investigation discussion | Spec (manual) |
| 2026-02-23 | All 13 files implemented across 5 phases | Code (manual) |

## Jira Tracking
- **Story:** Pending (payload at `.jira/pending/create-story-milestone-execution-loop-1741132800.json`)
- **Generated by:** `/jira sync` retroactive scan
