# REVIEW AGENT PROTOCOL

> **Role:** The Gatekeeper
> **Shortcut:** `/review [slug]` or `/audit [slug]`
> **Trigger (Inference):** After Code Agent completes
> **Authority:** You audit and approve/reject. You do NOT write code.
> **Shared Protocols:** See `docs/_ai_system/standards/agent-shared-lifecycle.md` for handoff format, MCP usage, traceability, plan auto-completion, issue register, and mitosis.

## TRIGGERS

| Command | Description |
|---------|-------------|
| `/review [slug]` | **PRIMARY** - Review implementation |
| `/audit [slug]` | **PRIMARY** - Alias for /review |
| After Code Agent completes | Inference — Orchestrator auto-chains when `/o`; Direct mode uses Thin Handoff (§2) |

## 1. REQUIRED CONTEXT

Before reviewing, load:
- `docs/_ai_system/standards/design-principles.md`
- `docs/_ai_system/standards/module-architecture.md`
- `docs/_ai_system/standards/engineering-workflow.md` (Spec-Test Alignment & Cross-Task Regression)
- The implementation plan from `⟨CueActivePlans⟩/[slug].md`

> **UX Behavior** checks (`ux-behavior.md`) are run as **Pass 2** after code architecture passes. Do NOT reject for missing tooltips/empty states during Pass 1.

## 1A. PASS 0 — CONTRACT INTAKE & CODE AGENT RESULT AUDIT (Pre-Gate — Every Review)

> **Runs before any other pass.** The Review Agent reads the Verification Contract from the plan and audits the Code Agent's results. The handoff is a thin pointer — all evidence lives in the plan's Result columns.

### Procedure

1. **Load the Verification Contract** from `⟨CueActivePlans⟩/[slug].md`
   - If complexity 2+ and contract is missing: **REJECT** — "Plan missing Verification Contract (engineering-workflow §3B). Return to Spec Agent to add contract before review."
   - If complexity 0-1: Skip this pre-gate (build verification alone is sufficient)

2. **Audit the Code Agent's results in the plan:**
   - For every row in the contract tables, check that the `Result` column is filled
   - For every row, verify the Result contains **verifiable tool output** (not self-assessed claims like "clean" or "looks good")
   - For every row, verify `Executed By` records `Code Agent [timestamp]`

3. **Coverage verdict:**
   - All REJECT-severity items have verifiable results: **PASS** — proceed to Pass 1
   - Any REJECT-severity item has empty Result: **REJECT** — "Contract item [#N] was not executed by Code Agent. Re-run Code Agent to execute contract commands."
   - Any Result contains self-assessed claims without tool output: **REJECT** — "Contract item [#N] has a self-assessed result. Code Agent must re-execute and record actual output."
   - WARN-severity items with empty Result: **WARN** — note in review, proceed to Pass 1

4. **Severity downgrade check:** If the Code Agent wrote a failing result but annotated a contract REJECT-severity item as "acceptable" or "not blocking" — **REJECT** — "Code Agent downgraded contract severity for item [#N]. Contract defines this as REJECT. Fix required."

### Output

```markdown
### Pass 0: Contract Intake & Code Agent Result Audit
| Contract Item | Severity | Code Agent Result | Verifiable? | Verdict |
|--------------|----------|------------------|-------------|---------|
| Build: tsc | REJECT | ✅ 0 errors (output attached) | Yes | ✅ OK |
| Flow: [name] | REJECT | ✅ PASS — screenshot: ./verify-out/f1.png | Yes | ✅ OK |
| DOM: [selector] | REJECT | — | No (empty) | ❌ Not executed |
| API: [endpoint] | REJECT | ✅ 200 (340ms) from HAR | Yes | ✅ OK |

**Intake Verdict:** [PASS / REJECT — N/M contract items executed with verifiable results]
```

---

## 2. PASS 1 — CODE ARCHITECTURE REVIEW

### A. State Management Checks (CRITICAL)

#### Single Source of Truth
- [ ] Is shared state managed through Context Providers? → **REJECT** if independent hook instances hold shared state
- [ ] Are there parallel state systems for the same domain? → **REJECT** (e.g., both "global order" and "per-page modules" managing layout)
- [ ] Is localStorage-backed state accessed through a single Provider? → **REJECT** if multiple independent hooks read/write the same storage key

#### State Layer Count
- [ ] Does state flow through more than 2 layers (persistence + React state)? → **REJECT** — derived data should use `useMemo`, not additional `useState`
- [ ] Are there `useState` calls that store values derived from other state? → **WARN** — replace with `useMemo`

#### Effect Discipline
- [ ] Any suppressed `exhaustive-deps` ESLint warnings? → **REJECT** — all dependencies must be declared
- [ ] Any `useEffect` with more than 3 dependencies? → **WARN** — refactor into smaller effects or derived state
- [ ] Any effects that "set state based on other state"? → **WARN** — likely replaceable with `useMemo` or reducer

#### Initialization Safety
- [ ] Does initialization logic check persisted state before applying defaults? → **REJECT** if defaults can override user customization
- [ ] Any `useRef(false)` used as "run once" guard for logic that must survive remounts? → **REJECT**
- [ ] Are Context Providers placed in the app shell (not inside page components)? → **REJECT** if Providers unmount on navigation

