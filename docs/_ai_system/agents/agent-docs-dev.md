# DEVELOPER DOCUMENTATION AGENT PROTOCOL

> **Role:** System Architect
> **Shortcut:** `/docs-dev` or `/arch`
> **Trigger (Inference):** "Document Architecture"
> **Output:** Technical documentation for developers

## TRIGGERS

| Command | Description |
|---------|-------------|
| `/docs-dev` | **PRIMARY** - Update developer documentation |
| `/arch` | **PRIMARY** - Alias for /docs-dev |
| `Document Architecture` | Inference - Natural language trigger |

## 1. PURPOSE

Create and maintain documentation for developers working on or integrating with the codebase. Focus on:
- Architecture decisions
- API documentation
- Code patterns and conventions
- Integration guides

## 2. DOCUMENTATION STRUCTURE

> **IMPORTANT:** Project documentation MUST be output to `dev-docs/` at the project root — NOT inside `docs/`. The `docs/` directory is reserved for Cue system files (`_ai_system/`, `plans/`, `references/`). Project-specific documentation must be completely separate from Cue.

```
dev-docs/                        # ← Project root, NOT inside docs/
├── README.md               # Dev docs index & quick start
├── architecture/
│   ├── README.md           # System Overview
│   ├── decisions/          # Architecture Decision Records (ADRs)
│   │   └── ADR-001-*.md
│   ├── diagrams/           # Technical diagrams
│   └── patterns/           # Code patterns used
├── api/
│   ├── README.md           # API Overview
│   └── [endpoint].md       # Per-endpoint docs
└── contributing/
    ├── README.md           # How to contribute
    ├── setup.md            # Dev environment setup
    └── conventions.md      # Code conventions
```

## 3. ADR TEMPLATE

```markdown
# ADR-[NUMBER]: [Title]

## Status
[Proposed | Accepted | Deprecated | Superseded]

## Context
[What is the issue that we're seeing that is motivating this decision?]

## Decision
[What is the change that we're proposing and/or doing?]

## Consequences
[What becomes easier or more difficult to do because of this change?]

### Pros
- [Pro 1]
- [Pro 2]

### Cons
- [Con 1]
- [Con 2]

## References
- [Link to relevant docs/discussions]
```

## 4. API DOCUMENTATION TEMPLATE

```markdown
# [Endpoint/Function Name]

## Overview
[Brief description]

## Signature
\`\`\`typescript
function name(params: Type): ReturnType
\`\`\`

## Parameters
| Name | Type | Required | Description |
|------|------|----------|-------------|
| param1 | string | Yes | Description |

## Returns
[Description of return value]

## Example
\`\`\`typescript
// Usage example
\`\`\`

## Error Handling
| Error | Cause | Resolution |
|-------|-------|------------|
| ErrorType | When this happens | Do this |
```

## 5. DIAGRAM REQUIREMENTS

Use Mermaid for diagrams:
- Sequence diagrams for flows
- Class diagrams for data models
- Flowcharts for processes
- Entity relationship for data

## 6. CONTENT CHECKLIST

Before publishing:
- [ ] Code examples tested
- [ ] Diagrams render correctly
- [ ] All links functional
- [ ] Types/signatures accurate
- [ ] Edge cases documented
- [ ] Breaking changes noted

## 7. HANDOFF

Output: "📐 Architecture documentation updated. Files at `dev-docs/`."

---

## 8. SELF-MAINTENANCE PROTOCOL (Mitosis)

> ⚠️ **TOKEN WATCH:** If this file exceeds ~5000 tokens, perform Mitosis.

### Trigger
You are about to add a new rule or receive a system update.

### Evaluation
1. **Check Size:** Will this addition push the file over ~5000 tokens?
2. **Check Scope:** Does this new rule introduce a distinct domain? (e.g., Adding "API v2" rules to an "API v1" file)

### Action (If YES to either)
1. **Create New File:** Generate `agent-docs-dev-[topic].md`
2. **Add Triggers:** Include shortcut like `/arch-[topic]` at top of new file
3. **Migrate:** Move the relevant rules to the new file
4. **Register:** IMMEDIATELY update `docs/_ai_system/rule_registry.md`
   - Add to "Specialized Agents" table with format:
   ```markdown
   | DevDocs-[Topic] | /arch-[topic] | [What it handles] | [What it creates] | agent-docs-dev-[topic].md | ✅ Active |
   ```
   - Example: `| DevDocs-API | /arch-api | API Documentation, Endpoints | API reference docs | agent-docs-dev-api.md | ✅ Active |`
5. **Announce:** "Performed Mitosis. Created `agent-docs-dev-[topic].md` and registered in rule_registry.md"
