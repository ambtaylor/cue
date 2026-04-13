# IMPLEMENTATION PLAN: excalidraw-dac-agent

> **REQUIRED AGENTS:** Spec → Code → Review  
> **STATUS:** Code complete (awaiting Review)  
> **COMPLEXITY:** 4 — Complex (cross-system routing + new standard + full agent protocol)  
> **CATEGORY:** Agent + Rule + Standard  

## 1. Context & Goal

Add an **Excalidraw** variant to Cue’s **Diagrams-as-Code (DaC)** track so agents can author **valid `.excalidraw` JSON** (programmatic rectangles, ellipses, diamonds, arrows/lines, text, groups, frames) with **consistent layout and visual hierarchy**, following the same *lifecycle mindset* as Structurizr DaC (spec → implement → review), but **without** Structurizr DSL or `dac-toolkit` / `dac_validate`.

**In scope:** routing shortcuts, `rule_registry.md` registration, full protocol under `docs/_ai_system/agents/`, slim Task prompt under `.cursor/agents/`, and a **design standard** derived from the reference image.

**Explicitly out of scope (this plan):**

- ExampleApp demo diagrams (separate follow-on task using this agent).
- New MCP toolkit or automated JSON linter (optional future); Code phase may use manual `jq`/JSON parse checks only.
- `/dac deploy` equivalent for Excalidraw (no Structurizr push); document as N/A unless the user later adds export/render tooling.

**Design reference (must be cited in the standard):**  
`docs/architecture/dac design references/Diagram structure for dac agent.png` — hierarchical top-to-bottom layout; outer labeled frame (“UNDERLAY”-style); **cyan** primary nodes/links; **magenta** metadata boxes and logical overlays; **green** fine-grained labels; **red** for special roles / protocol arcs; rounded geometry; clear primary names vs boxed config vs port-style labels; grouped / meshed connectivity patterns.

## 2. Architecture & Patterns

| Pattern | Application |
|--------|----------------|
| **Agent triplet (behavioral)** | Mirror **Cartographer → Draftsman → Inspector** *semantics* from `agent-spec-dac.md`, `agent-coding-dac.md`, `agent-review-dac.md`, but implement as **one canonical protocol file** `agent-excalidraw-dac.md` with clearly labeled sections **Spec phase / Code phase / Review phase** so maintenance stays aligned with user’s “combined agent” file list. |
| **Slim Task prompt** | `.cursor/agents/excalidraw-dac.md` — under **2000 words**; points to full protocol; states output constraints per phase (spec = diagram change spec only; code = `.excalidraw` edits only; review = report + plan verification results only). |
| **New standard** | `docs/_ai_system/standards/excalidraw-dac-style.md` — layout, palette, typography, grouping, edge labeling, framing; references the PNG above. |
| **Routing** | Extend **DaC Track** in `.cursorrules` and `.cursor/rules/cue-supervisor.mdc`: support **`--excalidraw`** and **`--e`** alongside existing `/dac spec|code|review|deploy` verbs. |
| **Registry** | Add rows under **DaC Track** (and keyword inference table if present) in `docs/_ai_system/rule_registry.md`. |

**Orchestrator note:** `agent-orchestrator.md` currently lists `/dac spec/code/review/deploy` as a separate pipeline. Code phase should add a **one-line** note that `/dac … --excalidraw` (or `--e`) selects the Excalidraw protocol file — no change to phase ordering logic.

## 2A. Complexity Assessment

| Factor | Score | Rationale |
|--------|------:|-----------|
| Files | 2 | 6+ touched files (2 rules, registry, standard, 2 agent docs, optional orchestrator line). |
| Integration | 2 | Supervisor + registry + standards + agent docs must stay consistent. |
| Service | 0 | No new external service. |
| Reversibility | 1 | Routing changes are easy to revert; new standard is additive. |
| Impact | 1 | DaC track extension; not core polyglot code agents. |

**Sum:** **4 (Complex)** → **Bailout plan required**; **Verification contract required**; **milestones required** (complexity ≥ 3).

## 2B. Agent shape decision (for Code agent)

