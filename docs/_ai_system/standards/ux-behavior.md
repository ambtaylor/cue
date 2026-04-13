# UX Behavior Standards

> **Applies To:** React / Angular / Frontend projects (skip for Python / CUE / Backend-only)
> **Referenced By:** `agent-coding.md`, `agent-coding-angular.md`, `agent-review.md`, `agent-review-angular.md`, Supervisor Context Loading (UI work)
> **SYSTEM ROLE:** Guidelines for intuitive, self-describing UIs and progressive disclosure.
> **When to apply:** As a **second pass** after code is structurally complete. The Coding Agent builds clean architecture first; UX behavior (tooltips, empty states, help panels, disclosure logic) is layered on afterward.
> **Scope note:** Portal names, step labels, and feature names are project-specific.

---

## 1. Self-Describing UI Principles

> Users understand the system by using it, not by reading manuals.

### Goals

| Goal | Design Elements |
|------|----------------|
| **Feel Easy** | Accordion pattern hides complexity until needed; limited visible options reduce decision paralysis; color-coded sections enable instant categorization |
| **Feel Relaxing** | Generous whitespace reduces cognitive load; soft color palette; no modal interruptions; inline expansion keeps users in flow |
| **Self-Describing** | Clear section titles; icons reinforce meaning; inline status indicators; every action and state explains itself |

---

## 2. Required Self-Describing Elements

### 2.1 Empty State Guidance

When a section has no content, show helpful guidance:

```
┌─────────────────────────────────────────────────────────────┐
│ 📂 Manage Items                                   0 items   │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│              🎯 No items yet                                │
│                                                             │
│     Items help you organize your work.                      │
│     Create one to get started.                              │
│                                                             │
│     [+ Create Your First Item]                              │
│                                                             │
│     Or try our [📖 Quick Start Guide]                       │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Required elements:**
- Icon (contextual to section)
- Clear "nothing here" message
- Explanation of what belongs in this section
- Primary action button
- Link to documentation

**Implementation:**
```tsx
const emptyState: EmptyStateProps = {
  icon: <FolderIcon />,
  title: "No items yet",
  description: "Items help you organize your work. Create one to get started.",
  action: {
    label: "Create Your First Item",
    onClick: handleCreate
  },
  helpLink: {
    label: "Quick Start Guide",
    url: "/docs/quickstart"
  }
};
```

### 2.2 Contextual Help Panels

Every section MUST have a help toggle that explains purpose, requirements, and next steps:

```tsx
interface SectionHelpProps {
  title: string;
  description: string;
  requirements?: string[];
  nextSteps?: string[];
  links?: { label: string; url: string }[];
}
```

```tsx
const helpContent: HelpPanelProps = {
  title: "About This Section",
  description: "Create and manage your items.",
  requirements: [
    "A name for your item",
    "At least one category selected"
  ],
  nextSteps: [
    "After creation, configure settings",
    "Then add content to your item"
  ],
  links: [
    { label: "Full Documentation", url: "/docs" },
    { label: "Watch Tutorial", url: "/tutorials/create" }
  ]
};
```

### 2.3 Inline Field Hints

Every non-obvious form field MUST have helper text:

```tsx
<FormField
  label="Database Name"
  required
  placeholder="e.g., Customer Support KB"
  hint="A descriptive name visible to all users with access."
/>
```

**Variations:**
- Always visible (preferred for complex fields)
- Show on focus (acceptable for simple fields)
- Expandable "More info" (for detailed explanations)

### 2.4 Action Button Tooltips

Buttons with non-obvious actions MUST have tooltips explaining what happens:

```tsx
<Button
  tooltip="Push this version to production. Users will see these changes."
>
  Sync to Prod
</Button>
```

### 2.5 Status Explanations

Status indicators MUST be self-explaining on hover:

```tsx
<StatusIndicator
  status="synced"
  tooltip={{
    title: "✅ Synced",
    description: "This content matches production.",
    details: "Last synced: Jan 28, 2026 at 2:30 PM",
    action: "No action needed."
  }}
