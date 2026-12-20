from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

from app.application.dto.product_dto import ProductDTO, ProductMovementDTO, StaleProductDTO
from app.application.dto.sales_dto import SaleDetailDTO, SaleItemDTO, SaleSummaryDTO


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    version: str
    database: str


class ProductCreateRequest(BaseModel):
    nombre: str = Field(..., min_length=1, max_length=150)
    codigo: str = Field(..., min_length=1, max_length=50)
    precio: str | Decimal = Field(..., description="Precio unitario (ej: '150,50' o 150.50)")
    detalle: str = Field(default="", max_length=255)
    codigo_de_barras: str = Field(default="", max_length=100)
    stock: int = Field(default=0, description="Stock inicial (admite valores negativos)")


class ProductUpdateRequest(BaseModel):
    nombre: str = Field(..., min_length=1, max_length=150)
    codigo: str = Field(..., min_length=1, max_length=50)
    precio: str | Decimal
    detalle: str = Field(default="", max_length=255)
    codigo_de_barras: str = Field(default="", max_length=100)
    stock: int


class StockAdjustRequest(BaseModel):
    mode: Literal["add", "subtract", "set"] = "add"
    quantity: int = Field(..., description="Cantidad entera a sumar, restar o fijar")


class BulkStockAdjustRequest(BaseModel):
    product_ids: list[int] = Field(..., min_length=1)
    mode: Literal["add", "subtract", "set"] = "add"
    quantity: int = Field(..., description="Cantidad entera a sumar, restar o fijar")


class BulkProductIdsRequest(BaseModel):
    product_ids: list[int] = Field(..., min_length=1)


class BulkPriceUpdateRequest(BaseModel):
    product_ids: list[int] | None = Field(
        default=None,
        description="IDs de productos a actualizar; si es null y apply_to_all=True actualiza todos los activos",
    )
    apply_to_all: bool = False
    search: str | None = Field(
        default=None,
        description="Filtro de texto opcional al aplicar aumento masivo sobre el filtro actual",
    )
    percent: str | Decimal | None = Field(
        default=None,
        description="Porcentaje a aplicar (ej: '12.5' o '-10', debe ser > -100)",
    )
    new_price: str | Decimal | None = Field(
        default=None,
        description="Precio fijo a asignar a los productos indicados en product_ids",
    )
    price_updated_before: datetime | None = Field(
        default=None,
        description="Si se indica (con apply_to_all=True), actualiza solo productos sin modificación de precio desde esta fecha",
    )
    include_null_price_date: bool = Field(
        default=True,
        description="Incluir productos legacy sin fecha de modificación de precio al filtrar por price_updated_before",
    )
    only_null_price_date: bool = Field(
        default=False,
        description="Si es true (con apply_to_all=True), actualiza solo productos sin fecha de modificación de precio registrada",
    )


class ProductResponse(BaseModel):
    id_producto: int | None
    nombre: str
    codigo: str
    precio: Decimal
    precio_str: str
    detalle: str
    codigo_de_barras: str
    stock: int
    activo: bool
    fecha_creacion: datetime | None = None
    fecha_modificacion_precio: datetime | None = None

    @classmethod
    def from_dto(cls, dto: ProductDTO) -> ProductResponse:
        return cls(**dto.__dict__)


class ProductListResponse(BaseModel):
    total: int
    items: list[ProductResponse]


class StaleProductResponse(BaseModel):
    id_producto: int | None
    nombre: str
    codigo: str
    precio: Decimal
    precio_str: str
    detalle: str
    stock: int
    ultima_venta: datetime | None
    ultima_venta_str: str
    dias_sin_venta: int | None
    fecha_creacion: datetime | None = None

    @classmethod
    def from_dto(cls, dto: StaleProductDTO) -> StaleProductResponse:
        return cls(**dto.__dict__)


class ProductMovementResponse(BaseModel):
    id_producto: int | None
    nombre: str
    codigo: str
    precio: Decimal
    precio_str: str
    stock: int
    unidades_vendidas: int
    cantidad_ventas: int
    ingresos: Decimal
    ingresos_str: str
    ultima_venta: datetime | None
    ultima_venta_str: str
    dias_sin_venta: int | None
    fecha_creacion: datetime | None = None
    sugerencia: str

    @classmethod
    def from_dto(cls, dto: ProductMovementDTO) -> ProductMovementResponse:
        return cls(**dto.__dict__)


class SaleItemRequest(BaseModel):
    product_id: int = Field(..., gt=0)
    amount: int = Field(..., gt=0)


class SaleCreateRequest(BaseModel):
    items: list[SaleItemRequest] = Field(..., min_length=1)
    date: datetime | None = None


class SaleItemResponse(BaseModel):
    producto_id: int
    producto_nombre: str
    producto_codigo: str
    cantidad: int
    precio_unitario: Decimal
    precio_unitario_str: str
    subtotal: Decimal
    subtotal_str: str

    @classmethod
    def from_dto(cls, dto: SaleItemDTO) -> SaleItemResponse:
        return cls(**dto.__dict__)


class SaleSummaryResponse(BaseModel):
    venta_id: int | None
    fecha: datetime
    fecha_str: str
    hora_str: str
    resumen_productos: str
    cantidad_total: int
    items_count: int
    total: Decimal
    total_str: str

    @classmethod
    def from_dto(cls, dto: SaleSummaryDTO) -> SaleSummaryResponse:
        return cls(**dto.__dict__)


class SaleDetailResponse(BaseModel):
    venta_id: int | None
    fecha: datetime
    fecha_str: str
    hora_str: str
    total: Decimal
    total_str: str
    items: list[SaleItemResponse]

    @classmethod
    def from_dto(cls, dto: SaleDetailDTO) -> SaleDetailResponse:
        return cls(
            venta_id=dto.venta_id,
            fecha=dto.fecha,
            fecha_str=dto.fecha_str,
            hora_str=dto.hora_str,
            total=dto.total,
            total_str=dto.total_str,
            items=[SaleItemResponse.from_dto(item) for item in dto.items],
        )


class SaleCreatedResponse(BaseModel):
    venta_id: int
    message: str = "Venta registrada correctamente."


class MessageResponse(BaseModel):
    message: str


class BulkAffectedResponse(BaseModel):
    affected: int
    message: str


class AuthStatusResponse(BaseModel):
    configured: bool


class AdminPasswordVerifyRequest(BaseModel):
    password: str


class AdminPasswordVerifyResponse(BaseModel):
    valid: bool
    configured: bool


class AdminPasswordChangeRequest(BaseModel):
    current_password: str | None = None
    new_password: str = Field(..., min_length=4)
