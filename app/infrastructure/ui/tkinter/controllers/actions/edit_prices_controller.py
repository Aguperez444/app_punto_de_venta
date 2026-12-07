from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from app.application.ports.producto_repository import ProductFilter
from app.application.use_cases.query_products import QueryProducts
from app.application.use_cases.update_price import UpdatePrice
from app.infrastructure.database.sqlalchemy.unit_of_work.uow_factory import uow_factory
from app.infrastructure.ui.tkinter.controllers.confirm_action.update_all_prices_controller import (
    UpdateAllPricesController,
)
from app.infrastructure.ui.tkinter.controllers.individual_action.individual_edit_price_controller import (
    IndividualEditPriceController,
)

if TYPE_CHECKING:
    from app.infrastructure.ui.tkinter.views.views.edit_prices_view import EditPricesView

logger = logging.getLogger(__name__)


class EditPricesController:
    def __init__(self, view: EditPricesView, uow_factory_param=None):
        container = getattr(view, "container", None)
        self.uow_factory = (
            uow_factory_param
            or (container.uow_factory if container is not None else uow_factory)
        )
        self.clock = container.clock if container is not None else None
        self.view = view

    def finished_init(self):
        self.view.render_view()

    def load_products(self, filtro: ProductFilter | None = None) -> int:
        active_filter = filtro or ProductFilter()
        productos = QueryProducts(self.uow_factory).list_products(active_filter)
        if productos:
            self.view.pasar_al_cuadro(productos)
        else:
            self.view.clean_treeview()
        return len(productos)

    def update_prices_by_filter(self, filtro: ProductFilter, percentage_str: str) -> int:
        try:
            updated_count = UpdatePrice(self.uow_factory, clock=self.clock).update_by_filter(
                filtro, percentage_str
            )
        except ValueError as exc:
            logger.warning("Porcentaje inválido al actualizar precios filtrados: %s", exc)
            self.view.show_error(str(exc))
            return 0
        except Exception as exc:
            logger.exception("Error inesperado al actualizar precios filtrados")
            self.view.show_error(f"Error al actualizar los precios: {exc}")
            return 0

        self.view.cambios_realizados(percentage_str, updated_count)
        return updated_count

    # Compatibilidad con llamadas directas existentes
    def get_all_products(self):
        return self.load_products(ProductFilter())

    def get_all_products_alphabetically(self):
        return self.load_products(ProductFilter(alphabetical=True))

    def get_filtered_products(self, search_criteria: str):
        return self.load_products(ProductFilter(search=search_criteria))

    def get_filtered_products_alphabetically(self, search_criteria: str):
        return self.load_products(ProductFilter(search=search_criteria, alphabetical=True))

    def update_all_prices(self, percentage_str: str):
        return self.update_prices_by_filter(ProductFilter(), percentage_str)

    def open_individual_edit_price_window(self, mod_ids: list[int]):
        if not mod_ids:
            return
        IndividualEditPriceController(self.view, mod_ids, uow_factory_param=self.uow_factory)

    def open_update_all_prices_window(self):
        UpdateAllPricesController(self.view)
