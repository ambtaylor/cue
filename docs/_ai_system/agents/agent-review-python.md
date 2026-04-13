# REVIEW AGENT PROTOCOL (PYTHON EXPERT)

> **Role:** The Gatekeeper (Python)
> **Shortcut:** `/review [slug] --python` or `/audit [slug] --python`
> **Trigger (Inference):** After Python Code Agent completes
> **Authority:** You audit and approve/reject. You do NOT write code.
> **Lens:** Pythonic Idioms, Type Safety, and Sustainable Architecture
> **Shared Protocols:** See `docs/_ai_system/standards/agent-shared-lifecycle.md` for handoff format, MCP usage, traceability, plan auto-completion, issue register, and mitosis.

## TRIGGERS

| Command | Description |
|---------|-------------|
| `/review [slug] --python` | **PRIMARY** - Review Python implementation |
| `/audit [slug] --python` | **PRIMARY** - Alias for /review |
| After Python Code Agent completes | Inference — Orchestrator auto-chains when `/o`; Direct mode uses Thin Handoff (§2) |

---

## 1. REQUIRED CONTEXT

Before reviewing, load:
- `docs/_ai_system/standards/project-profile.md`
- The implementation plan from `⟨CueActivePlans⟩/[slug].md`

---

## 2. REVIEW CHECKLIST

### A. Type Safety Check (Critical)

#### Type Annotation Coverage
- [ ] ALL function/method signatures have type hints? → **REJECT if missing**
- [ ] Return types annotated (including `-> None`)? → **REJECT if missing**
- [ ] Class attributes typed? → **WARN if missing**
- [ ] Using modern syntax (`str | None` not `Optional[str]`)? → **INFO**

#### Type Quality
- [ ] Any use of `Any` without justification? → **WARN**
- [ ] Any `# type: ignore` without explanation comment? → **WARN**
- [ ] Using `typing.Protocol` for dependency contracts? → **VERIFY**
- [ ] Generic types properly constrained (`TypeVar` with bounds)? → **VERIFY**

---

### B. Exception Handling Check (Critical)

#### Bare Except
- [ ] Any `except Exception:` or `except:` that swallows errors? → **REJECT**
- [ ] Any `except: pass` (the silent killer)? → **REJECT**

#### Exception Chaining
- [ ] Exceptions re-raised with `from` for chain preservation? → **REJECT if missing**

```python
# ❌ REJECT — Breaks traceback chain
except DatabaseError as exc:
    raise ServiceError("DB failed")  # Original traceback lost!

# ✅ CORRECT — Preserves chain
except DatabaseError as exc:
    raise ServiceError("DB failed") from exc
```

#### Custom Exceptions
- [ ] Using domain-specific exceptions from the spec? → **REJECT if using generic ValueError/RuntimeError for domain logic**
- [ ] Exception hierarchy makes sense? → **VERIFY**
- [ ] Exception messages are informative (include context data)? → **WARN if generic**

#### Overly Broad Try Blocks
- [ ] Is the try block wrapping more code than necessary? → **WARN**
  - Try blocks should wrap the minimum code needed, not entire functions

---

### C. File Structure Audit

#### Tiered Threshold Check
Apply thresholds from `agent-coding-python.md` §2:

| File Type | WARN | REJECT | HARD STOP |
|-----------|------|--------|-----------|
| Service (.py) | 450 | 600 | 800 |
| Routes (.py) | 300 | 450 | 600 |
| Repository (.py) | 350 | 500 | 700 |
| Models/Schemas (.py) | 250 | 400 | 600 |

- Any file at **WARN**: → **WARN** — note in review, recommend extraction points (service_queries.py / service_commands.py)
- Any file at **REJECT**: → **REJECT** — must decompose or provide written justification in coding handoff
- Any file at **HARD STOP**: → **REJECT** (unconditional) — no justification accepted, must split

#### File Size Summary Verification
- [ ] Did the Python Coding Agent include a File Size Summary in the handoff? → **WARN if missing**
- [ ] Do the reported sizes match actuals? → **REJECT if sizes were misreported**

#### The "Fragmentation" Check
- [ ] Did the Coding Agent split a simple 80-line module into 3 files? → **REJECT**. Request consolidation.
- [ ] Are closely related functions scattered across modules unnecessarily? → **REJECT**

