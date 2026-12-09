#!/usr/bin/env python3
"""
CLI para importar datos desde una base SQLite legacy (por ej. productos_2027.db)
hacia la base de datos destino (PostgreSQL o SQLite) de APP_FARMACIA.

Ejemplos de uso:
  python scripts/import_legacy_sqlite.py productos_2027.db --dry-run
  python scripts/import_legacy_sqlite.py productos_2027.db --target "postgresql+psycopg://farmacia:clave@127.0.0.1:5432/farmacia"
  python scripts/import_legacy_sqlite.py productos_2027.db --target "postgresql+psycopg://..." --replace
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.infrastructure.config.config_files_persistance import (  # noqa: E402
    ConfigFilesPersistence,
    load_dotenv_if_present,
)
from app.infrastructure.database.legacy_importer import (  # noqa: E402
    get_target_db_counts,
    import_sqlite_to_target,
    inspect_sqlite_source,
)


def main(argv: list[str] | None = None) -> int:
    load_dotenv_if_present()

    parser = argparse.ArgumentParser(
        description="Importa productos y ventas desde un archivo SQLite legacy hacia PostgreSQL/SQLite."
    )
    parser.add_argument(
        "sqlite_file",
        help="Ruta al archivo SQLite origen (ej. productos_2027.db).",
    )
    parser.add_argument(
        "--target",
        default="",
        help="URL SQLAlchemy destino (si se omite usa DATABASE_URL o config.json).",
    )
    parser.add_argument(
        "--replace",
        action="store_true",
        help="Borra los datos existentes en la BDD destino antes de importar.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Simula la importación completa y hace rollback sin escribir cambios definitivos.",
    )
    args = parser.parse_args(argv)

    source_path = Path(args.sqlite_file)
    try:
        info = inspect_sqlite_source(source_path)
    except Exception as exc:
        print(f"ERROR al inspeccionar '{source_path}': {exc}", file=sys.stderr)
        return 1

    print(f"Origen detectado : {info.source_path}")
    print(f"Formato esquema  : {info.schema_type}")
    print(f"Productos        : {info.productos_count} (con stock negativo: {info.negative_stock_count})")
    print(f"Ventas           : {info.ventas_count} (detalles: {info.detalles_count})")
    for w in info.warnings:
        print(f"  [AVISO] {w}")

    target_url = args.target.strip() or ConfigFilesPersistence().get_ruta_bdd()
    if not target_url:
        print(
            "ERROR: No se especificó --target ni existe DATABASE_URL / config.json configurado.",
            file=sys.stderr,
        )
        return 1

    try:
        existing_p, existing_v = get_target_db_counts(target_url)
        print(f"Destino actual   : {existing_p} producto(s), {existing_v} venta(s)")
        result = import_sqlite_to_target(
            source_path,
            target_url,
            replace_existing=args.replace,
            dry_run=args.dry_run,
        )
    except Exception as exc:
        print(f"ERROR durante la importación: {exc}", file=sys.stderr)
        return 1

    mode_str = "SIMULACIÓN (dry-run, sin cambios aplicados)" if result.dry_run else "IMPORTACIÓN COMPLETADA"
    print(f"\n=== {mode_str} ===")
    print(f"Productos importados : {result.productos_imported}")
    print(f"Ventas importadas    : {result.ventas_imported}")
    print(f"Detalles importados  : {result.detalles_imported}")
    if result.skipped_orphan_sales:
        print(f"Ventas omitidas      : {result.skipped_orphan_sales}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
