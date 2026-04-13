# Engineering Workflow Standard

> **SYSTEM ROLE:** Prevents "vibe coding" by enforcing scope discipline, sequential task execution, and test-first validation. All Agents must follow this standard.
> **Applies To:** All Languages (React, Python, Angular)
> **Referenced By:** `agent-spec.md`, `agent-coding.md`, `agent-review.md`

---

## 0. STRUCTURED REASONING GATE (All Agents — Mandatory, No Exceptions)

> **Dependency:** Requires the `sequential-thinking` MCP server (auto-configured by Cue install).
> **Rule:** Every agent activation MUST begin with a `sequentialthinking` call. There is no complexity threshold.

### Why This Is Mandatory on Every Task

The AI cannot reliably self-assess task complexity. A task that appears trivial at first glance often involves hidden complexity that only surfaces mid-execution. By that point, the agent is committed to a flawed approach and enters a blind retry loop. Structured thinking upfront is cheaper than 20 wasted iterations.

There is **no escape hatch**. The agent does not get to decide "this is easy enough to skip." Every `/spec`, `/code`, `/review`, and `/sec` activation begins with structured reasoning.

### Required First Call (Before Any Output)

The agent's **first action** after loading standards must be a `sequentialthinking` call that:

1. **Decomposes** the task into concrete steps
2. **Identifies** files, components, or systems that will be touched
3. **Surfaces** risks, edge cases, or dependencies that could cause iteration loops
4. **Produces** a clear execution sequence before any file is created or modified

| Agent | First-Call Focus |
|-------|-----------------|
| **Spec** | Scope boundaries, system layers involved, complexity drivers, decomposition strategy |
| **Code** | Files to touch, dependency order, potential failure points, test strategy |
| **Review** | Review dimensions, cross-task interactions, regression risk areas |
| **Security** | Attack surface, threat vectors, scan strategy, risk ranking |

### Continued Use During Execution

Agents MUST also invoke `sequentialthinking` when:
- An approach fails and diagnosis is needed
- A decision point has multiple valid paths
- The agent is about to retry something that already failed
- Cross-file or cross-layer reasoning is required

### Retry Circuit Breaker (HARD RULE)

**If the same fix is attempted twice and fails both times, the agent MUST STOP.** Before the third attempt:
1. Call `sequentialthinking` to analyze why the previous attempts failed
2. Identify what assumption was wrong
3. Produce a fundamentally different approach
4. Only then proceed

Retrying the same approach more than twice without structured reassessment is a **protocol violation**.

### Invocation Pattern

```
Call sequentialthinking:
  thought: "Step 1: [describe current reasoning step]"
  thoughtNumber: 1
  totalThoughts: [estimated total]
  nextThoughtNeeded: true

  ... iterate until nextThoughtNeeded: false
```

Use `isRevision: true` and `revisesThought: N` to correct earlier reasoning. Use `branchFromThought: N` and `branchId: "alternative-X"` to explore alternative paths.

### Graceful Degradation

If the MCP tool is unavailable (tool call fails), agents:
1. Log: "⚠️ sequential-thinking MCP not available — falling back to inline reasoning"
2. Perform equivalent inline reasoning (numbered steps in output) before proceeding
3. Suggest: "Run `/install` or `/update` to configure required MCP servers"
The workflow is not blocked, but the structured reasoning step is still performed inline.

---

## 1. SCOPE ANALYSIS GATE (Spec Agent — Mandatory)

Before creating any specification, the Spec Agent MUST analyze the user's request for scope boundaries.

### Detection Rules

A request contains **multiple scopes** when it includes any of:
- Two or more distinct features ("add ingestion AND enhance image processing")
- Work across different system layers ("update the API and redesign the frontend")
- Unrelated concerns in one prompt ("fix the auth flow and add a new dashboard widget")
- Mixed new-feature and enhancement work ("create X and improve Y")

### Procedure

1. **Analyze:** Parse the user's request for distinct scopes using the indicators above
2. **If single scope:** Proceed normally to plan creation
3. **If multiple scopes detected:**
   a. Present the split to the user:
   ```
   I've identified [N] distinct scopes in this request:

   **Story A:** [Feature/Enhancement 1] — [brief description]
   **Story B:** [Feature/Enhancement 2] — [brief description]

   Each should be spec'd, coded, reviewed, and tested independently.
   Which would you like to start with?
   ```
   b. Wait for the user to choose before proceeding
   c. Create a separate plan for each scope (do not combine into one plan)

### Skip Conditions
- Trivial requests (complexity 0-1) where the "multiple scopes" are tightly coupled steps of one atomic change
- User explicitly says "I want these together" after being shown the split

---

## 2. TASK DECOMPOSITION PROTOCOL (Spec Agent + Coding Agent)

> **Applies to:** New features, refactors, enhancements, and migrations. All coding work — whether greenfield or modifying existing code — uses the same decomposition and execution discipline.

