from __future__ import annotations

from datetime import datetime
from decimal import Decimal
import sqlite3
import pytest

from app.application.use_cases.add_product import AddProduct
from app.application.use_cases.query_products import QueryProducts
from app.application.use_cases.query_sales import QuerySales
from app.application.use_cases.register_sale import RegisterSale
from app.infrastructure.database.legacy_importer import (
    get_target_db_counts,
    import_sqlite_to_target,
    inspect_sqlite_source,
)
from app.infrastructure.database.sqlalchemy.unit_of_work.uow_factory import build_uow_factory

pytestmark = pytest.mark.integration


def _create_legacy_v1_sqlite(db_path) -> None:
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            """
            CREATE TABLE Productos (
                id INTEGER PRIMARY KEY,
                producto TEXT,
                codigo TEXT,
                precio TEXT,
                detalle TEXT,
                codigo_de_barras TEXT,
                stock INTEGER
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE Ventas (
                id INTEGER PRIMARY KEY,
                product_id INTEGER,
                cantidad INTEGER,
                fecha TEXT,
                hora TEXT,
                total_price REAL
            )
            """
        )
        conn.executemany(
            "INSERT INTO Productos VALUES (?, ?, ?, ?, ?, ?, ?)",
            [
                (1, "MOCHILA ", "1333", "$50925.0", "WILSON ROJA", "6165010590058", 1),
                (2, "IBUPROFENO", "IBU400", "$1464.39", "CAJA X10", "7791519702099", -3),
            ],
        )
        conn.executemany(
            "INSERT INTO Ventas VALUES (?, ?, ?, ?, ?, ?)",
            [
                (1, 1, 2, "27/1/2024", "13:50:39", 101850.0),
                (2, 2, 3, "31/12/2026", "18:43:41", 4393.17),
                # Venta huérfana (product_id=999 no existe) -> debe omitirse con aviso
                (3, 999, 1, "31/12/2026", "19:00:00", 500.0),
            ],
        )
        conn.commit()
    finally:
        conn.close()


def test_inspect_and_import_legacy_v1_sqlite(tmp_path):
    legacy_db = tmp_path / "legacy_prod.db"
    target_db = tmp_path / "target_new.db"
    target_url = f"sqlite:///{target_db}"
    _create_legacy_v1_sqlite(legacy_db)

    # 1) Inspección solo lectura
    info = inspect_sqlite_source(legacy_db)
    assert info.schema_type == "legacy_v1"
    assert info.productos_count == 2
    assert info.ventas_count == 3
    assert info.negative_stock_count == 1
    assert info.orphan_sales_count == 1

    # 2) Dry-run no persiste filas
    dry = import_sqlite_to_target(legacy_db, target_url, dry_run=True)
    assert dry.dry_run is True
    assert dry.productos_imported == 2
    assert dry.ventas_imported == 2
    assert dry.skipped_orphan_sales == 1
    assert get_target_db_counts(target_url) == (0, 0)

    # 3) Importación real
    res = import_sqlite_to_target(legacy_db, target_url)
    assert res.productos_imported == 2
    assert res.ventas_imported == 2
    assert res.detalles_imported == 2
    assert res.skipped_orphan_sales == 1
    assert get_target_db_counts(target_url) == (2, 2)

    # 4) Sin replace_existing debe rechazar sobrescribir una BDD no vacía
    with pytest.raises(ValueError, match="ya contiene"):
        import_sqlite_to_target(legacy_db, target_url, replace_existing=False)

    # 5) Con replace_existing=True vuelve a importar limpiamente
    res2 = import_sqlite_to_target(legacy_db, target_url, replace_existing=True)
    assert res2.productos_imported == 2
    assert get_target_db_counts(target_url) == (2, 2)

    # 6) Verificar lectura y nuevas escrituras usando casos de uso reales
    factory, engine = build_uow_factory(target_url)
    try:
        qp = QueryProducts(factory)
        p1 = qp.get_by_id(1)
        p2 = qp.get_by_id(2)
        assert p1 is not None and p1.nombre == "MOCHILA" and p1.precio.value == Decimal("50925.00")
        assert p1.activo is True and p1.fecha_creacion is None and p1.fecha_modificacion_precio is None
        assert p2 is not None and p2.stock.value == -3 and p2.precio.value == Decimal("1464.39")

        qs = QuerySales(factory)
        v1 = qs.get_by_id(1)
        assert v1 is not None
        assert v1.fecha == datetime(2024, 1, 27, 13, 50, 39)
        assert v1.total_price.value == Decimal("101850.00")
        assert len(v1.detalles) == 1
        assert v1.detalles[0].cantidad == 2
        assert v1.detalles[0].precio_unitario_actual.value == Decimal("50925.00")

        # Crear un producto nuevo y registrar una venta nueva tras importar
        new_p = AddProduct(factory).execute("Nuevo Post Import", "NPI", "100,00", "", "", "5")
        assert new_p.id_producto == 3
        new_sale_id = RegisterSale(factory).execute(new_p.id_producto, 1)
        assert new_sale_id == 3
    finally:
        engine.dispose()


def test_import_modern_v2_sqlite_and_cli(tmp_path):
    from scripts.import_legacy_sqlite import main as cli_main

    src_db = tmp_path / "modern_src.db"
    dst_db = tmp_path / "modern_dst.db"
    src_url = f"sqlite:///{src_db}"
    dst_url = f"sqlite:///{dst_db}"

    # Crear BDD moderna con casos de uso reales
    get_target_db_counts(src_url)
    src_factory, src_engine = build_uow_factory(src_url)
    try:
        p = AddProduct(src_factory).execute(
            "Vitamina D", "VITD", "250,50", "Frasco", "7790001", "10"
        )
        RegisterSale(src_factory).execute(p.id_producto, 2)
    finally:
        src_engine.dispose()

    info = inspect_sqlite_source(src_db)
    assert info.schema_type == "modern_v2"
    assert info.productos_count == 1
    assert info.ventas_count == 1

    # Probar CLI con --dry-run y luego real
    assert cli_main([str(src_db), "--target", dst_url, "--dry-run"]) == 0
    assert get_target_db_counts(dst_url) == (0, 0)

    assert cli_main([str(src_db), "--target", dst_url]) == 0
    assert get_target_db_counts(dst_url) == (1, 1)
