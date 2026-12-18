"""Application-owned container and task-local scopes.

This module is deliberately separate from the legacy process-global ``GetIt``
API.  It provides explicit ownership, async providers, and ContextVar-backed
scopes without adding dependencies to the core package.
"""

from __future__ import annotations

import asyncio
import inspect
from contextlib import AbstractAsyncContextManager, AbstractContextManager
from contextvars import ContextVar, Token
from dataclasses import dataclass
from typing import Any, Awaitable, Callable, Dict, List, Optional, Set, Type, TypeVar, Union, cast

from .get_it import DependencyNotRegisteredError, GetItException, InvalidDependencyTypeError

T = TypeVar("T")
Provider = Callable[[], Union[T, Awaitable[T]]]


class ContainerClosedError(GetItException):
    """Raised when a container or scope is used after shutdown."""


class DisposalError(GetItException):
    """Raised after cleanup attempted all resources and one or more failed."""

    def __init__(self, message: str, errors: List[BaseException]) -> None:
        super().__init__(message)
        self.errors = errors


@dataclass(frozen=True)
class _Registration:
    provider: Provider[Any]
    lifetime: str
    owns_result: bool


class _Scope(AbstractContextManager, AbstractAsyncContextManager):
    def __init__(self, container: "Container", name: str) -> None:
        self.container = container
        self.name = name
        self.values: Dict[Type[Any], Any] = {}
        self.created: List[Any] = []
        self.token: Optional[Token[Optional["_Scope"]]] = None
        self.closed = False

    def __enter__(self) -> "_Scope":
        self._enter()
        return self

    async def __aenter__(self) -> "_Scope":
        self._enter()
        return self

    def _enter(self) -> None:
        if self.container._closed:
            raise ContainerClosedError("Container is closed")
        self.token = self.container._current_scope.set(self)

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self._exit()

    async def __aexit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        await self._async_exit()

    def _exit(self) -> None:
        if self.closed:
            return
        self.closed = True
        if self.token is not None:
            self.container._current_scope.reset(self.token)
        self.container._dispose_values(self.created)

    async def _async_exit(self) -> None:
        if self.closed:
            return
        self.closed = True
        if self.token is not None:
            self.container._current_scope.reset(self.token)
        await self.container._adispose_values(self.created)