- **Single protocol file:** `docs/_ai_system/agents/agent-excalidraw-dac.md` contains all three phases.  
- **Single slim file:** `.cursor/agents/excalidraw-dac.md` used for **Spec, Code, and Review** dispatches when the Supervisor selects Excalidraw DaC; the Task envelope **must include the phase** (`PHASE: spec | code | review`) or the user shortcut must unambiguously imply it (`/dac spec --excalidraw` → spec).  
- **Naming:** Role names in prose may mirror DaC (**Cartographer / Draftsman / Inspector**) but file/registry naming stays **`excalidraw-dac`** to avoid collision with Structurizr agents.

## 3. Proposed File Structure

- [x] `docs/_ai_system/standards/excalidraw-dac-style.md` — **new** (design rules + palette + layout + reference image path).
- [x] `docs/_ai_system/agents/agent-excalidraw-dac.md` — **new** (full protocol; may exceed slim limit; include Excalidraw JSON subset, version pin, worked example).
- [x] `.cursor/agents/excalidraw-dac.md` — **new** (slim dispatcher; &lt; 2000 words).
- [x] `.cursorrules` — **update** (shortcut scan + DaC table: `--excalidraw`, `--e`).
- [x] `.cursor/rules/cue-supervisor.mdc` — **update** (mirror `.cursorrules` DaC Excalidraw entries).
- [x] `docs/_ai_system/rule_registry.md` — **update** (DaC table + inference keywords).
- [x] `docs/_ai_system/agents/agent-orchestrator.md` — **update** (optional one-line Excalidraw note under DaC bullet).
- [x] `docs/architecture/examples/minimal-excalidraw-dac.excalidraw` — **new** (minimal valid example for `json.tool` + Code reference).

**Not created by this plan (defer):** `agent-spec-excalidraw-dac.md` as a separate file — only if mitosis is needed later (token watch).

## 3A. Bailout / Rollback Plan

| Trigger | Action |
|---------|--------|
| Excalidraw schema ambiguity blocks valid files | Pin a **minimum supported `version`** in the standard; require agents to emit that version; document “known-good” minimal example in protocol appendix. |
| Slim file exceeds 2000 words | Move examples to `agent-excalidraw-dac.md` only; slim file keeps links and phase gates. |
| Routing conflicts with `--dac` | Treat **`--excalidraw` / `--e` as mutually exclusive with artifact-specific Structurizr deploy** in the same invocation; document precedence: phase verb first, then variant flag. |
| Rollback | Revert commits touching the files in §3; remove registry rows; no DB or binary migration. |

## 4. Definition of Done

- [x] Shortcuts documented and consistent: `/dac spec --excalidraw`, `/dac code --excalidraw`, `/dac review --excalidraw`, aliases `--e` for `--excalidraw` (same positions as other global modifiers in supervisor docs).
- [x] `rule_registry.md` lists Excalidraw DaC with file path and role summary.
- [x] Full protocol + standard + slim prompt exist; standard references the PNG reference.
- [x] Phase output constraints enforced in protocol (Spec: specification markdown only; Code: `.excalidraw` JSON only; Review: audit report only).
- [x] At least one **minimal valid** `.excalidraw` example committed at `docs/architecture/examples/minimal-excalidraw-dac.excalidraw` plus root-shape fragment in `agent-excalidraw-dac.md` Appendix C.
- [x] Verification contract below satisfied with evidence recorded in Result column (Code phase; Review may reaffirm).

## 5. Milestones & Increments

### Milestone 1 — Routing, registry, and visual standard

| Increment | I/O contract | Est. size |
|-----------|----------------|-----------|
| **M1-I1** | **Given** supervisor rules; **produces** updated shortcut lists and DaC table rows for `--excalidraw` / `--e`. | ~80–150 lines across 2 files |
| **M1-I2** | **Given** `rule_registry.md`; **produces** new DaC rows + inference keywords (“excalidraw”, “.excalidraw”, “whiteboard JSON”). | ~30–50 lines |
| **M1-I3** | **Given** reference PNG principles; **produces** `excalidraw-dac-style.md` with palette, hierarchy, frames, edge rules, labeling tiers. | ~150–280 lines |

### Milestone 2 — Agent protocol and slim prompt

