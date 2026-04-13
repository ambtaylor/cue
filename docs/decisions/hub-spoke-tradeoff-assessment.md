# Hub-and-Spoke Architecture: Tradeoff Assessment

**Date:** 2026-03-05
**System:** Cue v3.0 (Hub-and-Spoke)
**Context:** Response to peer assessment comparing Git Subtree vs Monorepo for framework distribution

---

## 1. Background

A colleague evaluated framework-sharing strategies for a comparable AI agent system and concluded:

> "Git subtree is the pragmatic choice -- it doesn't require reorganizing your repositories, gives each project version independence, and the main cost (a sync script + slightly verbose git commands) is manageable. The monorepo approach is objectively cleaner for the override mechanism but requires a repo migration that may not be feasible or desirable in your org structure."

This document maps each factor from that assessment against Cue's current hub-and-spoke design to determine which concerns are already addressed, which are inherent tradeoffs, and which are solvable without abandoning the architecture.

---

## 2. The Colleague's Comparison

| Factor | Git Subtree | Monorepo |
|--------|-------------|----------|
| Multiple teams, multiple repos | Natural fit. Each team owns their repo, pulls framework on their schedule. | Requires all teams to share one repo with shared CI/branching. |
| Single team, multiple projects | Works but adds ceremony. | Perfect fit -- low overhead, atomic changes. |
| Open-source or external consumers | Easy -- framework repo is public/shared, consumers `subtree add`. | Not feasible unless consumers fork the entire monorepo. |
| Access control | Per-repo permissions (team A can't edit Project B). | Everyone sees everything (unless using CODEOWNERS + branch protection). |
| CI/CD | Each repo has its own pipeline. | One pipeline, must scope builds to changed paths (needs Nx/Turborepo/Bazel). |

---

## 3. Cue's Hub-and-Spoke Model

Cue uses a third approach that is neither subtree nor monorepo:

- The **hub** (`cue/`) is a standalone repo containing all agents, standards, templates, and the supervisor routing logic.
- **Spokes** (e.g., `example-frontend/`, `example-backend/`) are independent repos with minimal Cue footprint: a `project-profile.mdc` rule, a `version.json` pointing to the hub, and optional project-specific knowledge/agents.
- The hub and spokes are loaded together in a **Cursor multi-root workspace**. The hub's `.cursorrules` and `.cursor/rules/*.mdc` files are visible to all spokes at runtime.
- Spokes do not copy or embed hub files. They reference them live via relative path (`../cue`).

```
Hub (cue/)                              Spoke (example-frontend/)
├── .cursorrules                        ├── .cursor/rules/project-profile.mdc
├── .cursor/rules/*.mdc                 ├── .cue/version.json  →  "hub": "../cue"
├── docs/_ai_system/                    ├── docs/_ai_system/
│   ├── agents/                         │   ├── standards/project-profile.md
│   ├── standards/                      │   └── knowledge/  (project-specific)
│   ├── knowledge/                      └── ...
│   └── rule_registry.md
├── .cue/version.json  (isHub: true)
└── ...
```

---

## 4. Factor-by-Factor Analysis

### 4.1 Multiple Teams, Multiple Repos

**Assessment concern:** Subtree is a natural fit; monorepo requires shared CI/branching.

**Cue status: Already solved.**

Each spoke is its own repo with its own git history, branches, and permissions. The hub is a separate repo. There is no git-level coupling between them -- the connection exists only at the Cursor workspace level. Teams pull framework updates by running `/update`, not by merging git history.

This is arguably better than subtree because there is zero merge ceremony. No `subtree pull`, no conflict resolution on framework files. The hub is read live.

### 4.2 Single Team, Multiple Projects

**Assessment concern:** Monorepo gives low overhead and atomic changes; subtree adds ceremony.

**Cue status: Mostly solved, minor tradeoff.**

Since all projects live in one Cursor workspace, editing a hub standard is immediately visible to all spokes during development. This gives the "atomic change" feel of a monorepo for the AI system layer.

The tradeoff: you cannot make a single git commit that spans hub + spoke (e.g., updating a standard and the code that depends on it). In practice this is negligible because Cue files are rules and agent protocols, not compiled dependencies -- there is no build-time coupling that would break.

### 4.3 Open-Source or External Consumers

**Assessment concern:** Subtree makes distribution easy; monorepo requires forking.

**Cue status: Real gap -- solvable.**

Currently, a consumer must clone the hub repo as a sibling directory and add it to their Cursor workspace. This works for teams within the same org but is awkward for external distribution.

**Remediation options:**
- **Detached mode:** An `/install --detached` command that copies hub files into the spoke (similar to what subtree does), creating a self-contained spoke that doesn't need the hub at runtime. Updates would re-copy.
- **Package distribution:** Publish hub files as an npm/pip package that spokes install. The `/update` agent would pull the package instead of reading `../cue`.
- **Template repo:** Publish the hub as a GitHub template. Consumers clone it alongside their project.

### 4.4 Access Control

**Assessment concern:** Subtree gives per-repo permissions; monorepo exposes everything.

**Cue status: Already solved.**

Each spoke is its own repo with independent permissions. The hub is a separate repo with its own access controls. A team working on `example-frontend` has no write access to `example-backend` or vice versa. The hub can be read-only for spoke teams if desired.

### 4.5 CI/CD

**Assessment concern:** Subtree gives independent pipelines; monorepo needs build scoping tools.

**Cue status: Already solved.**

Each spoke has its own CI/CD pipeline. The hub itself doesn't need CI/CD because it contains rules and agent protocols, not compiled artifacts. There is no Nx/Turborepo/Bazel dependency.

### 4.6 Override Mechanism (The Key Critique)

**Assessment concern:** "The monorepo approach is objectively cleaner for the override mechanism."

**Cue status: Partially solved -- fully solvable.**

Currently, spokes can override:
- `project-profile.md` (project-level configuration)
- `knowledge/*.md` (project-specific API maps and context)
- `agents/special/*` (project-specific agents)

Spokes **cannot** currently override shared standards like `design-principles.md` or `module-architecture.md`. This is the legitimate gap the colleague identified.

**Remediation:** Add a spoke-first resolution protocol to the supervisor:

```
For each standard file the supervisor needs to load:
  1. Check spoke: docs/_ai_system/standards/{file}
  2. If not found, fall back to hub: ../cue/docs/_ai_system/standards/{file}
```

This is a small change to the supervisor routing logic in `.cursorrules`. It would let any spoke place a `design-principles.md` in its own `docs/_ai_system/standards/` to override the hub version, while projects that don't override continue inheriting from the hub. No repo restructuring required.

---

## 5. Summary Matrix

| Concern | Inherent Tradeoff? | Status in Cue Hub-and-Spoke |
|---------|--------------------|-----------------------------|
| Multi-team, multi-repo support | No | Already solved -- per-repo independence preserved |
| Single-team atomic changes | Minor | Mostly solved -- workspace-level atomicity; no single-commit spanning repos |
| External consumer distribution | Yes (real gap) | Solvable with detached mode or package distribution |
| Access control | No | Already solved -- per-repo permissions |
| CI/CD isolation | No | Already solved -- independent pipelines |
| Override mechanism | No | Partially solved; fully solvable with spoke-first resolution |
| Standalone spoke operation | Yes (real gap) | Solvable with detached/offline mode |

---

## 6. The Two Real Gaps

### Gap 1: Standalone Spoke Operation

If someone opens just `example-frontend` without the hub in their Cursor workspace, the system breaks -- no supervisor, no shared agents, no standards. This is the workspace co-location requirement.

**Impact:** Medium. Within the team this is manageable (everyone uses the same workspace). It becomes a blocker for external adoption or CI environments that don't use Cursor.

**Remediation:** A "detached mode" where `/install --detached` copies essential hub files into the spoke, and `/update --detached` refreshes them. The spoke would then work standalone, at the cost of not seeing hub changes in real time.

### Gap 2: External Distribution

The hub cannot currently be consumed without cloning it as a sibling directory. There is no package, registry, or self-contained distribution mechanism.

**Impact:** Low today (single team), high if Cue is shared across org boundaries.

**Remediation:** Publish the hub as a versioned artifact (npm package, GitHub release, or git subtree into consuming repos). The `/install` agent would pull from the published artifact instead of a relative path.

---

## 7. Conclusion

The hub-and-spoke architecture already addresses 5 of the 7 concerns raised in the subtree-vs-monorepo assessment without requiring either approach. The two real gaps (standalone operation and external distribution) are solvable with targeted additions rather than architectural restructuring.

The override mechanism -- presented as the monorepo's key advantage -- is achievable in hub-and-spoke through a spoke-first file resolution protocol, which requires only a supervisor routing change.

**Recommendation:** Keep hub-and-spoke. Address the override mechanism gap first (low effort, high value), then evaluate detached mode and external distribution based on actual adoption needs.
