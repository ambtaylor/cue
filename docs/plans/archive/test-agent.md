# IMPLEMENTATION PLAN: test-agent

> **REQUIRED AGENTS:** Spec (Python) -> Code (Python) -> Review (Python)
> **STATUS:** Verified
> **LANGUAGE:** Python (agent target); TypeScript/JS (install/update scripts)
> **PACKAGE:** `docs/_ai_system/agents/agent-test-python.md` + Supervisor/Registry/Install updates
> **CURSOR PLAN SOURCE:** `~/.cursor/plans/ade_test_agent_47ec2a5f.plan.md`

---

## 1. Context & Goal

### What Are We Building?

A new Cue agent — **The Test Agent ("The Prober")** — that handles exploratory API testing (probing live services, validating read/write operations) and codifies working tests into persistent pytest integration suites. It provides a single-command experience (`/test crm connectivity` or `/test codify crm`) for live API exploration and test formalization.

### Why Does This Matter?

Cue currently handles testing in two places:

- **Code Agent** writes unit tests as part of feature implementation (test-first loop)
- **Review Agent** runs Auto-QA (Playwright, visual regression) post-review

Neither is designed for **exploratory integration testing** — probing live APIs, validating connectivity, testing read/write operations, and then codifying those into reusable test suites. In example-backend today, this is done via ad-hoc scripts like `scripts/test_knowledge_article.py` and `scripts/test_crm_connection.py`, which were hand-written outside of Cue's workflow.

The Test Agent fills this gap with a structured, credential-aware, safety-railed approach to live API testing.

### Position in Cue Lifecycle

```
/spec  →  /code  →  /review  →  /sec  →  /deploy
                 ↕
              /test (orthogonal — can be invoked at any point)
```

- The Test Agent is **orthogonal** to the main lifecycle — it can be invoked before, during, or after development
- Common use: after `/code` to validate live integrations, or independently to explore a new API
- Does NOT replace Code Agent's unit test writing or Review Agent's Auto-QA

### Architecture Decision: Dedicated Agent (NOT Extending Code Agent)

| Consideration | Extend Code Agent | New Agent | Decision |
|:---|:---|:---|:---|
| Intent | "Build this feature" | "Test this API" | Different cognitive tasks |
| Output constraints | Edits app source | Creates/runs scripts and tests | Different sandboxes |
| Credential awareness | Secondary concern | Front-and-center | Different context loading |
| Routing clarity | Overloads `/code` | Clean `/test` shortcut | Better UX |
| Token budget | Bloats code agent context | Separate, focused file | Better efficiency |

### Architecture Decision: Python-Only for Now

Start with `agent-test-python.md` only. The pattern can be extended to Go (`agent-test-go.md`) and React (`agent-test.md` for API/E2E) later following Cue's polyglot expansion pattern (Section 5 of `.cursorrules`).

---

## 2. Agent File Structure

### Primary File: `docs/_ai_system/agents/agent-test-python.md`