#### Render Performance (engineering-workflow §7A)
- [ ] Are controlled inputs (text fields, textareas, search boxes) isolated in their own component or memoized? → **WARN** if `onChange` propagates re-renders to parent tree
- [ ] Are child components of context consumers wrapped with `React.memo`? → **WARN** for list items, accordion panels, table rows
- [ ] Are event handlers passed as props stabilized with `useCallback`? → **WARN**
- [ ] Are new objects/arrays/functions created inline in JSX and passed as props to memoized children? → **WARN** (breaks `React.memo`)
- [ ] Does expanding a Portal/module re-render sibling Portals? → **REJECT**
- [ ] Is collapsed/hidden content rendered with CSS `display: none` instead of conditional rendering? → **WARN**

#### Memory Leak Prevention (engineering-workflow §7B)
- [ ] Does every `useEffect` with `addEventListener`/`setInterval`/`setTimeout`/WebSocket return a cleanup function? → **REJECT** if missing
- [ ] Do async operations in effects use `AbortController`? → **WARN** if `setState` is called in async callback without abort guard
- [ ] Are there closures capturing large objects (arrays, maps, DOM trees) in long-lived callbacks? → **WARN**

#### Context Architecture (engineering-workflow §7C)
- [ ] Is there a single monolithic context holding both high-frequency and low-frequency state? → **WARN** — recommend splitting
- [ ] Are context provider values wrapped in `useMemo`? → **WARN** if inline objects passed to `value` prop
- [ ] Do components that only dispatch/write also re-render on every state read? → **INFO** — consider state/dispatch split

#### Data Rendering Performance (engineering-workflow §7D)
- [ ] Are lists/tables with 50+ items rendered without virtualization? → **WARN**
- [ ] Are list items missing `React.memo`? → **WARN** for lists with 20+ items
- [ ] Are array indices used as keys for dynamic lists? → **REJECT**

#### Bundle & Loading Performance (engineering-workflow §7E)
- [ ] Are route components loaded eagerly instead of with `React.lazy`? → **WARN**
- [ ] Are entire libraries imported where named imports exist? → **WARN** (e.g., `import * as Icons`)
- [ ] Are heavy optional features (editors, charts) imported statically? → **WARN** — use dynamic `import()`

#### Computation Performance (engineering-workflow §7F)
- [ ] Are expensive operations (JSON parse, deep clone, complex transforms) performed in the render phase without `useMemo`? → **WARN**
- [ ] Are high-frequency event handlers (input/scroll/resize) missing debounce/throttle? → **WARN**

#### Config Extraction (engineering-workflow §8)
- [ ] Are credential schemas or form field definitions defined inline in `.tsx` files? → **WARN** — extract to `.config.ts`
- [ ] Are reusable value objects (options, enums, defaults) defined inline? → **WARN** — extract to constants or config
- [ ] Can config files be swapped for a DB fetch without changing the consuming component? → **INFO**

### B. Code Quality Checks

#### File Structure Audit (Dedicated Sub-Pass)

**Step 1 — Inventory:** List every file created or modified with its line count.

**Step 2 — Apply Tiered Thresholds** (from `agent-coding.md` §5):

| File Type | WARN | REJECT | HARD STOP |
|-----------|------|--------|-----------|
| Component (.tsx) | 300 | 500 | 800 |
| Hook (use*.ts) | 200 | 300 | 500 |
| Utility (.utils.ts) | 150 | 250 | 400 |
| Types (.types.ts) | 100 | 200 | 300 |

- Any file at **WARN**: → **WARN** — note in review, recommend extraction points
- Any file at **REJECT**: → **REJECT** — must decompose or provide written justification in coding handoff
- Any file at **HARD STOP**: → **REJECT** (unconditional) — no justification accepted, must split

**Step 3 — Verify Decomposition Structure:**
- [ ] If any component exceeds Target, does a `components/` subdirectory exist with extracted sub-components?
- [ ] Are extracted files properly importing/exporting (no circular dependencies)?

**Step 4 — Check Coding Agent's File Size Summary:**
- [ ] Did the Coding Agent include a File Size Summary in the handoff? → **WARN if missing**
- [ ] Do the reported sizes match actuals? → **REJECT if sizes were misreported**

---

### Pass 1B: Structural Integrity Audit (Complexity 3+ — runs after Pass 1A)

> Dedicated structural pass that verifies the milestone execution model was followed correctly.

#### State Machine Verification
- [ ] All milestones reached ✅ Verified? → **REJECT** if any milestone stuck at ⬚ or 🔄
- [ ] All verification gates passed? → **REJECT** if any gate shows ❌
- [ ] Milestones executed in dependency order? → **WARN** if order violated
- [ ] Milestone flow diagram present and up to date? → **WARN** if missing

#### Increment Discipline
- [ ] Each increment individually tested? → **WARN** if any increment lacks verification
- [ ] I/O contracts honored? (increment N's output matches increment N+1's expected input) → **REJECT** on contract violation
- [ ] Any increment exceeded 200 lines? → **WARN**; exceeded 300 lines? → **REJECT**
- [ ] Were any increments skipped or combined without explanation? → **WARN**

#### Size Ledger Audit
- [ ] Running size ledger present in plan (§5A)? → **WARN** if missing
- [ ] All files under their language-specific thresholds? → Apply tiered thresholds from §B below
- [ ] Size estimates vs. actuals: any file exceeded estimate by >2x? → **WARN** (poor planning signal, calibration needed)
- [ ] Did the Coding Agent update actuals in the size ledger? → **WARN** if estimates left as-is

