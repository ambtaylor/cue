# IMPLEMENTATION PLAN: deploy-agent

> **REQUIRED AGENTS:** Spec (Python) -> Code (Python) -> Review (Python)
> **STATUS:** Draft
> **LANGUAGE:** Python (agent is deployment-universal; Python context for example-app projects)
> **PACKAGE:** `docs/_ai_system/agents/agent-deploy.md` + Supervisor/Registry updates
> **TRIAGE SOURCE:** `docs/plans/active/ideation-triage.md`, Spec 3

---

## 1. Context & Goal

### What Are We Building?

A new Cue agent — **The Deployment Agent ("The Shipper")** — that orchestrates CI/CD pipelines for deploying containerized applications to Cloud CAE (Container Application Environment). It provides a single-command deployment experience (`/deploy dev` or `/deploy prod`) that builds, pushes, and applies container workloads to OpenShift clusters.

### Why Does This Matter?

Currently, deploying to CAE is a **manual, multi-step process:**

1. Developer manually runs `docker build`
2. Developer manually tags and pushes to `containers.example.com`
3. Developer manually edits `Deployment.yaml` with the new image tag
4. Developer manually runs `oc login` (fetching a token from the OAuth page)
5. Developer manually runs `oc apply` for each manifest

This is error-prone (wrong tags, forgotten manifests, stale tokens) and undocumented. The existing `infra/open_ai_token_change.sh` script in example-backend shows the `oc login` / `oc apply` pattern is already in use — but it only handles token rotation, not full deployment.

The Deployment Agent wraps this entire flow into a single orchestrated command with:
- Automatic security scanning before production (via Security Agent integration)
- Environment-aware configuration (dev vs prod)
- Image tag management (git SHA, timestamp, or semver)
- Scaffolding for projects that lack CAE manifests

### Position in Cue Lifecycle

```
/spec  →  /code  →  /review  →  /sec  →  /deploy
(design)  (build)   (quality)   (security) (ship)
```

- Deployment is the **terminal phase** of the Cue lifecycle
- For **dev** environments: Security Agent runs in WARN mode (non-blocking)
- For **prod** environments: Security Agent MUST PASS before deployment proceeds
- The Deployment Agent does NOT do code review or quality checking — it trusts the prior pipeline phases

### Architecture Decision: Single Agent File (NOT Polyglot-Split)

| Consideration | Polyglot Split | Single File | Decision |
|:---|:---|:---|:---|
| Docker build | Same `docker build` regardless of language | Same | **Single** |
| oc commands | Same `oc login`/`oc apply` regardless of language | Same | **Single** |
| Manifest templates | YAML is language-agnostic | Same | **Single** |
| Scaffolding | Needs to know project language for Dockerfile | Detect from project-profile.md | **Single** |
| Context budget | One file is lighter than three | Saves tokens | **Single** |

The Deployment Agent is **one file** (`agent-deploy.md`). The Docker/OpenShift tooling is identical across languages. Language detection from the Supervisor determines which Dockerfile template to scaffold if needed.

### Architecture Decision: NOT Terraform, NOT Jenkins

| Approach | Pros | Cons | Decision |
|:---|:---|:---|:---|
| Terraform | Declarative infra, state management | Overkill for `oc apply`, adds dependency, CAE doesn't use Terraform | **No** |
| Jenkins | CI/CD standard | Requires Jenkins server, pipeline config, separate system | **No** |
| Direct `docker` + `oc` | Matches existing workflow, zero new dependencies, works in Cursor terminal | Less "enterprise" | **Yes** |

The `oc` CLI and `docker` CLI are already installed on the developer's machine and already used (evidenced by `infra/open_ai_token_change.sh`). The agent orchestrates these tools directly — no additional infrastructure needed.

---

## 2. Agent File Structure

### Primary File: `docs/_ai_system/agents/agent-deploy.md`

