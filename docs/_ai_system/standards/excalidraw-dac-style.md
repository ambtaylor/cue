# Excalidraw DaC Style Standard

> **Applies To:** Excalidraw DaC track (`/dac spec|code|review --excalidraw` or `--e`)  
> **Companion:** `docs/_ai_system/agents/agent-excalidraw-dac.md`  
> **Purpose:** Consistent layout, palette, typography, and edge semantics for programmatic `.excalidraw` JSON authored under Cue.

---

## 1. Design Reference (Normative Visual Seed)

All diagrams SHOULD align with the reference topology aesthetic:

**Reference image (path):** `docs/architecture/dac design references/Diagram structure for dac agent.png`

From that reference, encode these **visual roles** (not pixel-perfect copies, but recognizable hierarchy):

| Role | Visual treatment | Typical Excalidraw mapping |
|------|------------------|---------------------------|
| **Primary topology** | Cyan-tinted nodes and primary links | `strokeColor` / `backgroundColor` in cyan family (see §3); main rectangles/ellipses; spine-to-leaf hierarchy |
| **Metadata / overlays** | Magenta-tinted boxes, logical annotations | Smaller rectangles or text blocks; dashed or lighter strokes optional |
| **Fine-grained labels** | Green-tinted port-style or detail labels | Small `text` elements, lower font size tier |
| **Special roles / protocol arcs** | Red accents | Selected edges or nodes (e.g., control plane, peering, exception paths) |
| **Grouped region** | Shaded / bounded area (e.g. “area” mesh) | Excalidraw **`frame`** or grouped elements with shared `groupIds` and subtle `backgroundColor` |
| **Outer context** | Labeled border (“UNDERLAY”-style) | Top-level **`frame`** enclosing the diagram with title text bound or adjacent |

**Layout:** Prefer **top-to-bottom** tiers: spine or aggregation layer at the **top**, dependencies and leaf endpoints toward the **bottom**. Primary names readable at a glance; config and ports subordinate.

**Geometry:** Prefer **rounded** rectangles (`roundness`: use Excalidraw roundness where applicable). Avoid sharp clutter; maintain whitespace between tiers.

---

## 2. Document & Version Pin

- **Root object:** MUST include `type: "excalidraw"`, `version` (integer), `source`, `elements`, `appState`, `files`.
- **Minimum supported `version`:** **`2`** — agents MUST emit `version: 2` unless a future standard revision raises this. Older exports MUST be normalized to this shape in Code phase.
- **`appState`:** Set `viewBackgroundColor` (typically `#ffffff` or team default). `gridSize` may be `null` for clean exports.

---

## 3. Palette (Stroke / Fill)

Use **consistent hex** values across a diagram. Adjust only for accessibility or print; document changes in the Diagram Change Specification.

| Token | Hex (suggested) | Use |
|-------|-----------------|-----|
| `primary-stroke` | `#0891b2` | Primary node outlines, main arrows |
| `primary-fill` | `#cffafe` | Primary node fills (light cyan) |
| `meta-stroke` | `#c026d3` | Metadata boxes, overlay boundaries |
| `meta-fill` | `#fae8ff` | Metadata fills (light magenta) |
| `label-detail` | `#16a34a` | Fine-grained / port / interface labels (text `strokeColor` or subtle boxes) |
| `accent-special` | `#dc2626` | Special roles, critical paths, protocol highlights |
| `neutral-stroke` | `#334155` | Default text and secondary structure when not using a role color |
| `group-shade` | `#f1f5f9` | Light fill inside grouped regions / frames |

**Contrast:** Text on filled shapes MUST remain readable (dark text on light fills or inverse with sufficient contrast).

---

## 4. Typography

| Tier | `fontSize` (typical) | Use |
|------|----------------------|-----|
| **Title / frame label** | 28–36 | Outer frame or diagram title |
| **Primary node label** | 20–24 | Main element names |
| **Secondary** | 16–18 | Subtitles inside nodes |
| **Detail / port** | 12–14 | Green-tier labels, technical annotations |

Prefer **`fontFamily` 1** (Virgil / hand-drawn) for consistency with Excalidraw defaults unless a project mandates otherwise.

---

## 5. Strokes, Roughness, and Opacity

- **`strokeWidth`:** Primary structure **2**; emphasis **3**; fine dividers **1**.
- **`roughness`:** **`0`** (architect) for formal diagrams; **`1`** only if matching informal sketch style in spec.
- **`opacity`:** Default **100**; use lower opacity only for non-essential guides (e.g. **40–70**), never for primary labels.

---

## 6. Layout & Alignment

- **Grid discipline:** Align node edges to a logical grid (e.g. multiples of **20** px) unless the spec requires organic layout.
- **Vertical tiers:** Separate tiers by at least **80–120** px vertical gap; horizontal sibling spacing at least **40** px.
- **Reading order:** Top-down, then left-to-right within a tier.
- **Avoid overlap** of text bounds; use `boundElements` to tie labels to shapes.

---

## 7. Frames and Groups

- **Outer frame:** One diagram SHOULD use a **`frame`** (or explicit outer `rectangle` with title) naming the diagram context (e.g. network underlay, system boundary).
- **Logical groups:** Use **`groupIds`** (same id in `groupIds` array on all members) for clusters that move together (e.g. “OSPF Area 0” style region).
- **Region shading:** Light `backgroundColor` on a large `rectangle` behind a group, sent to back (element order / z-index per Excalidraw ordering rules in Code phase).

---

## 8. Edges (Arrows / Lines)

- **Primary relationships:** Solid arrows, `strokeColor` primary-stroke, `strokeWidth` 2.
- **Logical or secondary links:** May use dashed `strokeStyle` where Excalidraw supports it; document in spec.
- **Special / protocol arcs:** `accent-special` stroke; may use thicker `strokeWidth`.
- **Labels on edges:** Small text near midpoint; prefer green tier for technical port/protocol labels.
- **Bindings:** When arrows connect to shapes, use `startBinding` / `endBinding` with valid element ids for maintainability.

---

## 9. Labeling Tiers

1. **Identity** — What the element is (primary name on the shape).
2. **Role** — One-line function or type (secondary font tier).
3. **Technical detail** — Ports, IPs, APIs, protocols (green tier, optional).
4. **Metadata** — Version, owner, notes (magenta-tier boxes or side annotations).

Do not duplicate the same string at multiple tiers unless the spec requires redundancy for dual-audience views.

---

## 10. Anti-Patterns

- Random colors per element without palette role assignment.
- Unlabeled arrows between named nodes.
- Text smaller than **12px** except in legends with zoom guidance.
- Mixing `roughness` 0 and 1 without spec approval.
- Floating text with no `boundElements` link to a parent shape when the text is a node label.
- Cluttered mesh with no grouping or frame for logical regions.

---

## 11. Traceability to DaC D4 (Informative)

Structurizr DaC uses D4 layers (L1–L4). For Excalidraw, mapping is **guidance only**:

| D4 layer | Excalidraw pattern |
|----------|-------------------|
| L1 System context | Outer frame + external actors as distinct shapes |
| L2 Containers / services | Primary cyan tier, clear vertical bands |
| L3 Components | Nested or adjacent rectangles inside a container group |
| L4 Dependencies | Fine-grained edges and green-tier endpoint labels |

This table does NOT require Structurizr tags or `workspace.dsl`; it helps Spec authors structure the Diagram Change Specification.
