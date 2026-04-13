# Orchestration Refactor — Subagent Pipeline with Remediation Loops and Autonomous QA

> **Status:** Code complete — M1 + M2 + M3 + M4 done. M3 implements Thin Dispatch, `/orchestrate` routing, QA Resilience L2, and Code self-correction. M4 adds memory-backed milestone auto-chain protocol and envelope/lifecycle fields.
> **Complexity:** 4 (3 milestones, ~1380 lines, 15 files (M3), cross-cutting architectural change)
> **Cursor Plan:** `~/.cursor/plans/cue-subs_orchestration_refactor_e7678e91.plan.md`
> **Branch:** `cue-subagents`

---

## Problem Statement

Three systemic issues prevent cue-subs from operating as a subagent-native orchestration system:

1. "Each phase runs in its own chat" rules (14 locations) contradict the Orchestrator's Task-based subagent model, causing conflicting handoff contracts.
2. The Orchestrator chain is strictly linear (Spec > Code > Review) with no feedback loop. Review findings produce "Remediation Tasks" that nobody picks up. WARNs are deferred indefinitely.
3. QA/Auto-QA is embedded inside the Review agent and is routinely skipped due to context budget pressure. No independent QA subagent exists.

## Design Decisions

- **Dual-mode isolation:** Orchestrated mode (`/o`) uses Task subagent boundaries for isolation; Direct mode (bare `/spec`, `/code`, `/review`) keeps chat-based isolation with handoff blocks. Both are valid.
- **CUE through Orchestrator:** CUE engineering joins the orchestrated pipeline (spec/code/review chain). QA is N/A for CUE.
- **WARNs are not deferrable:** Both WARN and REJECT trigger the remediation loop. Only exception: explicit plan-referenced deferral to a named later milestone.
- **QA is fully autonomous:** Fresh server starts, no skipping, no escape hatches. Auto-dispatched after Review. Servers left running for human review.
- **Remediation circuit breaker:** Max 3 Code+Review/QA cycles before escalating to user.

---

## Milestone 1: Dual-Mode Isolation + Remediation Loop + WARN Hardening

**Demo sentence:** After M1, the Orchestrator stays in one chat, dispatches spec/code/review (including CUE) as subagents, and automatically loops Review findings back through Code for remediation — with WARNs treated as blocking.

### Task Table

