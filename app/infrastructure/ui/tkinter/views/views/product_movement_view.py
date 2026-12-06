from __future__ import annotations

from tkinter import filedialog, messagebox
import ttkbootstrap as ttk

from app.application.dto.product_dto import ProductMovementDTO
from app.infrastructure.ui.tkinter.controllers.actions.product_movement_controller import (
    ProductMovementController,
)
from app.infrastructure.ui.tkinter.views.abstract.base_window_abstract_class import BaseProjectView

SLOW_PERIOD_OPTIONS: list[tuple[str, int]] = [
    ("Últimos 60 días", 60),
    ("Últimos 90 días", 90),
    ("Últimos 180 días", 180),
    ("Último año (365 días)", 365),
]

SLOW_MAX_UNITS_OPTIONS: list[tuple[str, int]] = [
    ("0 (sin ventas)", 0),
    ("Hasta 2 unidades", 2),
    ("Hasta 5 unidades", 5),
]

FAST_PERIOD_OPTIONS: list[tuple[str, int]] = [
    ("Últimos 7 días", 7),
    ("Últimos 30 días", 30),
    ("Últimos 60 días", 60),
    ("Últimos 90 días", 90),
    ("Último año (365 días)", 365),
]

FAST_MIN_UNITS_OPTIONS: list[tuple[str, int]] = [
    ("1+ unidades", 1),
    ("5+ unidades", 5),
    ("10+ unidades", 10),
    ("20+ unidades", 20),
]

DISCOUNT_CHOICES = ["5%", "10%", "15%", "20%", "25%", "30%", "50%"]
INCREASE_CHOICES = ["+5%", "+10%", "+15%", "+20%", "+25%", "+30%"]


