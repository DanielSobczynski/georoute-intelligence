# ADR-006 — Bounded synchronous API and deferred features

**Status:** Proposed for MVP
**Date:** 2026-12-04

## Context
Need an achievable MVP and consistent error handling.

## Decision
Design-first OpenAPI 3.0.3; 2–5 candidates, 60–1800 s cutoff, provisional 250 m snap tolerance. No user login, live traffic, persistent history, named residential profile or multi-modal routing. Competition/export are Should.

## Alternatives considered
Unbounded requests, authentication and full profile system in v1.0.

## Consequences
Reduces scope and resource pressure. Limits require validation against real graph; public demo needs deployment protection and rate limiting before publication.

## Validation
Review during data/implementation sprint. No implementation or benchmark is claimed.
