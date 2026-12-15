"""Translate geographic route inputs to the network routing service."""
from typing import TYPE_CHECKING
from shapely.geometry import mapping
from backend.app.schemas.routing import RouteRequest, RouteResponse
from backend.app.services.assessment import InvalidLocationError
from backend.app.services.metadata import build_metadata

if TYPE_CHECKING:
    from backend.app.core.runtime import RuntimeServices


class RoutingService:
    def __init__(self, runtime: 'RuntimeServices'):
        self.runtime = runtime

    def _snap(self, label, coordinates):
        rt = self.runtime
        try:
            result = rt.snapping.snap(*coordinates,
                max_distance_m=rt.settings.snapping_tolerance_m,
                area='study_area')
        except ValueError as exc:
            raise InvalidLocationError(f'{label}: {exc}') from exc
        if result.node_id is None or result.snapped_coordinates is None:
            raise InvalidLocationError(
                f'{label}: no road node within snapping tolerance '
                f'(nearest node {result.snap_distance_m:.2f} m away)')
        return result

    def calculate(self, request: RouteRequest) -> RouteResponse:
        origin = self._snap('Origin', request.origin)
        destination = self._snap('Destination', request.destination)
        result = self.runtime.routing.calculate_route(
            origin_node=origin.node_id,
            destination_node=destination.node_id,
            optimisation=request.optimisation)
        if result.snapshot_id != self.runtime.snapshot_id:
            raise RuntimeError('Route snapshot mismatch')
        warnings = []
        if origin.node_id == destination.node_id:
            warnings.append('Both locations snap to the same road node; network cost is zero.')
        return RouteResponse(
            geometry=mapping(result.geometry),
            distance_m=result.distance_m,
            travel_time_s=result.travel_time_s,
            origin_snap_distance_m=origin.snap_distance_m,
            destination_snap_distance_m=destination.snap_distance_m,
            snapped_origin=origin.snapped_coordinates,
            snapped_destination=destination.snapped_coordinates,
            optimisation=request.optimisation,
            metadata=build_metadata(self.runtime, warnings),
        )
