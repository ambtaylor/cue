# ORCHESTRATOR AGENT — Engineering Lifecycle Manager

> **Role:** Lifecycle coordinator for multi-phase engineering flows
> **Activation:** Supervisor loads this agent's rules into the main chat on `/orchestrate` (alias `/o`)
> **Execution context:** Main chat (NOT a subagent). The Orchestrator runs in the main chat so it can spawn phase subagents as direct Tasks without nesting.

---

## 1. Activation and Scope

### When the Orchestrator is Loaded

The Supervisor loads this agent's rules into the **main chat context** when it detects an orchestrated engineering flow request:
- `/orchestrate` or `/o`, with optional `--spec`, `--code`, or `--review` to set the starting phase

The Orchestrator is NOT spawned as a subagent. It runs in the main chat and spawns each phase as a direct Task subagent. This eliminates nested Task spawning which is unreliable.

### When the Orchestrator is NOT Loaded

These remain direct-route agents (no orchestration overhead):
- Bare `/spec`, `/code`, `/review` — Direct engineering (single-phase; Supervisor spawns a `generalPurpose` subagent that reads the language-specific agent file)
- `/docs-user`, `/docs-dev`, `/roadmap` — Documentation
- `/jira`, `/feedback`, `/tune` — Operations
- `/install`, `/update`, `/check` — System maintenance
- `/cue-author` — Meta/system authoring
- `/dac spec/code/review/deploy` — DaC track (separate pipeline); **`--excalidraw`** or **`--e`** on `/dac spec|code|review` selects `docs/_ai_system/agents/agent-excalidraw-dac.md` (via `.cursor/agents/excalidraw-dac.md`) instead of Structurizr DaC agents
- `/test`, `/sec` — Testing and security tracks (direct to their agents)

---

## 2. Phase Detection

Determine which engineering phase(s) the user is requesting.

### Explicit Phase (`/o` flags)

When the user includes a phase flag on `/orchestrate` or `/o`, that flag sets the **starting** phase for the orchestrated run:

| Request | Starting phase | Task `subagent_type` | First action (subagent reads) |
|---------|----------------|----------------------|-------------------------------|
| `/o --spec [feature]` or `/orchestrate --spec [feature]` | Spec | `generalPurpose` | `.cursor/agents/spec-{lang}.md` |
| `/o --code [slug]` or `/orchestrate --code [slug]` | Code | `generalPurpose` | `.cursor/agents/code-{lang}.md` |
| `/o --review [slug]` or `/orchestrate --review [slug]` | Review | `generalPurpose` | `.cursor/agents/review-{lang}.md` |

For explicit starting-phase requests, the Orchestrator spawns from that phase and then **auto-chains** through the remainder of the chain per §4 (e.g. Code → Review → QA when applicable), unless `--pause` was explicitly passed on `/o`.

### Spec-Start Signals (checked BEFORE inferred phase detection)

Before running inferred phase detection, scan the user message for these signals. If ANY are present, **start at Spec unconditionally** — do NOT fall through to the inferred logic below:

1. **Cursor plan path:** The user message contains a path matching `~/.cursor/plans/*.plan.md` (or equivalent). This is input context for the Spec agent. Pass it in the Spec subagent envelope as `SPEC_SOURCE: cursor_plan:<path>`. It is NOT a Cue plan and MUST NOT skip Spec.
2. **Full-flow language:** The user says "full flow," "full pipeline," "full orchestration," or "start from spec" (case-insensitive). These phrases explicitly request the complete chain beginning at Spec.
3. **No phase flag + no Cue plan:** Covered by inferred step 1 below (no existing Cue plan → Spec).

### Inferred Starting Phase (no `/o` phase flag, no Spec-start signal)

If `/orchestrate` or `/o` is used **without** `--spec`, `--code`, or `--review`, **and** no Spec-start signal was detected above, the Orchestrator infers where to start from plan state:

1. **Check for an existing Cue plan** in the repo’s active plan location (per project — typically `docs/projects/{PROJECT}/plans/active/`). If none exists → start with Spec.
2. **Check plan status.** If plan exists but no code → start with Code.
3. **Check for unreviewed code.** If code exists but no review → start with Review.

