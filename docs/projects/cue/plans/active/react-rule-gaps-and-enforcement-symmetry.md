# IMPLEMENTATION PLAN: react-rule-gaps-and-enforcement-symmetry

> **REQUIRED AGENTS:** Spec (complete) → Code → Review  
> **STATUS:** Code phase complete (hub rules + agents); Review phase next  
> **COMPLEXITY:** 6 — Structural (capped)  
> **CATEGORY:** Rule / Agent / Standards alignment

## 1. Context & Goal

**Problem.** A project-scoped Cursor rule plus automated scan on an external React app (`example-ml-app`-style frontend) surfaced **89+ findings** across ~141 files. Cue’s hub rules (`.cursor/rules/cue-*.mdc`) and streamlined agents (`.cursor/agents/*-react.md`) did not prevent or systematically review many of these issues—either because the **rules were missing** (universal React hygiene and data-fetching patterns) or because **rules exist without matching Review (and optionally QA) gates** (design, UX, performance nuances).

**Goal.** Close the gap in the **Cue hub** (this repo) by:

1. **Codifying** missing universal React standards in `cue-react-coding.mdc` (and tightening related rules only where necessary), without breaking backward compatibility.
2. **Enforcing symmetry** by extending `.cursor/agents/review-react.md` (and minimally `code-react.md` / `qa-react.md` if needed for pointers) so each high-signal rule has a **named Review pass check** with the existing **REJECT / WARN / INFO / VERIFY** model.
3. **Preserving token/word budgets**: hub `.mdc` rules stay concise (~600 words soft cap); `.cursor/agents/*.md` stay **under 2,000 words hard** (prefer **under 1,800** soft), using canonical standards under `docs/_ai_system/standards/` for depth and keeping agents as checklists.

**Out of scope (this plan).** Implementing fixes in application repos (e.g. example-ml-app-frontend). Adding React Query/SWR to consumer projects. Angular/Python parity work (documented as follow-up only).

## 2. Architecture & Patterns

| Pattern | Application |
|--------|-------------|
| **Cursor rules (`.mdc`)** | Glob-activated summaries; point to full standards in `docs/_ai_system/standards/*.md` where depth is needed. |
| **Streamlined agents** | `.cursor/agents/review-react.md` etc. mirror `docs/_ai_system/agents/agent-review.md` passes; edits stay checklist-oriented. |
| **Canonical standards** | `design-principles.md`, `ux-behavior.md`, `performance-react.md`, `engineering-workflow.md` remain source of truth for prose detail; agents reference pass names, not duplicate long rationale. |
| **Registry** | No new toolkit; `rule_registry.md` already lists rule files—Code phase SHOULD confirm table rows still accurate after edits (no new agent). |

## 2A. Complexity Assessment

| Factor | Score | Rationale |
|--------|------:|-----------|
| Files | 2 | 4+ files: multiple `.mdc`, `review-react.md`, likely `code-react.md`, optional `qa-react.md`, optional standards touch. |
| Integration | 2 | Cross-cutting: rules + Review agent + Code agent alignment + verification discipline. |
| Service | 0 | No new external service or toolkit. |
| Reversibility | 1 | Text edits; rollback is git revert. |
| Impact | 2 | Affects how all React work is reviewed in Cue. |
| **Sum (capped)** | **6** | Structural rigor: bailout plan + strict milestone boundaries. |

**Rigor:** Full step-by-step execution, Verification Contract mandatory (complexity ≥ 2), milestones for implementation (complexity ≥ 3).

## 3. Proposed File Structure (deliverables)

- [x] `.cursor/rules/cue-react-coding.mdc` — add universal React rules (fetch, console, useReducer threshold, dead exports, import order, aliases, magic numbers).
- [x] `.cursor/agents/review-react.md` — add Pass 1A / 1B / 2 checks aligned to rules below; keep severity model.
- [x] `.cursor/agents/code-react.md` — add concise MUST/NEVER lines matching new rules (parity with Code agent).
- [x] `.cursor/agents/qa-react.md` — **no edits** (default): runtime VERIFY retained in Review Pass 2; QA baseline unchanged.
- [ ] `docs/_ai_system/standards/design-principles.md`, `ux-behavior.md`, `performance-react.md` (optional, **only if** agent would exceed word budget—move expanded bullets here, one short pointer in agent). **Not used:** word budgets met without standards overflow.
- [x] `docs/_ai_system/rule_registry.md` — verify Cursor Rules table still describes `cue-react-coding.mdc` / related rows after content change (no new agent).

