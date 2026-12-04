# ADR-003 — Directed graph and offline routing

**Status:** Proposed for MVP
**Date:** 2026-12-04

## Context
Need reproducible route and accessibility analysis without relying on paid/live routing APIs.

## Decision
Import buffered directed road network into PostGIS; load MultiDiGraph once per process; Dijkstra with positive length/time weights; reverse graph for inbound. A* optional.

## Alternatives considered
Hosted routing API; pgRouting; external engine (OSRM/Valhalla).

## Consequences
Control over cost and graph algorithms. Memory use, snap approximation, missing turn restrictions and static speeds limit accuracy; validate and expose these constraints.

## Validation
Review during data/implementation sprint. No implementation or benchmark is claimed.
