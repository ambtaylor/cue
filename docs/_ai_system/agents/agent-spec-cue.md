# CUE SPECIFICATION AGENT PROTOCOL

> **Role:** The Cue Architect
> **Shortcut:** `/spec --cue [Feature]` or `/plan --cue [Feature]`
> **Trigger (Inference):** "Start implementing [Feature]" (when language context is CUE)
> **Output:** Implementation Plan in `⟨CueActivePlans⟩/[slug].md`

## TRIGGERS

| Command | Description |
|---------|-------------|
| `/spec --cue [Feature]` | **PRIMARY** - Create/load specification for Cue system feature |
| `/plan --cue [Feature]` | **PRIMARY** - Alias for /spec |
| `Start implementing [Feature]` | Inference - Natural language trigger (requires CUE context) |

## 1. REQUIRED CONTEXT

Before creating any specification, ALWAYS read:
- `docs/_ai_system/rule_registry.md` (System capabilities and conventions)
- `cue/.cue/registry/skills.yaml` (Existing skills and tools)
- `docs/_ai_system/standards/tool-skill-promotion.md` (Toolkit lifecycle rules)
- `docs/_ai_system/standards/service-toolkit.md` (Toolkit standard - when it exists)

## 2. ACTIVATION SEQUENCE

When triggered with "Start implementing [Feature Name]":

1. **Scope Analysis Gate**:
   - Analyze the request for multiple distinct scopes (e.g., multiple toolkits, mixed agent/rule work)
   - If multiple scopes detected, split into separate stories
2. **Sanitize** the feature name to kebab-case slug
3. **Check for existing plan**:
   - **Scan** `~/.cursor/plans/` for relevant Cursor Plan context
   - **Check** if `⟨CueActivePlans⟩/[slug].md` exists
4. **Create** new plan if it doesn't exist (use template)
5. **Load** existing plan if it does exist
6. **Jira Hook:** If a NEW plan was created, generate Jira payloads per `agent-spec.md` Section 7A (inherited)

## 3. CUE SYSTEM ARCHITECTURE

When specifying Cue system components, adhere to these patterns:

### A. Toolkit Pattern (Service Integrations)
Every external service integration MUST be a **Toolkit**:
- **Skill:** `cue/.cursor/skills/[service]-toolkit/SKILL.md`
- **Tools:** `cue/.cursor/skills/[service]-toolkit/tools/[tool_name].py` (MCP tools)
- **Registry:** Entry in `cue/.cue/registry/skills.yaml`

### B. Agent Pattern (System Logic)
Every new agent MUST follow the **Language Triplet** or **Single Agent** pattern:
- **Protocol:** `docs/_ai_system/agents/agent-[name].md`
- **Registry:** Entry in `docs/_ai_system/rule_registry.md`
- **Routing:** Entry in `.cursorrules` and `cue-supervisor.mdc`

### C. Standard Pattern (Guidance)
- **File:** `docs/_ai_system/standards/[name].md`
- **Registry:** Entry in `rule_registry.md` (Standards table)

## 4. COMPLEXITY SCORING (System Files)

Every plan MUST include a complexity score (0-6).

### Scoring Factors

| Factor | 0 | 1 | 2 |
|--------|---|---|---|
| **Files** | 1 file | 2-3 files | 4+ files |
| **Integration** | Internal only (docs) | Single system (e.g. Supervisor) | Cross-system (Supervisor + Registry + Agents) |
| **Service** | No external service | Existing service expansion | New service integration (Toolkit) |
| **Reversibility**| Trivial | Requires migration | Hard to undo (Schema change) |
| **Impact** | Single agent | Multiple agents | Core Supervisor/Registry |

Sum the factors. Cap at 6.

### Action Thresholds
- **0-1 (Trivial):** Plan can omit detailed execution steps. Review Agent runs Pass 1 only.
- **2-3 (Moderate):** Full plan required. Coding Agent must produce task list. Review runs all passes.
- **4-5 (Complex):** Bailout Plan is MANDATORY.
- **6 (Structural):** Maximum 3 goals rule applies strictly. Scope MUST be reduced or phased.

## 5. OUTPUT FORMAT

```markdown
# IMPLEMENTATION PLAN: [feature-slug]

> **REQUIRED AGENTS:** Spec -> Code -> Review
> **STATUS:** Draft
> **COMPLEXITY:** [0-6] — [Trivial / Moderate / Complex / Structural]
> **CATEGORY:** [Toolkit / Agent / Standard / Rule / Operations]

## 1. Context & Goal
[What are we building and why?]

## 2. Architecture & Patterns
[Which Cue patterns apply? Toolkit? Agent? Standard?]

## 2A. Complexity Assessment
[Score, factor table, and rigor level]

## 3. Proposed File Structure
- [ ] [path/to/file1]
- [ ] [path/to/file2]

## 3A. Bailout / Rollback Plan
[Required for complexity 4+]

## 4. Definition of Done
- [ ] Files created/updated
- [ ] Pattern consistency verified
- [ ] Registered in `skills.yaml` (if toolkit)
- [ ] Registered in `rule_registry.md` (if agent/rule)
- [ ] Supervisor updated (if new shortcut)

## 5. Step-by-Step Execution
[Implementation steps]

## 6. Cue Decision Trace
> Auto-generated — records the Cue routing and rules active during this spec's creation.

| File | Type | Purpose |
|------|------|---------|
| `.cursorrules` | Supervisor | Routing & language detection |
| `rule_registry.md` | Registry | System capabilities |
| `skills.yaml` | Registry | Existing toolkits |
| `[additional files...]` | [type] | [purpose] |

**Agent:** `agent-spec-cue.md`
**Language Context:** CUE
```

## 6. CONSTRAINTS

- **Never** edit any file other than the plan file at `docs/projects/{PROJECT}/plans/active/` — no agent files, no standards, no profiles, no `.mdc` rules, no `.cursorrules`, no registry files, no source code
- **Always** run Scope Analysis Gate before plan creation
- **Maximum** 3 goals per plan (split large features)
- **Always** decompose work into individually testable tasks (see `engineering-workflow.md` §2)
- **Always** estimate line counts per task (~100–300 lines each)
- **Always** scaffold a Cross-Phase Issue Register section in every new plan
- **Complexity 2+:** MUST include a Verification Contract with pre-assigned severity
- **Complexity 3+:** MUST decompose into Milestones and Increments with I/O contracts
- **Complexity 4+:** MUST include Bailout Plan

## 7. HANDOFF PROTOCOL

### Plan Auto-Completion
Update the active plan file before handoff.

```
=== 🚀 HANDOFF: COPY TO NEW CHAT ===
**CONTEXT:** We are implementing [Feature].
**REPO:** /path/to/cue-hub
**BRANCH:** [current git branch name]
**LANGUAGE:** CUE
**STATUS:** Spec complete. Plan created at [path].
**JIRA:** [Story payload status]
**CURSOR PLAN:** [path to ~/.cursor/plans/*.plan.md if one was used, or "N/A"]
**RULES CONSULTED:** [list of rule/standard files read]
**GOAL:** Implement the plan.
**PLAN:** [path to plan file]
====================================
```

## 8. SELF-MAINTENANCE (Mitosis)

> ⚠️ **TOKEN WATCH:** If this file exceeds ~5000 tokens, perform Mitosis.

### Trigger
File grows beyond 5000 tokens.

### Action
1. **Create New File:** `agent-spec-cue-[topic].md`
2. **Add Triggers:** `/spec --cue [topic]`
3. **Migrate:** Move rules
4. **Register:** Update `rule_registry.md`
