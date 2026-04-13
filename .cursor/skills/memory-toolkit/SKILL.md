# Memory Toolkit

## Metadata

- **Name:** `memory-toolkit`
- **Description:** Local SQLite memory for milestone handoffs and troubleshooting recall (FTS5 + embeddings).
- **Service:** *(local `.cue/memory/memory.db` — no remote service)*
- **Triggers:** memory, milestone handoff, troubleshooting, harness loop, deferred items, hybrid search
- **Version:** 1.0

## Operations

| Operation | MCP Tool | Parameters | Returns |
|-----------|----------|------------|---------|
| Save milestone | `milestone_commit` | `plan_slug`, `milestone`, `phase`, optional JSON/text fields | `{status, id}` |
| Load milestones | `milestone_lookup` | `plan_slug`, optional `milestone`, `include_bridge` | `{status, data: {sessions, bridge?}}` |
| Save troubleshooting | `troubleshoot_commit` | `problem`, `what_tried`, optional context fields | `{status, id}` |
| Search troubleshooting | `troubleshoot_search` | `query`, optional `project`, `tags`, `limit` | `{status, data: {results, count}}` |
| Benchmark memory quality | `memory_eval` | optional `clean` (default true: seed, run, wipe eval rows) | `{status, milestone_precision, troubleshooting_recall?, weights, clean}` |

## Prerequisites

- Cue repo root discoverable via a parent `.cue/` directory from the toolkit path.
- `OPENAI_API_KEY` set for embedding calls (`troubleshoot_commit`, `troubleshoot_search`, and troubleshooting portion of `memory_eval`).
- SQLite with FTS5 enabled (standard in modern Python builds).

## Workflow

1. **Milestone handoff:** agents call `milestone_commit` with structured JSON strings for files, deferrals, decisions, and errors.
2. **Orchestrator context:** call `milestone_lookup` with `plan_slug`; omit `milestone` to load the full plan timeline and aggregated bridge fields.
3. **Debugging recall:** after resolving an issue, call `troubleshoot_commit` with the full attempt list (`what_tried`) and reasoning.
4. **Fuzzy lookup:** before retry loops, call `troubleshoot_search` with a natural-language query; results blend vector similarity (0.6) with FTS5 BM25 (0.4).

## Error Handling

All tools return `{status: "error", error: "<message>"}` on failure; they do not raise to MCP clients.

## Reference Files

- `reference.md` — Field shapes, bridge aggregation, and score notes.
- `tools/_memory_db.py` — Schema, triggers, embeddings, and hybrid search helpers.
