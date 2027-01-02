# -*- mode: python ; coding: utf-8 -*-
"""Especificación PyInstaller para generar el servidor REST APP_FARMACIA_API.exe (PC Principal)."""

from pathlib import Path
from PyInstaller.utils.hooks import collect_all

project_root = Path(SPECPATH).resolve()

datas = [
    (str(project_root / "alembic.ini"), "."),
    (str(project_root / "migrations"), "migrations"),
    (str(project_root / ".env.example"), "."),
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
    "uvicorn.logging",
    "uvicorn.loops",
    "uvicorn.loops.auto",
    "uvicorn.protocols",
    "uvicorn.protocols.http",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.websockets",
    "uvicorn.protocols.websockets.auto",
    "uvicorn.lifespan",
    "uvicorn.lifespan.on",
    "app.infrastructure.ui.fastapi.main",
]

for pkg in ("psycopg_binary", "fastapi", "starlette", "pydantic", "uvicorn", "alembic"):
    try:
        pkg_datas, pkg_binaries, pkg_hidden = collect_all(pkg)
        datas += pkg_datas
        binaries += pkg_binaries
        hiddenimports += pkg_hidden
    except Exception:
        pass

a = Analysis(
    [str(project_root / "app" / "runners" / "run_api.py")],
    pathex=[str(project_root)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "ttkbootstrap", "tkrouter", "pytest", "mypy", "ruff"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="APP_FARMACIA_API",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    icon=str(project_root / "app" / "infrastructure" / "resources" / "static" / "program_icon.ico"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="APP_FARMACIA_API",
)