```
agent-test-python.md
├── ROLE & IDENTITY
│   ├── Role: The Prober
│   ├── Shortcut: /test [target] [--python]
│   └── Lifecycle: Orthogonal (any phase)
│
├── TRIGGERS
│   ├── Primary: /test [target], /test codify [target]
│   ├── Mode detection: "codify" keyword → Codify mode, else Explore mode
│   └── Inference: "test api", "probe", "connectivity", "integration test"
│
├── §0. STRUCTURED REASONING GATE
│   └── Mandatory sequentialthinking per Cue v3.0
│
├── §1. CREDENTIAL RESOLUTION
│   ├── Priority: env vars > .env > project vault > global vault
│   ├── Load from .cue/vault/credentials.yaml
│   ├── Check docs/_ai_system/knowledge/ for API maps
│   └── Never log, hardcode, or store credentials
│
├── §2. EXPLORE MODE (Default)
│   ├── Parse target service name
│   ├── Load vault credentials for target
│   ├── Load API knowledge map if available
│   ├── Generate self-contained probe script
│   ├── Save to scripts/test_<target>.py
│   ├── Run script and report results
│   └── Iterate on user request
│
├── §3. CODIFY MODE
│   ├── Scan scripts/test_*.py for working probes
│   ├── Generate pytest integration tests
│   ├── Save to tests/integration/test_<target>_live.py
│   ├── Create/update conftest.py with shared fixtures
│   ├── Mark tests with @pytest.mark.integration
│   └── Register marker in pytest.ini/pyproject.toml
│
├── §4. FIXTURE PATTERNS
│   ├── Session-scoped API client fixtures
│   ├── Credential loading via vault resolver
│   ├── Skip-if-no-credentials decorator pattern
│   └── Cleanup/teardown for write operations
│
├── §5. SAFETY RAILS
│   ├── Read-only by default (explore)
│   ├── Explicit user confirmation for write operations
│   ├── Timeout limits on HTTP calls (30s default)
│   ├── Never modify application source code
│   └── Never log credentials in output
│
├── §6. OUTPUT CONSTRAINTS (HARD RULES)
│   ├── CAN create/edit: scripts/test_*.py
│   ├── CAN create/edit: tests/integration/**
│   ├── CAN create/edit: tests/conftest.py (integration fixtures only)
│   ├── CAN run: Python scripts via terminal
│   ├── CANNOT modify: src/** (application source)
│   ├── CANNOT modify: docs/plans/** (spec territory)
│   └── CANNOT modify: .cursorrules, rule_registry.md (system files)
│
├── §7. HANDOFF PROTOCOL
│   ├── Explore: Report results + suggest codify
│   └── Codify: Report created tests + run command
│
└── §8. SELF-MAINTENANCE (Mitosis)
    └── Split if >5000 tokens
```

### System Updates Required

| File | Change | Lines Est. |
|:---|:---|:---|
| `.cursorrules` | Add `/test` to recognized shortcuts, routing table, inference triggers, fallback display | ~25 |
| `docs/_ai_system/rule_registry.md` | Add Test Agent to capability table + keywords | ~15 |
| `scripts/install-cue.ts` | Add `agent-test-python.md` to `FILES_TO_OVERWRITE` array | ~2 |
| `scripts/update-cue.ts` | Add `agent-test-python.md` to `FILES_TO_OVERWRITE` array | ~1 |
| `scripts/update-cue.mjs` | Add `agent-test-python.md` to `FILES_TO_OVERWRITE` array | ~1 |
| `.cue/version.json` | Bump 2.6 → 2.7, add `test-agent` feature | ~2 |

---

## 3. Agent Protocol Detail: Explore Mode

### Activation Flow

```
User: /test crm-read --python
  1. Supervisor routes to agent-test-python.md
  2. Agent calls sequentialthinking (mandatory)
  3. Agent parses target: "crm-read"
  4. Agent resolves credentials:
     a. Check env vars (ExternalCRM_API_TOKEN, etc.)
     b. Check .env file
     c. Check .cue/vault/credentials.yaml for "crm" service
     d. Check ~/.cue/vault/credentials.yaml (global fallback)
  5. Agent checks docs/_ai_system/knowledge/ for crm API map
  6. Agent generates scripts/test_crm_read.py
  7. Agent runs the script
  8. Agent reports results (status codes, response data, timing)
  9. Agent asks: "Want to try variations or /test codify crm?"
```

### Generated Script Pattern

```python
#!/usr/bin/env python3
"""Cue Test Agent: Probe crm-read
Generated: 2026-02-26T10:00:00
Target: ExternalCRM API — read case record
"""
import os
import sys
import time
from pathlib import Path

def load_credentials() -> dict[str, str]:
    """Load credentials from env vars or vault."""
    # Credential resolution follows Cue vault priority order
    ...

def probe_crm_read(creds: dict[str, str], case_id: str | None = None) -> None:
    """Probe ExternalCRM read endpoint."""
    ...

if __name__ == "__main__":
    probe_crm_read(load_credentials(), case_id=sys.argv[1] if len(sys.argv) > 1 else None)
```

