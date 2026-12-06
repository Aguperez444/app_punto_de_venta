from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from app.application.use_cases.delete_product import DeleteProduct, RestoreProduct
from app.application.use_cases.query_products import QueryProducts
from app.domain.custom_errors import DomainValidationError
from app.infrastructure.database.sqlalchemy.unit_of_work.uow_factory import uow_factory

if TYPE_CHECKING:
    from app.infrastructure.ui.tkinter.views.views.deactivate_products_view import (
        DeactivateProductsView,
    )

logger = logging.getLogger(__name__)


class DeactivateProductsController:
    """Controlador para la vista de baja de productos (catálogo general + recomendados sin ventas)."""

    def __init__(self, view: DeactivateProductsView, uow_factory_param=None):
        self.view = view
        container = getattr(view, "container", None)
        self.uow_factory = (
            uow_factory_param
            or (container.uow_factory if container is not None else uow_factory)
        )

    def finished_init(self) -> None:
        self.view.render_view()

    def get_all_products(self, include_inactive: bool = False) -> None:
        productos = QueryProducts(self.uow_factory).get_all(include_inactive=include_inactive)
        self.view.pasar_al_cuadro(productos)

    def get_all_products_alphabetically(self, include_inactive: bool = False) -> None:
        productos = QueryProducts(self.uow_factory).get_all_alphabetically(
            include_inactive=include_inactive
        )
        self.view.pasar_al_cuadro(productos)

    def get_filtered_products(self, search_criteria: str, include_inactive: bool = False) -> None:
        found_products = QueryProducts(self.uow_factory).get_filtered(
            search_criteria, include_inactive=include_inactive
        )
        if found_products:
            self.view.pasar_al_cuadro(found_products)
        else:
            self.view.clean_treeview()

    def get_filtered_products_alphabetically(
        self, search_criteria: str, include_inactive: bool = False
    ) -> None:
        found_products = QueryProducts(self.uow_factory).get_filtered_alphabetically(
            search_criteria, include_inactive=include_inactive
        )
        if found_products:
            self.view.pasar_al_cuadro(found_products)
        else:
            self.view.clean_treeview()

    def load_stale_products(
        self,
        inactive_days: int = 180,
        *,
        only_never_sold: bool = False,
        exclude_never_sold: bool = False,
        min_age_days: int = 90,
        limit: int = 200,
    ) -> None:
        try:
            stale_items = QueryProducts(self.uow_factory).get_stale_products(
                inactive_days=inactive_days,
                only_never_sold=only_never_sold,
                exclude_never_sold=exclude_never_sold,
                min_age_days=min_age_days,
                limit=limit,
            )
            self.view.mostrar_recomendados(stale_items)
        except Exception as exc:
            logger.exception("Error al consultar productos recomendados para baja")
            self.view.show_error(f"Error al cargar productos recomendados: {exc}")

    def deactivate_products(self, product_ids: list[int]) -> int:
        if not product_ids:
            self.view.show_error("Seleccione al menos un producto para dar de baja.")
            return 0
        try:
            affected = DeleteProduct(self.uow_factory).execute_bulk(product_ids)
            if affected == 1:
                self.view.show_message(
                    "1 producto dado de baja (archivado) correctamente.\n"
                    "El historial de ventas previas se mantiene intacto."
                )
            elif affected > 1:
                self.view.show_message(
                    f"{affected} productos dados de baja (archivados) correctamente.\n"
                    "El historial de ventas previas se mantiene intacto."
                )
            else:
                self.view.show_message("No había productos activos para dar de baja.")
            return affected
        except DomainValidationError as dve:
            logger.warning("No se pudieron dar de baja los productos %s: %s", product_ids, dve)
            self.view.show_error(str(dve))
            return 0
        except Exception as exc:
            logger.exception("Error inesperado al dar de baja productos %s", product_ids)
            self.view.show_error(f"Error al dar de baja productos: {exc}")
            return 0

    def restore_products(self, product_ids: list[int]) -> int:
        if not product_ids:
            self.view.show_error("Seleccione al menos un producto para reactivar.")
            return 0
        try:
            affected = RestoreProduct(self.uow_factory).execute_bulk(product_ids)
            if affected == 1:
                self.view.show_message("1 producto reactivado correctamente.")
            elif affected > 1:
                self.view.show_message(f"{affected} productos reactivados correctamente.")
            else:
                self.view.show_message("No había productos archivados para reactivar.")
            return affected
        except DomainValidationError as dve:
            logger.warning("No se pudieron reactivar los productos %s: %s", product_ids, dve)
            self.view.show_error(str(dve))
            return 0
        except Exception as exc:
            logger.exception("Error inesperado al reactivar productos %s", product_ids)
            self.view.show_error(f"Error al reactivar productos: {exc}")
            return 0
