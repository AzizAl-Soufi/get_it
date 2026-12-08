"""Optional FastAPI helpers.

FastAPI is imported only when this module is imported. Install the optional
extra with ``pip install getit-python[fastapi]``.
"""

from __future__ import annotations

from typing import Any, Callable, Type, TypeVar

from ..container import Container

T = TypeVar("T")


class GetItFastAPI:
    """Application-lifespan adapter for an application-owned container."""

    def __init__(self, container: Container) -> None:
        self.container = container

    async def __aenter__(self) -> "GetItFastAPI":
        return self

    async def __aexit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        await self.container.aclose()


def depends(container: Container, dependency: Type[T]) -> Callable[[], Any]:
    """Return an async dependency callable suitable for ``fastapi.Depends``."""

    async def resolve() -> T:
        return await container.async_get(dependency)

    return resolve
