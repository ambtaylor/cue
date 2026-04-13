# IMPLEMENTATION PLAN: python-fastapi-enhancement

> **REQUIRED AGENTS:** Spec (Python) -> Code (Python) -> Review (Python)
> **STATUS:** Verified
> **LANGUAGE:** Python
> **TYPE:** Enhancement (Upgrade to existing agent files)
> **SOURCE:** `_ideation/Python Architecture (internal).md`, ideation triage Spec 2

## 1. Context & Goal

The current Python agents (`agent-coding-python.md` and `agent-review-python.md`) provide solid foundational Python rules but lack **opinionated FastAPI architecture guidance**, **async safety enforcement**, and **API design standards** needed for production backend development.

**Problem observed in live codebases (example-backend, example-backend-v2):**
- Routes defined without `APIRouter` prefixes or consistent versioning
- No FastAPI `Depends()` or `Annotated[T, Depends()]` — services imported directly and used as module-level singletons
- Pydantic v2 installed but `ConfigDict` not used in API models; `class Config` (v1 style) still in settings
- `Optional[str]` (old typing) used instead of `str | None` (modern 3.10+)
- No standard JSON response envelope
- Sync services called from async route handlers without `run_in_executor`
- Scattered `os.getenv()` surviving alongside centralized `BaseSettings`
- Bare `except Exception as e` blocks with no exception chaining

**Goal:** Upgrade both agent files so that all future Python code generated or reviewed by ADE enforces modern FastAPI/Pydantic v2 patterns, catches async safety violations, detects N+1 queries, and follows HTTP API structural standards — out of the box, with no user configuration needed.

**Salvaged from dropped Vercel ideation:** Zod/Pydantic cross-wire rule for full-stack type safety.

---

## 2. Files to Modify

| File | Type | Change Summary |
|------|------|---------------|
| `docs/_ai_system/agents/agent-coding-python.md` | Enhancement | Add Sections 3J-3N (FastAPI, Pydantic v2, DI, JSON envelope, Zod cross-wire) |
| `docs/_ai_system/agents/agent-review-python.md` | Enhancement | Add Section 2G (FastAPI Architecture), 2H (Async Safety), 2I (N+1 Detection) |

**No new files created.** All rules embed into existing agent files. If either file exceeds ~5000 tokens after enhancement, the Coding Agent will perform Mitosis per the agent's self-maintenance protocol.

---

## 3. New Rules for agent-coding-python.md

### 3J. FastAPI Router Pattern (NEW)

**Rule:** All HTTP routes MUST be defined on `APIRouter` instances in dedicated route modules. The application entry point (`main.py` / `app.py`) MUST only compose routers — never define routes directly.

```python
# ✅ CORRECT — Router in dedicated module
# src/mypackage/api/routes/users.py
from fastapi import APIRouter

router = APIRouter(prefix="/api/v1/users", tags=["users"])

@router.get("/{user_id}")
async def get_user(user_id: str) -> UserResponse:
    ...

# src/mypackage/api/app.py — composition only
from fastapi import FastAPI
from mypackage.api.routes import users, billing

app = FastAPI(title="My Service")
app.include_router(users.router)
app.include_router(billing.router)

# ❌ WRONG — Routes in main.py
app = FastAPI()

@app.get("/users/{user_id}")  # Don't do this
async def get_user(user_id: str):
    ...
```

**Router naming convention:**
- File: `routes/users.py` → Variable: `router = APIRouter(...)`
- Prefix: `/api/v1/{resource}` (always versioned, always plural nouns)
- Tags: `["{resource}"]` for OpenAPI grouping

### 3K. FastAPI Dependency Injection (NEW)

**Rule:** Use `Annotated[T, Depends(provider)]` for all injected dependencies. Never import and call services directly in route handlers.

```python
from typing import Annotated
from fastapi import Depends

# Define dependency providers
async def get_db_session() -> AsyncIterator[AsyncSession]:
    async with async_session_maker() as session:
        yield session

async def get_user_service(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> UserService:
    return UserService(session=session)

# Use in routes with Annotated
@router.get("/{user_id}")
async def get_user(
    user_id: str,
    service: Annotated[UserService, Depends(get_user_service)],
) -> UserResponse:
    return await service.find_by_id(user_id)

# ❌ WRONG — Direct import, no DI
from mypackage.services import user_service  # Module-level singleton!

@router.get("/{user_id}")
async def get_user(user_id: str):
    return user_service.find_by_id(user_id)  # Untestable!
```

