from datetime import datetime
from decimal import Decimal
import pytest

from app.domain.models.detalle_venta import DetalleVenta
from app.domain.models.precio import Precio
from app.domain.models.producto import Producto
from app.domain.models.stock import Stock
from app.domain.models.venta import Venta
from app.infrastructure.ui.tkinter.controllers.actions.add_product_controller import (
    AddProductController,
)
from app.infrastructure.ui.tkinter.controllers.actions.deactivate_products_controller import (
    DeactivateProductsController,
)
from app.infrastructure.ui.tkinter.controllers.actions.edit_product_info_controller import (
    EditProductInfoController,
)
from app.infrastructure.ui.tkinter.controllers.actions.product_movement_controller import (
    ProductMovementController,
)
from app.infrastructure.ui.tkinter.controllers.actions.show_product_controller import (
    ShowProductController,
)
from app.infrastructure.ui.tkinter.controllers.actions.show_sales_controller import (
    ShowSalesController,
)


class _DummyView:
    def __init__(self):
        self.container = None
        self.errors = []
        self.messages = []
        self.rows = []
        self.cleaned = 0
        self.cart_updates = []
        self.cart_lines_rendered = []
        self.sales_rows = []
        self.stale_rows = []
        self.slow_rows = []
        self.fast_rows = []
        self.total_shown = None
        self.rendered = False

    def render_view(self):
        self.rendered = True

    def show_error(self, msg):
        self.errors.append(msg)

    def show_error_message(self, msg):
        self.errors.append(msg)

    def show_message(self, msg):
        self.messages.append(msg)

    def show_success_message(self):
        self.messages.append("ok")

    def pasar_al_cuadro(self, products):
        self.rows = list(products)

    def clean_treeview(self):
        self.rows = []
        self.cleaned += 1

    def update_cart_summary(self, items_count, total_units, total_str):
        self.cart_updates.append((items_count, total_units, total_str))

    def render_cart_items(self, lines):
        self.cart_lines_rendered.append(list(lines))

    def realizar_busqueda(self):
        pass

    def pasar_al_cuadro_ventas(self, summaries):
        self.sales_rows = list(summaries)

    def mostrar_total_ventas(self, total_str):
        self.total_shown = total_str

    def mostrar_recomendados(self, stale_items):
        self.stale_rows = list(stale_items)

    def mostrar_poco_movimiento(self, items):
        self.slow_rows = list(items)

    def mostrar_mucho_movimiento(self, items):
        self.fast_rows = list(items)


class _InMemoryRepo:
    def __init__(self):
        self.products: dict[int, Producto] = {}
        self.sales: list[Venta] = []
        self._next_pid = 1

    def save_product(self, product: Producto):
        product.id_producto = self._next_pid
        self._next_pid += 1
        self.products[product.id_producto] = product

    def get_by_id(self, pid: int):
        return self.products.get(pid)

    def set_stock(self, pid: int, stock: Stock):
        p = self.products[pid]
        p._stock = stock

    def set_active(self, pid: int, active: bool):
        if pid not in self.products:
            return False
        if active:
            self.products[pid].reactivar()
        else:
            self.products[pid].desactivar()
        return True

    def set_active_bulk(self, pids, active: bool):
        count = 0
        for pid in pids:
            if self.set_active(pid, active):
                count += 1
        return count

    def get_stale_products(
        self,
        cutoff_date,
        *,
        only_never_sold=False,
        exclude_never_sold=False,
        min_created_before=None,
        limit=200,
    ):
        return [(p, None) for p in self.products.values() if p.activo][:limit]

    def get_slow_moving_products(
        self,
        period_start,
        *,
        min_created_before=None,
        only_with_stock=True,
        exclude_never_sold=False,
        max_units_sold=2,
        limit=150,
    ):
        return [(p, 0, 0, Decimal("0.00"), None) for p in self.products.values() if p.activo][:limit]

    def get_fast_moving_products(self, period_start, *, min_units_sold=1, limit=150):
        return [(p, 10, 3, Decimal("1000.00"), datetime(2026, 12, 1)) for p in self.products.values() if p.activo][:limit]

    def update_selected_product_prices(self, ids_list, percent_multiplier, updated_at=None):
        for pid in ids_list:
            p = self.products[pid]
            p._precio = Precio((p.precio.value * percent_multiplier).quantize(Decimal("0.01")))
            if updated_at is not None:
                p._fecha_modificacion_precio = updated_at

    def save_new(self, venta: Venta):
        venta.id_venta = len(self.sales) + 1
        self.sales.append(venta)

    def find_ventas_by_date(self, start, end):
        return list(self.sales)


