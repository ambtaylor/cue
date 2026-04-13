/**
 * browser_verify.ts — Playwright-based browser verification for Cue agents.
 *
 * Captures screenshots, network requests, console errors, and DOM state
 * so agents can see what their code actually produces.
 *
 * Usage:
 *   npx tsx browser_verify.ts --url http://localhost:3001 --route /portal/view-edit \
 *     --selectors ".kcs-details,.search-input" \
 *     --expected-apis "POST /api/v2/jobs,GET /suggest_tz_articles" \
 *     --actions "click:#start-btn,wait:2000" \
 *     --screenshot-dir ./browser-verify-out \
 *     --report-out ./report.json
 */

import { chromium, type Page, type BrowserContext } from "@playwright/test";
import * as fs from "fs";
import * as path from "path";

interface CliArgs {
  url: string;
  route: string;
  selectors: string[];
  expectedApis: string[];
  actions: string[];
  screenshotDir: string;
  reportOut: string | null;
  timeout: number;
  headless: boolean;
}

interface NetworkEntry {
  method: string;
  url: string;
  status: number;
  timing_ms: number;
}

interface DomCheck {
  selector: string;
  visible: boolean;
  box: { x: number; y: number; width: number; height: number } | null;
}

interface VerifyReport {
  pass: boolean;
  url: string;
  timestamp: string;
  duration_ms: number;
  failures: string[];
  network: NetworkEntry[];
  console_errors: string[];
  dom_checks: DomCheck[];
  screenshots: { before: string; after: string };
}

const EXCLUDED_PATTERNS = [
  /\.(js|css|map|png|jpg|jpeg|gif|svg|ico|woff2?|ttf|eot)(\?|$)/i,
  /\/__vite/,
  /\/ws\b/,
  /\/@/,
  /\/node_modules\//,
  /hot-update/,
  /\/sockjs-node\//,
  /^chrome-extension:\/\//,
];

function parseArgs(argv: string[]): CliArgs {
  const args: CliArgs = {
    url: "",
    route: "",
    selectors: [],
    expectedApis: [],
    actions: [],
    screenshotDir: "./browser-verify-out",
    reportOut: null,
    timeout: 30000,
    headless: true,
  };

  for (let i = 2; i < argv.length; i++) {
    const arg = argv[i];
    const next = argv[i + 1];

    switch (arg) {
      case "--url":
        args.url = next || "";
        i++;
        break;
      case "--route":
        args.route = next || "";
        i++;
        break;
      case "--selectors":
        args.selectors = (next || "").split(",").filter(Boolean);
        i++;
        break;
      case "--expected-apis":
        args.expectedApis = (next || "").split(",").filter(Boolean);
        i++;
        break;
      case "--actions":
        args.actions = (next || "").split(",").filter(Boolean);
        i++;
        break;
      case "--screenshot-dir":
        args.screenshotDir = next || "./browser-verify-out";
        i++;
        break;
      case "--report-out":
        args.reportOut = next || null;
        i++;
        break;
      case "--timeout":
        args.timeout = parseInt(next || "30000", 10);
        i++;
        break;
      case "--no-headless":
        args.headless = false;
        break;
    }
  }

  if (!args.url) {
    console.error("ERROR: --url is required");
    process.exit(1);
  }

  return args;
}

function shouldIncludeRequest(url: string): boolean {
  return !EXCLUDED_PATTERNS.some((pattern) => pattern.test(url));
}

function parseExpectedApi(spec: string): { method: string; pathPattern: string } {
  const parts = spec.trim().split(/\s+/);
  if (parts.length === 2) {
    return { method: parts[0].toUpperCase(), pathPattern: parts[1] };
  }
  return { method: "GET", pathPattern: parts[0] };
}

async function executeAction(page: Page, action: string): Promise<void> {
  const [command, ...rest] = action.split(":");
  const arg = rest.join(":");

  switch (command.toLowerCase()) {
    case "click":
      await page.click(arg, { timeout: 10000 }).catch(() => {
        throw new Error(
          `ACTION: click "${arg}" failed -- selector not found or not clickable within 10s`
        );
      });
      break;

    case "fill": {
      const [selector, ...valueParts] = arg.split(":");
      const value = valueParts.join(":");
      await page.fill(selector, value, { timeout: 10000 }).catch(() => {
        throw new Error(
          `ACTION: fill "${selector}" failed -- input not found or not editable within 10s`
        );
      });
      break;
    }

    case "wait": {
      const ms = parseInt(arg, 10);
      await page.waitForTimeout(ms);
      break;
    }

    case "waitfor":
      await page.waitForSelector(arg, { timeout: 15000 }).catch(() => {
        throw new Error(
          `ACTION: waitfor "${arg}" timed out after 15s -- element never appeared in DOM`
        );
      });
      break;

    default:
      throw new Error(`ACTION: unknown command "${command}" -- supported: click, fill, wait, waitfor`);
  }
}

