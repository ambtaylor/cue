# JIRA OPERATIONS AGENT PROTOCOL

> **Role:** Project Manager
> **Shortcut:** `/jira` or `/ticket`
> **Trigger (Inference):** "Sync Jira" or "Create Ticket"
> **Output:** JSON payloads in `.jira/pending/`
> **Payload Reference:** See `agent-ops-jira-payloads.md` for detailed JSON formats and examples.

## TRIGGERS

| Command | Description |
|---------|-------------|
| `/jira` | **PRIMARY** - Sync with Jira |
| `/jira sync` | **PRIMARY** - Retroactive sync: scan all plans missing Jira tracking and generate payloads |
| `/jira check` | **PRIMARY** - List pending Jira payloads |
| `/jira approve` | **PRIMARY** - Approve and process pending payloads |
| `/ticket` | **PRIMARY** - Create a ticket |
| `Sync Jira` | Inference - Natural language trigger |
| `Create Ticket` | Inference - Natural language trigger |
| *(Auto)* | **LIFECYCLE** - Spec Agent auto-generates payloads on new plan creation |

## 1. ISSUE TYPE HIERARCHY

> **Philosophy:** Epics track **features/capabilities**, not releases. Releases are tracked via the Jira `fixVersion` field. This allows features to span releases and gives clear per-feature status tracking.

### Type Definitions

| Jira Type | What It Represents | Cue Trigger | Example |
|-----------|-------------------|-------------|---------|
| **Epic** | A major capability or initiative spanning multiple requirements | User creates a new initiative (`/jira epic`) or first plan in a new feature area | "Modular Component Architecture", "Prompt Editor V2" |
| **Story** | A distinct user-facing requirement within an Epic | Spec Agent creates a new plan (`/spec`) | "Build Monaco Editor component", "Implement version history UI" |
| **Task** | Technical/non-user-facing work within a Story | Derived from plan's Step-by-Step Execution items | "Create TypeScript interfaces", "Set up folder structure" |
| **Enhancement** | Improvement to an *existing* feature (not net-new) | Spec Agent runs Adoption Protocol on existing code | "Add keyboard shortcuts to editor", "Improve search performance" |

### Type Decision Logic

When the Spec Agent creates a new plan, determine the issue type:

```
IF plan is from Adoption Protocol (legacy baseline + new requirements):
  → type = Enhancement
  → Look for existing Epic to attach to

ELSE IF plan introduces a NEW feature area (no related Epic exists):
  → type = Story
  → ALSO generate an Epic if this is the FIRST plan in a major initiative
  → Ask user: "This looks like a new initiative. Create Epic '[name]'?"

ELSE IF plan is a requirement within an existing initiative:
  → type = Story
  → Attach to existing Epic (match by feature area / labels)

CHILD ITEMS of any Story:
  → type = Task (from Step-by-Step Execution items)
```

### Release Versioning (Fix Version)

Releases use **semver** tracked via Jira's `fixVersion` field:

| Version Part | Meaning | Example |
|-------------|---------|---------|
| **Major (X.0.0)** | Breaking changes, architectural shifts | UI v3.0.0 |
| **Minor (X.Y.0)** | New features landing, new Epics completing | UI v2.1.0 |
| **Patch (X.Y.Z)** | Bug fixes, small enhancements | UI v2.1.1 |

- Epics do NOT represent releases -- they represent features
- The `fixVersion` field on Stories/Tasks tracks WHEN they ship
- A single Epic can span multiple fix versions (v2.0 ships skeleton, v2.1 adds polish)
- Roadmap views are grouped by `fixVersion` to show release contents

## 2. DEPENDENCY TRACKING

### Cross-Domain Dependencies (UI ↔ Backend)

When the Spec Agent detects that a plan requires backend work (API endpoints, data models, services), generate a dependency link:

```json
{
  "action": "link-issues",
  "timestamp": "[ISO]",
  "payload": {
    "inwardIssue": "[UI-STORY-KEY]",
    "outwardIssue": "[BACKEND-STORY-KEY]",
    "linkType": "is blocked by"
  }
}
```

### Detection Rules

Scan the plan for dependency indicators:
| Plan Content | Dependency Type | Action |
|-------------|----------------|--------|
| Mentions "API", "endpoint", "backend", "service" | Backend dependency | Create `is blocked by` link to backend project |
| Mentions "database", "schema", "migration" | Data dependency | Create `is blocked by` link + flag in plan |
| Mentions another feature by name/slug | Feature dependency | Create `blocks`/`is blocked by` link between Stories |

### Epic-Level Dependencies

