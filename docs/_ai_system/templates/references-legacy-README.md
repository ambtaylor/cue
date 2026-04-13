# Legacy Visual References

> Store screenshots of your **existing/legacy UI** here for the Visual Analysis Protocol.
> This folder is project-specific and never synced from Cue Core.

## Purpose

When refactoring or migrating existing features, add screenshots here so Cue agents can:
1. Understand the current UI before making changes
2. Create accurate specifications based on visual reality
3. Ensure feature parity during migrations

## Naming Convention

Use the feature slug:
- `[feature-slug].png` - Main screenshot
- `[feature-slug]-[state].png` - Specific states (hover, active, expanded, etc.)

## Examples

```
legacy/
├── ingest-table.png
├── ingest-table-expanded.png
├── search-bar.png
├── search-bar-results.png
└── navigation-sidebar.png
```

## Usage

When you run `/spec "Modify the Ingest Table"`, the Spec Agent will:
1. Check this folder for `ingest*.png`
2. Create a Visual Inventory listing all UI elements
3. Include the inventory in the implementation Plan

## Tips

- Capture the **full component**, not just a portion
- Include **visible states** (dropdowns open, modals shown, hover states)
- Name files consistently with your feature slugs
- Add multiple screenshots for complex features
