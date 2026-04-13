# IMPLEMENTATION PLAN: cue-service-toolkit-phase-2

> **NOTE:** This plan is complete. MCP tools were relocated from `scripts/tools/` to `.cursor/skills/*/tools/` during the MCP server consolidation. See `mcp-server-consolidation.md` and `toolkit-consolidation-final-cleanup.md` for the follow-up cleanup.

> **REQUIRED AGENTS:** Spec -> Code (×5 milestones) -> Review (between milestones 2-4) -> Final Review
> **STATUS:** Complete
> **COMPLEXITY:** 6 — Structural
> **CATEGORY:** Toolkit / Operations
> **PARENT PLAN:** `cue-service-toolkit-phase-1.md` (Phase 1 — complete)

## 1. Context & Goal

Phase 1 established the Service Toolkit standard, templates, and enforcement rules. Phase 2 builds the actual toolkits and performs the full consolidation:

- **Build 4 new service toolkits** (PromptStore, ExternalCRM, ContentPlatform, example-ml-app) with 15 MCP tools
- **Register the existing example-app-feedback skill** in `skills.yaml`
- **Archive 10+ standalone scripts** across `cue/` and `example-backend/`
- **Retire `runbooks.yaml`** (replaced by `skills.yaml`)
- **Add Skill Discovery** to all agent protocols
- **Create a deprecation guard** cursor rule

**Final state:** The only way to interact with external services is:
```
skills.yaml (discover) → Toolkit SKILL.md (orchestrate) → MCP tools (execute)
```

## 2. Architecture & Patterns

All work follows the **Service Toolkit** pattern (`service-toolkit.md`):
- **Toolkit Skill** = `cue/.cursor/skills/<service>-toolkit/SKILL.md` + `reference.md`
- **MCP Tools** = `cue/scripts/tools/<service>_<operation>.py` using `register(mcp)` pattern
- **Registry** = `cue/.cue/registry/skills.yaml` (discovery contract)
- **Vault** = Credentials resolved via `_vault.get_resolver()` chain; never hardcoded

### Cross-Repo Relationship

The example-backend service modules (`src/services/*.py`) **stay as-is** — they serve the running FastAPI app. MCP tools **port the logic** independently. Each toolkit's `reference.md` notes the source module for traceability. The tools use `requests` for HTTP, matching the existing tool pattern.

## 2A. Complexity Assessment

**Score: 6 (Structural)** — capped from raw 9

| Factor | Score | Justification |
|--------|-------|---------------|
| **Files** | 2 | 30+ files: 8 SKILL/reference, 15 tools, server.py, skills.yaml, agents, rules |
| **Integration** | 2 | Skills registry + MCP tools + Agent protocols + Cursor rules + Supervisor routing |
| **Service** | 2 | 4 new external service integrations (PromptStore, ExternalCRM, ContentPlatform, example-ml-app) |
| **Reversibility** | 1 | Git revert possible; archived scripts can be restored |
| **Impact** | 2 | All agents affected (Skill Discovery); core discovery flow changed |

**Rigor:** Structural. 5 milestones, mandatory review between milestones, one milestone per Code Agent chat.

## 3. Proposed File Structure

### New (Toolkit Skills)
- [x] `cue/.cursor/skills/prompt-store-toolkit/SKILL.md`
- [x] `cue/.cursor/skills/prompt-store-toolkit/reference.md`
- [x] `cue/.cursor/skills/crm-toolkit/SKILL.md`
- [x] `cue/.cursor/skills/crm-toolkit/reference.md`
- [x] `cue/.cursor/skills/content-platform-toolkit/SKILL.md`
- [x] `cue/.cursor/skills/content-platform-toolkit/reference.md`
- [x] `cue/.cursor/skills/aid-toolkit/SKILL.md`
- [x] `cue/.cursor/skills/aid-toolkit/reference.md`

