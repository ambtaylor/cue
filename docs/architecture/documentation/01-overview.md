# AID Control Center v2.0

AI-driven knowledge platform with a **Control Plane / Data Plane** architecture.

## Architecture Overview

The platform separates concerns into five tiers:

| Tier | Layer | Purpose |
|------|-------|---------|
| T1 | External Actors | Platform operators and consuming applications |
| T2 | Control Plane | Identity, orchestration, URL management, routing |
| T3 | Internal Services / Signaling | Decoupled business logic and event routing |
| T4 | Data Plane | Heavy compute — ingestion, retrieval, workers |
| T5 | Data Stores | MongoDB (documents), Neo4j (knowledge graph) |

## Key Design Principles

- **SDN-inspired decoupling:** The Control Plane programs the Data Plane. External actors never command Data Plane services directly.
- **Event-driven signaling:** Internal services communicate through a MongoDB Change Stream queue, not direct service-to-service calls.
- **Dual-audience views:** One model produces both public (stakeholder) and internal (developer) architecture views via tag filtering.