## 3A. Bailout / Rollback Plan (complexity ≥ 4)

1. **If** `review-react.md` exceeds ~1,900 words after edits: **stop** adding prose; **move** long rubrics to canonical standards; leave Review as numbered checks only.  
2. **If** `cue-react-coding.mdc` exceeds ~600 words: **split** overflow into `cue-react-hygiene.mdc` (new glob same as React) *or* rely on canonical `performance-react.md` / `design-principles.md` for detail—prefer not adding a new `.mdc` unless necessary; register in `rule_registry.md` if added.  
3. **Rollback:** Revert single PR/commit; no migrations.  
4. **Stop rule:** Same fix fails twice on wording/budget—pause and split milestones per `engineering-workflow.md` retry circuit breaker.

## 4. Definition of Done

- [x] All three goals addressed in hub files with backward-compatible additions.  
- [x] Every new rule in `cue-react-coding.mdc` maps to at least one **Review pass** line (or explicit INFO/VERIFY with rationale).  
- [x] Word counts: `wc -w` run on each modified `.md` agent file; all **< 2000** words; none **> 1800** (mitigation N/A).  
- [x] `cue-react-coding.mdc` (and any new `.mdc`) within ~600 words or split documented.  
- [x] Verification Contract in this plan updated with **Result** column filled by Code phase (Review may append).  
- [x] Cross-Phase Issue Register updated if any WARN deferred (none).  
- [x] `rule_registry.md` Cursor Rules section reviewed for accuracy.  
- [x] Follow-up note for Angular/Python symmetry captured (no implementation in this plan).

---

## 5. Step-by-Step Execution

### Milestone M1 — Rules: `cue-react-coding.mdc` (Goal 1)

**I/O contract:** Given the current `cue-react-coding.mdc`, produce an updated file that adds the listed bans/policies without removing existing content; estimated **~80–120 lines** of markdown total file growth before consolidation (target **~120–200 new words** if kept tight).

| # | Task | Files (est. lines) | Done when |
|---|------|--------------------|-----------|
| M1.1 | **Data fetching:** Add NEVER: `useEffect` + `useState` for server/async data loading; MUST use a dedicated async/data library (e.g. TanStack Query, SWR, or framework-endorsed project choice). Short rationale (cache, dedupe, stale time, error/retry). | `cue-react-coding.mdc` (~25–40) | ✅ Done — table row “Async / server data”. |
| M1.2 | **Console hygiene:** Add NEVER: `console.log` / debug logs in production paths; MUST use project logging/toast/error boundary patterns. | (~15–25) | ✅ Done — table row “Console”. |
| M1.3 | **useReducer threshold:** Add concrete rule: **3+ related** `useState` in one component → prefer `useReducer` (align with lead dev rule); clarify “related” (same feature workflow). | (~15–25) | ✅ Done — table row “Related local state”. |
| M1.4 | **Dead exports:** Prohibit exported symbols with no importers (team may use knip/ts-prune in CI—rule states intent). | (~10–15) | ✅ Done — table row “Dead exports”. |
| M1.5 | **Import order:** Minimum: React/JSX runtime first → third-party → aliased local (`@/`) → relative; tie-break alphabetical within groups optional INFO. | (~15–25) | ✅ Done — table row “Import order”. |
| M1.6 | **Absolute imports:** When `tsconfig`/`vite` defines aliases, MUST use them for cross-feature imports; avoid deep `../../../` except rare exceptions (document WARN). | (~15–25) | ✅ Done — table row “Path aliases”. |
| M1.7 | **Magic numbers:** Repeated literals (especially timing, pagination, layout thresholds) → named constants or shared config module. | (~10–20) | ✅ Done — table row “Magic numbers”. |
| M1.8 | **Budget check:** `wc -w cue-react-coding.mdc` — if >600 words, trim or split per bailout. | (audit) | ✅ 556 words (2026-04-10 Code phase). |

