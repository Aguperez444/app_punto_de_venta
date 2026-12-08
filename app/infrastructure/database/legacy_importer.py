from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import logging
from pathlib import Path
import sqlite3
from typing import Any

from sqlalchemy import delete, func, insert, select, text

from app.domain.custom_errors import PriceInvalidError
from app.domain.models.precio import Precio
from app.infrastructure.database.sqlalchemy.engine_factory import create_db_engine
from app.infrastructure.database.sqlalchemy.migrations_runner import run_alembic_upgrade
from app.infrastructure.database.sqlalchemy.models.detalle_venta_orm import DetalleVentaORM
from app.infrastructure.database.sqlalchemy.models.producto_orm import ProductoORM
from app.infrastructure.database.sqlalchemy.models.venta_orm import VentaORM

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class LegacyInspectResult:
    source_path: str
    schema_type: str  # "legacy_v1" | "modern_v2"
    productos_count: int
    ventas_count: int
    detalles_count: int
    negative_stock_count: int
    orphan_sales_count: int
    warnings: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class LegacyImportResult:
    schema_type: str
    productos_imported: int
    ventas_imported: int
    detalles_imported: int
    skipped_orphan_sales: int
    dry_run: bool = False
    warnings: list[str] = field(default_factory=list)


def _open_sqlite_readonly(path: Path) -> sqlite3.Connection:
    if not path.is_file():
        raise FileNotFoundError(f"No se encontró el archivo SQLite: {path}")
    uri = f"file:{path.resolve().as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _detect_schema(conn: sqlite3.Connection) -> tuple[str, set[str], set[str]]:
    cur = conn.cursor()
    tables = {
        row[0]
        for row in cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
    }
    if "Productos" not in tables:
        raise ValueError("El archivo SQLite no contiene la tabla 'Productos'.")

    prod_cols = {row[1] for row in cur.execute('PRAGMA table_info("Productos")')}
    venta_cols = (
        {row[1] for row in cur.execute('PRAGMA table_info("Ventas")')}
        if "Ventas" in tables
        else set()
    )

    if "Detalle_venta" in tables and "nombre" in prod_cols:
        return "modern_v2", prod_cols, venta_cols
    if "producto" in prod_cols:
        return "legacy_v1", prod_cols, venta_cols
    if "nombre" in prod_cols:
        return "modern_v2", prod_cols, venta_cols
    raise ValueError(
        f"Esquema de tabla 'Productos' no reconocido (columnas encontradas: {sorted(prod_cols)})."
    )


