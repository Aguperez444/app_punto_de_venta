"""add composite index on Detalle_venta(id_producto, id_venta) for stale product queries

Revision ID: c9a4d7e82b10
Revises: b7c9e2d41a01
Create Date: 2026-12-23 09:00:00.000000

"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "c9a4d7e82b10"
down_revision: str | Sequence[str] | None = "b7c9e2d41a01"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _index_exists(inspector: sa.Inspector, table_name: str, idx_name: str) -> bool:
    if table_name not in inspector.get_table_names():
        return False
    return any(idx["name"] == idx_name for idx in inspector.get_indexes(table_name))


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not _index_exists(inspector, "Detalle_venta", "ix_detalle_venta_prod_venta"):
        op.create_index(
            "ix_detalle_venta_prod_venta",
            "Detalle_venta",
            ["id_producto", "id_venta"],
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if _index_exists(inspector, "Detalle_venta", "ix_detalle_venta_prod_venta"):
        op.drop_index("ix_detalle_venta_prod_venta", table_name="Detalle_venta")
