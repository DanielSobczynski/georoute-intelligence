"""Public v1 API endpoints; CPU-bound work runs in synchronous handlers."""
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from shapely.geometry import MultiPolygon, mapping

from backend.app.api.dependencies import RuntimeDependency, AssessmentDependency
from backend.app.schemas.assessment import AssessmentRequest, AssessmentResponse
from backend.app.schemas.routing import RouteRequest, RouteResponse
from backend.app.schemas.system import HealthResponse, DatasetResponse
from backend.app.schemas.common import ErrorResponse
from backend.app.services.metadata import build_metadata
from backend.app.services.routing import RoutingService

router = APIRouter()
DATA_ERRORS = {
    503: {'model': ErrorResponse, 'description': 'Active dataset unavailable'},
    500: {'model': ErrorResponse, 'description': 'Unexpected server error'},
}
ANALYSIS_ERRORS = {
    422: {'model': ErrorResponse, 'description': 'Invalid input, location or no valid route'},
    **DATA_ERRORS,
}


@router.get('/health', tags=['System'], operation_id='getHealth',
            response_model=HealthResponse,
            responses={503: {'model': HealthResponse, 'description': 'Not ready'}})
def health(request: Request):
    """Report readiness of the initialized in-memory application."""
    ready = (getattr(request.app.state, 'runtime', None) is not None
             and getattr(request.app.state, 'assessment_service', None) is not None)
    if not ready:
        return JSONResponse(status_code=503, content={'status': 'not_ready'})
    return HealthResponse(status='ready')


@router.get('/datasets', tags=['System'], operation_id='getDatasets',
            response_model=DatasetResponse, responses=DATA_ERRORS)
def datasets(runtime: RuntimeDependency):
    """Return metadata and supported options for the active snapshot."""
    boundary = runtime.snapping.study_area
    if boundary.geom_type == 'Polygon':
        boundary = MultiPolygon([boundary])
    if boundary.geom_type != 'MultiPolygon' or boundary.is_empty or not boundary.is_valid:
        raise RuntimeError('Invalid study area geometry')
    return DatasetResponse(
        metadata=build_metadata(runtime),
        competition_available=runtime.competition.matched_competitors > 0,
        study_area=mapping(boundary),
        supported_profiles=['driving'],
    )


@router.post('/routes', tags=['Routing'], operation_id='calculateRoute',
             response_model=RouteResponse, responses=ANALYSIS_ERRORS)
def routes(payload: RouteRequest, runtime: RuntimeDependency):
    """Calculate an optimal route between two geographic locations."""
    return RoutingService(runtime).calculate(payload)


@router.post('/assessments', tags=['Assessment'], operation_id='runAssessment',
             response_model=AssessmentResponse, responses=ANALYSIS_ERRORS)
def assessments(payload: AssessmentRequest, service: AssessmentDependency):
    """Calculate and rank a complete set of candidate locations."""
    return service.assess(payload)
