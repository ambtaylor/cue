# IMPLEMENTATION PLAN: jira-lifecycle-sync

> **REQUIRED AGENTS:** Spec -> Code -> Review (TypeScript/Python)
> **STATUS:** Draft
> **CREATED:** 2026-02-17
> **LAST UPDATED:** 2026-02-17
> **SCOPE:** Cue Core infrastructure — automatic Jira ticket lifecycle tracking tied to Cue agent phases

---

## 1. Context & Goal

### What are we building?

An **automatic Jira lifecycle sync** capability for Cue that keeps Jira tickets in sync with agent phase transitions. When you run `/code shared-config-vault`, the corresponding Jira ticket (ADE-1) should automatically move to "In Progress". When `/review` passes, it should move to "Done".

### Why are we building it?

- **Current gap:** Cue Spec Agents generate `.jira/pending/` payloads with **slugs** (e.g., `python-fastapi-enhancement`) instead of real Jira keys (e.g., `ADE-2`). Nothing processes these payloads automatically.
- **Manual overhead:** After every `/jira` push session, there's no record of which slug maps to which Jira key. Status updates, transitions, and comments require manual intervention.
- **Lifecycle blindness:** Jira has no visibility into which Cue phase a feature is in (Spec, Code, Review, Security, Deploy). Tickets sit in "To Do" even when code is being written.
- **Retroactive mess:** Features like `python-fastapi-enhancement` completed Spec + Code + Review phases before the Jira ticket existed. We need a way to reconcile.

### What does success look like?

1. A **slug-to-key mapping file** (`.jira/registry.json`) that the `/jira` push agent writes after creating tickets
2. **Agent lifecycle hooks** that emit status-update payloads with real Jira keys (not slugs) at phase boundaries
3. A **`/jira sync` command** that reads pending payloads and pushes transitions + comments to Jira
4. **Automatic transition mapping** from Cue phases to Jira workflow statuses

---

## 2. Current State Analysis

### What exists today

| Component | Status | Notes |
|-----------|--------|-------|
| `.jira/pending/` directory | Exists | Spec Agents write `create-story-*.json` and `update-status-*.json` here |
| `.jira/processed/` directory | Exists | Manually created; processed payloads moved here after push |
| Jira payload format (create) | Works | Project, summary, description, labels, tasks — all functional |
| Jira payload format (update) | Broken | Uses slugs instead of real Jira keys |
| Slug-to-key mapping | Missing | No record of which slug maps to which Jira key |
| Agent lifecycle hooks | Missing | Coding/Review/Security agents don't emit Jira payloads |
| `/jira sync` command | Missing | No batch processor for pending payloads |
| Jira Agent (`/jira`) | Exists in routing | But only handles manual "Sync Jira" / "Create Ticket" inference triggers |

### Jira project details

