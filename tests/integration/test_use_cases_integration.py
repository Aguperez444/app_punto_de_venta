from datetime import datetime, timedelta
from decimal import Decimal
import pytest

from app.application.ports.producto_repository import ProductFilter
from app.application.use_cases.add_product import AddProduct
from app.application.use_cases.delete_product import DeleteProduct, RestoreProduct
from app.application.use_cases.edit_product_info import EditProductInfo
from app.application.use_cases.edit_stock import EditStock
from app.application.use_cases.query_products import QueryProducts
from app.application.use_cases.query_sales import QuerySales
from app.application.use_cases.register_sale import RegisterSale, SaleItemInput
from app.application.use_cases.update_price import UpdatePrice
from app.infrastructure.ui.tkinter.views.windows.find_bdd_window import run_alembic_upgrade

pytestmark = pytest.mark.integration


def create_product(
    uow_factory,
    nombre="Prod A",
    codigo="PA",
    precio="100,00",
    detalle="",
    cod_barras="",
    stock="5",
    fecha_creacion=None,
):
    add_uc = AddProduct(uow_factory)
    return add_uc.execute(
        nombre, codigo, precio, detalle, cod_barras, stock, fecha_creacion=fecha_creacion
    )


def test_add_and_query_product_integration(uow_factory_integration):
    prod = create_product(
        uow_factory_integration,
        nombre="Ibuprofeno",
        codigo="IBU400",
        precio="123,45",
        detalle="Caja x10",
        cod_barras="7790001112223",
        stock="7",
    )

    assert prod.id_producto is not None

    qp = QueryProducts(uow_factory_integration)
    fetched = qp.get_by_id(prod.id_producto)
    assert fetched is not None
    assert fetched.nombre == "Ibuprofeno"
    assert fetched.codigo == "IBU400"
    assert fetched.precio.value == Decimal("123.45")
    assert fetched.stock.value == 7

    by_barcode = qp.get_by_barcode("7790001112223")
    assert by_barcode is not None and by_barcode.id_producto == prod.id_producto

    assert qp.get_filtered("NO_EXISTE_XYZ") == []


def test_edit_product_info_integration(uow_factory_integration):
    prod = create_product(
        uow_factory_integration,
        nombre="Paracetamol",
        codigo="PARA500",
        precio="200,00",
        detalle="Caja x16",
        cod_barras="123",
        stock="3",
    )

    epi = EditProductInfo(uow_factory_integration)
    epi.execute(
        id_producto=prod.id_producto,
        nombre="Paracetamol Forte",
        codigo="PARA650",
        precio="250,50",
        stock_param="10",
        detalle="Caja x 20",
        codigo_de_barras="456",
    )

    qp = QueryProducts(uow_factory_integration)
    updated = qp.get_by_id(prod.id_producto)
    assert updated is not None
    assert updated.nombre == "Paracetamol Forte"
    assert updated.codigo == "PARA650"
    assert updated.precio.value == Decimal("250.50")
    assert updated.stock.value == 10


def test_edit_stock_bulk_and_negative_integration(uow_factory_integration):
    p1 = create_product(uow_factory_integration, nombre="P1", codigo="C1", stock="5")
    p2 = create_product(uow_factory_integration, nombre="P2", codigo="C2", stock="2")

    es = EditStock(uow_factory_integration)
    # set_stock_bulk fija el valor (no suma)
    es.set_stock_bulk([p1.id_producto, p2.id_producto], 10)

    qp = QueryProducts(uow_factory_integration)
    assert qp.get_by_id(p1.id_producto).stock.value == 10
    assert qp.get_by_id(p2.id_producto).stock.value == 10

    # Restar más que el stock actual queda negativo (permitido por regla de negocio)
    es.add_stock_to_multiple_products([p1.id_producto, p2.id_producto], -14)
    assert qp.get_by_id(p1.id_producto).stock.value == -4
    assert qp.get_by_id(p2.id_producto).stock.value == -4

    no_stock = qp.get_no_stock()
    assert len(no_stock) == 2


