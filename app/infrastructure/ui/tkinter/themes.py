from __future__ import annotations

import ast
import json
import logging
import os
from pathlib import Path
from typing import Any

from ttkbootstrap.style import ThemeDefinition
from ttkbootstrap.themes.standard import STANDARD_THEMES

logger = logging.getLogger(__name__)

CUSTOM_THEMES_FILENAME = "custom_themes.json"
DEFAULT_LIGHT_THEME = "journal_1"
DEFAULT_DARK_THEME = "darkly_1"

REQUIRED_COLOR_KEYS: tuple[str, ...] = (
    "primary",
    "secondary",
    "success",
    "info",
    "warning",
    "danger",
    "light",
    "dark",
    "bg",
    "fg",
    "selectbg",
    "selectfg",
    "border",
    "inputfg",
    "inputbg",
    "active",
)

# Paletas personalizadas propias del proyecto (compatibles con PyInstaller .exe y ttkcreator)
BUILTIN_CUSTOM_THEMES: dict[str, dict[str, Any]] = {
    "journal_1": {
        "type": "light",
        "colors": {
            "primary": "#eb718c",
            "secondary": "#33aaaa",
            "success": "#22b24c",
            "info": "#336699",
            "warning": "#f59925",
            "danger": "#f54800",
            "light": "#F8F9FA",
            "dark": "#222222",
            "bg": "#ffffff",
            "fg": "#222222",
            "selectbg": "#31aaaa",
            "selectfg": "#ffffff",
            "border": "#ced4da",
            "inputfg": "#565656",
            "inputbg": "#fff",
            "active": "#e5e5e5",
        },
    },
    "darkly_1": {
        "type": "dark",
        "colors": {
            "primary": "#375a7f",
            "secondary": "#444444",
            "success": "#00bc8c",
            "info": "#3498db",
            "warning": "#f39c12",
            "danger": "#e74c3c",
            "light": "#ADB5BD",
            "dark": "#303030",
            "bg": "#222222",
            "fg": "#ffffff",
            "selectbg": "#3886e9",
            "selectfg": "#ffffff",
            "border": "#222222",
            "inputfg": "#ffffff",
            "inputbg": "#2f2f2f",
            "active": "#1F1F1F",
        },
    },
    "farma_claro": {
        "type": "light",
        "colors": {
            "primary": "#0d9488",
            "secondary": "#64748b",
            "success": "#16a34a",
            "info": "#0284c7",
            "warning": "#d97706",
            "danger": "#dc2626",
            "light": "#f1f5f9",
            "dark": "#1e293b",
            "bg": "#f8fafc",
            "fg": "#0f172a",
            "selectbg": "#0d9488",
            "selectfg": "#ffffff",
            "border": "#cbd5e1",
            "inputfg": "#0f172a",
            "inputbg": "#ffffff",
            "active": "#e2e8f0",
        },
    },
    "farma_oscuro": {
        "type": "dark",
        "colors": {
            "primary": "#14b8a6",
            "secondary": "#475569",
            "success": "#22c55e",
            "info": "#38bdf8",
            "warning": "#f59e0b",
            "danger": "#ef4444",
            "light": "#94a3b8",
            "dark": "#0f172a",
            "bg": "#1e293b",
            "fg": "#f8fafc",
            "selectbg": "#0f766e",
            "selectfg": "#ffffff",
            "border": "#334155",
            "inputfg": "#f8fafc",
            "inputbg": "#0f172a",
            "active": "#334155",
        },
    },
}


def get_custom_themes_path(config_dir: Path | str) -> Path:
    return Path(config_dir) / CUSTOM_THEMES_FILENAME


def _validate_theme_entry(name: str, spec: Any) -> dict[str, Any] | None:
    if not isinstance(name, str) or not name.strip():
        return None
    if not isinstance(spec, dict):
        return None
    themetype = str(spec.get("type", "light")).strip().lower()
    if themetype not in ("light", "dark"):
        themetype = "light"
    colors = spec.get("colors")
    if not isinstance(colors, dict):
        return None

    # Completar claves faltantes a partir de un tema base (journal o darkly) para robustez
    base_key = "darkly" if themetype == "dark" else "journal"
    merged_colors = dict(STANDARD_THEMES[base_key]["colors"])
    for key, value in colors.items():
        if isinstance(key, str) and isinstance(value, str) and value.strip():
            merged_colors[key.strip()] = value.strip()

    return {"type": themetype, "colors": merged_colors}


