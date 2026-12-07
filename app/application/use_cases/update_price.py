from __future__ import annotations

from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from app.application.ports.clock import IClock
from app.application.ports.producto_repository import ProductFilter
from app.application.ports.unit_of_work import UowFactory
from app.domain.models.precio import Precio
from app.infrastructure.time.system_clock import SystemClock


class UpdatePrice:
    def __init__(self, uow_factory: UowFactory, clock: IClock | None = None):
        self.uow_factory = uow_factory
        self.clock = clock or SystemClock()

    @staticmethod
    def _parse_multiplier(percent: str | int | float | Decimal) -> Decimal:
        raw = str(percent).strip().replace(",", ".")
        try:
            pct = Decimal(raw)
        except (InvalidOperation, ValueError) as exc:
            raise ValueError("El porcentaje debe ser un número válido.") from exc

        multiplier = (Decimal("1") + (pct / Decimal("100"))).quantize(
            Decimal("0.0001"), rounding=ROUND_HALF_UP
        )
        if multiplier <= Decimal("0"):
            raise ValueError("El porcentaje debe ser mayor a -100% (el multiplicador debe ser positivo).")
        return multiplier

    def update_all(
        self,
        percent: str | int | float | Decimal = Decimal("0"),
        updated_at: datetime | None = None,
    ) -> None:
        percent_multiplier = self._parse_multiplier(percent)
        ts = updated_at or self.clock.now()

        with self.uow_factory() as uow:
            uow.product_repo.update_all_prices(percent_multiplier, updated_at=ts)
            uow.commit()

    def update_by_filter(
        self,
        filtro: ProductFilter,
        percent: str | int | float | Decimal = Decimal("0"),
        updated_at: datetime | None = None,
    ) -> int:
        """Actualiza por porcentaje solo los productos activos que coinciden con `filtro`."""
        percent_multiplier = self._parse_multiplier(percent)
        ts = updated_at or self.clock.now()

        with self.uow_factory() as uow:
            count = uow.product_repo.update_filtered_prices(
                filtro, percent_multiplier, updated_at=ts
            )
            uow.commit()
            return count

    def update_selected(
        self,
        ids_list: list[int],
        percent: str | int | float | Decimal = Decimal("0"),
        updated_at: datetime | None = None,
    ) -> None:
        if not ids_list:
            return
        percent_multiplier = self._parse_multiplier(percent)
        ts = updated_at or self.clock.now()

        with self.uow_factory() as uow:
            uow.product_repo.update_selected_product_prices(
                ids_list, percent_multiplier, updated_at=ts
            )
            uow.commit()

    def update_to_new_value(
        self,
        ids_list: list[int],
        new_price: str,
        updated_at: datetime | None = None,
    ) -> None:
        if not ids_list:
            return
        new_price_value = Precio.from_string(new_price)
        ts = updated_at or self.clock.now()
        with self.uow_factory() as uow:
            uow.product_repo.update_price_to_new_value(
                ids_list, new_price_value, updated_at=ts
            )
            uow.commit()
