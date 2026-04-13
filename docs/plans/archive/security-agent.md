# IMPLEMENTATION PLAN: security-agent

> **REQUIRED AGENTS:** Spec (Python) -> Code (Python) -> Review (Python)
> **STATUS:** Implemented
> **LANGUAGE:** Python (agent is language-universal; Python context for tooling)
> **PACKAGE:** `docs/_ai_system/agents/agent-security.md` + Supervisor/Registry updates
> **TRIAGE SOURCE:** `docs/plans/active/ideation-triage.md`, Spec 1

---

## 1. Context & Goal

### What Are We Building?

A new standalone ADE agent — **The Security Agent ("The CISO")** — that performs automated security auditing on any ADE-managed project. It runs SAST, SCA, and infrastructure scanning, produces a severity-rated Security Report, and acts as a quality gate before production deployment.

### Why Does This Matter?

The current ADE Review agents only check for **hardcoded secrets** (a single checkbox in `agent-review-python.md`) and **hardcoded colors** (in `agent-review.md`). There is:

- **No static analysis** (SAST) — `eval()`, `exec()`, SQL injection patterns go undetected
- **No dependency scanning** (SCA) — vulnerable packages in `requirements.txt` or `package.json` are invisible
- **No infrastructure audit** — Dockerfiles running as `root`, YAML manifests with exposed ports, `latest` tags
- **No formal severity classification** — everything is a binary REJECT/PASS with no triage priority
- **No deployment gate** — no mechanism to block a prod deploy based on security findings

This agent closes that gap by mirroring the **organization SDL** (secure development lifecycle) flow: code first, scan second, remediate, release.

### Position in ADE Lifecycle

```
/spec  →  /code  →  /review  →  /sec  →  /deploy
(design)  (build)   (quality)   (security) (ship)
```

- Security is a **POST-CODE** activity — not embedded in Spec or Coding phases
- Spec and Coding agents carry **zero security context** (keeps their token windows clean)
- Scan happens after code is written, matching CSDL cadence

### Architecture Decision: Standalone Agent (NOT a Sub-Skill of Review)

| Consideration | Sub-Skill (`--sec`) | Standalone (`/sec`) | Decision |
|:---|:---|:---|:---|
| Independent invocation | No — requires `/review` first | Yes — callable alone | **Standalone** |
| Deployment gate | Can't be called by Deploy Agent independently | Deploy Agent calls `/sec` directly | **Standalone** |
| Lifecycle position | Runs during development (Review cadence) | Runs post-code, pre-deploy (own cadence) | **Standalone** |
| Context isolation | Shares Review's token budget | Own clean context window | **Standalone** |
| Polyglot | Would need 3 files (React/Go/Python) | 1 file — language-aware but universal logic | **Standalone** |

### Architecture Decision: Single File (NOT Polyglot-Split)

The Security Agent is **one file** (`agent-security.md`), not three language variants. Rationale:

- Scanning logic is **tool-based** (Bandit, Safety, npm audit) — the agent selects the right tool per language context
- Security rules (severity taxonomy, report format, gate behavior) are **universal**
- Language detection is inherited from the Supervisor (Step 0.5) and passed to the agent
- If Python-specific scanning grows beyond ~5000 tokens, Mitosis creates `agent-security-python.md` (not preemptive)

---

## 2. Agent File Structure

### Primary File: `docs/_ai_system/agents/agent-security.md`

```
agent-security.md
├── ROLE & IDENTITY
│   ├── Role: The CISO
│   ├── Shortcut: /sec [slug]
│   └── Lifecycle: POST-CODE (after /review, before /deploy)
│
├── TRIGGERS
│   ├── Explicit: /sec [slug]
│   ├── Implicit: Supervisor auto-invokes before /deploy prod
│   └── Inference: "security scan", "audit", "check vulnerabilities"
│
├── REQUIRED CONTEXT
│   ├── Read the active plan (docs/plans/active/[slug].md)
│   ├── Detect language context from Supervisor
│   └── Load project-profile.md for tech stack info
│
├── SCANNING ENGINE
│   ├── A. Python Scanning (Bandit + Safety + pattern checks)
│   ├── B. React/JS Scanning (npm audit + pattern checks)
│   ├── C. Go Scanning (govulncheck + staticcheck patterns)
│   └── D. Infrastructure Scanning (Docker + YAML + secrets)
│
├── SEVERITY TAXONOMY
│   ├── Critical (immediate exploit risk)
│   ├── High (significant vulnerability)
│   ├── Medium (best practice violation with risk)
│   └── Low (informational, hardening opportunity)
│
├── SECURITY REPORT FORMAT
│   ├── Summary: PASS / FAIL + counts by severity
│   ├── Findings table: ID, Severity, Category, Location, Description, Remediation
│   └── Gate Decision: PASS / WARN / BLOCK
│
├── GATE BEHAVIOR
│   ├── Explicit /sec: Always REPORT (no blocking)
│   ├── /deploy dev: WARN (report + proceed)
│   └── /deploy prod: GATE (Critical/High = BLOCK)
│
├── HANDOFF PROTOCOL
│   ├── PAUSE: Report findings, ask for remediation
│   └── YOLO: Report findings, auto-proceed if PASS
│
└── SELF-MAINTENANCE (Mitosis)
    └── Split by language if >5000 tokens
```