def load_user_themes_from_file(path: Path | str) -> dict[str, dict[str, Any]]:
    """Carga temas personalizados desde `custom_themes.json` (mismo esquema que ttkcreator)."""
    file_path = Path(path)
    if not file_path.is_file():
        return {}
    try:
        raw = json.loads(file_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning("No se pudo leer %s: %s", file_path, exc)
        return {}

    if not isinstance(raw, dict):
        return {}

    validated: dict[str, dict[str, Any]] = {}
    for raw_name, spec in raw.items():
        clean_name = str(raw_name).strip().lower().replace(" ", "_")
        entry = _validate_theme_entry(clean_name, spec)
        if entry is not None:
            validated[clean_name] = entry
    return validated


def parse_ttkcreator_file(path: Path | str) -> dict[str, dict[str, Any]]:
    """
    Importa temas desde:
    1) Un archivo JSON con formato `{ "nombre": {"type": "light"|"dark", "colors": {...}} }`.
    2) Un archivo `user.py` exportado por `python -m ttkcreator` (`USER_THEMES = {...}`).
    3) Un archivo `*_theme.py` exportado por `ttkcreator` (`ThemeDefinition(name=..., themetype=..., colors=...)`).
    Usa solo parsing estático (`json` / `ast`), nunca `exec`.
    """
    file_path = Path(path)
    if not file_path.is_file():
        raise FileNotFoundError(f"No existe el archivo: {file_path}")

    content = file_path.read_text(encoding="utf-8")

    # 1) Intento directo como JSON
    if file_path.suffix.lower() == ".json":
        parsed = load_user_themes_from_file(file_path)
        if not parsed:
            raise ValueError("El archivo JSON no contiene definiciones de temas válidas.")
        return parsed

    # 2) Parsing seguro con AST para archivos .py de ttkcreator
    try:
        tree = ast.parse(content, filename=str(file_path))
    except SyntaxError as exc:
        raise ValueError(f"El archivo Python tiene errores de sintaxis: {exc}") from exc

    extracted: dict[str, dict[str, Any]] = {}

    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        # Caso A: USER_THEMES = { ... }
        if isinstance(node.value, ast.Dict):
            try:
                raw_dict = ast.literal_eval(node.value)
            except (ValueError, SyntaxError):
                continue
            if isinstance(raw_dict, dict):
                for raw_name, spec in raw_dict.items():
                    clean_name = str(raw_name).strip().lower().replace(" ", "_")
                    entry = _validate_theme_entry(clean_name, spec)
                    if entry is not None:
                        extracted[clean_name] = entry
        # Caso B: theme = ThemeDefinition(name=..., themetype=..., colors=...)
        elif isinstance(node.value, ast.Call):
            func = node.value.func
            func_name = func.id if isinstance(func, ast.Name) else getattr(func, "attr", "")
            if func_name != "ThemeDefinition":
                continue
            kwargs: dict[str, Any] = {}
            for kw in node.value.keywords:
                if kw.arg is not None:
                    try:
                        kwargs[kw.arg] = ast.literal_eval(kw.value)
                    except (ValueError, SyntaxError):
                        pass
            args_vals = []
            for arg in node.value.args:
                try:
                    args_vals.append(ast.literal_eval(arg))
                except (ValueError, SyntaxError):
                    args_vals.append(None)

            name = kwargs.get("name") or (args_vals[0] if len(args_vals) > 0 else None)
            colors = kwargs.get("colors") or (args_vals[1] if len(args_vals) > 1 else None)
            themetype = kwargs.get("themetype") or (
                args_vals[2] if len(args_vals) > 2 else "light"
            )
            if isinstance(name, str):
                clean_name = name.strip().lower().replace(" ", "_")
                entry = _validate_theme_entry(
                    clean_name, {"type": themetype, "colors": colors}
                )
                if entry is not None:
                    extracted[clean_name] = entry

    if not extracted:
        raise ValueError(
            "No se encontraron temas válidos. Exporte desde ttkcreator (JSON, user.py o *_theme.py)."
        )
    return extracted


def save_user_themes_to_file(path: Path | str, themes: dict[str, dict[str, Any]]) -> Path:
    """Guarda (combinando con existentes) temas personalizados en `custom_themes.json`."""
    file_path = Path(path)
    existing = load_user_themes_from_file(file_path)
    for name, spec in themes.items():
        clean_name = str(name).strip().lower().replace(" ", "_")
        entry = _validate_theme_entry(clean_name, spec)
        if entry is not None:
            existing[clean_name] = entry

    file_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = file_path.with_suffix(".json.tmp")
    tmp_path.write_text(json.dumps(existing, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp_path, file_path)
    return file_path


def export_template_themes_file(config_dir: Path | str) -> Path:
    """Crea o actualiza `custom_themes.json` con las paletas base editables del proyecto."""
    target = get_custom_themes_path(config_dir)
    return save_user_themes_to_file(target, BUILTIN_CUSTOM_THEMES)


def get_all_custom_themes(config_dir: Path | str | None = None) -> dict[str, dict[str, Any]]:
    combined: dict[str, dict[str, Any]] = {
        name: {"type": spec["type"], "colors": dict(spec["colors"])}
        for name, spec in BUILTIN_CUSTOM_THEMES.items()
    }
    if config_dir is not None:
        user_themes = load_user_themes_from_file(get_custom_themes_path(config_dir))
        combined.update(user_themes)
    return combined


def register_custom_themes(style: Any, config_dir: Path | str | None = None) -> list[str]:
    """
    Registra en `ttkbootstrap.Style` las paletas propias del proyecto y las de `custom_themes.json`.
    Omite temas ya registrados en `style` porque `Style.register_theme()` reinicia
    `style._theme_styles[name]` sin borrar los elementos de Tk, lo que provocaría
    `_tkinter.TclError: Duplicate element ...` al crear nuevos widgets (como Combobox).
    """
    themes = get_all_custom_themes(config_dir)
    already_registered = set(style.theme_names())
    registered: list[str] = []
    for name, spec in themes.items():
        if name in already_registered:
            registered.append(name)
            continue
        try:
            definition = ThemeDefinition(
                name=name,
                colors=spec["colors"],
                themetype=spec["type"],
            )
            style.register_theme(definition)
            already_registered.add(name)
            registered.append(name)
        except Exception as exc:
            logger.warning("No se pudo registrar el tema personalizado '%s': %s", name, exc)
    return registered


def configure_app_styles(style: Any) -> None:
    """
    Construye de forma anticipada los estilos de botón del tema activo en ttkbootstrap
    (que normalmente se crean de forma perezosa al instanciar el primer botón con `bootstyle=`)
    y reaplica las fuentes en negrita usadas por el menú principal y botones de navegación.
    """
    try:
        builder = style._get_builder()
        for color in ("", "primary", "secondary", "success", "info", "warning", "danger"):
            ttkstyle = "TButton" if not color else f"{color}.TButton"
            if not style.style_exists_in_theme(ttkstyle):
                builder.create_button_style(color)
    except Exception as exc:
        logger.debug("No se pudieron pre-construir estilos TButton en ttkbootstrap: %s", exc)

    style.configure("my.TButton", font="arial 12 bold")
    style.configure("danger.TButton", font="arial 11 bold")
    style.configure("success.TButton", font="arial 12 bold")
    style.configure("warning.TButton", font="arial 11 bold")
    style.configure("info.TButton", font="arial 12 bold")


def is_dark_theme(
    theme_name: str, style: Any = None, config_dir: Path | str | None = None
) -> bool:
    """Determina si el tema indicado es de tipo oscuro ('dark') o claro ('light')."""
    if style is not None:
        defs = getattr(style, "_theme_definitions", {})
        if theme_name in defs:
            return getattr(defs[theme_name], "type", "light") == "dark"

    custom = get_all_custom_themes(config_dir)
    if theme_name in custom:
        return custom[theme_name]["type"] == "dark"

    if theme_name in STANDARD_THEMES:
        return STANDARD_THEMES[theme_name].get("type", "light") == "dark"

    return theme_name in (
        "darkly",
        "darkly_1",
        "cyborg",
        "superhero",
        "solar",
        "vapor",
        "farma_oscuro",
    )


def get_toggle_pair(
    current_theme: str, style: Any = None, config_dir: Path | str | None = None
) -> str:
    """Devuelve el tema opuesto (claro <-> oscuro) para el botón rápido de cambio de modo."""
    explicit_pairs = {
        "journal_1": "darkly_1",
        "darkly_1": "journal_1",
        "journal": "darkly_1",
        "darkly": "journal_1",
        "farma_claro": "farma_oscuro",
        "farma_oscuro": "farma_claro",
    }
    if current_theme in explicit_pairs:
        return explicit_pairs[current_theme]
    if is_dark_theme(current_theme, style=style, config_dir=config_dir):
        return DEFAULT_LIGHT_THEME
    return DEFAULT_DARK_THEME


def get_available_themes(
    style: Any = None, config_dir: Path | str | None = None
) -> list[str]:
    """Lista ordenada de temas disponibles (personalizados primero, luego estándar de ttkbootstrap)."""
    custom_names = sorted(get_all_custom_themes(config_dir).keys())
    if style is not None:
        all_names = [t for t in style.theme_names() if not str(t).startswith("temp")]
    else:
        all_names = list(STANDARD_THEMES.keys()) + custom_names

    standard_names = sorted(t for t in set(all_names) if t not in custom_names)
    return custom_names + standard_names


def get_theme_colors(
    theme_name: str, style: Any = None, config_dir: Path | str | None = None
) -> dict[str, str]:
    """Devuelve el diccionario de colores de un tema (para previsualización en Configuración)."""
    custom = get_all_custom_themes(config_dir)
    if theme_name in custom:
        return dict(custom[theme_name]["colors"])
    if theme_name in STANDARD_THEMES:
        return dict(STANDARD_THEMES[theme_name]["colors"])
    if style is not None:
        defs = getattr(style, "_theme_definitions", {})
        if theme_name in defs and hasattr(defs[theme_name], "colors"):
            return dict(defs[theme_name].colors)
    return dict(STANDARD_THEMES["journal"]["colors"])


def apply_theme_safely(
    style: Any, theme_name: str, fallback: str = DEFAULT_LIGHT_THEME
) -> str:
    """Aplica `theme_name` al estilo activo con fallback seguro y reaplica estilos de botones."""
    available = set(style.theme_names())
    chosen = theme_name if theme_name in available else fallback
    if chosen not in available:
        chosen = "journal"
    style.theme_use(chosen)
    configure_app_styles(style)
    return chosen