def _parse_legacy_price(raw_value: Any) -> Decimal:
    if raw_value is None:
        return Decimal("0.00")
    if isinstance(raw_value, Decimal):
        return max(Decimal("0.00"), raw_value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    if isinstance(raw_value, (int, float)):
        dec = Decimal(str(raw_value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return max(Decimal("0.00"), dec)

    text_val = str(raw_value).strip()
    if not text_val:
        return Decimal("0.00")
    try:
        return Precio.from_string(text_val).value
    except (PriceInvalidError, ValueError, InvalidOperation):
        cleaned = text_val.replace("$", "").replace(" ", "").replace(",", ".")
        try:
            dec = Decimal(cleaned).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            return max(Decimal("0.00"), dec)
        except InvalidOperation:
            return Decimal("0.00")


def _parse_legacy_datetime(fecha_raw: Any, hora_raw: Any = None) -> datetime:
    if isinstance(fecha_raw, datetime):
        return fecha_raw
    fecha_str = str(fecha_raw or "").strip()
    hora_str = str(hora_raw or "").strip()

    if fecha_str:
        # Formato ISO completo (modern_v2)
        try:
            return datetime.fromisoformat(fecha_str)
        except ValueError:
            pass

        combined = f"{fecha_str} {hora_str}".strip() if hora_str else fecha_str
        formats = (
            "%d/%m/%Y %H:%M:%S",
            "%d/%m/%Y %H:%M",
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d %H:%M",
            "%d-%m-%Y %H:%M:%S",
            "%d/%m/%Y",
            "%Y-%m-%d",
            "%d-%m-%Y",
        )
        for fmt in formats:
            try:
                return datetime.strptime(combined, fmt)
            except ValueError:
                continue

    return datetime(2000, 1, 1, 0, 0, 0)


def _parse_optional_datetime(raw_value: Any) -> datetime | None:
    if raw_value is None:
        return None
    if isinstance(raw_value, datetime):
        return raw_value
    text_val = str(raw_value).strip()
    if not text_val:
        return None
    try:
        return datetime.fromisoformat(text_val)
    except ValueError:
        return None


def _safe_str(value: Any, max_len: int) -> str:
    text_val = "" if value is None else str(value).strip()
    return text_val[:max_len]


def _safe_optional_str(value: Any, max_len: int) -> str | None:
    if value is None:
        return None
    text_val = str(value).strip()
    return text_val[:max_len] if text_val else None


def _safe_int(value: Any, default: int = 0) -> int:
    if value is None:
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        try:
            return int(float(str(value).strip()))
        except (TypeError, ValueError):
            return default


def inspect_sqlite_source(sqlite_path: str | Path) -> LegacyInspectResult:
    """Inspecciona una base SQLite origen en modo solo lectura sin modificar nada."""
    path = Path(sqlite_path)
    conn = _open_sqlite_readonly(path)
    try:
        schema_type, _prod_cols, venta_cols = _detect_schema(conn)
        cur = conn.cursor()
        warnings: list[str] = []

        productos_count = int(cur.execute('SELECT COUNT(*) FROM "Productos"').fetchone()[0])
        negative_stock_count = int(
            cur.execute('SELECT COUNT(*) FROM "Productos" WHERE stock < 0').fetchone()[0]
        )

        tables = {
            row[0]
            for row in cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
        ventas_count = (
            int(cur.execute('SELECT COUNT(*) FROM "Ventas"').fetchone()[0])
            if "Ventas" in tables
            else 0
        )

        orphan_sales_count = 0
        if schema_type == "legacy_v1":
            detalles_count = ventas_count
            if "Ventas" in tables and "product_id" in venta_cols:
                orphan_sales_count = int(
                    cur.execute(
                        'SELECT COUNT(*) FROM "Ventas" v '
                        'LEFT JOIN "Productos" p ON p.id = v.product_id '
                        "WHERE p.id IS NULL"
                    ).fetchone()[0]
                )
        else:
            detalles_count = (
                int(cur.execute('SELECT COUNT(*) FROM "Detalle_venta"').fetchone()[0])
                if "Detalle_venta" in tables
                else 0
            )
            if "Detalle_venta" in tables:
                orphan_sales_count = int(
                    cur.execute(
                        'SELECT COUNT(*) FROM "Detalle_venta" d '
                        'LEFT JOIN "Productos" p ON p.id = d.id_producto '
                        "WHERE p.id IS NULL"
                    ).fetchone()[0]
                )

        if orphan_sales_count > 0:
            warnings.append(
                f"Se detectaron {orphan_sales_count} registro(s) de venta con producto inexistente (se omitirán)."
            )
        if negative_stock_count > 0:
            warnings.append(
                f"{negative_stock_count} producto(s) tienen stock negativo (se conservará tal cual por regla de negocio)."
            )

        return LegacyInspectResult(
            source_path=str(path.resolve()),
            schema_type=schema_type,
            productos_count=productos_count,
            ventas_count=ventas_count,
            detalles_count=detalles_count,
            negative_stock_count=negative_stock_count,
            orphan_sales_count=orphan_sales_count,
            warnings=warnings,
        )
    finally:
        conn.close()


def _is_same_sqlite_file(sqlite_path: Path, target_db_url: str) -> bool:
    if not target_db_url.startswith("sqlite:///"):
        return False
    target_path = Path(target_db_url.removeprefix("sqlite:///"))
    try:
        return target_path.exists() and sqlite_path.resolve() == target_path.resolve()
    except OSError:
        return False


def get_target_db_counts(target_db_url: str) -> tuple[int, int]:
    """Devuelve (cantidad_productos, cantidad_ventas) en la BDD destino tras asegurar esquema."""
    ok, msg = run_alembic_upgrade(target_db_url)
    if not ok:
        raise RuntimeError(f"No se pudo preparar el esquema de la BDD destino: {msg}")
    engine = create_db_engine(db_url=target_db_url)
    try:
        with engine.connect() as conn:
            prods = int(conn.scalar(select(func.count(ProductoORM.id))) or 0)
            ventas = int(conn.scalar(select(func.count(VentaORM.id))) or 0)
            return prods, ventas
    finally:
        engine.dispose()


def _reset_postgres_sequences(conn) -> None:
    for table_name in ("Productos", "Ventas", "Detalle_venta"):
        conn.execute(
            text(
                f"SELECT setval("
                f"pg_get_serial_sequence('\"{table_name}\"', 'id'), "
                f"COALESCE((SELECT MAX(id) FROM \"{table_name}\"), 1), "
                f"(SELECT COUNT(*) > 0 FROM \"{table_name}\"))"
            )
        )


def import_sqlite_to_target(
    sqlite_path: str | Path,
    target_db_url: str,
    *,
    replace_existing: bool = False,
    dry_run: bool = False,
) -> LegacyImportResult:
    """
    Importa productos y ventas desde un archivo SQLite legacy (o moderno) hacia `target_db_url`
    (PostgreSQL o SQLite) dentro de una única transacción atómica.
    Preserva IDs, soporta stock negativo y resetea las secuencias SERIAL de PostgreSQL.
    """
    source = Path(sqlite_path)
    if not target_db_url or not target_db_url.strip():
        raise ValueError("La URL de la base de datos destino no puede estar vacía.")
    if _is_same_sqlite_file(source, target_db_url):
        raise ValueError("El archivo origen y la base de datos destino son el mismo archivo.")

    # 1) Asegurar que la BDD destino tenga las tablas y columnas al día
    ok, msg = run_alembic_upgrade(target_db_url)
    if not ok:
        raise RuntimeError(f"Error al aplicar migraciones en destino: {msg}")

    # 2) Leer todos los datos desde el SQLite origen en modo solo lectura
    src_conn = _open_sqlite_readonly(source)
    src_conn.row_factory = sqlite3.Row
    warnings: list[str] = []
    skipped_orphans = 0

    try:
        schema_type, prod_cols, venta_cols = _detect_schema(src_conn)
        src_cur = src_conn.cursor()

        productos_payload: list[dict[str, Any]] = []
        valid_product_ids: set[int] = set()

        name_col = "producto" if "producto" in prod_cols else "nombre"
        for row in src_cur.execute('SELECT * FROM "Productos" ORDER BY id ASC'):
            pid = _safe_int(row["id"])
            if pid <= 0:
                continue
            valid_product_ids.add(pid)
            activo_val = bool(row["activo"]) if "activo" in prod_cols and row["activo"] is not None else True
            created_val = (
                _parse_optional_datetime(row["fecha_creacion"])
                if "fecha_creacion" in prod_cols
                else None
            )
            price_mod_val = (
                _parse_optional_datetime(row["fecha_modificacion_precio"])
                if "fecha_modificacion_precio" in prod_cols
                else None
            )
            productos_payload.append(
                {
                    "id": pid,
                    "nombre": _safe_str(row[name_col], 150),
                    "codigo": _safe_str(row["codigo"], 50),
                    "precio": _parse_legacy_price(row["precio"]),
                    "detalle": _safe_optional_str(row["detalle"], 255),
                    "codigo_de_barras": _safe_optional_str(row["codigo_de_barras"], 100),
                    "stock": _safe_int(row["stock"], 0),
                    "activo": activo_val,
                    "fecha_creacion": created_val,
                    "fecha_modificacion_precio": price_mod_val,
                }
            )

        ventas_payload: list[dict[str, Any]] = []
        detalles_payload: list[dict[str, Any]] = []
        tables = {
            r[0] for r in src_cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }

        if schema_type == "legacy_v1" and "Ventas" in tables:
            for row in src_cur.execute('SELECT * FROM "Ventas" ORDER BY id ASC'):
                vid = _safe_int(row["id"])
                prod_id = _safe_int(row["product_id"]) if "product_id" in venta_cols else 0
                cantidad = _safe_int(row["cantidad"], 1) if "cantidad" in venta_cols else 1
                if prod_id not in valid_product_ids:
                    skipped_orphans += 1
                    continue
                if cantidad <= 0:
                    warnings.append(f"Venta #{vid} omitida por cantidad inválida ({cantidad}).")
                    skipped_orphans += 1
                    continue

                total_dec = _parse_legacy_price(row["total_price"])
                unit_dec = (total_dec / Decimal(cantidad)).quantize(
                    Decimal("0.01"), rounding=ROUND_HALF_UP
                )
                fecha_dt = _parse_legacy_datetime(
                    row["fecha"], row["hora"] if "hora" in venta_cols else None
                )

                ventas_payload.append(
                    {
                        "id": vid,
                        "fecha": fecha_dt,
                        "total_price": total_dec,
                    }
                )
                detalles_payload.append(
                    {
                        "id_venta": vid,
                        "id_producto": prod_id,
                        "cantidad": cantidad,
                        "precio_unitario_actual": unit_dec,
                    }
                )
        elif schema_type == "modern_v2" and "Ventas" in tables:
            valid_venta_ids: set[int] = set()
            for row in src_cur.execute('SELECT * FROM "Ventas" ORDER BY id ASC'):
                vid = _safe_int(row["id"])
                if vid <= 0:
                    continue
                valid_venta_ids.add(vid)
                ventas_payload.append(
                    {
                        "id": vid,
                        "fecha": _parse_legacy_datetime(row["fecha"]),
                        "total_price": _parse_legacy_price(row["total_price"]),
                    }
                )
            if "Detalle_venta" in tables:
                for row in src_cur.execute('SELECT * FROM "Detalle_venta" ORDER BY id ASC'):
                    vid = _safe_int(row["id_venta"])
                    pid = _safe_int(row["id_producto"])
                    cantidad = _safe_int(row["cantidad"], 0)
                    if vid not in valid_venta_ids or pid not in valid_product_ids or cantidad <= 0:
                        skipped_orphans += 1
                        continue
                    detalles_payload.append(
                        {
                            "id": _safe_int(row["id"]),
                            "id_venta": vid,
                            "id_producto": pid,
                            "cantidad": cantidad,
                            "precio_unitario_actual": _parse_legacy_price(
                                row["precio_unitario_actual"]
                            ),
                        }
                    )
    finally:
        src_conn.close()

    # 3) Escribir en destino dentro de una única transacción atómica
    engine = create_db_engine(db_url=target_db_url)
    try:
        with engine.connect() as conn:
            trans = conn.begin()
            try:
                existing_prods = int(conn.scalar(select(func.count(ProductoORM.id))) or 0)
                existing_ventas = int(conn.scalar(select(func.count(VentaORM.id))) or 0)

                if (existing_prods > 0 or existing_ventas > 0) and not replace_existing:
                    raise ValueError(
                        f"La base de datos destino ya contiene {existing_prods} producto(s) y "
                        f"{existing_ventas} venta(s). Active el modo de reemplazo si desea sobrescribirla."
                    )

                if replace_existing and (existing_prods > 0 or existing_ventas > 0):
                    conn.execute(delete(DetalleVentaORM))
                    conn.execute(delete(VentaORM))
                    conn.execute(delete(ProductoORM))

                batch_size = 500
                for i in range(0, len(productos_payload), batch_size):
                    conn.execute(insert(ProductoORM), productos_payload[i : i + batch_size])

                for i in range(0, len(ventas_payload), batch_size):
                    conn.execute(insert(VentaORM), ventas_payload[i : i + batch_size])

                for i in range(0, len(detalles_payload), batch_size):
                    conn.execute(insert(DetalleVentaORM), detalles_payload[i : i + batch_size])

                if conn.dialect.name == "postgresql":
                    _reset_postgres_sequences(conn)

                if dry_run:
                    trans.rollback()
                else:
                    trans.commit()
            except Exception:
                trans.rollback()
                raise
    finally:
        engine.dispose()

    logger.info(
        "Importación SQLite (%s) %s: %d productos, %d ventas, %d detalles (omitidos=%d)",
        schema_type,
        "simulada (dry-run)" if dry_run else "completada",
        len(productos_payload),
        len(ventas_payload),
        len(detalles_payload),
        skipped_orphans,
    )
    return LegacyImportResult(
        schema_type=schema_type,
        productos_imported=len(productos_payload),
        ventas_imported=len(ventas_payload),
        detalles_imported=len(detalles_payload),
        skipped_orphan_sales=skipped_orphans,
        dry_run=dry_run,
        warnings=warnings,
    )
