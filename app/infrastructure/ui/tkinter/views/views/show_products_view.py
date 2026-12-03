from __future__ import annotations

from tkinter import messagebox
from typing import TYPE_CHECKING
import ttkbootstrap as ttk
from ttkbootstrap.widgets.scrolled import ScrolledFrame

from app.infrastructure.ui.tkinter.controllers.actions.show_product_controller import (
    ShowProductController,
)
from app.infrastructure.ui.tkinter.custom_widgets.search_table import (
    IHasTable,
    MixinTableNavigation,
    SearchTable,
)
from app.infrastructure.ui.tkinter.views.abstract.base_window_abstract_class import BaseProjectView

if TYPE_CHECKING:
    from app.application.services.sale_cart import CartLine
    from app.domain.models.producto import Producto


class ShowProductsView(BaseProjectView, IHasTable, MixinTableNavigation):
    def __init__(self, master):
        super().__init__(master)
        MixinTableNavigation.__init__(self)
        self.controller = ShowProductController(self)

        # Interceptar también el botón "Volver al menú" (RouteLinkButton) para avisar si hay carrito activo
        self.menu_button.configure(command=self.volver_al_menu)

        self.lost_focus = ttk.BooleanVar()
        self.cart_summary_var = ttk.StringVar(
            value="Carrito vacío — Enter en un producto registra venta rápida"
        )

        # Contenedor principal debajo de los botones superiores (Volver / Modo)
        self.main_container = ttk.Frame(master=self)

        self._table = SearchTable(
            self.main_container,
            self.resolution_str,
            self.resolution,
            "Búsqueda de productos",
            handler=self,
        )

        # --- Panel inferior del carrito ---
        self.cart_section = ttk.Labelframe(
            master=self.main_container,
            text=" Carrito de venta ",
            padding=(10, 6),
        )

        self.cart_bar_frame = ttk.Frame(master=self.cart_section)
        self.label_cart_summary = ttk.Label(
            master=self.cart_bar_frame,
            textvariable=self.cart_summary_var,
            font="Arial 11 bold",
        )
        self.button_checkout_cart = ttk.Button(
            master=self.cart_bar_frame,
            text="Ver / Finalizar carrito (F2)",
            bootstyle="success",
            width=26,
            state="disabled",
            takefocus=False,
            command=self.controller.open_cart_checkout,
        )
        self.button_clear_cart = ttk.Button(
            master=self.cart_bar_frame,
            text="Vaciar carrito",
            bootstyle="danger-outline",
            width=15,
            state="disabled",
            takefocus=False,
            command=self.controller.clear_cart,
        )

        # Contenedor desplegable con los ítems del carrito uno debajo de otro + scroll
        self.cart_items_container = ttk.Frame(master=self.cart_section)
        self.cart_separator = ttk.Separator(master=self.cart_items_container, orient="horizontal")

        self.cart_header_frame = ttk.Frame(master=self.cart_items_container, padding=(6, 4, 24, 2))
        self._configure_cart_grid(self.cart_header_frame)
        ttk.Label(
            self.cart_header_frame, text="Producto", font="Calibri 10 bold", anchor="w"
        ).grid(row=0, column=0, sticky="w", padx=(2, 8))
        ttk.Label(
            self.cart_header_frame, text="Precio unit.", font="Calibri 10 bold", anchor="e"
        ).grid(row=0, column=1, sticky="e", padx=6)
        ttk.Label(
            self.cart_header_frame, text="Unidades", font="Calibri 10 bold", anchor="center"
        ).grid(row=0, column=2, sticky="ew", padx=6)
        ttk.Label(
            self.cart_header_frame, text="Total", font="Calibri 10 bold", anchor="e"
        ).grid(row=0, column=3, sticky="e", padx=6)
        ttk.Label(
            self.cart_header_frame, text="", font="Calibri 10 bold", anchor="center"
        ).grid(row=0, column=4, sticky="e")

        self.cart_scroll = ScrolledFrame(
            master=self.cart_items_container,
            autohide=False,
            height=120,
            padding=(4, 2),
        )
        self._cart_items_visible = False

        self.bind("<Configure>", self.table.adjust_size)
        self.parent.bind("<Down>", self.change_focus_down)
        self.parent.bind("<Up>", self._on_up_press)
        self.parent.bind("<F2>", self._on_f2_checkout)
        self.bind("<Destroy>", self._cleanup_bindings)
        self._table.entry.bind("<Return>", self._on_entry_return)

        self.controller.finished_init()

    @staticmethod
    def _configure_cart_grid(frame: ttk.Frame) -> None:
        frame.columnconfigure(0, weight=1)
        frame.columnconfigure(1, minsize=125)
        frame.columnconfigure(2, minsize=95)
        frame.columnconfigure(3, minsize=125)
        frame.columnconfigure(4, minsize=44)

    @property
    def table(self) -> SearchTable:
        return self._table

    def pasar_al_cuadro(self, product_list: list[Producto]):
        self.table.show_products(product_list)

    def entry_action(self, *args):
        self.realizar_busqueda()

    def alphabetical_search_action(self):
        self.realizar_busqueda()

    def search_action(self):
        self.realizar_busqueda()

    def table_action(self, event):
        self.registrar_venta(event)

    def render_view(self):
        super().render_base()

        self.main_container.place(
            relx=0.5, rely=0.535, relwidth=0.92, relheight=0.87, anchor="center"
        )

        # Barra superior del panel del carrito (resumen + botones)
        self.label_cart_summary.pack(side="left", padx=(4, 16))
        self.button_clear_cart.pack(side="right", padx=6)
        self.button_checkout_cart.pack(side="right", padx=6)
        self.cart_bar_frame.pack(side="top", fill="x")

        # Sub-widgets del listado desplegable del carrito (se muestra solo cuando hay ítems)
        self.cart_separator.pack(side="top", fill="x", pady=(6, 2))
        self.cart_header_frame.pack(side="top", fill="x")
        self.cart_scroll.pack(side="top", fill="x", expand=False)

        # Empacar el carrito abajo primero para que nunca se corte y la tabla use todo el resto
        self.cart_section.pack(side="bottom", fill="x", pady=(8, 0))
        self.table.pack(side="top", fill="both", expand=True)
        self.table.render()

    def realizar_busqueda(self, _varname=None, _index=None, _mode=None):
        term = self.table.get_search()
        if self.table.its_alphabetic_checked():
            self.controller.search_products_alphabetically(term)
        else:
            self.controller.search_products(term)

    def _on_entry_return(self, _event=None):
        term = self.table.get_search().strip()
        if not term:
            return
        if self.controller.try_open_by_exact_barcode(term):
            return
        self.table.grab_focus_cuadro()

    def _on_f2_checkout(self, _event=None):
        if self.controller.cart.has_items:
            self.controller.open_cart_checkout()

    def update_cart_summary(self, items_count: int, total_units: int, total_str: str):
        if items_count == 0:
            self.cart_summary_var.set("Carrito vacío — Enter en un producto registra venta rápida")
            self.button_checkout_cart.configure(state="disabled")
            self.button_clear_cart.configure(state="disabled")
        else:
            self.cart_summary_var.set(
                f"Carrito: {items_count} producto(s) ({total_units} u.) | Total: {total_str} — Enter añade al carrito"
            )
            self.button_checkout_cart.configure(state="normal")
            self.button_clear_cart.configure(state="normal")

    def render_cart_items(self, lines: list[CartLine]) -> None:
        """Renderiza cada artículo del carrito uno debajo de otro con nombre, precio unit., unidades, total y botón ✕."""
        for child in self.cart_scroll.winfo_children():
            child.destroy()

        if not lines:
            if self._cart_items_visible:
                self.cart_scroll.disable_scrolling()
                self.cart_items_container.pack_forget()
                self._cart_items_visible = False
            return

        for idx, line in enumerate(lines):
            row_frame = ttk.Frame(master=self.cart_scroll, padding=(4, 3))
            self._configure_cart_grid(row_frame)

            ttk.Label(
                row_frame,
                text=line.producto.nombre,
                font="Calibri 11 bold",
                anchor="w",
            ).grid(row=0, column=0, sticky="w", padx=(2, 8))

            ttk.Label(
                row_frame,
                text=str(line.producto.precio),
                font="Calibri 11",
                anchor="e",
            ).grid(row=0, column=1, sticky="e", padx=6)

            ttk.Label(
                row_frame,
                text=f"{line.cantidad} u.",
                font="Calibri 11",
                anchor="center",
            ).grid(row=0, column=2, sticky="ew", padx=6)

            ttk.Label(
                row_frame,
                text=str(line.subtotal_precio),
                font="Calibri 11 bold",
                anchor="e",
            ).grid(row=0, column=3, sticky="e", padx=6)

            product_id = line.producto.id_producto
            ttk.Button(
                row_frame,
                text="✕",
                bootstyle="danger",
                width=3,
                takefocus=False,
                command=lambda pid=product_id: self._remove_cart_item(pid),
            ).grid(row=0, column=4, sticky="e", padx=(4, 2))

            row_frame.pack(side="top", fill="x")
            if idx < len(lines) - 1:
                ttk.Separator(master=self.cart_scroll, orient="horizontal").pack(
                    side="top", fill="x", padx=4
                )

        # Altura cómoda con scroll automático a partir de ~4 artículos
        target_height = min(max(len(lines) * 40 + 8, 48), 165)
        self.cart_scroll.container.configure(height=target_height)

        if not self._cart_items_visible:
            self.cart_items_container.pack(side="top", fill="x")
            self._cart_items_visible = True

        self.after_idle(self._sync_cart_scroll)

    def _sync_cart_scroll(self) -> None:
        if not self.winfo_exists():
            return
        try:
            self.cart_scroll.update_idletasks()
            self.cart_scroll.yview_moveto(0.0)
        except Exception:
            pass

    def _remove_cart_item(self, product_id: int | None) -> None:
        if product_id is not None:
            self.controller.remove_item_from_cart(product_id)

    def focus_search_after_cart_add(self):
        self.table.str_buscado.set("")
        self.table.grab_focus()

    def registrar_venta(self, _event):
        valores = self.get_info_from_selected_item()
        if not valores:
            return
        product_id = valores[4]
        self.controller.open_sale_register_window(product_id)

    def get_info_from_selected_item(self):
        tuple_item = self.table.get_selected()
        if not tuple_item:
            return None
        item = tuple_item[0]
        if item:
            return self.table.get_item_data(item)
        return None

    def _cleanup_bindings(self, event=None) -> None:
        if event is not None and event.widget is not self:
            return
        try:
            self.cart_scroll.disable_scrolling()
        except Exception:
            pass
        try:
            self.parent.unbind("<Down>")
            self.parent.unbind("<Up>")
            self.parent.unbind("<F2>")
        except Exception:
            pass

    def volver_al_menu(self, _varname=None, _index=None, _mode=None):
        # Si hay una ventana popup hija enfocada (por ej. registrar venta / carrito), no interceptar Escape
        focused = self.parent.focus_get()
        if focused is not None and focused.winfo_toplevel() != self.parent:
            return None

        if self.controller.cart.has_items:
            confirm = messagebox.askyesno(
                "Carrito con productos",
                "Hay productos en el carrito. Si vuelve al menú principal, el carrito se vaciará.\n\n"
                "¿Desea salir de todos modos?",
                parent=self.parent,
            )
            if not confirm:
                return "break"
            self.controller.clear_cart()

        self._cleanup_bindings()
        super().volver_al_menu(_varname=_varname, _index=_index, _mode=_mode)
        return "break"