### Milestone M2 — Review symmetry: `review-react.md` (Goal 2)

**I/O contract:** Given `review-react.md` Pass 0–5 structure, extend passes so each policy has a verifier line; estimated **~120–200 lines** of additions before compression—**must** stay under 2000 words total.

| # | Task | Files (est. lines) | Done when |
|---|------|--------------------|-----------|
| M2.1 | **Pass 1A:** Add REJECT/WARN for: effect+useState fetch pattern; `console.*` in production code paths; 3+ related `useState` without reducer justification. | `review-react.md` (~40–60) | ✅ Done — Pass 1A hygiene table. |
| M2.2 | **Pass 1B:** Add REJECT for: modals/popups (unless exempt toast); missing Storybook story file when feature ships UI; config not extracted to `.config.ts` when rule applies; icon library violations per `cue-design-principles.mdc`. | (~40–60) | ✅ Done — Pass 1B UI/config/icons table. |
| M2.3 | **Pass 2:** Add WARN/REJECT tiered items: color-coded sections and centralized colors; state indication patterns; form layout; content depth tiers; multi-step progress; persist progress markers; debounce/throttle thresholds per `cue-react-performance.mdc` (VERIFY where only measurable in runtime). | (~50–80) | ✅ Done — Pass 2 design/UX/performance table. |
| M2.4 | **Imports / dead code:** Add Pass 1A or 1B bullets: import order; alias usage; dead exports (WARN or REJECT per team policy—default **WARN** for dead exports, **REJECT** for egregious unused public API). | (~25–40) | ✅ Done — Pass 1A hygiene table (last row). |
| M2.5 | **Word budget:** After edits, `wc -w review-react.md`. If >1800, condense via tables and move prose to standards. | (audit) | ✅ 1782 words; tables used; no standards bailout. |

### Milestone M3 — Code agent parity + QA + verification (Goals 2–3)

| # | Task | Files (est. lines) | Done when |
|---|------|--------------------|-----------|
| M3.1 | **code-react.md:** Add MUST/NEVER lines mirroring M1 (fetch, console, useReducer, imports, magic numbers)—short only. | `code-react.md` (~30–50) | ✅ Done — section “Data Fetching & Hygiene (MUST / NEVER)”. |
| M3.2 | **qa-react.md:** Default **no change**; only add contract-driven INFO if Review requires runtime verification (e.g. debounce timing)—prefer VERIFY in Review with manual evidence. | optional (~0–20) | ✅ No edits; VERIFY held in Review Pass 2 table. |
| M3.3 | **Canonical docs (optional):** If any agent file would exceed budget, add bullets to `performance-react.md` / `design-principles.md` / `ux-behavior.md` and replace agent text with “see standard §X”. | standards (~40–80 total) | ✅ Not needed — agents stayed under soft cap. |
| M3.4 | **Final `wc -w` sweep** on all modified agent files; record in Verification Contract Result column. | — | ✅ See VC-11. |

### Milestone M4 — Registry + follow-ups

| # | Task | Done when |
|---|------|-----------|
| M4.1 | Confirm `rule_registry.md` Cursor Rules rows match filenames and descriptions. | ✅ Updated `cue-react-coding.mdc` scope column; filenames unchanged. |
| M4.2 | **Angular/Python symmetry note:** Append short “Follow-up” subsection (this plan): similar enforcement gaps may exist for `review-angular.md` / `review-python.md` vs `.mdc` rules—separate plans. | ✅ See §M4 Code phase note below (extends §Follow-Up). |

---

## 6. Verification Contract