### New (MCP Tools — 15 total)
- [x] `cue/scripts/tools/prompt-store_push.py`
- [x] `cue/scripts/tools/prompt-store_pull.py`
- [x] `cue/scripts/tools/prompt-store_list.py`
- [x] `cue/scripts/tools/crm_read.py`
- [x] `cue/scripts/tools/crm_write.py`
- [x] `cue/scripts/tools/crm_case_query.py`
- [x] `cue/scripts/tools/tz_search.py`
- [x] `cue/scripts/tools/tz_read.py`
- [x] `cue/scripts/tools/tz_write.py`
- [x] `cue/scripts/tools/tz_tag.py`
- [x] `cue/scripts/tools/tz_image_upload.py`
- [x] `cue/scripts/tools/aid_list.py`
- [x] `cue/scripts/tools/aid_ingest.py`
- [x] `cue/scripts/tools/aid_retrieve.py`
- [x] `cue/scripts/tools/aid_prompts.py`

### Updated
- [x] `cue/scripts/tools/server.py` (15 of 15 new registrations — all toolkits done)
- [x] `cue/cue/.cue/registry/skills.yaml` (5 of 5 toolkit entries — all registered)
- [ ] `cue/.cue/registry/runbooks.yaml` (deprecated header added)
- [ ] `cue/.cursor/rules/cue-engineering.mdc` §4.5 (skills.yaml reference)
- [ ] `cue/docs/_ai_system/rule_registry.md` (Skills/Toolkits table populated)
- [ ] Agent protocols with Skill Discovery section (6+ files)

### New (Guard Rule)
- [ ] `cue/.cursor/rules/cue-no-standalone-scripts.mdc`

### Archived (moved, not deleted)
- [ ] `example-backend/scripts/test_*.py` → `example-backend/scripts/_archive/`
- [ ] `example-backend/scripts/push_example-app_note_v2.py` → `example-backend/scripts/_archive/`
- [ ] `cue/scripts/test_*.py` → `cue/scripts/_archive/`
- [ ] `cue/scripts/aid_guides/*.py` → `cue/scripts/_archive/`

## 3A. Bailout / Rollback Plan

**Required for complexity 6.**

If toolkits cause issues or MCP server stability degrades:

1. **Per-toolkit rollback:** Each toolkit is independent. Remove the toolkit's skill directory, tool files, and skills.yaml entry. Restore archived scripts from `_archive/`.
2. **Full rollback:** `git checkout` all changed files. Move `_archive/` contents back. Restore `runbooks.yaml` to active.
3. **Partial adoption:** Keep working toolkits, revert problematic ones. The system supports mixed mode during transition.
4. **Agent rollback:** Remove Skill Discovery sections from agent protocols (simple text deletion). Re-add `runbooks.yaml` references to `cue-engineering.mdc`.

## 4. Definition of Done

### Per-Milestone DoD
- [ ] SKILL.md follows template with Environment Targets + Operations Table
- [ ] reference.md documents API patterns, auth flows, response schemas
- [ ] MCP tools use `register(mcp)` pattern with `env` parameter
- [ ] Tools resolve credentials via `_vault.get_resolver()`
- [ ] Tools return structured `dict` with `status` key
- [ ] Tools registered in `server.py`
- [ ] Toolkit registered in `skills.yaml`
- [ ] server.py starts without import errors

### Final DoD (All Milestones Complete)
- [ ] 5 toolkits registered in `skills.yaml` (example-app-feedback + 4 new)
- [ ] 18 MCP tools operational (3 existing + 15 new)
- [ ] All standalone service scripts archived
- [ ] `runbooks.yaml` deprecated
- [ ] All agent protocols have Skill Discovery section
- [ ] Deprecation cursor rule active
- [ ] `rule_registry.md` Skills/Toolkits table populated
- [ ] `server.py` starts cleanly with all 20 tools registered

---

## 5. Step-by-Step Execution (Milestones)

