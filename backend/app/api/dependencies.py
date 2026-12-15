"""Resolve shared, process-local application resources."""
from typing import Annotated, Any
from fastapi import Depends, Request
from backend.app.api.errors import DataUnavailableError
from backend.app.services.assessment import AssessmentService


def get_runtime(request: Request) -> Any:
    runtime = getattr(request.app.state, 'runtime', None)
    if runtime is None:
        raise DataUnavailableError('Runtime not initialized')
    return runtime


def get_assessment_service(request: Request) -> AssessmentService:
    service = getattr(request.app.state, 'assessment_service', None)
    if service is None or getattr(request.app.state, 'runtime', None) is None:
        raise DataUnavailableError('Assessment service not initialized')
    return service


RuntimeDependency = Annotated[Any, Depends(get_runtime)]
AssessmentDependency = Annotated[AssessmentService, Depends(get_assessment_service)]
