from __future__ import annotations

import argparse
import os

import uvicorn

from app.infrastructure.config.config_files_persistance import load_dotenv_if_present
from app.infrastructure.config.logging_config import configure_logging


def main() -> None:
    load_dotenv_if_present()
    configure_logging()

    parser = argparse.ArgumentParser(description="Servidor REST FastAPI de APP_FARMACIA")
    parser.add_argument("--host", default=os.getenv("API_HOST", "0.0.0.0"))
    parser.add_argument("--port", type=int, default=int(os.getenv("API_PORT", "8000")))
    parser.add_argument(
        "--reload",
        action="store_true",
        default=os.getenv("API_RELOAD", "0").lower() in ("1", "true", "yes"),
    )
    args = parser.parse_args()

    os.environ.setdefault("AUTO_MIGRATE", "1")
    os.environ.setdefault("DB_POOL_SIZE", "5")
    os.environ.setdefault("DB_MAX_OVERFLOW", "10")

    # Importar el objeto `app` directamente garantiza compatibilidad con PyInstaller (frozen)
    from app.infrastructure.ui.fastapi.main import create_app

    if args.reload:
        uvicorn.run(
            "app.infrastructure.ui.fastapi.main:app",
            host=args.host,
            port=args.port,
            reload=True,
        )
    else:
        api_app = create_app(run_migrations=os.getenv("AUTO_MIGRATE", "1") == "1")
        uvicorn.run(api_app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