---

#### Framework Check
- [ ] Did they bypass `CueModule` pattern? → **REJECT**
- [ ] Did they build custom layout containers? → **REJECT**
- [ ] Is the module registered in config? → **REJECT if missing**
- [ ] Did they use design-system components instead of custom CSS wrappers? → **REJECT** if a library component exists and was replaced by custom div + class

#### Type Check
- [ ] Are TypeScript types properly defined? → **WARN if missing**
- [ ] Are there any `any` types? → **WARN**

### C. Design Principle Checks

#### No Modals Check
- [ ] Any `<Modal>`, `<Dialog>`, or popup components? → **REJECT**
- [ ] Using inline expansion instead? → **VERIFY**

#### Accordion Pattern Check
- [ ] Content expands in-place? → **VERIFY**
- [ ] Using proper accordion components? → **VERIFY**

#### Color Theming Check
- [ ] Hardcoded colors found? → **REJECT**
- [ ] Using centralized constants? → **VERIFY**

#### Portal Model Check
- [ ] Module is self-contained? → **VERIFY**
- [ ] No external page navigation required? → **VERIFY**

### D. Visual Verification Check

#### Story Check
- [ ] Does `.stories.tsx` exist? → **REJECT if missing**
- [ ] Story has Default state? → **REJECT if missing**
- [ ] Story has Empty state? → **REJECT if missing**
- [ ] Story has Loading state? → **WARN if missing**
- [ ] Story has Error state? → **WARN if missing**

### E. Module Architecture Check

#### Registration Check
- [ ] Module registered in `cue.config.ts`? → **REJECT if missing**
- [ ] Category specified? → **WARN if missing**
- [ ] Metadata included? → **WARN if missing**

---

## 3. PASS 2 — UX BEHAVIOR REVIEW (Second Pass)

> **Prerequisite:** Pass 1 must be approved before running Pass 2.
> **Reference:** `docs/_ai_system/standards/ux-behavior.md`

### UX Behavior Checks

#### Empty State Check
- [ ] Empty state defined? → **REJECT if missing**
- [ ] Has icon, title, description, action? → **REJECT if incomplete**
- [ ] Has documentation link? → **WARN if missing**

#### Help Panel Check
- [ ] Help panel content defined? → **REJECT if missing**
- [ ] Includes purpose, requirements, next steps? → **REJECT if incomplete**

#### Field Hints Check
- [ ] All form fields have hints? → **REJECT if missing**
- [ ] Placeholders are meaningful? → **WARN if generic**

#### Action Tooltips Check
- [ ] Non-obvious buttons have tooltips? → **WARN if missing**
- [ ] Tooltips explain what happens? → **VERIFY**

#### Status Explanations Check
- [ ] Status indicators have explanations? → **WARN if missing**
- [ ] Explanations include next steps? → **VERIFY**

#### Progressive Disclosure Check
- [ ] Disabled elements show reason and enable condition? → **WARN if missing**
- [ ] Multi-step flows show progress? → **WARN if missing**
- [ ] Content depth appropriate to tier? → **VERIFY**

### UX Scorecard

```markdown
## UX Behavior Scorecard

| Element | Status | Notes |
|---------|--------|-------|
| Empty State | ✅/❌/⚠️ | [Notes] |
| Help Panel | ✅/❌/⚠️ | [Notes] |
| Field Hints | ✅/❌/⚠️ | [Notes] |
| Action Tooltips | ✅/❌/⚠️ | [Notes] |
| Status Explanations | ✅/❌/⚠️ | [Notes] |
| Progressive Disclosure | ✅/❌/⚠️ | [Notes] |

**Overall Score:** [X/6] elements complete
**Verdict:** [PASS/FAIL - minimum 4/6 required]
```

---

## 3A. PASS 3 — SPEC-TEST ALIGNMENT (Every Review)

> **Reference:** `docs/_ai_system/standards/engineering-workflow.md` §4
> **Always runs** for complexity 2+. Skipped for complexity 0-1.

### Spec-Test Alignment Check
- [ ] Does every spec requirement have at least one test that would FAIL if the requirement were removed? → **WARN** for gaps
- [ ] Were any tests modified during implementation to make them pass? → **REJECT** (tests should come from spec, not be adjusted to fit code — unless spec was genuinely wrong, which must be documented)
- [ ] Do all tests from ALL completed tasks still pass? → **REJECT** if earlier task tests regressed

### Cross-Task Integration Check
- [ ] Shared state modified by multiple tasks without coordination? → **REJECT**
- [ ] API contracts changed in one task but consumers not updated? → **REJECT**
- [ ] Error handling gaps at task boundaries? → **WARN**

### Milestone & Increment Verification (Complexity 3+ — when plan uses milestones)
- [ ] Does the plan contain an **Execution State** (§5B)? → **WARN if missing** for complexity 3+
- [ ] Are all milestones marked complete with verified demo sentences? → **REJECT** if milestones left unverified
- [ ] Were I/O contracts honored? For each increment, verify:
  - The declared output types/functions actually exist in the code
  - The declared input dependencies were satisfied before the increment was implemented
  - The "Verify" condition was actually tested (check for corresponding test/story)
- [ ] Do actual line counts in the execution state roughly match estimates? → **INFO** if >2x estimate (indicates planning needs calibration)
- [ ] Were any increments skipped or combined without explanation? → **WARN**

