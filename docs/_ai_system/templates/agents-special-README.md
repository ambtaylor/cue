# Project-Specific Agents

> This folder is for **project-specific** agents that are NOT synced from Cue Core.
> Files here are preserved during `/update` and never overwritten.

## Purpose

Use this folder for agents that are:
- **Temporary:** Needed only during a specific phase (e.g., migration)
- **Project-Specific:** Logic unique to this project's stack or workflow
- **Experimental:** Testing new agent patterns before proposing to Cue Core

## Examples

### Migration Agent
For legacy code migrations (e.g., Angular to React):

```markdown
# 🚜 MIGRATION AGENT (Project Specific)
> **ROLE:** Bridge between Legacy [Stack] and Cue [Stack].
> **LIFESPAN:** Temporary. Delete this file after migration is complete.

## TRANSLATION RULES
* **ngFor** -> `.map()`
* **ngIf** -> Conditional rendering
* **Services** -> React Context or Custom Hooks
```

### Custom Workflow Agent
For project-specific workflows not covered by core agents.

## File Naming

Use the pattern: `agent-[purpose].md`

| Purpose | Filename | Example Use |
|---------|----------|-------------|
| Migration | `agent-migration.md` | Angular to React conversion |
| Integration | `agent-integration.md` | Third-party API integration |
| Custom | `agent-[name].md` | Project-specific workflow |

## Lifecycle

1. **Create:** When you need project-specific logic
2. **Register:** Add to Supervisor routing in `.cursorrules` if using shortcuts
3. **Use:** Reference with `/[custom-shortcut]` or inference
4. **Delete:** When the task is complete (e.g., migration finished)

## Routing (Optional)

To add a shortcut for your custom agent, add to `.cursorrules`:

```markdown
### ➤ PROJECT-SPECIFIC TRACK

| Shortcut | Agent | Purpose |
|----------|-------|---------|
| `/migrate` | `agents/special/agent-migration.md` | Legacy migration |
```

## Important

- These agents are **NEVER synced** back to Cue Core
- They are **preserved** during `/update`
- Delete them when no longer needed to keep the project clean
