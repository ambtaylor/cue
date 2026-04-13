# IMPLEMENTATION PLAN: incremental-size-enforcement

> **REQUIRED AGENTS:** Spec -> Code -> Review
> **STATUS:** Implemented
> **COMPLEXITY:** 4 — Complex (13 files, system-wide, cross-agent)
> **CREATED:** 2026-02-23
> **LAST UPDATED:** 2026-02-23
> **LANGUAGE:** N/A (Meta — Cue system rules, all languages affected)

---

## 1. Context & Goal

### What are we building?
A comprehensive size enforcement and incremental development model for the Cue agent system. This hardens all Spec, Coding, and Review agents across all three language pipelines (React, Go, Python) to prevent file bloat and enforce function-by-function incremental coding.

### Why are we building it?
During the flatland branch development, Cue agents allowed component files to grow far beyond targets without triggering decomposition:
- `Ingest.tsx` → 2,179 lines (target: 150-200)
- `ManageUseCase.tsx` → 832 lines
- `Prompts.tsx` → 710 lines

Root cause analysis identified 5 failure modes:
1. **Incremental growth blindness** — agents don't track cumulative file size across tasks
2. **Review agent too permissive** — "reject only if distinct concerns should be separated"
3. **No hard gate** — no circuit breaker at any line count
4. **No post-coding size report** — coding agent never reports final file sizes
5. **Single-pass review** — no dedicated structural audit for file sizes

Additionally, the task decomposition model (inherited from the vibe-engineering BUILD framework) constrains by **file count** (max 3 files) but has **zero constraints on line count**, allowing a task to produce thousands of lines across 3 files and still comply.

### Success Criteria
1. No agent can produce >500 lines in a single file without hitting a hard gate
2. Every plan includes line-count estimates for files
3. Every coding handoff includes a file-size summary
4. Review agents enforce consistent tiered thresholds across all languages
5. The execution model supports function-by-function incremental verification

---

## 2. The "Definition of Done"

### Required (All Must Pass)
- [ ] All 13 files modified with consistent, aligned rules
- [ ] Escape-hatch language removed from ALL files ("guideline not a law", "cohesion over arbitrary limits", "cohesion is king")
- [ ] Tiered thresholds defined and consistent across all 3 language pipelines
- [ ] Task decomposition uses line-count budgets, not just file-count limits
- [ ] Coding agents include file-size summary in handoff protocol
- [ ] Review agents include dedicated file-structure audit pass
- [ ] Spec agents include size estimation in constraints
- [ ] Plan template includes file budget section
- [ ] Debug protocol includes SIZE_CHECK action type

### Quality
- [ ] No contradictions between files (e.g., project-profile vs. agent-coding thresholds)
- [ ] Language-appropriate thresholds (Python allows slightly higher targets than React)
- [ ] Existing non-size-related content preserved exactly (no unintended changes)

---

## 2A. Complexity Assessment

**Score:** 4/6

| Factor | Value | Weight |
|--------|-------|--------|
| Files touched/created | 13 files | 2 |
| New state domains | 0 (rule changes only) | 0 |
| External dependencies | 0 | 0 |
| Reversibility | Easy (git revert) | 0 |
| User impact surface | System-wide (all agents) | 2 |

**Rigor Level:** Complex — bailout plan required, structured task list mandatory.

---

## 3. Technical Approach

### The New Model: Tiered Thresholds + Line Budgets

#### Language-Specific Thresholds

**React (TypeScript/TSX):**

| File Type | Target | WARN | REJECT | HARD STOP |
|-----------|--------|------|--------|-----------|
| Component | 150-200 | 300 | 500 | 800 |
| Hook | 80-120 | 200 | 300 | 500 |
| Utility | 50-100 | 150 | 250 | 400 |
| Types | 30-60 | 100 | 200 | 300 |

**Go:**

| File Type | Target | WARN | REJECT | HARD STOP |
|-----------|--------|------|--------|-----------|
| Service | 200-300 | 400 | 600 | 800 |
| Handler | 150-250 | 350 | 500 | 700 |
| Repository | 150-250 | 350 | 500 | 700 |
| Model/Types | 50-150 | 250 | 400 | 600 |

**Python:**

| File Type | Target | WARN | REJECT | HARD STOP |
|-----------|--------|------|--------|-----------|
| Service | 200-350 | 450 | 600 | 800 |
| Routes | 100-200 | 300 | 450 | 600 |
| Repository | 150-250 | 350 | 500 | 700 |
| Models/Schemas | 50-150 | 250 | 400 | 600 |

#### Threshold Definitions

| Level | Meaning | Action |
|-------|---------|--------|
| **Target** | Ideal range for new files | Aim here |
| **WARN** | Approaching limit; consider splitting | Log warning, continue |
| **REJECT** | Must justify OR decompose before proceeding | Coding agent must sub-decompose; Review agent rejects without justification |
| **HARD STOP** | Unconditional rejection; no justification accepted | Review agent auto-rejects; coding agent must split before writing |

