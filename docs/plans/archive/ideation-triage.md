# ADE Ideation Triage and Spec Planning

> **Status:** Approved | **Date:** 2026-02-13 | **Source:** `_ideation/` folder review

## Triage Summary

After reviewing all 5 ideation docs against the current ADE v2.1 system (17 agents, 6 standards, polyglot routing for React/Go/Python), here is the verdict on each.

---

## APPROVED: 4 Specs to Create

### Spec 1: Security Agent -- "The CISO" (NEW AGENT)

**Source:** `_ideation/DevSecOps.md` Section 2
**Type:** New standalone agent (`agent-security.md`)
**Why it matters:** The current Review agents only check for hardcoded secrets. There is no SAST/DAST scanning, no dependency vulnerability checking, no infrastructure audit. A proper Security Agent acts as a quality gate that blocks deployment if it finds High-severity risks.

**Architecture: Standalone Agent (not a sub-skill of Review)**

- The base Review Agent already identified `agent-review-security.md` as a mitosis candidate
- Security must be callable independently by the Deployment Agent without invoking the full Review pipeline
- Different cadence: Review runs during development, Security runs post-code before deployment
- One agent file (not polyglot-split) -- security scanning is language-aware but the agent logic is universal

**Position in ADE Lifecycle (CSDL-aligned):**

```
/spec  -->  /code  -->  /review  -->  /sec  -->  /deploy
(design)   (build)    (quality)    (security)  (ship)
```

- The Security Agent is a POST-CODE activity, not embedded in Spec or Coding phases
- Spec and Coding agents carry zero security context -- keeps their context windows clean
- Security scan happens after code is written, mirroring organization SDL flow (code first, scan second, remediate, release)

**Scope:**

- New agent file: `agent-security.md`
- New routing shortcut: `/sec [slug]`
- Python scanning: Bandit (SAST), Safety (SCA), flag `exec`/`eval`/`assert`
- React scanning: `npm audit`, flag `dangerouslySetInnerHTML`, XSS vectors
- Infrastructure scanning: Check Dockerfiles for `latest` tags, running as root; check YAML for exposed secrets, open ports
- Output: Security Report with severity ratings (Critical/High/Medium/Low) and a PASS/FAIL gate
- Two invocation modes:
  - **Explicit:** User calls `/sec [slug]` directly to audit code anytime
  - **Implicit:** Supervisor auto-invokes before prod deployment (see Deployment Agent)

**Deployment gate behavior:**

- `/deploy dev` -- Security Agent runs but only WARNS (does not block). Dev can deploy with known issues.
- `/deploy prod` -- Security Agent runs and GATES. High/Critical findings block deployment.
- This matches standard CSDL: scan early, fix iteratively, gate at production boundary.

**Does NOT include:** Corporate MFA bypass (too narrow, defer to project-specific scripting)

---

### Spec 2: Python/FastAPI Architecture Enhancement (UPGRADE EXISTING AGENTS)

**Source:** `_ideation/Python Architecture (internal).md`
**Type:** Enhancement to `agent-coding-python.md` and `agent-review-python.md`
**Why it matters:** The current Python agents have only basic FastAPI mentions. Real backend work needs opinionated FastAPI rules, async safety checks, and N+1 detection. This makes the Python agents actually useful for production API development.

**Scope:**

- Upgrade `agent-coding-python.md` with:
  - Enforce `APIRouter` pattern (no routes in `main.py`)
  - Enforce `Annotated[T, Depends(...)]` dependency injection
  - Pydantic v2 rules: `ConfigDict(from_attributes=True)`, separate Create/Update/Response models
  - Modern Python 3.10+ patterns
  - Standard JSON envelope `{"data": ..., "meta": ...}`
- Upgrade `agent-review-python.md` with:
  - Async discipline: flag blocking I/O (`requests.get`, `open()`) inside `async def`
  - N+1 query detection: flag DB calls inside loops
  - Flag missing type hints on public functions
- HTTP API style guide: Capture key structural rules from `api-style-guide` and embed as standards (not a live dependency on the internal repo)

---