### Milestone 1: Foundation & First Toolkit (~250 lines)

**Demo sentence:** "After this milestone, you can discover the example-app-feedback skill via skills.yaml and use the PromptStore toolkit to push/pull/list prompts via MCP tools."

#### Increment 1.1: Register example-app-feedback in skills.yaml

**Input:** Existing `cue-example-app-feedback` skill + empty `skills.yaml`
**Output:** Populated `skills.yaml` with example-app-feedback entry
**Verify:** YAML is valid; entry matches schema from `service-toolkit.md` §4

```yaml
skills:
  - name: cue-example-app-feedback
    service: ExampleApp
    description: Compare regenerated KCS article against original using feedback
    keywords: [feedback, kcs, comparison, article, regenerate, quality]
    operations:
      - name: example-app_feedback_compare
        description: Search ContentPlatform, query MongoDB, regenerate, diff, push to staging
        parameters:
          sr_number: { type: string, description: "SR number (9-digit)" }
          feedback_text: { type: string, description: "User feedback text" }
          board: { type: string, description: "ContentPlatform board ID", default: "example-app-content-staging@tkb" }
          backend_url: { type: string, description: "ExampleApp backend URL", default: "http://localhost:8000" }
          project: { type: string, description: "Project path for vault resolution" }
    skill_path: cue/.cursor/skills/cue-example-app-feedback/SKILL.md
    status: active
```

#### Increment 1.2: Create prompt-store-toolkit SKILL.md

**Input:** Template (`_template/SKILL.md`) + PromptStore API patterns
**Output:** `cue/.cursor/skills/prompt-store-toolkit/SKILL.md`
**Verify:** Has Metadata, Environment Targets, Operations Table, Prerequisites, Workflow, Error Handling

**Environment Targets:**

| Environment | Base URL | Credential Path | Auth Method |
|-------------|----------|-----------------|-------------|
| `prod` | `https://prompt-store.example.com/api` | `prompt-store.api_key` | API Key (`x-api-key` header) |

**Operations Table:**

| Operation | MCP Tool | Parameters | Returns | Env |
|-----------|----------|------------|---------|-----|
| Push prompt | `prompt-store_push` | `slug: str, content: str, env: str` | `{status, url, slug}` | prod |
| Pull prompt | `prompt-store_pull` | `slug: str, env: str` | `{status, data: {slug, template, type}}` | prod |
| List prompts | `prompt-store_list` | `prefix: str?, limit: int?, env: str` | `{status, data: {prompts: [...], count}}` | prod |

#### Increment 1.3: Create prompt-store-toolkit reference.md

**Input:** PromptStore API patterns from `prompt-store.py`, `push_prompts.py`, `wizard.py`
**Output:** `cue/.cursor/skills/prompt-store-toolkit/reference.md`
**Verify:** Documents auth flow, API endpoints, request/response shapes, prompt template format

**Key reference content:**
- Auth: `x-api-key` header with `PROMPT_STORE_API_KEY`
- Endpoint pattern: `{base}/repos/{owner}/{slug}` for CRUD
- Commit pattern: `{base}/commits/-/{owner}/{slug}/` for push
- Prompt format: instruction-style `PromptTemplate` (single `template` string with `{variable}` placeholders)
- Source modules: `example-backend/src/services/prompt-store.py`, `cue/scripts/aid_guides/push_prompts.py`

#### Increment 1.4: Create prompt-store_push.py MCP tool

**Input:** Push logic from `push_prompts.py` (REST) and `prompt-store.py` (SDK)
**Output:** `cue/scripts/tools/prompt-store_push.py`
**Verify:** `register(mcp)` pattern; vault resolution; returns `{status, url, slug}`

**Implementation approach:** Use PromptStore REST API directly (not SDK) for portability. POST to `{endpoint}/commits/-/{owner}/{slug}/` with manifest + prompt content.

**Parameters:** `slug: str`, `content: str`, `env: str = "prod"`, `project: str | None = None`

