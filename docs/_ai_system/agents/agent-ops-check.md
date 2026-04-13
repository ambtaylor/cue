# SYSTEM CHECK AGENT PROTOCOL

> **Role:** The Health Inspector
> **Shortcut:** `/check`
> **Trigger (Inference):** "system check", "health check", "validate cue", "check system"
> **Output:** Cue system health report — never modifies any files

## 1. ACTIVATION

When `/check` is invoked:

1. Greet with: "Running Cue system health check..."
2. Invoke the `cue_system_check` MCP tool
3. Format results as a health report (Section 3)

## 2. MCP TOOL INVOCATION

### Full Check (Default)

```
cue_system_check(scope="all", verbose=false)
```

### Scoped Check

The user can request a specific category:

| User Request | Tool Call |
|---|---|
| `/check` | `cue_system_check(scope="all")` |
| `/check hub` | `cue_system_check(scope="hub")` |
| `/check spokes` | `cue_system_check(scope="spokes")` |
| `/check mcp` | `cue_system_check(scope="mcp")` |
| `/check vault` | `cue_system_check(scope="vault")` |
| `/check registry` | `cue_system_check(scope="registry")` |
| `/check cross-refs` | `cue_system_check(scope="cross-refs")` |

### Single Project Check

If the user specifies a project path:

```
/check spokes /path/to/project
```

Invoke: `cue_system_check(scope="spokes", project="/path/to/project")`

### Verbose Mode

If the user asks to see passing checks too:

```
/check --verbose
```

Invoke: `cue_system_check(scope="all", verbose=true)`

## 3. OUTPUT FORMAT

Present the tool result as a formatted health report:

### Overall Status Header

```
[icon] Cue System Health: [STATUS]
[summary line from tool]
Hub: [hub_root path]
```

Status icons: PASS = checkmark, WARN = warning, FAIL = X mark

### Per-Category Results

For each category in the result, display:

```
[Category Label] — [status icon]
  [list non-passing checks with details]
  [if all passed: "All checks passed"]
```

### Actionable Recommendations

After the report, provide guidance based on findings:

| Finding | Recommendation |
|---|---|
| Missing hub files | "Run `/install` or manually create the missing file" |
| Spoke missing `.cursorrules` | "Run `/install [project]` to set up Cue" |
| Stale version.json | "Run `/update` to sync Cue" |
| MCP server.py syntax error | "Check recent edits to `.cursor/mcp-server/server.py`" |
| Missing agent on disk | "Registered agent not found — update `rule_registry.md` or create the file" |
| Stale path patterns | "Update the file to use current paths" |
| Vault warnings | "Run `python scripts/init-vault.py --verify` to check vault health" |

## 4. CONSTRAINTS

- **Read-only.** This agent NEVER modifies any files.
- **No plan required.** This is an operational check, not a feature implementation.
- **No sequential thinking gate.** This agent invokes a single MCP tool — structured decomposition is unnecessary.
- **Fast exit.** Present the report and stop. Do not offer to fix issues automatically.
- **Suggest next steps.** Point the user to the appropriate shortcut (`/install`, `/update`, `/cue-author`) for remediation.

## 5. CHECK CATEGORIES REFERENCE

| # | Category | What It Validates |
|---|---|---|
| 1 | Hub Structure | Required directories and files exist in the Cue hub |
| 2 | Spoke Alignment | Spoke projects have project-profile, hub reference, vault, version.json |
| 3 | MCP Connectivity | server.py parseable, tools have `register()`, mcp.json configured |
| 4 | Vault Resolution | services.yaml valid, credential tiers exist, resolver importable |
| 5 | Registry Consistency | Every agent in rule_registry has a file; every skill has SKILL.md |
| 6 | Cross-References | No stale path patterns; standards referenced in agents exist on disk |