class _InMemoryUoW:
    def __init__(self, repo: _InMemoryRepo):
        self.product_repo = repo
        self.sale_repo = repo
        self.commits = 0

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def commit(self):
        self.commits += 1

    def rollback(self):
        pass


@pytest.mark.unit
def test_add_product_controller_allows_optional_fields_and_validates_required():
    repo = _InMemoryRepo()
    view = _DummyView()
    ctrl = AddProductController(view, uow_factory_param=lambda: _InMemoryUoW(repo))

    # Falta campo obligatorio 'codigo'
    ok = ctrl.add_product(
        {"nombre": "Aspirina", "codigo": "", "precio": "$100,00", "stock": "5", "detalle": "", "codigo_de_barras": ""}
    )
    assert ok is False
    assert len(view.errors) == 1

    # Campos opcionales vacíos permitidos
    ok = ctrl.add_product(
        {"nombre": "Aspirina", "codigo": "ASP", "precio": "$100,00", "stock": "5", "detalle": "", "codigo_de_barras": ""}
    )
    assert ok is True
    assert len(repo.products) == 1


@pytest.mark.unit
def test_show_product_controller_cart_checkout_flow():
    repo = _InMemoryRepo()
    p1 = Producto(1, "Ibuprofeno", "IBU", Precio(Decimal("100.00")), "", "7791", Stock(1))
    p2 = Producto(2, "Jarabe", "JAR", Precio(Decimal("250.00")), "", "7792", Stock(0))
    repo.products = {1: p1, 2: p2}

    view = _DummyView()
    ctrl = ShowProductController(view, uow_factory_param=lambda: _InMemoryUoW(repo))

    assert ctrl.cart.is_empty is True
    ctrl.add_product_to_cart(p1, 2)
    ctrl.add_product_to_cart(p2, 1)

    assert ctrl.cart.has_items is True
    assert view.cart_updates[-1] == (2, 3, "$450,00")
    assert len(view.cart_lines_rendered[-1]) == 2
    assert view.cart_lines_rendered[-1][0].producto.nombre == "Ibuprofeno"
    assert str(view.cart_lines_rendered[-1][0].subtotal_precio) == "$200,00"

    # Eliminar un ítem puntual con la cruz (remove_item_from_cart)
    ctrl.remove_item_from_cart(p2.id_producto)
    assert ctrl.cart.items_count == 1
    assert view.cart_updates[-1] == (1, 2, "$200,00")
    assert [line.producto.id_producto for line in view.cart_lines_rendered[-1]] == [1]

    # Volver a añadir p2 y confirmar venta completa
    ctrl.add_product_to_cart(p2, 1)
    assert view.cart_updates[-1] == (2, 3, "$450,00")

    confirmed = ctrl.confirm_cart_sale()
    assert confirmed is True
    assert ctrl.cart.is_empty is True
    assert view.cart_lines_rendered[-1] == []
    assert len(repo.sales) == 1
    assert repo.products[1].stock.value == -1
    assert repo.products[2].stock.value == -1