#### Increment 1.5: Create prompt-store_pull.py MCP tool

**Input:** Pull logic from `prompt-store.py`
**Output:** `cue/scripts/tools/prompt-store_pull.py`
**Verify:** Returns `{status, data: {slug, template, type}}`

**Implementation approach:** GET `{endpoint}/repos/{owner}/{slug}` for metadata, then GET latest commit for template content.

**Parameters:** `slug: str`, `env: str = "prod"`, `project: str | None = None`

#### Increment 1.6: Create prompt-store_list.py MCP tool

**Input:** List logic (REST API)
**Output:** `cue/scripts/tools/prompt-store_list.py`
**Verify:** Returns `{status, data: {prompts: [...], count}}`

**Implementation approach:** GET `{endpoint}/repos/` with optional `name_contains` filter.

**Parameters:** `prefix: str | None = None`, `limit: int = 50`, `env: str = "prod"`, `project: str | None = None`

#### Increment 1.7: Register PromptStore toolkit + update server.py + update skills.yaml

**Input:** 3 new tools + skill
**Output:** Updated `server.py`, `skills.yaml` with prompt-store-toolkit entry
**Verify:** `python scripts/tools/server.py` starts without import errors; skills.yaml is valid YAML

---

### Milestone 2: ExternalCRM Toolkit (~350 lines)

**Demo sentence:** "After this milestone, you can read ExternalCRM Knowledge articles, create/update articles, and query cases via MCP tools."

#### Increment 2.1: Create crm-toolkit SKILL.md

**Environment Targets:**

| Environment | Base URL | Credential Path | Auth Method |
|-------------|----------|-----------------|-------------|
| `prod` | `https://crm-proxy.example.com/v1/crm/query` | `crm.api_token` + `oauth.*` | OAuth2 + API Token |

**Operations Table:**

| Operation | MCP Tool | Parameters | Returns | Env |
|-----------|----------|------------|---------|-----|
| Read article | `crm_read` | `identifier: str, by_id: bool, env: str` | `{status, data: {metadata, content, found}}` | prod |
| Write article | `crm_write` | `title: str, body_html: str, url_name: str?, env: str` | `{status, data: {id, url}}` | prod |
| Query case | `crm_case_query` | `case_number: str, include_notes: bool, env: str` | `{status, data: {case, notes}}` | prod |

#### Increment 2.2: Create crm-toolkit reference.md

**Key reference content:**
- Auth flow: OAuth2 (client_credentials) → Bearer token → ExternalCRM proxy with `auth-token` + `api-token` headers
- SOQL templates from `crm_queries.yaml` (case_by_sr, knowledge_by_id, knowledge_by_url_name)
- Proxy URL: `https://crm-proxy.example.com/v1/crm/query`
- Scripts API: `https://faas.example.com/api/v2/jobs/example_app_case_note_collector`
- Response shapes: `KnowledgeArticleResult` (metadata, content sections, images), `CaseResult` (fields dict), `NotesResult` (filtered notes list)
- Source modules: `example-backend/src/services/crm_knowledge.py`, `crm_pipeline.py`, `crm_queries.yaml`

#### Increment 2.3: Create crm_read.py MCP tool

**Ports from:** `crm_knowledge.py` → `query_knowledge_article()`
**Auth:** OAuth2 → proxy headers
**Parameters:** `identifier: str`, `by_id: bool = False`, `env: str = "prod"`, `project: str | None = None`
**Returns:** `{status, data: {found, metadata: {...}, content: {...}}}`
**Credentials:** `oauth.client_id`, `oauth.client_secret`, `oauth.token_url`, `crm.api_token`, `crm.proxy_url`

#### Increment 2.4: Create crm_write.py MCP tool

**Ports from:** `crm_knowledge.py` patterns (article creation via proxy)
**Parameters:** `title: str`, `body_html: str`, `url_name: str | None = None`, `env: str = "prod"`, `project: str | None = None`
**Returns:** `{status, data: {id, url}}`

