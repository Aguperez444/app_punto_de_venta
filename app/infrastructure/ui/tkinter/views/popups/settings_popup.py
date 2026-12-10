from __future__ import annotations

from tkinter import filedialog, messagebox
import tkinter as tk
import ttkbootstrap as ttk

from app.domain.custom_errors import DomainValidationError
from app.infrastructure.database.legacy_importer import (
    get_target_db_counts,
    import_sqlite_to_target,
    inspect_sqlite_source,
)
from app.infrastructure.database.sqlalchemy.engine_factory import test_db_connection
from app.infrastructure.ui.tkinter.themes import (
    export_template_themes_file,
    get_available_themes,
    get_custom_themes_path,
    get_theme_colors,
    is_dark_theme,
    parse_ttkcreator_file,
    register_custom_themes,
    save_user_themes_to_file,
)
from app.infrastructure.ui.tkinter.views.abstract.base_window_abstract_class import (
    BaseProjectPopupWindow,
    _run_password_flow,
)
from app.infrastructure.ui.tkinter.views.windows.find_bdd_window import run_alembic_upgrade


class SettingsPopup(BaseProjectPopupWindow):
    """Popup de configuración accesible desde el menú principal (BDD + Seguridad + Apariencia)."""

    def __init__(self, parent, on_theme_change=None):
        # parent es MainMenuWindow (BaseProjectWindow); BaseProjectPopupWindow espera parent.parent
        # adaptamos soportando tanto MainMenuWindow como vistas ruteadas
        self._main_window = parent if hasattr(parent, "style") else parent.parent
        self._on_theme_change = on_theme_change
        ttk.Toplevel.__init__(self, self._main_window)
        self.parent = self._main_window
        self.container = getattr(self._main_window, "container", None)
        self.auth_service = self._main_window.auth_service
        self.config = (
            self.container.config
            if self.container is not None
            else self._main_window.init_controller.config_pointer
        )

        self.title("Configuración del Sistema")
        self.minsize(860, 520)
        self.bind("<Escape>", lambda _e: self.destroy())
        self.focus_set()

        self.db_url_var = ttk.StringVar(value=self.config.get_ruta_bdd())
        self.db_status_var = ttk.StringVar(value="")

        self.current_pwd_var = ttk.StringVar(value="")
        self.new_pwd_var = ttk.StringVar(value="")
        self.confirm_pwd_var = ttk.StringVar(value="")

        self.selected_theme_var = ttk.StringVar(value=self._main_window.theme)
        self.theme_status_var = ttk.StringVar(value="")
        self._swatch_labels: dict[str, tk.Label] = {}

        self._build_ui()
        self.update_idletasks()
        from app.infrastructure.ui.tkinter.controllers.common.common_window_innit_controller import (
            CommonWindowInitController,
        )

        final_w = max(self.winfo_reqwidth() + 48, 880)
        final_h = max(self.winfo_reqheight() + 24, 540)
        CommonWindowInitController.center_window_on_parent(
            self, self._main_window, final_w, final_h
        )

    def _build_ui(self) -> None:
        ttk.Label(self, text="Configuración", font="Arial 18 bold").pack(pady=(14, 6))

        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=20, pady=8)

        # --- Tab Base de Datos ---
        db_tab = ttk.Frame(notebook, padding=16)
        notebook.add(db_tab, text="Base de Datos")

        ttk.Label(
            db_tab,
            text="URL de conexión SQLAlchemy (PostgreSQL o SQLite):",
            font="Arial 11 bold",
        ).pack(anchor="w", pady=(0, 6))

        url_frame = ttk.Frame(db_tab)
        url_frame.pack(fill="x", pady=4)
        ttk.Entry(url_frame, textvariable=self.db_url_var).pack(
            side="left", fill="x", expand=True, padx=(0, 8)
        )
        ttk.Button(
            url_frame, text="Archivo SQLite...", bootstyle="secondary", command=self._browse_sqlite
        ).pack(side="right")

        ttk.Label(
            db_tab,
            text="Ejemplo PostgreSQL: postgresql+psycopg://usuario:clave@127.0.0.1:5432/farmacia",
            font="Arial 9 italic",
        ).pack(anchor="w", pady=(2, 10))

        db_btns = ttk.Frame(db_tab)
        db_btns.pack(pady=8)
        ttk.Button(
            db_btns, text="Probar conexión", bootstyle="info", width=18, command=self._test_connection
        ).grid(row=0, column=0, padx=6)
        ttk.Button(
            db_btns,
            text="Aplicar migraciones",
            bootstyle="warning",
            width=18,
            command=self._run_migrations,
        ).grid(row=0, column=1, padx=6)
        ttk.Button(
            db_btns, text="Guardar URL", bootstyle="success", width=16, command=self._save_db_url
        ).grid(row=0, column=2, padx=6)

        ttk.Label(
            db_tab, textvariable=self.db_status_var, font="Arial 10 italic", wraplength=760
        ).pack(pady=6)

        # Sección: Importar BDD Legacy (SQLite .db -> PostgreSQL / SQLite destino)
        ttk.Separator(db_tab, orient="horizontal").pack(fill="x", pady=(8, 10))
        legacy_frame = ttk.Labelframe(
            db_tab,
            text=" Migración desde base de datos anterior (SQLite .db) ",
            padding=12,
        )
        legacy_frame.pack(fill="x", pady=(0, 6))
        ttk.Label(
            legacy_frame,
            text=(
                "Importa todos los productos (incluyendo stock negativo) y el historial de ventas "
                "desde un archivo SQLite anterior (ej. productos_2027.db) hacia la URL configurada arriba."
            ),
            font="Arial 9 italic",
            wraplength=740,
            justify="left",
        ).pack(anchor="w", pady=(0, 8))
        ttk.Button(
            legacy_frame,
            text="Importar desde archivo .db (legacy)...",
            bootstyle="primary",
            command=self._start_legacy_import,
        ).pack(anchor="w")

        # --- Tab Seguridad / Contraseña ---
        sec_tab = ttk.Frame(notebook, padding=16)
        notebook.add(sec_tab, text="Seguridad")

        is_configured = self.auth_service.is_password_configured()
        row = 0
        if is_configured:
            ttk.Label(sec_tab, text="Contraseña actual:", width=20, anchor="e").grid(
                row=row, column=0, padx=(0, 8), pady=6, sticky="e"
            )
            ttk.Entry(sec_tab, textvariable=self.current_pwd_var, show="*", width=28).grid(
                row=row, column=1, pady=6, sticky="w"
            )
            row += 1

        ttk.Label(sec_tab, text="Nueva contraseña:", width=20, anchor="e").grid(
            row=row, column=0, padx=(0, 8), pady=6, sticky="e"
        )
        ttk.Entry(sec_tab, textvariable=self.new_pwd_var, show="*", width=28).grid(
            row=row, column=1, pady=6, sticky="w"
        )
        row += 1

        ttk.Label(sec_tab, text="Confirmar contraseña:", width=20, anchor="e").grid(
            row=row, column=0, padx=(0, 8), pady=6, sticky="e"
        )
        ttk.Entry(sec_tab, textvariable=self.confirm_pwd_var, show="*", width=28).grid(
            row=row, column=1, pady=6, sticky="w"
        )
        row += 1

        ttk.Button(
            sec_tab,
            text="Guardar contraseña",
            bootstyle="success",
            width=22,
            command=self._save_password,
        ).grid(row=row, column=0, columnspan=2, pady=14)

        # --- Tab Apariencia / Paletas de colores ---
        theme_tab = ttk.Frame(notebook, padding=16)
        notebook.add(theme_tab, text="Apariencia")

        ttk.Label(
            theme_tab,
            text="Tema visual y paleta de colores:",
            font="Arial 11 bold",
        ).pack(anchor="w", pady=(0, 8))

        picker_frame = ttk.Frame(theme_tab)
        picker_frame.pack(fill="x", pady=4)

        ttk.Label(picker_frame, text="Tema:", width=8).pack(side="left")
        config_dir = self.config.ruta_documents_catalogo
        register_custom_themes(self._main_window.style, config_dir)
        available_themes = get_available_themes(self._main_window.style, config_dir)
        self.theme_combo = ttk.Combobox(
            picker_frame,
            textvariable=self.selected_theme_var,
            values=available_themes,
            state="readonly",
            width=28,
        )
        self.theme_combo.pack(side="left", padx=(0, 10))
        self.theme_combo.bind("<<ComboboxSelected>>", lambda _e: self._update_palette_preview())

        ttk.Button(
            picker_frame,
            text="Aplicar y guardar tema",
            bootstyle="success",
            command=self._apply_selected_theme,
        ).pack(side="left")

        preview_frame = ttk.Labelframe(theme_tab, text=" Vista previa de paleta ", padding=10)
        preview_frame.pack(fill="x", pady=(12, 8))

        swatch_keys = [
            ("primary", "Primario"),
            ("secondary", "Secundario"),
            ("success", "Éxito"),
            ("info", "Info"),
            ("warning", "Alerta"),
            ("danger", "Peligro"),
            ("bg", "Fondo"),
            ("fg", "Texto"),
        ]
        for idx, (key, caption) in enumerate(swatch_keys):
            lbl = tk.Label(
                preview_frame,
                text=caption,
                width=10,
                pady=6,
                relief="groove",
                font=("Arial", 9, "bold"),
            )
            lbl.grid(row=0, column=idx, padx=3, pady=2)
            self._swatch_labels[key] = lbl

        self._update_palette_preview()

        custom_hint = (
            "Paletas propias: puede diseñar temas visualmente ejecutando 'python -m ttkcreator' "
            "e importar el archivo exportado (.json, user.py o *_theme.py), o editar directamente "
            f"{get_custom_themes_path(config_dir)}."
        )
        ttk.Label(
            theme_tab,
            text=custom_hint,
            font="Arial 9 italic",
            wraplength=780,
            justify="left",
        ).pack(anchor="w", pady=(8, 8))

        custom_btns = ttk.Frame(theme_tab)
        custom_btns.pack(anchor="w", pady=4)
        ttk.Button(
            custom_btns,
            text="Importar tema (ttkcreator .json / .py)",
            bootstyle="info",
            command=self._import_custom_theme,
        ).pack(side="left", padx=(0, 10))
        ttk.Button(
            custom_btns,
            text="Crear plantilla custom_themes.json",
            bootstyle="secondary",
            command=self._export_theme_template,
        ).pack(side="left")

        ttk.Label(
            theme_tab,
            textvariable=self.theme_status_var,
            font="Arial 10 italic",
            wraplength=780,
        ).pack(anchor="w", pady=(8, 0))

        ttk.Button(self, text="Cerrar", bootstyle="secondary", width=16, command=self.destroy).pack(
            pady=(4, 14)
        )

    def _browse_sqlite(self):
        selected = filedialog.askopenfilename(
            parent=self,
            title="Seleccionar base de datos SQLite",
            filetypes=[("SQLite DB", "*.db *.sqlite *.sqlite3"), ("Todos los archivos", "*.*")],
        )
        if selected:
            self.db_url_var.set(f"sqlite:///{selected}")

    def _test_connection(self):
        url = self.db_url_var.get().strip()
        ok, msg = test_db_connection(url)
        self.db_status_var.set(msg)
        if ok:
            messagebox.showinfo("Conexión exitosa", msg, parent=self)
        else:
            messagebox.showerror("Error de conexión", msg, parent=self)

    def _run_migrations(self):
        url = self.db_url_var.get().strip()
        ok, msg = run_alembic_upgrade(url)
        self.db_status_var.set(msg)
        if ok:
            messagebox.showinfo("Migraciones", msg, parent=self)
        else:
            messagebox.showerror("Error en migraciones", msg, parent=self)

    def _save_db_url(self):
        url = self.db_url_var.get().strip()
        if not url:
            messagebox.showerror("Error", "La URL de conexión no puede estar vacía.", parent=self)
            return
        if self.container is not None:
            self.container.reload_database(url)
        else:
            self.config.set_new_bbd_route_in_config(url)
        self.db_status_var.set("URL guardada y conexión recargada.")
        messagebox.showinfo("Guardado", "Conexión actualizada correctamente.", parent=self)

    def _start_legacy_import(self) -> None:
        if self.auth_service.is_password_configured():
            _run_password_flow(self, self.auth_service, self._run_legacy_import_wizard)
        else:
            self._run_legacy_import_wizard()

    def _run_legacy_import_wizard(self) -> None:
        target_url = self.db_url_var.get().strip()
        if not target_url:
            messagebox.showerror(
                "Error",
                "Primero ingrese y pruebe la URL de conexión de la base de datos destino (PostgreSQL).",
                parent=self,
            )
            return

        selected_file = filedialog.askopenfilename(
            parent=self,
            title="Seleccionar base de datos SQLite anterior (ej. productos_2027.db)",
            filetypes=[("SQLite DB", "*.db *.sqlite *.sqlite3"), ("Todos los archivos", "*.*")],
        )
        if not selected_file:
            return

        try:
            self.db_status_var.set("Analizando archivo SQLite origen y conexión destino...")
            self.update_idletasks()
            info = inspect_sqlite_source(selected_file)
            ok_conn, conn_msg = test_db_connection(target_url)
            if not ok_conn:
                self.db_status_var.set(f"Error de conexión destino: {conn_msg}")
                messagebox.showerror("Error de conexión destino", conn_msg, parent=self)
                return
            existing_prods, existing_ventas = get_target_db_counts(target_url)
        except Exception as exc:
            self.db_status_var.set(f"Error al analizar origen/destino: {exc}")
            messagebox.showerror("Error al preparar importación", str(exc), parent=self)
            return

        schema_label = (
            "SQLite Legacy v1 (Productos + Ventas simples)"
            if info.schema_type == "legacy_v1"
            else "SQLite v2 (Productos + Ventas + Detalle_venta)"
        )
        warnings_block = (
            ("\n\nNotas:\n- " + "\n- ".join(info.warnings)) if info.warnings else ""
        )

        replace_existing = False
        if existing_prods > 0 or existing_ventas > 0:
            confirm = messagebox.askyesno(
                "Destino con datos existentes — Confirmar reemplazo",
                f"Archivo origen: {selected_file}\n"
                f"Formato: {schema_label}\n"
                f"A importar: {info.productos_count} productos y {info.ventas_count} ventas."
                f"{warnings_block}\n\n"
                f"ATENCIÓN: La base de datos destino YA contiene {existing_prods} producto(s) "
                f"y {existing_ventas} venta(s).\n\n"
                "¿Desea REEMPLAZAR todos los datos del destino con el archivo seleccionado?\n"
                "(La operación es atómica: si ocurre algún error no se pierden datos.)",
                parent=self,
            )
            if not confirm:
                self.db_status_var.set("Importación cancelada por el usuario.")
                return
            replace_existing = True
        else:
            confirm = messagebox.askyesno(
                "Confirmar importación de datos",
                f"Archivo origen: {selected_file}\n"
                f"Formato: {schema_label}\n"
                f"A importar: {info.productos_count} productos y {info.ventas_count} ventas."
                f"{warnings_block}\n\n"
                "La base de datos destino está vacía. ¿Desea iniciar la importación ahora?",
                parent=self,
            )
            if not confirm:
                self.db_status_var.set("Importación cancelada por el usuario.")
                return

        try:
            self.db_status_var.set("Importando productos y ventas... por favor aguarde.")
            self.update_idletasks()
            result = import_sqlite_to_target(
                selected_file,
                target_url,
                replace_existing=replace_existing,
            )
            if self.container is not None:
                self.container.reload_database(target_url)
            else:
                self.config.set_new_bbd_route_in_config(target_url)
            summary = (
                f"Importación completada: {result.productos_imported} productos, "
                f"{result.ventas_imported} ventas y {result.detalles_imported} detalles."
            )
            self.db_status_var.set(summary)
            messagebox.showinfo(
                "Importación exitosa",
                f"{summary}\n\n"
                "Las secuencias de PostgreSQL fueron sincronizadas y la conexión fue recargada.",
                parent=self,
            )
        except Exception as exc:
            self.db_status_var.set(f"Error durante la importación: {exc}")
            messagebox.showerror("Error durante la importación", str(exc), parent=self)

    def _save_password(self):
        new_pwd = self.new_pwd_var.get()
        confirm_pwd = self.confirm_pwd_var.get()
        if new_pwd != confirm_pwd:
            messagebox.showerror("Error", "Las contraseñas nuevas no coinciden.", parent=self)
            return
        try:
            if self.auth_service.is_password_configured():
                self.auth_service.change_password(self.current_pwd_var.get(), new_pwd)
            else:
                self.auth_service.set_password(new_pwd)
            messagebox.showinfo("Seguridad", "Contraseña actualizada correctamente.", parent=self)
            self.current_pwd_var.set("")
            self.new_pwd_var.set("")
            self.confirm_pwd_var.set("")
        except DomainValidationError as exc:
            messagebox.showerror("Error", str(exc), parent=self)

    @staticmethod
    def _contrast_fg(hex_color: str) -> str:
        raw = hex_color.lstrip("#")
        if len(raw) == 3:
            raw = "".join(ch * 2 for ch in raw)
        if len(raw) != 6:
            return "#ffffff"
        try:
            r, g, b = int(raw[0:2], 16), int(raw[2:4], 16), int(raw[4:6], 16)
            luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
            return "#000000" if luminance > 0.58 else "#ffffff"
        except ValueError:
            return "#ffffff"

    def _update_palette_preview(self) -> None:
        theme_name = self.selected_theme_var.get()
        config_dir = self.config.ruta_documents_catalogo
        colors = get_theme_colors(theme_name, style=self._main_window.style, config_dir=config_dir)
        for key, lbl in self._swatch_labels.items():
            bg_hex = colors.get(key, "#cccccc")
            try:
                lbl.configure(bg=bg_hex, fg=self._contrast_fg(bg_hex))
            except Exception:
                pass
        mode_str = (
            "oscuro"
            if is_dark_theme(theme_name, style=self._main_window.style, config_dir=config_dir)
            else "claro"
        )
        self.theme_status_var.set(f"Tema seleccionado: {theme_name} (modo {mode_str}).")

    def _apply_selected_theme(self) -> None:
        chosen = self.selected_theme_var.get().strip()
        if not chosen:
            return
        applied = self._main_window.apply_theme(chosen, persist=True)
        self.selected_theme_var.set(applied)
        self._update_palette_preview()
        if callable(self._on_theme_change):
            self._on_theme_change()
        self.theme_status_var.set(f"Tema '{applied}' aplicado y guardado correctamente.")

    def _import_custom_theme(self) -> None:
        selected_file = filedialog.askopenfilename(
            parent=self,
            title="Importar tema desde ttkcreator o JSON",
            filetypes=[
                ("Temas ttkcreator / JSON", "*.json *.py"),
                ("JSON", "*.json"),
                ("Python (user.py / *_theme.py)", "*.py"),
                ("Todos los archivos", "*.*"),
            ],
        )
        if not selected_file:
            return
        try:
            imported = parse_ttkcreator_file(selected_file)
            config_dir = self.config.ruta_documents_catalogo
            target_path = get_custom_themes_path(config_dir)
            save_user_themes_to_file(target_path, imported)
            register_custom_themes(self._main_window.style, config_dir)

            available = get_available_themes(self._main_window.style, config_dir)
            self.theme_combo.configure(values=available)
            first_imported = next(iter(imported.keys()))
            self.selected_theme_var.set(first_imported)
            self._apply_selected_theme()
            names = ", ".join(imported.keys())
            messagebox.showinfo(
                "Tema importado",
                f"Se importó correctamente: {names}.\nGuardado en:\n{target_path}",
                parent=self,
            )
        except Exception as exc:
            messagebox.showerror("Error al importar tema", str(exc), parent=self)

    def _export_theme_template(self) -> None:
        try:
            config_dir = self.config.ruta_documents_catalogo
            out_path = export_template_themes_file(config_dir)
            self.theme_status_var.set(f"Plantilla creada en: {out_path}")
            messagebox.showinfo(
                "Plantilla generada",
                f"Se guardó la plantilla editable en:\n{out_path}\n\n"
                "Puede editar los colores hexadecimales o agregar nuevos temas y luego seleccionarlos aquí.",
                parent=self,
            )
        except Exception as exc:
            messagebox.showerror("Error", f"No se pudo crear la plantilla: {exc}", parent=self)