### Script Requirements
- Self-contained (no imports from application source)
- Loads credentials via vault resolver or env vars
- Includes timing and status reporting
- Has a `if __name__ == "__main__"` guard
- Uses type hints throughout
- Includes docstring with generation metadata

---

## 4. Agent Protocol Detail: Codify Mode

### Activation Flow

```
User: /test codify crm
  1. Supervisor routes to agent-test-python.md
  2. Agent detects "codify" keyword → Codify mode
  3. Agent calls sequentialthinking (mandatory)
  4. Agent scans scripts/test_crm*.py for working probes
  5. Agent reads each script, extracts test cases
  6. Agent generates tests/integration/test_crm_live.py
  7. Agent creates/updates tests/conftest.py with fixtures
  8. Agent registers @pytest.mark.integration marker
  9. Agent reports: "Created N tests. Run: pytest tests/integration/ -m integration"
```

### Generated Test Pattern

```python
"""Integration tests for ExternalCRM API — codified from Cue Test Agent probes."""
import pytest

pytestmark = pytest.mark.integration


class TestCrmConnectivity:
    """Validates ExternalCRM API connectivity and basic operations."""

    def test_authentication(self, crm_client):
        """Verify ExternalCRM authentication succeeds."""
        assert crm_client.is_authenticated

    def test_read_case(self, crm_client, sample_case_id):
        """Verify reading a case record returns expected fields."""
        case = crm_client.get_case(sample_case_id)
        assert case is not None
        assert "CaseNumber" in case
        assert "Subject" in case
```

### Generated Fixture Pattern (conftest.py)

```python
"""Shared fixtures for integration tests — managed by Cue Test Agent."""
import os
import pytest


@pytest.fixture(scope="session")
def crm_credentials():
    """Load ExternalCRM credentials from environment or vault."""
    token = os.getenv("ExternalCRM_API_TOKEN")
    if not token:
        pytest.skip("ExternalCRM credentials not available — set ExternalCRM_API_TOKEN")
    return {"api_token": token, "base_url": os.getenv("ExternalCRM_BASE_URL", "")}


@pytest.fixture(scope="session")
def crm_client(crm_credentials):
    """Create a session-scoped ExternalCRM API client."""
    # Client creation from credentials
    ...
```

### Marker Registration

The agent checks `pyproject.toml` or `pytest.ini` for the `integration` marker. If missing, adds:

```ini
[tool.pytest.ini_options]
markers = [
    "integration: marks tests that require live API access (deselect with '-m \"not integration\"')",
]
```

---

## 5. Routing & Registry Changes (Exact Content)

### A. `.cursorrules` — Section 0.0 (Recognized Shortcuts)

Add `/test` to the recognized shortcuts list:

```
**Recognized shortcuts:** `/spec`, `/code`, `/review`, `/sec`, `/test`, `/install`, `/update`, `/docs-user`, `/docs-dev`, `/roadmap`, `/jira`, `/feedback`, `/tune`
```

### B. `.cursorrules` — Section 2 (Routing Table)

Add new Testing Track section between Security Track and Documentation Track:

```markdown
### ➤ TESTING TRACK

| Shortcut | Agent | Inference Trigger | Output Constraints |
|----------|-------|-------------------|--------------------|
| `/test [target]` | Test Agent (`agent-test-python.md`) | "test api", "probe", "connectivity", "integration test", "explore api" | Can create/run `scripts/test_*.py` and `tests/integration/`. Cannot modify app source. |
| `/test codify [target]` | Test Agent (codify mode) | "codify tests", "formalize tests", "convert to pytest" | Can create/edit `tests/integration/` and `conftest.py`. Cannot modify app source. |
```

### C. `.cursorrules` — Section 4 (Fallback Display)

Add `/test` to the shortcuts display:

```
TESTING:
 /test [target] - Explore/probe a live API
 /test codify [target] - Convert probes to pytest integration tests
```