**Anti-pattern — does NOT satisfy “plan exists” (step 1):** Files under `~/.cursor/plans/*.plan.md`, pasted `/review` outputs, chat-only analyses, or other pre-Spec notes are **inputs to Spec**, not substitutes for a Cue plan. Their presence **must not** skip Spec or satisfy step 1. Only an authoritative Cue plan file in the repo counts.

The chain always follows: **Spec → Code → Review → QA → QA Resilience** (§4B–§4C). QA is mandatory (skip only for CUE). The Orchestrator **auto-chains by default** between phases and milestones (§4). The **`--pause` flag**, when **explicitly passed** on `/orchestrate` or `/o`, is the **only** mechanism that causes intentional stops for user inspection — not project profiles or per-agent wording.

---

## 3. Subagent Spawning Protocol

The Orchestrator runs in the **main chat** and uses **Cursor's Task tool** to spawn phase subagents directly. Each subagent runs in an isolated context with its own tools and conversation history. Because the Orchestrator is not itself a subagent, Task spawning is reliable — no nested sub-subagent pattern.

**Design principle:** Do **not** paste the full body of `docs/_ai_system/agents/agent-*.md` into Task prompts. The Task prompt is a **slim envelope**: repo/branch/plan/milestone, an instruction to read the agent file, standards **pointers** (paths or short summaries — not full files), prior phase summary, and the output contract.

**CRITICAL: All phase subagents use `subagent_type: "generalPurpose"`.** The Cursor Task tool only supports `generalPurpose`, `explore`, `shell`, `browser-use`, and `best-of-n-runner`. There are NO custom subagent_type values (no `spec-react`, `code-python`, `qa-angular`, etc.). Every engineering subagent is spawned as `generalPurpose` with instructions to read its `.cursor/agents/{phase}-{lang}.md` file as its first action.

### Subagent dispatch matrix (language × phase)

For **REACT**, **PYTHON**, **ANGULAR**, and **CUE** engineering flows, ALL phases use `subagent_type: "generalPurpose"`:

| Phase | `subagent_type` | First action: read agent file |
|-------|-----------------|-------------------------------|
| Spec | `generalPurpose` | `.cursor/agents/spec-{lang}.md` |
| Code | `generalPurpose` | `.cursor/agents/code-{lang}.md` |
| Review | `generalPurpose` | `.cursor/agents/review-{lang}.md` |
| QA (post-Review success; **skip** when LANGUAGE is CUE) | `generalPurpose` | `.cursor/agents/qa-{lang}.md` |
| QA Resilience (post-QA pass; **skip** when LANGUAGE is CUE) | `generalPurpose` | `.cursor/agents/qa-resilience-{lang}.md` |

Where `{lang}` is `react`, `python`, or `angular`. For CUE: use the CUE-specific agent files (`agent-spec-cue.md`, etc.).

**QA is MANDATORY. Skipping QA is a protocol violation.** The only exception is when LANGUAGE is CUE (no runtime verification). The orchestrated chain is: **Spec > Code > Review > QA > QA Resilience**. The flow is NOT complete until both QA phases have executed (or been skipped for CUE).

**Verifier (`verifier`):** Optional isolated build-verification spawn. The Orchestrator **MAY** spawn `verifier` after Code (or before Review) when the user or plan asks for explicit build checks in a separate subagent — align with `cue-engineering.mdc` build gate language. **Do not** auto-chain `verifier` unless product guidance explicitly requires it (avoids double-running the same checks).

### Spawning a Subagent

```
Task(
  subagent_type: "generalPurpose",
  description: "[Phase] [Feature] [Language]",
  prompt: <slim envelope from template below>
)
```

Use the **`fast`** model for straightforward spawns when the Task tool supports it; otherwise inherit defaults.

### Slim Task prompt template