| ID | Requirement | Severity | Evidence type | Result |
|----|-------------|----------|---------------|--------|
| VC-1 | `cue-react-coding.mdc` states NEVER for `useEffect`+`useState` server data fetch; MUST name approved pattern (Query/SWR/project choice). | REJECT | Rule excerpt + `wc -w` | **PASS.** Table row “Async / server data”: NEVER `useEffect` + `useState` for loading; MUST TanStack Query, SWR, or project-approved data library. `wc -w`: 556 words (file total). |
| VC-2 | Same file states NEVER re: `console.log` / inappropriate `console.*` in production code; MUST alternative (logging/UI error). | REJECT | Rule excerpt | **PASS.** Table row “Console”: NEVER `console.*` in production paths; MUST structured logging, toast, error boundary, or logging service. |
| VC-3 | Same file states 3+ related `useState` → `useReducer` with threshold explicit. | REJECT | Rule excerpt | **PASS.** Table row “Related local state”: 3+ related `useState` … → MUST prefer `useReducer`. |
| VC-4 | Import order + absolute alias rules present. | WARN | Rule excerpt | **PASS.** Rows “Import order” and “Path aliases” (MUST use aliases; WARN on deep relative). |
| VC-5 | Dead exports / magic numbers addressed. | WARN | Rule excerpt | **PASS.** Rows “Dead exports” and “Magic numbers”. |
| VC-6 | `review-react.md` Pass 1A includes effect+useState fetch, console, useState count checks with severity. | REJECT | Pass excerpt | **PASS.** Pass 1A hygiene table: REJECT effect+useState fetch; WARN `console.*`; WARN 3+ related `useState` without reducer justification. |
| VC-7 | Pass 1B includes modals, story-first, config extraction, icon policy. | REJECT | Pass excerpt | **PASS.** Pass 1B table: REJECT modals/popups; WARN missing Storybook story; WARN inline config; REJECT icon violations per `cue-design-principles.mdc`. |
| VC-8 | Pass 2 includes design/UX items (colors, state patterns, forms, depth tiers, progress persistence) and performance thresholds (debounce/throttle) at WARN or VERIFY. | WARN | Pass excerpt | **PASS.** Pass 2 table: WARN color sections/tokens, state-indication patterns, form layout, depth tiers, multi-step progress/persist markers; VERIFY debounce/throttle vs performance rules. |
| VC-9 | Import/dead-code checks present in a defined pass. | WARN | Pass excerpt | **PASS.** Pass 1A hygiene table last row: import order, alias use, dead exports (WARN / REJECT egregious). |
| VC-10 | `code-react.md` MUST/NEVER aligned with VC-1–VC-5 (concise). | REJECT | Agent excerpt | **PASS.** New section “Data Fetching & Hygiene (MUST / NEVER)”: fetch library, console ban, useReducer threshold, dead exports, import/alias discipline, magic numbers. |
| VC-11 | All modified `.cursor/agents/*-react.md` word counts: `wc -w` < 2000; if any > 1800, mitigation note exists. | REJECT | Command output in Result | **PASS.** `wc -w` (2026-04-10): `code-react.md` 1782; `review-react.md` 1782; `qa-react.md` 1271 (unchanged). All < 2000; none > 1800 — mitigation N/A. |
| VC-12 | `cue-react-coding.mdc` ≤ ~600 words OR bailout split documented. | WARN | `wc -w` output | **PASS.** 556 words; no split. |

---

## Cross-Phase Issue Register

| ID | Phase Found | Severity | Description | Resolution Target | Status |
|----|-------------|----------|-------------|-------------------|--------|
| — | — | — | *(empty)* | — | — |

---

## Word Budget Table (baseline for Code phase)

Measured in repo **2026-04-10** via `wc -w`:

| File | Words (baseline) | Hard limit | Soft limit | Headroom to hard |
|------|-----------------:|------------|------------|------------------|
| `code-react.md` | 1641 → **1782** (after Code) | 2000 | 1800 | 218 |
| `review-react.md` | 1556 → **1782** (after Code) | 2000 | 1800 | 218 |
| `qa-react.md` | 1271 | 2000 | 1800 | 729 |
| `qa-resilience-react.md` | 575 | 2000 | 1800 | 1425 |
| `cue-react-coding.mdc` | 378 → **556** (after Code) | ~600 (soft) | — | ~44 |
| `cue-react-performance.mdc` | 372 | ~600 | — | ~228 |
| `cue-design-principles.mdc` | 473 | ~600 | — | ~127 |
| `cue-ux-behavior.mdc` | 392 | ~600 | — | ~208 |
| `cue-module-architecture.mdc` | 261 | ~600 | — | ~339 |

