from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SPEC_FILE = ROOT / "APP_FARMACIA.spec"


def build_desktop(*, clean: bool = True) -> int:
    """Invoca PyInstaller usando APP_FARMACIA.spec para generar dist/APP_FARMACIA."""
    if not SPEC_FILE.exists():
        raise FileNotFoundError(f"No se encontró {SPEC_FILE}")

    if clean:
        for folder in (ROOT / "build", ROOT / "dist"):
            if folder.exists():
                shutil.rmtree(folder)

    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", str(SPEC_FILE)]
    print(f"Ejecutando: {' '.join(cmd)}")
    completed = subprocess.run(cmd, cwd=str(ROOT), check=False)
    return completed.returncode


def main() -> None:
    parser = argparse.ArgumentParser(description="Empaqueta APP_FARMACIA como ejecutable de escritorio.")
    parser.add_argument(
        "--no-clean",
        action="store_true",
        help="No borrar build/ y dist/ antes de compilar.",
    )
    args = parser.parse_args()
    code = build_desktop(clean=not args.no_clean)
    sys.exit(code)


if __name__ == "__main__":
    main()
