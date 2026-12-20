from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
import logging
import os

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.domain.custom_errors import DomainValidationError, NotFoundProductError
from app.infrastructure.di.container import AppContainer
from app.infrastructure.ui.fastapi.routers import auth, health, products, sales

logger = logging.getLogger(__name__)


def create_app(container: AppContainer | None = None, *, run_migrations: bool = False) -> FastAPI:
    """Crea y configura la aplicación FastAPI reutilizando el Composition Root hexagonal."""
    app_container = container or AppContainer()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.container = app_container
        if run_migrations:
            ok, msg = app_container.ensure_database_schema()
            if not ok:
                logger.warning("Migración automática al iniciar API no completada: %s", msg)
        try:
            yield
        finally:
            if container is None:
                app_container.close()

    app = FastAPI(
        title="APP_FARMACIA API",
        description=(
            "API REST para gestión de catálogo, precios, stock y ventas. "
            "Construida sobre la misma arquitectura hexagonal y casos de uso que la aplicación de escritorio."
        ),
        version="2.1.0",
        lifespan=lifespan,
    )
    app.state.container = app_container

    cors_origins_raw = os.getenv("CORS_ALLOW_ORIGINS", "")
    if cors_origins_raw.strip():
        origins = [o.strip() for o in cors_origins_raw.split(",") if o.strip()]
        app.add_middleware(
            CORSMiddleware,
            allow_origins=origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    @app.exception_handler(NotFoundProductError)
    async def _handle_not_found(_request: Request, exc: NotFoundProductError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": str(exc)},
        )

    @app.exception_handler(DomainValidationError)
    async def _handle_domain_validation(
        _request: Request, exc: DomainValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={"detail": str(exc)},
        )

    @app.exception_handler(ValueError)
    async def _handle_value_error(_request: Request, exc: ValueError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={"detail": str(exc)},
        )

    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(products.router)
    app.include_router(sales.router)

    return app


app = create_app(run_migrations=os.getenv("AUTO_MIGRATE", "0") == "1")
