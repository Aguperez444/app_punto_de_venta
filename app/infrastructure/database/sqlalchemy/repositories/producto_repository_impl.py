from __future__ import annotations

from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import Select, case, distinct, func, or_, select, update
from sqlalchemy.orm import Session

from app.application.ports.producto_repository import IProductoRepository, ProductFilter
from app.domain.models.precio import Precio
from app.domain.models.producto import Producto
from app.domain.models.stock import Stock
from app.infrastructure.database.sqlalchemy.mappers.producto_mapper import ProductoMapper
from app.infrastructure.database.sqlalchemy.models.detalle_venta_orm import DetalleVentaORM
from app.infrastructure.database.sqlalchemy.models.producto_orm import ProductoORM
from app.infrastructure.database.sqlalchemy.models.venta_orm import VentaORM


class ProductoRepositoryImpl(IProductoRepository):
    def __init__(self, session: Session):
        self.session = session

    def save_product(self, product: Producto) -> None:
        product_orm = ProductoMapper.new_to_orm_producto(product)
        self.session.add(product_orm)
        self.session.flush()
        product.id_producto = product_orm.id

    def _apply_filters(self, stmt: Select, filtro: ProductFilter) -> Select:
        if hasattr(ProductoORM, "activo") and not filtro.include_inactive:
            stmt = stmt.where(ProductoORM.activo.is_(True))

        if filtro.only_no_stock:
            stmt = stmt.where(ProductoORM.stock < 1)

        if filtro.only_null_price_date:
            stmt = stmt.where(ProductoORM.fecha_modificacion_precio.is_(None))
        elif filtro.price_updated_before is not None:
            if filtro.include_null_price_date:
                stmt = stmt.where(
                    or_(
                        ProductoORM.fecha_modificacion_precio.is_(None),
                        ProductoORM.fecha_modificacion_precio < filtro.price_updated_before,
                    )
                )
            else:
                stmt = stmt.where(
                    ProductoORM.fecha_modificacion_precio < filtro.price_updated_before
                )

        if filtro.search is not None:
            term = filtro.search.strip()
            if term:
                pattern = f"%{term}%"
                stmt = stmt.where(
                    or_(
                        ProductoORM.nombre.ilike(pattern),
                        ProductoORM.detalle.ilike(pattern),
                        ProductoORM.codigo.ilike(pattern),
                        ProductoORM.codigo_de_barras.ilike(pattern),
                    )
                )
        return stmt

    def list_products(self, filtro: ProductFilter | None = None) -> list[Producto]:
        active_filter = filtro or ProductFilter()
        stmt = self._apply_filters(select(ProductoORM), active_filter)

        if active_filter.alphabetical:
            stmt = stmt.order_by(ProductoORM.nombre.asc(), ProductoORM.id.asc())
        else:
            stmt = stmt.order_by(ProductoORM.id.asc())

        if active_filter.offset > 0:
            stmt = stmt.offset(active_filter.offset)
        if active_filter.limit is not None:
            stmt = stmt.limit(active_filter.limit)

        rows = self.session.scalars(stmt).all()
        return [ProductoMapper.to_domain_producto(prod) for prod in rows]

    def count_products(self, filtro: ProductFilter | None = None) -> int:
        active_filter = filtro or ProductFilter()
        stmt = self._apply_filters(select(func.count(ProductoORM.id)), active_filter)
        return int(self.session.scalar(stmt) or 0)

    def get_by_id(self, product_id: int) -> Producto | None:
        found = self.session.get(ProductoORM, product_id)
        if found is None:
            return None
        return ProductoMapper.to_domain_producto(found)

    def get_by_barcode(self, barcode: str) -> Producto | None:
        cleaned = (barcode or "").strip()
        if not cleaned:
            return None
        stmt = select(ProductoORM).where(ProductoORM.codigo_de_barras == cleaned)
        if hasattr(ProductoORM, "activo"):
            stmt = stmt.where(ProductoORM.activo.is_(True))
        found = self.session.scalars(stmt).first()
        if found is None:
            return None
        return ProductoMapper.to_domain_producto(found)

    def get_products_by_id_list(self, ids_buscadas: list[int]) -> list[Producto]:
        if not ids_buscadas:
            return []
        stmt = select(ProductoORM).where(ProductoORM.id.in_(ids_buscadas))
        rows = self.session.scalars(stmt).all()
        return [ProductoMapper.to_domain_producto(prod) for prod in rows]

    def add_stock(self, id_producto: int, cantidad: int) -> None:
        stmt = (
            update(ProductoORM)
            .where(ProductoORM.id == id_producto)
            .values(stock=ProductoORM.stock + cantidad)
        )
        self.session.execute(stmt)

    def add_stock_to_multiple_products(self, ids_list: list[int], stock_to_add: int) -> None:
        if not ids_list:
            return
        stmt = (
            update(ProductoORM)
            .where(ProductoORM.id.in_(ids_list))
            .values(stock=ProductoORM.stock + stock_to_add)
        )
        self.session.execute(stmt)

    def set_stock(self, id_producto: int, stock: Stock) -> None:
        stmt = (
            update(ProductoORM)
            .where(ProductoORM.id == id_producto)
            .values(stock=stock.value)
        )
        self.session.execute(stmt)

    def set_stock_bulk(self, ids_list: list[int], new_stock: Stock) -> None:
        if not ids_list:
            return
        stmt = (
            update(ProductoORM)
            .where(ProductoORM.id.in_(ids_list))
            .values(stock=new_stock.value)
        )
        self.session.execute(stmt)

    def update_all_prices(
        self,
        percent_multiplier: Decimal = Decimal("1"),
        updated_at: datetime | None = None,
    ) -> None:
        ts = updated_at or datetime.now()
        mult = Decimal(str(percent_multiplier))
        stmt = select(ProductoORM)
        if hasattr(ProductoORM, "activo"):
            stmt = stmt.where(ProductoORM.activo.is_(True))
        productos = self.session.scalars(stmt).all()
        for producto in productos:
            new_price = (Decimal(producto.precio) * mult).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            producto.precio = new_price
            producto.fecha_modificacion_precio = ts

    def update_filtered_prices(
        self,
        filtro: ProductFilter,
        percent_multiplier: Decimal = Decimal("1"),
        updated_at: datetime | None = None,
    ) -> int:
        ts = updated_at or datetime.now()
        mult = Decimal(str(percent_multiplier))
        stmt = self._apply_filters(select(ProductoORM), filtro)
        productos = self.session.scalars(stmt).all()
        for producto in productos:
            new_price = (Decimal(producto.precio) * mult).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            producto.precio = new_price
            producto.fecha_modificacion_precio = ts
        return len(productos)

    def update_selected_product_prices(
        self,
        ids_list: list[int],
        percent_multiplier: Decimal = Decimal("1"),
        updated_at: datetime | None = None,
    ) -> None:
        if not ids_list:
            return
        ts = updated_at or datetime.now()
        mult = Decimal(str(percent_multiplier))
        stmt = select(ProductoORM).where(ProductoORM.id.in_(ids_list))
        productos = self.session.scalars(stmt).all()
        for producto in productos:
            new_price = (Decimal(producto.precio) * mult).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            producto.precio = new_price
            producto.fecha_modificacion_precio = ts

    def update_price_to_new_value(
        self,
        ids_list: list[int],
        new_price: Precio,
        updated_at: datetime | None = None,
    ) -> None:
        if not ids_list:
            return
        ts = updated_at or datetime.now()
        stmt = (
            update(ProductoORM)
            .where(ProductoORM.id.in_(ids_list))
            .values(precio=new_price.value, fecha_modificacion_precio=ts)
        )
        self.session.execute(stmt)

    def update_info_product(self, producto_new: Producto) -> None:
        producto_old = self.session.get(ProductoORM, producto_new.id_producto)
        if producto_old:
            price_changed = Decimal(producto_old.precio) != producto_new.precio.value
            producto_old.nombre = producto_new.nombre
            producto_old.detalle = producto_new.detalle
            producto_old.codigo = producto_new.codigo
            producto_old.codigo_de_barras = producto_new.codigo_de_barras
            producto_old.precio = producto_new.precio.value
            producto_old.stock = producto_new.stock.value
            if hasattr(producto_old, "activo"):
                producto_old.activo = producto_new.activo
            if price_changed and hasattr(producto_old, "fecha_modificacion_precio"):
                producto_old.fecha_modificacion_precio = (
                    producto_new.fecha_modificacion_precio or datetime.now()
                )

    def set_active(self, product_id: int, active: bool) -> bool:
        producto = self.session.get(ProductoORM, product_id)
        if producto is None:
            return False
        if hasattr(producto, "activo"):
            producto.activo = active
        return True

    def set_active_bulk(self, product_ids: list[int], active: bool) -> int:
        if not product_ids:
            return 0
        stmt = (
            update(ProductoORM)
            .where(ProductoORM.id.in_(product_ids))
            .where(ProductoORM.activo.is_(not active))
            .values(activo=active)
        )
        result = self.session.execute(stmt)
        return int(getattr(result, "rowcount", 0) or 0)

    def get_stale_products(
        self,
        cutoff_date: datetime | None = None,
        *,
        only_never_sold: bool = False,
        exclude_never_sold: bool = False,
        min_created_before: datetime | None = None,
        limit: int | None = 200,
    ) -> list[tuple[Producto, datetime | None]]:
        if only_never_sold and exclude_never_sold:
            return []

        last_sale_col = func.max(VentaORM.fecha).label("ultima_venta")
        stmt = (
            select(ProductoORM, last_sale_col)
            .outerjoin(DetalleVentaORM, DetalleVentaORM.id_producto == ProductoORM.id)
            .outerjoin(VentaORM, VentaORM.id == DetalleVentaORM.id_venta)
            .where(ProductoORM.activo.is_(True))
            .group_by(ProductoORM.id)
        )
        if min_created_before is not None:
            stmt = stmt.where(
                or_(
                    ProductoORM.fecha_creacion.is_(None),
                    ProductoORM.fecha_creacion < min_created_before,
                )
            )

        if only_never_sold:
            stmt = stmt.having(last_sale_col.is_(None))
        elif exclude_never_sold:
            stmt = stmt.having(last_sale_col.is_not(None))
            if cutoff_date is not None:
                stmt = stmt.having(last_sale_col < cutoff_date)
        elif cutoff_date is not None:
            stmt = stmt.having(or_(last_sale_col.is_(None), last_sale_col < cutoff_date))

        stmt = stmt.order_by(last_sale_col.asc().nulls_first(), ProductoORM.nombre.asc())
        if limit is not None:
            stmt = stmt.limit(limit)

        rows = self.session.execute(stmt).all()
        return [(ProductoMapper.to_domain_producto(prod_orm), last_sale) for prod_orm, last_sale in rows]

    def get_slow_moving_products(
        self,
        period_start: datetime,
        *,
        min_created_before: datetime | None = None,
        only_with_stock: bool = True,
        exclude_never_sold: bool = False,
        max_units_sold: int = 2,
        limit: int | None = 150,
    ) -> list[tuple[Producto, int, int, Decimal, datetime | None]]:
        units_in_period = func.coalesce(
            func.sum(case((VentaORM.fecha >= period_start, DetalleVentaORM.cantidad), else_=0)),
            0,
        ).label("unidades_periodo")
        sales_in_period = func.count(
            distinct(case((VentaORM.fecha >= period_start, VentaORM.id), else_=None))
        ).label("ventas_periodo")
        revenue_in_period = func.coalesce(
            func.sum(
                case(
                    (
                        VentaORM.fecha >= period_start,
                        DetalleVentaORM.cantidad * DetalleVentaORM.precio_unitario_actual,
                    ),
                    else_=Decimal("0.00"),
                )
            ),
            Decimal("0.00"),
        ).label("ingresos_periodo")
        last_sale_col = func.max(VentaORM.fecha).label("ultima_venta")

        stmt = (
            select(
                ProductoORM,
                units_in_period,
                sales_in_period,
                revenue_in_period,
                last_sale_col,
            )
            .outerjoin(DetalleVentaORM, DetalleVentaORM.id_producto == ProductoORM.id)
            .outerjoin(VentaORM, VentaORM.id == DetalleVentaORM.id_venta)
            .where(ProductoORM.activo.is_(True))
            .group_by(ProductoORM.id)
        )

        if only_with_stock:
            stmt = stmt.where(ProductoORM.stock > 0)
        if min_created_before is not None:
            stmt = stmt.where(
                or_(
                    ProductoORM.fecha_creacion.is_(None),
                    ProductoORM.fecha_creacion < min_created_before,
                )
            )

        stmt = stmt.having(units_in_period <= max_units_sold)
        if exclude_never_sold:
            stmt = stmt.having(last_sale_col.is_not(None))

        stmt = stmt.order_by(
            units_in_period.asc(),
            ProductoORM.stock.desc(),
            last_sale_col.asc().nulls_first(),
            ProductoORM.nombre.asc(),
        )
        if limit is not None:
            stmt = stmt.limit(limit)

        rows = self.session.execute(stmt).all()
        return [
            (
                ProductoMapper.to_domain_producto(prod_orm),
                int(units or 0),
                int(sales_cnt or 0),
                Decimal(rev or Decimal("0.00")),
                last_sale,
            )
            for prod_orm, units, sales_cnt, rev, last_sale in rows
        ]

    def get_fast_moving_products(
        self,
        period_start: datetime,
        *,
        min_units_sold: int = 1,
        limit: int | None = 150,
    ) -> list[tuple[Producto, int, int, Decimal, datetime | None]]:
        units_in_period = func.coalesce(func.sum(DetalleVentaORM.cantidad), 0).label(
            "unidades_periodo"
        )
        sales_in_period = func.count(distinct(VentaORM.id)).label("ventas_periodo")
        revenue_in_period = func.coalesce(
            func.sum(DetalleVentaORM.cantidad * DetalleVentaORM.precio_unitario_actual),
            Decimal("0.00"),
        ).label("ingresos_periodo")
        last_sale_col = func.max(VentaORM.fecha).label("ultima_venta")

        stmt = (
            select(
                ProductoORM,
                units_in_period,
                sales_in_period,
                revenue_in_period,
                last_sale_col,
            )
            .join(DetalleVentaORM, DetalleVentaORM.id_producto == ProductoORM.id)
            .join(VentaORM, VentaORM.id == DetalleVentaORM.id_venta)
            .where(ProductoORM.activo.is_(True))
            .where(VentaORM.fecha >= period_start)
            .group_by(ProductoORM.id)
            .having(units_in_period >= min_units_sold)
            .order_by(
                units_in_period.desc(),
                revenue_in_period.desc(),
                ProductoORM.nombre.asc(),
            )
        )
        if limit is not None:
            stmt = stmt.limit(limit)

        rows = self.session.execute(stmt).all()
        return [
            (
                ProductoMapper.to_domain_producto(prod_orm),
                int(units or 0),
                int(sales_cnt or 0),
                Decimal(rev or Decimal("0.00")),
                last_sale,
            )
            for prod_orm, units, sales_cnt, rev, last_sale in rows
        ]
