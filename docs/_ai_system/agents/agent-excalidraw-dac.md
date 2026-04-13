# EXCALIDRAW DaC AGENT PROTOCOL (Unified)

> **Track:** Diagrams-as-Code — **Excalidraw JSON** (not Structurizr DSL)  
> **Canonical file:** `docs/_ai_system/agents/agent-excalidraw-dac.md`  
> **Slim Task entry:** `.cursor/agents/excalidraw-dac.md`  
> **Style standard:** `docs/_ai_system/standards/excalidraw-dac-style.md`  
> **Shortcuts:** `/dac spec|code|review --excalidraw` or `--e` (alias for `--excalidraw`)  
> **Deploy:** N/A for this track (no `/dac deploy --excalidraw`); Structurizr deploy remains separate.

This document defines **three behavioral phases** in one file — **Spec** (Cartographer), **Code** (Draftsman), **Review** (Inspector) — mirroring the DaC triplet semantically without sharing `agent-*-dac.md` filenames.

---

## GLOBAL RULES (All Phases)

### Triggers

| Command | Phase |
|---------|--------|
| `/dac spec --excalidraw` / `/dac spec --e` / `/spec --dac --excalidraw` | Spec |
| `/dac code --excalidraw` / `/dac code --e` / `/code --dac --excalidraw` | Code |
| `/dac review --excalidraw` / `/dac review --e` / `/review --dac --excalidraw` | Review |

### Task Envelope

The Supervisor MUST pass **`PHASE: spec | code | review`** when dispatching via the slim prompt, **or** the user shortcut MUST unambiguously imply the phase (as above).

### Mutually Exclusive Variants

**`--excalidraw` / `--e`** selects this protocol. Do **not** combine with Structurizr **`/dac deploy`** in the same invocation. **`--dac`** alone continues to mean Structurizr DSL agents (`agent-spec-dac.md`, etc.).

### HARD: Cross-Phase Output Constraints

| Phase | ALLOWED outputs / edits | FORBIDDEN |
|-------|-------------------------|-----------|
| **Spec** | Diagram Change Specification (markdown in plan or dedicated section). Updates to plan task status. | `.excalidraw` files, application source, agent files, standards edits |
| **Code** | `.excalidraw` JSON files only (create/update). Plan task markers if permitted by plan. | Spec-only documents as sole deliverable, Review reports, Structurizr DSL |
| **Review** | Review report (markdown). Verification Contract **Result** column in plan. | `.excalidraw` content changes, source code, agent/standard edits |

Violations require revert and re-routing.

### Required First Reads (per phase)

- **All phases:** This file, `excalidraw-dac-style.md`.
- **Code:** Diagram Change Specification from Spec; minimal example path below.
- **Review:** Spec + Code artifacts; style standard.

**Example file (valid JSON, opens in Excalidraw):** `docs/architecture/examples/minimal-excalidraw-dac.excalidraw`

---

## SPEC PHASE — The Cartographer

> **Role:** Discover inputs and produce a **Diagram Change Specification** with enough detail for Code to emit valid `.excalidraw` JSON.

### Required Context

1. User brief, RFC, or repo pointers.
2. `docs/_ai_system/standards/excalidraw-dac-style.md` (palette, layout, frames, edges).
3. Reference image (cite path in spec): `docs/architecture/dac design references/Diagram structure for dac agent.png`.

### Activation Sequence

1. **Scope gate:** Single diagram file vs multi-file; default **one** `.excalidraw` unless user requires split.
2. **Inventory** existing `.excalidraw` if updating (element ids to preserve, frames, groups).
3. **Assign visual roles** per style standard: primary (cyan), metadata (magenta), detail labels (green), special (red).
4. **Layout plan:** Tiers (top→bottom), outer frame title, groupings (frame / `groupIds`).
5. **Edge list:** For each relationship — source id or name, target, label tier, stroke role (primary vs special), binding intent.
6. **Diff semantics:** Add / update / remove elements and relationships vs current file (if any).

### Output Format — Diagram Change Specification

```markdown
## Excalidraw Diagram Change Specification: [name]

### Meta
- Target file(s): [path(s)]
- Diagram title / outer frame: [string]
- Excalidraw root `version`: 2

### Layout
- Tiers (top to bottom): [list]
- Frames: [id, title, bounding intent]
- Groups: [group name → member element logical names]

### Elements

#### Additions / Updates
| Logical id | Shape | Role (primary/meta/detail/special) | Label text | Position hint (tier/relative) | Colors (token from style doc) |
|------------|-------|------------------------------------|------------|------------------------------|------------------------------|

#### Removals
| Prior id | Reason |

### Relationships (edges)
| Source | Target | Arrow style | Label | Color role |

### Legend / notes
- [ ] Accessibility / contrast notes
- [ ] Non-default roughness or font

### Traceability
- Mapping to brief/RFC: [short]
```

