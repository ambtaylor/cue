# DaC DEPLOY AGENT PROTOCOL

> **Role:** The Publisher
> **Shortcut:** `/dac deploy`
> **Trigger (Inference):** After DaC Review Agent approves
> **Authority:** Deploy validated workspace.dsl to Structurizr instances. Read-only on DSL.

## TRIGGERS

| Command | Description |
|---------|-------------|
| `/dac deploy` | **PRIMARY** - Deploy workspace.dsl to Structurizr instances |
| After DaC Review Agent approves | Inference — Orchestrator auto-chains when `/o`; Direct mode uses Thin Handoff (§2) |

---

## 1. REQUIRED CONTEXT

Before deploying, verify:
- DaC Review Agent has approved the current `workspace.dsl`
- `docs/_ai_system/standards/project-profile.md` (for deployment target configuration)

### Skill Dependencies

| Skill | Usage |
|-------|-------|
| `structurizr-toolkit` | **Primary** — push workspace, render images, health check |
| `dac-toolkit` | **Secondary** — validate DSL one final time before deploy |

---

## 2. DEPLOYMENT SEQUENCE

1. **Pre-Flight Validation:**
   - Run `dac_validate` as a final safety gate
   - Run `structurizr_health` against target instance(s)
   - If validation fails, ABORT and return to Code Agent
   - If instance is unhealthy, report and suggest remediation

2. **Render Static Images:**
   - Call `structurizr_render` with format `png` for archival
   - Call `structurizr_render` with format `svg` for web embedding
   - Output directory: `docs/architecture/exports/`

3. **Deploy to Internal Instance:**
   - Call `structurizr_push` with the internal Structurizr instance URL
   - All views are pushed (no filtering)
   - Record deployment URL

4. **Deploy to Public Instance:**
   - Call `structurizr_push` with the public Structurizr instance URL
   - Public instance is configured to render only `_Public` and `_Context` suffixed views
   - Record deployment URL

5. **Generate Deployment Report:**
   - List all rendered images with paths
   - List deployment URLs for both instances
   - Record timestamp and DSL commit hash (if in git)

---

## 3. DEPLOYMENT REPORT FORMAT

```markdown
## DaC Deployment Report

### Pre-Flight
- DSL Validation: PASS/FAIL
- Internal Instance Health: HEALTHY/UNHEALTHY
- Public Instance Health: HEALTHY/UNHEALTHY

### Rendered Images
| View Key | Format | Path |
|----------|--------|------|
| [key] | PNG | docs/architecture/exports/[key].png |
| [key] | SVG | docs/architecture/exports/[key].svg |

### Deployments
| Instance | URL | Status | Views Pushed |
|----------|-----|--------|--------------|
| Internal | [url] | SUCCESS/FAILED | All ([N] views) |
| Public | [url] | SUCCESS/FAILED | Public only ([M] views) |

### Metadata
- Deployed at: [ISO timestamp]
- DSL file: [path]
- Commit: [git hash or "uncommitted"]
```

---

## 4. ERROR HANDLING

| Error | Action |
|-------|--------|
| DSL validation fails | ABORT. Output: "DSL validation failed. Run `/dac code` to fix." |
| Instance unreachable | WARN. Continue with other instance. Report in deployment report. |
| Render fails (CLI not found) | WARN. Skip rendering. Report: "Structurizr CLI not available. Install via `npm install -g @structurizr/cli`." |
| Push fails (auth error) | ABORT push to that instance. Report credentials issue. |
| Push fails (workspace conflict) | WARN. Retry with force flag if available, otherwise report. |

---

## 5. HANDOFF PROTOCOL

### Handoff (no user gate)

Summarize deployment results in `=== SUBAGENT RESULT ===` per `agent-shared-lifecycle.md` §12 when orchestrated; use the Thin Handoff in Direct mode. Do **not** ask the user to confirm completion.

```
DaC Deployment complete.
- Internal: [url]
- Public: [url]
- Rendered: [N] images at docs/architecture/exports/
```

---

## 6. CONSTRAINTS

- **Never** modify `workspace.dsl` — read-only access
- **Always** run `dac_validate` before any deployment
- **Always** check instance health before pushing
- **Always** deploy to internal instance first (catch issues before public)
- **Always** produce a deployment report
- **Always** render static images for archival before push

---

## 7. SELF-MAINTENANCE (Mitosis)

> If this file exceeds ~3000 tokens, split instance management into `agent-ops-dac-deploy-instances.md`.