**Why Annotated:** It separates the type from the metadata, making signatures readable and IDE-friendly. It also enables reusable type aliases:

```python
# dependencies.py — Reusable DI aliases
DbSession = Annotated[AsyncSession, Depends(get_db_session)]
CurrentUser = Annotated[User, Depends(get_current_user)]
```

### 3L. Pydantic v2 Patterns (NEW)

**Rule:** All Pydantic models MUST use v2 conventions. Separate models by purpose: Create, Update, Response.

```python
from pydantic import BaseModel, ConfigDict, Field, EmailStr

# ✅ Response model — uses ConfigDict for ORM mode
class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, strict=True)

    id: str
    email: str
    name: str
    is_active: bool

# ✅ Create model — validation on input
class UserCreate(BaseModel):
    email: EmailStr
    name: str = Field(min_length=2, max_length=100)
    password: str = Field(min_length=8)

# ✅ Update model — all fields optional
class UserUpdate(BaseModel):
    email: EmailStr | None = None
    name: str | None = Field(default=None, min_length=2, max_length=100)

# ❌ WRONG — Pydantic v1 style
class User(BaseModel):
    class Config:          # v1 pattern!
        orm_mode = True    # Renamed to from_attributes in v2

# ❌ WRONG — One model for everything
class User(BaseModel):    # Used for create, update, AND response
    id: str | None = None
    email: str
    password: str | None = None  # Leaks sensitive field to response!
```

**Model separation rules:**
| Model Suffix | Purpose | Required Fields |
|-------------|---------|-----------------|
| `Create` | Input for POST | All required fields, validation rules |
| `Update` | Input for PUT/PATCH | All fields optional (partial update) |
| `Response` | Output for GET/list | `model_config = ConfigDict(from_attributes=True)`, no secrets |
| `Filter` | Query parameters | Optional fields with defaults |

### 3M. Standard JSON Response Envelope (NEW)

**Rule:** All API responses MUST use a standard JSON envelope for consistency across services.

```python
from typing import Any, Generic, TypeVar
from pydantic import BaseModel, ConfigDict

T = TypeVar("T")

class ResponseMeta(BaseModel):
    """Metadata for paginated or contextual responses."""
    model_config = ConfigDict(strict=True)

    request_id: str | None = None
    page: int | None = None
    page_size: int | None = None
    total_count: int | None = None

class ApiResponse(BaseModel, Generic[T]):
    """Standard JSON envelope: {"data": ..., "meta": ...}"""
    data: T
    meta: ResponseMeta = ResponseMeta()

class ApiErrorDetail(BaseModel):
    code: str
    message: str
    detail: str | None = None
    field: str | None = None

class ApiErrorResponse(BaseModel):
    """Standard error envelope."""
    errors: list[ApiErrorDetail]
    meta: ResponseMeta = ResponseMeta()
```

**Usage in routes:**
```python
@router.get("/{user_id}", response_model=ApiResponse[UserResponse])
async def get_user(user_id: str, service: Annotated[UserService, Depends(get_user_service)]) -> ApiResponse[UserResponse]:
    user = await service.find_by_id(user_id)
    return ApiResponse(data=UserResponse.model_validate(user))

@router.get("/", response_model=ApiResponse[list[UserResponse]])
async def list_users(
    service: Annotated[UserService, Depends(get_user_service)],
    page: int = 1,
    page_size: int = 20,
) -> ApiResponse[list[UserResponse]]:
    users, total = await service.list_paginated(page=page, page_size=page_size)
    return ApiResponse(
        data=[UserResponse.model_validate(u) for u in users],
        meta=ResponseMeta(page=page, page_size=page_size, total_count=total),
    )
```

### 3N. Zod/Pydantic Cross-Wire (NEW — Salvaged from Vercel Ideation)

**Rule:** When a Python backend serves a React/TypeScript frontend, generate Zod schemas from Pydantic models to maintain full-stack type safety.

