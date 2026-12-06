from __future__ import annotations

from datetime import datetime

from app.application.ports.clock import IClock
from app.application.ports.unit_of_work import UowFactory
from app.domain.models.producto import Producto
from app.infrastructure.time.system_clock import SystemClock


class AddProduct:
    def __init__(self, uow_factory: UowFactory, clock: IClock | None = None):
        self.uow_factory = uow_factory
        self.clock = clock or SystemClock()

    def execute(
        self,
        nombre: str,
        codigo: str,
        precio_param: str,
        detalle: str,
        codigo_de_barras: str,
        stock_param: str,
        fecha_creacion: datetime | None = None,
        fecha_modificacion_precio: datetime | None = None,
    ) -> Producto:
        created_at = fecha_creacion if fecha_creacion is not None else self.clock.now()
        price_mod_at = (
            fecha_modificacion_precio if fecha_modificacion_precio is not None else created_at
        )
        with self.uow_factory() as uow:
            nuevo_producto = Producto.from_string(
                nombre,
                codigo,
                precio_param,
                detalle,
                codigo_de_barras,
                stock_param,
                fecha_creacion=created_at,
                fecha_modificacion_precio=price_mod_at,
            )

            uow.product_repo.save_product(nuevo_producto)
            uow.commit()
            return nuevo_producto
