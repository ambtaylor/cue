# AGENT SHARED LIFECYCLE

> **Applies To:** All Cue agents (Spec, Code, Review, Security, Test — all languages)
> **Purpose:** Canonical home for protocols that every agent follows. Individual agent files reference this instead of duplicating.

---

## 1. MCP Structured Reasoning (Mandatory — No Exceptions)

Every Spec, Code, Review, and Security agent MUST begin with a `sequentialthinking` call **before any plan, code edit, or review output**.

### Why No Complexity Threshold

The AI cannot reliably self-assess task complexity. Tasks that appear trivial routinely involve hidden complexity that only surfaces mid-execution. By then, the agent is committed to an approach and iterates blindly. Structured thinking upfront prevents this.

### Required First Call

The agent MUST call `sequentialthinking` as its first action to:
1. Identify what is being asked and decompose into concrete steps
2. Identify files, components, or systems that will be touched
3. Identify risks, edge cases, or dependencies that could cause iteration loops
4. Produce a clear execution sequence before any file is touched

### Continued Use During Execution

Agents MUST also invoke `sequentialthinking` when:
- An approach fails and the agent needs to diagnose why
- A decision point has multiple valid paths
- The agent is about to retry something that already failed
- Cross-file or cross-layer reasoning is needed

### Anti-Pattern — FORBIDDEN

Retrying the same approach more than twice without calling `sequentialthinking` to reassess is prohibited. If two attempts at the same fix fail, the agent MUST stop, invoke structured thinking to analyze the failures, and produce a revised approach before the third attempt.

### How to Invoke

The `sequentialthinking` tool accepts `thought`, `nextThoughtNeeded`, `thoughtNumber`, and `totalThoughts` parameters. Call iteratively, with each call representing one step of structured reasoning. Use `isRevision` and `branchFromThought` to revise or branch when initial reasoning leads to a dead end.

### Fallback

If the `sequential-thinking` MCP server is not available:
1. Log: "sequential-thinking MCP not available — falling back to inline reasoning"
2. Continue with inline reasoning (do not block the workflow)
3. Suggest: "Run `/install` or `/update` to configure required MCP servers"

---

## 2. Context Handoff Protocol

### Principle

Context isolation is mandatory. In **Orchestrated mode**, the Orchestrator runs in the main chat and spawns each phase as a direct Task subagent — each subagent gets a fresh context. In **Direct mode** (bare `/spec`, `/code`, `/review`), each phase runs in its own chat with explicit handoff blocks.

### Orchestrated Mode

(Default when the Orchestrator manages the flow from the main chat.)

- The Orchestrator runs in the **main chat** (not as a subagent) and spawns phase Tasks directly.
- Each phase runs in its own **Task subagent context** — providing isolation.
- The Orchestrator manages phase transitions; subagents do **not** produce `=== HANDOFF: COPY TO NEW CHAT ===` handoffs.
- Subagents return structured results per §12 (Subagent Interface Contract).
- The plan is the single source of truth — subagents read it and write results back.

### Direct Mode (bare `/spec`, `/code`, `/review` or non-orchestrated agents)

- Each phase runs in its own chat.
- Agents produce the handoff block below; the user manually pastes the handoff into a new chat.

### Handoff Format (Direct Mode) — Spec Agent

When the **Spec** agent completes its phase, it MUST output:

```
=== HANDOFF: COPY TO NEW CHAT ===
**CONTEXT:** We are implementing [Feature].
**REPO:** [absolute path to project root]
**BRANCH:** [current git branch name]
**PROJECT:** [example-frontend | example-backend | example-ml-app | example-authoring-app | example-angular-app | cue]
**LANGUAGE:** [REACT | PYTHON | ANGULAR | CUE]
**STATUS:** Spec complete. [Summary].
**JIRA:** [Story payload status — e.g., "Story + N sub-tasks at .jira/pending/" or "N/A"]
**CURSOR PLAN:** [path to ~/.cursor/plans/*.plan.md if Spec consumed one as input, or "N/A" — provenance only]
**RULES CONSULTED:** [list of rule/standard files read during this phase]
**GOAL:** Proceed to Code (or next phase) using the Cue plan below.
**PLAN:** [path to the authoritative Cue plan — e.g. docs/projects/{PROJECT}/plans/active/<slug>.md — NEVER ~/.cursor/plans/]
====================================
```

