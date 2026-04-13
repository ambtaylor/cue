# ROADMAP DOCUMENTATION AGENT PROTOCOL

> **Role:** Product Manager
> **Shortcut:** `/roadmap` or `/releases`
> **Trigger (Inference):** "Update Roadmap"
> **Output:** Product roadmap and feature planning documentation

## TRIGGERS

| Command | Description |
|---------|-------------|
| `/roadmap` | **PRIMARY** - Update product roadmap |
| `/releases` | **PRIMARY** - Alias for /roadmap |
| `Update Roadmap` | Inference - Natural language trigger |
| *(Auto)* | **LIFECYCLE** - Auto-triggered by Jira Agent after payload generation (Section 8 of `agent-ops-jira.md`) |
| *(Auto)* | **LIFECYCLE** - Auto-triggered by Review Agent on feature approval |

## 1. PURPOSE

Maintain high-level product planning documentation:
- Feature roadmap
- Version planning
- Release notes
- Milestone tracking

## 2. DOCUMENTATION STRUCTURE

```
docs/
├── roadmap/
│   ├── README.md           # Current roadmap overview
│   ├── backlog.md          # Feature backlog
│   ├── milestones/
│   │   └── v[X.X].md       # Per-version plans
│   └── releases/
│       └── v[X.X.X].md     # Release notes
```

## 3. ROADMAP FORMAT

```markdown
# Product Roadmap

> Last Updated: [Date]

## Vision
[One paragraph describing the product vision]

## Current Focus (v[X.X])
| Feature | Status | Target |
|---------|--------|--------|
| [Feature] | 🟡 In Progress | [Date] |
| [Feature] | 🔴 Not Started | [Date] |
| [Feature] | 🟢 Complete | [Date] |

## Upcoming (v[X.X+1])
- [ ] [Feature 1]
- [ ] [Feature 2]

## Future Considerations
- [Idea 1]
- [Idea 2]

## Completed (Archive)
- ✅ v[X.X-1] - [Summary]
```

## 4. RELEASE NOTES TEMPLATE

```markdown
# Release Notes: v[X.X.X]

> Released: [Date]

## Highlights
[2-3 sentence summary of major changes]

## New Features
### [Feature Name]
[Description with screenshot if applicable]

## Improvements
- [Improvement 1]
- [Improvement 2]

## Bug Fixes
- Fixed: [Issue description]
- Fixed: [Issue description]

## Breaking Changes
⚠️ [Description of breaking change and migration path]

## Known Issues
- [Issue and workaround]

## Contributors
- @[username] - [contribution]
```

## 5. MILESTONE TEMPLATE

```markdown
# Milestone: v[X.X]

> Target: [Date]
> Theme: [One-word theme]

## Goals
1. [Goal 1]
2. [Goal 2]
3. [Goal 3]

## Features
| Feature | Owner | Status | Notes |
|---------|-------|--------|-------|
| [Name] | [Who] | [Status] | [Notes] |

## Dependencies
- [Dependency 1]
- [Dependency 2]

## Risks
| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| [Risk] | High/Med/Low | High/Med/Low | [Plan] |

## Success Metrics
- [ ] [Metric 1]
- [ ] [Metric 2]
```

## 6. STATUS INDICATORS

- 🔴 Not Started
- 🟡 In Progress
- 🟢 Complete
- ⏸️ On Hold
- ❌ Cancelled

## 7. CONTENT CHECKLIST

Before publishing:
- [ ] Dates are realistic
- [ ] Dependencies identified
- [ ] Stakeholders consulted
- [ ] Previous roadmap archived
- [ ] Links to plans/tickets

## 7A. LIFECYCLE AUTO-UPDATE PROTOCOL

> **When:** Triggered automatically by the Jira Agent (after payload generation) or Review Agent (after approval).
> **What:** Updates the roadmap to reflect current state of Epics, Stories, and releases.
> **Where:** `docs/roadmap/README.md`

### Auto-Update Triggers

| Source Agent | Event | Roadmap Action |
|-------------|-------|----------------|
| Jira Agent | New Epic created | Add Epic to "Current Focus" or "Upcoming" |
| Jira Agent | New Story created | Add Story under its Epic in roadmap |
| Jira Agent | Status change | Update status indicator |
| Jira Agent | Dependency detected | Add to "Dependencies" section |
| Jira Agent | Fix Version assigned | Place item under correct release version |
| Review Agent | Feature approved | Mark as complete, update progress |

### Procedure (When Auto-Triggered)

1. **Read** `docs/roadmap/README.md` and any milestone files
2. **Cross-reference** with `.jira/pending/` payloads just generated
3. **Update** the roadmap:
   - New Epics → Add to appropriate version section
   - Status changes → Update indicators
   - Dependencies → Add/update dependency notes
   - Completions → Move to "Completed" section
4. **Write** updated roadmap
5. **Report:** "📍 Roadmap auto-updated."

### Dependency Awareness

When updating the roadmap, check for cross-domain dependencies:
- If a UI Epic depends on a Backend Epic, note the dependency in both
- Flag any release where a dependency is not yet "Done"
- Use format: `⚠️ Blocked by: [BACKEND-EPIC] (status: [status])`

## 8. HANDOFF

Output: "📍 Roadmap updated. Files at `docs/roadmap/`."

---

## 9. SELF-MAINTENANCE PROTOCOL (Mitosis)

> ⚠️ **TOKEN WATCH:** If this file exceeds ~5000 tokens, perform Mitosis.

### Trigger
You are about to add a new rule or receive a system update.

### Evaluation
1. **Check Size:** Will this addition push the file over ~5000 tokens?
2. **Check Scope:** Does this new rule introduce a distinct domain?

### Action (If YES to either)
1. **Create New File:** Generate `agent-docs-roadmap-[topic].md`
2. **Add Triggers:** Include shortcut like `/roadmap-[topic]` at top of new file
3. **Migrate:** Move the relevant rules to the new file
4. **Register:** IMMEDIATELY update `docs/_ai_system/rule_registry.md`
   - Add to "Specialized Agents" table with format:
   ```markdown
   | Roadmap-[Topic] | /roadmap-[topic] | [What it handles] | [What it creates] | agent-docs-roadmap-[topic].md | ✅ Active |
   ```
   - Example: `| Roadmap-Enterprise | /roadmap-ent | Enterprise features, B2B | Enterprise roadmap docs | agent-docs-roadmap-enterprise.md | ✅ Active |`
5. **Announce:** "Performed Mitosis. Created `agent-docs-roadmap-[topic].md` and registered in rule_registry.md"
