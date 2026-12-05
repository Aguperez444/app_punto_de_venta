"""add nullable fecha_modificacion_precio column and index to Productos

Revision ID: e7b2c9f14d33
Revises: d4f1a8b63c22
Create Date: 2026-12-23 09:45:00.000000

"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "e7b2c9f14d33"
down_revision: str | Sequence[str] | None = "d4f1a8b63c22"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _column_exists(inspector: sa.Inspector, table_name: str, col_name: str) -> bool:
    if table_name not in inspector.get_table_names():
        return False
    return any(col["name"] == col_name for col in inspector.get_columns(table_name))


def _index_exists(inspector: sa.Inspector, table_name: str, idx_name: str) -> bool:
    if table_name not in inspector.get_table_names():
        return False
    return any(idx["name"] == idx_name for idx in inspector.get_indexes(table_name))


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not _column_exists(inspector, "Productos", "fecha_modificacion_precio"):
        op.add_column(
            "Productos",
            sa.Column("fecha_modificacion_precio", sa.DateTime(), nullable=True),
        )
    if not _index_exists(inspector, "Productos", "ix_productos_fecha_mod_precio"):
        op.create_index(
            "ix_productos_fecha_mod_precio",
            "Productos",
            ["fecha_modificacion_precio"],
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if _index_exists(inspector, "Productos", "ix_productos_fecha_mod_precio"):
        op.drop_index("ix_productos_fecha_mod_precio", table_name="Productos")
    if _column_exists(inspector, "Productos", "fecha_modificacion_precio"):
        with op.batch_alter_table("Productos") as batch_op:
            batch_op.drop_column("fecha_modificacion_precio")