| Increment | I/O contract | Est. size |
|-----------|----------------|-----------|
| **M2-I1** | **Given** style standard; **produces** `agent-excalidraw-dac.md` with Spec/Code/Review sequences, JSON validity checklist, anti-patterns, alignment notes to DaC D4 *concepts* (optional mapping table: L1–L4 → Excalidraw framing/grouping — **informative**, not normative for Structurizr). | ~400–900 lines |
| **M2-I2** | **Given** full protocol; **produces** `.cursor/agents/excalidraw-dac.md` (&lt;2000 words) with first-action read order and phase gates. | ~80–150 lines |
| **M2-I3** | **Given** orchestrator doc; **produces** one-line cross-reference for Excalidraw DaC variant. | ~1–3 lines |

## 6. Step-by-Step Execution (Code phase)

1. **Author `excalidraw-dac-style.md`** — Encode principles from the reference image: top-to-bottom tiers; outer frame with title; primary/magenta/green/red roles; rounded rects; mesh vs arc edges; grouping (Excalidraw `frame` / `groupIds` guidance); minimum font sizes and stroke widths for readability.
2. **Author `agent-excalidraw-dac.md`** —  
   - **Spec phase:** Discovery inputs (RFC, user brief, repo pointers) → structured **Diagram Change Specification** (elements to add/remove, relationships, layers, palette roles, frame title).  
   - **Code phase:** Translate spec → single `.excalidraw` file (or multi-file if spec demands — default single file); enforce JSON keys (`type`, `version`, `source`, `elements`, `appState`, `files` per current Excalidraw format); require unique element `id`s; document `boundElements`, `containerId`, arrow `points`, `startBinding`/`endBinding` rules at a *practical* level.  
   - **Review phase:** Parse JSON; run structural checks (schema subset); style conformance vs `excalidraw-dac-style.md`; spec-to-diagram traceability; produce Review report with severities (REJECT/WARN/INFO) analogous to `agent-review-dac.md`.
3. **Author `.cursor/agents/excalidraw-dac.md`** — Mandatory reads: full protocol + style standard; explicit forbidden edits per phase.
4. **Patch `.cursorrules` and `cue-supervisor.mdc`** — Add shortcuts to recognized list if required by hub pattern; extend DaC Track table with Excalidraw variant and agent file path; clarify deploy row: Structurizr only unless extended later.
5. **Patch `rule_registry.md`** — Register **Excalidraw DaC** (single protocol covering spec/code/review); file path column.
6. **Patch `agent-orchestrator.md`** — DaC bullet acknowledges Excalidraw variant flag.
7. **Self-verify:** `rg --excalidraw` / `rg excalidraw-dac` across hub; open slim file in editor for word count; paste minimal JSON through `python -m json.tool` or `jq .` in verification.

## 7. Verification Contract

| ID | Requirement | Severity | Result (Code 2026-03-26) |
|----|-------------|----------|---------------------------|
| V1 | `.cursorrules` documents `/dac spec|code|review` with `--excalidraw` and `--e` and points to `agent-excalidraw-dac.md` (or slim file that loads it) | REJECT | **PASS** — DaC table + modifiers + shortcut scan |
| V2 | `cue-supervisor.mdc` mirrors V1 entries (no contradictory routing) | REJECT | **PASS** |
| V3 | `rule_registry.md` includes Excalidraw DaC row(s) with correct `docs/_ai_system/agents/agent-excalidraw-dac.md` path | REJECT | **PASS** |
| V4 | `excalidraw-dac-style.md` exists and references `docs/architecture/dac design references/Diagram structure for dac agent.png` | REJECT | **PASS** — §1 reference path |
| V5 | `agent-excalidraw-dac.md` defines all three phases and forbidden cross-phase edits | REJECT | **PASS** — Global HARD table + Spec/Code/Review sections |
| V6 | `.cursor/agents/excalidraw-dac.md` exists and is ≤ 2000 words | REJECT | **PASS** — R1: 461 words |
| V7 | Minimal sample `.excalidraw` JSON in protocol (or committed example path documented in protocol) validates as JSON and opens in Excalidraw without error | REJECT | **PASS** — `docs/architecture/examples/minimal-excalidraw-dac.excalidraw`; R2 `json.tool` OK; Excalidraw open not re-run in CI (manual spot-check) |
| V8 | No accidental edit to Structurizr DaC agent files except shared docs if truly shared (prefer no edits to `agent-*-dac.md` triplet) | WARN | **PASS** — triplet untouched |
| V9 | `agent-orchestrator.md` mentions Excalidraw DaC flag if DaC section exists | WARN | **PASS** — DaC bullet extended |

