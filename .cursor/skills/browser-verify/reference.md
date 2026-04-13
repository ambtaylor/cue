# Browser Verify — Domain Reference

## CLI Arguments

```
npx tsx browser_verify.ts [options]
```

| Argument | Required | Description | Example |
|----------|----------|-------------|---------|
| `--url` | Yes | Base URL of the running dev server | `http://localhost:3001` |
| `--route` | No | Route path to navigate to (appended to url) | `/portal/view-edit` |
| `--selectors` | No | Comma-separated CSS selectors to check for visibility | `.kcs-details,.search-input` |
| `--expected-apis` | No | Comma-separated `METHOD /path` patterns to verify in network log | `POST /api/v2/jobs,GET /suggest` |
| `--actions` | No | Comma-separated interaction commands to execute after navigation | `click:.start-btn,wait:2000` |
| `--screenshot-dir` | No | Directory for screenshot output (default: `./browser-verify-out`) | `./verify-output` |
| `--report-out` | No | File path for JSON report (also printed to stdout) | `./report.json` |
| `--timeout` | No | Navigation timeout in milliseconds (default: 30000) | `60000` |
| `--no-headless` | No | Run browser in headed mode (for debugging) | *(flag)* |

## Action Syntax

Actions are executed sequentially after the initial navigation completes.

| Action | Syntax | Description |
|--------|--------|-------------|
| Click | `click:<selector>` | Click the first element matching the CSS selector |
| Fill | `fill:<selector>:<value>` | Type a value into an input field |
| Wait | `wait:<ms>` | Wait for a fixed duration (milliseconds) |
| Wait for selector | `waitfor:<selector>` | Wait until the selector appears in the DOM |

Examples:
```
--actions "click:#start-btn,wait:2000,fill:#search-input:webex,click:.submit-btn"
--actions "waitfor:.loading-complete"
```

## JSON Output Schema

```json
{
  "pass": true,
  "url": "http://localhost:3001/portal/view-edit",
  "timestamp": "2026-03-15T10:30:00.000Z",
  "duration_ms": 4520,
  "failures": [
    "NETWORK: expected POST /api/v2/jobs but 0 matching requests found -- check error handling in the call chain, verify the trigger action fires the request"
  ],
  "network": [
    {
      "method": "GET",
      "url": "/api/v1/status",
      "status": 200,
      "timing_ms": 45
    }
  ],
  "console_errors": [
    "Error: Cannot read properties of undefined (reading 'map') at KcsDetails.tsx:42"
  ],
  "dom_checks": [
    {
      "selector": ".kcs-details",
      "visible": true,
      "box": { "x": 10, "y": 200, "width": 800, "height": 400 }
    },
    {
      "selector": ".search-input",
      "visible": false,
      "box": null
    }
  ],
  "screenshots": {
    "before": "./browser-verify-out/before.png",
    "after": "./browser-verify-out/after.png"
  }
}
```

### Field Definitions

| Field | Type | Description |
|-------|------|-------------|
| `pass` | boolean | `true` if zero failures |
| `url` | string | Full URL that was verified |
| `timestamp` | string | ISO 8601 timestamp of the verification run |
| `duration_ms` | number | Total wall-clock time for the verification |
| `failures` | string[] | Actionable failure messages with remediation hints |
| `network` | object[] | Filtered API requests (see filtering rules below) |
| `console_errors` | string[] | Console errors captured during the session (max 10) |
| `dom_checks` | object[] | Visibility and bounding box for each requested selector |
| `screenshots` | object | Paths to before/after screenshots |

## Network Request Filtering

The script captures ALL requests but filters the report to show only app-relevant API calls.

### Excluded Patterns

| Pattern | Reason |
|---------|--------|
| `*.js`, `*.css`, `*.map` | Static assets and sourcemaps |
| `*.png`, `*.jpg`, `*.jpeg`, `*.gif`, `*.svg`, `*.ico`, `*.woff`, `*.woff2`, `*.ttf` | Media and fonts |
| `/__vite*`, `/ws`, `/@*`, `/node_modules/*` | Vite HMR and dev tooling |
| `*hot-update*` | Webpack/Vite hot module replacement |
| `/sockjs-node/*` | Angular dev server WebSocket |
| `chrome-extension://*` | Browser extensions |

### Included

Everything else -- typically API calls to the backend (`/api/*`, `/v1/*`, etc.).

## Remediation Hint Patterns

Failure messages follow the pattern: `{CATEGORY}: {what failed} -- {remediation hint}`. This injects fix guidance directly into the agent's context, following OpenAI's harness engineering principle.

| Category | Failure | Remediation Hint |
|----------|---------|------------------|
| `DOM` | selector not found | "check if component is conditionally rendered, verify the route loads without errors (see console capture above)" |
| `DOM` | selector not visible | "element exists but has zero dimensions or display:none -- check CSS, conditional rendering, or parent container visibility" |
| `NETWORK` | expected API not called | "check error handling in the call chain, verify the trigger action fires the request, look for early returns or caught exceptions" |
| `NETWORK` | API returned non-2xx | "server responded with {status} -- check backend logs, proxy config, CORS headers, and auth tokens" |
| `CONSOLE` | runtime errors detected | "N console error(s) detected during verification -- these may indicate missing data, broken imports, or unhandled promise rejections" |
| `CONNECT` | could not reach server | "could not connect to {url} -- ensure the dev server is running and the port is correct" |
| `TIMEOUT` | navigation timed out | "page did not reach network idle within {timeout}ms -- route may require auth, or server may be unresponsive" |

## Integration Points

### Code Agent (Build Verification Gate Check #5)

After checks 1-4 pass (type check, lint, tests, dev server), the Code Agent invokes browser-verify:

```bash
npx tsx ../cue/.cursor/skills/browser-verify/tools/browser_verify.ts \
  --url http://localhost:3001 \
  --route <from plan: feature route> \
  --selectors <from plan: key UI selectors> \
  --expected-apis <from plan: expected API calls> \
  --actions <from plan: trigger interactions>
```

If `pass: false`, the Code Agent reads failures, diagnoses, fixes, and re-runs (max 3 iterations).

### Review Agent (Auto-QA Pass 6A-6G)

The Review Agent runs an INDEPENDENT browser-verify session with DIFFERENT parameters than the Code Agent used. This ensures the implementer and reviewer use separate verification criteria (different model grades the exam).

### Handoff Evidence Format

```
## Browser Verification
- **Verdict:** PASS | FAIL
- **Screenshots:** [before](path), [after](path)
- **Network:** N API calls, all 2xx | M failures
- **Console Errors:** 0 | N errors
- **DOM Checks:** N/N selectors visible | M missing
```