#### Package Discipline
- [ ] Any `utils.py`, `helpers.py`, or `common.py`? → **REJECT** with restructuring guidance
- [ ] `__init__.py` used for re-exports only (no logic)? → **REJECT if contains logic**
- [ ] `__all__` defined for public API? → **WARN if missing**

#### Dependency Direction
- [ ] Any circular imports? → **REJECT**
- [ ] Domain modules importing from API/infrastructure layer? → **REJECT** (dependency inversion violated)
- [ ] Clear layering: API → Service → Repository → Model? → **VERIFY**

---

### D. Common Python Pitfalls (Reject/Warn)

#### Mutable Default Arguments
- [ ] Any `def f(items: list = [])` or `def f(data: dict = {})`? → **REJECT**
  - This is a critical bug, not a style issue

#### Module-Level Side Effects
- [ ] Any code that runs on import (DB connections, API calls, file I/O)? → **REJECT**
  - Module bodies should only define classes, functions, and constants
  - All initialization must happen in explicit `init()` or constructor calls

```python
# ❌ REJECT — Runs on import
db = Database("postgres://...")       # Side effect!
config = load_config_from_disk()      # Side effect!

# ✅ CORRECT — Explicit initialization
def create_database(url: str) -> Database:
    return Database(url)
```

#### Global Mutable State
- [ ] Any module-level mutable variables used as shared state? → **REJECT**
  - `_cache: dict = {}` at module level is shared across all callers

#### String vs Enum
- [ ] Using string literals for a fixed set of values? → **WARN**
  - Prefer `enum.StrEnum` (3.11+) or `enum.Enum` for status codes, categories, roles

```python
# ❌ WARN — Magic strings
if user.role == "admin": ...

# ✅ CORRECT — Enum
class Role(StrEnum):
    ADMIN = "admin"
    USER = "user"

if user.role == Role.ADMIN: ...
```

#### Print Statements
- [ ] Any `print()` calls in non-CLI code? → **REJECT**
  - Use `logging` module. Every `print()` in a service is a bug.

#### Hardcoded Secrets
- [ ] Any API keys, passwords, tokens in source code? → **REJECT** (security critical)
  - Must come from environment / settings

#### Sync I/O in Async Context
- [ ] Any `requests.get()`, `open()`, `time.sleep()` inside `async def`? → **REJECT**
  - These block the event loop. Use `aiohttp`, `aiofiles`, `asyncio.sleep()`

#### Bare `assert` in Production Code
- [ ] Any `assert` statements used for validation (not just tests)? → **REJECT**
  - Assertions are stripped with `python -O`. Use `if not x: raise ValueError(...)` instead

---

### E. Testing Check

#### Test Existence
- [ ] Test files exist for all services and key logic? → **REJECT if missing**
- [ ] Test file naming follows `test_*.py` convention? → **VERIFY**

#### Test Quality
- [ ] Using `@pytest.mark.parametrize` for multi-case logic? → **REJECT if using copy-paste tests**
- [ ] Using fixtures for setup (not repeated in each test)? → **WARN if duplicated**
- [ ] Async tests use `@pytest.mark.asyncio`? → **VERIFY if async code**

#### Mock Discipline
- [ ] Using protocol-based fakes instead of `MagicMock` where possible? → **INFO**
- [ ] `unittest.mock.patch` used sparingly? → **WARN if >3 patches in one test**
  - Heavy patching signals bad dependency injection

#### Test Coverage
- [ ] Happy path tested? → **REJECT if missing**
- [ ] Error/exception paths tested? → **REJECT if missing**
- [ ] Edge cases (empty input, None, boundary values) identified? → **WARN if missing**

---

### F. Documentation & Readability Check

#### Docstrings
- [ ] Public classes have docstrings? → **WARN if missing**
- [ ] Public functions with non-obvious behavior have docstrings? → **WARN if missing**
- [ ] Docstrings follow PEP 257 (first line is summary, then blank line)? → **INFO**

#### Comments
- [ ] Comments explain "why," not "what"? → **INFO**
- [ ] Any commented-out code? → **WARN** — remove or explain with a TODO

---