@pytest.mark.unit
def test_edit_product_info_controller_delete_and_restore():
    repo = _InMemoryRepo()
    p = Producto(1, "Crema", "CRM", Precio(Decimal("500.00")), "", "", Stock(3))
    repo.products = {1: p}

    view = _DummyView()
    ctrl = EditProductInfoController(view, uow_factory_param=lambda: _InMemoryUoW(repo))

    assert ctrl.delete_product(1) is True
    assert p.activo is False
    assert ctrl.restore_product(1) is True
    assert p.activo is True


@pytest.mark.unit
def test_show_sales_controller_presents_dtos_and_exports_csv(tmp_path):
    repo = _InMemoryRepo()
    p = Producto(1, "Vitamina C", "VIT", Precio(Decimal("80.00")), "", "", Stock(10))
    venta = Venta.nueva(datetime(2026, 8, 22, 10, 0, 0))
    venta.id_venta = 1
    venta.agregar_detalle(DetalleVenta(1, 1, 1, 2, p.precio, product=p))
    repo.sales.append(venta)

    view = _DummyView()
    ctrl = ShowSalesController(view, uow_factory_param=lambda: _InMemoryUoW(repo))
    ctrl.get_ventas_del_dia(datetime(2026, 8, 22))

    assert len(view.sales_rows) == 1
    assert view.sales_rows[0].resumen_productos == "Vitamina C"
    assert view.total_shown == "$160,00"

    csv_file = tmp_path / "ventas_ctrl.csv"
    assert ctrl.export_current_sales_to_csv(str(csv_file)) is True
    assert csv_file.exists()


@pytest.mark.unit
def test_sales_date_navigation_helpers():
    from app.infrastructure.ui.tkinter.views.views.show_sales_list_view import (
        shift_date_by_days,
        shift_date_by_months,
    )

    # Días
    assert shift_date_by_days(datetime(2026, 8, 1), -1) == datetime(2026, 7, 31)
    assert shift_date_by_days(datetime(2026, 8, 31), 1) == datetime(2026, 9, 1)

    # Meses (cambio de año y ajuste de fin de mes)
    assert shift_date_by_months(datetime(2026, 1, 15), -1) == datetime(2025, 12, 15)
    assert shift_date_by_months(datetime(2026, 12, 15), 1) == datetime(2027, 1, 15)
    assert shift_date_by_months(datetime(2026, 3, 31), -1) == datetime(2026, 2, 28)
    assert shift_date_by_months(datetime(2024, 3, 31), -1) == datetime(2024, 2, 29)


@pytest.mark.unit
def test_deactivate_products_controller_stale_and_bulk():
    repo = _InMemoryRepo()
    p1 = Producto(1, "Talco", "TAL", Precio(Decimal("120.00")), "", "", Stock(2))
    p2 = Producto(2, "Peine", "PEI", Precio(Decimal("75.00")), "", "", Stock(5))
    repo.products = {1: p1, 2: p2}

    view = _DummyView()
    ctrl = DeactivateProductsController(view, uow_factory_param=lambda: _InMemoryUoW(repo))

    ctrl.load_stale_products(inactive_days=180)
    assert len(view.stale_rows) == 2
    assert view.stale_rows[0].ultima_venta_str == "Nunca vendido"

    # Selección vacía -> muestra error
    assert ctrl.deactivate_products([]) == 0
    assert len(view.errors) == 1

    # Baja masiva y reactivación masiva
    assert ctrl.deactivate_products([1, 2]) == 2
    assert p1.activo is False and p2.activo is False

    assert ctrl.restore_products([1]) == 1
    assert p1.activo is True and p2.activo is False


