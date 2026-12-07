from __future__ import annotations

from typing import TYPE_CHECKING
import ttkbootstrap as ttk

from app.infrastructure.ui.tkinter.views.abstract.base_window_abstract_class import (
    BaseProjectPopupWindow,
)

if TYPE_CHECKING:
    from app.infrastructure.ui.tkinter.controllers.confirm_action.update_all_prices_controller import (
        UpdateAllPricesController,
    )


class UpdateAllPricesPopup(BaseProjectPopupWindow):
    def __init__(self, parent_window, controller: UpdateAllPricesController):
        super().__init__(parent_window, width=590, height=275)
        self.controller = controller

        self.title("Confirmar Actualización de precios")
        self.minsize(540, 245)
        self.resizable(False, False)
        self.center_on_parent(590, 275)

        self.focus_set()
        self.grab_set()

        self.content_frame = ttk.Frame(master=self, padding=(24, 20))
        self.buttons_frame = ttk.Frame(master=self.content_frame)

        if hasattr(parent_window, "get_bulk_confirmation_context"):
            pct_display, count, filter_desc, is_filtered = (
                parent_window.get_bulk_confirmation_context()
            )
        else:
            pct_display = parent_window.porcentaje_var.get()
            count, filter_desc, is_filtered = 0, "", False

        if is_filtered:
            title_text = (
                f"¿Está seguro que desea aplicar un %{pct_display} a los "
                f"{count} producto(s) del filtro actual?"
            )
            subtitle_text = (
                f"Filtro activo: {filter_desc}.\n"
                "Solo se modificarán los productos filtrados; el resto del catálogo permanecerá intacto."
            )
        else:
            count_suffix = f" ({count} prod.)" if count > 0 else ""
            title_text = (
                f"¿Está seguro que desea aplicar un %{pct_display} a TODOS los productos{count_suffix}?"
            )
            subtitle_text = (
                "No hay filtro activo: esto actualizará el precio de todos los productos activos "
                "de la base de datos."
            )

        self.label_alerta = ttk.Label(
            master=self.content_frame,
            text=title_text,
            font="Arial 14 bold",
            wraplength=530,
            justify="center",
        )
        self.sub_label_alerta = ttk.Label(
            master=self.content_frame,
            text=subtitle_text,
            font="Arial 11 italic",
            wraplength=520,
            justify="center",
        )
        self.button_confirm = ttk.Button(
            master=self.buttons_frame,
            text="Aceptar",
            bootstyle="warning",
            width=15,
            command=self.aceptar,
        )
        self.button_cancel = ttk.Button(
            master=self.buttons_frame,
            text="Cancelar",
            bootstyle="danger",
            width=15,
            command=self.cancelar,
        )

    def confirm_action(self, _varname=None, _index=None, _mode=None):
        self.aceptar()

    def aceptar(self):
        self.controller.confirmar_cambios()

    def cancelar(self):
        self.controller.cancelar_cambios()

    def render_view(self):
        self.content_frame.pack(fill="both", expand=True)
        self.label_alerta.pack(pady=(6, 10))
        self.sub_label_alerta.pack(pady=(0, 18))
        self.button_cancel.grid(row=0, column=0, padx=12)
        self.button_confirm.grid(row=0, column=1, padx=12)
        self.buttons_frame.pack(pady=(4, 6))
        self.update_idletasks()
        self.center_on_parent(590, max(self.winfo_reqheight() + 14, 255))