### Spec 3: Deployment Agent -- CI/CD for Cloud CAE (NEW AGENT, ExampleApp-SPECIFIC)

**Source:** `_ideation/DevSecOps.md` Section 1 (heavily rescoped)
**Type:** New agent (`agent-deploy.md`), initially scoped to example-app project
**Why it matters:** Currently there is zero automation between local code and CAE deployment. The existing example-backend has a Dockerfile, CAE manifests, and a container registry (`containers.example.com`) but no pipeline connecting them. The user wants `/deploy` and it just works.

**Scope -- the pipeline this agent orchestrates:**

1. `docker build` with the project's Dockerfile
2. `docker push` to `containers.example.com/<namespace>/<image>:<tag>`
3. Update the CAE `Deployment.yaml` with the new image tag
4. `oc apply` the updated manifests to CAE (Dev or Prod namespace)

**Key design decisions:**

- NOT Terraform, NOT Jenkins -- this is direct `docker` + `oc` (OpenShift CLI) orchestration
- Two environments: Dev and Prod (e.g., `/deploy dev` vs `/deploy prod`)
- Prod requires Security Agent pass (gate)
- All credentials retrieved from environment/vault (CAE login token, container registry auth)
- Scaffolding: for projects without CAE manifests (like example-backend-v2), the agent generates the initial `resources/cae/` files based on the existing example-backend pattern

**Existing assets to leverage:**

- `example-backend/Dockerfile_example` -- working Dockerfile
- `example-backend/resources/cae/Deployment.yaml` -- working CAE manifest (cluster: `api.np-rtp-01.cae.example.com`, namespace: `example-app`)
- `example-backend/resources/cae/services.yml` -- working Service manifest
- `example-backend/infra/open_ai_token_change.sh` -- shows the `oc login` / `oc apply` pattern already in use

---

### Spec 4: API Knowledge Ingestion (NEW CAPABILITY)

**Source:** `_ideation/API Project Integration.md`
**Type:** New standard + new directory convention + Coding Agent upgrade
**Why it matters:** When building integrations with external APIs (example-ml-app, identity provider, etc.), the Coding Agent currently has no knowledge of those APIs. Feeding it structured API Maps means it can generate correct client code from high-level intent ("fetch the case details from ExternalCRM") instead of the user pasting docs into chat.

**Scope:**

- New convention: `docs/_ai_system/knowledge/` directory for API Maps
- API Map format: Markdown with Capability Domain > User Intent > Endpoint > Payload structure
- Automation script: `scripts/map-api.py` that reads an OpenAPI/Swagger JSON URL and generates the Markdown Map
- Coding Agent integration: When user mentions a known project name, the agent loads the corresponding API Map and uses it for code generation
- Update to `agent-coding-python.md` and `agent-coding.md` to check `knowledge/` directory

---

## DROPPED: 2 Items (With Reasoning)

### Drop: Vercel AI SDK and Skills Integration

**Source:** `_ideation/VercelSkills.md`
**Why drop:**

- **Vercel AI SDK skill:** Project-level dependency, not an ADE system capability. Belongs in project `knowledge/` directory if needed.
- **Generative UI / v0:** Existing Coding Agent already generates React components using design-principles.md + shadcn/ui.
- **Skill Installer:** Cursor has native skills mechanism. ADE's `install-ade.ts` already handles agent/standard installation.
- **Salvageable:** Zod/Pydantic cross-wire folded into Spec 2.

### Drop: NPX Distribution (DEFER)

**Source:** `_ideation/NPX Distribution.md`
**Why defer:**

- Current `scripts/install-ade.ts` works and is actively used.
- Distribution polish should come after the 4 capability specs are stable.
- When ready: add `bin` to `package.json`, publish to Artifactory, add setup wizard. Existing installer is 90% done.

---

## Execution Order

1. **Spec 2: Python/FastAPI Enhancement** -- Lowest risk, upgrades existing agents, immediately useful
2. **Spec 1: Security Agent** -- Foundational, must exist before Deployment Agent can gate on it
3. **Spec 3: Deployment Agent** -- Depends on Security Agent for prod gate
4. **Spec 4: API Knowledge Ingestion** -- Independent, lower priority
