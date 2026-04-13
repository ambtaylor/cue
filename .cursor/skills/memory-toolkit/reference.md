# Memory Toolkit — Agent Quick Reference

## When to use which tool

| Situation | Tool | Notes |
|-----------|------|-------|
| End of a harness milestone | `milestone_commit` | Upserts on `(plan_slug, milestone, phase)` |
| Start next milestone / need carry-over | `milestone_lookup` | Full plan loads `bridge` by default |
| Captured a fix worth reusing | `troubleshoot_commit` | Builds embedding from problem + attempts + resolution |
| Investigating a recurring failure | `troubleshoot_search` | Hybrid keyword + semantic ranking |
| Validating recall / regression on memory search | `memory_eval` | Seeds synthetic rows; milestone checks always; troubleshooting needs API key |

## `milestone_commit` inputs

- Required: `plan_slug`, `milestone`, `phase`
- JSON strings: `files_touched` (array), `deferred_items` (array of objects), `decisions` (array of objects), `errors_encountered` (array)
- Optional labels: `status`, `summary`, `project`, `language`, `agent`

Returns `{ "status": "ok", "id": "<uuid>" }`.

## `milestone_lookup` outputs

- `data.sessions`: rows from `milestones` (dict per row)
- `data.bridge` (optional): aggregated `deferred_items`, `decisions`, and de-duplicated `files_touched` with source milestone metadata

## `troubleshoot_commit` inputs

- Required: `problem`, `what_tried` (JSON array or string of `[{ "approach", "outcome" }]`)
- Optional: `why_tried`, `what_worked`, `tags`, `errors`, `files_touched`, traceability fields, `source` (`agent` default)

## `troubleshoot_search` outputs

- `data.results[]` includes `hybrid_score`, `vector_score`, `fts_score`, `fts_bm25`, and text fields (`what_tried` parsed to JSON when valid)
