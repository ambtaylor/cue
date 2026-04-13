# Orchestration harness: autonomous `/o` auto-chain

## Context & Goal

Remove conflicting PAUSE/YOLO and “Handoff Mode” signals so `/orchestrate` (`/o`) runs **Spec → Code → Review** (and QA → QA Resilience when not CUE) **without** stopping to ask the user what to do next. The **`--pause` flag on `/o`** is the sole intentional stop between phases or milestones.

**SPEC_SOURCE:** `review_transcript` (orchestration review analysis).

## Complexity

**2** — documentation and profile alignment across hub agents and project profiles.

## Jira Tracking

_Generate payload via Jira hook if missing:_ Story for “Orchestration auto-chain harness doc alignment”.

## Step-by-Step Execution

| # | Task | Outcome |
|---|------|---------|
| 1 | Project profiles (6) + template | No Handoff Mode / PAUSE / YOLO in CUE OPERATION MODE |
| 2 | `agent-orchestrator.md` | Phase chaining + state machine; no “Handoff Mode”; milestone spawn wording |
| 3 | Canonical agents (spec/coding/review/security/dac) | Single handoff section; no user confirmation prompts |
| 4 | `agent-shared-lifecycle.md` §12 | Prohibition on “Ready?” / “Proceed?” in orchestrated mode |
| 5 | `.cursor/agents/code-react.md` + `agent-coding.md` | Complexity 6 checkpoint qualified as Direct-only |
| 6 | `profile-mdc` + `install-cue.ts` | No Handoff Mode in generated `.mdc` |
| 7 | Registry / hub README | Remove stale `--yolo` / PAUSE-YOLO docs where applicable |

## Verification Contract

| ID | Requirement | Severity |
|----|-------------|----------|
| V1 | No `Handoff Mode` / PAUSE / YOLO bullets in `docs/_ai_system/standards/project-profile.md` section 2 | REJECT |
| V2 | All six `docs/projects/*/profile.md` files lack Handoff Mode block | REJECT |
| V3 | `agent-orchestrator.md` §4 describes auto-chain default; `--pause` only; includes milestone state machine | REJECT |
| V4 | §5 milestone step says spawn next Code subagent (not “prompt user”) | REJECT |
| V5 | Canonical agents listed in review have unified handoff (no PAUSE/YOLO subsections) | REJECT |
| V6 | `agent-shared-lifecycle.md` §12 forbids “Ready for next phase?” / “Proceed?” for orchestrated subagents | REJECT |

## Done when

- [ ] V1–V6 satisfied
- [ ] `rg "Handoff Mode" docs/projects docs/_ai_system/standards/project-profile.md` returns no profile matches (orchestrator may mention “do not use Handoff Mode” — acceptable)
- [ ] `rg "### PAUSE Mode" docs/_ai_system/agents/` returns 0 matches

## Execution State

| Milestone | Status |
|-----------|--------|
| M1 Harness doc alignment | In progress |