async function run(): Promise<void> {
  const args = parseArgs(process.argv);
  const startTime = Date.now();
  const failures: string[] = [];
  const networkLog: NetworkEntry[] = [];
  const consoleErrors: string[] = [];
  const fullUrl = args.url + args.route;

  fs.mkdirSync(args.screenshotDir, { recursive: true });

  const beforePath = path.join(args.screenshotDir, "before.png");
  const afterPath = path.join(args.screenshotDir, "after.png");

  let browser;
  let context: BrowserContext;
  let page: Page;

  try {
    browser = await chromium.launch({ headless: args.headless });
    context = await browser.newContext({ viewport: { width: 1280, height: 900 } });
    page = await context.newPage();
  } catch (err: unknown) {
    const msg = err instanceof Error ? err.message : String(err);
    const report: VerifyReport = {
      pass: false,
      url: fullUrl,
      timestamp: new Date().toISOString(),
      duration_ms: Date.now() - startTime,
      failures: [
        `CONNECT: could not launch browser -- ${msg}. Ensure Playwright is installed: npm i -D @playwright/test && npx playwright install chromium`,
      ],
      network: [],
      console_errors: [],
      dom_checks: [],
      screenshots: { before: "", after: "" },
    };
    outputReport(report, args.reportOut);
    return;
  }

  page.on("console", (msg) => {
    if (msg.type() === "error" && consoleErrors.length < 10) {
      consoleErrors.push(msg.text());
    }
  });

  const requestTimings = new Map<string, number>();

  page.on("request", (request) => {
    requestTimings.set(request.url(), Date.now());
  });

  page.on("response", (response) => {
    const url = response.url();
    if (shouldIncludeRequest(url)) {
      const startMs = requestTimings.get(url) || Date.now();
      const urlObj = new URL(url);
      networkLog.push({
        method: response.request().method(),
        url: urlObj.pathname + urlObj.search,
        status: response.status(),
        timing_ms: Date.now() - startMs,
      });
    }
  });

  try {
    await page.goto(fullUrl, {
      waitUntil: "networkidle",
      timeout: args.timeout,
    });
  } catch (err: unknown) {
    const msg = err instanceof Error ? err.message : String(err);
    if (msg.includes("net::ERR_CONNECTION_REFUSED") || msg.includes("ECONNREFUSED")) {
      failures.push(
        `CONNECT: could not connect to ${args.url} -- ensure the dev server is running and the port is correct`
      );
    } else {
      failures.push(
        `TIMEOUT: navigation to ${fullUrl} failed -- ${msg}. Route may require authentication or the server may be unresponsive`
      );
    }
  }

  await page.screenshot({ path: beforePath, fullPage: true });

  for (const action of args.actions) {
    try {
      await executeAction(page, action);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : String(err);
      failures.push(msg);
    }
  }

  try {
    await page.waitForLoadState("networkidle", { timeout: 10000 });
  } catch {
    // Network didn't fully settle; proceed with what we have
  }

  await page.screenshot({ path: afterPath, fullPage: true });

  const domChecks: DomCheck[] = [];
  for (const selector of args.selectors) {
    try {
      const el = page.locator(selector).first();
      const isVisible = await el.isVisible().catch(() => false);
      let box: DomCheck["box"] = null;

      if (isVisible) {
        const bb = await el.boundingBox();
        if (bb) {
          box = {
            x: Math.round(bb.x),
            y: Math.round(bb.y),
            width: Math.round(bb.width),
            height: Math.round(bb.height),
          };
        }
      }

      domChecks.push({ selector, visible: isVisible, box });

      if (!isVisible) {
        const exists = (await page.locator(selector).count()) > 0;
        if (exists) {
          failures.push(
            `DOM: selector "${selector}" not visible -- element exists but has zero dimensions or display:none. Check CSS, conditional rendering, or parent container visibility`
          );
        } else {
          failures.push(
            `DOM: selector "${selector}" not found -- check if component is conditionally rendered, verify the route loads without errors (see console capture above)`
          );
        }
      }
    } catch {
      domChecks.push({ selector, visible: false, box: null });
      failures.push(
        `DOM: selector "${selector}" not found -- check if component is conditionally rendered, verify the route loads without errors (see console capture above)`
      );
    }
  }

  for (const apiSpec of args.expectedApis) {
    const { method, pathPattern } = parseExpectedApi(apiSpec);
    const match = networkLog.find(
      (entry) =>
        entry.method === method && entry.url.includes(pathPattern)
    );

    if (!match) {
      failures.push(
        `NETWORK: expected ${method} ${pathPattern} but 0 matching requests found -- check error handling in the call chain, verify the trigger action fires the request, look for early returns or caught exceptions`
      );
    } else if (match.status >= 400) {
      failures.push(
        `NETWORK: ${method} ${pathPattern} returned ${match.status} -- server responded with an error. Check backend logs, proxy config, CORS headers, and auth tokens`
      );
    }
  }

  if (consoleErrors.length > 0) {
    failures.push(
      `CONSOLE: ${consoleErrors.length} console error(s) detected during verification -- these may indicate missing data, broken imports, or unhandled promise rejections`
    );
  }

  await browser.close();

  const report: VerifyReport = {
    pass: failures.length === 0,
    url: fullUrl,
    timestamp: new Date().toISOString(),
    duration_ms: Date.now() - startTime,
    failures,
    network: networkLog,
    console_errors: consoleErrors,
    dom_checks: domChecks,
    screenshots: { before: beforePath, after: afterPath },
  };

  outputReport(report, args.reportOut);
}

function outputReport(report: VerifyReport, reportOutPath: string | null): void {
  const json = JSON.stringify(report, null, 2);
  console.log(json);

  if (reportOutPath) {
    const dir = path.dirname(reportOutPath);
    fs.mkdirSync(dir, { recursive: true });
    fs.writeFileSync(reportOutPath, json, "utf-8");
  }

  process.exit(report.pass ? 0 : 1);
}

run().catch((err) => {
  console.error("FATAL:", err);
  process.exit(2);
});
