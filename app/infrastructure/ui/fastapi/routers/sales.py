from __future__ import annotations

from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.application.dto.sales_dto import SaleDetailDTO, SaleSummaryDTO
from app.application.ports.clock import IClock
from app.application.ports.unit_of_work import UowFactory
from app.application.use_cases.query_sales import QuerySales
from app.application.use_cases.register_sale import RegisterSale, SaleItemInput
from app.infrastructure.ui.fastapi.dependencies import get_clock, get_uow_factory
from app.infrastructure.ui.fastapi.schemas import (
    SaleCreatedResponse,
    SaleCreateRequest,
    SaleDetailResponse,
    SaleSummaryResponse,
)
from app.infrastructure.ui.fastapi.security import verify_api_key

router = APIRouter(
    prefix="/api/v1/sales",
    tags=["Sales"],
    dependencies=[Depends(verify_api_key)],
)


@router.post("", response_model=SaleCreatedResponse, status_code=status.HTTP_201_CREATED)
def register_sale(
    payload: SaleCreateRequest,
    uow_factory: UowFactory = Depends(get_uow_factory),
    clock: IClock = Depends(get_clock),
) -> SaleCreatedResponse:
    items = [SaleItemInput(product_id=item.product_id, amount=item.amount) for item in payload.items]
    sale_id = RegisterSale(uow_factory, clock=clock).execute_cart(items, date=payload.date)
    return SaleCreatedResponse(venta_id=sale_id)


@router.get("", response_model=list[SaleSummaryResponse])
def list_sales(
    day: date | None = Query(default=None, description="Fecha específica (YYYY-MM-DD)"),
    year: int | None = Query(default=None, ge=2000, le=2100),
    month: int | None = Query(default=None, ge=1, le=12),
    start_date: datetime | None = Query(default=None),
    end_date: datetime | None = Query(default=None),
    uow_factory: UowFactory = Depends(get_uow_factory),
    clock: IClock = Depends(get_clock),
) -> list[SaleSummaryResponse]:
    qs = QuerySales(uow_factory)

    if start_date is not None and end_date is not None:
        if end_date < start_date:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="end_date debe ser posterior o igual a start_date.",
            )
        ventas = qs.by_range(start_date, end_date)
    elif year is not None and month is not None:
        ventas = qs.by_month(year, month)
    elif day is not None:
        ventas = qs.by_date(datetime(day.year, day.month, day.day))
    else:
        ventas = qs.by_date(clock.now())

    return [SaleSummaryResponse.from_dto(SaleSummaryDTO.from_domain(v)) for v in ventas]


@router.get("/{venta_id}", response_model=SaleDetailResponse)
def get_sale_detail(
    venta_id: int,
    uow_factory: UowFactory = Depends(get_uow_factory),
) -> SaleDetailResponse:
    venta = QuerySales(uow_factory).get_by_id(venta_id)
    if venta is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe la venta con ID {venta_id}.",
        )
    return SaleDetailResponse.from_dto(SaleDetailDTO.from_domain(venta))
