from __future__ import annotations

from tkinter import messagebox
import ttkbootstrap as ttk

from app.application.dto.product_dto import StaleProductDTO
from app.infrastructure.ui.tkinter.controllers.actions.deactivate_products_controller import (
    DeactivateProductsController,
)
from app.infrastructure.ui.tkinter.custom_widgets.search_table import (
    IHasTable,
    MixinTableNavigation,
    SearchTable,
)
from app.infrastructure.ui.tkinter.views.abstract.base_window_abstract_class import BaseProjectView

STALE_CRITERIA_OPTIONS: list[tuple[str, int, bool]] = [
    ("Sin ventas hace más de 90 días", 90, False),
    ("Sin ventas hace más de 180 días", 180, False),
    ("Sin ventas hace más de 1 año", 365, False),
    ("Nunca vendidos", 0, True),
]


class DeactivateProductsView(BaseProjectView, IHasTable, MixinTableNavigation):
    """
    Vista con dos tablas lado a lado para dar de baja (archivar) productos:
    - Izquierda: búsqueda general en todo el catálogo (permite ver/reactivar archivados).
    - Derecha: productos recomendados para dar de baja (sin ventas recientes o nunca vendidos).
    """

    def __init__(self, parent):
        super().__init__(parent)
        MixinTableNavigation.__init__(self)

        self.show_inactive_var = ttk.BooleanVar(value=False)
        self.exclude_never_sold_var = ttk.BooleanVar(value=False)
        self.criteria_var = ttk.StringVar(value=STALE_CRITERIA_OPTIONS[1][0])
        self.stale_count_var = ttk.StringVar(value="")
        self._stale_font_size = 12

        self.controller = DeactivateProductsController(self)

        # Cabecera centrada (dejando lugar a botones Volver y Modo claro/oscuro en esquinas)
        self.header_label = ttk.Label(
            master=self,
            text="Dar de baja productos",
            font="Calibri 22 bold",
        )

        # Contenedor principal de dos columnas
        self.content_paned = ttk.Panedwindow(master=self, orient="horizontal")

        # --- Panel izquierdo: Catálogo general ---
        self.left_panel = ttk.Labelframe(
            master=self.content_paned,
            text=" Catálogo general ",
            padding=10,
        )
        self.left_actions_frame = ttk.Frame(master=self.left_panel)
        self.check_inactive = ttk.Checkbutton(
            master=self.left_actions_frame,
            text="Mostrar archivados",
            variable=self.show_inactive_var,
            command=self.toggle_alphabetic_search,
        )
        self.button_deactivate_catalog = ttk.Button(
            master=self.left_actions_frame,
            text="Dar de baja seleccionado(s)",
            bootstyle="danger",
            command=self._deactivate_from_catalog,
        )
        self.button_restore_catalog = ttk.Button(
            master=self.left_actions_frame,
            text="Reactivar seleccionado(s)",
            bootstyle="success",
            command=self._restore_from_catalog,
        )
        self._table = SearchTable(
            self.left_panel,
            self.resolution_str,
            self.resolution,
            "Buscar en catálogo",
            font_param="Calibri 14 bold",
            handler=self,
        )

        # --- Panel derecho: Productos recomendados para dar de baja ---
        self.right_panel = ttk.Labelframe(
            master=self.content_paned,
            text=" Recomendados para dar de baja (sin ventas recientes) ",
            padding=10,
        )

        self.stale_controls_frame = ttk.Frame(master=self.right_panel)
        ttk.Label(
            master=self.stale_controls_frame,
            text="Criterio:",
            font="Calibri 11 bold",
        ).pack(side="left", padx=(0, 6))
        self.criteria_combo = ttk.Combobox(
            master=self.stale_controls_frame,
            textvariable=self.criteria_var,
            values=[opt[0] for opt in STALE_CRITERIA_OPTIONS],
            state="readonly",
            width=30,
        )
        self.criteria_combo.pack(side="left", padx=(0, 8))
        self.criteria_combo.bind("<<ComboboxSelected>>", lambda _e: self._load_stale_table())

        self.button_refresh_stale = ttk.Button(
            master=self.stale_controls_frame,
            text="Actualizar",
            bootstyle="info",
            command=self._load_stale_table,
        )
        self.button_refresh_stale.pack(side="left")

        self.stale_filters_frame = ttk.Frame(master=self.right_panel)
        self.check_exclude_never_sold = ttk.Checkbutton(
            master=self.stale_filters_frame,
            text="Ocultar productos nunca vendidos",
            variable=self.exclude_never_sold_var,
            command=self._on_toggle_exclude_never_sold,
        )
        self.check_exclude_never_sold.pack(side="left")
        self.label_age_note = ttk.Label(
            master=self.stale_filters_frame,
            text="(Ignora productos cargados en los últimos 90 días)",
            font=("Calibri", 9, "italic"),
        )
        self.label_age_note.pack(side="right")

        self.label_stale_count = ttk.Label(
            master=self.right_panel,
            textvariable=self.stale_count_var,
            font=("Calibri", 10, "italic"),
        )

        self.right_actions_frame = ttk.Frame(master=self.right_panel)
        self.button_deactivate_stale = ttk.Button(
            master=self.right_actions_frame,
            text="Dar de baja recomendado(s)",
            bootstyle="warning",
            command=self._deactivate_from_stale,
        )
        self.label_tip = ttk.Label(
            master=self.right_actions_frame,
            text="Ctrl+clic / Shift+clic para seleccionar varios",
            font="Arial 9 italic",
        )

        self.stale_table_frame = ttk.Frame(master=self.right_panel)
        self.stale_tree = ttk.Treeview(
            master=self.stale_table_frame,
            columns=("codigo", "ultima_venta", "stock", "precio"),
            selectmode="extended",
        )
        self.stale_tree.heading("#0", text="Producto", anchor="w")
        self.stale_tree.heading("codigo", text="Código", anchor="center")
        self.stale_tree.heading("ultima_venta", text="Última venta", anchor="center")
        self.stale_tree.heading("stock", text="Stock", anchor="center")
        self.stale_tree.heading("precio", text="Precio", anchor="e")

        self.stale_scrollbar = ttk.Scrollbar(
            master=self.stale_table_frame,
            orient="vertical",
            command=self.stale_tree.yview,
        )
        self.stale_tree.configure(yscrollcommand=self.stale_scrollbar.set)
        self.stale_tree.bind("<Configure>", self._on_stale_table_configure)
        self.stale_tree.bind("<Double-1>", lambda _e: self._deactivate_from_stale())
        self.stale_tree.bind("<Return>", lambda _e: self._deactivate_from_stale())

        self._apply_stale_layout(620)

        self.bind("<Configure>", self.table.adjust_size)
        self.bind("<Escape>", self.volver_al_menu)
        self.parent.bind("<Down>", self.change_focus_down)
        self.parent.bind("<Up>", self._on_up_press)
        self.bind("<Destroy>", self._cleanup_bindings)

        self.controller.finished_init()

    @property
    def table(self) -> SearchTable:
        return self._table

    def table_action(self, _event):
        self._deactivate_from_catalog()

    def entry_action(self, *args):
        self.toggle_alphabetic_search()

    def search_action(self):
        self.realizar_busqueda()

    def alphabetical_search_action(self):
        self.realizar_busqueda_alfabetica()

    def render_view(self) -> None:
        super().render_base()

        self.header_label.place(relx=0.5, y=18, anchor="n")
        self.content_paned.place(
            relx=0.5, rely=0.535, relwidth=0.97, relheight=0.86, anchor="center"
        )

        # Panel izquierdo: empacar acciones abajo primero para no recortarlas nunca
        self.left_actions_frame.pack(side="bottom", fill="x", pady=(8, 0))
        self.check_inactive.pack(side="left", padx=(0, 8))
        self.button_restore_catalog.pack(side="right", padx=(6, 0))
        self.button_deactivate_catalog.pack(side="right", padx=(6, 0))

        self._table.pack(side="top", fill="both", expand=True)
        self._table.render()

        # Panel derecho: controles arriba y acciones abajo antes de la tabla expansible
        self.stale_controls_frame.pack(side="top", fill="x", pady=(0, 4))
        self.stale_filters_frame.pack(side="top", fill="x", pady=(0, 4))
        self.label_stale_count.pack(side="top", anchor="e", pady=(0, 4))

        self.right_actions_frame.pack(side="bottom", fill="x", pady=(8, 0))
        self.label_tip.pack(side="left")
        self.button_deactivate_stale.pack(side="right")

        self.stale_table_frame.pack(side="top", fill="both", expand=True)
        self.stale_scrollbar.pack(side="right", fill="y")
        self.stale_tree.pack(side="left", fill="both", expand=True)

        self.content_paned.add(self.left_panel, weight=1)
        self.content_paned.add(self.right_panel, weight=1)

        self._refresh_all()

    def _apply_stale_layout(self, table_width: int) -> None:
        usable = max(int(table_width) - 22, 460)
        if usable < 620:
            font_size = 10
            rowheight = 25
        elif usable < 820:
            font_size = 11
            rowheight = 27
        else:
            font_size = 13
            rowheight = 29

        if font_size != self._stale_font_size or not self.stale_tree.tag_configure("par", "font"):
            self._stale_font_size = font_size
            ttk.Style().configure("Treeview", rowheight=rowheight)
            self.stale_tree.tag_configure(
                "par", foreground="black", background="white", font=("Calibri", font_size)
            )
            self.stale_tree.tag_configure(
                "impar", foreground="white", background="grey", font=("Calibri", font_size)
            )

        self.stale_tree.column("#0", width=int(usable * 0.34), minwidth=130, anchor="w", stretch=True)
        self.stale_tree.column(
            "codigo", width=int(usable * 0.13), minwidth=65, anchor="center", stretch=True
        )
        self.stale_tree.column(
            "ultima_venta", width=int(usable * 0.27), minwidth=130, anchor="center", stretch=True
        )
        self.stale_tree.column(
            "stock", width=int(usable * 0.10), minwidth=55, anchor="center", stretch=True
        )
        self.stale_tree.column(
            "precio", width=int(usable * 0.16), minwidth=85, anchor="e", stretch=True
        )

    def _on_stale_table_configure(self, event) -> None:
        if event.width > 120:
            self._apply_stale_layout(event.width)

    def _get_selected_criteria(self) -> tuple[int, bool]:
        selected_label = self.criteria_var.get()
        for label, days, only_never in STALE_CRITERIA_OPTIONS:
            if label == selected_label:
                return days, only_never
        return 180, False

    def _on_toggle_exclude_never_sold(self) -> None:
        # Si estaba seleccionado "Nunca vendidos" y el usuario marca excluirlos, cambiar a 180 días
        if self.exclude_never_sold_var.get() and self.criteria_var.get() == STALE_CRITERIA_OPTIONS[3][0]:
            self.criteria_var.set(STALE_CRITERIA_OPTIONS[1][0])
        self._load_stale_table()

    def _load_stale_table(self) -> None:
        days, only_never = self._get_selected_criteria()
        exclude_never = self.exclude_never_sold_var.get()
        if only_never and exclude_never:
            self.exclude_never_sold_var.set(False)
            exclude_never = False
        self.controller.load_stale_products(
            inactive_days=days,
            only_never_sold=only_never,
            exclude_never_sold=exclude_never,
            min_age_days=90,
        )

    def mostrar_recomendados(self, stale_items: list[StaleProductDTO]) -> None:
        self.stale_tree.delete(*self.stale_tree.get_children())
        for idx, item in enumerate(stale_items):
            tag = "par" if idx % 2 == 0 else "impar"
            self.stale_tree.insert(
                "",
                "end",
                iid=str(item.id_producto),
                text=item.nombre,
                values=(
                    item.codigo,
                    item.ultima_venta_str,
                    item.stock,
                    item.precio_str,
                ),
                tags=(tag,),
            )

        total = len(stale_items)
        if total == 0:
            self.stale_count_var.set("No hay productos recomendados para este criterio")
        elif total == 1:
            self.stale_count_var.set("1 producto recomendado")
        else:
            self.stale_count_var.set(f"{total} productos recomendados")

    def _get_catalog_selected_ids(self) -> list[int]:
        ids: list[int] = []
        for item in self.table.get_selected():
            valores = self.table.get_item_data(item)
            if valores and len(valores) >= 5:
                ids.append(int(valores[4]))
        return ids

    def _get_stale_selected_ids(self) -> list[int]:
        return [int(iid) for iid in self.stale_tree.selection()]

    def _confirm_deactivation(self, product_ids: list[int]) -> bool:
        count = len(product_ids)
        if count == 0:
            self.show_error("Seleccione al menos un producto para dar de baja.")
            return False
        msg = (
            "¿Está seguro que desea dar de baja (archivar) el producto seleccionado?\n"
            if count == 1
            else f"¿Está seguro que desea dar de baja (archivar) los {count} productos seleccionados?\n"
        )
        msg += (
            "Dejarán de aparecer en las búsquedas y ventas, pero su historial de ventas "
            "previas se mantendrá intacto y podrán reactivarse cuando lo necesite."
        )
        return bool(messagebox.askyesno("Confirmar baja de productos", msg, parent=self.parent))

    def _deactivate_from_catalog(self) -> None:
        product_ids = self._get_catalog_selected_ids()
        if self._confirm_deactivation(product_ids):
            if self.controller.deactivate_products(product_ids) > 0:
                self._refresh_all()

    def _restore_from_catalog(self) -> None:
        product_ids = self._get_catalog_selected_ids()
        if not product_ids:
            self.show_error("Seleccione al menos un producto archivado para reactivar.")
            return
        if self.controller.restore_products(product_ids) > 0:
            self._refresh_all()

    def _deactivate_from_stale(self) -> None:
        product_ids = self._get_stale_selected_ids()
        if self._confirm_deactivation(product_ids):
            if self.controller.deactivate_products(product_ids) > 0:
                self._refresh_all()

    def _refresh_all(self) -> None:
        self.toggle_alphabetic_search()
        self._load_stale_table()

    def realizar_busqueda(self, _varname=None, _index=None, _mode=None):
        filtro_busqueda = self.table.get_search()
        include_inactive = self.show_inactive_var.get()

        if filtro_busqueda.strip() == "":
            self.controller.get_all_products(include_inactive=include_inactive)
        else:
            self.controller.get_filtered_products(
                filtro_busqueda, include_inactive=include_inactive
            )

    def realizar_busqueda_alfabetica(self):
        filtro_busqueda = self.table.get_search()
        include_inactive = self.show_inactive_var.get()

        if filtro_busqueda.strip() == "":
            self.controller.get_all_products_alphabetically(include_inactive=include_inactive)
        else:
            self.controller.get_filtered_products_alphabetically(
                filtro_busqueda, include_inactive=include_inactive
            )

    def toggle_alphabetic_search(self):
        if self.table.its_alphabetic_checked():
            self.realizar_busqueda_alfabetica()
        else:
            self.realizar_busqueda()

    def _cleanup_bindings(self, event=None) -> None:
        if event is not None and event.widget is not self:
            return
        try:
            self.parent.unbind("<Down>")
            self.parent.unbind("<Up>")
        except Exception:
            pass

    def volver_al_menu(self, _varname=None, _index=None, _mode=None):
        self._cleanup_bindings()
        super().volver_al_menu(_varname=_varname, _index=_index, _mode=_mode)
