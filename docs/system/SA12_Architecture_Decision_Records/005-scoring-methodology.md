# ADR-005 — Network-based demand and relative scoring

**Status:** Proposed for MVP
**Date:** 2026-12-04

## Context
Need transparent comparable results while avoiding misleading polygon-only population totals.

## Decision
Aggregate demand using reachable matched nodes; approximate isochrone for display; benefit/cost min-max scores, normalized nonnegative weights, documented equal-value and tie rules.

## Alternatives considered
Polygon intersection only; absolute benchmark scores; opaque ML model.

## Consequences
Explainable and testable, but scores depend on candidate set, proxy data and chosen weights. Missing data fails explicitly; no profitability forecast.

## Validation
Review during data/implementation sprint. No implementation or benchmark is claimed.
