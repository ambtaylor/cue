# Cue System Architecture Diagram (v2.0)

## High-Level System Flow

```
  User Intent
       |
       v
  SUPERVISOR (.cursorrules)
  +----------------------------------+
  | 1. Load project-profile.md       |
  | 2. Scan rule_registry.md         |
  | 3. Match capability keywords     |
  | 4. Route to Agent                |
  +----------------------------------+
       |
       +--- Engineering ---> Orchestrator (main chat) ---> Task subagents
       +--- Operations  ---> Direct agents
       +--- Docs        ---> Direct agents
       +--- Feedback    ---> Feedback agent
```

## Rule Registry (The Phonebook)

```
  +-----------------------------------------------+
  | rule_registry.md                               |
  |                                                |
  | Agent     | Capability         | File Path     |
  | Spec      | Architecture       | agent-spec.md |
  | Code      | React, TypeScript  | agent-coding.md|
  | Review    | Quality Gate       | agent-review.md|
  | Feedback  | Meta-Evolution     | agent-meta-feedback.md|
  +-----------------------------------------------+
       ^                    |
       |                    v
  Supervisor ----> Search keywords ----> Load Agent File

  Mitosis (Self-Division):
  Agent >5000 tokens? --> Split --> New file --> Update Registry
  Example: agent-coding.md --> agent-coding-python.md
```

## Engineering Pipeline

```
  SPEC            CODE            REVIEW          QA
  (Architect)     (Builder)       (Auditor)       (Verify)
  +--------+    +--------+     +--------+     +--------+
  | Create | -> | Build  | --> | 5-pass | --> | Auto   |
  | plan   |    | code   |     | audit  |     | QA     |
  +--------+    +--------+     +--------+     +--------+
     |              |         Pass | | Reject     |
     v              v              | v            v
  plans/active/  src/features/     +-> CODE   screenshots/
```

## Context Isolation Protocol

```
  CHAT 1: SPEC                    HANDOFF                   CHAT 2: CODE
  +---------------------+    +-----------------+    +---------------------+
  | User: Start Search  |    | CONTEXT: Search |    | User pastes handoff |
  | Spec Agent runs     | -> | STATUS: Done    | -> | Code Agent runs     |
  | Creates plan + Jira |    | GOAL: CODE      |    | Fresh context - 0%  |
  | PHASE COMPLETE      |    | INPUT: plan.md  |    | Reads plan from disk|
  +---------------------+    +-----------------+    +---------------------+
```

## Orchestrated Handoff Protocol

```
  /o "Create dashboard"
       |
  Orchestrator (main chat)
       |
       +---> Task: Spec ----> plan created ----> auto-chain
       |                                              |
       +---> Task: Code M1 ---> build verified ----> auto-chain
       |                                              |
       +---> Task: Review ---> 5-pass approved ----> auto-chain
       |                                              |
       +---> Task: QA L1 ---> baseline pass -------> auto-chain
       |                                              |
       +---> Task: QA L2 ---> resilience pass -----> next milestone or DONE

  --pause flag: stop between phases for user inspection (must be explicit)
```

## File System Layout

```
  Project Root
  +-- .cursorrules                    (Supervisor)
  +-- .cursor/
  |   +-- agents/                     (Task subagent prompts)
  |   +-- rules/                      (Glob-activated .mdc rules)
  |   +-- mcp-server/                 (MCP server)
  |   +-- skills/                     (Service toolkits)
  +-- .cue/
  |   +-- version.json
  |   +-- vault/
  |   +-- memory/memory.db            (Milestone + troubleshooting)
  |   +-- registry/skills.yaml
  +-- docs/
  |   +-- _ai_system/                 (Agents, standards, registry)
  |   |   +-- agents/                 (Full agent protocols)
  |   |   +-- standards/              (Design principles, module arch, etc.)
  |   +-- projects/{project}/         (Plans, knowledge, rules per project)
  |   +-- architecture/               (DaC: workspace.dsl, exports)
  |   +-- plans/active|archive/       (Hub-only meta plans)
  +-- lib/cue_vault/
  +-- scripts/
  +-- registry/services.yaml
  +-- tests/
```

## Feedback Loop (Meta-Evolution)

```
  CAPTURE MODE                     DISPATCH MODE
  +-------------------------+      +---------------------------+
  | /feedback [content]     |      | /send feedback            |
  | Feedback Agent parses   |      | List staged files         |
  | Target, Type, Proposal  |      | push-feedback.sh          |
  | Creates FEEDBACK-*.md   |      | Push cue-feedback branch  |
  | .cue/feedback/staging/  |      | Archive to sent/          |
  +-------------------------+      +---------------------------+
                                         |
                                         v
                                   Pull Request --> Review --> Merge
```

## Mitosis Protocol (Self-Division)

```
  Agent receives update
       |
       v
  >5000 tokens?  ---YES--->  Create new file: agent-[name]-[topic].md
       |                          |
       NO                    Migrate relevant rules
       |                          |
       v                     Update rule_registry.md
  New domain?  ---YES--->         |
       |                     Announce split
       NO
       |
       v
  No action needed

  Example: agent-coding.md  --mitosis-->  agent-coding-python.md
```

## Complete Agent Roster

```
  SUPERVISOR (Router)
       |
       +--- Engineering Track
       |    +-- Spec Agent (Architect)
       |    +-- Code Agent (Builder)
       |    +-- Review Agent (Auditor)
       |    +-- QA L1 Agent (Baseline)
       |    +-- QA L2 Agent (Resilience)
       |
       +--- Documentation Track
       |    +-- User Guide Agent (Tech Writer)
       |    +-- Dev Doc Agent (System Architect)
       |    +-- Roadmap Agent (Product Manager)
       |
       +--- Operations Track
       |    +-- Jira Agent (Project Manager)
       |    +-- Feedback Agent (Evolver)
       |    +-- Install / Update / Check
       |
       +--- Security Track
       |    +-- Security Agent (SAST/SCA)
       |
       +--- Testing Track
            +-- Test Agent (API explore / pytest)
```

## Integration Points

```
  Cue Agent                     External Service
  +-----------------------+     +---------------------------+
  | agent-ops-jira.md     | --> | .jira/pending/ (payloads) |
  | agent-review.md       | --> | Playwright (validation)   |
  | agent-coding.md       | --> | Build tools (verify)      |
  | agent-meta-feedback.md| --> | GitHub (cue-feedback)     |
  +-----------------------+     +---------------------------+
```