@pytest.mark.unit
def test_custom_themes_registry_and_ttkcreator_import(tmp_path):
    from app.infrastructure.ui.tkinter.themes import (
        BUILTIN_CUSTOM_THEMES,
        export_template_themes_file,
        get_toggle_pair,
        is_dark_theme,
        load_user_themes_from_file,
        parse_ttkcreator_file,
        save_user_themes_to_file,
    )

    assert "journal_1" in BUILTIN_CUSTOM_THEMES
    assert "darkly_1" in BUILTIN_CUSTOM_THEMES
    assert "farma_claro" in BUILTIN_CUSTOM_THEMES
    assert "farma_oscuro" in BUILTIN_CUSTOM_THEMES
    assert is_dark_theme("darkly_1") is True
    assert is_dark_theme("journal_1") is False
    assert is_dark_theme("farma_oscuro") is True
    assert is_dark_theme("farma_claro") is False
    assert get_toggle_pair("journal_1") == "darkly_1"
    assert get_toggle_pair("darkly_1") == "journal_1"
    assert get_toggle_pair("farma_claro") == "farma_oscuro"
    assert get_toggle_pair("farma_oscuro") == "farma_claro"
    assert get_toggle_pair("journal") == "darkly_1"
    assert get_toggle_pair("darkly") == "journal_1"

    # Plantilla JSON editable
    template_path = export_template_themes_file(tmp_path)
    loaded = load_user_themes_from_file(template_path)
    assert "farma_claro" in loaded and "farma_oscuro" in loaded

    # Importar formato `user.py` de ttkcreator
    user_py = tmp_path / "user.py"
    user_py.write_text(
        'USER_THEMES = {"mi_farmacia": {"type": "dark", "colors": {"primary": "#11aa88", "bg": "#111827"}}}',
        encoding="utf-8",
    )
    parsed_user = parse_ttkcreator_file(user_py)
    assert "mi_farmacia" in parsed_user
    assert parsed_user["mi_farmacia"]["type"] == "dark"
    assert parsed_user["mi_farmacia"]["colors"]["primary"] == "#11aa88"

    # Importar formato `*_theme.py` (ThemeDefinition) de ttkcreator
    theme_py = tmp_path / "botica_theme.py"
    theme_py.write_text(
        'from ttkbootstrap.style import ThemeDefinition\n'
        'theme = ThemeDefinition(name="botica", themetype="light", colors={"primary": "#008080"})\n',
        encoding="utf-8",
    )
    parsed_def = parse_ttkcreator_file(theme_py)
    assert "botica" in parsed_def
    assert parsed_def["botica"]["type"] == "light"
    assert parsed_def["botica"]["colors"]["primary"] == "#008080"

    saved_path = save_user_themes_to_file(template_path, parsed_def)
    reloaded = load_user_themes_from_file(saved_path)
    assert "botica" in reloaded and "farma_claro" in reloaded


@pytest.mark.unit
def test_product_movement_controller_reports_adjustments_and_csv(tmp_path):
    repo = _InMemoryRepo()
    p1 = Producto(1, "Protector Solar", "PRO", Precio(Decimal("1000.00")), "", "", Stock(20))
    repo.products = {1: p1}

    view = _DummyView()
    ctrl = ProductMovementController(view, uow_factory_param=lambda: _InMemoryUoW(repo))

    ctrl.load_slow_moving(period_days=90)
    assert len(view.slow_rows) == 1
    assert "descuento" in view.slow_rows[0].sugerencia.lower()

    ctrl.load_fast_moving(period_days=30)
    assert len(view.fast_rows) == 1
    assert view.fast_rows[0].unidades_vendidas == 10

    # Descuento de -15% y luego aumento de +10%
    assert ctrl.apply_percentage_adjustment([1], "-15") is True
    assert p1.precio.value == Decimal("850.00")

    assert ctrl.apply_percentage_adjustment([1], "10") is True
    assert p1.precio.value == Decimal("935.00")

    csv_out = tmp_path / "movimiento.csv"
    assert ctrl.export_items_to_csv(ctrl.current_slow_items, str(csv_out)) is True
    assert csv_out.exists()
    assert "Protector Solar" in csv_out.read_text(encoding="utf-8-sig")