### D. `rule_registry.md` — Core Engineering Agents Table

Add row to the Core Engineering Agents table:

```markdown
| **Test** | `/test` | Python | Explore APIs, Probe Services, Integration Tests, Codify, Connectivity, Live Testing | `docs/_ai_system/agents/agent-test-python.md` | ✅ Active |
```

### E. `rule_registry.md` — Capability Keywords

Add new Testing Track section:

```markdown
### Testing Track
| Shortcut | Inference Keywords | Agent |
|----------|-------------------|-------|
| `/test` | `test api`, `probe`, `connectivity`, `integration test`, `explore api`, `codify`, `live test` | Test Agent (Python) |
```

### F. `install-cue.ts` — Add to `FILES_TO_OVERWRITE` Array

After the Python agents block (line ~111), add:

```typescript
  // Brain - Agents (Testing)
  { src: 'docs/_ai_system/agents/agent-test-python.md', dest: 'docs/_ai_system/agents/agent-test-python.md' },
```

### G. `update-cue.ts` — Add to `FILES_TO_OVERWRITE` Array

After `agent-review-python.md` entry (line ~62), add:

```typescript
  { src: 'docs/_ai_system/agents/agent-test-python.md', dest: 'docs/_ai_system/agents/agent-test-python.md' },
```

### H. `update-cue.mjs` — Add to `FILES_TO_OVERWRITE` Array

After `agent-review-python.md` entry (line ~31), add:

```javascript
  { src: 'docs/_ai_system/agents/agent-test-python.md', dest: 'docs/_ai_system/agents/agent-test-python.md' },
```

### I. `.cue/version.json` — Version Bump

```json
{
  "version": "2.7",
  "installed": "2025-02-02",
  "updated": "2026-02-26",
  "source": null,
  "features": ["polyglot", "go-expert", "python-expert", "language-detection", "complexity-scoring", "observable-verification", "bailout-plans", "task-decomposition", "milestone-execution", "file-size-enforcement", "incremental-verification", "sequential-thinking-mcp", "dom-css-verification", "plan-mode-lifecycle", "mcp-auto-config", "retry-circuit-breaker", "test-agent"]
}
```

---

## 6. Safety Rails (Detailed)

### Read-Only Default

Explore mode generates scripts that **read** from APIs by default. If the user's target implies a write operation (e.g., "crm-write", "create-case", "update-record"), the agent MUST:

1. Clearly state: "This probe will perform a WRITE operation on [target]. Confirm? (y/n)"
2. Wait for explicit user confirmation before running
3. Prefer staging/sandbox environments when available
4. Include rollback guidance in the output

### Credential Safety

- Credentials are loaded at runtime, never embedded in generated scripts as literals
- Generated scripts use `os.getenv()` or the vault resolver pattern
- Agent output (chat messages) MUST redact any credential values — show only status ("Token loaded: OK" not the token itself)
- Scripts include `# SECURITY: Credentials loaded from environment/vault. Never hardcode.` header comment

### Timeout and Resource Limits

- HTTP requests: 30s timeout by default, configurable via `--timeout` flag
- Script execution: 120s timeout (agent kills the process if exceeded)
- No infinite loops or retry-without-backoff patterns in generated scripts

### Filesystem Sandbox

| Path | Explore Mode | Codify Mode |
|:---|:---|:---|
| `scripts/test_*.py` | Create + Run | Read |
| `tests/integration/**` | No access | Create + Edit |
| `tests/conftest.py` | No access | Create + Edit (integration fixtures section only) |
| `pytest.ini` / `pyproject.toml` | No access | Add marker registration only |
| `src/**` | No access | No access |
| `docs/**` | Read only (knowledge maps) | No access |

---

## 7. Interaction Examples

### Exploratory — Connectivity Check

```
User: /test crm connectivity --python
Agent: [loads vault creds, generates scripts/test_crm_connectivity.py, runs it]
       "✅ Probe results:
        - Auth: OK (token expires in 3600s)
        - ExternalCRM proxy: OK (200, 1.2s)
        - Query test: OK (returned 1 case record)
        
        Script saved to: scripts/test_crm_connectivity.py
        Want to try a specific query, or /test codify crm?"
```