### Task Decomposition: Line Budgets Replace File Counts

**Old model (from BUILD):**
> "Touch at most 3 files per task"

**New model:**
> "Each task should produce ~100-300 new/modified lines. If estimated output exceeds 300 lines, sub-decompose before coding."

The task table adds an "Est. Lines" column and the task log adds a "Lines" column for actuals.

### Extraction Playbook

When a file hits WARN or above, the coding agent applies this decision tree:

```
Is there a group of related helper functions?
  → Extract to [Component]Utils.ts / helpers.go / utils.py

Is there a distinct UI sub-section (React)?
  → Extract to components/[SubComponent].tsx

Is there a data-fetching or transformation concern?
  → Extract to use[Feature]Data.ts / service_queries.go / service_queries.py

Are there >5 type definitions?
  → Extract to [Feature].types.ts / types.go / types.py

Is there a distinct read vs. write concern?
  → Split into service_read / service_write pattern
```

### Coding Agent Handoff: File Size Summary

Every coding agent handoff MUST include:

```markdown
### File Size Summary
| File | Lines | Threshold | Status |
|------|-------|-----------|--------|
| Component.tsx | 185 | 200 Target | ✅ |
| useFeature.ts | 95 | 120 Target | ✅ |
| types.ts | 42 | 60 Target | ✅ |
```

### Review Agent: Dedicated File Structure Audit

A new structured sub-pass is added to all review agents:

```
§B File Structure Audit (runs on every review):
1. Inventory: List all files with line counts
2. Apply tiered thresholds per language
3. Verify decomposition structure exists (components/ subdirectories)
4. Cross-check against plan's file budget (if present)
5. Result: PASS / WARN (with recommendations) / REJECT (with required splits)
```

### Spec Agent: Size Estimation

All spec agents add to their constraints:
- Estimate line counts for each file in Step-by-Step Execution
- If any file estimated >REJECT threshold: decompose at spec time
- For complexity 3+: include a File Budget section in the plan

### Plan Template: File Budget Section

New section added after Step-by-Step Execution:

```markdown
## 5A. File Budget (Complexity 3+ Required)
| File | Estimated Lines | Target | If Over Target |
|------|----------------|--------|----------------|
| [Component].tsx | ~180 | 200 | Split [SubA] + [SubB] |
```

### Debug Protocol: SIZE_CHECK Action Type

New action type added for trace mode:

```
* `SIZE_CHECK` - File size verification or threshold decision
```

---

## 3A. Bailout / Rollback Plan

### If This Fails, Here's How to Reverse It:
- [ ] `git revert` the commit containing these changes
- [ ] All changes are to `.md` files only — no runtime impact

### Data Impact:
- [ ] No data migration needed — simple revert

---

## 4. Step-by-Step Execution

### Phase 1: Core Model (Establishes the foundational rules all agents reference)

**Step 1: `engineering-workflow.md`**
- Replace "ideally 1-3 files" with line-budget constraint (~100-300 lines per task)
- Add "Task Sizing Constraint" subsection to §2
- Add "Lines" column to task log format in §5
- **Done when:** §2 mentions line budgets, §5 task log has lines column, no "1-3 files" as primary constraint

**Step 2: `plan-template.md`**
- Replace "cohesion over arbitrary limits" in §2 DoD with hard threshold language
- Add §5A "File Budget" section template
- Replace monolithic "Implement main component" step with decomposed example
- **Done when:** DoD references thresholds, §5A exists, Phase 2 example shows decomposed steps

**Step 3: `project-profile.md`**
- Replace §4 "Principle" paragraph with enforceable threshold language
- Remove "not hard limits", "cohesion matters more than line count", "never split just to hit a number"
- **Done when:** §4 principle references tiered thresholds, no escape-hatch language remains

### Phase 2: Coding Agents (Adds size gates, extraction playbook, handoff reporting)

**Step 4: `agent-coding.md` (React)**
- Replace §5 "Sustainable File Size Rule" with tiered thresholds table + extraction playbook
- Add "Est. Lines" column to §1B task decomposition table
- Add per-task size gate (§1C or inline)
- Add File Size Summary to §7/§10 Handoff Protocol
- Update §9 Code Quality Checklist file-size item
- **Done when:** §5 has threshold table, task table has Est. Lines, handoff has size summary, no "guideline not a law"

**Step 5: `agent-coding-go.md`**
- Replace §2 "Sustainable File Size Rule" with Go-specific tiered thresholds + extraction playbook
- Add file size summary to §7 Handoff Protocol
- Update §6 Code Quality Checklist
- **Done when:** §2 has threshold table, handoff has size summary, no "guideline not a law" or "Cohesion is King"