```
agent-deploy.md
├── ROLE & IDENTITY
│   ├── Role: The Shipper
│   ├── Shortcut: /deploy [env]
│   └── Lifecycle: TERMINAL (final phase after /sec)
│
├── TRIGGERS
│   ├── Primary: /deploy dev, /deploy prod
│   ├── Inference: "deploy to CAE", "push to staging", "ship it"
│   └── Scaffolding: /deploy scaffold [project]
│
├── REQUIRED CONTEXT
│   ├── Read project-profile.md (tech stack, language, port)
│   ├── Read resources/cae/*.yaml (manifests)
│   ├── Read Dockerfile (build config)
│   └── Detect environment (dev/prod) from command
│
├── PRE-FLIGHT CHECKS
│   ├── A. Verify prerequisites (docker, oc, credentials)
│   ├── B. Verify manifests exist (or offer scaffold)
│   ├── C. Invoke Security Agent (WARN for dev, GATE for prod)
│   └── D. Verify oc login session is active
│
├── DEPLOYMENT PIPELINE
│   ├── Step 1: Docker Build
│   ├── Step 2: Docker Tag + Push
│   ├── Step 3: Update Deployment.yaml Image Tag
│   ├── Step 4: oc Apply Manifests
│   └── Step 5: Verify Rollout
│
├── SCAFFOLDING ENGINE
│   ├── Generate resources/cae/Deployment.yaml from template
│   ├── Generate resources/cae/services.yml from template
│   └── Generate Dockerfile if missing
│
├── ENVIRONMENT CONFIGURATION
│   ├── Dev: cluster, namespace, image tag strategy, security=WARN
│   └── Prod: cluster, namespace, image tag strategy, security=GATE
│
├── HANDOFF PROTOCOL
│   ├── PAUSE: Show deployment summary, ask for confirmation
│   └── YOLO: Auto-deploy after security passes
│
└── SELF-MAINTENANCE (Mitosis)
    └── Split if >5000 tokens (e.g., agent-deploy-scaffold.md)
```

### System Updates Required

| File | Change |
|:---|:---|
| `.cursorrules` (all projects) | Add `/deploy` to routing table (Section 2), add deploy inference keywords |
| `docs/_ai_system/rule_registry.md` | Register Deployment Agent + capability keywords |

---

## 3. Data Models

### Deployment Configuration

```python
from dataclasses import dataclass, field
from enum import Enum


class DeployEnvironment(str, Enum):
    DEV = "dev"
    PROD = "prod"


class ImageTagStrategy(str, Enum):
    GIT_SHA = "git-sha"         # abc1234
    TIMESTAMP = "timestamp"     # 20260213-143000
    SEMVER = "semver"           # v1.2.3
    BRANCH_SHA = "branch-sha"   # main-abc1234


@dataclass
class DeployConfig:
    """Complete deployment configuration for a single environment."""
    environment: DeployEnvironment
    cluster_url: str                    # e.g., https://api.np-rtp-01.cae.example.com:6443
    namespace: str                      # e.g., example-app
    container_registry: str             # e.g., containers.example.com
    registry_namespace: str             # e.g., your-username
    image_name: str                     # e.g., example_app_author
    image_tag_strategy: ImageTagStrategy
    dockerfile_path: str                # e.g., Dockerfile_example
    manifests_dir: str                  # e.g., resources/cae/
    app_port: int                       # e.g., 8085
    security_mode: str                  # "warn" for dev, "gate" for prod
    oc_oauth_url: str                   # OAuth token display URL
    tls_verify: bool = False            # CAE uses self-signed certs
```

### Deployment Plan (Pre-Execution Summary)

```python
@dataclass
class DeploymentPlan:
    """Pre-execution summary of what the deployment will do."""
    project_name: str
    environment: DeployEnvironment
    image_fqn: str                      # Full image path with tag
    manifests: list[str]                # List of manifest files to apply
    security_required: bool             # True for prod
    security_override: bool             # True if --sec-override passed
    steps: list[DeployStep]             # Ordered steps to execute
    estimated_duration_s: int           # Rough estimate


@dataclass
class DeployStep:
    """A single step in the deployment pipeline."""
    order: int
    name: str                           # e.g., "Docker Build"
    command: str                        # e.g., "docker build -t ..."
    description: str                    # Human-readable description
    can_fail: bool = False              # If True, failure is non-fatal
```