/>
```

### 2.6 Smart Navigation Tooltips

Left nav items SHOULD have rich tooltips:

**Levels:**
- Level A: Simple label (minimum)
- Level B: Rich with actions (recommended)
- Level C: Context-aware with state (advanced)

### 2.7 Guided First-Time Experience

New users SHOULD see a welcome walkthrough that highlights key areas and actions. Keep it skippable and concise (3–5 steps max).

### 2.8 Keyboard Shortcut Discovery

Shortcuts MUST be discoverable via a `?` key overlay showing available shortcuts grouped by category (Navigation, Actions, etc.).

---

## 3. Progressive Disclosure

> Show only what the user needs now; reveal more as they progress.

### 3.1 Content Depth Tiers

| Tier | What to Show | When |
|------|-------------|------|
| **Tier 1 (Portal headers)** | Portal title + short summary (count, status). No heavy content in collapsed state. | Always visible |
| **Tier 2 (Expanded portal)** | Sections, forms, tables. Summarize where possible (e.g., "3 items"). | When portal is expanded |
| **Tier 3–4 (Nested detail)** | Row expansion, sub-sections, advanced options. | On demand — only after user takes an action that implies they need this depth |

### 3.2 Reveal, Don't Hide Without Reason

- If something is **disabled**, show it with a clear reason (e.g., tooltip: "Complete setup first"). Prefer **revealing disabled elements** over hiding them, so users see what exists and what's needed.
- Exception: truly advanced or rarely used options may be hidden behind an "Advanced" or "More" toggle.

### 3.3 Summary vs. Detail Separation

- **Summary bar / status overview:** Global status, one or two key metrics, next suggested action. Keep it small and stable.
- **Portal content:** One concern per portal. All detailed content for that concern lives inside the portal, not in the summary bar. Don't duplicate detail in the summary.

### 3.4 Multi-Step Flow Progress

For flows with multiple steps:
- Show progress (e.g., "Step 2 of 4") and label steps clearly
- Enable the next step when the current one is satisfied
- Use clear copy: "Complete [X] to continue to [Y]"
- Step and portal names are app-specific; this logic applies regardless of naming

### 3.5 Progress State Persistence

- Use progress markers (e.g., `hasCompletedOnboarding`, `firstSearchDone`) to decide what to show or suggest next
- Persist markers in user preferences or backend so returning users see the appropriate level of disclosure
- When a user has already passed a step, don't re-show introductory content; show the next appropriate tier

---

## 4. Decision Flow (What to Show When)

When designing or implementing a screen, ask:

1. **Is this summary or detail?**
   Summary/always-visible status → summary bar. Detailed workflow → inside a portal or expandable area.

2. **What depth tier is this content?**
   Tier 1 = portal header only. Tier 2 = main content of the portal. Tier 3–4 = nested expansion.

3. **What is the enable condition?**
   If there is a prerequisite, show the element disabled with explanation until the condition is met; then enable.

4. **Is this part of a multi-step flow?**
   If yes, show progress, and enable the next step when the current one is complete.

5. **Do we have a progress marker for this state?**
   If the user has already passed this step, don't re-show intro content; show the appropriate next tier.

---

## 5. Integration With Other Standards

- **Design Principles (`design-principles.md`):** Portals are the Tier 1 container; accordion-first and no-modals rules still apply.
- **Module Architecture (`module-architecture.md`):** Portal order is stored in user preferences. Disclosure logic is independent of portal order.
- **Coding Agent (`agent-coding.md`):** Code structure is built first. UX behavior (this file) is applied as a second pass.

---

## 6. Implementation Priority

### Phase 1: Quick Wins (Must Have)
| Feature | Impact | Effort |
|---------|--------|--------|
| Empty state guidance | High | Low |
| Inline field hints | High | Low |
| Status explanations | High | Low |
| Action button tooltips | High | Low |

### Phase 2: Medium Investment (Should Have)
| Feature | Impact | Effort |
|---------|--------|--------|
| Contextual help panels | High | Medium |
| Rich nav tooltips | High | Medium |
| First-time walkthrough | High | Medium |

### Phase 3: Polish (Nice to Have)
| Feature | Impact | Effort |
|---------|--------|--------|
| Keyboard shortcuts panel | Medium | Medium |
| Section-specific walkthroughs | High | Medium |
| Context-aware tooltips | Medium | High |

---

## 7. UX Review Checklist

All features MUST include (verified during UX second pass):

- [ ] Empty state with guidance (icon, message, action, doc link)
- [ ] Helper text on form fields
- [ ] Tooltips on non-obvious actions
- [ ] Status indicators with explanations
- [ ] Section help panel content
- [ ] Keyboard shortcuts (if applicable)
- [ ] Disabled elements show reason and enable condition
- [ ] Multi-step flows show progress and clear next step
- [ ] Progress states persisted for returning users
- [ ] Content depth appropriate to tier (no detail in portal headers)

---

## 8. Anti-Patterns (DO NOT)

- Assume users know the workflow
- Leave empty states blank
- Use jargon without explanation
- Hide features without a discovery path
- Require documentation to use basic features
- Show error messages without solutions
- Duplicate detailed content in summary areas
- Hide disabled features without showing what's needed to enable them
