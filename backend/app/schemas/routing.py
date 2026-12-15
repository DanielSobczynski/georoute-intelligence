"""Point-to-point routing contracts for BE-07."""
from backend.app.schemas.common import (
    ContractModel, Coordinate, Optimisation, Profile, RouteGeometry,
    NonNegative, Metadata,
)


class RouteRequest(ContractModel):
    origin: Coordinate
    destination: Coordinate
    optimisation: Optimisation
    profile: Profile = 'driving'


class RouteResponse(ContractModel):
    geometry: RouteGeometry
    distance_m: NonNegative
    travel_time_s: NonNegative
    origin_snap_distance_m: NonNegative
    destination_snap_distance_m: NonNegative
    snapped_origin: Coordinate
    snapped_destination: Coordinate
    optimisation: Optimisation
    metadata: Metadata
