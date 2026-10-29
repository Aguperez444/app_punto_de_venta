from __future__ import annotations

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
    BulkPriceUpdateRequest,
    MessageResponse,
    ProductCreateRequest,
    ProductListResponse,
    ProductResponse,
    ProductUpdateRequest,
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
    limit: int | None = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    uow_factory: UowFactory = Depends(get_uow_factory),
) -> ProductListResponse:
    filtro = ProductFilter(
        search=search,
        only_no_stock=only_no_stock,
        alphabetical=alphabetical,
        include_inactive=include_inactive,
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

    if payload.apply_to_all:
        uc.update_all(str(payload.percent))
        return MessageResponse(message="Precios de todos los productos actualizados correctamente.")

    if not payload.product_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Debe indicar product_ids o establecer apply_to_all=true.",
        )

    uc.update_selected(payload.product_ids, str(payload.percent))
    return MessageResponse(message="Precios de los productos seleccionados actualizados correctamente.")