#### Increment 2.5: Create crm_case_query.py MCP tool

**Ports from:** `crm_pipeline.py` → `run_pipeline()`
**Parameters:** `case_number: str`, `include_notes: bool = True`, `query_name: str = "case_by_sr"`, `env: str = "prod"`, `project: str | None = None`
**Returns:** `{status, data: {case: {found, fields}, notes: {count, items}}}`
**Additional endpoint:** Scripts API for case notes (POST with `Authorization: Bearer {oauth_token}`)

#### Increment 2.6: Register ExternalCRM toolkit (server.py + skills.yaml)

**Verify:** All 3 tools registered; server starts cleanly; skills.yaml has crm-toolkit entry

---

### Milestone 3: ContentPlatform Toolkit (~400 lines)

**Demo sentence:** "After this milestone, you can search, read, create/update ContentPlatform articles, manage tags, and upload images via MCP tools."

#### Increment 3.1: Create content-platform-toolkit SKILL.md

**Environment Targets:**

| Environment | Base URL | Credential Path | Auth Method |
|-------------|----------|-----------------|-------------|
| `prod` | `{content-platform.api_base}` (from vault) | `content-platform.kcs_user` + `content-platform.kcs_pass` | Session Key (XML auth) |
| `prod-client` | `{content-platform.api_base}` | `content-platform.client_id` + `content-platform.client_secret` | Client Credentials Session Key |

**Operations Table:**

| Operation | MCP Tool | Parameters | Returns | Env |
|-----------|----------|------------|---------|-----|
| Search articles | `tz_search` | `query: str, board: str?, limit: int?, env: str` | `{status, data: {results: [...], count}}` | prod |
| Read article | `tz_read` | `thread_id: str, parse: bool?, env: str` | `{status, data: {title, body, url, sections?}}` | prod |
| Write article | `tz_write` | `title: str, body_html: str, board: str, thread_id: str?, template: str?, env: str` | `{status, data: {title, url, thread_id}}` | prod |
| Tag article | `tz_tag` | `thread_id: str, sr: str?, ic_case: str?, extra_tags: list?, env: str` | `{status, data: {tagged: bool}}` | prod |
| Upload image | `tz_image_upload` | `image_base64: str, filename: str, content_type: str?, env: str` | `{status, data: {url, image_id}}` | prod |

#### Increment 3.2: Create content-platform-toolkit reference.md

**Key reference content:**
- Auth flow: POST `user.login` + `user.password` to auth URL → parse `<value>` from XML → `li-api-session-key` header
- Two auth paths: KCS author (`kcs_user/kcs_pass`) for article CRUD, Client credentials (`client_id/client_secret`) for read-only
- API patterns: `/messages` (list/create), `/messages/{thread_id}` (get/update)
- Image upload: multipart to `/restapi/vc/users/self/media/albums/default/public/images/upload`
- Labels/tags: POST to `/restapi/vc/messages/id/{thread_id}/edit?xslt=json.xsl`
- Source modules: `example-backend/src/services/content-platform.py`, `content-platform_images.py`

#### Increment 3.3: Create tz_search.py MCP tool

**Ports from:** `content-platform.py` LiQL search patterns
**Parameters:** `query: str`, `board: str | None = None`, `limit: int = 25`, `env: str = "prod"`, `project: str | None = None`
**Returns:** `{status, data: {results: [{thread_id, title, url, board}], count}}`

#### Increment 3.4: Create tz_read.py MCP tool

**Ports from:** `content-platform.py` → `retrieve_tz_article()` + `parse_tz_article()`
**Parameters:** `thread_id: str`, `parse: bool = False`, `env: str = "prod"`, `project: str | None = None`
**Returns:** `{status, data: {title, body, url, sections?: [{heading, level, content}]}}`

#### Increment 3.5: Create tz_write.py MCP tool