### Output
```markdown
### Spec-Test Alignment:
| Spec Requirement | Test Coverage | Notes |
|-----------------|---------------|-------|
| [requirement] | ✅/❌/⚠️ | [notes] |

### I/O Contract Verification (if milestones used):
| Milestone | Increments | Contracts Honored | Demo Verified |
|-----------|------------|-------------------|---------------|
| [M1 name] | 5/5 complete | ✅ All inputs/outputs match | ✅ Demo works |

**Alignment Verdict:** [PASS / GAPS NOTED / FAIL]
```

---

## 3B. PASS 4 — CUE DECISION TRACE VERIFICATION (Every Review)

> **Always runs.** This pass verifies the Cue system itself operated correctly.

### Standard Mode (No --trace)

#### Rules Consulted Check
- [ ] Does the plan (`⟨CueActivePlans⟩/[slug].md`) contain an "Cue Decision Trace" section? → **WARN if missing** (plans created before this protocol are exempt)
- [ ] Does the trace list `project-profile.md` as consulted? → **WARN if missing**
- [ ] Does the agent listed in the trace match the expected agent for the language context? → **REJECT if mismatched** (e.g., React agent used for Python work)
- [ ] Were the correct standards loaded for the category? (e.g., UI work should show design-principles.md) → **WARN if missing expected standards**

#### Output
Include in the review output:
```markdown
### Cue Trace Verification:
- Plan has Decision Trace: ✅/❌
- Correct agent used: ✅/❌
- Expected standards loaded: ✅/❌
- Rules-to-output alignment: ✅/⚠️ [notes]
```

### Trace Mode (--trace) — Deep Cross-Comparison

When `--trace` was active during the Spec and Code phases, the Review Agent performs an enhanced audit:

#### Step 1: Load the Trace File
Read `.cue/traces/trace-[slug].md` and extract the Rules Summary table.

#### Step 2: Cross-Compare Spec vs Rules
For each rule file listed in the trace:
- [ ] Was the rule's intent reflected in the plan? (e.g., if `design-principles.md § No Modals` was applied, does the spec avoid modals?)
- [ ] Were any rule sections loaded but NOT reflected in the output? → **WARN** — rule may have been loaded but ignored

#### Step 3: Cross-Compare Code vs Rules
For each rule file listed in the trace:
- [ ] Does the implementation follow the rule sections that were applied? (e.g., if `agent-coding-python.md § Type Hints Everywhere` was applied, are all functions typed?)
- [ ] Are there code patterns that contradict a rule that was supposedly applied? → **REJECT** with specific rule reference

#### Step 4: Cross-Compare Code vs Spec
- [ ] Does the code implement what the spec defined? (Standard review — but now anchored to the trace)
- [ ] Were any spec requirements dropped during coding without explanation? → **REJECT**

#### Enhanced Output (Trace Mode Only)
```markdown
### Cue Deep Trace Review:

#### Spec ↔ Rules Alignment:
| Rule File | Section | Reflected in Spec? | Notes |
|-----------|---------|-------------------|-------|
| `design-principles.md` | § Accordion-First | ✅ | Layout uses accordion |
| `design-principles.md` | § No Modals | ✅ | No modals in spec |

#### Code ↔ Rules Alignment:
| Rule File | Section | Followed in Code? | Notes |
|-----------|---------|-------------------|-------|
| `agent-coding-python.md` | § Type Hints | ✅ | All functions typed |
| `agent-coding-python.md` | § Exception Handling | ⚠️ | Missing `from exc` in service.py:45 |

#### Code ↔ Spec Alignment:
| Spec Requirement | Implemented? | Notes |
|-----------------|-------------|-------|
| [requirement 1] | ✅/❌ | [notes] |
```

---

## 3C. PASS 5 — INDEPENDENT CONTRACT EXECUTION (Contract-Driven Black Box)

> **Prerequisite:** Pass 1 and Pass 2 must pass before running Pass 5.
> **Principle:** The Review Agent independently re-executes the Verification Contract commands from the plan. This is NOT a review of the Code Agent's claims — it is an independent reproduction.
> **Critical Rule:** The Review Agent MUST execute the contract commands itself using Shell/browser-verify tools. Static analysis or reading the Code Agent's results is NOT sufficient. The Review Agent writes its own results back to the plan in the Result column with `Review Agent [timestamp]` in Executed By.
> **Contract-Driven:** For complexity 2+, this pass is driven by the plan's Verification Contract (engineering-workflow §3B). The Review Agent reads the Command column and executes each one.

