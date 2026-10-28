from __future__ import annotations

import hmac
import os

from fastapi import Header, HTTPException, status


def verify_api_key(x_api_key: str | None = Header(default=None, alias="X-API-Key")) -> None:
    """
    Protección por API Key configurable vía variable de entorno `API_KEY`.
    - Si `API_KEY` no está definida, permite acceso local sin header (modo desarrollo).
    - Si `API_KEY` está definida, exige coincidencia exacta con `X-API-Key` usando comparación en tiempo constante.
    """
    expected = os.getenv("API_KEY", "").strip()
    if not expected:
        return

    if not x_api_key or not hmac.compare_digest(x_api_key, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API Key inválida o ausente (header X-API-Key).",
        )
