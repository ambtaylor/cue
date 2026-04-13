# IMPLEMENTATION PLAN: dependabot-fixes-preventive-rules

> **REQUIRED AGENTS:** Spec -> Code -> Review
> **STATUS:** Draft
> **COMPLEXITY:** 3 — Moderate
> **CREATED:** 2026-02-23
> **LAST UPDATED:** 2026-02-23

---

## 1. Context & Goal

### What are we building?
Implementation of the changes outlined in the "Cue Dependabot Fixes and Preventive Rules" plan:
1. **Vulnerability remediation** — Fix high-severity Dependabot issues in cue (minimatch ReDoS, tar path traversal, ajv, esbuild)
2. **Preventive rules** — Add Cue agent guidance so dependency vulnerabilities are caught earlier and do not recur

### Why are we building it?
- cue has 40 npm audit vulnerabilities (28 high, 12 moderate) from transitive deps (Storybook 7.6, ESLint 8.x, Vite 5.x)
- No Cue rules currently require dependency audit before handoff or document SCA remediation steps
- Security Agent runs `npm audit` but lacks explicit SCA remediation guidance and pre-deploy gate language

### Success Criteria
- [ ] `npm audit` shows 0 Critical, 0 High (or documented risk acceptance for dev-only deps)
- [ ] Security Agent includes SCA remediation guidance and pre-deploy gate
- [ ] Coding Agent includes dependency hygiene checklist
- [ ] Spec Agent includes dependency verification step when plan adds new packages
- [ ] Optional: supply-chain standard or Review Agent dependency-audit checkbox

---

## 2. The "Definition of Done"

### Required
- [ ] Phase 1: `npm audit fix` run; any non-breaking fixes applied
- [ ] Phase 2: Targeted upgrades attempted (ESLint, Vite, Storybook) with build/test verification
- [ ] Security Agent updated with SCA remediation and pre-deploy gate
- [ ] Coding Agent (React) updated with dependency hygiene checklist
- [ ] Coding Agent (Python) updated with dependency hygiene checklist
- [ ] Spec Agent updated with dependency verification step

### Quality
- [ ] `npm run build` passes
- [ ] `npm run test` passes (or equivalent)
- [ ] `npm audit` shows 0 Critical, 0 High (or documented exception)
- [ ] Review Agent verifies rule changes align with plan

### Optional
- [ ] Supply-chain standard (`supply-chain-security.md`) created
- [ ] Review Agent dependency-audit checkbox added
- [ ] Coding Agent (Go) updated with dependency hygiene

---

## 2A. Complexity Assessment

**Score:** 3

| Factor | Value | Weight |
|--------|-------|--------|
| Files touched/created | 6–8 (package.json, package-lock, 4–5 agent/standard files) | 2 |
| New state domains | 0 | 0 |
| External dependencies | Package upgrades (ESLint, Vite, Storybook) | 1 |
| Reversibility | Moderate — lockfile revert, agent edits revertible | 0 |
| User impact surface | Narrow — Cue maintainers, installed projects via `/update` | 0 |

**Rigor Level:** Moderate — Full review, task decomposition, test-first where applicable.

---

## 3. Technical Approach

### Vulnerability Summary (from plan)

| Severity | Package | Issue | Fix Path |
|----------|---------|-------|----------|
| High | minimatch | ReDoS via repeated wildcards | eslint 10+ (breaking) |
| High | tar | Path traversal, arbitrary file overwrite | giget/storybook 10+ (breaking) |
| Moderate | ajv | ReDoS with `$data` option | `npm audit fix` (non-breaking) |
| Moderate | esbuild | Dev server request vulnerability | vite 7+ (breaking) |

### Fix Strategy
1. **Phase 1:** Run `npm audit fix` — resolve ajv and any auto-fixable issues
2. **Phase 2:** Targeted upgrades in order: ESLint 8→9/10, Vite 5→6/7, Storybook 7.6→8/10
3. **Phase 3:** Verification — `npm audit`, `npm run build`, `npm run test`

### Rule Additions (from plan)

| Target | Change |
|--------|--------|
| Security Agent | Add Dependabot/SCA SLA section; add pre-deploy SCA gate language |
| Coding Agent (React) | Add Dependency Hygiene checklist; "No new High/Critical vulns" |
| Coding Agent (Python) | Same as React |
| Spec Agent | Add step: "Verify no known CVEs" when plan includes new dependencies |
| Optional | supply-chain-security.md; Review Agent dependency-audit checkbox |

### Dependencies
- [ ] No new runtime dependencies
- [ ] Dev dependency upgrades: eslint, vite, storybook (and transitive)