**Step 6: `agent-coding-python.md`**
- Replace §2 "Sustainable File Size Rule" with Python-specific tiered thresholds + extraction playbook
- Add file size summary to §7 Handoff Protocol
- Update §6 Code Quality Checklist
- **Done when:** §2 has threshold table, handoff has size summary, no "guideline not a law" or "Cohesion is King"

### Phase 3: Review Agents (Adds structural audit pass, consistent thresholds)

**Step 7: `agent-review.md` (React)**
- Replace §B File Size Check (line 52) with dedicated File Structure Audit sub-pass
- Add tiered threshold enforcement
- Update §8 Common Rejection Reasons with specific line-count thresholds
- **Done when:** §B has structured audit with inventory + thresholds, no "reject only if distinct concerns"

**Step 8: `agent-review-go.md`**
- Replace §A "God Object" Check with Go-specific tiered threshold audit
- Add §7 Common Rejection Reasons entry for file size
- **Done when:** §A has threshold table, FLAG/REJECT/HARD STOP tiers defined, consistent with Go coding agent

**Step 9: `agent-review-python.md`**
- Replace §C Module Size with Python-specific tiered threshold audit
- Align thresholds with Python coding agent
- **Done when:** §C has threshold table, consistent with Python coding agent thresholds

### Phase 4: Spec Agents (Adds size estimation to planning)

**Step 10: `agent-spec.md` (React)**
- Add size estimation requirements to §9 Constraints
- Update §4A Complexity Scoring to reference file budget
- Update §7 Output Format DoD to remove "cohesion over arbitrary limits"
- **Done when:** §9 has "estimate line counts" constraint, DoD references thresholds

**Step 11: `agent-spec-go.md`**
- Add size estimation requirements to §9 Constraints
- **Done when:** §9 has "estimate line counts" and decomposition trigger for >REJECT threshold

**Step 12: `agent-spec-python.md`**
- Add size estimation requirements to §9 Constraints
- **Done when:** §9 has "estimate line counts" and decomposition trigger for >REJECT threshold

### Phase 5: Supporting

**Step 13: `debug-protocol.md`**
- Add `SIZE_CHECK` to Action Types list in §3
- Add example trace entry showing a size check
- **Done when:** §3 includes SIZE_CHECK with description, example shows usage

---

## 5. Files to Modify

```
docs/_ai_system/standards/
├── engineering-workflow.md          # Step 1
├── project-profile.md              # Step 3

docs/_ai_system/templates/
├── plan-template.md                # Step 2

docs/_ai_system/agents/
├── agent-coding.md                 # Step 4
├── agent-coding-go.md              # Step 5
├── agent-coding-python.md          # Step 6
├── agent-review.md                 # Step 7
├── agent-review-go.md              # Step 8
├── agent-review-python.md          # Step 9
├── agent-spec.md                   # Step 10
├── agent-spec-go.md                # Step 11
├── agent-spec-python.md            # Step 12

docs/_ai_system/standards/
├── debug-protocol.md               # Step 13
```

---

## 6. Cue Decision Trace

| File | Type | Purpose |
|------|------|---------|
| `.cursorrules` | Supervisor | Routing & language detection |
| `project-profile.md` | Standard | Tech stack constraints |
| `engineering-workflow.md` | Standard | Task decomposition & execution |
| `agent-coding.md` | Agent | React coding rules |
| `agent-coding-go.md` | Agent | Go coding rules |
| `agent-coding-python.md` | Agent | Python coding rules |
| `agent-review.md` | Agent | React review rules |
| `agent-review-go.md` | Agent | Go review rules |
| `agent-review-python.md` | Agent | Python review rules |
| `agent-spec.md` | Agent | React spec rules |
| `agent-spec-go.md` | Agent | Go spec rules |
| `agent-spec-python.md` | Agent | Python spec rules |
| `debug-protocol.md` | Standard | Trace logging |
| `plan-template.md` | Template | Plan structure |
| `build-constitution.md` (vibe-engineering) | External Reference | Source of inherited BUILD rules |
| `build-contractor.md` (vibe-engineering) | External Reference | Source of task decomposition rules |

**Agent:** Investigation initiated via `/review`, spec created manually
**Language Context:** All (React, Go, Python — system-wide)

---

## 7. Changelog

| Date | Change | Agent |
|------|--------|-------|
| 2026-02-23 | Root cause analysis complete | Review (investigation) |
| 2026-02-23 | Holistic audit of all 49 Cue files complete | Review (investigation) |
| 2026-02-23 | Plan created | Spec (manual) |
| 2026-02-23 | All 13 files implemented across 5 phases | Code (manual) |

## Jira Tracking
- **Story:** Pending (payload at `.jira/pending/create-story-incremental-size-enforcement-1741132800.json`)
- **Generated by:** `/jira sync` retroactive scan
