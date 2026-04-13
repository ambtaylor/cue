# cursor-plan-isolation

> **Project:** `cue` (Cue hub — agent docs and standards only).  
> **Branch (baseline):** `cue-subagents`.  
> **Complexity:** **1** (documentation-only; single milestone).  
> **Jira tracking:** Skipped (`--no-jira`).

## Context and Goal

Close a lifecycle gap: **Code, Review, and QA agents must not treat Cursor plans (`~/.cursor/plans/*.plan.md`) or ad-hoc `/review` analyses as execution inputs.** Only the **Spec** agent consumes those sources; it produces the authoritative Cue plan under `docs/projects/{PROJECT}/plans/active/`. Downstream phases work exclusively from that Cue plan. Cursor plan paths belong in the Cue plan **Decision Trace** as provenance, not as instructions to open external plan files.

**Goals:**

1. Orchestrator phase detection explicitly rejects Cursor plans / review text as satisfying “plan exists.”
2. Spec Task envelopes carry `SPEC_SOURCE` provenance (orchestrated mode); shared lifecycle and handoffs separate Spec vs Code/Review obligations.
3. Code and Review agent files no longer require `CURSOR PLAN` in handoffs; shared lifecycle documents copy-forward rules without read access.

## Tasks

| # | Task | Target |
|---|------|--------|
| 1 | Add anti-pattern under phase detection: Cursor plans and review analyses are Spec inputs only; they do not satisfy “Cue plan exists.” | `docs/_ai_system/agents/agent-orchestrator.md` §2 |
| 2 | Document Spec-only `SPEC_SOURCE` in orchestrator spawning protocol; align §12 note | `agent-orchestrator.md` §3; `agent-shared-lifecycle.md` §12 |
| 3 | Expand §4: review analysis as input; **FORBIDDEN** gate for non-Spec agents | `agent-shared-lifecycle.md` §4 |
| 4 | Rework §2 handoff: Spec includes `CURSOR PLAN` when used; `PLAN` always Cue plan path; Code/Review omit `CURSOR PLAN` from requirements; copy-forward without reading | `agent-shared-lifecycle.md` §2 |
| 5–7 | Remove `CURSOR PLAN` from Code agent handoff requirements | `code-react.md`, `code-python.md`, `code-angular.md` |
| 8–10 | Remove `CURSOR PLAN` from Review agent handoff requirements | `review-react.md`, `review-python.md`, `review-angular.md` |
| 11 | Align CUE Code/Review canonical handoff templates (no Cursor plan reads) | `docs/_ai_system/agents/agent-coding-cue.md`, `agent-review-cue.md` |

## Done When

- All rows in the task table are reflected in committed doc edits.
- Direct mode (`/spec`, `/code`, `/review`) and orchestrated mode (`/o`) narratives stay consistent: one Cue plan path in `PLAN`; Spec-only consumption of `~/.cursor/plans/` and review transcripts.

## Decision Trace

| Type | Detail |
|------|--------|
| Orchestrated task | User envelope: Cursor Plan Isolation; LANGUAGE=CUE; QA phases N/A |
| Constraint | No application source; hub docs and `.cursor/agents/*` only |

## Execution State

- [x] Spec — plan authored
- [x] Code — documentation edits applied
- [x] Review — verified against plan