class Container:
    """An application-owned dependency container.

    Providers are registered explicitly. ``async_get`` awaits async providers;
    ``get`` rejects them. Scoped values are isolated by ``ContextVar`` and are
    disposed in reverse creation order when their scope exits.
    """

    def __init__(self) -> None:
        self._registrations: Dict[Type[Any], _Registration] = {}
        self._singletons: Dict[Type[Any], Any] = {}
        self._owned_singletons: Set[Type[Any]] = set()
        self._singleton_tasks: Dict[Type[Any], "asyncio.Task[Any]"] = {}
        self._current_scope: ContextVar[Optional[_Scope]] = ContextVar(
            "getit_current_scope", default=None
        )
        self._closed = False

    def register_singleton(self, instance: T, *, owned: bool = False) -> None:
        self._ensure_open()
        if instance is None:
            raise InvalidDependencyTypeError("Cannot register None as a singleton instance.")
        key = type(instance)
        self._registrations[key] = _Registration(lambda: instance, "singleton", owned)
        self._singletons[key] = instance
        if owned:
            self._owned_singletons.add(key)
        else:
            self._owned_singletons.discard(key)

    def register(self, dependency: Type[T], provider: Provider[T], *, lifetime: str = "singleton", owned: bool = True) -> None:
        self._ensure_open()
        if not isinstance(dependency, type) or not callable(provider):
            raise InvalidDependencyTypeError("dependency must be a type and provider callable")
        if lifetime not in {"singleton", "scoped", "transient"}:
            raise InvalidDependencyTypeError("lifetime must be singleton, scoped, or transient")
        self._registrations[dependency] = _Registration(provider, lifetime, owned)
        self._singletons.pop(dependency, None)
        self._owned_singletons.discard(dependency)

    def register_factory(self, dependency: Type[T], provider: Provider[T], *, owned: bool = True) -> None:
        self.register(dependency, provider, lifetime="transient", owned=owned)

    def register_scoped(self, dependency: Type[T], provider: Provider[T], *, owned: bool = True) -> None:
        """Register one value per active scope."""
        self.register(dependency, provider, lifetime="scoped", owned=owned)

    def register_transient(self, dependency: Type[T], provider: Provider[T], *, owned: bool = True) -> None:
        """Register a provider that runs for every resolution."""
        self.register_factory(dependency, provider, owned=owned)

    def scope(self, name: str = "scope") -> _Scope:
        self._ensure_open()
        return _Scope(self, name)

    def get(self, dependency: Type[T]) -> T:
        self._ensure_open()
        registration = self._registration(dependency)
        scope = self._current_scope.get()
        if registration.lifetime == "scoped" and scope is not None and dependency in scope.values:
            return cast(T, scope.values[dependency])
        if registration.lifetime == "singleton" and dependency in self._singletons:
            return cast(T, self._singletons[dependency])
        value = registration.provider()
        if inspect.isawaitable(value):
            close = getattr(value, "close", None)
            if close is not None:
                close()
            raise GetItException("Async provider requires Container.async_get()")
        return cast(T, self._publish(dependency, registration, value))

    async def async_get(self, dependency: Type[T]) -> T:
        self._ensure_open()
        registration = self._registration(dependency)
        scope = self._current_scope.get()
        if registration.lifetime == "scoped" and scope is not None and dependency in scope.values:
            return cast(T, scope.values[dependency])
        if registration.lifetime == "singleton":
            if dependency in self._singletons:
                return cast(T, self._singletons[dependency])
            task = self._singleton_tasks.get(dependency)
            if task is None:
                task = asyncio.create_task(self._create_async(dependency, registration))
                self._singleton_tasks[dependency] = task
                task.add_done_callback(lambda _: self._singleton_tasks.pop(dependency, None))
            return cast(T, await asyncio.shield(task))
        value = registration.provider()
        if inspect.isawaitable(value):
            value = await value
        return cast(T, self._publish(dependency, registration, value))

    async def _create_async(self, dependency: Type[Any], registration: _Registration) -> Any:
        value = registration.provider()
        if inspect.isawaitable(value):
            value = await value
        return self._publish(dependency, registration, value)

    def _publish(self, dependency: Type[Any], registration: _Registration, value: Any) -> Any:
        if registration.lifetime == "singleton":
            self._singletons[dependency] = value
            if registration.owns_result:
                self._owned_singletons.add(dependency)
        elif registration.lifetime == "scoped":
            scope = self._current_scope.get()
            if scope is None:
                raise GetItException("Scoped dependency requires an active scope")
            scope.values[dependency] = value
            if registration.owns_result:
                scope.created.append(value)
        return value

    def _registration(self, dependency: Type[T]) -> _Registration:
        if not isinstance(dependency, type):
            raise InvalidDependencyTypeError("dependency must be a type")
        try:
            return self._registrations[dependency]
        except KeyError:
            raise DependencyNotRegisteredError(f"Dependency '{dependency.__qualname__}' is not registered")

    def _ensure_open(self) -> None:
        if self._closed:
            raise ContainerClosedError("Container is closed")

    def _dispose_values(self, values: list[Any]) -> None:
        errors = []
        for value in reversed(values):
            close = getattr(value, "close", None)
            if close is not None:
                try:
                    close()
                except BaseException as exc:
                    errors.append(exc)
        if errors:
            raise DisposalError("Scope disposal failed", errors)

    async def _adispose_values(self, values: list[Any]) -> None:
        errors = []
        for value in reversed(values):
            disposer = getattr(value, "aclose", None) or getattr(value, "close", None)
            if disposer is not None:
                try:
                    result = disposer()
                    if inspect.isawaitable(result):
                        await result
                except BaseException as exc:
                    errors.append(exc)
        if errors:
            raise DisposalError("Scope disposal failed", errors)

    async def aclose(self) -> None:
        if self._closed:
            return
        self._closed = True
        errors = []
        for key in reversed(list(self._owned_singletons)):
            value = self._singletons[key]
            disposer = getattr(value, "aclose", None) or getattr(value, "close", None)
            if disposer is not None:
                try:
                    result = disposer()
                    if inspect.isawaitable(result):
                        await result
                except BaseException as exc:
                    errors.append(exc)
        if errors:
            raise DisposalError("Container disposal failed", errors)

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        self._dispose_values([self._singletons[key] for key in self._owned_singletons])
