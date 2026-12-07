from decimal import Decimal
import pytest

from app.application.ports.producto_repository import ProductFilter
from app.application.use_cases.update_price import UpdatePrice


class _FakeProductRepo:
    def __init__(self):
        self.update_all_calls = []
        self.update_filtered_calls = []
        self.update_selected_calls = []
        self.update_to_value_calls = []

    def update_all_prices(self, multiplier: Decimal, updated_at=None):
        self.update_all_calls.append(multiplier)

    def update_filtered_prices(self, filtro: ProductFilter, multiplier: Decimal, updated_at=None):
        self.update_filtered_calls.append((filtro, multiplier, updated_at))
        return 3

    def update_selected_product_prices(self, ids_list, multiplier: Decimal, updated_at=None):
        self.update_selected_calls.append((list(ids_list), multiplier))

    def update_price_to_new_value(self, ids_list, new_price, updated_at=None):
        # new_price is Precio
        self.update_to_value_calls.append((list(ids_list), new_price.value))


class _FakeUoW:
    def __init__(self):
        self.product_repo = _FakeProductRepo()
        self.sale_repo = None
        self.commits = 0

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def commit(self):
        self.commits += 1

    def rollback(self):
        pass


def _factory(uow):
    return lambda: uow


@pytest.mark.unit
def test_update_all_parses_percent_and_calls_repo():
    uow = _FakeUoW()
    uc = UpdatePrice(_factory(uow))

    uc.update_all(10)  # +10% => 1.1000

    assert uow.product_repo.update_all_calls == [Decimal("1.1000")]
    assert uow.commits == 1


@pytest.mark.unit
def test_update_all_invalid_percent_raises():
    uow = _FakeUoW()
    uc = UpdatePrice(_factory(uow))

    with pytest.raises(ValueError):
        uc.update_all("abc")
    with pytest.raises(ValueError):
        uc.update_all("-150")


@pytest.mark.unit
def test_update_selected_handles_empty_ids():
    uow = _FakeUoW()
    uc = UpdatePrice(_factory(uow))

    assert uc.update_selected([], 5) is None
    assert uow.product_repo.update_selected_calls == []
    assert uow.commits == 0


@pytest.mark.unit
def test_update_selected_raises_on_zero_multiplier():
    uow = _FakeUoW()
    uc = UpdatePrice(_factory(uow))

    with pytest.raises(ValueError):
        uc.update_selected([1], -100.0)


@pytest.mark.unit
def test_update_selected_calls_repo():
    uow = _FakeUoW()
    uc = UpdatePrice(_factory(uow))

    uc.update_selected([1, 2], 5.0)

    assert uow.product_repo.update_selected_calls == [([1, 2], Decimal("1.0500"))]
    assert uow.commits == 1


@pytest.mark.unit
def test_update_to_new_value_wraps_precio():
    uow = _FakeUoW()
    uc = UpdatePrice(_factory(uow))

    uc.update_to_new_value([3, 4], "$12,34")

    assert len(uow.product_repo.update_to_value_calls) == 1
    ids, price_value = uow.product_repo.update_to_value_calls[0]
    assert ids == [3, 4]
    assert price_value == Decimal("12.34")
    assert uow.commits == 1


@pytest.mark.unit
def test_update_by_filter_calls_repo_and_commits():
    uow = _FakeUoW()
    uc = UpdatePrice(_factory(uow))
    filtro = ProductFilter(only_null_price_date=True)

    count = uc.update_by_filter(filtro, "15")

    assert count == 3
    assert len(uow.product_repo.update_filtered_calls) == 1
    passed_filter, mult, ts = uow.product_repo.update_filtered_calls[0]
    assert passed_filter == filtro
    assert mult == Decimal("1.1500")
    assert ts is not None
    assert uow.commits == 1