### Deployment Result

```python
@dataclass
class DeployResult:
    """Outcome of a deployment attempt."""
    success: bool
    environment: DeployEnvironment
    image_fqn: str
    steps_completed: list[StepResult]
    security_report: str | None         # Path to security report if run
    duration_s: float
    error: str | None = None


@dataclass
class StepResult:
    """Outcome of a single deployment step."""
    step_name: str
    success: bool
    output: str                         # Truncated stdout/stderr
    duration_s: float
    error: str | None = None
```

### Scaffold Configuration

```python
@dataclass
class ScaffoldConfig:
    """Configuration for generating CAE manifests for a new project."""
    project_name: str
    app_name: str                       # Kubernetes resource name (kebab-case)
    namespace: str
    container_registry: str
    registry_namespace: str
    image_name: str
    app_port: int
    language: str                       # python | react | go (for Dockerfile template)
    environment_label: str              # dev | stage | prod
    has_persistent_storage: bool = False
    has_config_maps: bool = False
    env_vars: dict[str, str] = field(default_factory=dict)
```

---

## 4. Protocol Contracts

### Deployer Protocol

```python
from typing import Protocol


class Deployer(Protocol):
    """Contract for the deployment orchestrator."""

    def preflight(self, config: DeployConfig) -> list[str]:
        """Run pre-flight checks. Returns list of issues (empty = ready)."""
        ...

    def build(self, config: DeployConfig) -> StepResult:
        """Build the Docker image."""
        ...

    def push(self, config: DeployConfig, tag: str) -> StepResult:
        """Push image to container registry."""
        ...

    def apply(self, config: DeployConfig) -> StepResult:
        """Apply Kubernetes manifests to the cluster."""
        ...

    def verify(self, config: DeployConfig) -> StepResult:
        """Verify the deployment rollout succeeded."""
        ...
```

### Scaffolder Protocol

```python
class Scaffolder(Protocol):
    """Contract for generating CAE manifest files."""

    def scaffold_deployment(self, config: ScaffoldConfig) -> str:
        """Generate Deployment.yaml content."""
        ...

    def scaffold_service(self, config: ScaffoldConfig) -> str:
        """Generate services.yml content."""
        ...

    def scaffold_dockerfile(self, config: ScaffoldConfig) -> str:
        """Generate Dockerfile content if missing."""
        ...

    def detect_existing(self, project_root: str) -> dict[str, bool]:
        """Check which files already exist."""
        ...
```

---

## 5. Custom Exceptions

```python
class DeployError(Exception):
    """Base for all Deployment Agent errors."""


class PreflightFailedError(DeployError):
    """Raised when pre-flight checks fail."""
    def __init__(self, issues: list[str]) -> None:
        msg = "Pre-flight checks failed:\n" + "\n".join(f"  - {i}" for i in issues)
        super().__init__(msg)
        self.issues = issues


class DockerBuildError(DeployError):
    """Raised when docker build fails."""
    def __init__(self, dockerfile: str, exit_code: int, stderr: str) -> None:
        super().__init__(f"Docker build failed (exit {exit_code}): {stderr[:500]}")
        self.dockerfile = dockerfile
        self.exit_code = exit_code
        self.stderr = stderr


class RegistryPushError(DeployError):
    """Raised when docker push to container registry fails."""
    def __init__(self, image_fqn: str, reason: str) -> None:
        super().__init__(f"Failed to push {image_fqn}: {reason}")
        self.image_fqn = image_fqn
        self.reason = reason


class OCLoginError(DeployError):
    """Raised when oc login fails or session is expired."""
    def __init__(self, cluster_url: str) -> None:
        super().__init__(
            f"OpenShift login failed for {cluster_url}. "
            "Refresh your token at the OAuth URL and re-run."
        )
        self.cluster_url = cluster_url


class OCApplyError(DeployError):
    """Raised when oc apply fails on a manifest."""
    def __init__(self, manifest: str, reason: str) -> None:
        super().__init__(f"Failed to apply {manifest}: {reason}")
        self.manifest = manifest
        self.reason = reason


class SecurityGateError(DeployError):
    """Raised when prod deployment is blocked by security findings."""
    def __init__(self, critical: int, high: int) -> None:
        super().__init__(
            f"Deployment BLOCKED by Security Agent: {critical} Critical, {high} High findings. "
            "Fix security issues or use --sec-override (with justification)."
        )
        self.critical = critical
        self.high = high


class ManifestsNotFoundError(DeployError):
    """Raised when CAE manifests are missing and scaffolding was declined."""
    def __init__(self, manifests_dir: str) -> None:
        super().__init__(
            f"No CAE manifests found at {manifests_dir}/. "
            "Run `/deploy scaffold` to generate them."
        )
        self.manifests_dir = manifests_dir
```