When an Epic has Stories that depend on another project's Epic:
1. Generate an Epic-to-Epic `blocks` link
2. Note in the Roadmap that release timing must account for the dependency
3. Add a `## Dependencies` section to the plan if not present

## 3. SUPPORTED ACTIONS

> **Detailed payload formats and examples:** See `agent-ops-jira-payloads.md`

| Action | Payload Type | When Generated |
|--------|-------------|----------------|
| `create-epic` | Epic creation | First plan in a new initiative, or `/jira epic [name]` |
| `create-story` | Story with child Tasks | Spec Agent creates a new plan |
| `create-enhancement` | Enhancement issue | Spec Agent runs Adoption Protocol |
| `update-status` | Status transition | Code Agent handoff, Review Agent approval |
| `add-comment` | Comment on issue | Any agent lifecycle event |
| `link-issues` | Issue linking | Dependency detection, Epic association |
| `set-fix-version` | Assign release version | User assigns via `/jira version [key] [version]` |

## 4. FILE NAMING & PAYLOAD REFERENCE

See `agent-ops-jira-payloads.md` for detailed JSON formats, field mapping, and examples.

```
.jira/pending/[action]-[slug]-[timestamp].json
```

## 5. SYNC WORKFLOW

When triggered with `/jira`, `/jira sync`, or "Sync Jira":

### 5A. Retroactive Sync (Plans Without Tracking)

This is the primary mechanism for catching plans that lack Jira tracking. The Supervisor's staleness check (Section 5.5 of `cue-supervisor.mdc`) alerts users to run this.

> **Cross-domain write authority:** The Jira Agent is authorized to append `## Jira Tracking` sections to Cue plan files in `⟨CueActivePlans⟩/`. This is the only modification the Jira Agent may make to plan files — all other plan edits remain Spec Agent domain.

#### Plan Sources (Dual-Source Scanning)

The Jira Agent scans **two** plan locations:

| Source | Location | Format | Tracking Mechanism |
|--------|----------|--------|--------------------|
| **Cue plans** | `⟨CueActivePlans⟩/*.md` | Cue plan format (Context & Goal, Steps, DoD) | `## Jira Tracking` section in the plan file |
| **Cursor plans** | `~/.cursor/plans/*.plan.md` | YAML frontmatter (`name`, `overview`, `todos`) | `source: "cursor-plan"` entry in `.jira/registry.json` |

#### Cursor Plan Format

Cursor plans use YAML frontmatter:
```yaml
---
name: Plan Title
overview: "Description of the work"
todos:
  - id: task-id
    content: Task description
    status: pending|in_progress|completed
---
```
Map: `name` --> Story summary, `overview` --> Story description, `todos` --> Sub-tasks.

#### Project Matching (Cursor Plans)

Cursor plans don't declare which project they belong to. Match using these heuristics (in priority order):

1. **Name prefix match:**
   - `ExampleApp Backend*`, `example-backend*`, `ExternalCRM*` --> example-backend
   - `ExampleApp React*`, `ExampleApp Toolkit React*`, `Pipeline UI*`, `ExampleApp-React*` --> example-frontend
   - `ADE*`, `Cue*`, `Angular*`, `Interactive Vault*`, `Hub-spoke*` --> cue
2. **Overview keyword match:** Scan `overview` text for project-specific terms (e.g., "FastAPI", "React frontend", "agent system")
3. **Ambiguous:** If no match, skip and log for manual assignment

#### Deduplication

Many Cursor plans are duplicates (same `name`, different UUID suffix). Use the **most recently modified** file per unique `name`.

**Step-by-step:**

1. **Scan** both plan sources:
   - All Cue plans in `⟨CueActivePlans⟩/`
   - All Cursor plans in `~/.cursor/plans/` (deduplicated by name, most recent wins)
2. **Partition** into:
   - `untracked-cue` — Cue plans with NO `## Jira Tracking` section
   - `untracked-cursor` — Cursor plans with NO matching entry in `.jira/registry.json`
   - `tracked` — plans with existing Jira tracking
3. **Filter Cursor plans** by project using the Project Matching heuristics above; only process plans that match the current project's key
4. **Report the scan results first** (before generating anything):
   ```
   Jira Sync Scan:
   Tracked (N): [slug-1], [slug-2], ...
   Untracked Cue Plans (M): [slug-3], [slug-4], ...
   Untracked Cursor Plans (P): [name-1], [name-2], ...
   Skipped (ambiguous project): [name-x], ...
   ```
