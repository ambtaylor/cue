# Cue Trace Files

> This folder is **gitignored**. Traces are for local debugging only.
> This folder is project-specific and never synced from Cue Core.

## What Are Traces?

Trace files are "waterfall" logs that record every step a Cue Agent takes during execution. They provide:

- **Explainability:** See exactly what decisions were made
- **Debugging:** Find where things went wrong
- **Continuity:** Track a feature across multiple chat sessions

## How to Enable Tracing

Add `--trace` to any command:

```
/spec --trace "Create Search Feature"
/code --trace search
/review --trace search
```

## File Naming

Traces are named by feature slug:
- `trace-search.md` - Search feature trace
- `trace-notifications.md` - Notifications feature trace
- `trace-ingest.md` - Ingest feature trace

## Log Format

```
[HH:MM:SS] [Icon] [AGENT] -> [Action]: [Description] -> [Result]
```

### Example:
```
[10:00:01] 🕵 SUPERVISOR -> ROUTING: /spec command detected -> ✅ PASS
[10:00:05] 📐 SPEC AGENT -> CONTEXT: Loaded project-profile.md -> ✅ PASS
[10:00:15] 📐 SPEC AGENT -> ACTION: Created docs/plans/active/search.md -> ✅ PASS
```

## Agent Icons

| Icon | Agent |
|------|-------|
| 🕵 | Supervisor |
| 📐 | Spec Agent |
| 🔨 | Coding Agent |
| 🔍 | Review Agent |
| 🏗 | Dev Doc Agent |
| 📘 | User Doc Agent |
| 🎫 | Jira Agent |
| 🗣 | Feedback Agent |

## Cleanup

Traces can be safely deleted anytime. They're for debugging only and don't affect Cue operation.