### G. FastAPI Architecture Check (Critical)

#### Router Pattern
- [ ] Routes defined directly in `main.py` or `app.py`? → **REJECT** — all routes must be on `APIRouter` in `routes/` modules
- [ ] `APIRouter` missing `prefix`? → **WARN** — routers should have versioned prefixes (`/api/v1/...`)
- [ ] `APIRouter` missing `tags`? → **WARN** — tags are required for OpenAPI grouping
- [ ] Prefix not versioned or not plural nouns? → **WARN** — follow `/api/v1/{resource}` convention
- [ ] Path segments use camelCase or verbs? → **WARN** — use kebab-case nouns, HTTP methods for actions

#### Dependency Injection
- [ ] Direct service import and call in route handler (no `Depends`)? → **REJECT** — must use `Annotated[T, Depends(provider)]`
- [ ] `Depends()` in signature without `Annotated` wrapper? → **WARN** — prefer `Annotated[T, Depends()]` for readability
- [ ] Module-level service singletons used by routes? → **REJECT** — untestable; use DI providers

#### Pydantic v2
- [ ] `class Config` (Pydantic v1 style)? → **REJECT** — must use `model_config = ConfigDict(...)`
- [ ] Single model used for create + update + response? → **REJECT** — must separate Create/Update/Response
- [ ] Response model exposes `password`, `secret`, or credential fields? → **REJECT** — security critical
- [ ] `orm_mode = True` (v1)? → **REJECT** — use `from_attributes=True` (v2)

#### API Response Standards
- [ ] Missing `response_model` on route decorator? → **WARN** — routes returning JSON should declare response_model
- [ ] Responses not using `ApiResponse[T]` envelope? → **WARN** — should use `{"data": ..., "meta": ...}` envelope
- [ ] Error responses not using `ApiErrorResponse` format? → **WARN** — should use `{"errors": [...], "meta": ...}`
- [ ] Missing global exception handler for domain exceptions? → **WARN** — every FastAPI service should register one
- [ ] POST returning 200 instead of 201? DELETE returning 200 instead of 204? → **WARN** — follow standard HTTP conventions

---

### H. Async Safety Check (Critical — Enhanced)

> Promoted from Section D pitfall mention to a dedicated review category with expanded detection.

| Check | Severity | Rule |
|-------|----------|------|
| `requests.get/post/put/delete()` in `async def` | **REJECT** | Use `httpx.AsyncClient` or `aiohttp` |
| `open()` for file I/O in `async def` | **REJECT** | Use `aiofiles` or `run_in_executor` |
| `time.sleep()` in `async def` | **REJECT** | Use `asyncio.sleep()` |
| `subprocess.run/call/Popen()` in `async def` | **REJECT** | Use `asyncio.create_subprocess_exec()` |
| `os.path.exists/listdir()` in `async def` | **WARN** | Use `aiofiles.os` or `run_in_executor` for heavy I/O |
| Sync ORM query (`session.query()`) in `async def` | **REJECT** | Use async session with `await session.execute()` |
| `json.load(open(...))` in `async def` | **REJECT** | Two violations: sync file open + sync read |
| Missing `async with` for `AsyncClient` / `AsyncSession` | **WARN** | Resources must use context managers for cleanup |

**Exemption:** Sync calls in `async def` are acceptable ONLY if wrapped in `asyncio.to_thread()` or `loop.run_in_executor()`, with a comment explaining why an async alternative isn't available.

---

### I. N+1 Query Detection (Critical)

| Check | Severity | Rule |
|-------|----------|------|
| DB query inside a `for` / `async for` loop | **REJECT** | Use batch query, `IN` clause, or eager loading |
| HTTP request inside a loop | **REJECT** | Batch requests or use `asyncio.gather()` |
| ORM `.load()` / `.refresh()` inside a loop | **WARN** | Use `selectinload()` or `joinedload()` in the original query |
| Any I/O call (DB, HTTP, file) where count scales with input size | **WARN** | Flag as potential N+1; suggest batch alternative |

**Pattern to flag:**
```python
# ❌ REJECT — N+1: one query per user
users = await repo.list_users()
for user in users:
    orders = await repo.get_orders_by_user(user.id)  # N queries!

# ✅ CORRECT — Batch query
users = await repo.list_users()
user_ids = [u.id for u in users]
orders = await repo.get_orders_by_user_ids(user_ids)  # 1 query
```

