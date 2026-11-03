# -*- mode: python ; coding: utf-8 -*-
"""Especificación PyInstaller para generar el ejecutable de escritorio APP_FARMACIA."""

from pathlib import Path

project_root = Path(SPECPATH).resolve()

datas = [
    (str(project_root / "app" / "infrastructure" / "resources" / "static"), "."),
    (str(project_root / "alembic.ini"), "."),
    (str(project_root / "migrations"), "migrations"),
]

hiddenimports = [
    "psycopg",
    "psycopg.pq",
    "sqlalchemy.dialects.postgresql.psycopg",
    "sqlalchemy.dialects.sqlite",
    "alembic",
    "ttkbootstrap",
    "tkrouter",
    "PIL._tkinter_finder",
]

a = Analysis(
    [str(project_root / "app" / "runners" / "Programa_catalogo.py")],
    pathex=[str(project_root)],
    binaries=[],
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