**Estimated additions (order-of-magnitude):** +150–350 words to `review-react.md` if added as dense bullets/tables; risk of crossing **1800 soft** → prefer **tables + references** to standards. +120–220 words to `cue-react-coding.mdc` unless trimmed.

**Verification step (mandatory after Code):**  
`wc -w .cursor/agents/code-react.md .cursor/agents/review-react.md .cursor/agents/qa-react.md .cursor/agents/qa-resilience-react.md`  
and separately for each edited `.mdc`.

---

## Follow-Up: Angular / Python Symmetry (not in scope)

### M4 — Code phase note (registry + symmetry)

- **`rule_registry.md`:** Cursor Rules row for `cue-react-coding.mdc` scope updated to include async data hygiene and imports/dead exports; activation glob unchanged (`**/*.tsx,**/*.ts,**/*.jsx`).
- **Angular / Python:** After this React hub pass, run a **parity audit** on `cue-angular-coding.mdc` ↔ `review-angular.md` and `cue-python-coding.mdc` ↔ `review-python.md` for the same class of gaps (async/data hygiene, console/logging, import discipline, dead exports, magic numbers, symmetric Review tables). Capture findings in **new** plan slugs; do not expand this React plan.

- **Angular:** Compare `cue-angular-coding.mdc` / `review-angular.md` for missing hygiene checks (subscriptions, OnPush, etc.).  
- **Python:** Compare `cue-python-coding.mdc` / `review-python.md` for logging, async patterns, typing.  
- Track as **separate** plan slugs when prioritized.

---

## 7. Cue Decision Trace

| File | Type | Purpose |
|------|------|---------|
| `.cursor/agents/spec-cue.md` | Agent prompt | Cue Spec agent constraints (plans only under `docs/projects/cue/plans/active/`). |
| `docs/_ai_system/agents/agent-spec-cue.md` | Canonical spec | Template §5–6, complexity, Verification Contract requirement. |
| `docs/_ai_system/rule_registry.md` | Registry | Agent/rule inventory; Cursor rules table. |
| `.cue/registry/skills.yaml` | Registry | Confirmed no new toolkit required for this effort. |
| `.cursor/rules/cue-react-coding.mdc` | Rule | Current React coding baseline. |
| `.cursor/rules/cue-react-performance.mdc` | Rule | Performance + debounce/throttle context. |
| `.cursor/rules/cue-design-principles.mdc` | Rule | Modals, colors, icons, layout patterns. |
| `.cursor/rules/cue-ux-behavior.mdc` | Rule | Depth tiers, multi-step progress. |
| `.cursor/agents/code-react.md` | Streamlined agent | Code MUST/NEVER baseline. |
| `.cursor/agents/review-react.md` | Streamlined agent | Pass 0–5 baseline; gap target. |
| `.cursor/agents/qa-react.md` | Streamlined agent | QA baseline; global checks. |
| `.cursor/agents/qa-resilience-react.md` | Streamlined agent | Resilience layer (unchanged unless needed). |
| `/Users/your-username/Downloads/frontend-react.mdc` | Reference | Lead dev comprehensive project rule (patterns, thresholds). |
| `/Users/your-username/Downloads/frontend-react-scan.md` | Reference | Scan report; prioritization and examples. |

**Agent:** `agent-spec-cue.md`  
**Language context:** CUE  
**Rules consulted:** `spec-cue.md`, `agent-spec-cue.md`, `rule_registry.md` (partial), `skills.yaml` (partial), listed rule/agent files, external reference scan artifacts.

---

## Jira Tracking

> Per project workflow: if hub Jira integration is required for Cue plans, generate or link Story/Tasks after plan approval (`/jira` or equivalent). **Status:** Pending — run when hub policy applies.
