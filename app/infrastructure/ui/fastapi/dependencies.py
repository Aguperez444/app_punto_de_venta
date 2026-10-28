from __future__ import annotations

from fastapi import Request

from app.application.ports.clock import IClock
from app.application.ports.unit_of_work import UowFactory
from app.infrastructure.di.container import AppContainer


def get_container(request: Request) -> AppContainer:
    return request.app.state.container


def get_uow_factory(request: Request) -> UowFactory:
    return get_container(request).uow_factory


def get_clock(request: Request) -> IClock:
    return get_container(request).clock