---

## 6. Deployment Pipeline (Detailed)

### A. Pre-Flight Checks

Before ANY deployment, the agent verifies:

| Check | How | Failure Action |
|:---|:---|:---|
| `docker` CLI available | `docker --version` | Error: "Install Docker Desktop" |
| `oc` CLI available | `oc version` | Error: "Install OpenShift CLI" |
| `oc` session active | `oc whoami` | Prompt: "Login required. Visit [OAuth URL]" |
| `oc` correct project | `oc project` matches namespace | Switch: `oc project [namespace]` |
| Dockerfile exists | Check `config.dockerfile_path` | Error or offer scaffold |
| Manifests exist | Check `config.manifests_dir/*.yaml` | Error or offer scaffold |
| Container registry auth | `docker login containers.example.com` status | Prompt for credentials |
| Git clean (optional) | `git status --porcelain` | Warn: "Uncommitted changes" |

### B. Security Integration

| Environment | Action | Agent Call |
|:---|:---|:---|
| Dev (`/deploy dev`) | Run Security Agent in WARN mode | Supervisor auto-invokes `/sec` with `mode=warn` |
| Prod (`/deploy prod`) | Run Security Agent in GATE mode | Supervisor auto-invokes `/sec` with `mode=gate` |
| Prod + `--sec-override` | Run Security Agent, log override, proceed | Log override to audit trail |

The Security Agent returns a `GateDecision` (PASS / WARN / BLOCK). The Deployment Agent respects this:

```
IF gate_decision == BLOCK and not --sec-override:
    RAISE SecurityGateError
ELIF gate_decision == WARN:
    LOG warning, PROCEED with deployment
ELIF gate_decision == PASS:
    PROCEED with deployment
```

### C. Pipeline Steps

#### Step 1: Docker Build

```bash
# Generate the image tag based on strategy
TAG=$(git rev-parse --short HEAD)  # for git-sha strategy
# or
TAG=$(date +%Y%m%d-%H%M%S)        # for timestamp strategy

# Build
docker build -f ${DOCKERFILE_PATH} -t ${REGISTRY}/${NAMESPACE}/${IMAGE}:${TAG} .
```

Template variables (from DeployConfig):
- `DOCKERFILE_PATH` = `Dockerfile_example` (example-backend) or `Dockerfile` (example-backend-v2)
- `REGISTRY` = `containers.example.com`
- `NAMESPACE` = `your-username`
- `IMAGE` = `example_app_author`
- `TAG` = generated per strategy

#### Step 2: Docker Push

```bash
# Ensure registry login
docker login containers.example.com

# Push the tagged image
docker push ${REGISTRY}/${NAMESPACE}/${IMAGE}:${TAG}
```

#### Step 3: Update Deployment.yaml Image Tag

The agent programmatically updates the `image:` field in `Deployment.yaml`:

```
# Before
image: containers.example.com/your-username/example_app_author:stage

# After
image: containers.example.com/your-username/example_app_author:abc1234
```

