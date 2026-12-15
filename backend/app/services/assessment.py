"""Orchestrate one complete, atomic candidate comparison."""
from threading import Lock
from typing import TYPE_CHECKING
from uuid import uuid4

from pydantic import TypeAdapter
from shapely.geometry import mapping

from backend.app.analytics.scoring import CandidateMetrics, rank_candidates
from backend.app.schemas.assessment import (
    AssessmentRequest, AssessmentResponse, CandidateResult, RawIndicators,
)
from backend.app.schemas.common import AccessibilityGeometry
from backend.app.services.metadata import build_metadata

if TYPE_CHECKING:
    from backend.app.core.runtime import RuntimeServices


class InvalidLocationError(ValueError):
    """An input location is outside coverage or cannot be snapped."""


class AssessmentDataUnavailableError(RuntimeError):
    """An enabled criterion has no usable dataset."""


class AssessmentService:
    """Reuse startup services; never load another graph during a request."""

    def __init__(self, runtime: 'RuntimeServices'):
        self.runtime = runtime
        # Share this service instance per server process. Serialise assessments
        # to avoid concurrent access to the mutable isochrone geometry cache.
        self._lock = Lock()
        self._geometry_adapter = TypeAdapter(AccessibilityGeometry)

    def assess(self, request: AssessmentRequest) -> AssessmentResponse:
        with self._lock:
            return self._assess(request)

    def _assess(self, request: AssessmentRequest) -> AssessmentResponse:
        rt = self.runtime
        snaps = {}
        metrics = []
        accessibility_results = {}
        warnings = []
        competition_available = rt.competition.matched_competitors > 0
        if not competition_available:
            if request.weights.competitor_count > 0:
                raise AssessmentDataUnavailableError("Competition data unavailable")
            warnings.append("Competition data unavailable; competitor count is null.")

        # Validate all locations before any expensive geometry work.
        for candidate in request.candidates:
            try:
                snap = rt.snapping.snap(
                    *candidate.coordinates,
                    max_distance_m=rt.settings.snapping_tolerance_m,
                    area='study_area',
                )
            except ValueError as exc:
                raise InvalidLocationError(f'Candidate {candidate.id}: {exc}') from exc
            if snap.node_id is None or snap.snapped_coordinates is None:
                raise InvalidLocationError(
                    f'Candidate {candidate.id}: no road node within snapping tolerance '
                    f'(nearest node {snap.snap_distance_m:.2f} m away)'
                )
            snaps[candidate.id] = snap

        # Reuse results for multiple candidates snapped to the same node.
        by_node = {}
        for candidate in request.candidates:
            snap = snaps[candidate.id]
            node_id = snap.node_id
            if node_id not in by_node:
                access = rt.accessibility.calculate_accessibility(
                    reference_node=node_id,
                    cutoff_s=request.travel_time_s,
                    direction=request.direction,
                )
                population = rt.population.analyse(access)
                competition = rt.competition.analyse(access) if competition_available else None
                by_node[node_id] = (access, population, competition)
            access, population, competition = by_node[node_id]
            accessibility_results[candidate.id] = access
            metrics.append(CandidateMetrics(
                candidate_id=candidate.id,
                accessible_population=population.accessible_population,
                mean_travel_time_s=population.mean_travel_time_s,
                competitor_count=competition.competitor_count if competition is not None else None,
            ))

        if len(by_node) < len(request.candidates):
            warnings.append('Some candidates snap to the same road node and therefore share network indicators.')

        ranking = rank_candidates(metrics, request.weights.model_dump(), request.travel_time_s)
        candidates_by_id = {candidate.id: candidate for candidate in request.candidates}
        metrics_by_id = {metric.candidate_id: metric for metric in metrics}
        geometry_by_node = {}
        results = []
        for ranked in ranking.results:
            candidate_id = ranked.candidate_id
            snap = snaps[candidate_id]
            metric = metrics_by_id[candidate_id]
            if snap.node_id not in geometry_by_node:
                iso = rt.isochrones.generate_isochrone(accessibility_results[candidate_id])
                # Sprint 2 contract requires a Point when no edge is reachable.
                if iso.full_edge_count + iso.partial_edge_count == 0:
                    geometry = {'type': 'Point', 'coordinates': snap.snapped_coordinates}
                else:
                    geometry = mapping(iso.geometry)
                geometry_by_node[snap.node_id] = self._geometry_adapter.validate_python(geometry)
            if ranked.zero_population_penalty:
                warnings.append(
                    f'Candidate {candidate_id}: zero accessible population; raw mean travel time is null. '
                    f'The cutoff ({request.travel_time_s} s) was used only for scoring.'
                )
            results.append(CandidateResult(
                candidate=candidates_by_id[candidate_id],
                snapped_coordinates=snap.snapped_coordinates,
                snap_distance_m=snap.snap_distance_m,
                accessibility_geometry=geometry_by_node[snap.node_id],
                indicators=RawIndicators(
                    accessible_population=metric.accessible_population,
                    mean_travel_time_s=metric.mean_travel_time_s,
                    competitor_count=metric.competitor_count,
                ),
                criterion_scores=ranked.criterion_scores,
                score=ranked.score,
                rank=ranked.rank,
            ))
        return AssessmentResponse(
            assessment_id=uuid4(),
            parameters=request,
            normalised_weights=ranking.normalised_weights,
            results=results,
            metadata=build_metadata(rt, warnings),
        )