class ProductMovementView(BaseProjectView):
    """
    Reportes protegidos con contraseña de rotación de productos:
    - Pestaña 1: Poco movimiento (con stock) -> ayuda a detectar candidatos a descuento/liquidación.
    - Pestaña 2: Mucho movimiento (alta demanda) -> ayuda a reponer stock o ajustar precios.
    """

    def __init__(self, parent):
        super().__init__(parent)
        self.controller = ProductMovementController(self)

        self._slow_font_size = 11
        self._fast_font_size = 11

        # Variables Pestaña 1 (Poco movimiento)
        self.slow_period_var = ttk.StringVar(value=SLOW_PERIOD_OPTIONS[1][0])
        self.slow_max_units_var = ttk.StringVar(value=SLOW_MAX_UNITS_OPTIONS[1][0])
        self.slow_only_stock_var = ttk.BooleanVar(value=True)
        self.slow_exclude_never_var = ttk.BooleanVar(value=False)
        self.slow_count_var = ttk.StringVar(value="")
        self.discount_pct_var = ttk.StringVar(value="15%")

        # Variables Pestaña 2 (Mucho movimiento)
        self.fast_period_var = ttk.StringVar(value=FAST_PERIOD_OPTIONS[1][0])
        self.fast_min_units_var = ttk.StringVar(value=FAST_MIN_UNITS_OPTIONS[0][0])
        self.fast_count_var = ttk.StringVar(value="")
        self.increase_pct_var = ttk.StringVar(value="+10%")

        self.header_label = ttk.Label(
            master=self,
            text="Reportes de movimiento de productos",
            font="Calibri 22 bold",
        )

        self.notebook = ttk.Notebook(master=self)
        self.slow_tab = ttk.Frame(master=self.notebook, padding=12)
        self.fast_tab = ttk.Frame(master=self.notebook, padding=12)
        self.notebook.add(self.slow_tab, text="  Poco movimiento (sugerir descuento)  ")
        self.notebook.add(self.fast_tab, text="  Mucho movimiento (alta demanda)  ")

        self._build_slow_tab()
        self._build_fast_tab()

        self.controller.finished_init()

    # region Construcción de pestañas
    def _build_slow_tab(self) -> None:
        controls = ttk.Frame(master=self.slow_tab)
        controls.pack(side="top", fill="x", pady=(0, 6))

        ttk.Label(controls, text="Período:", font="Calibri 11 bold").pack(side="left", padx=(0, 4))
        cb_period = ttk.Combobox(
            controls,
            textvariable=self.slow_period_var,
            values=[opt[0] for opt in SLOW_PERIOD_OPTIONS],
            state="readonly",
            width=22,
        )
        cb_period.pack(side="left", padx=(0, 12))
        cb_period.bind("<<ComboboxSelected>>", lambda _e: self._load_slow())

        ttk.Label(controls, text="Rotación:", font="Calibri 11 bold").pack(side="left", padx=(0, 4))
        cb_units = ttk.Combobox(
            controls,
            textvariable=self.slow_max_units_var,
            values=[opt[0] for opt in SLOW_MAX_UNITS_OPTIONS],
            state="readonly",
            width=18,
        )
        cb_units.pack(side="left", padx=(0, 12))
        cb_units.bind("<<ComboboxSelected>>", lambda _e: self._load_slow())

        ttk.Checkbutton(
            controls,
            text="Solo con stock (> 0)",
            variable=self.slow_only_stock_var,
            command=self._load_slow,
        ).pack(side="left", padx=(0, 12))

        ttk.Checkbutton(
            controls,
            text="Ocultar nunca vendidos",
            variable=self.slow_exclude_never_var,
            command=self._load_slow,
        ).pack(side="left", padx=(0, 12))

        ttk.Button(
            controls,
            text="Actualizar",
            bootstyle="info",
            command=self._load_slow,
        ).pack(side="right")

        sub_row = ttk.Frame(master=self.slow_tab)
        sub_row.pack(side="top", fill="x", pady=(0, 4))
        ttk.Label(
            sub_row,
            text="Ignora productos cargados en los últimos 90 días · Ordenado por menor venta y mayor stock acumulado",
            font=("Calibri", 10, "italic"),
        ).pack(side="left")
        ttk.Label(
            sub_row,
            textvariable=self.slow_count_var,
            font=("Calibri", 10, "italic"),
        ).pack(side="right")

        # Footer acciones (empacado abajo primero para no recortarse)
        actions = ttk.Frame(master=self.slow_tab)
        actions.pack(side="bottom", fill="x", pady=(10, 0))

        ttk.Label(actions, text="Descuento rápido:", font="Calibri 11 bold").pack(
            side="left", padx=(0, 6)
        )
        ttk.Combobox(
            actions,
            textvariable=self.discount_pct_var,
            values=DISCOUNT_CHOICES,
            state="readonly",
            width=8,
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            actions,
            text="Aplicar descuento a seleccionado(s)",
            bootstyle="warning",
            command=self._apply_discount_selected,
        ).pack(side="left", padx=(0, 12))
        ttk.Label(
            actions,
            text="Tip: Ctrl+clic o Shift+clic para seleccionar varios",
            font="Arial 9 italic",
        ).pack(side="left")
        ttk.Button(
            actions,
            text="Exportar CSV",
            bootstyle="secondary",
            command=self._export_slow_csv,
        ).pack(side="right")

        # Tabla expansible
        table_frame = ttk.Frame(master=self.slow_tab)
        table_frame.pack(side="top", fill="both", expand=True)

        self.slow_tree = ttk.Treeview(
            master=table_frame,
            columns=("codigo", "stock", "unidades", "ultima_venta", "precio", "sugerencia"),
            selectmode="extended",
        )
        self.slow_tree.heading("#0", text="Producto", anchor="w")
        self.slow_tree.heading("codigo", text="Código", anchor="center")
        self.slow_tree.heading("stock", text="Stock", anchor="center")
        self.slow_tree.heading("unidades", text="Unid. vendidas", anchor="center")
        self.slow_tree.heading("ultima_venta", text="Última venta", anchor="center")
        self.slow_tree.heading("precio", text="Precio", anchor="center")
        self.slow_tree.heading("sugerencia", text="  Sugerencia", anchor="w")

        slow_scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.slow_tree.yview)
        self.slow_tree.configure(yscrollcommand=slow_scroll.set)
        self.slow_tree.bind("<Configure>", self._on_slow_configure)

        slow_scroll.pack(side="right", fill="y")
        self.slow_tree.pack(side="left", fill="both", expand=True)
        self._apply_tree_layout(self.slow_tree, 1080, is_fast=False)

    def _build_fast_tab(self) -> None:
        controls = ttk.Frame(master=self.fast_tab)
        controls.pack(side="top", fill="x", pady=(0, 6))

        ttk.Label(controls, text="Período:", font="Calibri 11 bold").pack(side="left", padx=(0, 4))
        cb_period = ttk.Combobox(
            controls,
            textvariable=self.fast_period_var,
            values=[opt[0] for opt in FAST_PERIOD_OPTIONS],
            state="readonly",
            width=22,
        )
        cb_period.pack(side="left", padx=(0, 12))
        cb_period.bind("<<ComboboxSelected>>", lambda _e: self._load_fast())

        ttk.Label(controls, text="Mínimo vendido:", font="Calibri 11 bold").pack(
            side="left", padx=(0, 4)
        )
        cb_min = ttk.Combobox(
            controls,
            textvariable=self.fast_min_units_var,
            values=[opt[0] for opt in FAST_MIN_UNITS_OPTIONS],
            state="readonly",
            width=16,
        )
        cb_min.pack(side="left", padx=(0, 12))
        cb_min.bind("<<ComboboxSelected>>", lambda _e: self._load_fast())

        ttk.Button(
            controls,
            text="Actualizar",
            bootstyle="info",
            command=self._load_fast,
        ).pack(side="right")

        sub_row = ttk.Frame(master=self.fast_tab)
        sub_row.pack(side="top", fill="x", pady=(0, 4))
        ttk.Label(
            sub_row,
            text="Ordenado por mayor cantidad de unidades vendidas e ingresos · Filas en rojo indican stock agotado/negativo",
            font=("Calibri", 10, "italic"),
        ).pack(side="left")
        ttk.Label(
            sub_row,
            textvariable=self.fast_count_var,
            font=("Calibri", 10, "italic"),
        ).pack(side="right")

        # Footer acciones (empacado abajo primero)
        actions = ttk.Frame(master=self.fast_tab)
        actions.pack(side="bottom", fill="x", pady=(10, 0))

        ttk.Label(actions, text="Ajuste de precio:", font="Calibri 11 bold").pack(
            side="left", padx=(0, 6)
        )
        ttk.Combobox(
            actions,
            textvariable=self.increase_pct_var,
            values=INCREASE_CHOICES,
            state="readonly",
            width=8,
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            actions,
            text="Aplicar aumento a seleccionado(s)",
            bootstyle="success",
            command=self._apply_increase_selected,
        ).pack(side="left", padx=(0, 12))
        ttk.Label(
            actions,
            text="Tip: Ctrl+clic o Shift+clic para seleccionar varios",
            font="Arial 9 italic",
        ).pack(side="left")
        ttk.Button(
            actions,
            text="Exportar CSV",
            bootstyle="secondary",
            command=self._export_fast_csv,
        ).pack(side="right")

        # Tabla expansible
        table_frame = ttk.Frame(master=self.fast_tab)
        table_frame.pack(side="top", fill="both", expand=True)

        self.fast_tree = ttk.Treeview(
            master=table_frame,
            columns=("codigo", "stock", "unidades", "ingresos", "precio", "sugerencia"),
            selectmode="extended",
        )
        self.fast_tree.heading("#0", text="Producto", anchor="w")
        self.fast_tree.heading("codigo", text="Código", anchor="center")
        self.fast_tree.heading("stock", text="Stock", anchor="center")
        self.fast_tree.heading("unidades", text="Unid. vendidas", anchor="center")
        self.fast_tree.heading("ingresos", text="Ingresos período", anchor="center")
        self.fast_tree.heading("precio", text="Precio", anchor="center")
        self.fast_tree.heading("sugerencia", text="  Sugerencia", anchor="w")

        fast_scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.fast_tree.yview)
        self.fast_tree.configure(yscrollcommand=fast_scroll.set)
        self.fast_tree.bind("<Configure>", self._on_fast_configure)

        fast_scroll.pack(side="right", fill="y")
        self.fast_tree.pack(side="left", fill="both", expand=True)
        self._apply_tree_layout(self.fast_tree, 1080, is_fast=True)

    # endregion

    def render_view(self) -> None:
        super().render_base()
        self.header_label.place(relx=0.5, y=18, anchor="n")
        self.notebook.place(
            relx=0.5, rely=0.535, relwidth=0.97, relheight=0.86, anchor="center"
        )
        self._load_slow()
        self._load_fast()

    def _apply_tree_layout(self, tree: ttk.Treeview, width: int, *, is_fast: bool) -> None:
        usable = max(int(width) - 24, 720)
        font_size = 10 if usable < 920 else (11 if usable < 1200 else 12)
        rowheight = 26 if font_size <= 10 else 28

        prev = self._fast_font_size if is_fast else self._slow_font_size
        if font_size != prev or not tree.tag_configure("par", "font"):
            if is_fast:
                self._fast_font_size = font_size
            else:
                self._slow_font_size = font_size
            ttk.Style().configure("Treeview", rowheight=rowheight)
            tree.tag_configure("par", foreground="black", background="white", font=("Calibri", font_size))
            tree.tag_configure("impar", foreground="white", background="grey", font=("Calibri", font_size))
            tree.tag_configure(
                "stock_critico",
                foreground="#ffffff",
                background="#b91c1c",
                font=("Calibri", font_size, "bold"),
            )

        tree.column("#0", width=int(usable * 0.25), minwidth=150, anchor="w", stretch=True)
        tree.column("codigo", width=int(usable * 0.09), minwidth=70, anchor="center", stretch=True)
        tree.column("stock", width=int(usable * 0.07), minwidth=55, anchor="center", stretch=True)
        tree.column("unidades", width=int(usable * 0.09), minwidth=80, anchor="center", stretch=True)
        if is_fast:
            tree.column("ingresos", width=int(usable * 0.12), minwidth=105, anchor="e", stretch=True)
        else:
            tree.column("ultima_venta", width=int(usable * 0.16), minwidth=130, anchor="center", stretch=True)
        tree.column("precio", width=int(usable * 0.10), minwidth=85, anchor="e", stretch=True)
        sug_ratio = 0.28 if is_fast else 0.24
        tree.column("sugerencia", width=int(usable * sug_ratio), minwidth=170, anchor="w", stretch=True)

    def _on_slow_configure(self, event) -> None:
        if event.width > 120:
            self._apply_tree_layout(self.slow_tree, event.width, is_fast=False)

    def _on_fast_configure(self, event) -> None:
        if event.width > 120:
            self._apply_tree_layout(self.fast_tree, event.width, is_fast=True)

    @staticmethod
    def _lookup_option(options: list[tuple[str, int]], selected: str, default: int) -> int:
        for label, value in options:
            if label == selected:
                return value
        return default

    def _load_slow(self) -> None:
        days = self._lookup_option(SLOW_PERIOD_OPTIONS, self.slow_period_var.get(), 90)
        max_units = self._lookup_option(SLOW_MAX_UNITS_OPTIONS, self.slow_max_units_var.get(), 2)
        self.controller.load_slow_moving(
            period_days=days,
            only_with_stock=self.slow_only_stock_var.get(),
            exclude_never_sold=self.slow_exclude_never_var.get(),
            max_units_sold=max_units,
            min_age_days=90,
        )

    def _load_fast(self) -> None:
        days = self._lookup_option(FAST_PERIOD_OPTIONS, self.fast_period_var.get(), 30)
        min_units = self._lookup_option(FAST_MIN_UNITS_OPTIONS, self.fast_min_units_var.get(), 1)
        self.controller.load_fast_moving(period_days=days, min_units_sold=min_units)

    def mostrar_poco_movimiento(self, items: list[ProductMovementDTO]) -> None:
        self.slow_tree.delete(*self.slow_tree.get_children())
        for idx, item in enumerate(items):
            tag = "par" if idx % 2 == 0 else "impar"
            self.slow_tree.insert(
                "",
                "end",
                iid=str(item.id_producto),
                text=item.nombre,
                values=(
                    item.codigo,
                    item.stock,
                    item.unidades_vendidas,
                    item.ultima_venta_str,
                    item.precio_str,
                    item.sugerencia,
                ),
                tags=(tag,),
            )
        total = len(items)
        self.slow_count_var.set(
            "Sin productos para este filtro"
            if total == 0
            else ("1 producto encontrado" if total == 1 else f"{total} productos encontrados")
        )

    def mostrar_mucho_movimiento(self, items: list[ProductMovementDTO]) -> None:
        self.fast_tree.delete(*self.fast_tree.get_children())
        for idx, item in enumerate(items):
            if item.stock <= 0:
                tag = "stock_critico"
            else:
                tag = "par" if idx % 2 == 0 else "impar"
            self.fast_tree.insert(
                "",
                "end",
                iid=str(item.id_producto),
                text=item.nombre,
                values=(
                    item.codigo,
                    item.stock,
                    item.unidades_vendidas,
                    item.ingresos_str,
                    item.precio_str,
                    item.sugerencia,
                ),
                tags=(tag,),
            )
        total = len(items)
        self.fast_count_var.set(
            "Sin ventas registradas en este período"
            if total == 0
            else ("1 producto encontrado" if total == 1 else f"{total} productos encontrados")
        )

    def _apply_discount_selected(self) -> None:
        ids = [int(iid) for iid in self.slow_tree.selection()]
        if not ids:
            self.show_error("Seleccione al menos un producto de la tabla de poco movimiento.")
            return
        pct_num = self.discount_pct_var.get().replace("%", "").strip()
        neg_pct = f"-{pct_num}"
        msg = (
            f"¿Aplicar un descuento del {pct_num}% a {len(ids)} producto(s) seleccionado(s)?"
        )
        if messagebox.askyesno("Confirmar descuento", msg, parent=self.parent):
            if self.controller.apply_percentage_adjustment(ids, neg_pct):
                self._load_slow()
                self._load_fast()

    def _apply_increase_selected(self) -> None:
        ids = [int(iid) for iid in self.fast_tree.selection()]
        if not ids:
            self.show_error("Seleccione al menos un producto de la tabla de mucho movimiento.")
            return
        pct_num = self.increase_pct_var.get().replace("%", "").replace("+", "").strip()
        msg = (
            f"¿Aplicar un aumento del {pct_num}% a {len(ids)} producto(s) seleccionado(s)?"
        )
        if messagebox.askyesno("Confirmar aumento de precio", msg, parent=self.parent):
            if self.controller.apply_percentage_adjustment(ids, pct_num):
                self._load_fast()
                self._load_slow()

    def _export_slow_csv(self) -> None:
        filepath = filedialog.asksaveasfilename(
            parent=self.parent,
            title="Exportar reporte de poco movimiento",
            defaultextension=".csv",
            initialfile="productos_poco_movimiento.csv",
            filetypes=[("CSV", "*.csv"), ("Todos los archivos", "*.*")],
        )
        if filepath:
            self.controller.export_items_to_csv(self.controller.current_slow_items, filepath)

    def _export_fast_csv(self) -> None:
        filepath = filedialog.asksaveasfilename(
            parent=self.parent,
            title="Exportar reporte de mucho movimiento",
            defaultextension=".csv",
            initialfile="productos_mucho_movimiento.csv",
            filetypes=[("CSV", "*.csv"), ("Todos los archivos", "*.*")],
        )
        if filepath:
            self.controller.export_items_to_csv(self.controller.current_fast_items, filepath)