| # | Task | Files (est. lines) | Tests | Status | Notes |
|---|------|--------------------|-------|--------|-------|
| 1 | Rewrite agent-shared-lifecycle.md §2 for dual-mode context isolation | `docs/_ai_system/standards/agent-shared-lifecycle.md` (~40) | N/A | ✅ Done | §2 Orchestrated/Direct; §11 updated; §9 WARN hardened |
| 2 | Update cue-supervisor.mdc §6 context isolation + CUE routing | `.cursor/rules/cue-supervisor.mdc` (~20) | N/A | ✅ Done | Dual-mode; CUE via Orchestrator |
| 3 | Update cue-engineering.mdc isolation + WARN enforcement | `.cursor/rules/cue-engineering.mdc` (~15) | N/A | ✅ Done | "per agent context"; WARN enforcement row added |
| 4 | Update .cursorrules isolation + CUE routing + lifecycle flow | `.cursorrules` (~20) | N/A | ✅ Done | §3 dual-mode; CUE routing; lifecycle text |
| 5 | Update engineering-workflow.md §2B isolation + §6 enforcement | `docs/_ai_system/standards/engineering-workflow.md` (~30) | N/A | ✅ Done | Dual-mode isolation; WARN enforcement rows; context budget text |
| 6 | Update agent-orchestrator.md: CUE routing + remediation loop | `docs/_ai_system/agents/agent-orchestrator.md` (~120) | N/A | ✅ Done | CUE included; §4A Remediation Loop with 3-cycle breaker; YOLO/aggregation/errors updated |
| 7 | Update all 11 .cursor/agents/*.md: handoff language | `.cursor/agents/*.md` (~55 total) | N/A | ✅ Done | "own agent context" with dual-mode explanation |
| 8 | Add structured remediation output to review-*.md | `.cursor/agents/review-{react,python,angular}.md` (~45 total) | N/A | ✅ Done | REMEDIATION ITEMS format; WARN = must fix |
| 9 | Add Remediation Mode to code-*.md | `.cursor/agents/code-{react,python,angular}.md` (~30 total) | N/A | ✅ Done | Remediation Mode + REMEDIATION RESULT format |

### Increment I/O Contracts (M1)

| Increment | Input | Output |
|-----------|-------|--------|
| Task 1 (shared lifecycle) | Current §2 with "COPY TO NEW CHAT", current §9 with WARN deferral, current §11 | §2 dual-mode with Orchestrated/Direct branches; §9 with WARN→remediation; §11 updated flow |
| Task 6 (orchestrator) | Current linear chain (§4), CUE exclusion (§1), no loop | §1 CUE included; §4A Remediation Loop Protocol with circuit breaker; §4 YOLO updated; §6 loop tracking; §7 loop errors |
| Task 8 (review output) | Current review severity model and plain-text remediation tasks | Structured `=== REMEDIATION ITEMS ===` block with file, severity, description, suggested fix |
| Task 9 (code remediation) | Current code agents accept only full plan input | New "Remediation Mode" section: accepts remediation task list, scopes work, reports per-item |

---

## Milestone 2: QA Subagent Extraction + Interface Contract

**Demo sentence:** After M2, the Orchestrator auto-dispatches a fully autonomous QA subagent after Review, which starts fresh servers, runs all verification checks without skipping, and feeds findings back through the remediation loop.

### Task Table

| # | Task | Files (est. lines) | Tests | Status | Notes |
|---|------|--------------------|-------|--------|-------|
| 10 | Create qa-react.md | `.cursor/agents/qa-react.md` (~150 new) | N/A | ✅ Done | 6 autonomy rules, fresh-start protocol, QA RESULT + REMEDIATION ITEMS format |
| 11 | Create qa-python.md | `.cursor/agents/qa-python.md` (~120 new) | N/A | ✅ Done | API checks, fresh-start, no browser-verify (N/A), same autonomy rules |
| 12 | Create qa-angular.md | `.cursor/agents/qa-angular.md` (~130 new) | N/A | ✅ Done | DesignSystem rendering, route checks, same autonomy rules |
| 13 | Add QA dispatch + loop to agent-orchestrator.md | `docs/_ai_system/agents/agent-orchestrator.md` (~60) | N/A | ✅ Done | §4B QA Dispatch Protocol; CUE skip; QA row in §3/§6/§7 |
| 14 | Remove Auto-QA from review-*.md | `.cursor/agents/review-{react,python,angular}.md` (~-30 total) | N/A | ✅ Done | Replaced with QA Delegation note; Review keeps passes 0-5 |
| 15 | Update lifecycle flow in standards | `engineering-workflow.md`, `agent-shared-lifecycle.md`, `.cursorrules` (~40) | N/A | ✅ Done | QA in flow/enforcement; dual-mode wording fixed (Issue #4); §11 reordered |
| 16 | Extend Subagent Interface Contract | `docs/_ai_system/standards/agent-shared-lifecycle.md` §12 (~80) | N/A | ✅ Done | Remediation Input/Output, QA Result, Loop Metadata; CUE in LANGUAGE (Issue #5) |

### Increment I/O Contracts (M2)

| Increment | Input | Output |
|-----------|-------|--------|
| Task 10 (qa-react) | review-react.md Auto-QA sections, browser-verify skill API, Verification Contract format | Standalone qa-react.md with 6 autonomy rules, fresh-start protocol, structured QA result block |
| Task 13 (orchestrator QA) | Current orchestrator with no QA stage | QA in subagent matrix; auto-dispatch after Review PASS; QA→Code→QA remediation loop; CUE skip |
| Task 16 (interface contract) | Current §12 with SUBAGENT RESULT/ERROR only | Remediation Input spec, Remediation Output spec, QA Result spec, Loop Metadata spec |

---

## Verification Contract

| # | Item | Type | Severity | Command / Check | Result |
|---|------|------|----------|-----------------|--------|
| V1 | "each phase runs in its own chat" replaced in non-Direct-mode paths | Text search | REJECT | `rg "runs in its own chat" docs/ .cursor/ .cursorrules` — remaining matches are in Direct-mode explanations only | PASS — Direct-mode usage is intentional; Orchestrated mode uses "subagent boundary" |
| V2 | "COPY TO NEW CHAT" removed from non-Direct-mode paths | Text search | REJECT | `rg "COPY TO NEW CHAT" .cursor/agents/` returns 0 matches (only in agent-shared-lifecycle.md Direct mode section) | PASS — 0 matches in .cursor/agents/ |
| V3 | agent-orchestrator.md contains §4A Remediation Loop Protocol | Content check | REJECT | Section header exists; contains circuit breaker (max 3); contains WARN trigger language | PASS — §4A present with 3-cycle breaker, WARN trigger, Remediation Envelope |
| V4 | WARN severity language updated: "must fix" not "may defer" | Text search | REJECT | `rg "may defer" .cursor/agents/review-` returns 0 matches | PASS — 0 matches |
| V5 | CUE routing goes via Orchestrator in .cursorrules and cue-supervisor.mdc | Content check | REJECT | CUE row in routing table shows "Via: Orchestrator" or equivalent | PASS — "CUE engineering joins the orchestrated pipeline" in both files |
| V6 | qa-react.md, qa-python.md, qa-angular.md exist with autonomy rules | File existence + content | REJECT | All 3 files exist; each contains "No skipping", "Fresh server starts", "No escape hatches" | PASS — all 3 files exist; 3 autonomy rule matches per file |
| V7 | Orchestrator dispatches QA automatically after Review | Content check | REJECT | agent-orchestrator.md contains QA auto-dispatch section; no user prompt language | PASS — §4B QA Subagent Dispatch Protocol present |
| V8 | QA skipped for CUE language | Content check | WARN (deferred to M2 task 13) | agent-orchestrator.md QA dispatch contains CUE skip condition | PASS — 6 CUE skip references across §3/§4B/§6 |
| V9 | Review agents no longer contain Auto-QA sections (M2) | Text search | REJECT | `rg "Auto-QA" .cursor/agents/review-` returns 0 matches after M2 | PASS — 0 matches |
| V10 | Subagent Interface Contract has remediation + QA specs | Content check | REJECT | §12 of agent-shared-lifecycle.md contains Remediation Input, Remediation Output, QA Result, Loop Metadata | PASS — 5 section matches in §12 |
| V11 | `/orchestrate` and `/o` in .cursorrules AND cue-supervisor.mdc recognized shortcuts | Text search | REJECT | Both files list `/orchestrate` (alias `/o`) | PASS — present in both |
| V12 | `--yolo` and `--direct` purged from .cursorrules, cue-supervisor.mdc, agent-orchestrator.md | Text search | REJECT | `rg "--yolo\|--direct"` returns 0 in those 3 files | PASS — 0 matches |
| V13 | `--pause` documented in .cursorrules modifiers, supervisor modifiers, orchestrator §4 | Content check | REJECT | All three files describe `--pause` | PASS — present in all 3 |
| V14 | Self-Correction Loop in all 3 code-*.md files | Content check | REJECT | `rg "Self-Correction Loop" .cursor/agents/code-` matches 3 files | PASS — 3 matches |
| V15 | Global Baseline Checks in all 3 qa-*.md files | Content check | REJECT | `rg "Global Baseline Checks" .cursor/agents/qa-` matches 3 files | PASS — 3 matches |
| V16 | qa-resilience-*.md files exist with R1-R10 tables | File existence + content | REJECT | 3 files in .cursor/agents/qa-resilience-* | PASS — 3 files, each with R1-R10 |
| V17 | Auto-chain is DEFAULT in agent-orchestrator.md §4 | Content check | REJECT | §4 leads with "Auto-Chain (Default)" | PASS — confirmed |
| V18 | QA L1 and L2 both skip for CUE in orchestrator | Content check | WARN | §4B and §4C contain CUE skip conditions | PASS — 6+ CUE skip refs |
| V19 | Thin dispatch: main chat does NOT call sequentialthinking | Content check | REJECT | .cursorrules "does NOT" list; §6 defers to subagents | PASS — confirmed |
| V20 | `--direct` purged from lifecycle and engineering-workflow | Text search | WARN | `rg "--direct" docs/_ai_system/standards/` returns 0 | PASS — 0 matches after remediation |

---

## Cross-Phase Issue Register

| # | Phase Found | Severity | Description | Resolution Target | Status |
|---|-------------|----------|-------------|-------------------|--------|
| 1 | Review (M1) | REJECT | review-python.md Severity Model: WARN = "SHOULD fix" contradicts blocking policy | M1 remediation | CLOSED — fixed to "MUST fix" |
| 2 | Review (M1) | REJECT | review-angular.md Severity section: "should fix...register entry" mismatches Remediation section | M1 remediation | CLOSED — aligned to "must fix...named later milestone" |
| 3 | Review (M1) | REJECT | engineering-workflow.md §6: spec-test WARN "not blocking" contradicts WARN enforcement | M1 remediation | CLOSED — changed to "blocking per default WARN policy" |
| 4 | Review (M1) | WARN | engineering-workflow.md §3C/§6 residual "per chat" wording not updated to "agent context" | M2 (task 15) | CLOSED — dual-mode wording applied in M2 |
| 5 | Review (M1) | WARN | Orchestrator + lifecycle §12 LANGUAGE enum omits CUE | M2 (task 16) | CLOSED — CUE added to §12 LANGUAGE field |
| 6 | Review (M1) | WARN | code-*.md remediation result lacks DEFERRED status for plan-deferred items | Memory-Backed Harness Loop (Phase 4) | CLOSED — Resolved via milestone_commit deferred_items field + §5A auto-chain carry-forward. Items deferred with DEFERRED:M[N] status are tracked in milestones table and carried forward by Orchestrator. |
| 7 | Review (M1) | WARN | cue-supervisor.mdc /code constraint missing "plan MUST exist" (pre-existing) | Follow-up | OPEN |

---

## Milestone 3: Thin Dispatch + `/orchestrate` Routing + QA Resilience + Code Self-Correction

**Demo sentence:** After M3, the Supervisor is a thin dispatcher that immediately spawns subagents; `/orchestrate` (`/o`) runs the full auto-chaining pipeline; Code subagents self-correct build failures before returning; and QA has two layers (L1 global baseline, L2 resilience).

### Task Table

| # | Task | Files (est. lines) | Tests | Status | Notes |
|---|------|--------------------|-------|--------|-------|
| 17 | Update .cursorrules: /orchestrate, /o, thin dispatch, remove --direct/--yolo | `.cursorrules` (~152 delta) | N/A | ✅ Done | v3.1 Thin Dispatch; /orchestrate and /o shortcuts; bare shortcuts direct |
| 18 | Update cue-supervisor.mdc: parallel routing changes | `.cursor/rules/cue-supervisor.mdc` (~79 delta) | N/A | ✅ Done | Thin Dispatcher; removed --yolo/--direct; added --pause |
| 19 | Update agent-orchestrator.md: auto-chain, QA L2, thin dispatch | `docs/_ai_system/agents/agent-orchestrator.md` (~153 delta) | N/A | ✅ Done | Auto-chain default; §4C QA Resilience; removed --yolo/--direct |
| 20 | Add Self-Correction Loop to code-react/python/angular.md | `.cursor/agents/code-{react,python,angular}.md` (~90 total) | N/A | ✅ Done | 3-cycle internal loop; circuit breaker output |
| 21 | Add Global Baseline Checks to qa-react/python/angular.md | `.cursor/agents/qa-{react,python,angular}.md` (~105 total) | N/A | ✅ Done | G1-G8 checks; language-specific additions |
| 22 | Create qa-resilience-react.md | `.cursor/agents/qa-resilience-react.md` (~new) | N/A | ✅ Done | R1-R10: state, memory, process, DOM, error, network |
| 23 | Create qa-resilience-python.md | `.cursor/agents/qa-resilience-python.md` (~new) | N/A | ✅ Done | R1-R10: shutdown, connections, concurrency, recovery |
| 24 | Create qa-resilience-angular.md | `.cursor/agents/qa-resilience-angular.md` (~new) | N/A | ✅ Done | R1-R10: OnPush, lazy modules, subscriptions, NgRx |
| 25 | Update agent-shared-lifecycle.md: QA L2 interface contract | `docs/_ai_system/standards/agent-shared-lifecycle.md` (~53 delta) | N/A | ✅ Done | §11A QA Resilience contract; §12 L2 phase values |
| 26 | Update engineering-workflow.md + cue-engineering.mdc: QA rows | `docs/_ai_system/standards/engineering-workflow.md` (~28 delta), `.cursor/rules/cue-engineering.mdc` (~11 delta) | N/A | ✅ Done | Checks 6-7 (L1/L2); enforcement rows |

---

## Execution State

| Milestone | Status | Last Updated |
|-----------|--------|--------------|
| M1 | complete — all 9 tasks done, V1-V5 PASS | 2026-03-20 |
| M2 | complete — all 7 tasks done, V6-V10 PASS | 2026-03-21 |
| M3 | complete — all 10 tasks done (17-26), 12 files modified, 3 new files created | 2026-03-21 |
| M4 (Memory Harness) | complete — milestone auto-chain protocol, envelope update, lifecycle update, Issue #6 closed | 2026-03-21 |

---

## Bailout Plan

If M1 changes cause agents to produce conflicting handoff formats (some Orchestrated, some Direct), the fallback is to revert to chat-based isolation universally and rework the subagent contract from scratch. Git revert to pre-M1 commit.

If M2 QA subagents consume too much context or time, the fallback is to keep Auto-QA embedded in Review but add the autonomy rules (no-skip, fresh-start) directly to review-*.md instead.