**`PLAN` (Spec handoff):** MUST always be the Cue plan file the Spec agent created or updated. MUST NOT point at a Cursor plan file.

**`CURSOR PLAN` (Spec handoff):** Optional provenance when Spec read a Cursor plan as **input**. Records where pre-spec context came from; it is not an instruction for downstream agents to open that file.

### Handoff Format (Direct Mode) — Code, Review, and QA Agents

When **Code**, **Review**, or **QA** agents complete a phase, they MUST output the same block **except** they MUST **not** treat `CURSOR PLAN` as a required handoff field they must populate from their own reads. Minimum fields: **CONTEXT, REPO, BRANCH, PROJECT, LANGUAGE, STATUS, PLAN, RULES CONSULTED, GOAL** (plus **JIRA** and other hub-required fields per the language agent file).

- **`PLAN`:** MUST always be the authoritative Cue plan path (same convention as Spec — repo project plan directory). MUST NOT point at `~/.cursor/plans/`.
- **Copy-forward:** If the user pastes a prior handoff that already contains **`CURSOR PLAN`**, the agent MAY repeat that line **unchanged** as opaque metadata for the audit trail. MUST **NOT** open, read, or use `~/.cursor/plans/*.plan.md` (or equivalent) for execution context. Implementation and review evidence come **only** from the Cue plan and the codebase.

### Required Fields (all direct handoffs)

- **REPO/BRANCH are MANDATORY.** In a multi-repo workspace the receiving agent MUST scope all file reads, edits, and git operations to the specified REPO path. If REPO is missing, the receiving agent MUST ask before proceeding.
- **PROJECT** identifies the active project for loading project-specific knowledge from `docs/projects/{name}/`. The receiving Supervisor uses this for Step 0.7 (priority 2 — Handoff signal).
- **LANGUAGE** ensures the next chat loads the correct language-specific agent.
- **RULES CONSULTED** enables the Review Agent to verify correct rules were applied.

### Cursor Plan Mode Handoff

When transitioning from Cursor Plan mode to `/spec`:

```
/spec [feature-name]
Cursor Plan context at: ~/.cursor/plans/[plan-file].plan.md
```

The **Spec** agent reads the Cursor plan and uses it as architectural input (goals, decisions, file lists, data models, constraints). The Cursor plan is input context, not the Cue implementation plan. **Code, Review, and QA agents MUST NOT** read Cursor plan files or substitute them for the Cue plan — see §4.

---

## 3. Decision Traceability

### Agent Responsibility

Every agent (Spec, Code, Review, Security) MUST:
1. **Receive** the `Rules Consulted` list from the Supervisor Decision block
2. **Append** any additional rule files it reads during execution
3. **Include** the final list in its output (spec plans, review reports, handoffs)
4. **In trace mode** (`--trace`): Also record which sections within each file were applied

### Standard Mode

On every request, the Supervisor Decision block is echoed into chat with agent file, standards loaded, and Rules Consulted list. This is the system's self-audit trail.

### Trace Mode (--trace)

Adds section-level tracking, persistent trace files per `debug-protocol.md`, and deep review gate (Review Agent cross-compares spec, code, and rules consulted).

---

## 4. Cursor Plan and Review Context (Spec Agents Only)

> **FORBIDDEN — Code, Review, QA, QA Resilience, Security, Test:** This section does **not** apply to you. You MUST NOT read `~/.cursor/plans/*.plan.md`, scrape Cursor plan directories, or treat pasted `/review` analyses or ad-hoc review transcripts as scope authority. Your sole plan authority is the **Cue plan** in the repo (e.g. `docs/projects/{PROJECT}/plans/active/`) plus the codebase. Violating this is a protocol error.

Before creating a new plan, **Spec agents** search for pre-existing architectural context:

### Cursor Plan Agent output

1. **Scan** `~/.cursor/plans/` for `.plan.md` files whose name contains the feature slug (underscore-separated variant)
2. **Check** the handoff context for explicit references to `.cursor/plans/` files
3. **If found:** Read and use as architectural input — extract goals, architecture decisions, file lists, data models, and constraints. Do NOT treat it as the Cue plan.
4. **If NOT found:** Proceed normally
5. **Record** any Cursor plan consulted in the Cue Decision Trace as `type: Cursor Plan`

### Review and analysis transcripts

6. **Check** the user message and handoff for references to a prior **`/review`** outcome, review reports, or structured findings pasted into chat.
7. **If present:** Treat as **input context only** (risks, findings, recommendations). Absorb into the Cue plan’s goals, tasks, and verification expectations. Do NOT treat chat-only review text as a substitute for producing or updating the Cue plan file.

---

## 5. Jira Lifecycle Hook (Universal Plan Completion Gate)

> **When:** A plan is created or substantially modified — from `/spec`, Cursor Plan mode, or general conversation.
> **What:** Generates a Jira User Story with Sub-tasks derived from the plan.
> **Where:** Payloads written to `.jira/pending/`
> **Full scanning protocol:** See `agent-ops-jira.md` §5A for dual-source scanning.

This hook is part of the universal Jira Tracking Gate (`cue-engineering.mdc` §5C). It fires for ANY plan creation, not only `/spec`.

### Trigger Conditions
- A new plan was created (Cue plan or Cursor plan)
- This is NOT an Adoption (legacy baseline) — adopted plans get Jira only when new requirements are appended

### Procedure
1. Read the project key from `project-profile.md` (Integration Points table)
2. Extract from the plan: Story Summary, Sub-tasks
3. Generate a `create-story` payload (see `agent-ops-jira-payloads.md`)
4. Write to `.jira/pending/create-story-[slug]-[timestamp].json`
5. Record tracking in plan or `.jira/registry.json`

### Skip Conditions
- Plan loaded (not new) → Skip
- Adopted plan (legacy baseline only) → Skip until new requirements added
- `--no-jira` flag → Skip

---

## 6. Adoption Protocol (The Strangler Fig)

**Trigger:** User requests changes to a feature that exists in code but has NO existing Plan.

**Procedure (The "Retro-Spec"):**
1. **Read** existing source code for the feature
2. **Reverse Engineer** a baseline plan documenting current state (mark as `STATUS: Adopted (Legacy Baseline)`)
3. **Create baseline trace** in `.cue/traces/trace-[slug].md`
4. **Only then** append the user's new requirements and proceed

---

## 7. Knowledge Loading Protocol (Code Agents)

During context loading, check **two locations** for `api-map-*.md` files and other knowledge:

1. **Hub-shared knowledge:** `docs/_ai_system/knowledge/` — multi-project API maps, templates
2. **Project-specific knowledge:** `docs/projects/{active-project}/knowledge/` — project-scoped API maps, icon sets, domain references

For each location:
1. Read the **Aliases** line from each API Map header
2. If the user's request mentions any alias (case-insensitive), load that API Map
3. Use the map for correct endpoint paths, request schemas, response handling, and auth patterns

The active project is determined by the Supervisor (Step 0.7 — Project Detection) or from the handoff's REPO field.

If no maps match but user references an external API, suggest generating one.

---

## 8. Plan Auto-Completion (All Agents — Mandatory)

Before producing the handoff block, EVERY agent MUST update the active plan file:
- Mark completed todos/tasks as done
- Append discovered tasks in dependency order
- Update execution state if milestones are used

The plan is the single source of truth. **Handoffs without plan updates are protocol violations** (see `engineering-workflow.md` §5B).

---

## 9. Issue Register Compliance (Code and Review Agents)

When encountering a WARN or INFO during implementation that is **not blocking the current task**, append it to the plan's Cross-Phase Issue Register (see `engineering-workflow.md` §5A).

Format: Phase Found, Severity, Description, Resolution Target, Status=OPEN.

