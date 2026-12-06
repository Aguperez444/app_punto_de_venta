from __future__ import annotations

import csv
import logging
from pathlib import Path
from typing import TYPE_CHECKING

from app.application.dto.product_dto import ProductMovementDTO
from app.application.use_cases.query_products import QueryProducts
from app.application.use_cases.update_price import UpdatePrice
from app.infrastructure.database.sqlalchemy.unit_of_work.uow_factory import uow_factory

if TYPE_CHECKING:
    from app.infrastructure.ui.tkinter.views.views.product_movement_view import (
        ProductMovementView,
    )

logger = logging.getLogger(__name__)


class ProductMovementController:
    """Controlador para reportes de productos de poco y mucho movimiento."""

    def __init__(self, view: ProductMovementView, uow_factory_param=None):
        self.view = view
        container = getattr(view, "container", None)
        self.uow_factory = (
            uow_factory_param
            or (container.uow_factory if container is not None else uow_factory)
        )
        self.current_slow_items: list[ProductMovementDTO] = []
        self.current_fast_items: list[ProductMovementDTO] = []

    def finished_init(self) -> None:
        self.view.render_view()

    def load_slow_moving(
        self,
        period_days: int = 90,
        *,
        only_with_stock: bool = True,
        exclude_never_sold: bool = False,
        max_units_sold: int = 2,
        min_age_days: int = 90,
        limit: int = 150,
    ) -> None:
        try:
            items = QueryProducts(self.uow_factory).get_slow_moving_products(
                period_days=period_days,
                min_age_days=min_age_days,
                only_with_stock=only_with_stock,
                exclude_never_sold=exclude_never_sold,
                max_units_sold=max_units_sold,
                limit=limit,
            )
            self.current_slow_items = items
            self.view.mostrar_poco_movimiento(items)
        except Exception as exc:
            logger.exception("Error al consultar productos de poco movimiento")
            self.view.show_error(f"Error al cargar reporte de poco movimiento: {exc}")

    def load_fast_moving(
        self,
        period_days: int = 30,
        *,
        min_units_sold: int = 1,
        limit: int = 150,
    ) -> None:
        try:
            items = QueryProducts(self.uow_factory).get_fast_moving_products(
                period_days=period_days,
                min_units_sold=min_units_sold,
                limit=limit,
            )
            self.current_fast_items = items
            self.view.mostrar_mucho_movimiento(items)
        except Exception as exc:
            logger.exception("Error al consultar productos de mucho movimiento")
            self.view.show_error(f"Error al cargar reporte de mucho movimiento: {exc}")

    def apply_percentage_adjustment(self, product_ids: list[int], percent: str) -> bool:
        if not product_ids:
            self.view.show_error("Seleccione al menos un producto.")
            return False
        try:
            UpdatePrice(self.uow_factory).update_selected(product_ids, percent=percent)
            n = len(product_ids)
            label = "1 producto" if n == 1 else f"{n} productos"
            self.view.show_message(f"Precio actualizado ({percent}%) en {label} correctamente.")
            return True
        except ValueError as ve:
            self.view.show_error(str(ve))
            return False
        except Exception as exc:
            logger.exception("Error al aplicar ajuste porcentual (%s%%) a %s", percent, product_ids)
            self.view.show_error(f"Error al actualizar precios: {exc}")
            return False

    def export_items_to_csv(self, items: list[ProductMovementDTO], filepath: str) -> bool:
        if not items:
            self.view.show_message("No hay datos en esta pestaña para exportar.")
            return False
        try:
            target = Path(filepath)
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("w", newline="", encoding="utf-8-sig") as fh:
                writer = csv.writer(fh, delimiter=";")
                writer.writerow(
                    [
                        "ID",
                        "Producto",
                        "Código",
                        "Precio",
                        "Stock",
                        "Unidades vendidas",
                        "Cantidad ventas",
                        "Ingresos",
                        "Última venta",
                        "Sugerencia",
                    ]
                )
                for item in items:
                    writer.writerow(
                        [
                            item.id_producto or "",
                            item.nombre,
                            item.codigo,
                            item.precio_str,
                            item.stock,
                            item.unidades_vendidas,
                            item.cantidad_ventas,
                            item.ingresos_str,
                            item.ultima_venta_str,
                            item.sugerencia,
                        ]
                    )
            self.view.show_message(f"Reporte exportado correctamente en:\n{target}")
            return True
        except Exception as exc:
            logger.exception("Error al exportar reporte de movimiento a CSV")
            self.view.show_error(f"Error al exportar CSV: {exc}")
            return False
