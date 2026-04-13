# IMPLEMENTATION PLAN: dac-library-remediation

> **REQUIRED AGENTS:** Spec -> Code -> Review (per milestone)
> **STATUS:** Complete — All 4 Milestones Done
> **COMPLEXITY:** 4 — Complex
> **CATEGORY:** Toolkit (dac-toolkit + structurizr-toolkit refactoring)

## 1. Context & Goal

The dac-toolkit contains ~750 lines of custom regex-based Structurizr DSL parsing that duplicates functionality provided by the official Structurizr CLI (`validate`, `export -format json`, `push`). An exhaustive survey of the C4/Structurizr ecosystem confirmed:

- **Reading / validation / diffing:** The Structurizr CLI handles this authoritatively. Custom regex is fragile and misses edge cases (escaped quotes, `!include`, `!const`, comments, multi-line descriptions).
- **DSL text mutation (upserts, removes):** No library exists in any language. The Structurizr ecosystem intentionally separates "DSL for humans" from "JSON for machines" with no reverse path. Custom mutation code is the only viable approach.

**Goal:** Replace custom regex-based *reading* with CLI delegation while keeping custom *writing* code. Abstract CLI invocation behind a shared helper so the CLI-to-vNext migration is a single-file change.

### Structurizr CLI Status

The Structurizr CLI was archived Feb 4, 2026 (latest: v2025.11.09). The replacement "Structurizr vNext" provides the same commands (`validate`, `export`, `push`, `pull`). The shared helper centralizes CLI binary discovery so vNext migration is a one-line path change.

### What Changes vs. What Stays

| Category | Files | Action |
|----------|-------|--------|
| **Replace with CLI** | `validate_dsl.py` (structural checks), `read_architecture_state.py`, `diff_dsl.py`, `push_workspace.py` | Delegate to CLI; regex fallback if CLI absent |
| **Keep as custom** | `upsert_container.py`, `upsert_component.py`, `define_relationship.py`, `remove_element.py`, `_dsl_parser.py` (mutation helpers) | Add post-mutation CLI validation |
| **Refactor** | `render_dsl.py` | Use shared helper, fix `shell=True` |
| **Prune** | `_dsl_parser.py` (reading constants) | Remove unreferenced regex constants |
| **Update** | `dac-toolkit/SKILL.md`, `structurizr-toolkit/SKILL.md` | Document CLI prerequisite + fallback |
| **Already correct** | `health_check.py`, `dac-discovery-toolkit/*` | No changes needed |

---

## 2. Architecture & Patterns

### Pattern: Toolkit Refactoring

This plan modifies existing toolkits (dac-toolkit, structurizr-toolkit) per the service-toolkit standard. No new toolkits, agents, or registry entries are created.

### Shared CLI Helper Pattern

A new internal module `_structurizr_cli.py` centralizes all Structurizr CLI invocation:

```
.cursor/skills/dac-toolkit/tools/
├── _structurizr_cli.py    # NEW — shared CLI helper
├── _dsl_parser.py         # MODIFIED — remove unused reading constants
├── validate_dsl.py        # MODIFIED — CLI for structural, keep style-guide regex
├── read_architecture_state.py  # MODIFIED — CLI JSON export
├── diff_dsl.py            # MODIFIED — CLI JSON export
├── upsert_container.py    # MODIFIED — add post-mutation validation
├── upsert_component.py    # MODIFIED — add post-mutation validation
├── define_relationship.py # MODIFIED — add post-mutation validation
├── remove_element.py      # MODIFIED — add post-mutation validation

.cursor/skills/structurizr-toolkit/tools/
├── push_workspace.py      # MODIFIED — CLI push
├── render_dsl.py          # MODIFIED — use shared helper
```

### Fallback Strategy

Every refactored tool checks `find_cli()` at runtime. If CLI is absent, falls back to current regex with a warning in the response. This ensures:
1. No environment breaks for users without CLI installed
2. Graceful degradation path
3. CI environments can install CLI for full fidelity

---

## 2A. Complexity Assessment

