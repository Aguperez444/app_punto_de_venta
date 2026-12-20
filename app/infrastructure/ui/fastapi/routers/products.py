from __future__ import annotations

from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.application.dto.product_dto import ProductDTO
from app.application.ports.producto_repository import ProductFilter
from app.application.ports.unit_of_work import UowFactory
from app.application.use_cases.add_product import AddProduct
from app.application.use_cases.delete_product import DeleteProduct, RestoreProduct
from app.application.use_cases.edit_product_info import EditProductInfo
from app.application.use_cases.edit_stock import EditStock
from app.application.use_cases.query_products import QueryProducts
from app.application.use_cases.update_price import UpdatePrice
from app.domain.custom_errors import NotFoundProductError
from app.infrastructure.ui.fastapi.dependencies import get_uow_factory
from app.infrastructure.ui.fastapi.schemas import (
    BulkAffectedResponse,
    BulkPriceUpdateRequest,
    BulkProductIdsRequest,
    BulkStockAdjustRequest,
    MessageResponse,
    ProductCreateRequest,
    ProductListResponse,
    ProductMovementResponse,
    ProductResponse,
    ProductUpdateRequest,
    StaleProductResponse,
    StockAdjustRequest,
)
from app.infrastructure.ui.fastapi.security import verify_api_key

router = APIRouter(
    prefix="/api/v1/products",
    tags=["Products"],
    dependencies=[Depends(verify_api_key)],
)


@router.get("", response_model=ProductListResponse)
def list_products(
    search: str | None = Query(default=None, description="Texto a buscar en nombre, código, detalle o código de barras"),
    only_no_stock: bool = Query(default=False),
    alphabetical: bool = Query(default=False),
    include_inactive: bool = Query(default=False),
    price_updated_before: datetime | None = Query(
        default=None,
        description="Filtrar productos cuya última modificación de precio sea anterior a esta fecha",
    ),
    include_null_price_date: bool = Query(default=True),
    only_null_price_date: bool = Query(default=False),
    limit: int | None = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    uow_factory: UowFactory = Depends(get_uow_factory),
) -> ProductListResponse:
    filtro = ProductFilter(
        search=search,
        only_no_stock=only_no_stock,
        alphabetical=alphabetical,
        include_inactive=include_inactive,
        price_updated_before=price_updated_before,
        include_null_price_date=include_null_price_date,
        only_null_price_date=only_null_price_date,
        limit=limit,
        offset=offset,
    )
    qp = QueryProducts(uow_factory)
    total = qp.count_products(filtro)
    products = qp.list_products(filtro)
    return ProductListResponse(
        total=total,
        items=[ProductResponse.from_dto(ProductDTO.from_domain(p)) for p in products],
    )


@router.get("/stale", response_model=list[StaleProductResponse])
def list_stale_products(
    inactive_days: int = Query(default=180, ge=1, le=3650),
    only_never_sold: bool = Query(default=False),
    exclude_never_sold: bool = Query(default=False),
    min_age_days: int = Query(default=90, ge=0, le=3650),
    limit: int = Query(default=200, ge=1, le=1000),
    uow_factory: UowFactory = Depends(get_uow_factory),
) -> list[StaleProductResponse]:
    stale = QueryProducts(uow_factory).get_stale_products(
        inactive_days=inactive_days,
        only_never_sold=only_never_sold,
        exclude_never_sold=exclude_never_sold,
        min_age_days=min_age_days,
        limit=limit,
    )
    return [StaleProductResponse.from_dto(dto) for dto in stale]


@router.get("/movement/slow", response_model=list[ProductMovementResponse])
def list_slow_moving_products(
    days: int = Query(default=90, ge=1, le=3650),
    min_age_days: int = Query(default=90, ge=0, le=3650),
    only_with_stock: bool = Query(default=True),
    exclude_never_sold: bool = Query(default=False),
    max_units: int = Query(default=2, ge=0, le=1000),
    limit: int = Query(default=150, ge=1, le=1000),
    uow_factory: UowFactory = Depends(get_uow_factory),
) -> list[ProductMovementResponse]:
    items = QueryProducts(uow_factory).get_slow_moving_products(
        period_days=days,
        min_age_days=min_age_days,
        only_with_stock=only_with_stock,
        exclude_never_sold=exclude_never_sold,
        max_units_sold=max_units,
        limit=limit,
    )
    return [ProductMovementResponse.from_dto(dto) for dto in items]


