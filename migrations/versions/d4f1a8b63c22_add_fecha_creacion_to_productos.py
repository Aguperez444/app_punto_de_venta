"""add nullable fecha_creacion column and index to Productos

Revision ID: d4f1a8b63c22
Revises: c9a4d7e82b10
Create Date: 2026-12-23 09:30:00.000000

"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "d4f1a8b63c22"
down_revision: str | Sequence[str] | None = "c9a4d7e82b10"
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
    if not _column_exists(inspector, "Productos", "fecha_creacion"):
        op.add_column("Productos", sa.Column("fecha_creacion", sa.DateTime(), nullable=True))
    if not _index_exists(inspector, "Productos", "ix_productos_fecha_creacion"):
        op.create_index("ix_productos_fecha_creacion", "Productos", ["fecha_creacion"])


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if _index_exists(inspector, "Productos", "ix_productos_fecha_creacion"):
        op.drop_index("ix_productos_fecha_creacion", table_name="Productos")
    if _column_exists(inspector, "Productos", "fecha_creacion"):
        with op.batch_alter_table("Productos") as batch_op:
            batch_op.drop_column("fecha_creacion")