**Ports from:** `content-platform.py` → `create_tz_message()` / `update_tz_message()` + `content-platform_images.py` (auto image upload)
**Parameters:** `title: str`, `body_html: str`, `board: str`, `thread_id: str | None = None`, `template: str | None = None`, `env: str = "prod"`, `project: str | None = None`
**Returns:** `{status, data: {title, url, thread_id}}`
**Behavior:** If `thread_id` provided → update; else → create. Auto-detects base64 images and uploads.

#### Increment 3.6: Create tz_tag.py MCP tool

**Ports from:** `content-platform.py` → `add_tags()` / `add_labels()`
**Parameters:** `thread_id: str`, `sr: str | None = None`, `ic_case: str | None = None`, `extra_tags: list[str] | None = None`, `labels: list[str] | None = None`, `env: str = "prod"`, `project: str | None = None`
**Returns:** `{status, data: {tagged: bool, labels_added: bool}}`

#### Increment 3.7: Create tz_image_upload.py MCP tool

**Ports from:** `content-platform_images.py` → `upload_tz_image()`
**Parameters:** `image_base64: str`, `filename: str`, `content_type: str = "image/png"`, `env: str = "prod"`, `project: str | None = None`
**Returns:** `{status, data: {url, image_id, width, height}}`

#### Increment 3.8: Register ContentPlatform toolkit (server.py + skills.yaml)

---

### Milestone 4: example-ml-app toolkit (~300 lines)

**Demo sentence:** "After this milestone, you can list example-ml-app sources, ingest documents, query the knowledge graph, and manage prompts via MCP tools."

#### Increment 4.1: Create aid-toolkit SKILL.md

**Environment Targets:**

| Environment | Base URL | Credential Path | Auth Method |
|-------------|----------|-----------------|-------------|
| `prod` | `{aid.api_base}` | `aid.username` + `aid.password` + `aid.neo4j_uri` | Neo4j Basic (form-encoded) |

**Operations Table:**

| Operation | MCP Tool | Parameters | Returns | Env |
|-----------|----------|------------|---------|-----|
| List sources | `aid_list` | `database: str?, env: str` | `{status, data: {sources: [...], count}}` | prod |
| Ingest document | `aid_ingest` | `source_url: str, technology: str, env: str` | `{status, data: {file_name, completed}}` | prod |
| Query/retrieve | `aid_retrieve` | `query: str, technology: str, env: str` | `{status, data: {message, articles: [...]}}` | prod |
| Manage prompts | `aid_prompts` | `action: str, database: str, prompt_type: str?, content: str?, env: str` | `{status, data: {...}}` | prod |

#### Increment 4.2: Create aid-toolkit reference.md

**Key reference content:**
- Auth: Neo4j-style credentials in POST body (`uri`, `userName`, `password`, `database`)
- Query endpoint: `{api_base}/v2/chat` (form-encoded: question, mode, retriever, model, etc.)
- Ingest pipeline: 4-step POST sequence (url/scan → extract → post_processing → sources_list)
- Sources list: `{ingest_base}/sources_list` (form-encoded credentials)
- Prompts: `{ingest_base}/v1/prompts/update_prompts` (form: database_name, prompt_type, prompt_string)
- Technology mapping: `database` determined by technology name (via MongoDB or hardcoded map)
- Source modules: `example-backend/src/services/aid.py`, `cue/scripts/aid_guides/ingest.py`, `aid_guides/push_prompts_aid.py`

#### Increment 4.3: Create aid_list.py MCP tool

**Ports from:** `test_aid_sources_list.py` + `aid.py` sources_list
**Parameters:** `database: str | None = None`, `env: str = "prod"`, `project: str | None = None`
**Returns:** `{status, data: {sources: [{fileName, status, total_chunks, model, created_at}], count}}`

#### Increment 4.4: Create aid_ingest.py MCP tool