| Factor | Score | Rationale |
|--------|-------|-----------|
| **Files** | 2 | 13 files touched (1 new, 10 modified, 2 docs) |
| **Integration** | 0 | Internal only — no Supervisor, Registry, or agent changes |
| **Service** | 1 | Existing service expansion (adding CLI delegation) |
| **Reversibility** | 0 | Trivial — regex fallback built in; any phase independently revertible |
| **Impact** | 1 | DaC agents consume these tools |
| **TOTAL** | **4** | **Complex** — Bailout plan mandatory |

### Rigor Level

- Full plan with milestones and increments
- Bailout plan mandatory (Section 3A)
- Milestone isolation: one milestone per Code Agent chat
- Review between milestones recommended

---

## 3. Proposed File Structure

### New Files
- [x] `.cursor/skills/dac-toolkit/tools/_structurizr_cli.py` (~155 lines)

### Modified Files
- [x] `.cursor/skills/dac-toolkit/tools/validate_dsl.py`
- [x] `.cursor/skills/dac-toolkit/tools/read_architecture_state.py`
- [x] `.cursor/skills/dac-toolkit/tools/diff_dsl.py`
- [x] `.cursor/skills/dac-toolkit/tools/upsert_container.py`
- [x] `.cursor/skills/dac-toolkit/tools/upsert_component.py`
- [x] `.cursor/skills/dac-toolkit/tools/define_relationship.py`
- [x] `.cursor/skills/dac-toolkit/tools/remove_element.py`
- [x] `.cursor/skills/dac-toolkit/tools/_dsl_parser.py`
- [x] `.cursor/skills/structurizr-toolkit/tools/push_workspace.py`
- [x] `.cursor/skills/structurizr-toolkit/tools/render_dsl.py`

### Documentation Files
- [x] `.cursor/skills/dac-toolkit/SKILL.md`
- [x] `.cursor/skills/structurizr-toolkit/SKILL.md`

---

## 3A. Bailout / Rollback Plan

**Risk profile:** LOW — every phase has a built-in fallback.

### Per-Phase Rollback

| Phase | Rollback Method | Data Loss Risk |
|-------|----------------|----------------|
| Milestone 1 (CLI helper + validate) | `git checkout` the 2 files | None |
| Milestone 2 (read + diff) | `git checkout` the 2 files | None |
| Milestone 3 (mutation + push + render) | `git checkout` the 7 files | None |
| Milestone 4 (prune + docs) | `git checkout` the 3 files | None |

### Full Rollback

If the entire CLI integration approach proves unworkable:
1. `git checkout` all modified files to pre-remediation state
2. The shared `_structurizr_cli.py` is a new file — simply delete it
3. No database, config, or infrastructure changes to revert
4. No registry entries to remove (no new toolkits/agents created)

### Fallback Guarantees

- Every tool that delegates to CLI checks `find_cli()` first
- If CLI returns `None`, the tool uses existing regex logic with a warning
- The warning tells the user to install CLI for full fidelity
- Post-mutation validation failures are warnings, not blockers

---

## 4. Definition of Done

- [x] `_structurizr_cli.py` shared module created with `find_cli()`, `cli_validate()`, `cli_export_json()`, `cli_push()`
- [x] `validate_dsl.py` delegates structural checks to CLI; style-guide checks remain as regex
- [x] `read_architecture_state.py` uses CLI JSON export instead of regex parsing
- [x] `diff_dsl.py` uses CLI JSON export instead of duplicate regex parsing
- [x] All 4 mutation tools call `cli_validate()` after writing DSL
- [x] `push_workspace.py` delegates On-Premises push to CLI push
- [x] `render_dsl.py` uses shared CLI helper; `shell=True` eliminated
- [x] `_dsl_parser.py` has no unreferenced reading regex constants
- [x] Both SKILL.md files document CLI prerequisite and fallback behavior
- [x] All tools fall back to regex when CLI is not installed (no environment breaks)
- [x] All subprocess calls use `shell=False` with argument lists
- [x] No new dependencies added (CLI is external, subprocess is stdlib)

---

## 5. Step-by-Step Execution

### Milestone 1: Foundation — Shared CLI Helper + Validate Refactor

**Demo sentence:** "After this milestone, `dac_validate` uses the Structurizr CLI for structural checks while keeping Cue style-guide regex checks, and falls back gracefully if CLI is absent."

**Estimated lines:** ~180 new/changed

