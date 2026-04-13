# Self-Describing UI Standards

> **Applies To:** React / Angular / Frontend projects (skip for Python / CUE / Backend-only)
> **Referenced By:** `ux-behavior.md` (primary consumer), `agent-review.md`
> **SYSTEM ROLE:** Detailed implementation patterns for self-describing UIs.
> **Goal:** Users understand the system by using it, not by reading manuals.
> **See also:** `ux-behavior.md` — the consolidated UX behavior standard (progressive disclosure + self-describing UI) used by agents as the second-pass reference.

---

## The Three Goals

### 1. Feel Easy ✅
| Design Element | How It Contributes |
|----------------|-------------------|
| Accordion pattern | Hides complexity until needed |
| Limited visible options | Reduces decision paralysis |
| Generous whitespace | Reduces visual stress |
| Color-coded sections | Instant visual categorization |
| Progressive disclosure | User controls depth of engagement |

### 2. Feel Relaxing ✅
| Design Element | How It Contributes |
|----------------|-------------------|
| Negative space | "Breathing room" reduces cognitive load |
| Soft color palette | Not aggressive or alarming |
| No modal interruptions | User stays in flow |
| Inline expansion | No jarring page transitions |
| Clear visual hierarchy | Eye knows where to go |

### 3. Self-Describing 🎯
| What Works | Enhancement Needed |
|------------|-------------------|
| Section titles are clear | Some actions need context |
| Icons reinforce meaning | New users may not know workflow |
| Inline status indicators | Complex features lack explanation |
| Color coding aids scanning | Mental model isn't always explicit |

---

## Required Self-Describing Elements

### 1. Contextual Help Panels (In-Section)

**Every section MUST have a help toggle:**

```
┌─────────────────────────────────────────────────────────────┐
│ ✨ Create Use Case                              [?] Help ▾  │
├─────────────────────────────────────────────────────────────┤
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ 📘 About This Section                              [×]  │ │
│ │                                                         │ │
│ │ Create a new knowledge base for your AI assistant.     │ │
│ │                                                         │ │
│ │ **What you'll need:**                                   │ │
│ │ • A name for your use case                              │ │
│ │ • Sample documents (for optimization)                   │ │
│ │ • Category selection                                    │ │
│ │                                                         │ │
│ │ **What happens next:**                                  │ │
│ │ After creation, your system is auto-configured.        │ │
│ │                                                         │ │
│ │ [📖 Full Documentation] [▶️ Watch Tutorial]            │ │
│ └─────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

**Implementation:**
```tsx
interface SectionHelpProps {
  title: string;
  description: string;
  requirements?: string[];
  nextSteps?: string[];
  links?: { label: string; url: string }[];
}
```

---

### 2. Empty State Guidance

**When a section is empty, show helpful guidance:**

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

**Required Elements:**
- Icon (contextual to section)
- Clear "nothing here" message
- Explanation of what goes here
- Primary action button
- Link to documentation

---

### 3. Inline Field Hints

**Every non-obvious field MUST have helper text:**

```
Database Name *
┌─────────────────────────────────────────┐
│ e.g., Customer Support KB               │
└─────────────────────────────────────────┘
A descriptive name for your knowledge base.
This will be visible to all users with access.
```

**Variations:**
- Always visible (preferred for complex fields)
- Show on focus (acceptable for simple fields)
- Expandable "More info" (for detailed explanations)

---

### 4. Action Button Tooltips

**Buttons with non-obvious actions MUST have tooltips:**

```
                    ┌────────────────────────────────┐
[🔄 Sync to Prod] ←│ Push this version to production│
                    │ Users will see these changes   │
                    └────────────────────────────────┘
```

---

### 5. Status Explanations

**Status indicators MUST be self-explaining on hover:**

```
Status: ● Synced ─────────────────────┐
                                      │
        ┌─────────────────────────────┴───────────┐
        │ ✅ Synced                                │
        │ This content matches production.        │
        │ Last synced: Jan 28, 2026 at 2:30 PM    │
        │                                         │
        │ No action needed.                       │
        └─────────────────────────────────────────┘
```

---

### 6. Smart Navigation Tooltips

**Left nav items SHOULD have rich tooltips:**

```
┌──────────────────────────────────┐
│ 🏠 Home                          │
│ ─────────────────────────────── │
│ Your workspace                   │
│                                  │
│ • Create new items               │
│ • Manage existing ones           │
│ • Import content                 │
│                                  │
│ [Go to Home] [Learn more]        │
└──────────────────────────────────┘
```

**Levels:**
- Level A: Simple label (minimum)
- Level B: Rich with actions (recommended)
- Level C: Context-aware with state (advanced)

---

### 7. Guided First-Time Experience

**New users SHOULD see a welcome tour:**

```
┌─────────────────────────────────────────────────────────────┐
│  Welcome! Let's get you started.                  Step 1/5  │
│  ───────────────────────────────────────────────────────── │
│                                                             │
│  This is the Home page where you'll manage your work.       │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  [Highlighted: Create section]                      │   │
│  │        ↑                                            │   │
│  │   Start here to create your first item             │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  [Skip Tour]                      [Next →]                  │
└─────────────────────────────────────────────────────────────┘
```

---

### 8. Keyboard Shortcut Discovery

**Shortcuts MUST be discoverable via `?` key:**

```
┌─────────────────────────────────────────────────────────────┐
│ [?] Keyboard Shortcuts                                      │
├─────────────────────────────────────────────────────────────┤
│ Navigation                                                  │
│   ⌘ + 1    Go to Home                                      │
│   ⌘ + 2    Go to Settings                                  │
│                                                             │
│ Actions                                                     │
│   ⌘ + S    Save current changes                            │
│   ⌘ + N    Create new item                                 │
│   Esc      Close expanded section                          │
└─────────────────────────────────────────────────────────────┘
```

---

## Implementation Priority

### Phase 1: Quick Wins (Must Have)
| Feature | Impact | Effort |
|---------|--------|--------|
| Empty state guidance | ⭐⭐⭐⭐⭐ | Low |
| Inline field hints | ⭐⭐⭐⭐⭐ | Low |
| Status explanations | ⭐⭐⭐⭐ | Low |
| Action button tooltips | ⭐⭐⭐⭐ | Low |

### Phase 2: Medium Investment (Should Have)
| Feature | Impact | Effort |
|---------|--------|--------|
| Contextual help panels | ⭐⭐⭐⭐⭐ | Medium |
| Rich nav tooltips | ⭐⭐⭐⭐ | Medium |
| First-time user tour | ⭐⭐⭐⭐ | Medium |

### Phase 3: Polish (Nice to Have)
| Feature | Impact | Effort |
|---------|--------|--------|
| Keyboard shortcuts panel | ⭐⭐⭐ | Medium |
| Section-specific tours | ⭐⭐⭐⭐ | Medium |
| Context-aware tooltips | ⭐⭐⭐ | High |

---

## Review Checklist

All new features MUST include:

- [ ] Empty state with guidance
- [ ] Helper text on form fields
- [ ] Tooltips on non-obvious actions
- [ ] Status indicators with explanations
- [ ] Section help panel content
- [ ] Keyboard shortcuts (if applicable)

---

## Anti-Patterns (DO NOT)

❌ Assume users know the workflow
❌ Leave empty states blank
❌ Use jargon without explanation
❌ Hide features without discovery path
❌ Require documentation to use basic features
❌ Show error messages without solutions
