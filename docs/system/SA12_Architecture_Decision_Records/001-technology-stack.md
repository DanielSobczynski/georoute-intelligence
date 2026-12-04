# ADR-001 — Open-source technology stack

**Status:** Proposed for MVP
**Date:** 2026-12-04

## Context
Need a realistic solo-project stack for the December MVP, independently of proprietary GIS tooling.

## Decision
Python, FastAPI/Pydantic, OSMnx, NetworkX, GeoPandas, Shapely, PostgreSQL/PostGIS, plain JavaScript/Leaflet, Docker Compose and pytest. Pin and test versions in implementation.

## Alternatives considered
ArcGIS-based stack; React/TypeScript frontend; external routing engine.

## Consequences
Demonstrates open-source spatial engineering and reduces frontend learning effort. Requires managing a Python environment, PostGIS and data attribution.

## Validation
Review during data/implementation sprint. No implementation or benchmark is claimed.
