from datetime import datetime
from decimal import Decimal
import pytest

from app.application.ports.producto_repository import ProductFilter
from app.application.use_cases.add_product import AddProduct
from app.application.use_cases.query_products import QueryProducts
from app.application.use_cases.query_sales import QuerySales
from app.domain.models.detalle_venta import DetalleVenta
from app.domain.models.precio import Precio
from app.domain.models.producto import Producto
from app.domain.models.stock import Stock
from app.domain.models.venta import Venta
from app.infrastructure.database.sqlalchemy.mappers.detalle_venta_mapper import DetalleVentaMapper
from app.infrastructure.database.sqlalchemy.mappers.producto_mapper import ProductoMapper
from app.infrastructure.database.sqlalchemy.mappers.venta_mapper import VentaMapper
from app.infrastructure.time.system_clock import SystemClock

pytestmark = pytest.mark.integration


def test_uow_rolls_back_on_exception_and_when_not_committed(uow_factory_integration):
    # Sin commit explícito -> rollback automático
    with uow_factory_integration() as uow:
        p = Producto.from_string("NoGuardado", "NG1", "100,00", "", "", "5")
        uow.product_repo.save_product(p)

    qp = QueryProducts(uow_factory_integration)
    assert qp.get_all() == []

    # Con excepción -> rollback automático
    with pytest.raises(RuntimeError):
        with uow_factory_integration() as uow:
            p = Producto.from_string("ConError", "CE1", "100,00", "", "", "5")
            uow.product_repo.save_product(p)
            raise RuntimeError("Fallo simulado")

    assert qp.get_all() == []


def test_repository_pagination_sorting_and_no_stock_filters(uow_factory_integration):
    add = AddProduct(uow_factory_integration)
    p_c = add.execute("Crema", "C1", "300,00", "Piel", "779C", "0")
    p_a = add.execute("Alcohol", "A1", "200,00", "70%", "779A", "-2")
    p_b = add.execute("Banda", "B1", "100,00", "Adhesiva", "779B", "10")

    qp = QueryProducts(uow_factory_integration)

    alpha = qp.get_all_alphabetically()
    assert [p.nombre for p in alpha] == ["Alcohol", "Banda", "Crema"]

    paged = qp.list_products(ProductFilter(alphabetical=True, limit=2, offset=1))
    assert [p.nombre for p in paged] == ["Banda", "Crema"]

    no_stock_alpha = qp.get_no_stock_alphabetically()
    assert [p.nombre for p in no_stock_alpha] == ["Alcohol", "Crema"]

    filtered_ns = qp.get_filtered_no_stock("Alc")
    assert [p.nombre for p in filtered_ns] == ["Alcohol"]

    filtered_ns_alpha = qp.get_filtered_no_stock_alphabetically("a")
    assert [p.nombre for p in filtered_ns_alpha] == ["Alcohol", "Crema"]

    by_ids = qp.get_by_id_list([p_a.id_producto, p_c.id_producto])
    assert {p.id_producto for p in by_ids} == {p_a.id_producto, p_c.id_producto}
    assert qp.get_by_id_list([]) == []

    assert qp.get_by_barcode("") is None
    assert qp.get_by_barcode("NO_EXISTE") is None
    assert qp.get_product_name_by_id(p_b.id_producto) == "Banda"
    assert qp.get_product_name_by_id(99999) == ""


def test_query_sales_by_month_and_missing_id(uow_factory_integration):
    qs = QuerySales(uow_factory_integration)
    assert qs.get_by_id(99999) is None
    assert qs.by_month(2026, 10) == []


def test_mappers_and_system_clock():
    now = SystemClock().now()
    assert isinstance(now, datetime)

    prod = Producto(10, "Gasas", "GAS", Precio(Decimal("45.00")), "Estériles", "779G", Stock(4))
    prod_orm = ProductoMapper.to_orm_producto(prod)
    assert prod_orm.id == 10
    assert prod_orm.nombre == "Gasas"

    det = DetalleVenta(5, 10, 2, 3, Precio(Decimal("45.00")), product=prod)
    det_orm = DetalleVentaMapper.new_to_orm_detalle_venta(det)
    assert det_orm.id_producto == 10
    assert det_orm.cantidad == 3

    venta = Venta(2, Precio(Decimal("135.00")), datetime(2026, 10, 27, 9, 0, 0), [det])
    venta_orm = VentaMapper.to_orm_venta(venta)
    assert venta_orm.id == 2
    assert venta_orm.total_price == Decimal("135.00")