### System Updates Required

| File | Change |
|:---|:---|
| `.cursorrules` (all projects) | Add `/sec` to routing table (Section 2), add `--sec` inference keywords to Section 0.3 |
| `docs/_ai_system/rule_registry.md` | Register Security Agent in Core Engineering Agents table + Capability Keywords |

---

## 3. Data Models (Report Schema)

### Security Finding

```python
@dataclass
class SecurityFinding:
    """A single security finding from a scan."""
    id: str                          # SEC-001, SEC-002, etc.
    severity: Severity               # Critical | High | Medium | Low
    category: ScanCategory           # SAST | SCA | INFRA | PATTERN
    language: str                    # python | react | go | infra
    location: str                    # File path + line number
    rule: str                        # Bandit rule (B101), npm advisory, etc.
    description: str                 # What was found
    remediation: str                 # How to fix it
    cwe: str | None                  # CWE ID if applicable (e.g., CWE-78)
    tool: str                        # bandit | safety | npm-audit | manual
```

### Severity Enum

```python
from enum import Enum

class Severity(str, Enum):
    CRITICAL = "Critical"   # Remote code execution, SQL injection, auth bypass
    HIGH = "High"           # XSS, SSRF, unsafe deserialization, known CVE (CVSS >= 7)
    MEDIUM = "Medium"       # Hardcoded secrets, weak crypto, missing input validation
    LOW = "Low"             # Info disclosure, debug mode on, missing security headers
```

### Scan Category Enum

```python
class ScanCategory(str, Enum):
    SAST = "SAST"           # Static Application Security Testing (code patterns)
    SCA = "SCA"             # Software Composition Analysis (dependency vulns)
    INFRA = "INFRA"         # Infrastructure (Docker, YAML, deployment configs)
    PATTERN = "PATTERN"     # Manual pattern matching (eval, exec, dangerouslySetInnerHTML)
```

### Gate Decision

```python
class GateDecision(str, Enum):
    PASS = "PASS"           # No Critical/High findings
    WARN = "WARN"           # Findings present, but environment allows proceed (dev)
    BLOCK = "BLOCK"         # Critical/High findings, prod deployment blocked
```

### Security Report

```python
@dataclass
class SecurityReport:
    """Complete output of a security scan."""
    slug: str                        # Feature being scanned
    timestamp: str                   # ISO datetime
    language: str                    # Detected language context
    gate_decision: GateDecision      # PASS | WARN | BLOCK
    environment: str | None          # dev | prod | None (explicit scan)
    summary: ReportSummary           # Counts by severity
    findings: list[SecurityFinding]  # All findings
    tools_used: list[str]            # Which tools ran
    scan_duration_ms: int            # How long the scan took
```

### Report Summary

```python
@dataclass
class ReportSummary:
    total: int
    critical: int
    high: int
    medium: int
    low: int
    
    @property
    def has_blockers(self) -> bool:
        """True if any Critical or High findings exist."""
        return self.critical > 0 or self.high > 0
```

---

## 4. Protocol Contracts (Scanning Engine)

### Scanner Protocol

```python
from typing import Protocol

class SecurityScanner(Protocol):
    """Contract for all language-specific scanners."""
    
    def scan(self, project_root: str, slug: str) -> list[SecurityFinding]:
        """Run security scan and return findings."""
        ...
    
    def is_available(self) -> bool:
        """Check if the scanner's tooling is installed."""
        ...
    
    @property
    def name(self) -> str:
        """Human-readable scanner name."""
        ...
```

### Scanner Implementations (Conceptual)