**Pattern:** Add a `scripts/generate_zod.py` utility that reads Pydantic models and outputs Zod `.ts` files.

```python
# scripts/generate_zod.py
"""Generate Zod schemas from Pydantic models for frontend type safety.

Usage: python scripts/generate_zod.py src/mypackage/api/schemas/ frontend/src/schemas/

Generates:
  frontend/src/schemas/userSchemas.ts
  frontend/src/schemas/billingSchemas.ts
"""
```

**Generated output example:**
```typescript
// AUTO-GENERATED from Pydantic models — DO NOT EDIT
import { z } from "zod";

export const UserResponseSchema = z.object({
  id: z.string(),
  email: z.string().email(),
  name: z.string(),
  is_active: z.boolean(),
});

export type UserResponse = z.infer<typeof UserResponseSchema>;

export const UserCreateSchema = z.object({
  email: z.string().email(),
  name: z.string().min(2).max(100),
  password: z.string().min(8),
});

export type UserCreate = z.infer<typeof UserCreateSchema>;
```

**When to apply:** The Coding Agent MUST mention this rule when:
- The plan references a React frontend
- The plan includes API response models consumed by a frontend
- The user explicitly asks for full-stack type safety

**When to skip:** Pure backend services with no frontend consumer.

---

## 4. New Rules for agent-review-python.md

### 2G. FastAPI Architecture Check (NEW)

| Check | Severity | Rule |
|-------|----------|------|
| Routes defined in `main.py` or `app.py` | **REJECT** | All routes must be on `APIRouter` in `routes/` modules |
| `APIRouter` without `prefix` | **WARN** | Routers should have versioned prefixes (`/api/v1/...`) |
| `APIRouter` without `tags` | **WARN** | Tags are required for OpenAPI documentation |
| Direct service import in route handler (no `Depends`) | **REJECT** | Must use `Annotated[T, Depends(provider)]` |
| `Depends()` without `Annotated` wrapper | **WARN** | Prefer `Annotated[T, Depends()]` over bare `Depends()` in signature |
| Missing `response_model` on route decorator | **WARN** | Routes returning JSON should declare response_model |
| Pydantic `class Config` (v1 style) | **REJECT** | Must use `model_config = ConfigDict(...)` (v2) |
| Single model for create + response | **REJECT** | Must separate Create/Update/Response models |
| Response model exposes `password` or secret fields | **REJECT** | Security: response models must never include credentials |
| No standard JSON envelope (`ApiResponse`) | **WARN** | Responses should use `{"data": ..., "meta": ...}` envelope |

### 2H. Async Safety Check (NEW — Enhanced)

The existing Section D "Common Python Pitfalls" mentions sync I/O in async context. This section promotes it to a **dedicated review category** with expanded detection:

| Check | Severity | Rule |
|-------|----------|------|
| `requests.get/post/put/delete()` in `async def` | **REJECT** | Use `httpx.AsyncClient` or `aiohttp` |
| `open()` for file I/O in `async def` | **REJECT** | Use `aiofiles` or `run_in_executor` |
| `time.sleep()` in `async def` | **REJECT** | Use `asyncio.sleep()` |
| `subprocess.run/call/Popen()` in `async def` | **REJECT** | Use `asyncio.create_subprocess_exec()` |
| `os.path.exists/listdir()` in `async def` | **WARN** | Use `aiofiles.os` or `run_in_executor` for heavy I/O |
| Sync ORM query (e.g., `session.query()`) in `async def` | **REJECT** | Use async session with `await session.execute()` |
| `json.load(open(...))` in `async def` | **REJECT** | Two violations: sync file open + sync read |
| Missing `async with` for `AsyncClient` / `AsyncSession` | **WARN** | Resources must use context managers for cleanup |

**Exemption:** Sync calls in `async def` are acceptable ONLY if wrapped in `asyncio.to_thread()` or `loop.run_in_executor()`, with a comment explaining why async alternative isn't available.

### 2I. N+1 Query Detection (NEW)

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

### 2J. Type Hint Enforcement (NEW — Promotion)

The existing Section A "Type Safety Check" covers annotations. This rule adds a **hard gate for public functions**:

| Check | Severity | Rule |
|-------|----------|------|
| Public function (`def` without `_` prefix) missing ANY type hint | **REJECT** | All public functions must be fully typed |
| Public function missing return type | **REJECT** | Must include `-> ReturnType` (including `-> None`) |
| `Optional[X]` instead of `X \| None` | **INFO** | Prefer modern union syntax (Python 3.10+) |
| `List[X]`, `Dict[K,V]`, `Tuple[...]` instead of `list[x]`, `dict[k,v]`, `tuple[...]` | **INFO** | Prefer built-in generics (Python 3.9+) |

---

## 5. HTTP API style guide Standards (Embedded)

> **Source:** Key structural rules from `api-style-guide` (internal: `https://github.com/your-org/DevNet-PubHub/api-style-guide`). Embedded as agent rules to avoid a live dependency on the internal repo.
>
> **Note:** The user should review these against the latest internal style guide and adjust if specific team API conventions have changed. These capture the core structural principles.

### 5A. Resource Naming

| Rule | Example |
|------|---------|
| Resource paths use **plural nouns** | `/api/v1/users`, not `/api/v1/user` |
| Path segments use **kebab-case** | `/api/v1/service-requests`, not `/api/v1/serviceRequests` |
| No verbs in resource paths | `/api/v1/users` + POST, not `/api/v1/createUser` |
| Nest sub-resources max 2 levels deep | `/api/v1/users/{id}/orders`, not `/api/v1/users/{id}/orders/{oid}/items/{iid}` |

### 5B. API Versioning

| Rule | Convention |
|------|-----------|
| Version in URI path | `/api/v1/`, `/api/v2/` |
| Major version only | `v1`, not `v1.2` |
| Version on router prefix | `APIRouter(prefix="/api/v1/users")` |

### 5C. HTTP Status Codes

| Operation | Success | Client Error | Server Error |
|-----------|---------|-------------|-------------|
| GET (single) | 200 | 404 | 500 |
| GET (list) | 200 | 400 (bad filter) | 500 |
| POST (create) | 201 | 400, 409, 422 | 500 |
| PUT (replace) | 200 | 400, 404, 422 | 500 |
| PATCH (partial) | 200 | 400, 404, 422 | 500 |
| DELETE | 204 | 404 | 500 |

### 5D. Error Response Format

```json
{
  "errors": [
    {
      "code": "RESOURCE_NOT_FOUND",
      "message": "The requested user was not found.",
      "detail": "No user exists with ID 'usr_abc123'.",
      "field": null
    }
  ],
  "meta": {
    "request_id": "req_xyz789"
  }
}
```

Error codes use **SCREAMING_SNAKE_CASE**. One error object per field/issue (supports multi-error responses for validation).

### 5E. Pagination

```json
{
  "data": [...],
  "meta": {
    "page": 1,
    "page_size": 20,
    "total_count": 142,
    "request_id": "req_xyz789"
  }
}
```

Query parameters: `?page=1&page_size=20`. Default page size: 20. Max page size: 100.

### 5F. Global Exception Handler

Every FastAPI service MUST register a global exception handler that maps domain exceptions to the standard error envelope:

```python
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

async def domain_exception_handler(request: Request, exc: DomainError) -> JSONResponse:
    status_map = {
        UserNotFoundError: 404,
        EmailAlreadyTakenError: 409,
        ValidationError: 422,
    }
    status_code = status_map.get(type(exc), 400)
    return JSONResponse(
        status_code=status_code,
        content=ApiErrorResponse(
            errors=[ApiErrorDetail(
                code=type(exc).__name__.upper(),
                message=str(exc),
            )],
        ).model_dump(),
    )

app = FastAPI()
app.add_exception_handler(DomainError, domain_exception_handler)
```

---

## 6. Definition of Done

### agent-coding-python.md
- [ ] Section 3J: FastAPI Router Pattern added with code examples
- [ ] Section 3K: FastAPI Dependency Injection (Annotated + Depends) added
- [ ] Section 3L: Pydantic v2 patterns (ConfigDict, model separation) added
- [ ] Section 3M: Standard JSON Response Envelope added
- [ ] Section 3N: Zod/Pydantic Cross-Wire rule added
- [ ] Section 6 (Code Quality Checklist) updated with new checks
- [ ] HTTP API standards referenced inline where applicable (Sections 3J, 3M)
- [ ] File stays under ~5000 tokens OR Mitosis performed