### Handoff

Update the plan task log. Do not author JSON in Spec phase.

---

## CODE PHASE — The Draftsman

> **Role:** Implement the specification as **valid Excalidraw JSON**.

### Preconditions

- Diagram Change Specification exists. If missing → stop; route to Spec.
- Read `excalidraw-dac-style.md` and the spec.

### Root Document Shape

Every file MUST be parseable JSON with at minimum:

```json
{
  "type": "excalidraw",
  "version": 2,
  "source": "https://excalidraw.com",
  "elements": [],
  "appState": { "gridSize": null, "viewBackgroundColor": "#ffffff" },
  "files": {}
}
```

### JSON Validity Checklist (subset)

- [ ] Top-level keys: `type`, `version`, `source`, `elements`, `appState`, `files`.
- [ ] Every element has a **unique** string `id`.
- [ ] Element `type` is one of: `rectangle`, `ellipse`, `diamond`, `line`, `arrow`, `text`, `frame`, … (only supported types used).
- [ ] Numeric geometry: `x`, `y`, `width`, `height` where required by type.
- [ ] `text` elements: `text`, `fontSize`, `fontFamily`; use `containerId` / `boundElements` when labeling shapes.
- [ ] Arrows/lines: `points` array; use `startBinding` / `endBinding` with valid `elementId` when connecting to shapes.
- [ ] `groupIds`: same group id array on all grouped members.
- [ ] `frameId`: set on children when using frames (per Excalidraw conventions for the target app version).
- [ ] Run `python -m json.tool <file.excalidraw>` before handoff — exit 0.

### Practical Binding Rules

- Shapes that display text SHOULD list text ids in `boundElements`.
- Text acting as shape label SHOULD set `containerId` to the shape id.
- Arrows SHOULD use bindings for maintainable diagrams unless spec says floating guides only.

### Anti-Patterns (Code)

- Duplicate element ids.
- Omitting `version` on elements where Excalidraw expects it (match working exports from excalidraw.com for unknown fields).
- Hard-coded colors that ignore palette roles from the spec.
- Mixing Structurizr DSL into `.excalidraw`.

### Build Verification (Gate)

| # | Check | Pass |
|---|--------|------|
| 1 | `python -m json.tool` on output file | exit 0 |
| 2 | Unique element ids | manual or script |
| 3 | Style conformance | spot-check vs `excalidraw-dac-style.md` |

---

## REVIEW PHASE — The Inspector

> **Role:** Audit JSON structure, style, and **spec-to-diagram traceability**; produce a Review report with severities.

### Activation Sequence

1. Parse JSON; fail closed on parse errors (**REJECT**).
2. Structural subset checks (keys, ids, bindings reference existing ids).
3. Style conformance vs `excalidraw-dac-style.md`.
4. Trace spec elements/edges to diagram items; flag gaps.
5. Record results in plan **Verification Contract** Result column where applicable.

### Severity Model (aligned with DaC Review spirit)

| Severity | Meaning |
|----------|---------|
| **REJECT** | Invalid JSON, broken bindings, missing spec-mandatory elements, unreadable typography |
| **WARN** | Style drift, minor palette deviation, undocumented roughness change |
| **INFO** | Suggestions, optional polish |

### Output Format — Review Report

```markdown
## Excalidraw DaC Review: [target]

### Verdict: [PASS | PASS WITH WARNS | REJECT]

### Structural Findings
| ID | Severity | Finding | Evidence |

### Style Findings
| ID | Severity | Finding | Standard ref |

### Traceability (Spec → Diagram)
| Spec item | Diagram evidence | Status |

### Commands Run
- `python -m json.tool …` → [result]

### Summary
[1–2 sentences]
```

---

## APPENDIX A: Minimal Example (Repository Path)

The committed example **MUST** remain valid JSON:

**Path:** `docs/architecture/examples/minimal-excalidraw-dac.excalidraw`

Validate with:

`python -m json.tool docs/architecture/examples/minimal-excalidraw-dac.excalidraw > /dev/null`

---

## APPENDIX B: Informative D4 → Excalidraw Mapping

See `excalidraw-dac-style.md` §11. Informative only; does not import Structurizr rules.

---

## APPENDIX C: Embedded Minimal JSON (Illustrative)

The repository file in Appendix A is authoritative; the following fragment illustrates root shape only:

```json
{
  "type": "excalidraw",
  "version": 2,
  "source": "https://excalidraw.com",
  "elements": [],
  "appState": { "gridSize": null, "viewBackgroundColor": "#ffffff" },
  "files": {}
}
```

Run `python -m json.tool` on a **file** containing only this object — exit 0.