- **Project:** ADE (https://example-org.atlassian.net/jira/software/projects/ADE)
- **Cloud ID:** `e04119d6-98bd-47a1-8dac-d17f7ea39680`
- **Issue types:** Task (parent), Subtask (child), Epic
- **No "Story" type** — payloads use Task as the Story equivalent
- **No "Priority" field** exposed on this project

---

## 3. Design

### 3A. Slug-to-Key Registry (`.jira/registry.json`)

After every `/jira` push session that creates tickets, the Jira Agent writes a registry file:

```json
{
  "project": "ADE",
  "cloudId": "e04119d6-98bd-47a1-8dac-d17f7ea39680",
  "mappings": {
    "shared-config-vault": {
      "key": "ADE-1",
      "id": "152275",
      "created": "2026-02-17T00:00:00Z",
      "subtasks": {
        "ADE-6": "Create ~/.cue/ global vault directory structure and YAML files",
        "ADE-7": "Build Python resolver library (lib/cue_vault/)",
        "ADE-8": "Write unit tests for vault resolver and model catalog",
        "ADE-9": "Update install-cue.ts to bootstrap ~/.cue/ on first install",
        "ADE-10": "Create init-vault.py interactive setup script",
        "ADE-11": "Create vault-standard.md Cue standard document",
        "ADE-12": "Integrate vault into example-backend-v2 (integration plan)"
      }
    },
    "python-fastapi-enhancement": {
      "key": "ADE-2",
      "id": "152276",
      "created": "2026-02-17T00:00:00Z",
      "subtasks": {}
    }
  }
}
```

**Rules:**
- File is append-only (new mappings merge, never overwrite existing)
- Slugs derived from plan filename: `docs/plans/active/shared-config-vault.md` → `shared-config-vault`
- Jira Agent writes this IMMEDIATELY after creating tickets (not deferred)

### 3B. Phase-to-Status Transition Map

| Cue Phase | Trigger | Jira Status | Jira Transition |
|-----------|---------|-------------|-----------------|
| `/spec` creates plan | Spec Agent completes | To Do | (default — no transition needed) |
| `/code` starts | Coding Agent activates | In Progress | "To Do" → "In Progress" |
| `/code` completes | Coding Agent handoff | In Progress | (stays — review is part of "in progress") |
| `/review` passes | Review Agent approves | Done | "In Progress" → "Done" |
| `/review` fails | Review Agent rejects | In Progress | (stays — needs rework) |
| `/sec` completes | Security Agent reports | (no change) | Add comment with security report |
| `/deploy` completes | Deploy Agent confirms | Done | (already done, add deploy comment) |

> **Note:** The actual transition IDs will vary per Jira project workflow. The Jira Agent must call `getTransitionsForJiraIssue` to discover available transitions at runtime.

### 3C. Agent Lifecycle Hooks

Each agent emits a payload at phase boundaries. The hook writes to `.jira/pending/`:

**Coding Agent** (on activation):
```json
{
  "action": "update-status",
  "timestamp": "2026-02-17T22:00:00Z",
  "payload": {
    "issueKey": "ADE-1",
    "transition": "In Progress",
    "comment": "Coding Agent activated. Working on Phase 2: Build Python resolver library."
  }
}
```

**Review Agent** (on approval):
```json
{
  "action": "update-status",
  "timestamp": "2026-02-17T23:00:00Z",
  "payload": {
    "issueKey": "ADE-1",
    "transition": "Done",
    "comment": "Review Agent approved. Idiom scorecard: 10/10. All DoD items passed."
  }
}
```

**Key resolution flow:**
1. Agent knows the slug (from plan filename)
2. Agent reads `.jira/registry.json` to resolve slug → Jira key
3. If no mapping found, agent writes slug (graceful degradation — `/jira sync` can resolve later)

### 3D. `/jira sync` Command

A new command that batch-processes all pending payloads:

```
/jira sync
```

**Behavior:**
1. Read `.jira/registry.json` for slug→key mappings
2. Scan `.jira/pending/` for all `update-status-*.json` files
3. For each payload:
   a. If `issueKey` is a slug, resolve via registry → real key
   b. Call `getTransitionsForJiraIssue` to find the matching transition ID
   c. Call `transitionJiraIssue` with the transition ID
   d. Call `addCommentToJiraIssue` with the comment
   e. Move processed file to `.jira/processed/`
4. Report results: N transitions pushed, M failed, K skipped (no mapping)

### 3E. Subtask Status Tracking (Future Enhancement)

For finer-grained tracking, agents could update individual subtasks:
- Coding Agent working on Phase 2 → transition `ADE-7` (subtask) to "In Progress"
- This requires subtask key tracking in the registry (already included in 3A design)
- **Deferred** — start with parent-level transitions only

---

## 4. Implementation Phases

### Phase 1: Registry File (`.jira/registry.json`)
- **What:** After the push session we just completed, write the initial registry file with all 5 slug→key mappings
- **Who:** Can be done manually now, then automated in the Jira Agent
- **Effort:** Small — write the JSON file, update Jira Agent instructions to auto-write after create

### Phase 2: Agent Lifecycle Hooks
- **What:** Add a "Jira Update" section to each agent file (Coding, Review, Security, Deploy)
- **How:** Each agent checks for `.jira/registry.json`, resolves slug→key, writes update payload
- **Where:** New section in `agent-coding.md`, `agent-coding-python.md`, `agent-coding-go.md`, `agent-review.md`, `agent-review-python.md`, `agent-review-go.md`, `agent-security.md`, `agent-deploy.md`
- **Effort:** Medium — 8 agent files need a new section (identical pattern, language-agnostic)

### Phase 3: `/jira sync` Command
- **What:** Add `/jira sync` to the Supervisor routing table, create sync logic in Jira Agent
- **How:** Update `.cursorrules` routing, update `rule_registry.md`, add sync protocol to Jira Agent
- **Effort:** Medium — routing update + sync algorithm

### Phase 4: Retroactive Reconciliation
- **What:** Process the backlog of `update-status-*.json` files with resolved keys
- **How:** Run `/jira sync` after Phase 3 is complete
- **Effort:** Small — one-time batch run

### Phase 5: Subtask-Level Tracking (Future)
- **What:** Coding Agent transitions individual subtasks as it works through plan phases
- **Effort:** Medium — requires phase↔subtask mapping in registry

---

## 5. Files to Create/Modify

| File | Action | Phase |
|------|--------|-------|
| `.jira/registry.json` | **CREATE** — slug→key mapping file | 1 |
| `docs/_ai_system/agents/agent-jira.md` | **CREATE** — Jira Agent with sync protocol | 3 |
| `agent-coding.md` | **MODIFY** — add Jira lifecycle hook section | 2 |
| `agent-coding-python.md` | **MODIFY** — add Jira lifecycle hook section | 2 |
| `agent-coding-go.md` | **MODIFY** — add Jira lifecycle hook section | 2 |
| `agent-review.md` | **MODIFY** — add Jira lifecycle hook section | 2 |
| `agent-review-python.md` | **MODIFY** — add Jira lifecycle hook section | 2 |
| `agent-review-go.md` | **MODIFY** — add Jira lifecycle hook section | 2 |
| `agent-security.md` | **MODIFY** — add Jira lifecycle hook section | 2 |
| `agent-deploy.md` | **MODIFY** — add Jira lifecycle hook section | 2 |
| `.cursorrules` | **MODIFY** — add `/jira sync` routing | 3 |
| `rule_registry.md` | **MODIFY** — update Jira Agent capabilities | 3 |

---

## 6. Definition of Done

- [ ] `.jira/registry.json` exists with all current slug→key mappings
- [ ] Jira Agent auto-writes registry after ticket creation
- [ ] At least Coding and Review agents emit status-update payloads with real keys
- [ ] `/jira sync` processes pending payloads and pushes transitions
- [ ] Processed payloads move to `.jira/processed/`
- [ ] Graceful degradation: agents work normally even if registry is missing (just use slugs)
- [ ] No hardcoded Jira credentials in any agent file (uses Atlassian MCP)

---

## 7. Open Questions

1. **Workflow customization:** The ADE project's Jira workflow may not have standard transition names. Need to discover actual transition IDs at runtime via `getTransitionsForJiraIssue`.
2. **Multi-project support:** Should the registry support multiple Jira projects (e.g., if example-backend has its own project)? Design allows it via the `project` field.
3. **Conflict resolution:** What if two agents try to transition the same ticket simultaneously? Current design: last-write-wins with comment trail.
4. **Notification:** Should `/jira sync` notify the user of what it pushed? Current design: yes, summary report.

## Jira Tracking
- **Story:** Pending (payload at `.jira/pending/create-story-jira-lifecycle-sync-1741132800.json`)
- **Generated by:** `/jira sync` retroactive scan
