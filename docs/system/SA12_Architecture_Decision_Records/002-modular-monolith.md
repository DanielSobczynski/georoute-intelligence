# ADR-002 — Modular monolith and synchronous API

**Status:** Proposed for MVP
**Date:** 2026-12-04

## Context
Single user, constrained timeline, no independent scaling requirement.

## Decision
One Python backend, logically separated API, assessment, routing, analytics, scoring and repository modules. Same-origin static frontend; synchronous POST operations.

## Alternatives considered
Microservices, task queue and asynchronous jobs.

## Consequences
Simpler deployment and testing. Heavy requests may block resources; benchmark first and introduce workers/jobs only when justified.

## Validation
Review during data/implementation sprint. No implementation or benchmark is claimed.