### Spec Agent Responsibility
The Spec Agent's "Step-by-Step Execution" section in the plan MUST decompose work into **individually testable tasks**. Each task should:
- Produce approximately **100–300 new/modified lines** of code (see Task Sizing below)
- Have a clear "done when" condition that can be verified without running the full app
- Be independently committable (the app compiles and doesn't break after each task)

### Task Sizing Constraint
File count is a secondary signal; **line count is the primary constraint.** A task touching 2 files but producing 800 lines is too large. A task touching 5 files but changing 10 lines each is fine.

| Estimated Output | Action |
|-----------------|--------|
| ≤300 lines | Proceed as a single task |
| 300–500 lines | Sub-decompose into 2+ smaller tasks before coding |
| >500 lines | Mandatory split — this is multiple tasks masquerading as one |

The Spec Agent estimates line counts during planning. The Coding Agent verifies estimates at execution time and sub-decomposes if actuals exceed 300 lines.

### Coding Agent Responsibility
The Coding Agent reads the plan's task list and executes tasks **sequentially**. See Section 3 for the execution loop.

---

## 2A. MILESTONE & INCREMENT MODEL (Complexity 3+ — Mandatory)

For complexity 3+ plans, the flat task list is refined into a two-tier structure:

### Definitions

**Milestone** — A shippable capability that works end-to-end. Has a "demo sentence": *"After this milestone, you can [action] and see [result]."* Contains 3–8 increments. Estimated at 200–600 total lines.

**Increment** — A tiny, verifiable code unit: one function, one type definition, one handler, or one small UI piece. Produces ~30–100 lines. Has a single I/O contract: "Given [input], produces [output]." Is verified immediately after implementation.

### Structure

```
Feature
├── Milestone 1: "User can upload a file"
│   ├── Increment 1.1: Define types (→ FileUploadProps, FileState)
│   ├── Increment 1.2: validateFile() (File → ValidationResult)
│   ├── Increment 1.3: useFileUpload hook (Props → State + handlers)
│   ├── Increment 1.4: FileDropZone UI (State → rendered component)
│   └── Increment 1.5: Wire up + E2E verify
│
├── Milestone 2: "Upload shows progress"
│   └── (increments...)
└── Milestone 3: "Upload handles errors"
    └── (increments...)
```

### I/O Contracts

Every increment specifies what it consumes and produces:

| Increment | Input | Output | Verify |
|-----------|-------|--------|--------|
| 1.1 Define types | (none) | `FileUploadProps`, `FileState` types | Types compile |
| 1.2 `validateFile()` | `File` object | `ValidationResult` | Unit test: valid → ok, invalid → error |
| 1.3 `useFileUpload` hook | `FileUploadProps` | `FileState` + handlers | Component test: state transitions |
| 1.4 `FileDropZone` UI | `FileState` + handlers | Rendered drop zone | Story: idle, dragging, uploading states |
| 1.5 Integration | All above | Working upload flow | E2E: select file → upload → success |

**Rules:**
1. Types must be defined before they're consumed — order increments by dependency
2. Output of one increment becomes input to the next — the chain must be explicit
3. The "Verify" column defines the test — this is what the coding agent writes before implementing
4. "Wire up" increments are integration checkpoints verifying the milestone end-to-end

### Applicability

| Complexity | Decomposition | State Machine |
|------------|--------------|---------------|
| 0–1 | Flat steps, no milestones needed | No |
| 2 | Tasks with I/O contracts (single-tier) | Optional |
| 3 | Milestones + increments recommended | Recommended |
| 4–5 | Milestones + increments required | Required |
| 6 | Milestones required, each phased independently | Required |

---

## 2B. MILESTONE ISOLATION RULE (Complexity 3+ — Mandatory)

For complexity 3+ features, each milestone MUST be executed in its own Code Agent context (subagent boundary in Orchestrated mode, chat session in Direct mode). This prevents context exhaustion and ensures external verification between milestones.

### Flow

#### Orchestrated Mode

```
Spec Agent creates plan with milestones
  → Orchestrator spawns Code subagent: Milestone 1 only → Result
  → Orchestrator spawns Review subagent: Review Milestone 1 → Result
  → Orchestrator spawns Code subagent: Milestone 2 only → Result
  → ... until all milestones complete
  → Orchestrator spawns Final Review subagent: Integration review
```

#### Direct Mode (bare `/spec`, `/code`, `/review`)

```
Spec Agent creates plan with milestones
  → Code Agent Chat 1: Milestone 1 only → Handoff
  → Review Agent Chat 2: Review Milestone 1 → Handoff
  → Code Agent Chat 3: Milestone 2 only → Handoff
  → ... until all milestones complete
  → Final Review Agent Chat: Integration review
```

### Rules

1. **One milestone per agent context** — in Orchestrated mode, a Code subagent MUST NOT implement more than one milestone; in Direct mode (bare `/code`), a Code Agent chat session MUST NOT implement more than one milestone
2. **Handoff between milestones is mandatory** — the Code Agent produces a handoff after each milestone
3. **Review between milestones is recommended** — for complexity 4+, a Review Agent pass between milestones is REQUIRED (not just recommended)
4. **Context isolation** — each new agent context (subagent boundary in Orchestrated mode, new chat in Direct mode) re-reads the plan and picks up where the previous milestone left off via the plan's Execution State

### Why This Exists

The transcript evidence shows that coding all milestones in a single agent context leads to:
- Context exhaustion (Cursor auto-summarizes, losing prior context)
- Self-certification without verification ("all 17 increments verified" with no external proof)
- Accumulated errors that compound across milestones
- No opportunity for course correction until all work is "done"

### Applicability

| Complexity | Milestone Isolation |
|------------|-------------------|
| 0–2 | Not required (single agent context is fine) |
| 3 | Required — one milestone per agent context (subagent boundary in Orchestrated mode, chat session in Direct mode) |
| 4–5 | Required — one milestone per agent context + mandatory review between milestones |
| 6 | Required — one phase per agent context (phases contain milestones) |

---

## 3. SEQUENTIAL EXECUTION WITH TEST-FIRST VALIDATION (Coding Agent — Mandatory)

### The Loop

For each task in the plan's execution steps:

```
┌─────────────────────────────────────────────┐
│ 1. READ task spec from plan                 │
│ 2. WRITE test assertions (from spec)        │
│    ↳ Tests describe WHAT should happen       │
│    ↳ Tests are locked before implementation  │
│ 3. WRITE implementation to pass the tests   │
│ 4. RUN tests                                │
│    ↳ If PASS → commit, move to next task    │
│    ↳ If FAIL → fix implementation, NOT tests │
│      (unless spec was genuinely wrong)       │
│ 5. LOG completion in plan's task log         │
└─────────────────────────────────────────────┘
```

### Test-First Rules

1. **Tests come from the spec, not from the code.** The test file is written BEFORE the implementation. This prevents the AI from writing tests that validate its own assumptions rather than the spec's requirements.

2. **Tests are locked after step 2.** Once test assertions are written, they should not be modified during step 3 (implementation). If a test needs to change, it means the spec was wrong — go back to the spec and update it first.

3. **Fix implementation, not tests.** When tests fail after implementation, the default action is to fix the implementation. Modifying tests to make them pass is forbidden unless the spec itself was incorrect (in which case, document why in the task log).

### Test Level by Task Type

Not every task needs the same level of testing:

| Task Type | Test Level | Example |
|-----------|-----------|---------|
| Model/type/schema change | Unit test | Validate shape, constraints, defaults |
| Utility/helper function | Unit test | Input/output assertions |
| API endpoint/service | Integration test | Request/response contract |
| React component (logic) | Component test | Render + interaction assertions |
| React component (visual) | Storybook story | Visual state coverage |
| Cross-boundary user flow | E2E test (selective) | Critical path only |

### When Test-First Is Not Practical

Some tasks are inherently hard to test first (e.g., pure CSS/styling changes, config file updates, documentation). For these:
- Skip the test-first loop
- Mark the task as `[no-test]` in the task log with a brief reason
- The Review Agent verifies these manually

### Increment-Level Execution (Complexity 3+ — extends the loop above)

When the plan uses milestones and increments (§2A), the coding agent executes at the **increment** level — verifying after each function, not just each task:

```
For each Milestone:
  ┌──────────────────────────────────────────────────────────────────┐
  │ FOR EACH INCREMENT:                                              │
  │                                                                  │
  │  a. VERIFY INPUT: Is prior increment's output available?         │
  │     ↳ If NO → preceding increment is incomplete, fix first       │
  │  b. WRITE test for this increment's expected output              │
  │     ↳ Based on the "Verify" column in the I/O contract           │
  │  c. IMPLEMENT the increment (~50-200 lines of new code)          │
  │  d. VERIFY OUTPUT: Run test, check result matches I/O contract   │
  │  e. VERIFY INTEGRATION: Does it work with prior increments?      │
  │  f. SIZE CHECK: Any file crossed a threshold?                    │
  │     ↳ Over REJECT threshold → EXTRACT before next increment      │
  │     ↳ Over WARN threshold → LOG warning in execution state       │
  │  g. If FAIL → fix implementation, not the contract               │
  │     ↳ (unless the spec/contract was genuinely wrong)             │
  │  h. LOG: Increment complete, actual lines, size status           │
  │  i. UPDATE execution state machine in plan file                  │
  │                                                                  │
  │ After all increments in this milestone:                          │
  │  j. MILESTONE GATE: Does the milestone's demo sentence work?     │
  │     ↳ Run milestone-level integration test                       │
  │     ↳ Verify all I/O contracts chain correctly                   │
  │  k. UPDATE milestone status: ✅ Verified                          │
  │  l. PROCEED to next milestone                                    │
  └──────────────────────────────────────────────────────────────────┘
```

This is the human-like pattern: *"I created function X, let me verify X works. Good. Now I'll implement function Y which uses X's output, and verify Y handles it correctly."*

Step (f) is critical — it's the runtime size gate that catches file growth before it becomes unmanageable. Without it, the coding agent can add "just 20 more lines" across many increments until a file silently passes WARN and hits REJECT.

---

## 3A. BUILD VERIFICATION GATE (Mandatory Before Handoff)

Before producing any handoff, the Code Agent MUST run the project's build toolchain and report actual results. Self-assessed claims ("zero errors") without running the toolchain are a protocol violation.

### Required Checks

| # | Check | React/TypeScript | Angular | Python |
|---|-------|-----------------|---------|--------|
| 1 | Type checker | `tsc --noEmit` | `ng build` | `mypy .` or `pyright` |
| 2 | Linter | `eslint .` | `ng lint` | `ruff check .` or `flake8` |
| 4.5 | Dependency boundary validation | `depmap_validate` (`depmap-toolkit` skill) — e.g. `npx depcruise --config .dependency-cruiser.cjs src --output-type err` | Same as React/TS when the app is TS-based | `lint-imports` (import-linter) |
| 3 | Tests | `vitest run` or `jest` | `ng test` | `pytest` |
| 4 | Dev server / build | `npm run dev` (confirm compiles) | `ng serve` | `uvicorn` / `python -m app` |
| 5 | Browser verify | `browser-verify` skill | `browser-verify` skill | N/A |
| 6 | QA (global baseline) | `generalPurpose` + `qa-{lang}.md` | `generalPurpose` + `qa-{lang}.md` | `generalPurpose` + `qa-{lang}.md` |
| 7 | QA Resilience | `generalPurpose` + `qa-resilience-{lang}.md` | `generalPurpose` + `qa-resilience-{lang}.md` | `generalPurpose` + `qa-resilience-{lang}.md` |
| 8 | Architecture check | `dac_validate workspace.dsl` (if DSL modified) | `dac_validate workspace.dsl` (if DSL modified) | `dac_validate workspace.dsl` (if DSL modified) |

> **Check #4.5 applicability:** Run when the task touches **application source** in a spoke that has boundary tooling configured (`.dependency-cruiser.cjs` and/or import-linter in `pyproject.toml`). Skip with **"N/A — hub-only / no spoke codebase"** for Cue-only doc or registry work, or **"N/A — boundary config not yet present"** when onboarding (document in Issue Register). Executes **after** Linter (check 2) and **before** Tests (check 3). See `dependency-architecture.md` and `.cursor/skills/depmap-toolkit/SKILL.md`.
>
> **Check #5 applicability:** Browser verify is required when the feature involves UI rendering that can be verified in a browser (components, routes, layouts, styling, user interactions). Skip with "N/A — no UI rendering" for backend-only changes, type-only changes, config updates, or CLI tools.
>
> **Check #6–7 applicability (Orchestrated QA pipeline):** After Review passes, the Orchestrator auto-dispatches **QA** first (via `Task(subagent_type: "generalPurpose")` — subagent reads `qa-{lang}.md`). **QA Resilience** runs only after QA **PASS** (or N/A). **QA is MANDATORY** — skipping is a protocol violation (only exception: CUE language). Both are skipped for backend-only UI-n/a work and for **CUE** language context. See `agent-shared-lifecycle.md` §11A.
>
> **Check #8 applicability:** Architecture check is required when the task modifies `workspace.dsl` or any DaC artifact. Skip with "N/A — no DSL changes" for tasks that don't touch architecture diagrams. When any Code Agent (any language) modifies files matching `src/services/**`, `src/api/routers/**`, or `Dockerfile*`, the handoff SHOULD note "Architecture Impact: flagged for DaC update" so the next phase can assess whether a `/dac code` update is needed.

### Rules

1. **Checks 1, 2, 4.5, 3, and 4 MUST pass** (type check, lint, dependency boundaries where applicable, tests, dev server/build) before the handoff block is produced. **Check 5 MUST pass** when the feature includes UI rendering (see applicability note above). **Checks 6–7** are satisfied when the Orchestrator's **QA** and **QA Resilience** subagents have run and recorded results for applicable UI features (see check #6–7 applicability; N/A for backend-only or CUE context; QA Resilience does not run until QA passes). **Check 8 MUST pass** when the task modifies `workspace.dsl`.
2. If any check fails, the Code Agent MUST fix the issue or honestly report what failed and why
3. The handoff MUST include the **actual output** (or a summary) from each check, not self-assessed claims
4. If the project does not have a particular check configured (e.g., no linter), note "N/A — not configured" rather than skipping silently
5. **Browser verify loop:** If check #5 fails, the Code Agent reads the failure report (which includes remediation hints), diagnoses the root cause, applies a fix, and re-runs browser-verify. Maximum 3 iterations before escalating to human. See the `browser-verify` skill for the full JSON report schema and action syntax.
6. **QA pipeline:** QA (global baseline) runs first; QA Resilience runs only after QA passes. QA is MANDATORY (skip only for CUE). Failures on either layer use the Orchestrator remediation loop (max 3 cycles) per `agent-orchestrator.md`.

### Handoff Build Report Format

```markdown
### Build Verification:
| Check | Command | Result | Notes |
|-------|---------|--------|-------|
| Type check | `tsc --noEmit` | ✅ 0 errors | |
| Lint | `eslint .` | ✅ 0 warnings | |
| Dependency boundaries (4.5) | `depmap_validate` or `lint-imports` / `depcruise --validate` | ✅ 0 violations | Or N/A — hub-only / no spoke / config not scaffolded |
| Tests | `vitest run` | ✅ 14/14 pass | |
| Dev server | `npm run dev` | ✅ Compiled successfully | Confirmed on localhost:5173 |
| Browser verify | `browser-verify` skill | ✅ PASS | Screenshots: ./browser-verify-out/before.png, after.png; Network: 4 API calls, all 2xx; Console errors: 0; DOM: 3/3 selectors visible |
| QA (global baseline) | `generalPurpose` + `qa-{lang}.md` (Orchestrator) | ✅ PASS | Layer: L1; or N/A — no UI rendering / CUE context |
| QA Resilience | `generalPurpose` + `qa-resilience-{lang}.md` (Orchestrator) | ✅ PASS | Layer: L2; or N/A — same as QA (QA Resilience skipped when QA N/A or CUE) |
| Architecture check | `dac_validate workspace.dsl` | ✅ 0 errors | Or: N/A — no DSL changes |
```

> For non-UI changes, the Browser verify row should read: `N/A — no UI rendering`.
> For non-UI changes or CUE context, the **QA** and **QA Resilience** rows should read: `N/A — no UI rendering` or `N/A — CUE language context` as applicable (QA Resilience is not run until QA passes when QA applies).
> For non-DSL changes, the Architecture check row should read: `N/A — no DSL changes`.

### Enforcement

The Review Agent (Pass 5) MUST verify that this build report is present in the handoff. If the build report is missing or contains self-assessed claims without evidence, the Review Agent MUST REJECT. For UI features, the browser verify row MUST include screenshot paths and network summary — not just "PASS".

---

## 3B. VERIFICATION CONTRACT PROTOCOL (Spec Agent — Mandatory for Complexity 2+)

The Verification Contract defines what constitutes **sufficient evidence** that a feature works. Without it, agents default to shallow checks (type checker passes, dev server starts) and classify findings as "good enough" instead of "broken."

### The Problem It Solves

Requiring "evidence" without defining "right evidence" creates an escape hatch: the agent provides *some* screenshot or *some* test result and declares victory. A Verification Contract closes this gap by pre-defining every observation that must be true for the feature to be considered working.

### Who Creates It

| Agent | Responsibility |
|-------|---------------|
| **Spec Agent** | Generates the Verification Contract with Command column as part of the plan output. Promotes project-specific regression checklists where they exist. |
| **Code Agent** | Executes each Command in the contract, fills the Result and Executed By columns directly in the plan file. |
| **Review Agent** | Independently re-executes contract commands, writes its own Result rows. Partial execution = REJECT. |

### Contract Format (in Plan Output)

The Verification Contract is the **single source of truth** for what to verify, how to verify it, and what the results were. Each table includes a `Command` column specifying the exact tool invocation, a `Result` column filled by the executing agent, and an `Executed By` column recording which agent ran it.

> **Architectural Principle:** Handoffs do NOT carry verification evidence. Agents read the contract from the plan, execute the commands, and write results directly back into the plan. The plan is both the instruction set and the audit trail.

```markdown
## Verification Contract

### Required Flows
| # | Flow | Entry Action | Expected Outcome | Severity | Command | Result | Executed By |
|---|------|-------------|-----------------|----------|---------|--------|-------------|
| 1 | [flow name] | [what user does] | [what should happen] | REJECT | `Shell: npx playwright test e2e/[flow].spec.ts` | — | — |

### Required DOM State (after flow completes)
| # | Selector | Expected State | Severity | Command | Result | Executed By |
|---|----------|---------------|----------|---------|--------|-------------|
| 1 | [data-testid or role] | [visible / enabled / contains text X] | REJECT | `browser-verify --selectors [selector] --route [route]` | — | — |

### Required API Calls (during flow)
| # | Method + Path | Expected Response | Severity | Command | Result | Executed By |
|---|--------------|------------------|----------|---------|--------|-------------|
| 1 | [POST /api/...] | [2xx] | REJECT | `browser-verify --expected-apis [method path] --route [route]` | — | — |

### Toggle/State Invariants
| # | Condition | Expected State | Severity | Command | Result | Executed By |
|---|-----------|---------------|----------|---------|--------|-------------|
| 1 | [when X happens] | [Y should be true] | REJECT | `browser-verify --actions [trigger] --selectors [invariant-check]` | — | — |

### Build Verification
| # | Check | Command | Expected | Severity | Result | Executed By |
|---|-------|---------|----------|----------|--------|-------------|
| 1 | Type check | `Shell: tsc --noEmit` | 0 errors | REJECT | — | — |
| 2 | Lint | `Shell: eslint .` | 0 errors | REJECT | — | — |
| 4.5 | Dependency boundaries | `Shell: depmap_validate` (spoke root) or equivalent | 0 violations | REJECT | — | — |
| 3 | Tests | `Shell: vitest run` | All pass | REJECT | — | — |
| 4 | Dev server | `Shell: npm run dev` | Compiles | REJECT | — | — |
| 5 | Browser verify | `browser-verify --url [url] --route [route] --selectors [selectors]` | PASS | REJECT (UI) / N/A (backend) | — | — |
```

### Column Definitions

| Column | Written By | When |
|--------|-----------|------|
| **Command** | Spec Agent | During plan creation — specifies the exact tool call to run |
| **Result** | Code Agent (first pass), Review Agent (independent re-execution) | After executing the command — actual output (exit code, pass/fail, screenshot path, HAR summary) |
| **Executed By** | The agent that ran the command | When writing the Result — records `Code Agent` or `Review Agent` with ISO timestamp |

### Result Format

Results MUST include verifiable output, not self-assessed claims:

| Good Result | Bad Result (REJECT) |
|-------------|-------------------|
| `✅ 0 errors (tsc output: 0 diagnostics)` | `✅ clean` |
| `✅ 47/47 pass (vitest output attached)` | `✅ all tests pass` |
| `✅ PASS — screenshot: ./verify-out/flow1.png, HAR: 3 APIs all 2xx` | `✅ looks good` |
| `❌ FAIL — 2 errors: TS2345 in App.tsx:42, TS2304 in types.ts:8` | `❌ some errors` |

### Severity Is Pre-Defined — No Runtime Downgrades

The contract's "Severity" column removes the agent's ability to downgrade findings at execution time. If the contract says a broken toggle is REJECT, the Code Agent cannot reclassify it as "acceptable" or ask the user "is this fine?" This prevents the "it doesn't work but is that okay?" anti-pattern.

### Promotion of Existing Checklists

If the project has an existing regression checklist (e.g., `ui-state-regression-checklist.md`), the Spec Agent SHOULD promote its relevant sections into the Verification Contract rather than writing from scratch. This ensures project-specific institutional knowledge is consumed by the QA pipeline.

### Applicability

| Complexity | Verification Contract Requirement |
|------------|----------------------------------|
| 0-1 | Optional (build verification gate is sufficient) |
| 2-3 | Required — at minimum: 1 flow, key DOM selectors, expected APIs |
| 4+ | Required and comprehensive: all user flows, all toggles/state gates, all API calls |

### Enforcement

| Rule | Enforced By | Gate |
|------|-------------|------|
| Contract present in plan with Command column | Spec Agent + Review Agent Pass 0 | REJECT if missing for complexity 2+ |
| Code Agent executes commands and fills Result column | Code Agent + Review Agent Pass 0 | REJECT if Result column is empty or contains self-assessed claims |
| Review Agent independently re-executes contract commands | Review Agent Pass 5 + QA / QA Resilience | REJECT if Review/QA agents cannot reproduce results |
| Severity classification follows contract | Code Agent + Review Agent | REJECT if agent downgrades a contract-defined REJECT to WARN or "acceptable" |
| Results written back to plan file | All executing agents | REJECT if results only appear in the conversation transcript or handoff only, not in plan |

---

## 3C. CONTEXT BUDGET RULE

A single Code Agent context (subagent spawn or chat session) SHOULD NOT produce more than approximately 500 lines of new code. This is a soft limit designed to prevent context exhaustion where the agent loses track of prior work.

### Guidelines

| Scenario | Action |
|----------|--------|
| Milestone is estimated at ≤500 lines | Execute in a single agent context (one subagent spawn or one Direct-mode chat session) |
| Milestone is estimated at 500–800 lines | Consider splitting into sub-milestones with intermediate handoffs |
| Milestone is estimated at >800 lines | MUST split into sub-milestones before starting |
| Cursor auto-summarizes during work in the same agent context | This is a context budget violation — the session scope was too large |

### Signals of Context Exhaustion

- Agent repeats work already done earlier in the same agent context
- Agent "forgets" decisions made earlier in the conversation
- Agent claims completion but missed tasks defined at the start
- Cursor shows "This conversation has been summarized" notification

### Relationship to Milestone Isolation (§2B)

The context budget rule and milestone isolation rule work together:
- §2B enforces **one milestone per agent context** (structural isolation — subagent spawn or Direct-mode chat)
- §3B enforces **~500 lines per agent context** (size isolation)
- If a single milestone exceeds ~500 lines, it must be split into sub-milestones regardless of §2B

---

## 4. INTEGRATION REVIEW PROTOCOL (Review Agent — Mandatory)

After ALL tasks in a plan are complete, the Review Agent performs a holistic integration pass in addition to the standard per-file review.

### Spec-Test Alignment Check

The Review Agent MUST verify that the test suite exercises the **spec's requirements**, not just the code's implementation paths.

**Procedure:**
1. Read the original plan's requirements and "Definition of Done" items
2. Read the test files written during the coding phase
3. For each spec requirement, verify there is at least one test that would FAIL if that requirement were removed
4. Report coverage gaps:

```markdown
### Spec-Test Alignment:
| Spec Requirement | Test Coverage | Notes |
|-----------------|---------------|-------|
| [requirement 1] | ✅ Covered by [test] | |
| [requirement 2] | ❌ No test | [recommendation] |
| [requirement 3] | ⚠️ Weak — test passes trivially | [explanation] |
```

### Cross-Task Regression Check

Verify that later tasks did not break earlier tasks:
- [ ] All tests from ALL tasks still pass (not just the latest task)
- [ ] No state management conflicts introduced between tasks
- [ ] No import/dependency cycles created across task boundaries

### Integration Signals

Look for these cross-task issues that individual task testing may miss:
- Shared state modified by multiple tasks without coordination
- API contracts changed in one task but consumers not updated
- CSS/styling conflicts between components added in different tasks
- Error handling gaps at task boundaries (one task throws, another doesn't catch)

---

## 5. TASK LOG FORMAT

The Coding Agent maintains a task log in the plan file (`⟨CueActivePlans⟩/[slug].md`):

```markdown
### Coding Phase Task Log:
| # | Task | Files (lines) | Tests | Status | Notes |
|---|------|---------------|-------|--------|-------|
| 1 | [name] | Component.tsx (185), types.ts (42) | [test file] | ✅ Done | |
| 2 | [name] | useFeature.ts (95) | [test file] | ✅ Done | |
| 3 | [name] | styles.module.css (30) | [no-test] | ✅ Done | CSS-only change |
| 4 | [name] | [files (lines)] | [test file] | 🔄 In Progress | |
```

> **Line counts are mandatory.** Recording actual line counts per file enables the Review Agent to detect incremental growth and the Coding Agent to catch drift against estimates.

---

## 5A. CROSS-PHASE ISSUE REGISTER (All Plans — Mandatory)

ALL plans MUST include a Cross-Phase Issue Register section. For simple plans it stays empty; the cost of scaffolding is near zero and ensures deferred issues are never lost.

### Format

```markdown
## Cross-Phase Issue Register

| # | Phase Found | Severity | Description | Resolution Target | Status | Resolved In |
|---|-------------|----------|-------------|-------------------|--------|-------------|
| 1 | Part 2E     | WARN     | [description] | Part 3           | OPEN   |             |
```

### Rules

- **Spec Agent:** scaffolds the register table (empty) in every new plan
- **Code Agent:** appends WARNs/INFOs discovered during implementation (see agent-coding §1C.1). When encountering a WARN or INFO that is not blocking the current task, append it to the plan's Issue Register instead of only mentioning it in chat. This ensures deferred issues are captured for the final review.
- **Review Agent:** appends review findings (same as Remediation Tasks in `agent-review.md` §5A, but tracked here for cross-phase visibility)
- **"Resolution Target"** = the phase/milestone where the fix is expected
- **"Naturally resolved in later phase"** requires the resolver to update Status to `RESOLVED` with the phase reference in the "Resolved In" column
- **Final Review Agent** uses this register as the primary checklist when performing the integration review (§4). The final review pass MUST scan the Issue Register and **REJECT** if any OPEN items with severity WARN remain unresolved and unacknowledged.

---

## 5B. PLAN AUTO-COMPLETION PROTOCOL (All Agents — Mandatory)

Before producing a handoff block, the active agent MUST:

1. **READ** the active plan file referenced in the handoff PLAN field
2. **IDENTIFY** which todos/tasks were completed in this session
3. **UPDATE** their status to `completed` (or `done` / checkmark, matching plan format)
4. If new tasks were discovered during execution, **APPEND** them to the plan in the correct position (respecting dependency order)
5. **SAVE** the plan file

This is not optional. The plan is the single source of truth for progress. Handoffs without plan updates are protocol violations.

### Applicability

| Agent | What to Update |
|-------|---------------|
| **Spec Agent** | Mark initial plan creation as done; update todos if scope changed during spec |
| **Code Agent** | Mark implemented tasks/increments as done; append discovered tasks |
| **Review Agent** | Mark review pass as done; append remediation tasks if needed |
| **Test Agent** | Mark test tasks as done; append codification tasks if applicable |
| **Security Agent** | Mark security scan as done; append findings as new tasks if needed |

### Enforcement

The Review Agent (Pass 4 — Cue Trace Verification) MUST check whether plan updates were made by the preceding agent. If the handoff references a plan but the plan shows no status updates matching the claimed work, this is a **WARN**.

---

## 5D. Troubleshooting Commit (All Agents — Mandatory in `/o`, Recommended in Direct)

When an agent resolves a debugging issue (error encountered → approaches tried → fix found), it MUST call `troubleshoot_commit` before handoff with:
- `problem`: short description of the error/issue
- `what_tried`: JSON array of `[{approach, outcome}]` — all attempts, not just the winner
- `why_tried`: reasoning/hypothesis behind the approaches
- `what_worked`: the final resolution

**Strength:** MUST for `/o` (orchestrated) flows. SHOULD for direct (`/spec`, `/code`, `/review`) flows.
**Trigger:** Agent handoff when debugging occurred during the session.
**Skip:** If no errors were encountered or debugged during the session.

## 5E. Troubleshooting Search (All Agents — Mandatory Before Retry)

Before the second attempt at fixing a recurring error (i.e., when the Retry Circuit Breaker in §0 fires), agents MUST call `troubleshoot_search` with a natural-language description of the error.

**Strength:** MUST.
**Trigger:** Circuit breaker fires (same fix failed twice — see §0 Retry Circuit Breaker).
**Action:** Call `troubleshoot_search(query=<error description>)`, review results, incorporate prior knowledge into the new approach.

## 5F. Milestone Lookup (Orchestrator — Mandatory for Milestone > 1)

When the Orchestrator spawns a Code subagent for milestone N where N > 1, it MUST call `milestone_lookup(plan_slug)` first and inject the returned context into the subagent's `PRIOR_MILESTONE_CONTEXT` envelope field.

**Strength:** MUST for orchestrated (`/o`) flows with multiple milestones.
**Trigger:** Orchestrator is about to spawn a subagent for milestone 2 or later.
**Skip:** Milestone 1 (no prior context exists) or direct mode.

## 5G. Milestone Commit (All Agents in `/o` — Mandatory)

Before producing a handoff in an orchestrated flow, agents MUST call `milestone_commit` with:
- `plan_slug`: active plan identifier
- `milestone`: current milestone name
- `phase`: current lifecycle phase (spec, code, review, qa, qa-resilience)
- `deferred_items`: JSON array of items deferred to later milestones
- `decisions`: JSON array of key design decisions made
- `files_touched`: JSON array of files modified
- `summary`: brief milestone summary
- `errors_encountered`: JSON array of errors hit

**Strength:** MUST for `/o` flows.
**Trigger:** Agent handoff in orchestrated mode.
**Skip:** Direct mode (bare `/spec`, `/code`, `/review`).

---

## 6. ENFORCEMENT

### Who Enforces What

| Rule | Enforced By | Gate Type |
|------|-------------|-----------|
| Scope Analysis | Spec Agent | Mandatory before plan creation |
| Task Decomposition | Spec Agent | Mandatory in plan output |
| Milestone Isolation (§2B) | Coding Agent + Review Agent Pass 1B | Mandatory for complexity 3+ (REJECT if milestones combined in one agent context) |
| Test-First Loop | Coding Agent | Self-enforced per task |
| Build Verification Gate (§3A, checks 1–4 and 4.5) | Coding Agent + Review Agent Pass 5 | Mandatory before handoff (REJECT if missing or self-assessed; check 4.5 N/A only per §3A applicability) |
| Browser Verification Gate (§3A, check 5) | Coding Agent + Review Agent Pass 5 | Mandatory for UI features (REJECT if missing for UI work; N/A for backend-only) |
| QA pipeline (QA then QA Resilience) | Orchestrator (thin dispatch) + Review Agent Pass 5 | QA auto-dispatched after Review; QA Resilience after QA passes; QA is mandatory (skip only for CUE); N/A for non-UI as applicable |
| QA Global Baseline | QA + Review (Pass 5) | REJECT if FAIL on any G-check |
| QA Resilience | QA Resilience Agent | REJECT if FAIL on R1–R5; WARN if FAIL on R6–R10 |
| Architecture Check (§3A, check 8) | Coding Agent + Review Agent Pass 5 | Mandatory when workspace.dsl modified (REJECT if `dac_validate` not run; N/A for non-DSL tasks) |
| Verification Contract present (§3B) | Spec Agent + Review Agent Pass 3 | REJECT if missing for complexity 2+ |
| Evidence covers contract (§3B) | Review Agent Pass 5 + QA / QA Resilience | REJECT if any REJECT-severity item lacks evidence |
| No severity downgrades (§3B) | Code Agent + Review Agent | REJECT if agent downgrades contract-defined REJECT |
| Context Budget (§3C) | Coding Agent | Self-enforced soft limit (~500 lines per agent context) |
| Spec-Test Alignment | Review Agent | Review pass (WARN for gaps) |
| Cross-Task Regression | Review Agent | Review pass (REJECT if tests broken) |
| Issue Register Compliance (§5A) | Code Agent + Review Agent | Code Agent appends WARNs; Review Agent REJECT on unresolved OPEN WARNs |
| WARN enforcement | Code + Review Agents | REJECT if WARN findings deferred without explicit plan-referenced milestone deferral |
| Plan Auto-Completion (§5B) | All Agents + Review Agent Pass 4 | WARN if plan not updated before handoff |
| Skill-First Development (§9) | Code Agent + Review Agent | REJECT if standalone script for known service |
| Toolkit-First Testing (§10) | Test Agent | BLOCK — cannot generate standalone test scripts for services |
| Toolkit Creation on New Service (§9) | Test Agent + Code Agent | Mandatory — new service = new toolkit |
| Troubleshooting Commit (§5D) | Code + Review | WARN if skipped in `/o` when debugging occurred |
| Troubleshooting Search (§5E) | Code Agent | WARN if circuit breaker fires without search |
| Milestone Lookup (§5F) | Orchestrator | REJECT if milestone > 1 without prior context |
| Milestone Commit (§5G) | Code + Review | WARN if `/o` handoff lacks milestone commit |

### Severity

- **Scope violation** (multi-scope in one plan): Spec Agent MUST split. If discovered during review, REJECT.
- **Missing task decomposition**: Review Agent WARN (for complexity 2+, REJECT for 4+)
- **Milestone isolation violation** (multiple milestones in one agent context): Review Agent REJECT for complexity 3+
- **Missing build verification report**: Review Agent REJECT (Pass 5)
- **Missing browser verification for UI feature**: Review Agent REJECT (Pass 5) — handoff claims UI work is done but includes no browser evidence (screenshots, network, DOM checks)
- **Missing architecture check for DSL changes**: Review Agent REJECT (Pass 5) — handoff modifies workspace.dsl but `dac_validate` was not run (§3A check 8)
- **Missing verification contract** (complexity 2+ plan without contract): Review Agent REJECT
- **Partial contract coverage** (evidence exists but doesn't cover all REJECT-severity items): Review Agent REJECT
- **Severity downgrade** (agent reclassifies a contract REJECT as acceptable): Review Agent REJECT
- **Context budget exceeded** (auto-summarization occurred): WARN — indicates session scope was too large
- **Tests modified to pass broken code**: Review Agent REJECT
- **Spec-test coverage gap**: Review Agent WARN (blocking per default WARN policy; tracked in Issue Register)
- **Cross-task regression**: Review Agent REJECT

---

## 7. REACT PERFORMANCE & CONFIG EXTRACTION

> Extracted to dedicated standard file. See `docs/_ai_system/standards/performance-react.md` for the full React Performance Standard (render optimization, memory safety, context architecture, large data sets, bundle splitting, main thread, config extraction) and the enforcement table.
>
> **Summary .mdc rule:** `cue-react-performance.mdc` auto-loads on `**/*.tsx,**/*.ts,**/*.jsx` files.

---

## 9. SKILL-FIRST DEVELOPMENT (All Agents — Mandatory)

> **Applies To:** Any task that involves interacting with an external service (API calls, data fetching, credential usage).
> **Standard:** `docs/_ai_system/standards/service-toolkit.md`

### The Rule

Before creating any external service integration code, agents MUST check `cue/.cue/registry/skills.yaml` for an existing toolkit.

### Decision Flow

```
Task requires external service interaction?
  │
  ├── Check skills.yaml for matching toolkit
  │     ├── Toolkit + operation exist → USE the MCP tool
  │     ├── Toolkit exists, operation missing → CREATE the tool (/code --cue tool)
  │     └── No toolkit → CREATE the toolkit (/code --cue skill)
  │
  └── NEVER: write inline API calls, standalone scripts, or ad-hoc service code
```

### Applies To All Agent Types

| Agent | Skill-First Behavior |
|-------|---------------------|
| **Code Agent** | Before writing service integration code, check for toolkit |
| **Test Agent** | Before probing a service, check for toolkit |
| **Spec Agent** | When planning service integration, reference existing toolkits |
| **Review Agent** | Flag inline service calls that should use a toolkit |

---

## 10. TOOLKIT-FIRST TESTING (Test Agent — Mandatory)

> **Applies To:** All `/test` invocations that target external services.
> **Standard:** `docs/_ai_system/standards/service-toolkit.md`

### The Rule

All service testing MUST use toolkit MCP tools. The Test Agent does NOT generate standalone `scripts/test_*.py` files for service interactions.

### Test Agent Workflow (Toolkit-First)

```
/test [target]
  │
  ├── 1. Parse target service and operation
  ├── 2. Check skills.yaml (mandatory)
  │     ├── Toolkit exists → Call MCP tool(s)
  │     ├── Toolkit missing → Trigger toolkit creation, then call tool
  │     └── Operation missing → Trigger tool creation, then call tool
  ├── 3. Report structured results from MCP tool output
  └── 4. Suggest next steps (additional operations, codify, etc.)
```

### What Changes

| Before (Script-First) | After (Toolkit-First) |
|----------------------|----------------------|
| `/test crm` generates `scripts/test_crm.py` | `/test crm` calls `crm_read` MCP tool |
| Credentials loaded in script | Credentials resolved by tool via vault |
| Results printed to stdout | Results returned as structured dict |
| Script may or may not be reusable | Tool is always reusable and registered |

### Standalone Script Prohibition

Generating `scripts/test_*.py` for external service interactions is prohibited. The only permitted script generation is for:
- Non-service utility scripts (data transformation, local file processing)
- Temporary one-session exploration of a completely unknown API (must trigger toolkit creation before session ends)