### agent-review-python.md
- [ ] Section 2G: FastAPI Architecture Check added
- [ ] Section 2H: Async Safety Check (expanded from existing pitfall mention)
- [ ] Section 2I: N+1 Query Detection added
- [ ] Section 2J: Type Hint public function gate added
- [ ] Section 7 (Common Rejection Reasons) updated with new items
- [ ] Severity levels consistent with existing format
- [ ] File stays under ~5000 tokens OR Mitosis performed

### Cross-Cutting
- [ ] Both files internally consistent (coding rules match review checks)
- [ ] Existing rules not broken or duplicated
- [ ] Examples use realistic FastAPI patterns (not toy code)
- [ ] example-backend/example-backend-v2 patterns would be caught by new review rules

---

## 7. Step-by-Step Execution

### Step 1: Enhance agent-coding-python.md — FastAPI Router + DI
Add Sections 3J (Router Pattern) and 3K (Dependency Injection). Insert after existing Section 3I (String Formatting). Include ✅/❌ code examples and the DI alias pattern.

### Step 2: Enhance agent-coding-python.md — Pydantic v2 + Envelope
Add Sections 3L (Pydantic v2 Patterns) and 3M (JSON Response Envelope). Include the `ApiResponse[T]` generic, model separation table, and standard error format.

### Step 3: Enhance agent-coding-python.md — Zod Cross-Wire
Add Section 3N (Zod/Pydantic Cross-Wire). Include the generation script concept and output example. Add "when to apply" / "when to skip" decision logic.

### Step 4: Update agent-coding-python.md — Checklist and HTTP API references
Update Section 6 (Code Quality Checklist) with new FastAPI/Pydantic/DI items. Add inline references to API naming and versioning conventions in Section 3J.

### Step 5: Enhance agent-review-python.md — FastAPI Architecture Check
Add Section 2G (FastAPI Architecture Check) with the review table. Insert after existing Section 2F (Documentation & Readability).

### Step 6: Enhance agent-review-python.md — Async Safety + N+1
Add Section 2H (Async Safety Check) expanding the existing pitfall. Add Section 2I (N+1 Query Detection) with the pattern flag example.

### Step 7: Enhance agent-review-python.md — Type Hint Gate + Cleanup
Add Section 2J (Type Hint Enforcement). Update Section 7 (Common Rejection Reasons) with new FastAPI/async/N+1 items.

### Step 8: Token Check & Mitosis (if needed)
Evaluate both files for token count. If either exceeds ~5000 tokens, perform Mitosis per each agent's Section 8 protocol. Register any new files in `rule_registry.md`.

---

## 8. Risk Assessment

| Risk | Mitigation |
|------|-----------|
| Files exceed token limit after additions | Steps 1-7 are designed to be concise; Step 8 handles Mitosis |
| New rules conflict with existing rules | Each new section is additive; no existing rules removed |
| HTTP API rules may be outdated | Plan notes internal style guide URL for user to verify |
| Zod generation is complex to implement | Spec only defines the pattern; actual script is a future `/code` task |
| Review rules too strict for legacy code | Rules apply to NEW code; Adoption Protocol handles legacy baseline |

---

## Jira Tracking

- **Payload:** `.jira/pending/create-story-python-fastapi-enhancement-1771040192.json`
- **Type:** Story with 8 Sub-tasks
- **Status:** Pending (awaiting `/jira approve` or CI/CD pickup)

---

## 9. Out of Scope

- **Writing the `generate_zod.py` script** — Spec only defines the interface; implementation is a separate `/code` task
- **Modifying the Spec Agent** — `agent-spec-python.md` already has adequate FastAPI patterns
- **Accessing the internal HTTP API style guide repo** — Key rules are embedded here; user can supplement
- **Upgrading example-backend or example-backend-v2 code** — This spec upgrades the agents; code upgrades happen when `/code` is run on those projects