def test_update_price_all_selected_and_manual_integration(uow_factory_integration):
    p1 = create_product(uow_factory_integration, nombre="A", codigo="A", precio="100,00")
    p2 = create_product(uow_factory_integration, nombre="B", codigo="B", precio="50,00")

    up = UpdatePrice(uow_factory_integration)
    up.update_selected([p1.id_producto, p2.id_producto], percent="10")

    qp = QueryProducts(uow_factory_integration)
    assert qp.get_by_id(p1.id_producto).precio.value == Decimal("110.00")
    assert qp.get_by_id(p2.id_producto).precio.value == Decimal("55.00")

    up.update_all("12,5")
    assert qp.get_by_id(p1.id_producto).precio.value == Decimal("123.75")
    assert qp.get_by_id(p2.id_producto).precio.value == Decimal("61.88")

    up.update_to_new_value([p2.id_producto], "$99,90")
    assert qp.get_by_id(p2.id_producto).precio.value == Decimal("99.90")


def test_register_sale_cart_negative_stock_and_soft_delete_integration(uow_factory_integration):
    p1 = create_product(uow_factory_integration, nombre="Jarabe", codigo="JAR", precio="33,33", stock="1")
    p2 = create_product(uow_factory_integration, nombre="Alcohol", codigo="ALC", precio="50,00", stock="0")

    rs = RegisterSale(uow_factory_integration)
    sale_date = datetime(2026, 8, 22, 11, 30, 0)
    sale_id = rs.execute_cart(
        [
            SaleItemInput(p1.id_producto, 2),
            SaleItemInput(p2.id_producto, 3),
        ],
        date=sale_date,
    )

    assert isinstance(sale_id, int) and sale_id > 0

    qp = QueryProducts(uow_factory_integration)
    assert qp.get_by_id(p1.id_producto).stock.value == -1
    assert qp.get_by_id(p2.id_producto).stock.value == -3

    # Soft-delete de un producto vendido preserva integridad de ventas previas
    DeleteProduct(uow_factory_integration).execute(p1.id_producto)
    assert len(qp.get_all()) == 1
    assert len(qp.get_all(include_inactive=True)) == 2
    assert qp.count_products(ProductFilter(include_inactive=False)) == 1

    qs = QuerySales(uow_factory_integration)
    fetched_sale = qs.get_by_id(sale_id)
    assert fetched_sale is not None
    assert len(fetched_sale.detalles) == 2
    assert fetched_sale.total_price.value == Decimal("216.66")

    same_day = qs.by_date(sale_date)
    assert len(same_day) == 1
    next_day = sale_date + timedelta(days=1)
    assert any(s.id_venta == sale_id for s in qs.by_range(sale_date - timedelta(hours=1), next_day))

    # Reactivar producto
    RestoreProduct(uow_factory_integration).execute(p1.id_producto)
    assert len(qp.get_all()) == 2


def test_alembic_upgrade_helper_creates_schema(tmp_path):
    db_file = tmp_path / "alembic_int.db"
    ok, msg = run_alembic_upgrade(f"sqlite:///{db_file}")
    assert ok is True, msg


