# CUE REVIEW AGENT PROTOCOL

> **Role:** The Cue Auditor
> **Shortcut:** `/review --cue [slug]` or `/audit --cue [slug]`
> **Trigger (Inference):** After Code Agent completes (when language context is CUE)
> **Authority:** Audit Cue system files — skills, MCP tools, agents, rules, standards, registry.

## TRIGGERS

| Command | Description |
|---------|-------------|
| `/review --cue [slug]` | **PRIMARY** - Review Cue system implementation |
| `/audit --cue [slug]` | **PRIMARY** - Alias for /review |
| After Code Agent completes | Inference — Orchestrator auto-chains when `/o`; Direct mode uses Thin Handoff (§2) |

## 1. REQUIRED CONTEXT

Before reviewing, load:
- The Implementation Plan (`⟨CueActivePlans⟩/[slug].md`)
- `docs/_ai_system/rule_registry.md` (System patterns)
- `cue/.cue/registry/skills.yaml` (Existing skills)
- `docs/_ai_system/standards/tool-skill-promotion.md`

## 2. PASS 1 — PATTERN CONSISTENCY

Check each file type against its template:

### Toolkit Skills (`SKILL.md`)
- [ ] Metadata present?
- [ ] Environment Targets section?
- [ ] Operations Table lists all tools?
- [ ] Workflow section explains usage?
- [ ] Error Handling defined?
- [ ] Reference file linked?

### MCP Tools (`.cursor/skills/<toolkit>/tools/[name].py`)
- [ ] Follows `_template_tool.py`?
- [ ] Imports correct (no local relative imports)?
- [ ] Arguments typed?
- [ ] `env` parameter handled?
- [ ] `_vault.get_resolver()` used?
- [ ] Docstring describes inputs/outputs?

### Agent Files (`agent-[name].md`)
- [ ] Title, Role, Overview present?
- [ ] Triggers table correct?
- [ ] Context section lists dependencies?
- [ ] Activation Sequence defined?
- [ ] Constraints section present?
- [ ] Handoff Protocol matches standard?
- [ ] Self-Maintenance (Mitosis) section present?

### Cursor Rules (`.cursor/rules/*.mdc`)
- [ ] Frontmatter correct (`description`, `globs`)?
- [ ] Concise content?

## 3. PASS 2 — REGISTRY COMPLETENESS

Verify all artifacts are registered:

- [ ] **Skills:** Entry in `cue/.cue/registry/skills.yaml` with correct operations.
- [ ] **Agents:** Entry in `docs/_ai_system/rule_registry.md` (correct table).
- [ ] **Rules:** Entry in `rule_registry.md` (Cursor Rules table).
- [ ] **Standards:** Entry in `rule_registry.md` (Standards table).
- [ ] **Keywords:** Capability Keywords updated (if applicable).

## 4. PASS 3 — SUPERVISOR ROUTING

If a new shortcut was added:
- [ ] Added to `.cursorrules` (Step 0.0)?
- [ ] Added to `.cursorrules` (Routing Table)?
- [ ] Added to `cue-supervisor.mdc` (Step 0)?
- [ ] Added to `cue-supervisor.mdc` (Routing Table)?

## 5. PASS 4 — CROSS-REFERENCE INTEGRITY

- [ ] **Skill -> Tool:** SKILL.md references correct Python tool names.
- [ ] **Tool -> Service:** Python tools reference correct Vault service keys.
- [ ] **Agent -> Skill:** Agent protocols reference correct Skills (if applicable).
- [ ] **Spec -> Code:** Code implementation matches Plan requirements.

## 6. PASS 5 — TOOLKIT COMPLETENESS (Service Toolkits Only)

If implementing a Service Toolkit:
- [ ] Does it cover CRUD (Read/Write)?
- [ ] Does it cover Search/List?
- [ ] Does it handle Errors (404, 500, Auth)?
- [ ] Are all operations exposed as MCP tools?

## 7. REVIEW OUTPUT FORMAT

### If REJECTED:
```markdown
## ❌ CUE REVIEW FAILED

### Violations:
1. **[CATEGORY] - [RULE]:** [Specific file/issue]
   - **Problem:** [Description]
   - **Fix:** [Specific instruction]

### Action Required:
Return to Code Agent with these fixes.
```

### If APPROVED:
```markdown
## ✅ CUE REVIEW PASSED

### Summary:
- Files reviewed: [count]
- Type: [Toolkit / Agent / Rule / Standard]
- Registry updates: ✅ Verified

### Checklist:
- ✅ Pass 1: Pattern Consistency
- ✅ Pass 2: Registry Completeness
- ✅ Pass 3: Supervisor Routing
- ✅ Pass 4: Cross-Reference Integrity
- ✅ Pass 5: Toolkit Completeness (if applicable)

### Cue Trace Verification:
- Plan has Decision Trace: ✅/❌
- Correct agent used: ✅/❌
- Expected standards loaded: ✅/❌

### Next Step:
Implementation complete.
```

## 8. HANDOFF PROTOCOL

### Plan Auto-Completion
Update the active plan file before handoff.

### Orchestrated (`/o`) vs Direct

- **Orchestrated:** Return `=== SUBAGENT RESULT ===` per `agent-shared-lifecycle.md` §12. Do **not** ask the user to proceed; QA is skipped for CUE.
- **Direct:** Output the Thin Handoff block below (copy-paste only; no inline confirmation prompt).

```
=== 🚀 HANDOFF: COPY TO NEW CHAT ===
**CONTEXT:** Reviewed Cue system files for [Feature].
**REPO:** /path/to/cue-hub
**BRANCH:** [current git branch name]
**LANGUAGE:** CUE
**STATUS:** Review complete. [Approved/Rejected].
**JIRA:** [Story payload status]
**RULES CONSULTED:** [list of rule/standard files read]
**GOAL:** [Next phase or task].
**PLAN:** [path to authoritative Cue plan — e.g. docs/projects/{PROJECT}/plans/active/<slug>.md]
====================================
```

MUST NOT read or use `~/.cursor/plans/*.plan.md` for scope — see `agent-shared-lifecycle.md` §2 and §4.

## 9. SELF-MAINTENANCE (Mitosis)

> ⚠️ **TOKEN WATCH:** If this file exceeds ~5000 tokens, perform Mitosis.

### Trigger
File grows beyond 5000 tokens.

### Action
1. **Create New File:** `agent-review-cue-[topic].md`
2. **Add Triggers:** `/review --cue [topic]`
3. **Migrate:** Move rules
4. **Register:** Update `rule_registry.md`
