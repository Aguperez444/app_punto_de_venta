from __future__ import annotations

from fastapi import APIRouter, Depends

from app.application.ports.unit_of_work import UowFactory
from app.infrastructure.ui.fastapi.dependencies import get_container, get_uow_factory
from app.infrastructure.ui.fastapi.schemas import HealthResponse

router = APIRouter(prefix="/api/v1", tags=["Health"])


@router.get("/health", response_model=HealthResponse)
def health_check(
    container=Depends(get_container),
    uow_factory: UowFactory = Depends(get_uow_factory),
) -> HealthResponse:
    db_status = "ok"
    overall = "ok"
    try:
        with uow_factory() as uow:
            uow.product_repo.count_products()
    except Exception as exc:
        db_status = f"error: {exc}"
        overall = "degraded"

    return HealthResponse(
        status=overall,  # type: ignore[arg-type]
        version=container.config.program_version,
        database=db_status,
    )