| # | Increment | Input | Output | Verify | Est. Lines |
|---|-----------|-------|--------|--------|------------|
| 1.1 | Create `_structurizr_cli.py` with `find_cli()` | (none) | `str \| None` — path to CLI binary | Unit: returns path when CLI exists, None when absent | ~30 |
| 1.2 | Add `cli_validate(dsl_path)` to shared module | DSL file path | `{"success": bool, "errors": list[str], "raw_output": str}` | Unit: valid DSL returns success=True; invalid DSL returns errors | ~30 |
| 1.3 | Add `cli_export_json(dsl_path, output_dir)` | DSL path + temp dir | Parsed JSON workspace dict | Unit: exports known DSL, verify JSON contains model.softwareSystems | ~35 |
| 1.4 | Add `cli_push(dsl_path, url, key, ws_id)` | DSL path + connection params | `{"success": bool, "message": str}` | Unit: mock subprocess, verify arg construction | ~25 |
| 1.5 | Refactor `validate_dsl.py` — CLI structural + regex style-guide | DSL file path | Validation result dict (structural + style findings) | Integration: validate known-good and known-bad DSL; fallback when CLI absent | ~60 |

---

### Milestone 2: Reading Tools — CLI JSON Export

**Demo sentence:** "After this milestone, `dac_read_architecture_state` and `dac_diff_dsl` parse DSL via CLI JSON export instead of regex, with regex fallback."

**Estimated lines:** ~160 changed

| # | Increment | Input | Output | Verify | Est. Lines |
|---|-----------|-------|--------|--------|------------|
| 2.1 | Refactor `read_architecture_state.py` — replace `_parse_dsl()` with CLI JSON export | DSL path | Architecture state dict (containers, components, relationships, views) | Integration: parse known DSL via CLI, compare output shape to current regex output | ~100 |
| 2.2 | Refactor `diff_dsl.py` — replace `_parse_elements()` with CLI JSON export | Two DSL paths | Diff report dict (added, removed, changed) | Integration: diff two known DSL files, verify correct delta detection | ~60 |

---

### Milestone 3: Mutation Validation + Push/Render Refactor

**Demo sentence:** "After this milestone, all mutation tools validate their output via CLI, push delegates to CLI push, and render uses the shared helper with shell=False."

**Estimated lines:** ~120 changed

| # | Increment | Input | Output | Verify | Est. Lines |
|---|-----------|-------|--------|--------|------------|
| 3.1 | Add post-mutation `cli_validate()` to `upsert_container.py` | Modified DSL (after upsert) | Validation warnings in response | Integration: upsert a container, verify CLI validation runs | ~15 |
| 3.2 | Add post-mutation `cli_validate()` to `upsert_component.py` | Modified DSL (after upsert) | Validation warnings in response | Integration: upsert a component, verify CLI validation runs | ~15 |
| 3.3 | Add post-mutation `cli_validate()` to `define_relationship.py` | Modified DSL (after define) | Validation warnings in response | Integration: define a relationship, verify CLI validation runs | ~15 |
| 3.4 | Add post-mutation `cli_validate()` to `remove_element.py` | Modified DSL (after remove) | Validation warnings in response | Integration: remove an element, verify CLI validation runs | ~15 |
| 3.5 | Refactor `push_workspace.py` — CLI push for On-Premises mode | DSL path + Structurizr connection | Push result dict | Integration: mock subprocess, verify CLI push arg construction | ~40 |
| 3.6 | Refactor `render_dsl.py` — use shared `find_cli()`, fix `shell=True` | DSL path + output format | Rendered image path | Verify: subprocess called with arg list (not shell string) | ~20 |

---

### Milestone 4: Cleanup — Prune Parser + Update Docs

**Demo sentence:** "After this milestone, `_dsl_parser.py` contains only mutation helpers, and both SKILL.md files document the CLI prerequisite."

**Estimated lines:** ~70 changed

| # | Increment | Input | Output | Verify | Est. Lines |
|---|-----------|-------|--------|--------|------------|
| 4.1 | Audit `_dsl_parser.py` — identify unreferenced reading constants | Grep results across all tool files | List of constants to remove | Verify: grep each constant name across all .py files in both toolkits | ~10 |
| 4.2 | Remove unreferenced constants from `_dsl_parser.py` | Audit list from 4.1 | Pruned file with only mutation helpers | Verify: all remaining functions/constants are imported somewhere | ~20 |
| 4.3 | Update `dac-toolkit/SKILL.md` | Current SKILL.md | Updated with CLI prerequisite, fallback behavior, vNext note | Review: documentation accuracy | ~20 |
| 4.4 | Update `structurizr-toolkit/SKILL.md` | Current SKILL.md | Updated with shared CLI helper note, vNext note | Review: documentation accuracy | ~20 |

