# ADR-004 — Versioned spatial snapshots and transient assessments

**Status:** Proposed for MVP
**Date:** 2026-12-04

## Context
Need reproducibility without implementing history or user accounts.

## Decision
Version dataset snapshots, metadata and quality reports in PostGIS. Load one active snapshot per process. Keep assessments transient; optional exports in browser.

## Alternatives considered
GraphML-only storage; persist every analysis and user/project entities.

## Consequences
Reproducible data version, smaller schema. No history and snapshot update requires restart; export/metadata needed for reproducibility.

## Validation
Review during data/implementation sprint. No implementation or benchmark is claimed.
