# Design Visual References

> Store **design mockups** (Figma exports, wireframes, etc.) here for the Visual Analysis Protocol.
> This folder is project-specific and never synced from Cue Core.

## Purpose

When building new features or redesigning existing ones, add design mockups here so Cue agents can:
1. Match implementation to the intended design
2. Identify all required UI elements
3. Understand the target visual style

## Naming Convention

Use the feature slug:
- `[feature-slug].png` - Main design
- `[feature-slug]-mobile.png` - Mobile variant
- `[feature-slug]-dark.png` - Dark mode variant
- `[feature-slug]-states.png` - State variations

## Examples

```
design/
├── search-feature.png
├── search-feature-mobile.png
├── notifications-panel.png
├── notifications-panel-empty.png
└── settings-page.png
```

## Usage

When you run `/spec "Create Search Feature"` with a design reference, the Spec Agent will:
1. Check this folder for `search*.png`
2. Create a Visual Inventory listing all UI elements
3. Ensure the specification matches the design

## Export Tips (Figma)

- Export at **2x resolution** for clarity
- Include **padding/margins** in the export
- Export **individual components** AND **full-page views**
- Use **consistent background colors**
- Export **all states** (default, hover, active, disabled, error)
