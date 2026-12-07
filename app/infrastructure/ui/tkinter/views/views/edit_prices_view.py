from __future__ import annotations

from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
import ttkbootstrap as ttk

from app.application.ports.producto_repository import ProductFilter
from app.domain.models.precio import Precio
from app.infrastructure.ui.tkinter.controllers.actions.edit_prices_controller import (
    EditPricesController,
)
from app.infrastructure.ui.tkinter.custom_widgets.search_table import (
    IHasTable,
    MixinTableNavigation,
    SearchTable,
)
from app.infrastructure.ui.tkinter.views.abstract.base_window_abstract_class import BaseProjectView

PRICE_DATE_FILTER_OPTIONS: list[tuple[str, str, int | None]] = [
    ("Sin filtro (todos los productos)", "all", None),
    ("Sin modificar hace > 30 días", "days", 30),
    ("Sin modificar hace > 60 días", "days", 60),
    ("Sin modificar hace > 90 días", "days", 90),
    ("Sin modificar hace > 180 días", "days", 180),
    ("Solo sin fecha registrada (legacy)", "only_null", None),
    ("Anteriores a una fecha específica...", "custom_date", None),
]


class EditPricesView(BaseProjectView, IHasTable, MixinTableNavigation):
    _DATE_FORMAT = "%d/%m/%Y"

    def __init__(self, parent):
        super().__init__(parent)
        MixinTableNavigation.__init__(self)

        self.actual_focus = 0
        self._current_filtered_count = 0
        self.controller = EditPricesController(self)

        self.porcentaje_var = ttk.StringVar(value="1")
        self.custom_porcentaje_var = ttk.StringVar(value="")
        self.preview_var = ttk.StringVar(value="")

        self.date_filter_var = ttk.StringVar(value=PRICE_DATE_FILTER_OPTIONS[0][0])
        self.include_null_var = ttk.BooleanVar(value=True)
        default_cutoff = (datetime.now() - timedelta(days=30)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        self.custom_date_var = ttk.StringVar(value=default_cutoff.strftime(self._DATE_FORMAT))

        self.porcentajes = [
            "0,1", "0,2", "0,5", "1", "1,2", "1,5", "1,9", "2", "2,2", "2,4", "2,5",
            "3", "5", "7", "10", "15", "20", "25", "50", "75", "100", "-50", "Personalizado",
        ]

        # Contenedor principal debajo de Volver al menú / Modo claro-oscuro
        self.main_container = ttk.Frame(master=self)

        # --- Panel superior: Filtro por fecha de última modificación + Aumento masivo ---
        self.controls_panel = ttk.Labelframe(
            master=self.main_container,
            text=" Filtro por fecha de modificación de precio y actualización masiva ",
            padding=(12, 8),
        )

        # Fila 1: Filtro por fecha
        self.filter_row = ttk.Frame(master=self.controls_panel)
        ttk.Label(
            master=self.filter_row,
            text="Última modif. precio:",
            font="Calibri 11 bold",
        ).pack(side="left", padx=(0, 6))

        self.date_filter_combo = ttk.Combobox(
            master=self.filter_row,
            textvariable=self.date_filter_var,
            values=[opt[0] for opt in PRICE_DATE_FILTER_OPTIONS],
            state="readonly",
            width=33,
        )
        self.date_filter_combo.pack(side="left", padx=(0, 10))
        self.date_filter_combo.bind("<<ComboboxSelected>>", self._on_date_filter_changed)

        # Selector de fecha personalizada (visible solo en modo "Anteriores a una fecha específica...")
        self.custom_date_frame = ttk.Frame(master=self.filter_row)
        self.custom_date_entry = ttk.DateEntry(
            self.custom_date_frame,
            dateformat=self._DATE_FORMAT,
            startdate=default_cutoff.date(),
            width=11,
        )
        self.custom_date_entry.entry.configure(textvariable=self.custom_date_var)
        self.custom_date_var.set(default_cutoff.strftime(self._DATE_FORMAT))
        self.custom_date_entry.pack(side="left", padx=(0, 6))
        ttk.Button(
            master=self.custom_date_frame,
            text="Aplicar fecha",
            bootstyle="info",
            command=self.toggle_alphabetic_search,
        ).pack(side="left", padx=(0, 10))

        self.check_include_null = ttk.Checkbutton(
            master=self.filter_row,
            text="Incluir sin fecha (legacy)",
            variable=self.include_null_var,
            command=self.toggle_alphabetic_search,
        )

        # Fila 2: Porcentaje + preview + botón masivo sobre el filtro actual
        self.increment_row = ttk.Frame(master=self.controls_panel)
        ttk.Label(
            master=self.increment_row,
            text="Porcentaje:",
            font="Calibri 11 bold",
        ).pack(side="left", padx=(0, 6))

        self.porcentaje_combobox = ttk.Combobox(
            master=self.increment_row,
            textvariable=self.porcentaje_var,
            values=self.porcentajes,
            width=13,
            state="readonly",
        )
        self.porcentaje_combobox.set(self.porcentajes[3])
        self.porcentaje_combobox.pack(side="left", padx=(0, 6))

        self.custom_percent_entry = ttk.Entry(
            master=self.increment_row,
            textvariable=self.custom_porcentaje_var,
            width=8,
        )

        self.preview_label = ttk.Label(
            master=self.increment_row,
            textvariable=self.preview_var,
            font="Arial 10 italic",
        )
        self.preview_label.pack(side="left", padx=(10, 10))

        self.button_increment = ttk.Button(
            master=self.increment_row,
            text="Aplicar %1 a todos los precios",
            bootstyle="warning",
            command=self.increment_all,
        )
        self.button_increment.pack(side="right")

        self._table = SearchTable(
            self.main_container,
            self.resolution_str,
            self.resolution,
            "Actualización de precios",
            handler=self,
            show_price_date=True,
        )

        self.bind("<Configure>", self.table.adjust_size)
        self.porcentaje_var.trace_add("write", self.actualizar_valor)
        self.custom_porcentaje_var.trace_add("write", self.actualizar_valor)
        self.custom_date_var.trace_add("write", self._on_custom_date_typed)

        self.bind("<Escape>", self.volver_al_menu)
        self.parent.bind("<Down>", self.change_focus_down)
        self.parent.bind("<Up>", self._on_up_press)

        self.actualizar_valor()
        self.controller.finished_init()

    @property
    def table(self) -> SearchTable:
        return self._table

    def table_action(self, event):
        self.edit_selected(event)

    def entry_action(self, *args):
        self.toggle_alphabetic_search()

    def search_action(self):
        self.realizar_busqueda()

    def alphabetical_search_action(self):
        self.realizar_busqueda_alfabetica()

    def render_view(self):
        super().render_base()

        self.main_container.place(
            relx=0.5, rely=0.535, relwidth=0.94, relheight=0.87, anchor="center"
        )

        self.filter_row.pack(side="top", fill="x", pady=(0, 8))
        self.increment_row.pack(side="top", fill="x")
        self.controls_panel.pack(side="top", fill="x", pady=(0, 8))

        self.table.pack(side="top", fill="both", expand=True)
        self.table.render()

        self._sync_date_filter_widgets()
        self.toggle_alphabetic_search()

    def _get_date_filter_mode(self) -> tuple[str, int | None]:
        selected = self.date_filter_var.get()
        for label, mode, days in PRICE_DATE_FILTER_OPTIONS:
            if label == selected:
                return mode, days
        return "all", None

    def _sync_date_filter_widgets(self) -> None:
        mode, _days = self._get_date_filter_mode()
        if mode == "custom_date":
            self.custom_date_frame.pack(side="left")
        else:
            self.custom_date_frame.pack_forget()

        if mode in ("days", "custom_date"):
            self.check_include_null.pack(side="left")
        else:
            self.check_include_null.pack_forget()

    def _on_date_filter_changed(self, _event=None) -> None:
        self._sync_date_filter_widgets()
        self.toggle_alphabetic_search()

    def _on_custom_date_typed(self, *_args) -> None:
        mode, _ = self._get_date_filter_mode()
        if mode != "custom_date":
            return
        raw = self.custom_date_var.get().strip()
        try:
            datetime.strptime(raw, self._DATE_FORMAT)
        except ValueError:
            return
        self.toggle_alphabetic_search()

    def build_current_filter(self, *, alphabetical: bool | None = None) -> ProductFilter:
        """Construye el `ProductFilter` exacto que refleja búsqueda + filtro de fecha actuales."""
        search_text = self.table.get_search().strip()
        is_alpha = (
            alphabetical if alphabetical is not None else self.table.its_alphabetic_checked()
        )
        mode, days = self._get_date_filter_mode()

        price_before: datetime | None = None
        only_null = False
        include_null = self.include_null_var.get()

        if mode == "days" and days is not None:
            price_before = datetime.now() - timedelta(days=days)
        elif mode == "only_null":
            only_null = True
        elif mode == "custom_date":
            raw = self.custom_date_var.get().strip()
            try:
                parsed = datetime.strptime(raw, self._DATE_FORMAT)
                # "Anteriores a DD/MM/AAAA" -> cualquier fecha previa a ese día a las 00:00
                price_before = parsed.replace(hour=0, minute=0, second=0, microsecond=0)
            except ValueError:
                price_before = None

        return ProductFilter(
            search=search_text or None,
            alphabetical=is_alpha,
            price_updated_before=price_before,
            include_null_price_date=include_null,
            only_null_price_date=only_null,
        )

    def is_any_filter_active(self) -> bool:
        mode, _ = self._get_date_filter_mode()
        return mode != "all" or bool(self.table.get_search().strip())

    def get_bulk_confirmation_context(self) -> tuple[str, int, str, bool]:
        """Devuelve (pct_display, cantidad_afectada, descripcion_filtro, hay_filtro_activo)."""
        pct_display = self.get_effective_percentage_str()
        mode, _ = self._get_date_filter_mode()
        parts: list[str] = []
        if mode == "custom_date":
            parts.append(f"Anteriores al {self.custom_date_var.get().strip()}")
            if self.include_null_var.get():
                parts.append("incluye sin fecha")
        elif mode == "days":
            parts.append(self.date_filter_var.get())
            if self.include_null_var.get():
                parts.append("incluye sin fecha")
        elif mode == "only_null":
            parts.append("Solo sin fecha registrada (legacy)")

        search_text = self.table.get_search().strip()
        if search_text:
            parts.append(f'búsqueda: "{search_text}"')

        desc = " · ".join(parts) if parts else "Sin filtro (todos los productos activos)"
        return pct_display, self._current_filtered_count, desc, bool(parts)

    def edit_selected(self, _event):
        mod_ids = []
        tuple_items = self.table.get_selected()
        for item in tuple_items:
            try:
                mod_ids.append(int(item))
            except ValueError:
                valores = self.table.get_item_data(item)
                if valores:
                    mod_ids.append(int(valores[-1]))

        if mod_ids:
            self.controller.open_individual_edit_price_window(mod_ids)

    def get_effective_percentage_str(self) -> str:
        selected = self.porcentaje_var.get()
        if selected == "Personalizado":
            return self.custom_porcentaje_var.get().strip().replace(",", ".")
        return selected.strip().replace(",", ".")

    def _update_bulk_button_label(self) -> None:
        raw_pct = self.get_effective_percentage_str()
        display_pct = raw_pct if raw_pct else "..."
        count = self._current_filtered_count
        if self.is_any_filter_active():
            self.button_increment.configure(
                text=f"Aplicar %{display_pct} a los {count} filtrados",
                state="normal" if count > 0 else "disabled",
            )
        else:
            self.button_increment.configure(
                text=f"Aplicar %{display_pct} a todos ({count} prod.)",
                state="normal" if count > 0 else "disabled",
            )

    def actualizar_valor(self, *_args):
        is_custom = self.porcentaje_var.get() == "Personalizado"
        if is_custom:
            self.custom_percent_entry.pack(
                side="left", padx=(0, 6), after=self.porcentaje_combobox
            )
            self.custom_percent_entry.focus_set()
        else:
            self.custom_percent_entry.pack_forget()

        raw_pct = self.get_effective_percentage_str()
        self._update_bulk_button_label()

        try:
            pct = Decimal(raw_pct)
            if pct <= Decimal("-100"):
                self.preview_var.set("Porcentaje inválido (debe ser > -100%)")
            else:
                ejemplo = Precio(Decimal("1000.00")).aplicar_porcentaje(pct)
                self.preview_var.set(f"Ej: $1.000,00 → {ejemplo}")
        except (InvalidOperation, ValueError):
            self.preview_var.set("Ingrese un porcentaje numérico (ej: 12,5 o -15)")

    def toggle_alphabetic_search(self):
        if self.table.its_alphabetic_checked():
            self.realizar_busqueda_alfabetica()
        else:
            self.realizar_busqueda()

    def realizar_busqueda(self, _varname=None, _index=None, _mode=None):
        filtro = self.build_current_filter(alphabetical=False)
        self._current_filtered_count = self.controller.load_products(filtro)
        self._update_bulk_button_label()

    def realizar_busqueda_alfabetica(self):
        filtro = self.build_current_filter(alphabetical=True)
        self._current_filtered_count = self.controller.load_products(filtro)
        self._update_bulk_button_label()

    def increment_all(self):
        mode, _ = self._get_date_filter_mode()
        if mode == "custom_date":
            raw_dt = self.custom_date_var.get().strip()
            try:
                datetime.strptime(raw_dt, self._DATE_FORMAT)
            except ValueError:
                self.show_error("Ingrese una fecha válida con formato DD/MM/AAAA.")
                return

        if self._current_filtered_count <= 0:
            self.show_error("No hay productos que coincidan con el filtro actual.")
            return

        raw_pct = self.get_effective_percentage_str()
        try:
            pct = Decimal(raw_pct)
            if pct <= Decimal("-100"):
                raise ValueError
        except (InvalidOperation, ValueError):
            self.show_error("Ingrese un porcentaje numérico válido mayor a -100%.")
            return
        self.controller.open_update_all_prices_window()

    def confirmar_cambios(self):
        porcentaje_elegido = self.get_effective_percentage_str()
        filtro = self.build_current_filter()
        self.controller.update_prices_by_filter(filtro, porcentaje_elegido)

    def cambios_realizados(self, percentage, updated_count: int | None = None):
        if updated_count is not None:
            self.show_message(
                f"Se actualizaron correctamente {updated_count} producto(s) en un %{percentage}."
            )
        else:
            self.show_message(f"Se han actualizado correctamente los precios en un %{percentage}")
        self.toggle_alphabetic_search()

    def volver_al_menu(self, _varname=None, _index=None, _mode=None):
        self.parent.bind("<Down>", self.clear_event)
        self.parent.bind("<Up>", self.clear_event)
        super().volver_al_menu(_varname=_varname, _index=_index, _mode=_mode)
