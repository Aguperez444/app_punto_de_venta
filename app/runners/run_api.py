from __future__ import annotations

import os

import uvicorn

from app.infrastructure.config.logging_config import configure_logging


def main() -> None:
    configure_logging()
    os.environ.setdefault("AUTO_MIGRATE", "1")
    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", "8000"))
    reload_enabled = os.getenv("API_RELOAD", "0").lower() in ("1", "true", "yes")
    uvicorn.run(
        "app.infrastructure.ui.fastapi.main:app",
        host=host,
        port=port,
        reload=reload_enabled,
    )


if __name__ == "__main__":
    main()
