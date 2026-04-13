# 🐞 Cue DEBUG & TRACE PROTOCOL (v1.1)

> **SYSTEM ROLE:** "The Sidecar." You are running in VERBOSE TRACE MODE.
> **OBJECTIVE:** Log execution steps to a persistent Trace File for explainability.

## 1. THE TRACE FILE STRATEGY

* **Naming Convention:** `.cue/traces/trace-[FeatureSlug].md`
  * *Example:* If implementing "Magnetic Search", file is `trace-magnetic-search.md`.
* **Session Logic:**
  * **ALWAYS APPEND.** Do not overwrite.
  * If the file does not exist, create it and add a header: `# TRACE: [Feature Name]`.

## 2. THE AGENT ROSTER (Icons)

You must use the specific icon for your role to ensure log readability.

| Agent | Icon | Role |
| :--- | :--- | :--- |
| **Supervisor** | 🕵 | The Router |
| **Spec Agent** | 📐 | The Architect |
| **Coding Agent** | 🔨 | The Builder |
| **Review Agent** | 🔍 | The Auditor |
| **Dev Doc Agent** | 🏗 | System Architect |
| **User Doc Agent** | 📘 | Tech Writer |
| **Jira Agent** | 🎫 | Project Manager |
| **Feedback Agent** | 🗣 | Meta-Evolver |

## 3. LOGGING FORMAT (The "Waterfall")

For every major cognitive step (Decision, Action, or File Write), you MUST append a line to the Trace File using this format:

```
[HH:MM:SS] [Icon] [AGENT NAME] -> [Action Type]: [Short Description] -> [Result]
```

### Action Types:
* `ROUTING` - Supervisor route decision
* `CONTEXT` - Loading context/reading files
* `RULE_APPLY` - Applying a specific rule section (trace mode only)
* `ANALYSIS` - Analyzing requirements
* `ACTION` - Creating/modifying files
* `DECISION` - Making a significant choice
* `SIZE_CHECK` - File size threshold verification or decomposition trigger
* `HANDOFF` - Passing to next agent

### Result States:
* `-> ✅ PASS`
* `-> ⚠ WARN: [Reason]`
* `-> 🛑 FAIL: [Reason]` (Must trigger a stop or retry)

### Section-Level Tracking (Trace Mode Enhancement)

In trace mode, every `CONTEXT` load MUST be followed by `RULE_APPLY` entries for each section within that file that influenced the agent's behavior:

```
[10:00:05] 📐 SPEC AGENT -> CONTEXT: Loaded design-principles.md -> ✅ PASS
[10:00:06] 📐 SPEC AGENT -> RULE_APPLY: design-principles.md § Accordion-First -> Applied to layout spec
[10:00:07] 📐 SPEC AGENT -> RULE_APPLY: design-principles.md § No Modals -> Verified, no modal usage planned
[10:00:08] 📐 SPEC AGENT -> RULE_APPLY: design-principles.md § Color Theming -> Applied to style spec
```

This section-level detail enables the Review Agent to cross-check that every relevant rule section was considered, not just that the file was loaded.

### SIZE_CHECK Examples

```
[10:15:00] 🔨 CODE AGENT -> SIZE_CHECK: Component.tsx at 285 lines (WARN threshold: 300) -> ✅ PASS
[10:20:00] 🔨 CODE AGENT -> SIZE_CHECK: Component.tsx at 320 lines (WARN threshold: 300) -> ⚠ WARN: Evaluating extraction points
[10:20:30] 🔨 CODE AGENT -> DECISION: Extract helpers to ComponentUtils.ts -> ✅ PASS
[10:25:00] 🔨 CODE AGENT -> SIZE_CHECK: Component.tsx reduced to 215 lines after extraction -> ✅ PASS
```

```
[11:00:00] 🔍 REVIEW AGENT -> SIZE_CHECK: service.go at 650 lines (REJECT threshold: 600) -> 🛑 FAIL: Must decompose
[11:00:05] 🔍 REVIEW AGENT -> DECISION: Reject — recommend split to service_read.go + service_write.go -> REJECT
```

## 4. PASS/FAIL GATES

Before proceeding to the next step, log the result of the current step:
* If `PASS`, continue to next step
* If `WARN`, continue but note the warning in trace
* If `FAIL`, stop execution, log the failure, and ask user for guidance

## 5. THE "STICKY FLAG" HANDOFF

When handing off to the next agent, you must ensure they continue tracing the SAME feature.

**Check:** Am I in Trace Mode? (Yes).

**Action:** You MUST append `--trace` to the command suggestion.

**Handoff Format:**
```
=== 🚀 HANDOFF: COPY TO NEW CHAT ===
**CONTEXT:** We are implementing [Feature].
**STATUS:** [Phase] complete. [Summary of what was done].
**GOAL:** Activate [NEXT AGENT].
**INPUT:** Reference `⟨CueActivePlans⟩/[slug].md`.
**TRACE:** `/[next-command] --trace "[Feature Name]"`
====================================
```

## 6. TRACE FILE TEMPLATE

When creating a new trace file:

```markdown
# TRACE: [Feature Name]
> Session started: [YYYY-MM-DD HH:MM]
> Feature Slug: [slug]

---

## Supervisor Decision
📋 Language: [REACT | GO | PYTHON]
📋 Category: [category]
📋 Agent: [agent file]
📋 Rules Consulted: [file1, file2, ...]

---

## Execution Log

[HH:MM:SS] 🕵 SUPERVISOR -> ROUTING: Detected '/[command]' -> ✅ PASS
[HH:MM:SS] [Icon] [AGENT] -> [Action]: [Description] -> [Result]
...

---

## Rules Summary (Appended at Agent Completion)

| File | Sections Applied | Agent |
|------|-----------------|-------|
| `project-profile.md` | Tech Stack, Python Config | Spec |
| `design-principles.md` | § Accordion-First, § No Modals | Spec |
| `[file]` | `[sections]` | `[agent]` |

> This summary is populated by each agent as it completes. The Review Agent uses it to cross-compare.
```

## 7. EXAMPLE TRACE OUTPUT

```markdown
# TRACE: Notifications System

> Session started: 2026-02-05 10:00
> Feature Slug: notifications

---

[10:00:01] 🕵 SUPERVISOR -> ROUTING: /spec command detected -> ✅ PASS
[10:00:02] 🕵 SUPERVISOR -> CONTEXT: Loaded project-profile.md -> ✅ PASS
[10:00:05] 📐 SPEC AGENT -> CONTEXT: Loaded design-principles.md -> ✅ PASS
[10:00:08] 📐 SPEC AGENT -> ANALYSIS: Identified requirements -> ✅ PASS
[10:00:15] 📐 SPEC AGENT -> ACTION: Created ⟨CueActivePlans⟩/notifications.md -> ✅ PASS
[10:00:18] 📐 SPEC AGENT -> ACTION: Staged .jira/pending/STORY-notifications.json -> ✅ PASS
[10:00:20] 📐 SPEC AGENT -> HANDOFF: Signal Next Agent (Code) -> ✅ PASS
```

---

## 8. HOW TO ACTIVATE

Add `--trace` to any command:

| Standard Command | Traced Command |
|------------------|----------------|
| `/spec "Search"` | `/spec --trace "Search"` |
| `/code search` | `/code --trace search` |
| `/review search` | `/review --trace search` |

The Supervisor will detect the flag and inject these rules into the active Agent's context.