@router.get("/movement/fast", response_model=list[ProductMovementResponse])
def list_fast_moving_products(
    days: int = Query(default=30, ge=1, le=3650),
    min_units: int = Query(default=1, ge=1, le=10000),
    limit: int = Query(default=150, ge=1, le=1000),
    uow_factory: UowFactory = Depends(get_uow_factory),
) -> list[ProductMovementResponse]:
    items = QueryProducts(uow_factory).get_fast_moving_products(
        period_days=days,
        min_units_sold=min_units,
        limit=limit,
    )
    return [ProductMovementResponse.from_dto(dto) for dto in items]


@router.get("/barcode/{barcode}", response_model=ProductResponse)
def get_product_by_barcode(
    barcode: str,
    uow_factory: UowFactory = Depends(get_uow_factory),
) -> ProductResponse:
    product = QueryProducts(uow_factory).get_by_barcode(barcode)
    if product is None:
        raise NotFoundProductError(f"No existe un producto activo con código de barras '{barcode}'.")
    return ProductResponse.from_dto(ProductDTO.from_domain(product))


@router.get("/{product_id}", response_model=ProductResponse)
def get_product(
    product_id: int,
    uow_factory: UowFactory = Depends(get_uow_factory),
) -> ProductResponse:
    product = QueryProducts(uow_factory).get_by_id(product_id)
    if product is None:
        raise NotFoundProductError(f"No existe el producto con ID {product_id}.")
    return ProductResponse.from_dto(ProductDTO.from_domain(product))


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
def create_product(
    payload: ProductCreateRequest,
    uow_factory: UowFactory = Depends(get_uow_factory),
) -> ProductResponse:
    created = AddProduct(uow_factory).execute(
        nombre=payload.nombre,
        codigo=payload.codigo,
        precio_param=str(payload.precio),
        detalle=payload.detalle,
        codigo_de_barras=payload.codigo_de_barras,
        stock_param=str(payload.stock),
    )
    return ProductResponse.from_dto(ProductDTO.from_domain(created))


@router.put("/{product_id}", response_model=ProductResponse)
def update_product(
    product_id: int,
    payload: ProductUpdateRequest,
    uow_factory: UowFactory = Depends(get_uow_factory),
) -> ProductResponse:
    qp = QueryProducts(uow_factory)
    if qp.get_by_id(product_id) is None:
        raise NotFoundProductError(f"No existe el producto con ID {product_id}.")

    EditProductInfo(uow_factory).execute(
        id_producto=product_id,
        nombre=payload.nombre,
        codigo=payload.codigo,
        precio=str(payload.precio),
        stock_param=str(payload.stock),
        detalle=payload.detalle,
        codigo_de_barras=payload.codigo_de_barras,
    )
    updated = qp.get_by_id(product_id)
    assert updated is not None
    return ProductResponse.from_dto(ProductDTO.from_domain(updated))


@router.delete("/{product_id}", response_model=MessageResponse)
def delete_product(
    product_id: int,
    uow_factory: UowFactory = Depends(get_uow_factory),
) -> MessageResponse:
    DeleteProduct(uow_factory).execute(product_id)
    return MessageResponse(message=f"Producto {product_id} archivado correctamente.")


@router.post("/{product_id}/restore", response_model=MessageResponse)
def restore_product(
    product_id: int,
    uow_factory: UowFactory = Depends(get_uow_factory),
) -> MessageResponse:
    RestoreProduct(uow_factory).execute(product_id)
    return MessageResponse(message=f"Producto {product_id} reactivado correctamente.")