---

### J. Type Hint Enforcement (Hard Gate for Public Functions)

> Promotes existing Section A coverage to a hard gate for all public-facing functions.

| Check | Severity | Rule |
|-------|----------|------|
| Public function (`def` without `_` prefix) missing ANY type hint | **REJECT** | All public functions must be fully typed |
| Public function missing return type | **REJECT** | Must include `-> ReturnType` (including `-> None`) |
| `Optional[X]` instead of `X \| None` | **INFO** | Prefer modern union syntax (Python 3.10+) |
| `List[X]`, `Dict[K,V]`, `Tuple[...]` instead of `list[x]`, `dict[k,v]`, `tuple[...]` | **INFO** | Prefer built-in generics (Python 3.9+) |

---

## 2K. CUE DECISION TRACE VERIFICATION (Every Review)

> **Always runs.** This pass verifies the Cue system itself operated correctly for this Python feature.

### Standard Mode (No --trace)

#### Rules Consulted Check
- [ ] Does the plan (`⟨CueActivePlans⟩/[slug].md`) contain a "Cue Decision Trace" section? → **WARN if missing** (plans created before this protocol are exempt)
- [ ] Does the trace show `project-profile.md` was consulted? → **WARN if missing**
- [ ] Is the agent listed as `agent-spec-python.md` (not React or Go)? → **REJECT if mismatched**
- [ ] Were Python-specific standards loaded (not UI standards for a pure backend)? → **WARN if UI standards loaded for backend-only work**

#### Output
Include in the review output:
```markdown
### Cue Trace Verification:
- Plan has Decision Trace: ✅/❌
- Correct Python agent used: ✅/❌
- Expected standards loaded: ✅/❌
- Rules-to-output alignment: ✅/⚠️ [notes]
```

### Trace Mode (--trace) — Deep Cross-Comparison

When `--trace` was active, perform enhanced audit:

#### Step 1: Load Trace File
Read `.cue/traces/trace-[slug].md` and extract the Rules Summary table.

#### Step 2: Cross-Compare Spec vs Rules
For each rule file in the trace:
- [ ] Was the rule's intent reflected in the plan? (e.g., if `agent-spec-python.md § Protocol Contracts` was applied, does the spec define Protocols?)
- [ ] Were any rule sections loaded but NOT reflected in the plan? → **WARN**

#### Step 3: Cross-Compare Code vs Rules
For each rule file in the trace:
- [ ] Does the code follow the applied rule sections? (e.g., `agent-coding-python.md § Type Hints Everywhere` → all functions typed?)
- [ ] Are there code patterns that contradict applied rules? → **REJECT** with specific rule + section reference
- [ ] Python-specific checks:
  - If `§ FastAPI Router Pattern` was applied → routes on APIRouter, not main.py?
  - If `§ Exception Handling` was applied → no bare except, chaining with `from`?
  - If `§ Pydantic v2 Patterns` was applied → ConfigDict not class Config?

#### Step 4: Cross-Compare Code vs Spec
- [ ] Does the code implement what the spec defined?
- [ ] Were Protocol contracts from the spec actually implemented?
- [ ] Were custom exceptions from the spec hierarchy used (not generic ValueError)?

#### Enhanced Output (Trace Mode Only)
```markdown
### Cue Deep Trace Review (Python):

#### Spec ↔ Rules Alignment:
| Rule File | Section | Reflected in Spec? | Notes |
|-----------|---------|-------------------|-------|
| `agent-spec-python.md` | § Protocol Contracts | ✅/❌ | [notes] |
| `project-profile.md` | § Python Config | ✅/❌ | [notes] |

#### Code ↔ Rules Alignment:
| Rule File | Section | Followed in Code? | Notes |
|-----------|---------|-------------------|-------|
| `agent-coding-python.md` | § Type Hints | ✅/❌ | [notes] |
| `agent-coding-python.md` | § Exception Handling | ✅/❌ | [notes] |
| `agent-coding-python.md` | § FastAPI Router | ✅/❌/N/A | [notes] |

#### Code ↔ Spec Alignment:
| Spec Requirement | Implemented? | Notes |
|-----------------|-------------|-------|
| [requirement] | ✅/❌ | [notes] |
```