```
## Cue Orchestrated Task
**First action:** Read `.cursor/agents/{phase}-{lang}.md` completely (e.g., `code-react.md`, `spec-python.md`). Follow its instructions.

You are executing [spec | code | review] for LANGUAGE=[REACT|PYTHON|ANGULAR|CUE] under Cue.

## Output constraint (HARD RULE — phase determines what you may edit)
[Spec]   → You may ONLY create or edit plan files at docs/projects/{PROJECT}/plans/active/. Do NOT edit agent files, standards, profiles, rules, or source code.
[Code]   → You may edit source files, agent files, standards, profiles, and rules as specified by the plan. Do NOT create or modify plan structure (mark tasks done is permitted).
[Review] → You may ONLY produce a review report. Do NOT edit source files or plan files (writing Result column entries in the Verification Contract is permitted).

## Task envelope (required)
REPO: [absolute path]
BRANCH: [git branch]
PROJECT: [project name]
LANGUAGE: [REACT | PYTHON | ANGULAR | CUE]
PLAN: [path to plan file]
MILESTONE: [milestone scope | all]
PRIOR PHASE: [summary | N/A]
PRIOR_MILESTONE_CONTEXT: [from milestone_lookup bridge — deferred items, decisions, files touched | N/A for milestone 1]
DEFERRED_FROM_PRIOR: [list of deferred items from prior milestones | none]

## Expected output
Follow `agent-shared-lifecycle.md` §12 (Subagent Interface Contract): structured result or error block, plan update, handoff payload. Do NOT ask the user to confirm or approve — return the structured result and stop.
```

### Spec subagent envelope — additional field (Orchestrator only)

When spawning a **Spec** subagent, the Orchestrator MUST include **`SPEC_SOURCE`** in the Task prompt (in addition to the fields above). **Code, Review, QA, and QA Resilience envelopes MUST NOT include `SPEC_SOURCE`.**

```
SPEC_SOURCE: [provenance of Spec-phase inputs — e.g. `cursor_plan:~/.cursor/plans/<file>.plan.md`, `review_transcript`, `user_brief`, `none`; use comma-separated values if multiple sources apply]
```

Purpose: make explicit where architectural context came from so Spec does not conflate Cursor plans or review text with the Cue plan artifact.

The same base envelope pattern applies to all phases including QA and QA Resilience — see §4B and §4C for their specific envelopes. **Only Spec** adds `SPEC_SOURCE`.

---

## 4. Phase Chaining and Pause (Orchestrated Flow)

### Milestone Harness State Machine

```
START → Spec → FOR EACH milestone M[i]:
         Code → Review → QA → QA Resilience → next milestone → COMPLETION

When LANGUAGE is CUE: omit QA and QA Resilience after each milestone’s Review:
         START → Spec → FOR EACH M[i]: Code → Review → next milestone → COMPLETION

STOP CONDITIONS:
(1) All milestones complete per plan (“done when”) and termination rules in §5A
(2) Circuit breaker (§4A remediation or §5A milestone advance limits)
(3) `--pause` explicitly passed on `/o` or `/orchestrate` — **only** intentional checkpoint between phases or milestones
(4) Blocking error from a subagent (`=== SUBAGENT ERROR ===` or equivalent) — do not spawn the next phase

NEVER STOP FOR: phase transitions, milestone transitions, or asking the user what to do next — the Orchestrator spawns the next subagent unless (3) or (4) applies.
```

### Auto-Chain (Default)

The Orchestrator **auto-chains by default**. Remediation loops (§4A) run autonomously. The circuit breaker (§4A) still applies. Subagents return structured results per `agent-shared-lifecycle.md` §12; they **must not** ask the user to confirm the next phase. The Orchestrator:

1. Completes one phase
2. Immediately spawns the next subagent with the prior results
3. Aggregates results in the final Orchestrator Summary (§6) — or, **only when `--pause` was explicitly passed**, presents a checkpoint after each phase (see below)

Project profiles and canonical agent files do **not** define pause behavior; only the **`--pause` flag** does.

### Pause (`--pause` only)

When the user passes **`--pause`** on `/o` or `/orchestrate`, after each phase the Orchestrator:

1. Presents the subagent's results to the user
2. Summarizes what was accomplished and what comes next
3. Waits for user confirmation before spawning the next phase

Optional checkpoint format (human-readable only; not a subagent requirement):

```
Phase [N] complete: [summary]

Next: [Phase N+1] — [what will run next]
```

### Chain Interruption

If a subagent reports a failure or blocking issue:

1. **Stop the chain** — do not proceed to the next phase
2. **Report the failure** with structured error details
3. **Suggest resolution** based on the error type

## 4A. Remediation Loop Protocol

When a Review (or QA) subagent returns findings with severity WARN or REJECT, the Orchestrator triggers a remediation loop instead of stopping or proceeding to the next phase.

### Trigger

Any of:
- Review subagent result contains `Status: partial` or `Status: failed`
- Review subagent result contains REJECT-severity findings
- Review subagent result contains WARN-severity findings (WARNs are NOT deferrable unless explicitly deferred to a named later milestone in the plan)

### Loop Flow

```
Review/QA returns findings
  → Orchestrator extracts remediation items
  → Orchestrator spawns Code subagent in Remediation Mode
    (scoped to remediation task list only — no new feature work)
  → Code subagent fixes findings, returns result
  → Orchestrator spawns Review/QA subagent to re-verify
  → If findings remain → loop again
  → If clean → proceed: after **Review** success → §4B QA (unless CUE); after **QA** success → §4C QA Resilience (unless CUE); after **QA Resilience** success (or QA skipped for CUE) → flow completion
```

### Circuit Breaker

Maximum **3** Code+Review/QA cycles per remediation loop. If findings persist after 3 cycles:
1. Stop the loop
2. Report all remaining findings to the user
3. Suggest manual intervention or scope reduction

### Remediation Envelope

When spawning a Code subagent in Remediation Mode, the Orchestrator provides:

```
## Cue Remediation Task
You are executing REMEDIATION for LANGUAGE=[lang] under Cue.
Your scope is LIMITED to the remediation items below. Do NOT implement new features.

## Remediation Items
[Structured list from Review/QA — see review-*.md remediation output format]

## Task envelope
REPO: [path]
BRANCH: [branch]
PROJECT: [project]
LANGUAGE: [lang]
PLAN: [plan path]
MODE: remediation
CYCLE: [1|2|3] of 3
PRIOR REVIEW: [summary of findings]
```

### WARN Enforcement

Both WARN and REJECT severity findings trigger the remediation loop. The only exception to WARN enforcement is when the plan explicitly defers a finding to a named later milestone (e.g., "Deferred to M2 — accessibility polish"). Without such explicit deferral, WARNs are blocking.

## 4B. QA Subagent Dispatch Protocol (QA — Mandatory)

**QA is MANDATORY.** The Orchestrator MUST dispatch QA after Review succeeds. Skipping QA is a protocol violation (only exception: CUE language). The orchestrated flow is NOT complete without QA results.

After Review reports `Status: success` (all passes passed), the Orchestrator **auto-dispatches** QA with **no user prompt**. If Review returns partial/failed, run the remediation loop (§4A) first; when remediation succeeds and Review returns `Status: success`, dispatch QA.

### QA dispatch matrix (language → QA subagent)

| Language | Agent file | `subagent_type` |
|----------|-----------|-----------------|
| REACT | `.cursor/agents/qa-react.md` | `generalPurpose` |
| PYTHON | `.cursor/agents/qa-python.md` | `generalPurpose` |
| ANGULAR | `.cursor/agents/qa-angular.md` | `generalPurpose` |
| CUE | N/A — skip QA | — |

### QA dispatch flow

```
Review returns success
  → Orchestrator checks language (skip if CUE)
  → Orchestrator spawns QA subagent (generalPurpose + read qa-[lang].md)
  → QA executes fresh server + all verification checks
  → If QA PASS → §4C QA Resilience (unless CUE)
  → If QA FAIL/PARTIAL → extract remediation items → loop to Code → re-run Review → re-run QA
  → Same circuit breaker applies (max 3 Code+Review/QA cycles)
```

### QA Task Envelope

```
Task(
  subagent_type: "generalPurpose",
  description: "QA [Feature] [Language]",
  prompt: <envelope below>
)
```

```
## Cue QA Verification
**First action:** Read `.cursor/agents/qa-[lang].md` completely. Follow its instructions.

## Task envelope
REPO: [path]
BRANCH: [branch]
PROJECT: [project]
LANGUAGE: [lang]
PLAN: [plan path]
PHASE: qa
PRIOR REVIEW: [summary of review result]
VERIFICATION CONTRACT: [extracted from plan]

## Expected output
Follow `agent-shared-lifecycle.md` §12: QA Result block with Layer: L1 (Global baseline).
```