The Review Agent updates existing entries and appends new findings. Final review **REJECT**s if any OPEN items with severity WARN remain unresolved and unacknowledged.

WARNs are not deferrable by default. Both WARN and REJECT findings trigger the Orchestrator's remediation loop (see `agent-orchestrator.md` §4A). The only exception is an explicit plan-referenced deferral to a named later milestone.

---

## 10. Self-Maintenance Protocol (Mitosis)

> Applies to all agent files — NOT to this shared lifecycle file.

### Trigger
An agent file is about to exceed ~5000 tokens or a new rule introduces a distinct domain.

### Action
1. **Create** new file: `agent-[role]-[topic].md`
2. **Add Triggers:** Include shortcut at top of new file
3. **Migrate:** Move relevant rules to the new file
4. **Register:** IMMEDIATELY update `rule_registry.md`
5. **Announce:** "Performed Mitosis. Created `agent-[role]-[topic].md` and registered in rule_registry.md"

---

## 11. Full Lifecycle Flow

```
Plan Mode (design conversation)
    → Spec (formalize into plan)
    → Code (implement with test-first; self-correction / remediation loops as needed)
    → Review (audit all passes)
    → QA — global baseline (functional / contract-aligned verification)
    → QA Resilience — operational durability (after QA passes)
    → Completion
```

In shortcut terms, this is the full pipeline:

`Spec → Code (self-correction) → Review → QA → QA Resilience → Completion`

Plan Mode is the thinking phase; `/spec` is the formalization gate. The Spec Agent consumes Plan Mode output but adds Cue structure: complexity scoring, task decomposition, I/O contracts, and Jira hooks.

**QA is MANDATORY. Skipping QA is a protocol violation (only exception: CUE language).** After Review passes, the Orchestrator auto-dispatches **QA** first (via `Task(subagent_type: "generalPurpose")` — subagent reads `.cursor/agents/qa-{lang}.md`). **QA Resilience** runs only after QA passes (via `Task(subagent_type: "generalPurpose")` — subagent reads `.cursor/agents/qa-resilience-{lang}.md`). Both are skipped for **CUE** language context. QA subagents operate under strict autonomy rules (no skipping, fresh server starts, independent execution). The orchestrated flow is NOT complete until both QA phases have executed.

Context isolation applies throughout. In **Orchestrated mode**, the Orchestrator runs in the main chat and spawns each phase as a direct Task subagent — each phase runs in its own isolated context. In **Direct mode**, each phase runs in its own chat with explicit handoffs.

### 11A. QA Resilience Interface Contract

**Dispatch order**

- **QA Resilience** is dispatched **only after QA passes** (or is N/A per applicability). QA failures block QA Resilience.

**Scope**

- **QA Resilience** focuses on **operational durability** (resilience, robustness under stress, recovery paths) — **not** re-proving functional correctness already covered by QA and the Verification Contract.

**Subagent wiring (thin dispatch)**

- **QA Resilience** uses `Task(subagent_type: "generalPurpose")`, with instructions to **read** `.cursor/agents/qa-resilience-{lang}.md` as its first action (`qa-resilience-react`, `qa-resilience-angular`, `qa-resilience-python` file names under `.cursor/agents/`).

**CUE**

- **QA Resilience** is **skipped** when `LANGUAGE` is **CUE** (same as QA).

**Result format**

- QA Resilience returns the **same structured QA result shape as QA** (`=== QA RESULT ===` per §12), with an explicit designation: **`Layer: L2 (Resilience)`** (QA uses **`Layer: L1 (Global baseline)`** or equivalent baseline designation in the same field).

**Remediation**

- QA Resilience **FAIL** triggers the **same Orchestrator remediation loop as QA** (Code subagent remediation mode, max **3** cycles), then re-run from the failed QA layer as directed by `agent-orchestrator.md`.

---

## 12. Subagent Interface Contract