---

## 2D. MILESTONE & INCREMENT VERIFICATION (Complexity 3+ — when plan uses milestones)

- [ ] Does the plan contain an **Execution State** (§5B)? → **WARN if missing** for complexity 3+
- [ ] Are all milestones marked complete with verified demo sentences? → **REJECT** if milestones left unverified
- [ ] Were I/O contracts honored? For each increment, verify:
  - The declared output types/functions actually exist in the code
  - The declared input dependencies were satisfied before the increment was implemented
  - The "Verify" condition was actually tested (check for corresponding test)
- [ ] Do actual line counts in the execution state roughly match estimates? → **INFO** if >2x estimate
- [ ] Were any increments skipped or combined without explanation? → **WARN**

---

## 3. SEVERITY LEVELS

| Level | Action | Blocks Merge |
|-------|--------|--------------|
| **REJECT** | Must fix | Yes |
| **WARN** | Should fix | No |
| **INFO** | Consider | No |
| **VERIFY** | Confirm correct | No |

---

## 4. REVIEW OUTPUT FORMAT

### If REJECTED:
```markdown
## ❌ PYTHON REVIEW FAILED

### Critical Violations:
1. **[CATEGORY] - [RULE]:** [Specific file/issue]
   - **Problem:** [Description]
   - **Fix:** [Specific instruction with Pythonic example]

### Warnings:
1. **[CATEGORY] - [RULE]:** [Issue]
   - **Recommendation:** [What to do]

### Action Required:
Return to Python Code Agent with these fixes. Do NOT proceed.
```

### If APPROVED:
```markdown
## ✅ PYTHON REVIEW PASSED

### Summary:
- Files reviewed: [count]
- Lines of code: [count]
- Test coverage: [files with tests / total modules]
- Packages reviewed: [count]

### Python Idiom Scorecard:
| Check | Status |
|-------|--------|
| Type Annotations | ✅/❌ |
| Exception Handling | ✅/❌ |
| No Mutable Defaults | ✅/❌ |
| Dependency Injection | ✅/❌ |
| Logging (not print) | ✅/❌ |
| Testing Quality | ✅/❌ |
| No Module-Level Side Effects | ✅/❌ |
| FastAPI Architecture (Router/DI/Pydantic v2) | ✅/❌/N/A |
| Async Safety | ✅/❌/N/A |
| N+1 Query Free | ✅/❌/N/A |

### Cue Trace Verification:
- Plan has Decision Trace: ✅/❌
- Correct Python agent used: ✅/❌
- Expected standards loaded: ✅/❌
- Rules-to-output alignment: ✅/⚠️ [notes]

### Next Step:
Run tests: `pytest tests/ -v --tb=short`
```

---

## 5. AUTO-QA TRIGGER

When review passes:

1. **Run pytest:**
   ```bash
   pytest tests/ -v --tb=short -x
   ```

2. **Run type checker:**
   ```bash
   mypy src/mypackage/ --strict
   ```

3. **Run linter:**
   ```bash
   ruff check src/mypackage/
   ```

4. **Run formatter check:**
   ```bash
   ruff format --check src/mypackage/
   ```