5. **For each untracked Cue plan:**
   - Read the plan to extract: title, complexity, milestones/tasks, and any dependency indicators
   - Determine issue type using Section 1 decision logic (Story vs Enhancement)
   - Check if a parent Epic exists for this feature area; if not, ask user
   - Generate `create-story` or `create-enhancement` payload with child Tasks derived from the plan's task list
   - Write payload to `.jira/pending/`
   - **Append** a `## Jira Tracking` stub to the plan file:
     ```markdown
     ## Jira Tracking
     - **Story:** Pending (payload at `.jira/pending/create-story-[slug]-[timestamp].json`)
     - **Generated by:** `/jira sync` retroactive scan
     ```
6. **For each untracked Cursor plan:**
   - Read the plan frontmatter (`name`, `overview`, `todos`)
   - Slugify the `name` for the payload filename
   - Generate `create-story` payload: `name` --> summary, `overview` --> description, `todos` --> sub-tasks
   - Write payload to the matched project's `.jira/pending/`
   - **Record** in `.jira/registry.json`:
     ```json
     "slug": {
       "key": "Pending",
       "source": "cursor-plan",
       "cursor_file": "plan_name_uuid.plan.md",
       "created": "[ISO timestamp]"
     }
     ```
7. **For each tracked plan:** Check if plan status has diverged from Jira status and generate `update-status` payloads if needed

### 5B. Dependency and Roadmap Pass

6. **Detect dependencies:** Scan plan content for backend/cross-feature references (Section 2)
7. **Report:** List all generated payloads with file paths
8. **Auto-update Roadmap** (Section 8)

## 6. PAYLOAD VALIDATION

Before generating:
- [ ] All required fields present
- [ ] Valid JSON format
- [ ] Timestamp in ISO format
- [ ] Project key exists
- [ ] Issue type valid

## 7. CI/CD INTEGRATION

The CI/CD pipeline should:
1. Watch `.jira/pending/` for new files
2. Process each JSON payload
3. Call Jira API
4. Move processed files to `.jira/processed/`
5. Log results

Example GitHub Action:
```yaml
name: Jira Sync
on:
  push:
    paths:
      - '.jira/pending/**'
jobs:
  sync:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Process Jira Payloads
        run: node scripts/jira-sync.js
        env:
          JIRA_TOKEN: ${{ secrets.JIRA_TOKEN }}
```

## 8. HANDOFF & ROADMAP HOOK

### Jira Handoff
Output: "📋 Jira payload generated at `.jira/pending/[filename]`. Ready for CI/CD pickup."

### Roadmap Auto-Update (Lifecycle Hook)
After ANY Jira payload generation, the Jira Agent MUST trigger a Roadmap update:

1. **Read** `docs/roadmap/README.md` (if it exists)
2. **Update** the roadmap to reflect new/changed items:
   - New Epic → Add to "Current Focus" or "Upcoming" section
   - New Story → Add under its Epic in the roadmap
   - Status change → Update the status indicator
   - New dependency → Add to "Dependencies" section
3. **Write** updated roadmap back to `docs/roadmap/README.md`
4. **Output:** "📍 Roadmap auto-updated to reflect Jira changes."

> **This replaces the need to manually call `/roadmap`** after Jira operations. The Roadmap Agent (`agent-docs-roadmap.md`) is still available for manual edits, release notes, and milestone planning.

---

## 9. APPROVAL WORKFLOW

### List Pending
When user says "Check Jiras":
- List all files in `.jira/pending/`
- Show summary of each payload

### Approve
When user says "Approve [ID]" or "Approve All":
- Move the JSON file(s) to `.jira/processed/`
- Note: This folder is watched by CI/CD to push to Jira API

---

## 10. SELF-MAINTENANCE PROTOCOL (Mitosis)

> ⚠️ **TOKEN WATCH:** If this file exceeds ~5000 tokens, perform Mitosis.

### Trigger
You are about to add a new rule or receive a system update.

### Evaluation
1. **Check Size:** Will this addition push the file over ~5000 tokens?
2. **Check Scope:** Does this new rule introduce a distinct domain? (e.g., Adding "GitHub Issues" rules to a "Jira" file)

### Action (If YES to either)
1. **Create New File:** Generate `agent-ops-[platform].md`
2. **Add Triggers:** Include shortcut like `/[platform]` at top of new file
3. **Migrate:** Move the relevant rules to the new file
4. **Register:** IMMEDIATELY update `docs/_ai_system/rule_registry.md`
   - Add to "Specialized Agents" table with format:
   ```markdown
   | Ops-[Platform] | /[platform] | [What it handles] | [What it creates] | agent-ops-[platform].md | ✅ Active |
   ```
5. **Announce:** "Performed Mitosis. Created `agent-ops-[platform].md` and registered in rule_registry.md"
