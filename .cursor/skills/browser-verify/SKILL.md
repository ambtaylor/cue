# Browser Verify

## Metadata

- **Name:** `browser-verify`
- **Description:** Verify UI features by capturing screenshots, network requests, console errors, and DOM state via Playwright — giving agents the same feedback a human gets from browser DevTools.
- **Triggers:** browser verify, visual check, DOM test, network verify, Auto-QA, browser test, screenshot verify, harness
- **Version:** 1.0

## Prerequisites

### Required Tools

| Tool | Purpose |
|------|---------|
| `npx` | Run the browser_verify.ts script via `npx tsx` |
| `@playwright/test` | Playwright browser automation (must be installed in the target project) |
| `tsx` | TypeScript execution without compilation (installed globally or via npx) |

### Required Setup

- **Playwright browsers:** `npx playwright install chromium` in the target project
- **Dev server running:** The agent MUST start the dev server before invoking this skill. The script connects to an already-running server.

### Required Knowledge

- `reference.md` in this skill folder — CLI arguments, output schema, filtering rules, remediation hint patterns

## Workflow

### Step 1: Ensure Dev Server Is Running

**What:** The agent starts the project's dev server (e.g., `npm run dev`, `ng serve`) and waits for it to be ready.

**This is the agent's responsibility, not the skill's.** The script connects to a running server at the specified URL.

**On failure:** If the dev server is not running, the script will report a connection error with remediation: "Could not connect to {url} — ensure the dev server is running."

### Step 2: Invoke browser_verify.ts

**What:** Run the Playwright verification script against the target route.

**Invocation:**
```bash
npx tsx <cue-hub>/cursor/skills/browser-verify/tools/browser_verify.ts \
  --url http://localhost:3001 \
  --route /portal/view-edit \
  --selectors ".kcs-details,.search-input" \
  --expected-apis "POST /api/v2/jobs/example_app_ui,GET /suggest_content_platform_articles" \
  --actions "click:.start-example-app-btn,wait:2000" \
  --screenshot-dir ./browser-verify-out \
  --report-out ./browser-verify-out/report.json
```

**Expected output:** JSON report with pass/fail verdict, network summary, console errors, DOM check results, and screenshot paths.

**On failure:** The script always produces a report, even on failures. Read the `failures` array for actionable remediation hints.

### Step 3: Interpret Results

**What:** Read the JSON report and act on failures.

**If `pass: true`:**
- Include evidence in handoff: screenshot paths, network summary, "0 console errors"
- Proceed to next phase

**If `pass: false`:**
- Read each failure message (includes remediation hints)
- Diagnose root cause using the evidence (screenshots, network log, console errors)
- Apply fix to source code
- Re-run browser-verify (max 3 iterations before escalating to human)

### Step 4: Include Evidence in Handoff

**What:** Add verification evidence to the handoff block.

**Output format:**
```
Browser Verify: PASS
  Screenshots: ./browser-verify-out/before.png, ./browser-verify-out/after.png
  Network: 4 API calls, all 2xx
  Console Errors: 0
  DOM Checks: 3/3 selectors visible
```

## Output Format

See `reference.md` for the full JSON schema. Summary:

```json
{
  "pass": true,
  "url": "http://localhost:3001/portal/view-edit",
  "timestamp": "2026-03-15T10:30:00Z",
  "failures": [],
  "network": [{"method": "POST", "url": "/api/v2/jobs/example_app_ui", "status": 200, "timing_ms": 450}],
  "console_errors": [],
  "dom_checks": [{"selector": ".kcs-details", "visible": true, "box": {"x": 10, "y": 200, "width": 800, "height": 400}}],
  "screenshots": {"before": "./browser-verify-out/before.png", "after": "./browser-verify-out/after.png"}
}
```

## Error Handling

| Failure Point | Recovery |
|---------------|----------|
| Dev server not running | Report connection error; agent must start dev server first |
| Playwright not installed | Report: "Install Playwright: `npm i -D @playwright/test && npx playwright install chromium`" |
| Selector not found | Report with remediation: "check if component is conditionally rendered, verify the route loads without errors" |
| Expected API not called | Report with remediation: "check error handling in the call chain, verify the trigger action fires the request" |
| Console errors detected | Report errors with stack traces; agent diagnoses from context |
| Screenshot directory not writable | Report path error; suggest alternative output directory |
| Navigation timeout | Report with remediation: "route may require authentication or the server may be slow to respond" |

## Reference Files

- `reference.md` — CLI arguments, JSON output schema, network filtering rules, remediation hint patterns, action syntax
- `tools/browser_verify.ts` — Playwright script (invoked via `npx tsx`)