**Ports from:** `aid_guides/ingest.py` + `aid.py` → `ingest_article()`
**Parameters:** `source_url: str`, `technology: str`, `subtech: str | None = None`, `env: str = "prod"`, `project: str | None = None`
**Returns:** `{status, data: {file_name, steps_completed, final_status}}`

#### Increment 4.5: Create aid_retrieve.py MCP tool

**Ports from:** `aid.py` → `query_aid()` + `parse_kcs_articles()`
**Parameters:** `query: str`, `technology: str`, `subtech: str | None = None`, `mode: str = "graph+vector+fulltext"`, `env: str = "prod"`, `project: str | None = None`
**Returns:** `{status, data: {message, articles: [{title, url, summary, confidence}]}}`

#### Increment 4.6: Create aid_prompts.py MCP tool

**Ports from:** `aid_guides/push_prompts_aid.py`
**Parameters:** `action: str` ("push" | "list"), `database: str`, `prompt_type: str | None = None`, `content: str | None = None`, `env: str = "prod"`, `project: str | None = None`
**Returns:** `{status, data: {updated?: bool, prompts?: [...]}}`

#### Increment 4.7: Register example-ml-app toolkit (server.py + skills.yaml)

---

### Milestone 5: Cleanup & Guards (~200 lines)

**Demo sentence:** "After this milestone, all standalone scripts are archived, runbooks.yaml is retired, all agents discover skills automatically, and a guard rule prevents new standalone scripts."

#### Increment 5.1: Archive standalone scripts

**What:** Move service-interaction scripts to `_archive/` directories.

**cue/ scripts:**
- `scripts/test_aid_sources_list.py` → `scripts/_archive/`
- `scripts/aid_guides/ingest.py` → `scripts/_archive/`
- `scripts/aid_guides/push_prompts.py` → `scripts/_archive/`
- `scripts/aid_guides/push_prompts_aid.py` → `scripts/_archive/`
- `scripts/aid_guides/generate_prompts.py` → `scripts/_archive/`

**example-backend/ scripts:**
- `scripts/test_crm_article_read.py` → `scripts/_archive/`
- `scripts/test_crm_connection.py` → `scripts/_archive/` (if exists)
- `scripts/test_knowledge_article.py` → `scripts/_archive/`
- `scripts/test_example-app_e2e.py` → `scripts/_archive/`
- `scripts/test_e2e_staging.py` → `scripts/_archive/`
- `scripts/test_tz_image_upload.py` → `scripts/_archive/`
- `scripts/test_feedback_e2e.py` → `scripts/_archive/`
- `scripts/push_example-app_note_v2.py` → `scripts/_archive/`

**Verify:** `_archive/` directories exist with all moved files; original locations are empty.

#### Increment 5.2: Retire runbooks.yaml

**What:** Add deprecation header to `runbooks.yaml`; migrate any unique routing info to `skills.yaml`.

**Actions:**
1. Add `# DEPRECATED — replaced by skills.yaml. See service-toolkit.md.` header
2. Set all entries to `status: deprecated`
3. Verify all active runbook capabilities are covered by `skills.yaml` toolkit entries
4. Update `cue-engineering.mdc` §4.5 to reference `skills.yaml` instead of `runbooks.yaml`
5. Update `agent-test-python.md` §2.5 if it still references `runbooks.yaml`

**Verify:** No agent protocol references `runbooks.yaml` as a live lookup target.

#### Increment 5.3: Add Skill Discovery to agent protocols

**What:** Add a standardized "Skill Discovery" section to all engineering agent protocols.

**Section template:**
```markdown
## N. SKILL DISCOVERY (Mandatory Before Service Interaction)

Before writing any code that interacts with an external service, check `cue/.cue/registry/skills.yaml`:
1. **READ** `skills.yaml` and match the target service against `keywords`
2. **IF toolkit found + operation exists** → call the MCP tool
3. **IF toolkit found + operation missing** → create the tool (`/code --cue tool`)
4. **IF no toolkit** → create the toolkit (`/code --cue skill`)

See `service-toolkit.md` for the full Toolkit-First rule.
```

