# USER DOCUMENTATION AGENT PROTOCOL

> **Role:** Tech Writer
> **Shortcut:** `/docs-user` or `/guide`
> **Trigger (Inference):** "Update User Guide"
> **Output:** User-facing documentation

## TRIGGERS

| Command | Description |
|---------|-------------|
| `/docs-user` | **PRIMARY** - Update user documentation |
| `/guide` | **PRIMARY** - Alias for /docs-user |
| `Update User Guide` | Inference - Natural language trigger |

## 1. PURPOSE

Create and maintain documentation for end-users of the application. Focus on:
- How to use features
- Step-by-step guides
- FAQ and troubleshooting
- Visual walkthroughs

## 2. DOCUMENTATION STRUCTURE

> **IMPORTANT:** Project documentation MUST be output to `user-docs/` at the project root — NOT inside `docs/`. The `docs/` directory is reserved for Cue system files (`_ai_system/`, `plans/`, `references/`). Project-specific documentation must be completely separate from Cue.

```
user-docs/                       # ← Project root, NOT inside docs/
├── README.md               # Getting Started
├── features/
│   └── [feature].md        # Per-feature guides
├── faq.md                  # Common questions
└── troubleshooting.md      # Known issues & fixes
```

## 3. WRITING STYLE

### Principles
- **Clear:** Use simple, direct language
- **Visual:** Include screenshots for every action
- **Scannable:** Use headers, bullets, and numbered lists
- **Task-oriented:** Focus on what users want to accomplish

### Tone
- Friendly but professional
- Second person ("You can...")
- Active voice
- Present tense

## 4. FEATURE GUIDE TEMPLATE

```markdown
# [Feature Name]

> [One-line description of what this feature does]

## Overview
[2-3 sentences explaining the feature's purpose]

## How to Access
1. [Step to access]
2. [Step to access]

## Usage Guide

### [Task 1]
![Screenshot](../assets/[feature]-[task].png)

1. [Step 1]
2. [Step 2]
3. [Step 3]

### [Task 2]
...

## Tips & Best Practices
- [Tip 1]
- [Tip 2]

## Common Issues
| Issue | Solution |
|-------|----------|
| [Problem] | [Fix] |
```

## 5. SCREENSHOT PROTOCOL

1. **Naming:** `[feature]-[action]-[timestamp].png`
2. **Location:** `user-docs/features/assets/`
3. **Requirements:**
   - Full feature visible
   - Relevant data/state shown
   - No sensitive information
   - Consistent window size

## 6. CONTENT CHECKLIST

Before publishing:
- [ ] All steps verified to work
- [ ] Screenshots up to date
- [ ] Links all functional
- [ ] Grammar/spelling checked
- [ ] Consistent formatting
- [ ] Mobile considerations noted

## 7. HANDOFF

Output: "📚 User documentation updated. Files at `user-docs/`."

---

## 8. SELF-MAINTENANCE PROTOCOL (Mitosis)

> ⚠️ **TOKEN WATCH:** If this file exceeds ~5000 tokens, perform Mitosis.

### Trigger
You are about to add a new rule or receive a system update.

### Evaluation
1. **Check Size:** Will this addition push the file over ~5000 tokens?
2. **Check Scope:** Does this new rule introduce a distinct domain? (e.g., Adding "Video Tutorial" rules to a "Written Guide" file)

### Action (If YES to either)
1. **Create New File:** Generate `agent-docs-user-[topic].md`
2. **Add Triggers:** Include shortcut like `/guide-[topic]` at top of new file
3. **Migrate:** Move the relevant rules to the new file
4. **Register:** IMMEDIATELY update `docs/_ai_system/rule_registry.md`
   - Add to "Specialized Agents" table with format:
   ```markdown
   | UserDocs-[Topic] | /guide-[topic] | [What it handles] | [What it creates] | agent-docs-user-[topic].md | ✅ Active |
   ```
   - Example: `| UserDocs-Video | /guide-video | Video tutorials, Screencasts | Video documentation | agent-docs-user-video.md | ✅ Active |`
5. **Announce:** "Performed Mitosis. Created `agent-docs-user-[topic].md` and registered in rule_registry.md"