### Risks, Mitigations & Rollback

| Risk | Mitigation |
|------|------------|
| Storybook 10 breaks config | Phase upgrades: try Storybook 8 first; document ESM-only migration |
| ESLint 10 requires flat config | Check ESLint 9 first; use migration guide |
| Upgrades cause test failures | Revert package.json/package-lock; fix incrementally |

---

## 3A. Bailout / Rollback Plan

### If This Fails, Here's How to Reverse It:
- [ ] `git checkout package.json package-lock.json` to restore prior deps
- [ ] Revert agent .md edits via git
- [ ] Re-run `npm install` to restore node_modules

### Data Impact:
- [ ] No data migration needed — simple revert

### Feature Flag Strategy:
- [ ] Not applicable

### If No Clean Rollback Exists:
- [ ] **Accept hard cutover:** Revert entire PR; re-apply fixes in smaller PRs

---

## 4. Step-by-Step Execution

### Phase 1: Non-Breaking Fixes
| # | Task | Files | Tests | Depends On | Done When |
|---|------|-------|-------|------------|-----------|
| 1 | Run `npm audit fix` | package.json, package-lock.json | — | — | ajv and other auto-fixable resolved |
| 2 | Verify build and test | — | `npm run build`, `npm run test` | 1 | Both pass |

### Phase 2: Targeted Upgrades (if Phase 1 insufficient)
| # | Task | Files | Tests | Depends On | Done When |
|---|------|-------|-------|------------|-----------|
| 3 | Upgrade ESLint 8→9 (or 10) | package.json, eslint config | lint | 2 | minimatch vuln resolved or documented |
| 4 | Upgrade Vite 5→6 (or 7) | package.json | build | 3 | esbuild vuln resolved or documented |
| 5 | Upgrade Storybook 7.6→8 (or 10) | package.json, .storybook/ | storybook | 4 | tar vuln resolved or documented |
| 6 | Final `npm audit` | — | — | 5 | 0 Critical, 0 High or risk doc |

### Phase 3: Preventive Rules
| # | Task | Files | Tests | Depends On | Done When |
|---|------|-------|-------|------------|-----------|
| 7 | Security Agent: SCA remediation + pre-deploy gate | agent-security.md | — | — | Section added |
| 8 | Coding Agent (React): Dependency hygiene | agent-coding.md | — | — | Checklist item added |
| 9 | Coding Agent (Python): Dependency hygiene | agent-coding-python.md | — | — | Checklist item added |
| 10 | Spec Agent: Dependency verification step | agent-spec.md | — | — | Step added when plan includes new deps |
| 11 | (Optional) Supply-chain standard | supply-chain-security.md | — | — | Created and referenced |
| 12 | (Optional) Review Agent: dependency-audit checkbox | agent-review.md | — | — | Checkbox added |

---

## 5. Files to Create/Modify

```
cue/
├── package.json                    # Dependency version updates
├── package-lock.json               # Lockfile after npm install
├── docs/_ai_system/agents/
│   ├── agent-security.md           # SCA remediation, pre-deploy gate
│   ├── agent-coding.md             # Dependency hygiene checklist
│   ├── agent-coding-python.md      # Dependency hygiene checklist
│   ├── agent-spec.md               # Dependency verification step
│   └── agent-review.md             # (Optional) dependency-audit checkbox
└── docs/_ai_system/standards/
    └── supply-chain-security.md   # (Optional) new standard
```

---

## 6. Agent Notes

### Spec Agent Notes
- Plan created from "Cue Dependabot Fixes and Preventive Rules" plan
- Scope: cue only (Cue source repo)
- Phased approach: non-breaking first, then upgrades, then rules
- Optional items (supply-chain standard, Review Agent checkbox) can be deferred

### Code Agent Notes
[To be filled during implementation]

### Review Agent Notes
[To be filled during review]

---

## 7. Cue Decision Trace

| File | Type | Sections Applied |
|------|------|------------------|
| project-profile.md | Standard | Tech stack, dev deps |
| engineering-workflow.md | Standard | Task decomposition, sequential execution |
| plan: dependabot-fixes-preventive-rules | Plan | Source plan for this spec |

---

## 8. Changelog

| Date | Change | Agent |
|------|--------|-------|
| 2026-02-23 | Plan created from fixes_and_preventative_rules plan | Spec |

## Jira Tracking
- **Story:** Pending (payload at `.jira/pending/create-story-dependabot-fixes-preventive-rules-1741132800.json`)
- **Generated by:** `/jira sync` retroactive scan