| Scanner | Language | Tools | Checks |
|:---|:---|:---|:---|
| `PythonSASTScanner` | Python | Bandit | B101 (assert), B102 (exec), B307 (eval), B608 (SQL injection), B605 (shell injection) |
| `PythonSCAScanner` | Python | Safety | Known CVEs in `requirements.txt`, `pyproject.toml` |
| `PythonPatternScanner` | Python | Manual | `exec()`, `eval()`, `assert` in production code, `pickle.loads()`, `yaml.load()` without `Loader` |
| `ReactSCAScanner` | React | npm audit | Known CVEs in `package.json` / `package-lock.json` |
| `ReactPatternScanner` | React | Manual | `dangerouslySetInnerHTML`, `innerHTML`, `document.write()`, `eval()`, `Function()` constructor |
| `GoVulnScanner` | Go | govulncheck | Known CVEs in `go.sum` dependencies |
| `GoPatternScanner` | Go | Manual | `unsafe` package usage, missing error checks on crypto ops |
| `InfraDockerScanner` | Infra | Manual | `FROM ... :latest`, no `USER` directive (running as root), `ADD` vs `COPY`, secrets in build args |
| `InfraYAMLScanner` | Infra | Manual | Secrets in plaintext, privileged containers, hostNetwork, open ports (0.0.0.0), missing resource limits |

---

## 5. Custom Exceptions

```python
class SecurityError(Exception):
    """Base for all Security Agent errors."""

class ScannerNotFoundError(SecurityError):
    """Raised when a required scanning tool is not installed."""
    def __init__(self, scanner: str) -> None:
        super().__init__(f"Scanner not found: {scanner}. Install it or skip with --skip-{scanner}")
        self.scanner = scanner

class ScanFailedError(SecurityError):
    """Raised when a scanner crashes during execution."""
    def __init__(self, scanner: str, reason: str) -> None:
        super().__init__(f"Scanner '{scanner}' failed: {reason}")
        self.scanner = scanner
        self.reason = reason

class GateBlockedError(SecurityError):
    """Raised when a prod deployment is blocked by security findings."""
    def __init__(self, critical: int, high: int) -> None:
        super().__init__(
            f"Deployment BLOCKED: {critical} Critical, {high} High findings. "
            "Resolve all Critical/High issues before prod deployment."
        )
        self.critical = critical
        self.high = high
```

---

## 6. Scanning Rules (Detailed)

### A. Python Scanning

#### SAST (Bandit)

| Bandit Rule | Severity | Description |
|:---|:---|:---|
| B101 | Medium | `assert` used for security checks (stripped in `-O` mode) |
| B102 | Critical | `exec()` usage — arbitrary code execution |
| B307 | Critical | `eval()` usage — arbitrary code execution |
| B608 | High | SQL injection via string formatting |
| B605 | High | Shell injection via `os.system()`, `subprocess` with `shell=True` |
| B301 | High | `pickle.loads()` — unsafe deserialization |
| B506 | Medium | `yaml.load()` without `SafeLoader` |
| B501 | Medium | `requests` with `verify=False` — TLS bypass |
| B104 | Medium | Binding to `0.0.0.0` — all interfaces |

#### SCA (Safety)

- Scan `requirements.txt`, `pyproject.toml`, `Pipfile.lock` for known CVEs
- Flag any dependency with CVSS >= 7.0 as **High**
- Flag any dependency with CVSS >= 9.0 as **Critical**

#### Pattern Checks

| Pattern | Severity | Rationale |
|:---|:---|:---|
| `exec(` in non-test files | Critical | Arbitrary code execution |
| `eval(` in non-test files | Critical | Arbitrary code execution |
| `assert ` used for validation (not tests) | Medium | Stripped in optimized mode |
| `pickle.loads(` | High | Unsafe deserialization |
| `yaml.load(` without `Loader=` | Medium | Arbitrary code execution via YAML |
| `os.system(` | High | Shell injection risk |
| `subprocess.*shell=True` | High | Shell injection risk |

### B. React/JS Scanning

#### SCA (npm audit)

- Run `npm audit --json` and parse output
- Map npm severity levels to ADE severity: `critical` -> Critical, `high` -> High, `moderate` -> Medium, `low` -> Low

#### Pattern Checks

| Pattern | Severity | Rationale |
|:---|:---|:---|
| `dangerouslySetInnerHTML` | High | XSS vector — unsanitized HTML injection |
| `innerHTML =` | High | XSS vector |
| `document.write(` | High | XSS vector |
| `eval(` in non-test `.js`/`.ts` | Critical | Arbitrary code execution |
| `new Function(` | High | Dynamic code execution |
| `window.location = ` + user input | Medium | Open redirect potential |
| `postMessage` without origin check | Medium | Cross-origin message vulnerability |

### C. Go Scanning

#### SCA (govulncheck)