This is a **file edit** (not a sed command) — the agent uses its standard file editing capability to make a precise replacement of the image tag, preserving all other YAML structure.

#### Step 4: oc Apply

```bash
# Ensure correct project
oc project ${NAMESPACE}

# Apply all manifests in order
oc apply -f resources/cae/Deployment.yaml
oc apply -f resources/cae/services.yml
```

#### Step 5: Verify Rollout

```bash
# Wait for rollout to complete (timeout: 120s)
oc rollout status deployment/${APP_NAME} --timeout=120s

# Verify pods are running
oc get pods -l app=${APP_NAME}
```

---

## 7. Scaffolding Engine

### When Does Scaffolding Run?

| Trigger | Action |
|:---|:---|
| `/deploy scaffold` | Explicit — generate all missing CAE files |
| `/deploy dev` when manifests missing | Auto-offer: "No CAE manifests found. Scaffold now?" |
| `/deploy prod` when manifests missing | Error: "Manifests required for prod. Run `/deploy scaffold` first." |

### Templates (Derived from example-backend Patterns)

#### A. Deployment.yaml Template

Based on `example-backend/resources/cae/Deployment.yaml`:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ${APP_NAME}-${ENV}
spec:
  replicas: 1
  selector:
    matchLabels:
      app: ${APP_NAME}-${ENV}
  template:
    metadata:
      labels:
        app: ${APP_NAME}-${ENV}
    spec:
      containers:
        - name: ${APP_NAME}-${ENV}
          image: ${REGISTRY}/${REGISTRY_NAMESPACE}/${IMAGE_NAME}:${ENV}
          imagePullPolicy: Always
          ports:
            - containerPort: ${APP_PORT}
          envFrom:
            - secretRef:
                name: machine-secrets
          env:
            - name: APP_ENVIRONMENT
              value: "${ENV}"
```

Template variables filled from `ScaffoldConfig`:
- `${APP_NAME}` → `scaffold_config.app_name` (e.g., `example-app`)
- `${ENV}` → `scaffold_config.environment_label` (e.g., `stage`, `dev`, `prod`)
- `${REGISTRY}` → `containers.example.com`
- `${REGISTRY_NAMESPACE}` → `scaffold_config.registry_namespace`
- `${IMAGE_NAME}` → `scaffold_config.image_name`
- `${APP_PORT}` → `scaffold_config.app_port`

Volumes, configMaps, and additional env vars are added only if `scaffold_config.has_persistent_storage` or `scaffold_config.has_config_maps` are set.

#### B. Service Template

Based on `example-backend/resources/cae/services.yml`:

```yaml
apiVersion: v1
kind: Service
metadata:
  name: ${APP_NAME}-api-${ENV}
  namespace: ${NAMESPACE}
spec:
  selector:
    app: ${APP_NAME}-${ENV}
  ports:
    - protocol: TCP
      port: ${APP_PORT}
      targetPort: ${APP_PORT}
  type: LoadBalancer
```

#### C. Dockerfile Template (If Missing)

For Python/FastAPI projects (detected from `project-profile.md`):

```dockerfile
FROM python:3.11-slim AS app

WORKDIR /app

