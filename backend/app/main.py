"""FastAPI application factory and process-local lifecycle."""
from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from starlette.concurrency import run_in_threadpool

from backend.app.core.config import load_settings
from backend.app.api.router import router
from backend.app.api.errors import register_error_handlers
from backend.app.api.frontend import mount_frontend
from backend.app.services.assessment import AssessmentService

logger = logging.getLogger('uvicorn.error')


def default_runtime_factory(settings):
    from backend.app.core.runtime import build_runtime
    return build_runtime(settings)


def create_app(settings=None, runtime_factory=None) -> FastAPI:
    """Build an app; a synthetic runtime factory can be injected in tests."""
    settings = settings if settings is not None else load_settings()
    runtime_factory = runtime_factory if runtime_factory is not None else default_runtime_factory

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.runtime = None
        app.state.assessment_service = None
        try:
            runtime = await run_in_threadpool(runtime_factory, settings)
            if runtime is None:
                raise RuntimeError('Runtime factory returned no resources')
            service = AssessmentService(runtime)
            app.state.runtime = runtime
            app.state.assessment_service = service
            yield
        finally:
            app.state.assessment_service = None
            app.state.runtime = None
            logger.info('Shutting down GeoRoute Intelligence')

    app = FastAPI(title=settings.app_name, version=settings.app_version,
                  description='Geospatial decision support system for network accessibility, routing and business location assessment.',
                  lifespan=lifespan, docs_url='/docs', redoc_url='/redoc')
    app.include_router(router, prefix=settings.api_prefix)
    register_error_handlers(app)
    mount_frontend(app)
    return app


app = create_app()