- Run `govulncheck ./...` and parse output
- Map to ADE severity based on CVSS score

#### Pattern Checks

| Pattern | Severity | Rationale |
|:---|:---|:---|
| `import "unsafe"` | High | Memory safety bypass |
| `#nosec` annotation | Medium | Deliberately suppressed security check |
| Missing error check on `crypto/*` calls | High | Crypto failures silently ignored |
| `net/http` without TLS config | Medium | Insecure transport |

### D. Infrastructure Scanning

#### Dockerfile

| Check | Severity | What to Flag |
|:---|:---|:---|
| `FROM image:latest` | Medium | Non-reproducible builds, potential supply chain risk |
| No `USER` directive | High | Container runs as root |
| `ADD` with remote URL | Medium | Prefer `COPY` + explicit download for auditability |
| Secrets in `ARG`/`ENV` | Critical | Build-time secrets visible in image layers |
| `apt-get install` without `--no-install-recommends` | Low | Larger attack surface |

#### YAML / Kubernetes / CAE Manifests

| Check | Severity | What to Flag |
|:---|:---|:---|
| Plaintext secrets (passwords, tokens, API keys) | Critical | Secrets must use Secret resources or vault |
| `privileged: true` | Critical | Full host access |
| `hostNetwork: true` | High | Container shares host network stack |
| `0.0.0.0` in ports/bindings | Medium | Exposed on all interfaces |
| No `resources.limits` | Medium | Unbounded resource consumption (DoS risk) |
| `runAsUser: 0` | High | Running as root |
| Missing `readOnlyRootFilesystem` | Low | Writable filesystem increases attack surface |

---

## 7. Security Report Output Format

### Console Report (Markdown)

```markdown
# Security Report: [slug]

> **Scan Date:** 2026-02-13T14:30:00Z
> **Language:** Python
> **Tools Used:** Bandit, Safety, Docker Scanner
> **Duration:** 2.4s

## Gate Decision: ❌ BLOCK (Prod) | ⚠️ WARN (Dev) | ✅ PASS

## Summary

| Severity | Count |
|----------|-------|
| Critical | 1     |
| High     | 3     |
| Medium   | 2     |
| Low      | 1     |
| **Total**| **7** |

## Findings

| ID | Severity | Category | Location | Rule | Description | Remediation |
|----|----------|----------|----------|------|-------------|-------------|
| SEC-001 | Critical | SAST | src/api/routes.py:45 | B307 | `eval()` on user input | Replace with `ast.literal_eval()` or remove |
| SEC-002 | High | SCA | requirements.txt | CVE-2024-1234 | `requests==2.28.0` has known SSRF vuln | Upgrade to `requests>=2.31.0` |
| SEC-003 | High | INFRA | Dockerfile:1 | NO-USER | Container runs as root | Add `USER appuser` directive |
| ... | ... | ... | ... | ... | ... | ... |

## Remediation Priority

1. **SEC-001** (Critical) — Fix immediately. `eval()` on user input = RCE.
2. **SEC-002** (High) — Upgrade dependency. One-line fix.
3. **SEC-003** (High) — Add USER to Dockerfile. Low-effort fix.
```

---

## 8. Gate Behavior Matrix

| Invocation | Environment | Critical/High Found | Action |
|:---|:---|:---|:---|
| `/sec [slug]` (explicit) | N/A | Any | **REPORT** — Show findings, no blocking |
| `/deploy dev` (implicit) | Dev | Any | **WARN** — Show findings, proceed with deploy |
| `/deploy prod` (implicit) | Prod | None | **PASS** — Proceed with deploy |
| `/deploy prod` (implicit) | Prod | >= 1 Critical or High | **BLOCK** — Stop deploy, require remediation |

### Gate Override

For exceptional cases, user can pass `--sec-override` to bypass the gate:

```
/deploy prod --sec-override
```

This logs: "Security gate overridden by user. [N] Critical/[N] High findings acknowledged."
The override is recorded in the Security Report for audit trail.

---

## 9. Supervisor & Registry Updates

### A. `.cursorrules` — Add to Section 2 Routing Table

Add new row to the **Engineering Track** section:

```markdown
### ➤ SECURITY TRACK

| Shortcut | Agent | Inference Trigger |
|----------|-------|-------------------|
| `/sec [slug]` | Security Agent | "security scan", "audit vulnerabilities", "check security" |
```

Also update Section 0.3 (Dynamic Routing) to recognize `/sec` as a valid shortcut.

### B. `rule_registry.md` — Add to Core Engineering Agents

Add to the Core Engineering Agents table:

```markdown
| **Security** | `/sec` | All | SAST, SCA, Infra Scan, Security Report, Deploy Gate, CSDL | `docs/_ai_system/agents/agent-security.md` | ✅ Active |
```

Add to Capability Keywords:

```markdown
### Security Track
| Shortcut | Inference Keywords | Agent |
|----------|-------------------|-------|
| `/sec` | `security`, `audit`, `vulnerability`, `scan`, `SAST`, `SCA`, `CVE`, `bandit`, `safety` | Security Agent |
```

---

## 10. Definition of Done

- [x] `agent-security.md` created with full scanning rules, report format, and gate behavior
- [x] Single file (not polyglot-split) — language detection inherited from Supervisor
- [x] Python scanning: Bandit rules, Safety SCA, exec/eval/assert patterns documented
- [x] React scanning: npm audit integration, dangerouslySetInnerHTML/XSS patterns documented
- [x] Go scanning: govulncheck integration, unsafe/crypto patterns documented
- [x] Infrastructure scanning: Dockerfile + YAML/K8s manifest rules documented
- [x] Severity taxonomy defined (Critical/High/Medium/Low) with clear classification criteria
- [x] Security Report format specified (Markdown with findings table)
- [x] Gate behavior matrix defined (explicit=report, dev=warn, prod=block)
- [x] Gate override mechanism (`--sec-override`) specified with audit trail
- [x] `.cursorrules` updated with `/sec` routing entry in all projects
- [x] `rule_registry.md` updated with Security Agent registration + capability keywords
- [x] Handoff protocol defined (PAUSE and YOLO modes)
- [x] Mitosis protocol defined (split by language if >5000 tokens)
- [x] No Duo MFA bypass included (deferred per triage)

---

## 11. Step-by-Step Execution

### Phase 1: Create the Agent File

**Task:** Write `docs/_ai_system/agents/agent-security.md`

Contents:
1. Role & Identity section (The CISO, shortcut, lifecycle position)
2. Triggers table (explicit, implicit, inference)
3. Required Context section (plan, language, project-profile)
4. Activation Sequence (how the agent starts a scan)
5. Python Scanning section (Bandit rules table, Safety integration, pattern checks)
6. React/JS Scanning section (npm audit integration, XSS pattern checks)
7. Go Scanning section (govulncheck, unsafe/crypto patterns)
8. Infrastructure Scanning section (Dockerfile rules, YAML/K8s rules)
9. Severity Taxonomy (definitions + classification criteria)
10. Security Report Format (template with example)
11. Gate Behavior section (matrix + override mechanism)
12. Handoff Protocol (PAUSE/YOLO outputs, integration with Deploy Agent)
13. Self-Maintenance / Mitosis Protocol

### Phase 2: Update Supervisor Routing

**Task:** Add `/sec` to `.cursorrules` in all ADE-managed projects

Changes:
1. Add Security Track to Section 2 routing table
2. Add `security`, `audit`, `vulnerability` to inference keywords
3. Add `/sec` shortcut recognition to Section 0.3

### Phase 3: Update Rule Registry

**Task:** Update `docs/_ai_system/rule_registry.md`

Changes:
1. Add Security Agent to Core Engineering Agents table
2. Add Security Track to Capability Keywords section
3. Add inference keywords for routing

### Phase 4: Validation

**Task:** Verify the agent integrates correctly

Checks:
1. `/sec [slug]` routes correctly through Supervisor to agent-security.md
2. Implicit invocation path exists (Supervisor can auto-trigger before deploy)
3. Report format is parseable and actionable
4. Gate behavior matches the specified matrix
5. No conflicts with existing Review Agent security checks (hardcoded secrets check remains in Review — it's a fast pre-check; full scan is in Security Agent)

---

## 12. Open Questions (For Review)

1. **Should the Security Agent write its report to a file?** Options: (a) Console-only, (b) `docs/reports/security/sec-[slug]-[timestamp].md`, (c) Both. Recommendation: (c) Both — console for immediate feedback, file for audit trail.

2. **Should existing Review Agent secret checks be removed?** Recommendation: No. Keep the hardcoded secrets checkbox in Review as a fast early warning. The Security Agent provides the comprehensive scan.

3. **Go scanning depth:** govulncheck is well-supported but Go SAST is less mature than Bandit. Should we add `staticcheck` security-relevant rules? Recommendation: Yes, add as a follow-up after initial agent is working.

---

## Jira Tracking

- **Payload:** `.jira/pending/create-story-security-agent-1771040586.json`
- **Type:** Story + 4 Tasks
- **Status:** Pending (run `/jira check` to review)
