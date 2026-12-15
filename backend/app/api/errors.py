"""Translate domain and request errors to the public API contract."""
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from backend.app.schemas.common import ErrorDetail, ErrorResponse
from backend.app.services.assessment import InvalidLocationError, AssessmentDataUnavailableError
from backend.app.routing.shortest_path import NoRouteError

logger = logging.getLogger('uvicorn.error')


class DataUnavailableError(RuntimeError):
    """The active runtime is not ready."""


def error_response(status, code, message, details=None):
    body = ErrorResponse(code=code, message=message, details=details or [])
    return JSONResponse(status_code=status, content=body.model_dump(mode='json'))


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(RequestValidationError)
    async def invalid_input(request: Request, exc: RequestValidationError):
        details = []
        for error in exc.errors():
            loc = error.get('loc', ())
            field = '.'.join(str(part) for part in loc if part != 'body') or None
            details.append(ErrorDetail(field=field, message=error['msg']))
        return error_response(422, 'INVALID_INPUT', 'Request validation failed', details)

    @app.exception_handler(InvalidLocationError)
    async def invalid_location(request: Request, exc: InvalidLocationError):
        return error_response(422, 'INVALID_LOCATION', str(exc))

    @app.exception_handler(NoRouteError)
    async def no_route(request: Request, exc: NoRouteError):
        return error_response(422, 'NO_ROUTE', str(exc))

    @app.exception_handler(DataUnavailableError)
    @app.exception_handler(AssessmentDataUnavailableError)
    async def unavailable(request: Request, exc: DataUnavailableError):
        return error_response(503, 'DATA_UNAVAILABLE', 'Application resources unavailable')

    @app.exception_handler(Exception)
    async def unexpected(request: Request, exc: Exception):
        logger.error('Unexpected API failure: %s %s', request.method, request.url.path,
                     exc_info=(type(exc), exc, exc.__traceback__))
        return error_response(500, 'INTERNAL_ERROR', 'Unexpected server error')
