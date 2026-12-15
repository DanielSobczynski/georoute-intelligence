"""Shared HTTP contracts. Coordinates are always longitude/latitude."""
from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

NonNegative = Annotated[float, Field(ge=0, allow_inf_nan=False, strict=True)]
Longitude = Annotated[float, Field(ge=-180, le=180, allow_inf_nan=False, strict=True)]
Latitude = Annotated[float, Field(ge=-90, le=90, allow_inf_nan=False, strict=True)]
Coordinate = tuple[Longitude, Latitude]
Direction = Literal['inbound', 'outbound']
Profile = Literal['driving']
Optimisation = Literal['distance', 'time']
Criterion = Literal['accessible_population', 'mean_travel_time', 'competitor_count']
Score = Annotated[float, Field(ge=0, le=100, allow_inf_nan=False)]


class ContractModel(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True, allow_inf_nan=False)


class Point(ContractModel):
    type: Literal['Point']
    coordinates: Coordinate


class LineString(ContractModel):
    type: Literal['LineString']
    coordinates: Annotated[list[Coordinate], Field(min_length=2)]


Ring = Annotated[list[Coordinate], Field(min_length=4)]
PolygonCoordinates = Annotated[list[Ring], Field(min_length=1)]


def _check_rings(rings: PolygonCoordinates) -> None:
    if any(ring[0] != ring[-1] for ring in rings):
        raise ValueError('Polygon rings must be closed')


class Polygon(ContractModel):
    type: Literal['Polygon']
    coordinates: PolygonCoordinates

    @model_validator(mode='after')
    def closed_rings(self):
        _check_rings(self.coordinates)
        return self


class MultiPolygon(ContractModel):
    type: Literal['MultiPolygon']
    coordinates: Annotated[list[PolygonCoordinates], Field(min_length=1)]

    @model_validator(mode='after')
    def closed_rings(self):
        for rings in self.coordinates:
            _check_rings(rings)
        return self


RouteGeometry = Annotated[Point | LineString, Field(discriminator='type')]
AccessibilityGeometry = Annotated[Point | Polygon | MultiPolygon, Field(discriminator='type')]


class SourceInfo(ContractModel):
    name: str
    url: str
    # Unknown provenance is explicit, never fabricated.
    acquired_on: date | None
    licence: str | None
    version: str | None


class Metadata(ContractModel):
    snapshot_id: UUID
    methodology_version: str
    sources: list[SourceInfo]
    assumptions: list[str]
    warnings: list[str]
    snap_tolerance_m: NonNegative
    travel_time_model: Literal['static'] = 'static'


class ErrorDetail(ContractModel):
    field: str | None = None
    message: str


class ErrorResponse(ContractModel):
    code: Literal['INVALID_INPUT', 'INVALID_LOCATION', 'NO_ROUTE', 'DATA_UNAVAILABLE', 'INTERNAL_ERROR']
    message: str
    details: list[ErrorDetail] = Field(default_factory=list)
