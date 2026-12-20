from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.infrastructure.di.container import AppContainer
from app.infrastructure.ui.fastapi.dependencies import get_container
from app.infrastructure.ui.fastapi.schemas import (
    AdminPasswordChangeRequest,
    AdminPasswordVerifyRequest,
    AdminPasswordVerifyResponse,
    AuthStatusResponse,
    MessageResponse,
)
from app.infrastructure.ui.fastapi.security import verify_api_key

router = APIRouter(
    prefix="/api/v1/auth",
    tags=["Auth"],
    dependencies=[Depends(verify_api_key)],
)


@router.get("/status", response_model=AuthStatusResponse)
def get_auth_status(container: AppContainer = Depends(get_container)) -> AuthStatusResponse:
    return AuthStatusResponse(configured=container.auth_service.is_password_configured())


@router.post("/verify", response_model=AdminPasswordVerifyResponse)
def verify_admin_password(
    payload: AdminPasswordVerifyRequest,
    container: AppContainer = Depends(get_container),
) -> AdminPasswordVerifyResponse:
    if not container.auth_service.is_password_configured():
        return AdminPasswordVerifyResponse(valid=False, configured=False)
    is_valid = container.auth_service.verify_password(payload.password)
    return AdminPasswordVerifyResponse(valid=is_valid, configured=True)


@router.post("/change", response_model=MessageResponse)
def change_admin_password(
    payload: AdminPasswordChangeRequest,
    container: AppContainer = Depends(get_container),
) -> MessageResponse:
    if container.auth_service.is_password_configured():
        if not payload.current_password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Debe ingresar la contraseña actual.",
            )
        container.auth_service.change_password(payload.current_password, payload.new_password)
        return MessageResponse(message="Contraseña administrativa actualizada correctamente.")

    container.auth_service.set_password(payload.new_password)
    return MessageResponse(message="Contraseña administrativa configurada correctamente.")