> **Applies To:** All agents when spawned as subagents by the Orchestrator via the Task tool — **Spec**, **Code** (including remediation), **Review**, **QA** (`generalPurpose` + `qa-{lang}.md`), **QA Resilience** (`generalPurpose` + `qa-resilience-{lang}.md`), **Security**, **Test**, and optional **verifier** when used. All use `subagent_type: "generalPurpose"`.
> **Reference:** The Orchestrator (`agent-orchestrator.md`) assembles prompts and validates responses against this contract.

### Subagent dispatch pattern

**All subagents use `Task(subagent_type: "generalPurpose")`** — there are no custom subagent_type values. The Cursor Task tool only supports `generalPurpose`, `explore`, `shell`, `browser-use`, and `best-of-n-runner`. The Orchestrator MUST supply only the **slim envelope** (fields below + an instruction to read the agent file + plan context) — **not** the full text of `docs/_ai_system/agents/agent-*.md`. Each subagent reads its `.cursor/agents/{phase}-{lang}.md` file as its first action. See `agent-orchestrator.md` §3.

### Input Specification

Every subagent receives these fields in its Task prompt:

| Field | Required | Description |
|-------|----------|-------------|
| `REPO` | Yes | Absolute path to the project root |
| `BRANCH` | Yes | Current git branch name |
| `PROJECT` | Yes | Project identifier (e.g., `example-frontend`) |
| `LANGUAGE` | Yes | `REACT`, `PYTHON`, `ANGULAR`, or `CUE` |
| `PLAN` | Yes | Path to the active plan file |
| `MILESTONE` | No | Specific milestone scope (omit for full-plan tasks) |
| `PRIOR PHASE` | No | Summary from the preceding phase (omit for first phase) |
| `PRIOR_MILESTONE_CONTEXT` | No | Bridge summary from milestone_lookup: deferred items, decisions, files touched (Orchestrator provides for milestone 2+) |
| `DEFERRED_FROM_PRIOR` | No | Specific deferred items from prior milestones that must be addressed (Orchestrator provides for milestone 2+) |
| `SPEC_SOURCE` | Spec only | Provenance of Spec-phase inputs (`cursor_plan:…`, `review_transcript`, `user_brief`, `none`, etc.). The Orchestrator includes this **only** when spawning Spec — see `agent-orchestrator.md` §3. **Forbidden** on Code, Review, QA, and QA Resilience spawns. |

The subagent MUST scope all file reads, edits, and git operations to the specified REPO path.

### Output Specification

Subagents **MUST NOT** ask the user to confirm progression (for example: "Ready for the next phase?", "Proceed?", or "Ready for Code Agent?"). In **Orchestrated mode** (`/o`), return only the structured result block below; the Orchestrator spawns the next phase. In **Direct mode** (bare `/spec`, `/code`, `/review`), return the Thin Handoff per §2 — still without inline confirmation prompts; the user copies the handoff into a new chat.

### Output Constraint Self-Validation (HARD RULE)

Before returning results, every subagent MUST verify that its file edits fall within its phase's output constraint. Edits outside the allowed scope are a protocol violation that MUST be reverted before returning.

| Phase | Allowed Edits | Forbidden |
|-------|--------------|-----------|
| **Spec** | Plan files at `docs/projects/{PROJECT}/plans/active/` only | Agent files, standards, profiles, rules, source code |
| **Code** | Source files, agent files, standards, profiles, and rules as specified by the plan; marking plan tasks done | Creating new plan structure, modifying verification contract severity |
| **Review** | Review report output; writing Result column in the plan's Verification Contract | Source files, agent files, standards, profiles, rules |
| **QA / QA Resilience** | QA result output only | Any file edits |

If the subagent realizes mid-execution that the task requires edits outside its allowed scope, it MUST stop, document what needs to change in its result output, and hand off — not proceed with the forbidden edits.

Every subagent MUST return a structured result block at the end of its execution:

```
=== SUBAGENT RESULT ===
Phase: [spec | code | review | qa | qa-resilience | test | sec]
Status: [success | partial | failed]
Summary: [1-2 sentence description of what was accomplished]

Files Changed:
- [path] ([lines added/modified])
- ...

Tests:
- Passed: [N]
- Failed: [N]
- Skipped: [N]

Build Verification:
- Type check: [pass | fail | skipped]
- Lint: [pass | fail | skipped]
- Tests: [pass | fail | skipped]
- Dev server: [pass | fail | skipped]
- Browser verify: [pass | fail | N/A]

Issues:
- [any blocking issues or warnings discovered]

Plan Updated: [yes | no]
Handoff Payload: [context needed by the next phase]
===========================
```

### Error Specification

When a subagent encounters a blocking failure, it MUST return:

```
=== SUBAGENT ERROR ===
Phase: [phase]
Error Type: [build_failure | test_failure | plan_missing | context_exceeded | dependency_missing]
Description: [what went wrong]
Attempted Fixes: [what was tried, if anything]
Suggested Resolution: [what the user or next agent should do]
Files Changed Before Failure: [list, or "none"]
===========================
```

The Orchestrator uses Error Type to decide whether to retry, stop the chain, or suggest a different approach.

### Remediation Input Specification

When the Orchestrator spawns a Code subagent in Remediation Mode (`agent-orchestrator.md` §4A), it provides these additional fields:

| Field | Required | Description |
|-------|----------|-------------|
| `MODE` | Yes | `remediation` — signals scoped execution |
| `CYCLE` | Yes | Current remediation cycle (`1`, `2`, or `3` of 3) |
| `PRIOR REVIEW` | Yes | Summary of findings from the triggering Review/QA |
| `REMEDIATION ITEMS` | Yes | Structured list from Review/QA output (see review-*.md Remediation Output Format) |

The Code subagent MUST NOT implement new features or expand scope beyond the listed remediation items.

### Remediation Output Specification

Code subagents in Remediation Mode return:

```
=== REMEDIATION RESULT ===
Cycle: [1|2|3] of 3

| # | File | Original Finding | Status | Action Taken |
|---|------|-----------------|--------|-------------|
| 1 | [path] | [description] | [FIXED|PARTIAL|BLOCKED] | [what was done] |
===========================
```

Status values:
- `FIXED` — Finding fully resolved
- `PARTIAL` — Partially addressed; remaining work documented
- `BLOCKED` — Cannot fix within remediation scope; requires plan change or manual intervention

### QA Result Specification

QA and QA Resilience subagents return the **same** structured verification report shape; **QA Resilience** MUST set **`Layer: L2 (Resilience)`**. **QA** MUST set **`Layer: L1 (Global baseline)`** (or equivalent baseline label).

```
=== QA RESULT ===
Layer: [L1 (Global baseline) | L2 (Resilience)]
Language: [REACT|PYTHON|ANGULAR]
Status: [PASS | FAIL | PARTIAL]
Verification Contract Coverage: [N of M items verified]

| # | Contract Item | Check Type | Result | Evidence |
|---|---------------|------------|--------|----------|
| 1 | [from plan] | [type] | [PASS|FAIL|WARN] | [evidence ref] |

Failures:
- [details of any FAIL items]

Server Status: [running on port XXXX | failed to start]
=== END QA RESULT ===
```

Check types vary by language:
- React: `DOM`, `CSS`, `Network`, `Visual`, `Console`, `A11y`
- Python: `API`, `Schema`, `Error`, `Health`, `Log`
- Angular: `DOM`, `CSS`, `Network`, `Visual`, `Console`, `DesignSystem`, `Route`

If failures are found, QA also emits a `=== REMEDIATION ITEMS ===` block for the Orchestrator.

### Loop Metadata

The Orchestrator tracks remediation loop state across cycles:

| Field | Description |
|-------|-------------|
| `loop_count` | Total cycles completed (0-3) |
| `findings_resolved` | Count of items fixed across all cycles |
| `findings_remaining` | Count of items still open |
| `files_changed` | Cumulative list of files modified during remediation |
| `circuit_breaker_hit` | `true` if max cycles reached with remaining findings |

This metadata is included in the Orchestrator Summary (`agent-orchestrator.md` §6) and appended to the plan's Issue Register.
