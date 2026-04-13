# IMPLEMENTATION PLAN: harden-update-script-fixes

> **REQUIRED AGENTS:** Spec -> Code -> Review
> **STATUS:** Coded — Ready for Review
> **COMPLEXITY:** 1 — Trivial
> **MODULE CATEGORY:** operations (ADE scripts)

## 1. Context & Goal

Fix 7 findings from a trust review of the ADE install/update scripts. The findings range from a HIGH-severity version comparison bug to INFO-level dead code. All changes are confined to three files in `scripts/`: `update-ade.ts`, `update-ade.mjs`, and `install-ade.ts`. The `.mjs` file must remain functionally identical to the `.ts` file (minus types).

## 2. Constraints

- All changes in `ADEv1/scripts/` only
- `update-ade.mjs` mirrors `update-ade.ts` (minus types)
- Do NOT change `FILES_TO_OVERWRITE` content
- Do NOT change behavior for target projects
- Test: `node scripts/update-ade.mjs` from a target project after changes

## 2A. Complexity Assessment

| Factor | Score | Rationale |
|--------|-------|-----------|
| Files | 1 | 3 files |
| State | 0 | No new state |
| Dependencies | 0 | Node stdlib only |
| Reversibility | 0 | Trivially revertible |
| User impact | 0 | Internal tooling |
| **Total** | **1** | **Trivial** |

## 3. Step-by-Step Execution

### Task 1: Add semver-aware compare function [HIGH — Finding #1]

**Files:** `update-ade.ts`, `update-ade.mjs`
**What:** Replace the string `>=` comparison at line 134 (`.ts`) / line 103 (`.mjs`) with a numeric semver compare. Write a `compareVersions(a, b)` helper that splits on `.`, parses each segment as integer, and compares numerically. Return -1/0/1.
**Done when:** `compareVersions("2.10", "2.4")` returns 1 (newer), and `compareVersions("2.4", "2.4")` returns 0.

### Task 2: Handle "unknown" / missing version [LOW — Finding #5]

**Files:** `update-ade.ts`, `update-ade.mjs`
**What:** Before the version comparison, treat `localVersion` values of `"unknown"`, `"0"`, or empty string as "always update" — skip the comparison and proceed to update. Similarly, if `sourceVersion` is `"unknown"`, warn and exit (don't overwrite with unknown).
**Done when:** A local version of `"unknown"` forces update. A source version of `"unknown"` exits with a warning.

### Task 3: Add runtime guard for PROJECT_PATHS_NEVER_DELETE [MEDIUM — Finding #2]

**Files:** `update-ade.ts`, `update-ade.mjs`
**What:** Before the copy loop, validate that no entry in `FILES_TO_OVERWRITE` has a `dest` that starts with (or equals) any prefix in `PROJECT_PATHS_NEVER_DELETE`. If a conflict is detected, log the conflict and exit non-zero. This is defense-in-depth — currently the lists don't overlap, but this prevents future regressions.
**Done when:** If someone added `docs/plans/foo.md` to `FILES_TO_OVERWRITE`, the guard would reject it.

### Task 4: Wrap file copy loop in try/catch [MEDIUM — Finding #3]

**Files:** `update-ade.ts`, `update-ade.mjs`
**What:** Wrap each `copyFileSync` + `mkdirSync` in the loop body in a try/catch. Collect errors into an array. After the loop, print a summary of successes and failures. Exit non-zero if any copies failed.
**Done when:** A permission error on one file doesn't crash the script; all other files are still attempted, and a summary is printed.

### Task 5: Unify PROJECT_PATHS_NEVER_DELETE between install and update [MEDIUM — Finding #4]

**Files:** `install-ade.ts`
**What:** Add the 4 entries present in `update-ade.ts` but missing from `install-ade.ts`:
- `docs/_ai_system/agents/special`
- `_ideation`
- `.ade/traces`
- `.ade/README.md`

**Done when:** Both lists are identical.

### Task 6: Add PROJECT_PATHS_NEVER_DELETE + runtime guard to .mjs [INFO — Finding #7]

**Files:** `update-ade.mjs`
**What:** Add the `PROJECT_PATHS_NEVER_DELETE` array and the runtime guard (from Tasks 3) to the `.mjs` file, keeping parity with `.ts`.
**Done when:** `.mjs` has the same constant and guard logic as `.ts`.

### Task 7: Remove dead code [INFO — Finding #6]

**Files:** `update-ade.ts`, `update-ade.mjs`
**What:** Remove the unused `__filename` and `__dirname` declarations.
**Done when:** No unused variables remain.

## 4. Definition of Done

- [ ] Version comparison is semver-aware (numeric, not lexicographic)
- [ ] "unknown" / missing versions handled gracefully
- [ ] Runtime guard prevents FILES_TO_OVERWRITE from touching protected paths
- [ ] File copy errors are caught, collected, and reported
- [ ] PROJECT_PATHS_NEVER_DELETE lists match between install and update scripts
- [ ] update-ade.mjs has full parity with update-ade.ts (minus types)
- [ ] No dead code (unused variables removed)
- [ ] `node scripts/update-ade.mjs` runs successfully from a target project

## 5. ADE Decision Trace

| File | Type | Purpose |
|------|------|---------|
| `.cursorrules` | Supervisor | Routing & language detection |
| `project-profile.md` | Standard | Tech stack constraints |
| `engineering-workflow.md` | Standard | Scope analysis & task decomposition |
| `agent-spec.md` | Agent | Specification protocol |
| `agent-review.md` | Agent (handoff) | Source of findings |
| `agent-ops-update.md` | Agent (handoff) | Update script protocol |
| `agent-ops-install.md` | Agent (handoff) | Install script protocol |

**Agent:** `agent-spec.md`
**Language Context:** REACT (TypeScript)

## Review Remediation Tasks

> **Source:** Review Agent — 2026-02-23. Non-blocking. Coding Agent addresses these when running `/code harden-update-script-fixes` or when user says "fix review findings."

| # | Severity | Summary | File | Fix |
|---|----------|---------|------|-----|
| 1 | WARN | ✅ `PROJECT_PATHS_NEVER_DELETE` defined but not enforced at runtime | `scripts/install-ade.ts` | **FIXED** — Added runtime guard before `FILES_TO_OVERWRITE` copy loop in `install()` (same pattern as `update-ade.ts:158-166`) |
| 2 | INFO | `compareVersions` silently passes non-numeric segments (NaN) | `scripts/update-ade.ts`, `scripts/update-ade.mjs` | Low priority — no action needed unless pre-release version tags are introduced. If addressed, add `isNaN` check and treat non-numeric segments as 0 or reject |
