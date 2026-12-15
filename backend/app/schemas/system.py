"""System contracts for BE-06; existing diagnostic health route is unchanged for now."""
from typing import Literal, Annotated
from pydantic import Field
from backend.app.schemas.common import ContractModel, Metadata, MultiPolygon, Profile


class HealthResponse(ContractModel):
    status: Literal['ready', 'not_ready']


class DatasetResponse(ContractModel):
    metadata: Metadata
    competition_available: bool
    study_area: MultiPolygon
    supported_profiles: Annotated[list[Profile], Field(min_length=1)]