def test_alembic_upgrade_migrates_legacy_db_without_activo_column(tmp_path):
    import sqlite3
    from app.infrastructure.database.sqlalchemy.unit_of_work.uow_factory import build_uow_factory

    db_file = tmp_path / "legacy_farma.db"
    conn = sqlite3.connect(db_file)
    try:
        conn.execute(
            """
            CREATE TABLE "Productos" (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre VARCHAR(150) NOT NULL,
                codigo VARCHAR(50) NOT NULL,
                precio NUMERIC NOT NULL,
                detalle VARCHAR(255),
                codigo_de_barras VARCHAR(100),
                stock INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        conn.execute(
            """
            INSERT INTO "Productos" (nombre, codigo, precio, detalle, codigo_de_barras, stock)
            VALUES ('Elixir Legacy', 'ELX1', 150.00, 'Frasco', '779001', 4)
            """
        )
        conn.commit()
    finally:
        conn.close()

    db_url = f"sqlite:///{db_file}"
    ok, msg = run_alembic_upgrade(db_url)
    assert ok is True, msg

    factory, engine = build_uow_factory(db_url)
    try:
        qp = QueryProducts(factory)
        found = qp.get_filtered("el")
        assert len(found) == 1
        assert found[0].nombre == "Elixir Legacy"
        assert found[0].activo is True
    finally:
        engine.dispose()


def test_query_products_tolerates_legacy_rows_with_blank_nombre_or_codigo(session_factory, uow_factory_integration):
    from app.infrastructure.database.sqlalchemy.models.producto_orm import ProductoORM

    with session_factory() as session:
        session.add(
            ProductoORM(
                nombre="",
                codigo="",
                precio=Decimal("10.00"),
                detalle=None,
                codigo_de_barras=None,
                stock=0,
                activo=True,
            )
        )
        session.commit()

    qp = QueryProducts(uow_factory_integration)
    all_products = qp.get_all()
    assert len(all_products) == 1
    assert all_products[0].nombre == ""
    assert all_products[0].codigo == ""


def test_stale_products_query_and_bulk_soft_delete_integration(
    session_factory, uow_factory_integration
):
    from app.infrastructure.database.sqlalchemy.models.producto_orm import ProductoORM

    ref_date = datetime(2026, 12, 1, 12, 0, 0)
    old_created = ref_date - timedelta(days=300)
    recent_created = ref_date - timedelta(days=20)

    p_recent_sale = create_product(
        uow_factory_integration,
        nombre="Reciente",
        codigo="REC",
        stock="10",
        fecha_creacion=old_created,
    )
    p_old_sale = create_product(
        uow_factory_integration,
        nombre="Antiguo",
        codigo="ANT",
        stock="4",
        fecha_creacion=old_created,
    )
    p_never_old = create_product(
        uow_factory_integration,
        nombre="Sin Ventas Viejo",
        codigo="SNV",
        stock="2",
        fecha_creacion=old_created,
    )
    # Producto cargado hace apenas 20 días -> NO debe sugerirse para dar de baja
    p_brand_new = create_product(
        uow_factory_integration,
        nombre="Nuevo Recien Cargado",
        codigo="NEW",
        stock="15",
        fecha_creacion=recent_created,
    )
    p_archived = create_product(
        uow_factory_integration,
        nombre="Archivado",
        codigo="ARC",
        stock="1",
        fecha_creacion=old_created,
    )

    # Producto legacy sin fecha_creacion (NULL) -> retrocompatible, elegible para sugerencia
    with session_factory() as session:
        legacy_orm = ProductoORM(
            nombre="Legacy Sin Fecha",
            codigo="LEG",
            precio=Decimal("50.00"),
            stock=0,
            activo=True,
            fecha_creacion=None,
        )
        session.add(legacy_orm)
        session.commit()
        legacy_id = legacy_orm.id

    assert p_brand_new.fecha_creacion == recent_created

    rs = RegisterSale(uow_factory_integration)
    rs.execute_cart([SaleItemInput(p_recent_sale.id_producto, 1)], date=ref_date - timedelta(days=5))
    rs.execute_cart([SaleItemInput(p_old_sale.id_producto, 1)], date=ref_date - timedelta(days=250))

    del_uc = DeleteProduct(uow_factory_integration)
    del_uc.execute(p_archived.id_producto)

    qp = QueryProducts(uow_factory_integration)
    stale = qp.get_stale_products(inactive_days=180, min_age_days=90, reference_date=ref_date)

    # Primero nunca vendidos (legacy + viejo), luego venta más antigua; excluye recién cargado, venta reciente y archivado
    assert [item.id_producto for item in stale] == [
        legacy_id,
        p_never_old.id_producto,
        p_old_sale.id_producto,
    ]
    assert stale[0].ultima_venta is None
    assert stale[0].ultima_venta_str == "Nunca vendido"
    assert stale[2].dias_sin_venta == 250
    assert "hace 250 días" in stale[2].ultima_venta_str

    # Con exclude_never_sold=True -> oculta todos los nunca vendidos (solo queda p_old_sale)
    stale_no_never = qp.get_stale_products(
        inactive_days=180, exclude_never_sold=True, min_age_days=90, reference_date=ref_date
    )
    assert [item.id_producto for item in stale_no_never] == [p_old_sale.id_producto]

    never_only = qp.get_stale_products(
        only_never_sold=True, min_age_days=90, reference_date=ref_date
    )
    assert [item.id_producto for item in never_only] == [legacy_id, p_never_old.id_producto]

    # Baja masiva en bloque
    affected = del_uc.execute_bulk([legacy_id, p_never_old.id_producto, p_old_sale.id_producto])
    assert affected == 3
    assert qp.get_stale_products(inactive_days=180, min_age_days=90, reference_date=ref_date) == []

    # Reactivación masiva
    restored = RestoreProduct(uow_factory_integration).execute_bulk([p_old_sale.id_producto])
    assert restored == 1
    assert qp.get_by_id(p_old_sale.id_producto).activo is True


def test_slow_and_fast_moving_products_integration(uow_factory_integration):
    ref_date = datetime(2026, 12, 1, 12, 0, 0)
    old_created = ref_date - timedelta(days=200)
    recent_created = ref_date - timedelta(days=15)

    p_hot = create_product(
        uow_factory_integration,
        nombre="Estrella Alta Demanda",
        codigo="HOT",
        precio="200,00",
        stock="3",
        fecha_creacion=old_created,
    )
    p_mid = create_product(
        uow_factory_integration,
        nombre="Venta Media",
        codigo="MID",
        precio="100,00",
        stock="12",
        fecha_creacion=old_created,
    )
    p_slow_stuck = create_product(
        uow_factory_integration,
        nombre="Clavo Con Stock",
        codigo="SLW",
        precio="300,00",
        stock="25",
        fecha_creacion=old_created,
    )
    p_slow_no_stock = create_product(
        uow_factory_integration,
        nombre="Sin Stock Sin Venta",
        codigo="SNS",
        precio="150,00",
        stock="0",
        fecha_creacion=old_created,
    )
    # Producto nuevo (< 90 días) -> no debe aparecer en poco movimiento
    create_product(
        uow_factory_integration,
        nombre="Recien Ingresado",
        codigo="NEW2",
        precio="500,00",
        stock="30",
        fecha_creacion=recent_created,
    )

    rs = RegisterSale(uow_factory_integration)
    # p_hot vende 10 unidades (stock queda en -7 -> crítico)
    rs.execute_cart([SaleItemInput(p_hot.id_producto, 6)], date=ref_date - timedelta(days=3))
    rs.execute_cart([SaleItemInput(p_hot.id_producto, 4)], date=ref_date - timedelta(days=1))
    # p_mid vende 4 unidades
    rs.execute_cart([SaleItemInput(p_mid.id_producto, 4)], date=ref_date - timedelta(days=10))
    # p_slow_stuck tuvo 1 sola venta vieja (hace 120 días)
    rs.execute_cart([SaleItemInput(p_slow_stuck.id_producto, 1)], date=ref_date - timedelta(days=120))

    qp = QueryProducts(uow_factory_integration)

    # Poco movimiento (90 días, solo con stock > 0, máx 2 unidades, edad >= 90 días)
    slow = qp.get_slow_moving_products(
        period_days=90,
        min_age_days=90,
        only_with_stock=True,
        max_units_sold=2,
        reference_date=ref_date,
    )
    assert [item.id_producto for item in slow] == [p_slow_stuck.id_producto]
    assert slow[0].unidades_vendidas == 0
    assert slow[0].stock == 24
    assert "descuento" in slow[0].sugerencia.lower()

    # Incluyendo productos sin stock también aparece p_slow_no_stock
    slow_all = qp.get_slow_moving_products(
        period_days=90,
        min_age_days=90,
        only_with_stock=False,
        max_units_sold=2,
        reference_date=ref_date,
    )
    assert {item.id_producto for item in slow_all} == {
        p_slow_stuck.id_producto,
        p_slow_no_stock.id_producto,
    }

    # Mucho movimiento (30 días)
    fast = qp.get_fast_moving_products(period_days=30, min_units_sold=1, reference_date=ref_date)
    assert [item.id_producto for item in fast] == [p_hot.id_producto, p_mid.id_producto]
    assert fast[0].unidades_vendidas == 10
    assert fast[0].cantidad_ventas == 2
    assert fast[0].ingresos == Decimal("2000.00")
    assert "agotado/negativo" in fast[0].sugerencia.lower()
    assert fast[1].unidades_vendidas == 4


def test_price_modification_date_tracking_and_filtered_bulk_update_integration(
    session_factory, uow_factory_integration
):
    from app.infrastructure.database.sqlalchemy.models.producto_orm import ProductoORM

    old_dt = datetime(2026, 6, 1, 10, 0, 0)
    recent_dt = datetime(2026, 11, 25, 10, 0, 0)
    cutoff_dt = datetime(2026, 10, 1, 0, 0, 0)
    update_ts = datetime(2026, 12, 23, 9, 45, 0)

    # Producto nuevo -> fecha_modificacion_precio == fecha_creacion
    p_recent = create_product(
        uow_factory_integration,
        nombre="Reciente",
        codigo="REC",
        precio="100,00",
        stock="10",
        fecha_creacion=recent_dt,
    )
    assert p_recent.fecha_creacion == recent_dt
    assert p_recent.fecha_modificacion_precio == recent_dt

    p_old = create_product(
        uow_factory_integration,
        nombre="Precio Viejo",
        codigo="OLD",
        precio="200,00",
        stock="5",
        fecha_creacion=old_dt,
    )

    # Producto legacy sin fecha de modificación de precio (NULL)
    with session_factory() as session:
        legacy = ProductoORM(
            nombre="Legacy Sin Fecha Precio",
            codigo="LEG",
            precio=Decimal("300.00"),
            stock=2,
            activo=True,
            fecha_creacion=None,
            fecha_modificacion_precio=None,
        )
        session.add(legacy)
        session.commit()
        legacy_id = legacy.id

    qp = QueryProducts(uow_factory_integration)

    # Editar solo el nombre/stock sin cambiar el precio NO debe alterar fecha_modificacion_precio
    epi = EditProductInfo(uow_factory_integration)
    epi.execute(p_old.id_producto, "Precio Viejo Editado", "OLD", "200,00", "8", "Det", "")
    assert qp.get_by_id(p_old.id_producto).fecha_modificacion_precio == old_dt

    # Filtro por fecha anterior al 01/10/2026 (incluyendo NULL -> legacy + old; excluye recent)
    filtro_con_null = ProductFilter(
        price_updated_before=cutoff_dt, include_null_price_date=True
    )
    assert {p.id_producto for p in qp.list_products(filtro_con_null)} == {
        p_old.id_producto,
        legacy_id,
    }

    # Sin incluir NULL -> solo p_old
    filtro_sin_null = ProductFilter(
        price_updated_before=cutoff_dt, include_null_price_date=False
    )
    assert [p.id_producto for p in qp.list_products(filtro_sin_null)] == [p_old.id_producto]

    # Solo NULL -> solo legacy
    filtro_only_null = ProductFilter(only_null_price_date=True)
    assert [p.id_producto for p in qp.list_products(filtro_only_null)] == [legacy_id]

    # Aumento en bulk SOLO a los filtrados (old + legacy +10%); p_recent debe quedar intacto en $100
    up = UpdatePrice(uow_factory_integration)
    affected = up.update_by_filter(filtro_con_null, percent="10", updated_at=update_ts)
    assert affected == 2

    assert qp.get_by_id(p_old.id_producto).precio.value == Decimal("220.00")
    assert qp.get_by_id(p_old.id_producto).fecha_modificacion_precio == update_ts
    assert qp.get_by_id(legacy_id).precio.value == Decimal("330.00")
    assert qp.get_by_id(legacy_id).fecha_modificacion_precio == update_ts
    assert qp.get_by_id(p_recent.id_producto).precio.value == Decimal("100.00")
    assert qp.get_by_id(p_recent.id_producto).fecha_modificacion_precio == recent_dt

    # Volver a aplicar el mismo filtro ahora devuelve vacío porque ya quedaron actualizados hoy
    assert qp.list_products(filtro_con_null) == []



