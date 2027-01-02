# -*- mode: python ; coding: utf-8 -*-
"""Especificación PyInstaller para generar el cliente de escritorio APP_FARMACIA.exe (Windows/Linux)."""

from pathlib import Path
from PyInstaller.utils.hooks import collect_all

project_root = Path(SPECPATH).resolve()

datas = [
    (str(project_root / "app" / "infrastructure" / "resources" / "static"), "."),
    (str(project_root / "alembic.ini"), "."),
    (str(project_root / "migrations"), "migrations"),
]
binaries = []
hiddenimports = [
    "logging.config",
    "logging.handlers",
    "configparser",
    "psycopg",
    "psycopg.pq",
    "sqlalchemy.dialects.postgresql.psycopg",
    "sqlalchemy.dialects.sqlite",
    "alembic",
    "screeninfo",
    "PIL._tkinter_finder",
]

for pkg in ("ttkbootstrap", "tkrouter", "psycopg_binary", "alembic"):
    try:
        pkg_datas, pkg_binaries, pkg_hidden = collect_all(pkg)
        datas += pkg_datas
        binaries += pkg_binaries
        hiddenimports += pkg_hidden
    except Exception:
        pass

a = Analysis(
    [str(project_root / "app" / "runners" / "Programa_catalogo.py")],
    pathex=[str(project_root)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["fastapi", "uvicorn", "httpx", "pytest", "mypy", "ruff"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="APP_FARMACIA",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    icon=str(project_root / "app" / "infrastructure" / "resources" / "static" / "program_icon.ico"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="APP_FARMACIA",
)