---

## 5A. I/O Contracts — Shared CLI Helper

These are the canonical signatures for `_structurizr_cli.py`:

```python
def find_cli() -> str | None:
    """Locate structurizr-cli binary via shutil.which().
    Checks 'structurizr-cli' then 'structurizr'. Returns absolute path or None."""

def cli_validate(dsl_path: str) -> dict:
    """Run 'structurizr-cli validate -workspace <path>'.
    Returns {"success": bool, "errors": list[str], "raw_output": str}.
    Raises FileNotFoundError if dsl_path doesn't exist.
    Returns {"success": False, "errors": ["CLI not found"]} if CLI absent."""

def cli_export_json(dsl_path: str, output_dir: str | None = None) -> dict:
    """Run 'structurizr-cli export -workspace <path> -format json -output <dir>'.
    If output_dir is None, uses tempfile.mkdtemp() with cleanup.
    Returns parsed JSON workspace dict.
    Returns empty dict with error key if CLI absent or export fails."""

def cli_push(dsl_path: str, instance_url: str, api_key: str, workspace_id: int) -> dict:
    """Run 'structurizr-cli push -workspace <path> -url <url> -id <id> -key <key>'.
    Returns {"success": bool, "message": str}.
    Returns {"success": False, "message": "CLI not found"} if CLI absent."""
```

All functions:
- Use `subprocess.run()` with `shell=False`, `timeout=60`, `capture_output=True`
- Return structured dicts (never raise on CLI failure — callers check `success` field)
- Log CLI stderr to the response for diagnostics

---

## 6. Risk Register

| # | Risk | Likelihood | Impact | Mitigation |
|---|------|-----------|--------|------------|
| 1 | CLI not installed on user machine | Medium | Low | Regex fallback in every tool; warning in response |
| 2 | CLI archived, vNext not yet adopted | Low | Low | Shared helper centralizes binary name; one-line change for vNext |
| 3 | CLI JSON export format changes between versions | Low | Medium | Pin to known output structure; test against current format |
| 4 | Temp file cleanup failure in `cli_export_json` | Low | Low | Use `try/finally` with `shutil.rmtree()` |
| 5 | Performance regression from subprocess calls (~1-2s each) | Medium | Low | Post-mutation validation is advisory (warnings only); reading tools are not latency-critical |
| 6 | `shell=True` elimination changes behavior | Low | Low | Test argument construction; all args are simple strings (no special chars) |

---

## Cross-Phase Issue Register

| # | Phase Found | Severity | Description | Resolution Target | Status | Resolved In |
|---|-------------|----------|-------------|-------------------|--------|-------------|

*(Empty — populated during coding phase)*

---

## 7. Cue Decision Trace

> Auto-generated — records the Cue routing and rules active during this spec's creation.

| File | Type | Purpose |
|------|------|---------|
| `.cursorrules` | Supervisor | Routing & language detection |
| `cue-supervisor.mdc` | Supervisor Rule | Thin router condensed |
| `cue-engineering.mdc` | Engineering Rule | Scope, decomposition, build gates |
| `rule_registry.md` | Registry | System capabilities |
| `skills.yaml` | Registry | Existing toolkits |
| `agent-spec-cue.md` | Agent | Spec Agent protocol (CUE context) |
| `dac-architecture.md` | Standard | DaC methodology and lifecycle |
| `dac-style-guide.md` | Standard | DSL formatting and visual rules |
| `engineering-workflow.md` | Standard | Task decomposition, milestone isolation, build verification |
| `project-profile.md` | Standard | Project tech stack |
| `~/.cursor/plans/dac_library_remediation_4da1c193.plan.md` | Cursor Plan | Architectural input from prior planning chat |

**Agent:** `agent-spec-cue.md`
**Language Context:** CUE

---

## Jira Tracking

Story and sub-task payloads generated at `.jira/pending/create-story-dac-library-remediation-1773636620.json`.