@router.patch("/{product_id}/stock", response_model=ProductResponse)
def adjust_stock(
    product_id: int,
    payload: StockAdjustRequest,
    uow_factory: UowFactory = Depends(get_uow_factory),
) -> ProductResponse:
    qp = QueryProducts(uow_factory)
    if qp.get_by_id(product_id) is None:
        raise NotFoundProductError(f"No existe el producto con ID {product_id}.")

    uc = EditStock(uow_factory)
    if payload.mode == "add":
        if payload.quantity <= 0:
            raise ValueError("La cantidad a sumar debe ser positiva.")
        uc.add_stock(product_id, payload.quantity)
    elif payload.mode == "subtract":
        if payload.quantity <= 0:
            raise ValueError("La cantidad a restar debe ser positiva.")
        # Permite stock resultante negativo por regla de negocio
        uc.add_stock(product_id, -payload.quantity)
    else:
        uc.set_stock(product_id, payload.quantity)

    updated = qp.get_by_id(product_id)
    assert updated is not None
    return ProductResponse.from_dto(ProductDTO.from_domain(updated))


@router.post("/prices/bulk", response_model=MessageResponse)
def update_prices_bulk(
    payload: BulkPriceUpdateRequest,
    uow_factory: UowFactory = Depends(get_uow_factory),
) -> MessageResponse:
    uc = UpdatePrice(uow_factory)

    if payload.new_price is not None:
        if not payload.product_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Debe indicar product_ids al fijar un precio fijo.",
            )
        uc.update_to_new_value(payload.product_ids, str(payload.new_price))
        return MessageResponse(message="Precio fijo actualizado correctamente.")

    if payload.percent is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Debe especificar 'percent' o 'new_price'.",
        )

    if (
        payload.apply_to_all
        or payload.price_updated_before is not None
        or payload.only_null_price_date
        or (payload.search and payload.search.strip())
    ):
        if (
            payload.price_updated_before is not None
            or payload.only_null_price_date
            or (payload.search and payload.search.strip())
        ):
            filtro = ProductFilter(
                search=payload.search.strip() if payload.search else None,
                price_updated_before=payload.price_updated_before,
                include_null_price_date=payload.include_null_price_date,
                only_null_price_date=payload.only_null_price_date,
            )
            updated_count = uc.update_by_filter(filtro, str(payload.percent))
            return MessageResponse(
                message=f"Precios actualizados correctamente en {updated_count} producto(s) filtrados."
            )
        uc.update_all(str(payload.percent))
        return MessageResponse(message="Precios de todos los productos actualizados correctamente.")

    if not payload.product_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Debe indicar product_ids o establecer apply_to_all=true.",
        )

    uc.update_selected(payload.product_ids, str(payload.percent))
    return MessageResponse(message="Precios de los productos seleccionados actualizados correctamente.")


@router.post("/stock/bulk", response_model=BulkAffectedResponse)
def adjust_stock_bulk(
    payload: BulkStockAdjustRequest,
    uow_factory: UowFactory = Depends(get_uow_factory),
) -> BulkAffectedResponse:
    uc = EditStock(uow_factory)
    if payload.mode == "add":
        if payload.quantity <= 0:
            raise ValueError("La cantidad a sumar debe ser positiva.")
        uc.add_stock_to_multiple_products(payload.product_ids, payload.quantity)
    elif payload.mode == "subtract":
        if payload.quantity <= 0:
            raise ValueError("La cantidad a restar debe ser positiva.")
        uc.add_stock_to_multiple_products(payload.product_ids, -payload.quantity)
    else:
        uc.set_stock_bulk(payload.product_ids, payload.quantity)
    count = len(payload.product_ids)
    return BulkAffectedResponse(
        affected=count,
        message=f"Stock actualizado correctamente en {count} producto(s).",
    )


@router.post("/deactivate/bulk", response_model=BulkAffectedResponse)
def deactivate_products_bulk(
    payload: BulkProductIdsRequest,
    uow_factory: UowFactory = Depends(get_uow_factory),
) -> BulkAffectedResponse:
    affected = DeleteProduct(uow_factory).execute_bulk(payload.product_ids)
    return BulkAffectedResponse(
        affected=affected,
        message=f"{affected} producto(s) dado(s) de baja correctamente.",
    )


@router.post("/restore/bulk", response_model=BulkAffectedResponse)
def restore_products_bulk(
    payload: BulkProductIdsRequest,
    uow_factory: UowFactory = Depends(get_uow_factory),
) -> BulkAffectedResponse:
    affected = RestoreProduct(uow_factory).execute_bulk(payload.product_ids)
    return BulkAffectedResponse(
        affected=affected,
        message=f"{affected} producto(s) reactivado(s) correctamente.",
    )