**Files to update:**
- `agent-coding.md` (React)
- `agent-coding-go.md`
- `agent-coding-python.md`
- `agent-coding-angular.md`
- `agent-coding-cue.md`
- `agent-spec.md` (reference only — "when planning service integration, check skills.yaml")

**Verify:** Each updated file contains the Skill Discovery section.

#### Increment 5.4: Update rule_registry.md Skills/Toolkits table

**What:** Replace the empty `*(None yet)*` row with entries for all 5 toolkits.

| Skill | Service | Capabilities | Status |
|-------|---------|-------------|--------|
| `cue-example-app-feedback` | ExampleApp | Article comparison, feedback workflow | Active |
| `prompt-store-toolkit` | PromptStore | Push, pull, list prompts | Active |
| `crm-toolkit` | ExternalCRM | Read articles, write articles, query cases | Active |
| `content-platform-toolkit` | ContentPlatform | Search, read, write, tag, image upload | Active |
| `aid-toolkit` | example-ml-app | List sources, ingest, retrieve, prompts | Active |

#### Increment 5.5: Create deprecation guard cursor rule

**What:** Create `.cursor/rules/cue-no-standalone-scripts.mdc`

**Activation:** `**/scripts/test_*.py` (glob-triggered)
**Content:** Warn agents that standalone test scripts for service interactions are prohibited. Point to `skills.yaml` and toolkit creation workflow.

**Verify:** Rule file exists and follows `.mdc` format.

---

## Cross-Phase Issue Register

| # | Phase Found | Severity | Description | Resolution Target | Status | Resolved In |
|---|-------------|----------|-------------|-------------------|--------|-------------|
| *(none)* | | | | | | |

---

## 6. Cue Decision Trace

> Auto-generated — records the Cue routing and rules active during this spec's creation.

| File | Type | Purpose |
|------|------|---------|
| `.cursorrules` | Supervisor | Routing & language detection |
| `rule_registry.md` | Registry | System capabilities |
| `skills.yaml` | Registry | Existing toolkits (empty) |
| `project-profile.md` | Standard | Technical constraints |
| `service-toolkit.md` | Standard | Toolkit pattern definition |
| `tool-skill-promotion.md` | Standard | Toolkit-First lifecycle |
| `engineering-workflow.md` | Standard | Scope, decomposition, enforcement |
| `agent-spec-cue.md` | Agent | Spec Agent protocol |
| `cue-service-toolkit-phase-1.md` | Plan | Phase 1 completion (predecessor) |
| `~/.cursor/plans/toolkit_consolidation_cleanup_549ac707.plan.md` | Cursor Plan | Architecture source |
| `example-backend/src/services/crm_knowledge.py` | Cross-repo | ExternalCRM article retrieval logic |
| `example-backend/src/services/crm_pipeline.py` | Cross-repo | ExternalCRM case query logic |
| `example-backend/src/services/crm_queries.yaml` | Cross-repo | SOQL templates |
| `example-backend/src/services/content-platform.py` | Cross-repo | ContentPlatform API patterns |
| `example-backend/src/services/content-platform_images.py` | Cross-repo | ContentPlatform image upload logic |
| `example-backend/src/services/aid.py` | Cross-repo | example-ml-app query/ingest logic |
| `example-backend/src/services/prompt-store.py` | Cross-repo | PromptStore SDK patterns |
| `cue/scripts/aid_guides/*.py` | Cross-repo | example-ml-app prompt/ingest scripts |

**Agent:** `agent-spec-cue.md`
**Language Context:** CUE

## Jira Tracking

- Epic: CUE-1 (Service Toolkit Architecture)
- Story: Pending — generate via `/jira` for Phase 2
- Sub-tasks: One per milestone (5 total)