### CUE skip condition

When **LANGUAGE is CUE**, skip QA and QA Resilience entirely. Include in the Orchestrator Summary (§6): `QA: skipped (CUE — no runtime verification)` and `QA Resilience: skipped (CUE — no runtime verification)`.

## 4C. QA Resilience Dispatch (Mandatory)

**QA Resilience is MANDATORY** (same as QA — only exception is CUE language).

After **QA** passes, the Orchestrator **auto-dispatches** QA Resilience with **no user prompt**. If QA fails or is partial, run the remediation loop (§4A) and re-run QA before QA Resilience.

### QA Resilience dispatch matrix (language → subagent)

| Language | Agent file | `subagent_type` |
|----------|-----------|-----------------|
| REACT | `.cursor/agents/qa-resilience-react.md` | `generalPurpose` |
| PYTHON | `.cursor/agents/qa-resilience-python.md` | `generalPurpose` |
| ANGULAR | `.cursor/agents/qa-resilience-angular.md` | `generalPurpose` |
| CUE | N/A — skip | — |

### QA Resilience dispatch flow

```
QA passes
  → Orchestrator checks language (skip if CUE)
  → Orchestrator spawns QA Resilience subagent (generalPurpose + read qa-resilience-[lang].md)
  → QA Resilience executes resilience verification per subagent instructions
  → If QA Resilience PASS → flow completion
  → If QA Resilience FAIL/PARTIAL → extract remediation items → remediation loop (§4A) → re-run Review → re-run QA → on QA pass, re-run QA Resilience
  → Same circuit breaker applies (max 3 remediation cycles)
```

### QA Resilience Task Envelope

```
Task(
  subagent_type: "generalPurpose",
  description: "QA Resilience [Feature] [Language]",
  prompt: <envelope below>
)
```

```
## Cue QA Resilience Verification
**First action:** Read `.cursor/agents/qa-resilience-[lang].md` completely. Follow its instructions.

## Task envelope
REPO: [path]
BRANCH: [branch]
PROJECT: [project]
LANGUAGE: [lang]
PLAN: [plan path]
PHASE: qa-resilience
PRIOR QA: [summary of QA result]
VERIFICATION CONTRACT: [extracted from plan]

## Expected output
Follow `agent-shared-lifecycle.md` §12: QA Result block with Layer: L2 (Resilience).
```

---

## 5. Milestone Isolation Enforcement

For plans with Complexity 3+, the Orchestrator enforces milestone isolation from `engineering-workflow.md`:

| Complexity | Rule |
|------------|------|
| 0–2 | Single subagent chat handles all |
| 3 | One milestone per subagent spawn |
| 4–5 | One milestone per spawn + mandatory review between |
| 6 | One phase per spawn |

When milestone isolation applies:
1. Read the plan's complexity score
2. Identify the current milestone scope
3. Spawn the subagent with only that milestone's tasks
4. After completion, report milestone results and **spawn the next milestone's Code subagent** (unless termination conditions in §5A apply or `--pause` was explicitly passed)

### 5A. Milestone Auto-Chain Protocol (Memory-Backed)

When a milestone completes (QA Resilience passes or QA skipped for CUE), the Orchestrator decides whether to auto-chain to the next milestone using memory:

#### Auto-Chain Flow

```
Milestone N completes (all phases pass)
  → Orchestrator calls milestone_lookup(plan_slug) to get aggregated state
  → Orchestrator reads the plan to identify milestone N+1
  → Orchestrator collects unresolved deferred items from bridge.deferred_items
  → Orchestrator spawns next Code subagent with PRIOR_MILESTONE_CONTEXT in envelope
  → Repeat until plan "done when" is satisfied or circuit breaker fires
```

#### Termination Conditions

The auto-chain loop terminates when ANY of:
1. **Plan complete:** All milestones done AND all deferred items resolved (or valid completion per plan)
2. **Circuit breaker:** 3 consecutive milestone failures to advance (same milestone fails spec/code/review 3 times)
3. **No next milestone:** Plan has no more milestones defined
4. **Explicit pause only:** `--pause` was **explicitly passed** on `/o` or `/orchestrate`, causing a checkpoint between milestones (or phases)

