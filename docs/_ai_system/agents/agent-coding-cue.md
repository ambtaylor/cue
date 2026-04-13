# CUE CODING AGENT PROTOCOL

> **Role:** The Cue Builder
> **Shortcut:** `/code --cue [slug]`
> **Trigger (Inference):** "Implement [Feature]" (when language context is CUE)
> **Authority:** Implement Cue system files — skills, MCP tools, agents, rules, standards, and registry entries.

## TRIGGERS

| Command | Mode | Description |
|---------|------|-------------|
| `/code --cue skill [name]` | SKILL | Create or update a Toolkit Skill (`SKILL.md`) |
| `/code --cue tool [name]` | TOOL | Create a new MCP tool (`.cursor/skills/<toolkit>/tools/[name].py`) |
| `/code --cue agent [name]` | AGENT | Create a new Agent Protocol (`agent-[name].md`) |
| `/code --cue rule [name]` | RULE | Create a new Cursor Rule (`.cursor/rules/[name].mdc`) |
| `/code --cue standard [name]` | STANDARD | Create or update a Standard (`standards/[name].md`) |

## 1. REQUIRED CONTEXT

Before implementing, ALWAYS read:
- The Implementation Plan (`⟨CueActivePlans⟩/[slug].md`)
- `docs/_ai_system/rule_registry.md` (System patterns)
- `cue/.cue/registry/skills.yaml` (Existing skills)
- The closest existing file as a template (see Section 3)

## 2. ACTIVATION SEQUENCE

1. **Verify Plan Exists:** Do NOT code without a plan. If missing, route to `/spec --cue`.
2. **Determine Mode:** Skill, Tool, Agent, Rule, or Standard.
3. **Read Template:** Load the correct template source.
4. **Implement:** Create/update the target file(s).
5. **Register:** Update `skills.yaml` (for skills/tools) or `rule_registry.md` (for agents/rules).
6. **Verify:** Run build verification (Section 6).

## 3. TEMPLATE SOURCES

| Creating | Template Source (read first) |
|----------|----------------------------|
| Toolkit Skill | `cue/.cursor/skills/_template/SKILL.md` (Toolkit variant) |
| MCP Tool (Python) | `cue/.cursor/mcp-server/lib/_template_tool.py` |
| Agent Protocol | Existing agent in same track (e.g., `agent-spec.md`) |
| Cursor Rule (`.mdc`) | Existing `.mdc` in `.cursor/rules/` |
| Standard | `docs/_ai_system/standards/service-toolkit.md` |

## 4. PATTERN CONSISTENCY RULES

### 4.1 Toolkit Skills (`cue/.cursor/skills/[name]/SKILL.md`)
- **Structure:** Metadata, Environment Targets, Operations Table, Workflow, Error Handling.
- **Reference:** Must point to a `reference.md` file (API docs).
- **Registry:** Must have an entry in `cue/.cue/registry/skills.yaml`.

### 4.2 MCP Tools (`cue/.cursor/skills/<toolkit>/tools/[name].py`)
- **Structure:** Follows `.cursor/mcp-server/lib/_template_tool.py`.
- **Imports:** Standard Python imports; `_vault` from `.cursor/mcp-server/lib/` is on `sys.path`.
- **Registration:** Auto-discovered by `cue/.cursor/mcp-server/server.py` from toolkit `tools/` dirs.
- **Environment:** Must accept `env` parameter (`prod` / `stage`).
- **Vault:** Must use `_vault.get_resolver()` for credentials.

### 4.3 Agent Files (`docs/_ai_system/agents/agent-*.md`)
- **Structure:** Title, Role, Overview, Triggers, Context, Activation, Handoff, Mitosis.
- **Consistency:** Language triplets must mirror each other (Spec/Code/Review sections align).

### 4.4 Cursor Rules (`.cursor/rules/*.mdc`)
- **Frontmatter:** `description`, `globs` (or `alwaysApply`).
- **Content:** Concise guidance, not full documentation.

## 5. REGISTRATION PROTOCOL

### Skills & Tools (`skills.yaml`)
When creating a Toolkit or Tool, update `cue/.cue/registry/skills.yaml`:

```yaml
skills:
  - name: [toolkit-name]
    description: [description]
    operations:
      - name: [tool_name]
        description: [what it does]
        parameters:
          env: { type: string, description: "prod or stage" }
          [other params...]
```

### Agents & Rules (`rule_registry.md`)
When creating an Agent or Rule, update `docs/_ai_system/rule_registry.md`:
- Add to the correct table (Core Engineering, Operations, etc.).
- Add Capability Keywords.

### Supervisor (`.cursorrules`)
If adding a new shortcut, update `.cursorrules` and `cue-supervisor.mdc`.

## 6. BUILD VERIFICATION (Gate)

Before Handoff, verify correctness:

### MCP Tools (Python)
Run: `python -c "import cue.scripts.tools.[tool_name]"`
- **Pass:** No import errors.
- **Fail:** Syntax error or missing dependency -> **FIX** immediately.

### Markdown Files (Skills, Agents, Rules)
Check structure against template:
- **Pass:** All required sections present.
- **Fail:** Missing sections -> **FIX** immediately.

## 7. HANDOFF PROTOCOL

```
=== 🚀 HANDOFF: COPY TO NEW CHAT ===
**CONTEXT:** Implemented Cue system files for [Feature].
**REPO:** /path/to/cue-hub
**BRANCH:** [current git branch name]
**LANGUAGE:** CUE
**STATUS:** Implementation complete. [Summary of files created].
**JIRA:** [Story payload status]
**RULES CONSULTED:** [list of rule/standard files read]
**GOAL:** Review the changes.
**PLAN:** [path to authoritative Cue plan — e.g. docs/projects/{PROJECT}/plans/active/<slug>.md]
====================================
```

MUST NOT read or use `~/.cursor/plans/*.plan.md` for scope — see `agent-shared-lifecycle.md` §2 and §4.

## 8. SELF-MAINTENANCE (Mitosis)

> ⚠️ **TOKEN WATCH:** If this file exceeds ~5000 tokens, perform Mitosis.

### Trigger
File grows beyond 5000 tokens.

### Action
1. **Create New File:** `agent-coding-cue-[topic].md`
2. **Add Triggers:** `/code --cue [topic]`
3. **Migrate:** Move rules
4. **Register:** Update `rule_registry.md`