### Verification commands (Code / Review)

```bash
# Word count for slim prompt (adjust path if needed)
wc -w .cursor/agents/excalidraw-dac.md

# JSON validity of embedded or example file
python -m json.tool docs/architecture/examples/minimal-excalidraw-dac.excalidraw > /dev/null

# Consistency grep
rg -n "excalidraw|--e" .cursorrules .cursor/rules/cue-supervisor.mdc docs/_ai_system/rule_registry.md
```

| ID | Command / check | Expected | Result |
|----|-------------------|----------|--------|
| R1 | `wc -w .cursor/agents/excalidraw-dac.md` | ≤ 2000 words | **PASS** — `461` words (2026-03-26, Code) |
| R2 | `python -m json.tool docs/architecture/examples/minimal-excalidraw-dac.excalidraw` | exit 0 | **PASS** (2026-03-26, Code) |
| R3 | `rg -n "excalidraw|--e" .cursorrules .cursor/rules/cue-supervisor.mdc docs/_ai_system/rule_registry.md` | all paths present | **PASS** — matches in all three files (2026-03-26, Code; workspace `rg` unavailable in sandbox, verified via editor search) |

## 8. Cross-Phase Issue Register

| ID | Severity | Finding | Owner phase | Status |
|----|----------|---------|-------------|--------|
| — | — | *(none yet)* | — | — |

## 9. Jira Tracking

_Generate payload via Jira hook on plan creation:_ Story **“Cue: Excalidraw DaC agent track (routing + protocol + standard)”** with sub-tasks aligned to M1/M2 increments.

## 10. Cue Decision Trace

| File | Type | Purpose |
|------|------|---------|
| `.cursor/agents/spec-cue.md` | Cue Spec slim | Output constraint; points to `agent-spec-cue.md` |
| `docs/_ai_system/agents/agent-spec-cue.md` | Cue Spec protocol | Template, complexity, plan location |
| `docs/_ai_system/standards/agent-shared-lifecycle.md` §12 | Standard | Subagent result shape |
| `docs/_ai_system/agents/agent-spec-dac.md` | Reference | DaC Spec pattern |
| `docs/_ai_system/agents/agent-coding-dac.md` | Reference | DaC Code pattern |
| `docs/_ai_system/agents/agent-review-dac.md` | Reference | DaC Review pattern |
| `docs/_ai_system/rule_registry.md` | Registry | DaC Track baseline |
| `.cursorrules` | Supervisor | DaC routing baseline |
| `docs/architecture/dac design references/Diagram structure for dac agent.png` | Reference | Visual design seed |

**Agent:** `agent-spec-cue.md` (via `.cursor/agents/spec-cue.md`)  
**Language context:** CUE  

## Execution State

| Milestone | Status |
|-----------|--------|
| M1 Routing, registry, standard | Done (Code 2026-03-26) |
| M2 Protocol + slim prompt + orchestrator touch | Done (Code 2026-03-26) |

---

## Task Log (for Code agent)

| # | Task | Files (est.) | Tests / checks | Status | Notes |
|---|------|----------------|----------------|--------|-------|
| 1 | Excalidraw style standard | `docs/_ai_system/standards/excalidraw-dac-style.md` | Readability review | Done | References PNG path §1 |
| 2 | Full agent protocol | `docs/_ai_system/agents/agent-excalidraw-dac.md` | JSON example valid | Done | Example file + Appendix C |
| 3 | Slim Task prompt | `.cursor/agents/excalidraw-dac.md` | `wc -w` ≤ 2000 | Done | 461 words |
| 4 | Supervisor routing | `.cursorrules`, `.cursor/rules/cue-supervisor.mdc` | `rg` / grep | Done | Excalidraw DaC rows + modifiers |
| 5 | Registry | `docs/_ai_system/rule_registry.md` | Manual | Done | DaC row, standards row, keywords |
| 6 | Orchestrator note | `docs/_ai_system/agents/agent-orchestrator.md` | Manual | Done | V9 satisfied |
| 7 | Minimal example | `docs/architecture/examples/minimal-excalidraw-dac.excalidraw` | `python -m json.tool` | Done | V7 / R2 |
