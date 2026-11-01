from __future__ import annotations

import argparse
from datetime import datetime, timedelta
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.application.use_cases.add_product import AddProduct  # noqa: E402
from app.application.use_cases.query_products import QueryProducts  # noqa: E402
from app.application.use_cases.register_sale import RegisterSale, SaleItemInput  # noqa: E402
from app.infrastructure.database.sqlalchemy.migrations_runner import run_alembic_upgrade  # noqa: E402
from app.infrastructure.database.sqlalchemy.unit_of_work.uow_factory import build_uow_factory  # noqa: E402

SAMPLE_PRODUCTS = [
    ("Ibuprofeno 400mg", "IBU400", "$1.450,00", "Caja x 10 comprimidos", "7791000000011", "25"),
    ("Paracetamol 500mg", "PAR500", "$1.120,50", "Caja x 16 comprimidos", "7791000000028", "40"),
    ("Amoxicilina 500mg", "AMO500", "$3.890,00", "Caja x 14 cápsulas", "7791000000035", "12"),
    ("Alcohol Etílico 70%", "ALC70", "$2.150,00", "Botella 500 ml", "7791000000042", "0"),
    ("Gasas Estériles 10x10", "GAS10", "$890,00", "Sobre x 10 unidades", "7791000000059", "18"),
    ("Vitamina C Efervescente", "VITC10", "$4.200,00", "Tubo x 10 comprimidos", "7791000000066", "8"),
    ("Jarabe Expectorante", "JAR120", "$3.540,00", "Frasco 120 ml", "7791000000073", "3"),
    ("Curitas Adhesivas", "CUR20", "$1.050,00", "Caja x 20 unidades", "7791000000080", "0"),
]


def seed_database(db_url: str, *, include_sample_sales: bool = True) -> dict[str, int]:
    """Aplica migraciones Alembic e inserta productos y ventas demo de forma idempotente."""
    ok, msg = run_alembic_upgrade(db_url)
    if not ok:
        raise RuntimeError(msg)

    uow_factory, engine = build_uow_factory(db_url)
    created_products = 0
    created_sales = 0
    try:
        qp = QueryProducts(uow_factory)
        existing_codes = {p.codigo for p in qp.get_all(include_inactive=True)}

        add_uc = AddProduct(uow_factory)
        inserted_ids: list[int] = []
        for nombre, codigo, precio, detalle, barcode, stock in SAMPLE_PRODUCTS:
            if codigo in existing_codes:
                continue
            prod = add_uc.execute(nombre, codigo, precio, detalle, barcode, stock)
            if prod.id_producto is not None:
                inserted_ids.append(prod.id_producto)
            created_products += 1

        if include_sample_sales and len(inserted_ids) >= 3:
            rs = RegisterSale(uow_factory)
            now = datetime.now().replace(microsecond=0)
            rs.execute_cart(
                [
                    SaleItemInput(inserted_ids[0], 2),
                    SaleItemInput(inserted_ids[1], 1),
                ],
                date=now - timedelta(hours=2),
            )
            rs.execute(inserted_ids[2], 1, date=now - timedelta(minutes=30))
            created_sales = 2
    finally:
        engine.dispose()

    return {"products_created": created_products, "sales_created": created_sales}


def main() -> None:
    parser = argparse.ArgumentParser(description="Inicializa la BDD con datos de demostración.")
    parser.add_argument(
        "--db-url",
        default=os.getenv("DATABASE_URL", "sqlite:///demo_farmacia.db"),
        help="URL SQLAlchemy destino (default: $DATABASE_URL o sqlite:///demo_farmacia.db)",
    )
    parser.add_argument(
        "--no-sales",
        action="store_true",
        help="Solo cargar productos, sin ventas de ejemplo.",
    )
    args = parser.parse_args()

    result = seed_database(args.db_url, include_sample_sales=not args.no_sales)
    print(
        f"Seed completado en {args.db_url}: "
        f"{result['products_created']} productos y {result['sales_created']} ventas creadas."
    )


if __name__ == "__main__":
    main()
