"""Location assessment request/response contracts."""
from typing import Annotated
from uuid import UUID

from pydantic import Field, model_validator

from backend.app.analytics.scoring import normalise_weights

from backend.app.schemas.common import (
    ContractModel, Coordinate, Direction, Profile, NonNegative,
    Criterion, Score, AccessibilityGeometry, Metadata,
)


class Candidate(ContractModel):
    id: Annotated[str, Field(min_length=1, max_length=80)]
    name: Annotated[str, Field(min_length=1, max_length=120)]
    coordinates: Coordinate


class Weights(ContractModel):
    accessible_population: NonNegative = 0.0
    mean_travel_time: NonNegative = 0.0
    competitor_count: NonNegative = 0.0

    @model_validator(mode='after')
    def check_weights(self):
        # Validate numerical normalisability at the HTTP input boundary.
        normalise_weights(self.model_dump())
        return self


class AssessmentRequest(ContractModel):
    candidates: Annotated[list[Candidate], Field(min_length=2, max_length=5)]
    travel_time_s: Annotated[int, Field(ge=60, le=1800, strict=True)]
    direction: Direction = 'inbound'
    profile: Profile = 'driving'
    weights: Weights

    @model_validator(mode='after')
    def unique_candidate_ids(self):
        ids = [candidate.id for candidate in self.candidates]
        if len(set(ids)) != len(ids):
            raise ValueError('Candidate IDs must be unique')
        return self


class RawIndicators(ContractModel):
    accessible_population: Annotated[int, Field(ge=0)]
    mean_travel_time_s: NonNegative | None
    competitor_count: Annotated[int, Field(ge=0)] | None = None


class CandidateResult(ContractModel):
    candidate: Candidate
    snapped_coordinates: Coordinate
    snap_distance_m: NonNegative
    accessibility_geometry: AccessibilityGeometry
    indicators: RawIndicators
    criterion_scores: dict[Criterion, Score]
    score: Score
    rank: Annotated[int, Field(ge=1)]


class AssessmentResponse(ContractModel):
    assessment_id: UUID
    parameters: AssessmentRequest
    normalised_weights: Weights
    results: Annotated[list[CandidateResult], Field(min_length=2, max_length=5)]
    metadata: Metadata
