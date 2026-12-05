from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP

from app.domain.models.precio import Precio
from app.domain.models.producto import Producto


def _format_last_sale(last_sale: datetime | None, reference_date: datetime) -> tuple[str, int | None]:
    if last_sale is None:
        return "Nunca vendido", None
    dias = max(0, (reference_date - last_sale).days)
    return f"{last_sale.strftime('%d/%m/%Y')} (hace {dias} días)", dias


@dataclass(frozen=True)
class ProductDTO:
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
    def from_domain(cls, producto: Producto) -> ProductDTO:
        return cls(
            id_producto=producto.id_producto,
            nombre=producto.nombre,
            codigo=producto.codigo,
            precio=producto.precio.value,
            precio_str=str(producto.precio),
            detalle=producto.detalle,
            codigo_de_barras=producto.codigo_de_barras,
            stock=producto.stock.value,
            activo=producto.activo,
            fecha_creacion=producto.fecha_creacion,
            fecha_modificacion_precio=producto.fecha_modificacion_precio,
        )


@dataclass(frozen=True)
class StaleProductDTO:
    """Producto activo candidato a dar de baja por llevar mucho tiempo sin ventas."""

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
    def from_domain(
        cls,
        producto: Producto,
        last_sale: datetime | None,
        reference_date: datetime | None = None,
    ) -> StaleProductDTO:
        ref = reference_date or datetime.now()
        ultima_str, dias = _format_last_sale(last_sale, ref)
        return cls(
            id_producto=producto.id_producto,
            nombre=producto.nombre,
            codigo=producto.codigo,
            precio=producto.precio.value,
            precio_str=str(producto.precio),
            detalle=producto.detalle,
            stock=producto.stock.value,
            ultima_venta=last_sale,
            ultima_venta_str=ultima_str,
            dias_sin_venta=dias,
            fecha_creacion=producto.fecha_creacion,
        )


@dataclass(frozen=True)
class ProductMovementDTO:
    """Métrica de rotación de un producto (poco movimiento o mucho movimiento)."""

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
    fecha_creacion: datetime | None
    sugerencia: str

    @classmethod
    def from_domain(
        cls,
        producto: Producto,
        unidades_vendidas: int,
        cantidad_ventas: int,
        ingresos: Decimal,
        last_sale: datetime | None,
        *,
        mode: str = "slow",
        reference_date: datetime | None = None,
    ) -> ProductMovementDTO:
        ref = reference_date or datetime.now()
        ultima_str, dias = _format_last_sale(last_sale, ref)
        ingresos_q = Decimal(ingresos or Decimal("0.00")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        stock_val = producto.stock.value

        if mode == "fast":
            if stock_val <= 0:
                sugerencia = "Stock agotado/negativo · Reponer urgente"
            elif stock_val <= max(5, unidades_vendidas // 2):
                sugerencia = "Stock bajo para la demanda · Reponer / evaluar precio"
            else:
                sugerencia = "Alta demanda · Evaluar ajuste de precio"
        else:
            if last_sale is None and stock_val > 0:
                sugerencia = "Nunca vendido con stock · Evaluar descuento"
            elif unidades_vendidas == 0 and stock_val > 0:
                sugerencia = "Sin ventas en el período · Evaluar descuento"
            elif stock_val > 0:
                sugerencia = "Rotación baja · Evaluar promoción/descuento"
            else:
                sugerencia = "Sin rotación y sin stock · Evaluar baja"

        return cls(
            id_producto=producto.id_producto,
            nombre=producto.nombre,
            codigo=producto.codigo,
            precio=producto.precio.value,
            precio_str=str(producto.precio),
            stock=stock_val,
            unidades_vendidas=int(unidades_vendidas),
            cantidad_ventas=int(cantidad_ventas),
            ingresos=ingresos_q,
            ingresos_str=str(Precio(ingresos_q)),
            ultima_venta=last_sale,
            ultima_venta_str=ultima_str,
            dias_sin_venta=dias,
            fecha_creacion=producto.fecha_creacion,
            sugerencia=sugerencia,
        )
