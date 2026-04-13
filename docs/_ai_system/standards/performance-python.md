# Python Performance Standard

> **Applies To:** Python / FastAPI / Backend services
> **Referenced By:** `agent-coding-python.md`, `agent-review-python.md`, `cue-python-performance.mdc`
> **Purpose:** Prevent performance degradation in Python services with hard gates for async discipline, memory management, database efficiency, response time targets, and profiling practices.

---

## 1. Async I/O Discipline

**Never Block the Event Loop:** In async FastAPI handlers, ALL I/O operations MUST be awaited. Never call synchronous blocking functions (file I/O, `requests.get()`, `time.sleep()`) inside `async def` handlers.

| Blocking Call | Async Replacement |
|---------------|-------------------|
| `requests.get()` | `httpx.AsyncClient.get()` |
| `time.sleep(n)` | `asyncio.sleep(n)` |
| `open().read()` | `aiofiles.open()` |
| `subprocess.run()` | `asyncio.create_subprocess_exec()` |
| Sync DB driver | Async driver (`asyncpg`, `motor`, `aioredis`) |

**Concurrent Independent I/O:** When a handler needs results from multiple independent services, use `asyncio.gather()` or `asyncio.TaskGroup` instead of sequential awaits.

```python
# BAD — sequential, total time = sum of all calls
result_a = await service_a.fetch()
result_b = await service_b.fetch()
result_c = await service_c.fetch()

# GOOD — concurrent, total time = max of all calls
result_a, result_b, result_c = await asyncio.gather(
    service_a.fetch(),
    service_b.fetch(),
    service_c.fetch(),
)
```

**Timeout Discipline:** Every outbound HTTP call and database query MUST have an explicit timeout. Never rely on library defaults for production services.

```python
async with httpx.AsyncClient(timeout=httpx.Timeout(10.0)) as client:
    response = await client.get(url)
```

---

## 2. Connection & Resource Management

**Connection Pooling:** Database connections and HTTP clients MUST be pooled at the application level, not created per-request. Use FastAPI lifespan events for pool lifecycle.

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.http_client = httpx.AsyncClient(limits=httpx.Limits(max_connections=20))
    app.state.db_pool = await asyncpg.create_pool(dsn, min_size=5, max_size=20)
    yield
    await app.state.http_client.aclose()
    await app.state.db_pool.close()
```

**Context Manager Discipline:** Resources that need cleanup (files, DB connections, HTTP sessions, temp directories) MUST use `async with` or `with` to guarantee cleanup on both success and exception paths.

**Connection Leak Prevention:** Never open a connection in a `try` block with cleanup in a separate `finally` outside a context manager. Prefer `async with` which handles cleanup automatically.

---

## 3. Memory Management

**Generator/Iterator for Large Data:** When processing large result sets (>1000 rows, large files, paginated API responses), use generators or async generators instead of loading everything into memory.

```python
# BAD — loads all rows into memory
rows = await db.fetch("SELECT * FROM large_table")
for row in rows:
    process(row)

# GOOD — streams rows
async for row in db.cursor("SELECT * FROM large_table"):
    process(row)
```

**Response Streaming:** For endpoints returning large payloads (reports, exports, file downloads), use `StreamingResponse` instead of building the full response in memory.

```python
from fastapi.responses import StreamingResponse

async def generate_csv():
    yield "header1,header2\n"
    async for row in db.cursor(query):
        yield f"{row['col1']},{row['col2']}\n"

@router.get("/export")
async def export_data():
    return StreamingResponse(generate_csv(), media_type="text/csv")
```

**Avoid Accumulator Anti-Pattern:** Never append to a growing list inside a loop when the list could be unbounded. Set explicit size limits or use streaming.

**Caching with Bounds:** In-memory caches (LRU, TTL) MUST have explicit size limits. Unbounded `dict` caches grow without limit and cause OOM under load.

```python
from functools import lru_cache

@lru_cache(maxsize=256)
def expensive_computation(key: str) -> Result:
    ...
```

---

## 4. Database Query Efficiency

**N+1 Query Prevention:** Fetching a list of parent objects and then issuing one query per parent to get children is prohibited. Use JOINs, subqueries, or batch fetching (`WHERE id IN (...)`).

**Query Parameterization:** All queries MUST use parameterized queries. Never construct SQL via string concatenation or f-strings with user input.

**Index Awareness:** Queries filtering or sorting on columns that appear in `WHERE`, `ORDER BY`, or `JOIN ON` clauses should have corresponding database indexes. The Spec Agent documents expected query patterns; the Review Agent verifies index coverage.

**Pagination:** Endpoints returning lists MUST support pagination (offset/limit or cursor-based). Never return unbounded result sets.

---

## 5. Response Time Targets

| Endpoint Type | Target p95 | Hard Limit |
|---------------|-----------|------------|
| Health check / readiness | <50ms | 200ms |
| Simple CRUD (single table) | <100ms | 500ms |
| Aggregation / multi-join | <500ms | 2000ms |
| External service proxy | <1000ms | 5000ms |
| Background task trigger | <200ms (enqueue only) | 1000ms |

Endpoints exceeding the hard limit MUST be profiled and optimized or converted to async task patterns (return 202 + poll/webhook).

---

## 6. Startup & Shutdown

**Startup Optimization:** Application startup MUST NOT block on operations that can be deferred. Pre-warm only critical connections (DB pool, primary HTTP client). Defer secondary initialization (cache warming, schema validation) to background tasks after the server is accepting requests.

**Graceful Shutdown:** On SIGTERM, the application MUST:
1. Stop accepting new requests
2. Complete in-flight requests (with a timeout, e.g., 30s)
3. Close connection pools and HTTP clients
4. Exit cleanly

---

## 7. Profiling & Observability

**Structured Logging for Performance:** Log request duration, query count, and external call count for every request. Use middleware to instrument automatically.

```python
@app.middleware("http")
async def timing_middleware(request: Request, call_next):
    start = time.monotonic()
    response = await call_next(request)
    duration_ms = (time.monotonic() - start) * 1000
    logger.info("request_complete", path=request.url.path, duration_ms=round(duration_ms, 1))
    return response
```

**Slow Query Detection:** Log queries exceeding 100ms with the query text (parameterized, not with values) and execution time.

**Dependency Health:** Monitor response times from external dependencies. Alert when a dependency's p95 response time doubles from baseline.

---

## 8. Enforcement

| Rule | Enforced By | Severity |
|------|-------------|----------|
| Sync blocking call in async handler | Review Agent Pass 1 | REJECT |
| Missing timeout on outbound HTTP/DB call | Review Agent Pass 1 | REJECT |
| Connection created per-request (not pooled) | Review Agent Pass 1 | REJECT |
| N+1 query pattern | Review Agent Pass 1 | REJECT |
| SQL string concatenation with user input | Review Agent Pass 1 | REJECT |
| Missing connection cleanup (no context manager) | Review Agent Pass 1 | WARN |
| Sequential awaits for independent I/O | Review Agent Pass 1 | WARN |
| Unbounded in-memory cache | Review Agent Pass 1 | WARN |
| Large result set loaded fully into memory | Review Agent Pass 1 | WARN |
| Endpoint returning unbounded list (no pagination) | Review Agent Pass 1 | WARN |
| Missing request duration logging | Review Agent Pass 1 | WARN |
| Startup blocking on non-critical initialization | Review Agent Pass 1 | WARN |