### Exploratory — Specific Record

```
User: /test crm-read SR12345678
Agent: [generates script, runs query]
       "✅ Case SR12345678 found.
        - Subject: 'Network connectivity issue'
        - Status: 'Open'
        - Priority: 'P2'
        - Created: 2026-02-20
        
        Script saved to: scripts/test_crm_read_sr12345678.py"
```

### Codify

```
User: /test codify crm
Agent: [reads scripts/test_crm_*.py, creates tests/integration/test_crm_live.py]
       "✅ Created 3 integration tests with shared conftest fixture.
        
        Files created:
        - tests/integration/test_crm_live.py (3 test cases)
        - tests/conftest.py (updated with crm_client fixture)
        - pyproject.toml (registered 'integration' marker)
        
        Run with: pytest tests/integration/ -m integration"
```

---

## 8. Definition of Done

- [ ] `agent-test-python.md` created with all sections (§0–§8)
- [ ] Explore mode: credential resolution, script generation, execution, result reporting
- [ ] Codify mode: script scanning, pytest generation, conftest fixtures, marker registration
- [ ] Safety rails: read-only default, write confirmation, timeout limits, credential redaction
- [ ] Output constraints: hard rules on filesystem access per mode
- [ ] Sequential thinking gate: mandatory `sequentialthinking` on every activation
- [ ] `.cursorrules` updated: `/test` in shortcuts, routing table, inference triggers, fallback
- [ ] `rule_registry.md` updated: Test Agent in capability table + keywords
- [ ] `install-cue.ts` updated: `agent-test-python.md` in `FILES_TO_OVERWRITE`
- [ ] `update-cue.ts` updated: `agent-test-python.md` in `FILES_TO_OVERWRITE`
- [ ] `update-cue.mjs` updated: `agent-test-python.md` in file list
- [ ] `.cue/version.json` bumped to 2.7 with `test-agent` feature
- [ ] No conflicts with existing agents or shortcuts
- [ ] Agent follows existing Cue agent patterns (role header, triggers table, handoff, mitosis)

---

## 9. Step-by-Step Execution

### Task 1: Create `agent-test-python.md` (~250 lines)

**File:** `docs/_ai_system/agents/agent-test-python.md`

Write the full agent protocol document with these sections:
- Role & Identity header (The Prober, `/test`, orthogonal lifecycle)
- Triggers table (primary + inference)
- §0 Structured Reasoning Gate (mandatory `sequentialthinking`)
- §1 Credential Resolution (vault priority order, API knowledge maps)
- §2 Explore Mode (target parsing, script generation, execution, reporting)
- §3 Codify Mode (script scanning, pytest generation, conftest, markers)
- §4 Fixture Patterns (session-scoped clients, skip-if-no-creds, cleanup)
- §5 Safety Rails (read-only default, write confirmation, timeouts, credential redaction)
- §6 Output Constraints (filesystem sandbox per mode — HARD RULES)
- §7 Handoff Protocol (explore results + codify suggestion, codify results + run command)
- §8 Self-Maintenance / Mitosis (split at 5000 tokens)

**Done when:** File exists, follows Cue agent markdown conventions, all sections present.

### Task 2: Update `.cursorrules` (~25 lines changed)

**File:** `.cursorrules` (in cue repo)

Changes:
1. **Section 0.0** — Add `/test` to recognized shortcuts list
2. **Section 2** — Add new "Testing Track" subsection with routing table entry
3. **Section 4** — Add `/test` shortcuts to fallback display

**Done when:** `/test` is routable by the Supervisor. Syntax matches existing routing table entries.

### Task 3: Update `rule_registry.md` (~15 lines)

**File:** `docs/_ai_system/rule_registry.md`

Changes:
1. Add Test Agent row to Core Engineering Agents table
2. Add Testing Track to Capability Keywords section