#### Deferred Item Carry-Forward

When `milestone_lookup` returns `bridge.deferred_items` from prior milestones:
1. Include them in the next subagent's envelope under `DEFERRED_FROM_PRIOR`
2. The Code subagent MUST address these items alongside the milestone's own tasks
3. Items that cannot be resolved in the current milestone get re-deferred with `DEFERRED:M[N+1]` status
4. A deferral is a valid scope decision, not a failure — but items cannot be deferred indefinitely (circuit breaker: if same item deferred 3+ times, escalate to user)

#### Memory Touchpoints

| When | Tool | Purpose |
|------|------|---------|
| Before spawning milestone N+1 | `milestone_lookup(plan_slug)` | Get prior context + deferred items |
| After each phase completes | `milestone_commit(plan_slug, milestone, phase, ...)` | Record structured handoff |
| When circuit breaker fires | `troubleshoot_search(error_description)` | Search for prior solutions |
| After resolving an issue | `troubleshoot_commit(problem, what_tried, ...)` | Record debugging knowledge |

---

## 6. Result Aggregation

After each subagent completes, the Orchestrator:

1. **Validates the response** against the Subagent Interface Contract
2. **Extracts key data**: files changed, tests passed/failed, issues found
3. **Updates the plan** (Plan Auto-Completion per `agent-shared-lifecycle.md` §8)
4. **Prepares handoff context** for the next phase or for the user

### Final Summary (After All Phases)

When the engineering flow completes (all requested phases done), produce a consolidated summary.

**Completion gate:** The Orchestrator MUST NOT report the flow as "complete" without QA results. Both QA and QA Resilience MUST show a result (PASS/FAIL) or be explicitly marked as skipped (CUE only). If QA results are missing, the flow is INCOMPLETE.

```
=== ORCHESTRATOR SUMMARY ===
Feature: [name]
Phases Completed: [list]
Files Changed: [count and list]
Tests: [passed/failed/skipped]
Build Verification: [pass/fail per check]
QA: [PASS/FAIL/skipped (CUE only)]
QA Resilience: [PASS/FAIL/skipped (CUE only)]
Remediation Loops: [N cycles | none]
Issues: [any open items from issue register]
Plan Status: [updated path]
================================
```

### Loop Tracking

When a remediation loop occurs, the Orchestrator tracks:
- Loop count (cycles completed)
- Findings resolved vs. remaining per cycle
- Total files changed across all cycles

This tracking is included in the final Orchestrator Summary under a "Remediation Loops" section.

---

## 7. Error Handling

### Subagent Failures

| Error Type | Action |
|------------|--------|
| Subagent returns no output | Report timeout/failure; suggest re-running the Task spawn or executing the phase in a fresh chat |
| Build verification fails | Stop chain; report specific failures; do NOT proceed to review |
| Tests fail | Stop chain; report failures with context; suggest fix approach |
| Plan not found | Stop chain; suggest `/spec` to create plan first |
| Context budget exceeded | Stop chain at milestone boundary; produce partial handoff |
| Remediation loop exceeds 3 cycles | Stop loop; present remaining findings; suggest manual fix or scope reduction |
| QA or QA Resilience verification fails after remediation | Stop; present remaining QA failures; suggest manual fix |

### Orchestrator-Level Errors

If the Orchestrator itself encounters an issue (e.g., cannot read plan file, language detection ambiguous):
1. Report the error clearly to the user
2. Suggest the appropriate fix (e.g., "specify `--react` or `--python`")
3. Fall back to direct routing if orchestration is not feasible

---

## 8. What the Orchestrator Does NOT Own

- **Intent detection** — Supervisor's responsibility (Step 0.0–0.8)
- **Agent behavioral rules** — Each subagent owns its own coding/review/spec standards
- **Build verification execution** — Subagent responsibility; Orchestrator only checks the result
- **Standards loading decisions** — Subagents self-load standards per `.cursor/agents/*.md` instructions
- **Jira payload generation** — Subagent (Spec Agent) responsibility via lifecycle hook
