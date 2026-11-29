from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SPEC_MAP = {
    "desktop": ROOT / "APP_FARMACIA.spec",
    "api": ROOT / "APP_FARMACIA_API.spec",
}


def build_target(target: str, *, clean: bool = True) -> int:
    """Invoca PyInstaller para compilar `desktop`, `api` o `all` en `dist/`."""
    targets = ["desktop", "api"] if target == "all" else [target]

    if clean:
        for folder in (ROOT / "build", ROOT / "dist"):
            if folder.exists():
                shutil.rmtree(folder)

    for item in targets:
        spec_file = SPEC_MAP[item]
        if not spec_file.exists():
            raise FileNotFoundError(f"No se encontró {spec_file}")

        cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", str(spec_file)]
        print(f"[{item}] Ejecutando: {' '.join(cmd)}")
        completed = subprocess.run(cmd, cwd=str(ROOT), check=False)
        if completed.returncode != 0:
            return completed.returncode

    return 0


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Empaqueta el cliente de escritorio y/o servidor API de APP_FARMACIA con PyInstaller."
    )
    parser.add_argument(
        "--target",
        choices=("desktop", "api", "all"),
        default="desktop",
        help="Artefacto a compilar: desktop (Tkinter), api (FastAPI) o all (ambos).",
    )
    parser.add_argument(
        "--no-clean",
        action="store_true",
        help="No borrar build/ y dist/ antes de compilar.",
    )
    args = parser.parse_args()
    code = build_target(args.target, clean=not args.no_clean)
    sys.exit(code)


if __name__ == "__main__":
    main()