RUN useradd --create-home appuser \
    && apt-get update --fix-missing \
    && apt-get install --no-install-recommends -y build-essential curl \
    && rm -rf /var/lib/apt/lists/*

RUN chown appuser:appuser -R /app
COPY --chown=appuser:appuser requirements.txt ./
RUN python -m pip install --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

COPY --chown=appuser:appuser ./ ./

USER appuser

EXPOSE ${APP_PORT}

CMD ["fastapi", "run", "src/main.py", "--port", "${APP_PORT}"]
```

Note: The template includes `USER appuser` to pass the Security Agent's infrastructure scan (no root containers).

### Scaffolding for example-backend-v2 (Known Gap)

example-backend-v2 currently has:
- `Dockerfile` (exists, basic — no non-root user, no build-essential)
- **No** `resources/cae/` directory
- **No** CAE manifests

When `/deploy scaffold` is run in example-backend-v2, the agent will:
1. Generate `resources/cae/Deployment.yaml` from the template
2. Generate `resources/cae/services.yml` from the template
3. Flag the existing Dockerfile for Security Agent review (missing `USER` directive)
4. Offer to upgrade the Dockerfile to the hardened template

---

## 8. Environment Configuration

### Environment Matrix

| Setting | Dev | Prod |
|:---|:---|:---|
| Cluster URL | `https://api.np-rtp-01.cae.example.com:6443` | `https://api.np-rtp-01.cae.example.com:6443` (same cluster, different namespace) |
| Namespace | `example-app` (same as current stage) | `example-app` (or `example-app-prod` if separate) |
| Image Tag Strategy | `branch-sha` (e.g., `main-abc1234`) | `semver` (e.g., `v1.2.3`) |
| Security Mode | WARN (non-blocking) | GATE (blocking) |
| OAuth URL | `https://oauth-openshift.apps.np-rtp-01.cae.example.com/oauth/token/display` | Same |
| TLS Verify | `false` (self-signed certs) | `false` (same cluster) |
| Replicas | 1 | 2+ (configurable) |
| `imagePullPolicy` | `Always` | `Always` |

### Credential Sources

| Credential | Source | How |
|:---|:---|:---|
| OpenShift token | OAuth URL → user pastes `oc login` command | Agent prompts user to visit URL, extracts token from pasted command (same pattern as `open_ai_token_change.sh`) |
| Container registry auth | `docker login containers.example.com` | Agent checks login status, prompts if expired |
| App secrets (API keys, etc.) | Kubernetes Secrets (`machine-secrets`) | Already in cluster, referenced via `envFrom.secretRef` in Deployment.yaml |

**CRITICAL:** The agent NEVER stores, logs, or hardcodes any credentials. Tokens are ephemeral (pasted into terminal, used once, discarded). Registry auth is managed by Docker's credential store.

### Configuration File: `deploy.config.yaml`

Each project with CAE deployment should have a `deploy.config.yaml` at the project root:

```yaml
# deploy.config.yaml — Deployment Agent configuration
project_name: example-backend
app_name: example-app
dockerfile: Dockerfile_example
manifests_dir: resources/cae

registry:
  host: containers.example.com
  namespace: your-username
  image: example_app_author

environments:
  dev:
    cluster: https://api.np-rtp-01.cae.example.com:6443
    namespace: example-app
    tag_strategy: branch-sha
    security: warn
    replicas: 1
  prod:
    cluster: https://api.np-rtp-01.cae.example.com:6443
    namespace: example-app
    tag_strategy: semver
    security: gate
    replicas: 2

oauth_url: https://oauth-openshift.apps.np-rtp-01.cae.example.com/oauth/token/display
app_port: 8085
```

The scaffolding engine generates this file as part of the initial setup. If it doesn't exist, the agent reads values from `project-profile.md` and existing manifests.

---

## 9. Supervisor & Registry Updates

### A. `.cursorrules` — Add to Section 2 Routing Table

Add new section to the routing table:

```markdown
### ➤ DEPLOYMENT TRACK

| Shortcut | Agent | Inference Trigger |
|----------|-------|-------------------|
| `/deploy [env]` | Deployment Agent | "deploy to CAE", "push to staging", "ship it", "deploy to prod" |
| `/deploy scaffold` | Deployment Agent (scaffold mode) | "generate CAE manifests", "scaffold deployment" |
```

Also update the lifecycle flow comment in Section 2:

```markdown
> **Full Cue Lifecycle:** /spec → /code → /review → /sec → /deploy
```

### B. `rule_registry.md` — Add to Core Engineering Agents

Add to the Core Engineering Agents table:

```markdown
| **Deploy** | `/deploy` | All | Docker Build, Container Registry Push, CAE Deploy, oc Apply, Manifest Scaffolding, Security Gate | `docs/_ai_system/agents/agent-deploy.md` | ✅ Active |
```

Add to Capability Keywords:

```markdown
### Deployment Track
| Shortcut | Inference Keywords | Agent |
|----------|-------------------|-------|
| `/deploy` | `deploy`, `ship`, `release`, `CAE`, `OpenShift`, `oc apply`, `docker push`, `staging`, `production` | Deployment Agent |
```

### C. Supervisor — Security Auto-Invocation Logic

The Supervisor must add this routing logic when `/deploy` is triggered:

```
WHEN /deploy [env] is triggered:
  1. Load agent-deploy.md
  2. Agent performs pre-flight checks
  3. IF env == prod OR env == dev:
     Agent internally invokes Security Agent logic:
       - dev: security_mode = WARN
       - prod: security_mode = GATE
  4. Agent proceeds with deployment (or blocks based on gate)
```

This is NOT a separate Supervisor routing step — the Deploy Agent itself manages the security invocation as part of its pipeline. The Supervisor just loads `agent-deploy.md`.

---

## 10. Definition of Done

- [ ] `agent-deploy.md` created with full pipeline, pre-flight checks, and scaffolding engine
- [ ] Single file (not polyglot-split) — Docker/oc tooling is language-agnostic
- [ ] Pipeline: docker build → docker push → update Deployment.yaml → oc apply → verify rollout
- [ ] Pre-flight checks: docker, oc, credentials, manifests, git status
- [ ] Security integration: WARN for dev, GATE for prod, --sec-override for exceptions
- [ ] Scaffolding: generate Deployment.yaml, services.yml, Dockerfile from templates
- [ ] Templates derived from existing example-backend assets (Dockerfile_example, Deployment.yaml, services.yml)
- [ ] Environment configuration: dev vs prod matrix (cluster, namespace, tag strategy, security)
- [ ] `deploy.config.yaml` format defined for per-project deployment config
- [ ] Credential handling: OAuth token flow (no hardcoding), Docker registry auth, K8s secrets
- [ ] Image tag strategies: git-sha, timestamp, semver, branch-sha
- [ ] example-backend-v2 scaffolding gap documented (no resources/cae/, Dockerfile needs hardening)
- [ ] `.cursorrules` updated with `/deploy` routing entry in all projects
- [ ] `rule_registry.md` updated with Deployment Agent registration + capability keywords
- [ ] Handoff protocol defined (PAUSE and YOLO modes)
- [ ] Mitosis protocol defined (split scaffolding if >5000 tokens)
- [ ] Depends on Security Agent (`agent-security.md`) for gate behavior — does NOT duplicate security logic
- [ ] Does NOT use Terraform or Jenkins — direct docker + oc orchestration only

---

## 11. Step-by-Step Execution

### Phase 1: Create the Agent File

**Task:** Write `docs/_ai_system/agents/agent-deploy.md`

Contents:
1. Role & Identity section (The Shipper, shortcut, lifecycle position)
2. Triggers table (primary: `/deploy dev`, `/deploy prod`, `/deploy scaffold`)
3. Required Context section (project-profile, manifests, Dockerfile)
4. Pre-Flight Checks section (docker, oc, credentials, manifests, git status)
5. Security Integration section (WARN/GATE modes, `--sec-override`)
6. Deployment Pipeline section (build → push → update tag → apply → verify)
7. Scaffolding Engine section (templates, auto-detection, example-backend-v2 gap)
8. Environment Configuration section (dev vs prod matrix)
9. `deploy.config.yaml` specification
10. Credential Handling section (OAuth flow, registry auth, K8s secrets)
11. Image Tag Strategy section (git-sha, timestamp, semver, branch-sha)
12. Handoff Protocol (PAUSE: show plan + confirm, YOLO: auto-deploy)
13. Self-Maintenance / Mitosis Protocol

### Phase 2: Update Supervisor Routing

**Task:** Add `/deploy` to `.cursorrules` in all Cue-managed projects

Changes:
1. Add Deployment Track to Section 2 routing table
2. Add `deploy`, `ship`, `release`, `CAE`, `staging`, `production` to inference keywords
3. Document lifecycle flow: /spec → /code → /review → /sec → /deploy

### Phase 3: Update Rule Registry

**Task:** Update `docs/_ai_system/rule_registry.md`

Changes:
1. Add Deployment Agent to Core Engineering Agents table
2. Add Deployment Track to Capability Keywords section
3. Add inference keywords for routing

### Phase 4: Scaffold example-backend-v2

**Task:** Generate initial CAE manifests for example-backend-v2

Actions:
1. Create `resources/cae/Deployment.yaml` using template + example-backend pattern
2. Create `resources/cae/services.yml` using template
3. Create `deploy.config.yaml` for example-backend-v2
4. Flag existing Dockerfile for USER directive upgrade

### Phase 5: Create deploy.config.yaml for example-backend

**Task:** Codify example-backend's existing deployment config

Actions:
1. Create `deploy.config.yaml` in example-backend root
2. Values derived from existing Deployment.yaml, services.yml, and Dockerfile_example
3. Map current `stage` label to `dev` environment

### Phase 6: Validation

**Task:** Verify the agent integrates correctly

Checks:
1. `/deploy dev` routes correctly through Supervisor to agent-deploy.md
2. `/deploy prod` triggers Security Agent gate before proceeding
3. `/deploy scaffold` generates valid YAML manifests
4. Pre-flight checks catch missing tools and expired sessions
5. Image tag generation produces valid Docker tags
6. No conflicts with existing agents or shortcuts

---

## 12. Open Questions (For Review)

1. **Dev vs Stage naming:** example-backend currently uses `stage` as its environment label (e.g., `example-app-stage`). Should `/deploy dev` map to the existing `stage` environment, or should we create a separate `dev` namespace? **Recommendation:** Map `dev` → existing `stage` for now. Add true dev/prod split later.

2. **Rollback capability:** Should the agent support `/deploy rollback`? This would be `oc rollout undo deployment/${APP_NAME}`. **Recommendation:** Yes, add as a Phase 2 enhancement after initial agent is working. Document as a future capability.

3. **Multi-project deployment:** Should `/deploy` work across workspaces (deploy example-backend AND example-frontend in sequence)? **Recommendation:** Not initially. Each `/deploy` targets the current project. Multi-project orchestration is a future feature.

4. **Notification on deploy:** Should the agent post a message to Webex/Slack on successful deployment? **Recommendation:** Nice to have, defer. Add notification hook in Phase 2.

5. **deploy.config.yaml vs project-profile.md:** Should deployment config live in `deploy.config.yaml` (new file) or be added as a section in `project-profile.md`? **Recommendation:** Separate file. Deployment config is operational (cluster URLs, namespaces) while project-profile is developmental (tech stack, patterns). Different audiences, different change cadences.

---

## 13. Dependencies

### Hard Dependencies

| Dependency | Status | Impact if Missing |
|:---|:---|:---|
| Security Agent (`agent-security.md`) | Spec complete, not yet coded | Prod deployment gate won't work. Dev deployment still works (WARN is a no-op without the agent — just proceed). |
| `docker` CLI | Expected on developer machine | Cannot build or push images |
| `oc` CLI (OpenShift) | Expected on developer machine | Cannot apply manifests to CAE |
| `containers.example.com` access | Requires corporate VPN + registry auth | Cannot push images |
| CAE cluster access | Requires `oc login` with valid token | Cannot apply manifests |

### Soft Dependencies

| Dependency | Status | Impact if Missing |
|:---|:---|:---|
| `git` CLI | Expected on developer machine | git-sha tag strategy falls back to timestamp |
| `deploy.config.yaml` | Generated by scaffold or manually created | Agent falls back to project-profile.md + manifest inspection |

---

## Jira Tracking

- **Payload:** `.jira/pending/create-story-deploy-agent-[timestamp].json`
- **Type:** Story + 6 Tasks
- **Status:** Pending (run `/jira check` to review)