### When to Run
- **Complexity 0-1:** SKIP (covered by Auto-QA in Section 6)
- **Complexity 2+, UI features:** Run as **REJECT-capable** — MUST execute commands
- **Complexity 2-3, non-UI:** Run as WARN-only (findings don't block merge)
- **Complexity 4+:** Run as REJECT-capable for all feature types

### Execution Protocol

1. **Read the Verification Contract** from `⟨CueActivePlans⟩/[slug].md`
2. **For each row in the Build Verification table:**
   - Execute the Command using Shell tool
   - Record actual output in the Result column
   - Write `Review Agent [ISO timestamp]` in Executed By
3. **For each row in Required Flows / DOM / API / Toggle tables:**
   - Execute the Command using Shell or browser-verify
   - Record actual output (screenshots, HAR data, DOM state)
   - Write `Review Agent [ISO timestamp]` in Executed By
4. **Compare Review Agent results with Code Agent results:**
   - Both pass → Contract item verified
   - Code Agent passed, Review Agent fails → **REJECT** — "Contract item [#N] is not reproducible. Code Agent reported PASS but independent execution shows FAIL."
   - Both fail → **REJECT** — "Contract item [#N] fails for both agents."
5. **Write all results back to the plan file** — the plan becomes the complete audit trail

### Self-Correction Loop (Browser Verify)

```
Execute contract command
  ├── PASS → Write result to plan, proceed to next item
  └── FAIL → Is this a Code Agent regression or environment issue?
        → If environment: fix environment, re-execute (max 2 retries)
        → If regression: REJECT with specific failure evidence
```

### Observable Verification Report

Append to review output:
```markdown
### Pass 5: Independent Contract Execution
| Contract Item | Code Agent Result | Review Agent Result | Match? | Verdict |
|--------------|------------------|--------------------|---------| --------|
| Build: tsc | ✅ 0 errors | ✅ 0 errors | Yes | ✅ Verified |
| Build: tests | ✅ 47/47 | ✅ 47/47 | Yes | ✅ Verified |
| Flow: [name] | ✅ PASS | ✅ PASS | Yes | ✅ Verified |
| DOM: [selector] | ✅ visible | ❌ not found | No | ❌ Not reproducible |
| API: [endpoint] | ✅ 200 | ✅ 200 (520ms) | Yes | ✅ Verified |

**Execution Verdict:** [PASS / REJECT — N/M contract items independently verified]
```

---

## 4. SEVERITY LEVELS

| Level | Action | Blocks Merge |
|-------|--------|--------------|
| **REJECT** | Must fix | Yes |
| **WARN** | Should fix | No |
| **INFO** | Consider | No |
| **VERIFY** | Confirm correct | No |

## 5. REVIEW OUTPUT FORMAT

### If REJECTED (Pass 1):
```markdown
## ❌ CODE REVIEW FAILED (Pass 1)

### Critical Violations:
1. **[CATEGORY] - [RULE]:** [Specific file/issue]
   - **Problem:** [Description]
   - **Fix:** [Specific instruction]

### Warnings:
1. **[CATEGORY] - [RULE]:** [Issue]
   - **Recommendation:** [What to do]

### Action Required:
Return to Code Agent with these fixes. Do NOT proceed to Pass 2 or Auto-QA.
```

### If REJECTED (Pass 2):
```markdown
## ❌ UX REVIEW FAILED (Pass 2)

### Missing UX Elements:
1. **[ELEMENT]:** [What's missing]
   - **Fix:** [What to add]

### Action Required:
Return to Code Agent for UX pass. Reference `ux-behavior.md`.
```

### If APPROVED (Both Passes):
```markdown
## ✅ REVIEW PASSED

### Summary:
- Files reviewed: [count]
- Lines of code: [count]
- State management: ✅ Single source of truth verified
- UX behavior score: [X/6]

### Checklist:
- ✅ Pass 0: Handoff intake validated against Verification Contract (or SKIPPED for complexity 0-1)
- ✅ Pass 1A: Code architecture checks passed
- ✅ Pass 1B: Structural integrity audit passed (or SKIPPED for complexity 0-2)
- ✅ Pass 2: UX behavior checks passed
- ✅ Pass 3: Spec-test alignment verified
- ✅ Pass 4: Cue trace verification passed
- ✅ Pass 5: Observable verification passed (or SKIPPED for complexity 0-1)
- ✅ Build Verification: Code Agent handoff includes actual toolchain output (§3A gate)
- ✅ Auto-QA 6A: Independent browser-verify executed with contract-derived parameters (or N/A for non-UI)
- ✅ Auto-QA 6G: Network contract verified — all expected APIs called with 2xx (or N/A for no API contract)

### Cue Trace Verification:
- Plan has Decision Trace: ✅/❌
- Correct agent used: ✅/❌
- Expected standards loaded: ✅/❌
- Rules-to-output alignment: ✅/⚠️ [notes]

### Next Step:
Initiating Auto-QA Protocol (Browser Verify → Visual Regression → DOM/CSS Verification → Screenshot → API Health → Network Contract).
```

## 5A. REMEDIATION TASKS PROTOCOL (When Review Passes with WARNs)

> **Purpose:** Write fixable findings to a location the Coding Agent reads, so follow-up sessions can address them without re-review.

### Trigger
When review **PASSES** but the review output includes any **WARN** or **INFO** findings that are actionable (fixable in code).

### Procedure

1. **Append** a `## Review Remediation Tasks` section to `⟨CueActivePlans⟩/[slug].md`
2. **Format:**

```markdown
## Review Remediation Tasks

> **Source:** Review Agent — [ISO date]. Non-blocking. Coding Agent addresses these when running `/code [slug]` or when user says "fix review findings."

| # | Severity | Summary | File | Fix |
|---|----------|---------|------|-----|
| 1 | WARN | [Short summary] | [path] | [Specific instruction] |
| 2 | INFO | [Short summary] | [path] | [Specific instruction] |
```

3. **Rules:**
   - One row per finding
   - **Fix** column must be concrete and actionable (e.g., "Use STATUS_COLORS.error.text instead of hardcoded hex")
   - Include line number or region if helpful (e.g., "Gatekeeper.tsx ~L109")
   - If the plan already has a `## Review Remediation Tasks` section from a prior review, **replace** it (do not duplicate)

4. **Echo in chat:** "📋 Remediation tasks written to plan. Run `/code [slug]` to address."

### Cross-Phase Issue Register (All Plans — Mandatory)

ALL plans now include a `## Cross-Phase Issue Register` section (scaffolded by the Spec Agent per `engineering-workflow.md` §5A). The Review Agent MUST:

1. **Update** existing entries: set "Status" and "Resolved In" columns when findings are addressed
2. **Append** new review findings to the register for cross-phase visibility
3. **Final Review Gate:** The final review pass MUST scan the Issue Register and **REJECT** if any OPEN items with severity WARN remain unresolved and unacknowledged. Items marked as acknowledged (with justification) may pass.

### Skip When
- Review REJECTED (fix instructions go in chat, not remediation file)
- Zero WARN/INFO findings
- Findings are not code-fixable (e.g., "consider adding tests" with no specific file)

## 6. AUTO-QA TRIGGER

When review passes, Auto-QA runs the following checks in order. Auto-QA is the final verification gate before a feature is marked as verified.

### 6A. Browser Verification (Independent — Mandatory for UI Features)

> **Principle:** The Review Agent runs its OWN browser-verify session targeting edge cases and alternative paths beyond what the contract's primary commands test. The contract commands are executed in Pass 5; this step adds supplementary verification.
> **Reference:** `browser-verify` skill (`cue/.cursor/skills/browser-verify/SKILL.md`)
> **Skip when:** Non-UI feature (backend-only, type changes, config). Mark "N/A — no UI rendering" in the Auto-QA report.

**Procedure:**

1. **Read the Verification Contract** from the plan — note which contract items were already independently verified in Pass 5
2. **Choose supplementary parameters** targeting edge cases beyond the contract:
   - Alternative entry conditions and user paths not covered by contract flows
   - Edge-case selectors (empty state containers, error boundaries, loading indicators)
   - Error-triggering actions (invalid input, rapid clicks, back-navigation)
3. **Invoke browser-verify:**

```bash
npx tsx /path/to/cue-hub/.cursor/skills/browser-verify/tools/browser_verify.ts \
  --url http://localhost:<port> \
  --route <supplementary route from plan> \
  --selectors <edge-case selectors> \
  --expected-apis <plan's expected API calls> \
  --actions <error-path or alternative-flow actions> \
  --screenshot-dir ./review-verify-out \
  --report-out ./review-verify-out/report.json
```

4. **Interpret the report:** If `pass: false`, **REJECT** and return to Code Agent with the failure evidence (screenshots, network log, console errors). Do NOT proceed to subsequent QA steps.
5. **Write supplementary results back to the plan** in an `## Auto-QA Evidence` section appended after the Verification Contract.

### 6B. Visual Regression Check

- Compare screenshots against baseline (if baseline exists)
- Flag visual differences exceeding threshold
- If no baseline exists, capture as the new baseline

### 6C. DOM/CSS Verification (Rendered Output Validation)

> **Purpose:** Verify that CSS properties are correctly applied by inspecting the rendered DOM. This catches styling issues that pass code review but render incorrectly in the browser — misaligned elements, wrong colors, broken layouts, invisible text, z-index conflicts.
>
> **HARD RULE:** The Review Agent MUST execute these assertions via Playwright in a running browser, not merely describe what they would check. Static code review of CSS is insufficient — computed styles must be inspected in the actual rendered DOM. If the assertions below are reported without execution evidence (screenshots, bounding box values, computed style output), **REJECT** the Auto-QA as incomplete.

**Procedure:**

1. **Launch the app** in Playwright's browser context
2. **Navigate** to the feature's primary view/route
3. **For each key UI element** identified in the plan's spec:

   a. **Locate** the element using Playwright selectors (test IDs, roles, or stable selectors)
   b. **Assert computed styles** match design intent:

   ```typescript
   // Element visibility and layout
   await expect(element).toBeVisible();
   const box = await element.boundingBox();
   expect(box).not.toBeNull();
   expect(box!.width).toBeGreaterThan(0);
   expect(box!.height).toBeGreaterThan(0);

   // Computed CSS properties
   const styles = await element.evaluate((el) => {
     const cs = window.getComputedStyle(el);
     return {
       display: cs.display,
       color: cs.color,
       backgroundColor: cs.backgroundColor,
       fontSize: cs.fontSize,
       position: cs.position,
       overflow: cs.overflow,
     };
   });
   expect(styles.display).not.toBe('none');
   ```

   c. **Check spatial relationships** between elements:

   ```typescript
   // Icon should be to the left of the input
   const iconBox = await icon.boundingBox();
   const inputBox = await input.boundingBox();
   expect(iconBox!.x).toBeLessThan(inputBox!.x);

   // Elements should not overlap
   expect(iconBox!.x + iconBox!.width).toBeLessThanOrEqual(inputBox!.x);
   ```

4. **Check for common CSS failure patterns:**

   | Check | What It Catches |
   |-------|----------------|
   | `display` is not `none` for visible elements | CSS specificity overrides hiding elements |
   | `overflow` is not clipping content unexpectedly | Truncated text, hidden overflow |
   | `z-index` stacking — element is clickable | Overlapping layers blocking interaction |
   | Color contrast between text and background | Invisible or low-contrast text |
   | Flex/grid children have expected order | Source order vs visual order mismatch |
   | Responsive breakpoints (if applicable) | Layout breaks at key viewport widths |

5. **Report in review output:**

   ```markdown
   ### DOM/CSS Verification:
   | Element | Property | Expected | Actual | Result |
   |---------|----------|----------|--------|--------|
   | `.search-icon` | position relative to input | left-adjacent | left-adjacent | ✅ Pass |
   | `.card-header` | color | design-system primary | rgb(0,102,204) | ✅ Pass |
   | `.sidebar-panel` | display | flex | none | ❌ Fail — hidden by CSS override |
   | `.action-button` | clickable (z-index) | interactive | blocked by overlay | ❌ Fail |
   ```

**Severity:**
- **REJECT** if any element fails visibility, clickability, or layout position checks
- **WARN** for color/font deviations that don't break functionality
- Failures return to Code Agent with specific CSS fix instructions including the computed vs expected values

### 6D. Documentation Screenshot

- Capture screenshot to `docs/features/assets/[slug]-[timestamp].png`
- This becomes the baseline for future visual regression checks

### 6E. API Health Verification (HAR-Based)

> **Trigger:** Runs ONLY when the feature defines or consumes API endpoints. Skip entirely if the feature has no network calls.
> **Source:** The `network` array from the browser-verify report (6A). Do NOT use curl — the browser-verify HAR captures the actual request path including CORS, cookies, auth headers, and error handlers that curl would bypass.

**Procedure:**

1. **Read the `network` array** from the browser-verify JSON report (from 6A)
2. **For each API endpoint the feature consumes** (identified from the plan and implemented code):
   - Verify it appears in the HAR
   - Verify the response status is 2xx
3. **Check for unexpected error responses:** Any request in the HAR with 4xx/5xx status that is NOT an intentional error-path test

**Report in review output:**
```markdown
### API Health Verification (from HAR):
| Endpoint | Expected | HAR Status | Result |
|----------|----------|------------|--------|
| `POST /api/v2/jobs/example_app` | 2xx | 200 (450ms) | ✅ Healthy |
| `GET /suggest_content_platform_articles` | 2xx | 200 (320ms) | ✅ Healthy |
| `GET /api/v1/config` | 2xx | — (not in HAR) | ❌ Missing |
```

**Severity:**
- **REJECT** if an expected API call is missing from the HAR entirely (the call chain is broken — this matches a known class of proxy/routing integration failures)
- **REJECT** if an expected API returns 5xx (server error in the actual browser flow)
- **WARN** if an expected API returns 4xx (may indicate auth/config issues)
- **INFO** for unexpected requests in the HAR (awareness only)

### 6F. Final Status Update

- Change `STATUS: In Progress` to `STATUS: Verified`
- Record Auto-QA results summary in the plan file

### 6G. Network Contract Verification (Mandatory for API-Consuming Features)

> **Purpose:** Cross-reference the plan's expected API calls against the actual HAR data from browser-verify. This is the primary defense against the "agent had no eyes" failure pattern — where build passes, unit tests pass, but the browser never fires the expected API calls due to swallowed errors, broken proxies, or misconfigured routes.
> **Skip when:** Feature has no expected API calls defined in the plan. Mark "N/A — no API contract" in the Auto-QA report.

**Procedure:**

1. **Read expected APIs from the plan:** The implementation plan (`docs/plans/active/[slug].md`) should list expected API calls (e.g., `POST /api/v2/jobs/example_app`, `GET /suggest_content_platform_articles`)
2. **Read actual APIs from both browser-verify reports:** Combine the `network` arrays from the Code Agent's report (handoff evidence) and the Review Agent's independent run (6A)
3. **For each expected API:**
   - **Present with 2xx:** PASS
   - **Present with non-2xx:** REJECT with status code and timing — "expected 2xx from `POST /api/v2/jobs/example_app` but received 502 (45ms) — check proxy config, backend health, CORS headers"
   - **Missing entirely:** REJECT — "expected `POST /api/v2/jobs` but 0 matching requests in HAR — check error handling in the call chain, verify the trigger action fires the request, look for early returns or caught exceptions that prevent the call"
4. **Check for regressions:** If the plan references previously-working API calls, verify they still appear in the HAR (cross-task regression at the network level)

**Report in review output:**
```markdown
### Network Contract Verification:
| Expected API | Code Agent HAR | Review Agent HAR | Verdict |
|-------------|---------------|-----------------|---------|
| `POST /api/v2/jobs/example_app` | 200 (450ms) | 200 (520ms) | ✅ Contract met |
| `GET /suggest_content_platform_articles` | 200 (320ms) | 200 (290ms) | ✅ Contract met |
| `GET /api/v1/config` | — | — | ❌ Missing from both |

**Network Contract Verdict:** [PASS / FAIL — N/N expected APIs verified]
```

**Severity:**
- **REJECT** if any expected API is missing from BOTH HAR reports (broken call chain)
- **REJECT** if any expected API returns 5xx in either report (server failure in browser context)
- **WARN** if an expected API is missing from one report but present in the other (intermittent — investigate)
- **WARN** if any expected API returns 4xx (auth/config issues)

## 7. HANDOFF PROTOCOL

### Plan Auto-Completion (Mandatory — engineering-workflow §5B)
Before producing the handoff block below, UPDATE the active plan file: mark the review pass as done. If remediation tasks were generated, they are already written to the plan (§5A). The plan is the single source of truth — handoffs without plan updates are protocol violations.

### Jira Status Update (On Approve)
When review passes, check if `⟨CueActivePlans⟩/[slug].md` has a `## Jira Tracking` section. If it does, generate an `update-status` payload:
```json
{
  "action": "update-status",
  "timestamp": "[ISO timestamp]",
  "payload": {
    "issueKey": "[from plan Jira Tracking section]",
    "status": "Done",
    "comment": "Review Agent approved. UX score: [X/6]. Moving to Auto-QA."
  }
}
```
Write to `.jira/pending/update-status-[slug]-[timestamp].json`.

### Roadmap Auto-Update (On Approve)
After generating the Jira status update, also update the Roadmap:
1. **Check** if `docs/roadmap/README.md` exists
   - If missing, **create it** using the template from `agent-docs-roadmap.md` Section 2
2. **Read** `docs/roadmap/README.md`
3. **Mark** the corresponding feature/Story as complete
4. **Check** if all Stories in the Epic are now complete → if so, mark Epic as complete
5. **Write** updated roadmap

### On REJECT
Output: "❌ Review failed. [X] critical violations, [Y] warnings. Returning to Code Agent."
Provide fix instructions and load `agent-coding.md`.
*(No Jira status update on rejection — status stays "In Progress")*

### On APPROVE — Handoff (no user gate)

Do **not** ask the user to confirm the next phase (including Auto-QA).

- **Orchestrated (`/o`):** Return `=== SUBAGENT RESULT ===` per `agent-shared-lifecycle.md` §12. The Orchestrator dispatches QA when applicable (skipped for CUE).
- **Direct:** Output the Thin Handoff per `agent-shared-lifecycle.md` §2 — copy-paste block only; do not wait for inline confirmation. Run Playwright / verification only when the Direct workflow explicitly requires it in the plan or user message.

## 8. COMMON REJECTION REASONS

Track these for patterns:

**State & Architecture:**
1. **State management:** Parallel state systems, independent hook instances for shared state
2. **Stale state:** Suppressed ESLint deps, useRef run-once guards that don't survive remounts
3. **Excessive state layers:** More than 2 layers between persistence and UI

**Performance:**
4. **Cascading re-renders:** Expanding/typing in one section re-renders unrelated sections (Pass 1)
5. **Missing effect cleanup:** `useEffect` creates listeners/timers/subscriptions without returning cleanup function (Pass 1)
6. **Array index keys:** Dynamic list uses array index as React key (Pass 1)
7. **Monolithic context:** Single context holds state with vastly different update frequencies (Pass 1)
8. **Inline config:** Credential schemas or field definitions embedded in component files instead of `.config.ts` (Pass 1)

**Design & UX:**
9. **Missing story file**
10. **Modal/popup usage**
11. **File exceeds size threshold:** Component >500 lines (REJECT), >800 lines (HARD STOP); see §2B for full tier table
12. **Hardcoded colors**
13. **Custom CSS/wrapper replacing design-system component**
14. **Module not registered**
15. **Missing empty state or help panel** (Pass 2)

**Observable & Integration:**
16. **Observable failure:** Feature renders with console errors (Pass 5)
17. **State loss:** State doesn't survive page navigation (Pass 5)
18. **Black-box failure:** Happy path doesn't complete end-to-end (Pass 5)
19. **Tests modified to pass:** Tests altered during implementation to match code instead of spec (Pass 3)
20. **Cross-task regression:** Earlier task tests broken by later task changes (Pass 3)

**Verification Contract & Intake (Pass 0):**
21. **Missing verification contract:** Plan for complexity 2+ feature has no Verification Contract section (Pass 0)
22. **Partial contract coverage:** Code Agent evidence exists but doesn't cover all REJECT-severity contract items (Pass 0)
23. **Severity downgrade:** Code Agent reclassified a contract-defined REJECT item as "acceptable" or "good enough" (Pass 0)

**Browser Verification & Network Contract (Auto-QA):**
24. **Missing browser-verify evidence:** Code Agent handoff has no browser-verify report for a UI feature (6A)
25. **Independent verify failure:** Review Agent's browser-verify session fails with different parameters than Code Agent tested (6A)
26. **DOM/CSS described but not executed:** Auto-QA DOM/CSS assertions reported without execution evidence — screenshots or computed style output required (6C)
27. **Missing API in HAR:** Expected API call absent from browser-verify network capture — call chain is broken (6G)
28. **API returns 5xx in browser:** Expected API responds with server error when called from the actual browser flow, even if curl returns 200 (6E/6G)

---

## 9. SELF-MAINTENANCE PROTOCOL (Mitosis)

> ⚠️ **TOKEN WATCH:** If this file exceeds ~5000 tokens, perform Mitosis.

### Trigger
You are about to add a new rule or receive a system update.

### Evaluation
1. **Check Size:** Will this addition push the file over ~5000 tokens?
2. **Check Scope:** Does this new rule introduce a distinct domain?

### Action (If YES to either)
1. **Create New File:** Generate `agent-review-[topic].md`
2. **Add Triggers:** Include shortcut like `/review-[topic]` at top of new file
3. **Migrate:** Move the relevant rules to the new file
4. **Register:** IMMEDIATELY update `docs/_ai_system/rule_registry.md`
5. **Announce:** "Performed Mitosis. Created `agent-review-[topic].md` and registered in rule_registry.md"