**Done when:** Entry appears in both tables with correct file path and keywords.

### Task 4: Update install/update scripts (~4 lines total)

**Files:**
- `scripts/install-cue.ts` — Add `agent-test-python.md` to `FILES_TO_OVERWRITE` after the Python agents block
- `scripts/update-cue.ts` — Add `agent-test-python.md` to `FILES_TO_OVERWRITE` after `agent-review-python.md`
- `scripts/update-cue.mjs` — Same as above

**Done when:** Running `/install` or `/update` would copy the new agent file to target projects.

### Task 5: Bump version (~2 lines)

**File:** `.cue/version.json`

Changes:
- `"version": "2.6"` → `"version": "2.7"`
- Add `"test-agent"` to features array

**Done when:** Version reads 2.7, `test-agent` appears in features.

---

## 10. Cue Decision Trace

> Auto-generated — records the Cue routing and rules active during this spec's creation.

| File | Type | Purpose |
|------|------|---------|
| `.cursorrules` | Supervisor | Routing & language detection |
| `docs/_ai_system/standards/project-profile.md` | Standard | Tech stack & project config |
| `docs/_ai_system/standards/engineering-workflow.md` | Standard | Task decomposition & structured reasoning |
| `docs/_ai_system/rule_registry.md` | Registry | Agent capability lookup |
| `docs/_ai_system/agents/agent-spec-python.md` | Agent | Spec Agent (Python) protocol |
| `docs/plans/active/deploy-agent.md` | Reference | Format reference for new-agent plans |
| `~/.cursor/plans/ade_test_agent_47ec2a5f.plan.md` | Cursor Plan | Architectural input (pre-spec design) |

**Agent:** `agent-spec-python.md`
**Language Context:** PYTHON
**Modifiers:** `--no-jira` (Jira payload generation skipped)

### Coding Phase Rules:
| File | Type | Sections Applied |
|------|------|-----------------|
| `agent-coding-python.md` | Agent | § Required Context, § File Structure |
| `agent-security.md` | Agent | Used as structural pattern for cross-cutting agent |
| `project-profile.md` | Standard | § Vault Architecture, § Cue Operation Mode |
| `engineering-workflow.md` | Standard | § Structured Reasoning Gate, § Task Decomposition |

### File Size Summary:
| File | Lines | Threshold | Status |
|------|-------|-----------|--------|
| `docs/_ai_system/agents/agent-test-python.md` | 402 | N/A (agent protocol doc) | New file |
| `.cursorrules` | ~445 | N/A (supervisor config) | +12 lines |
| `docs/_ai_system/rule_registry.md` | ~225 | N/A (registry doc) | +8 lines |
| `scripts/install-cue.ts` | ~946 | N/A (install script) | +3 lines |
| `scripts/update-cue.ts` | ~296 | N/A (update script) | +1 line |
| `scripts/update-cue.mjs` | ~277 | N/A (update script) | +1 line |
| `.cue/version.json` | 8 | N/A (config) | Version bump |

### Coding Phase Task Log:
| # | Task | Files (lines) | Tests | Status | Notes |
|---|------|---------------|-------|--------|-------|
| 1 | Create agent-test-python.md | agent-test-python.md (402) | [no-test] | Done | Agent protocol doc — not testable code |
| 2 | Update .cursorrules | .cursorrules (+12) | [no-test] | Done | Routing config — verified via grep |
| 3 | Update rule_registry.md | rule_registry.md (+8) | [no-test] | Done | Registry config — verified via grep |
| 4 | Update install/update scripts | install-cue.ts (+3), update-cue.ts (+1), update-cue.mjs (+1) | [no-test] | Done | All 3 scripts updated |
| 5 | Bump version.json | version.json (8) | [no-test] | Done | 2.6 -> 2.7, test-agent feature added |

## Jira Tracking
- **Story:** Pending (payload at `.jira/pending/create-story-test-agent-1741132800.json`)
- **Generated by:** `/jira sync` retroactive scan
