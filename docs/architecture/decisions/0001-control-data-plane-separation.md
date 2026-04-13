# 1. Control Plane / Data Plane Separation

Date: 2026-03-01

## Status

Accepted

## Context

The AID platform orchestrates multiple AI-driven services (discovery, ingestion, retrieval, change detection) that require clear separation between coordination logic and heavy compute workloads.

## Decision

Adopt an SDN-inspired Control Plane / Data Plane architecture where:

- The **Control Plane** (CC, CC Backend, Discovery API) handles identity, orchestration, and routing
- The **Data Plane** (Ingest, Retrieval, Change Detection Worker) executes compute-intensive pipelines
- A **Signaling Layer** (MongoDB Change Streams) mediates event flow between planes
- External actors interact only with the Control Plane; the Data Plane is never directly exposed

## Consequences

- Clear separation of concerns enables independent scaling of compute vs. coordination
- The Signaling Layer decouples service-to-service communication, reducing direct dependencies
- All Data Plane commands must be mediated through the Control Plane, adding one hop of latency