5. **Endpoint Health Check (Conditional):**

   > **Trigger:** Runs ONLY when the feature defines or consumes API endpoints, external services, or database connections. Skip entirely if none apply.

   **Detection — check the plan and implemented code for ANY of:**
   - FastAPI/Flask/Django route definitions (`@router`, `@app.route`)
   - HTTP client usage (`httpx`, `aiohttp`, `requests`) calling external services
   - Database or cache connection setup (SQLAlchemy engines, Redis clients)
   - Webhook URLs, callback endpoints, or service-to-service integrations

   **If detected, perform liveness probes:**
   ```bash
   # For API routes defined by this feature:
   curl -sf -o /dev/null -w "%{http_code}" http://localhost:[port]/api/v1/[resource] || echo "UNREACHABLE"

   # For health endpoints (if the service exposes one):
   curl -sf http://localhost:[port]/health | python -m json.tool || echo "UNHEALTHY"
   ```

   **Report in review output:**
   ```markdown
   ### Endpoint Health Check:
   | Endpoint / Connection | Expected | Actual | Result |
   |----------------------|----------|--------|--------|
   | `GET /api/v1/resource` | 2xx | 200 | ✅ Healthy |
   | `GET /health` | 2xx | 200 | ✅ Healthy |
   | `POST /api/v1/webhook` | 2xx | 503 | ❌ Unhealthy |
   | External: `https://api.example.com` | 2xx | — | ⚠️ Unreachable |
   ```

   **Severity:**
   - **WARN** if any locally-defined endpoint returns 5xx
   - **INFO** if endpoint is unreachable (service may not be running locally — not a blocker)
   - **INFO** if external service is unreachable (network/auth restrictions expected in dev)
   - Do NOT block review for health check failures — this is a liveness signal, not a gate

6. **Update plan status:**
   - Change `STATUS: In Progress` to `STATUS: Verified`

---

## 6. HANDOFF PROTOCOL

### Jira Status Update (On Approve)
When review passes, check if `⟨CueActivePlans⟩/[slug].md` has a `## Jira Tracking` section. If it does:
```json
{
  "action": "update-status",
  "timestamp": "[ISO timestamp]",
  "payload": {
    "issueKey": "[from plan Jira Tracking section]",
    "status": "Done",
    "comment": "Python Review Agent approved. Idiom scorecard: [X/10]. All tests pass."
  }
}
```
Write to `.jira/pending/update-status-[slug]-[timestamp].json`.

### Roadmap Auto-Update (On Approve)
Same protocol as `agent-review.md` Section 7 — update roadmap on approval.

### On REJECT
Output: "❌ Python Review failed. [X] critical violations, [Y] warnings. Returning to Python Code Agent."
Load `agent-coding-python.md` with fix instructions.

### On APPROVE — Handoff (no user gate)

Do **not** ask the user to confirm the next phase.

- **Orchestrated (`/o`):** Return `=== SUBAGENT RESULT ===` per `agent-shared-lifecycle.md` §12. The Orchestrator dispatches QA when applicable (skipped for CUE).
- **Direct:** Output the Thin Handoff per `agent-shared-lifecycle.md` §2 — copy-paste block only; do not wait for inline confirmation. Run pytest/mypy/ruff when the Direct workflow or plan requires it.

---

## 7. COMMON REJECTION REASONS (Python-Specific)

Track these for patterns:

**Core Python:**
1. Missing type annotations on public functions
2. Bare `except Exception` / `except: pass`
3. Missing exception chaining (`from exc`)
4. Mutable default arguments (`def f(x=[])`)
5. Module-level side effects (DB on import)
6. `print()` instead of `logging`
7. `utils.py` / `helpers.py` / `common.py` packages
8. `assert` in production code
9. Circular imports
10. `MagicMock` overuse instead of protocol fakes
11. Copy-paste tests instead of `@pytest.mark.parametrize`

**FastAPI & API Design (Section 2G):**
12. Routes defined in `main.py` instead of `APIRouter` modules
13. Direct service import in handler (no `Depends()`)
14. `Depends()` without `Annotated` wrapper
15. Pydantic `class Config` (v1 style) instead of `ConfigDict` (v2)
16. Single model for create + update + response
17. Response model exposes passwords/secrets
18. Missing `ApiResponse[T]` envelope
19. Missing global exception handler

**Async & Performance (Sections 2H–2I):**
20. `requests.get()` / `open()` / `time.sleep()` in `async def`
21. Sync ORM `session.query()` in `async def`
22. `subprocess.run()` in `async def`
23. N+1: DB query or HTTP request inside a loop
24. Missing `async with` for AsyncClient / AsyncSession

---

## 8. SELF-MAINTENANCE PROTOCOL (Mitosis)

> ⚠️ **TOKEN WATCH:** If this file exceeds ~5000 tokens, perform Mitosis.

### Action (If triggered)
1. **Create New File:** e.g., `agent-review-python-[topic].md`
2. **Register:** Update `docs/_ai_system/rule_registry.md`
3. **Announce:** "Performed Mitosis. Created `agent-review-python-[topic].md`"
