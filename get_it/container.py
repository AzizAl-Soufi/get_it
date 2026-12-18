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
from typing import (
    Any,
    Awaitable,
    Callable,
    Dict,
    List,
    Optional,
    Set,
    Tuple,
    Type,
    TypeVar,
    Union,
    cast,
    get_type_hints,
)

from .get_it import (
    CircularDependencyError,
    DependencyNotRegisteredError,
    GetItException,
    InvalidDependencyTypeError,
)

T = TypeVar("T")
Provider = Callable[[], Union[T, Awaitable[T]]]
Key = Union[Type[Any], str]


class ContainerClosedError(GetItException):
    """Raised when a container or scope is used after shutdown."""


class DisposalError(GetItException):
    """Raised after cleanup attempted all resources and one or more failed."""

    def __init__(self, message: str, errors: List[BaseException]) -> None:
        super().__init__(message)
        self.errors = errors


@dataclass(frozen=True)
class GraphValidationReport:
    """Structured result returned by dependency graph validation."""

    missing: Dict[str, List[str]]
    cycles: List[List[str]]

    @property
    def is_valid(self) -> bool:
        return not self.missing and not self.cycles

    def as_dict(self) -> Dict[str, Any]:
        """Return a JSON-friendly copy for CI logs and diagnostics."""
        return {
            "missing": {owner: list(dependencies) for owner, dependencies in self.missing.items()},
            "cycles": [list(cycle) for cycle in self.cycles],
            "is_valid": self.is_valid,
        }

    def format(self) -> str:
        parts: List[str] = []
        if self.missing:
            missing = "; ".join(
                f"{owner} requires {', '.join(dependencies)}"
                for owner, dependencies in self.missing.items()
            )
            parts.append(f"Missing dependencies: {missing}")
        if self.cycles:
            cycles = "; ".join(" -> ".join(cycle) for cycle in self.cycles)
            parts.append(f"Dependency graph cycles: {cycles}")
        return " | ".join(parts) or "Dependency graph is valid"


class DependencyGraphError(GetItException):
    """Raised when application-owned registrations form an invalid graph."""

    def __init__(self, message: str, report: Optional[GraphValidationReport] = None) -> None:
        super().__init__(message)
        self.report = report


class MissingDependencyError(DependencyGraphError):
    """Raised when graph validation finds an unregistered required dependency."""


@dataclass(frozen=True)
class _Registration:
    provider: Provider[Any]
    lifetime: str
    owns_result: bool
    dependencies: Optional[Tuple[Tuple[Key, bool], ...]] = None


class _Scope(AbstractContextManager, AbstractAsyncContextManager):
    def __init__(self, container: "Container", name: str) -> None:
        self.container = container
        self.name = name
        self.values: Dict[Key, Any] = {}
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
        self.container._ensure_open()
        self.token = self.container._current_scope.set(self)
        self.container._active_scopes.append(self)

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self._exit()

    async def __aexit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        await self._async_exit()

    def _exit(self) -> None:
        if self.closed:
            return
        self.closed = True
        if self.token is not None:
            try:
                self.container._current_scope.reset(self.token)
            except ValueError:
                # A container may be closed by another task/context. The
                # ContextVar token cannot be reset there, but resources still
                # must be disposed exactly once.
                pass
        if self in self.container._active_scopes:
            self.container._active_scopes.remove(self)
        self.container._dispose_values(self.created)

    async def _async_exit(self) -> None:
        if self.closed:
            return
        self.closed = True
        if self.token is not None:
            try:
                self.container._current_scope.reset(self.token)
            except ValueError:
                pass
        if self in self.container._active_scopes:
            self.container._active_scopes.remove(self)
        await self.container._adispose_values(self.created)


class Container:
    """An application-owned dependency container.

    Providers are registered explicitly. ``async_get`` awaits async providers;
    ``get`` rejects them. Scoped values are isolated by ``ContextVar`` and are
    disposed in reverse creation order when their scope exits.
    """

    def __init__(self) -> None:
        self._registrations: Dict[Key, _Registration] = {}
        self._singletons: Dict[Key, Any] = {}
        self._owned_singletons: Set[Key] = set()
        self._singleton_tasks: Dict[Key, "asyncio.Task[Any]"] = {}
        self._current_scope: ContextVar[Optional[_Scope]] = ContextVar(
            "getit_current_scope", default=None
        )
        self._active_scopes: List[_Scope] = []
        self._closing = False
        self._close_task: Optional["asyncio.Task[Any]"] = None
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
        if not isinstance(dependency, type) or not callable(provider):
            raise InvalidDependencyTypeError("dependency must be a type and provider callable")
        self._register_key(dependency, provider, lifetime=lifetime, owned=owned)

    def register_named(
        self, name: str, provider: Provider[T], *, lifetime: str = "singleton", owned: bool = True
    ) -> None:
        """Register an application-owned dependency under a string name."""
        if not isinstance(name, str) or not name:
            raise InvalidDependencyTypeError("name must be a non-empty string")
        if not callable(provider):
            raise InvalidDependencyTypeError("provider must be callable")
        self._register_key(name, provider, lifetime=lifetime, owned=owned)

    def _register_key(
        self,
        key: Key,
        provider: Provider[Any],
        *,
        lifetime: str,
        owned: bool,
        dependencies: Optional[Tuple[Tuple[Key, bool], ...]] = None,
    ) -> None:
        self._ensure_open()
        if lifetime not in {"singleton", "scoped", "transient"}:
            raise InvalidDependencyTypeError("lifetime must be singleton, scoped, or transient")
        if lifetime == "transient" and owned:
            raise InvalidDependencyTypeError(
                "Transient dependencies cannot be owned automatically; "
                "use a scoped or singleton lifetime, or close the value explicitly."
            )
        self._registrations[key] = _Registration(provider, lifetime, owned, dependencies)
        self._singletons.pop(key, None)
        self._owned_singletons.discard(key)

    def register_factory(self, dependency: Type[T], provider: Provider[T], *, owned: bool = False) -> None:
        self.register(dependency, provider, lifetime="transient", owned=owned)

    def register_scoped(self, dependency: Type[T], provider: Provider[T], *, owned: bool = True) -> None:
        """Register one value per active scope."""
        self.register(dependency, provider, lifetime="scoped", owned=owned)

    def register_transient(self, dependency: Type[T], provider: Provider[T], *, owned: bool = False) -> None:
        """Register a provider that runs for every resolution."""
        self.register_factory(dependency, provider, owned=owned)

    def register_auto(self, dependency: Type[T], *, lifetime: str = "transient", owned: bool = False) -> None:
        """Register a class whose annotated constructor arguments are resolved automatically."""
        if not isinstance(dependency, type):
            raise InvalidDependencyTypeError("dependency must be a type")

        try:
            signature = inspect.signature(dependency.__init__)
            hints = get_type_hints(dependency.__init__)
        except (TypeError, NameError):
            # A local class may refer to another local class that is not in the
            # function's globals yet. Keep its string annotation and resolve it
            # against the container registrations later.
            hints = {}

        bindings: List[Tuple[str, Key, bool]] = []
        graph_dependencies: List[Tuple[Key, bool]] = []
        for parameter in signature.parameters.values():
            if parameter.name == "self" or parameter.kind in {
                inspect.Parameter.VAR_POSITIONAL,
                inspect.Parameter.VAR_KEYWORD,
            }:
                continue
            annotation = hints.get(parameter.name, parameter.annotation)
            if annotation is inspect.Parameter.empty:
                if parameter.default is not inspect.Parameter.empty:
                    continue
                raise InvalidDependencyTypeError(
                    f"Constructor parameter '{parameter.name}' on "
                    f"'{dependency.__qualname__}' needs a type annotation"
                )
            if not isinstance(annotation, (type, str)):
                raise InvalidDependencyTypeError(
                    f"Constructor parameter '{parameter.name}' on "
                    f"'{dependency.__qualname__}' must use a type annotation"
                )
            required = parameter.default is inspect.Parameter.empty
            bindings.append((parameter.name, annotation, required))
            graph_dependencies.append((annotation, required))

        def provider() -> T:
            arguments: Dict[str, Any] = {}
            for parameter_name, annotation, required in bindings:
                try:
                    arguments[parameter_name] = self._get(self._resolve_dependency_key(annotation))
                except DependencyNotRegisteredError:
                    if not required:
                        continue
                    raise
            return dependency(**arguments)

        self._register_key(
            dependency,
            provider,
            lifetime=lifetime,
            owned=owned,
            dependencies=tuple(graph_dependencies),
        )

    def scope(self, name: str = "scope") -> _Scope:
        self._ensure_open()
        return _Scope(self, name)

    def validate_graph(self, *, raise_on_error: bool = True) -> GraphValidationReport:
        """Validate known constructor dependencies before serving requests.

        The container can inspect dependencies declared by ``register_auto``.
        Providers registered with ``register`` or ``register_named`` are opaque
        callables and are therefore not inferred by this method. Set
        ``raise_on_error=False`` to collect all issues for CI or diagnostics.
        """
        self._ensure_open()
        graph: Dict[Key, Tuple[Key, ...]] = {}
        missing: Dict[str, List[str]] = {}
        for key, registration in self._registrations.items():
            if registration.dependencies is None:
                continue
            dependencies = []
            for dependency, required in registration.dependencies:
                resolved_dependency = self._resolve_dependency_key(dependency)
                if resolved_dependency not in self._registrations:
                    if required:
                        owner = self._key_label(key)
                        missing.setdefault(owner, []).append(self._key_label(dependency))
                    continue
                dependencies.append(resolved_dependency)
            graph[key] = tuple(dependencies)

        visiting: List[Key] = []
        visiting_indexes: Dict[Key, int] = {}
        visited: Set[Key] = set()
        cycles: List[List[str]] = []
        cycle_signatures: Set[Tuple[str, ...]] = set()

        def visit(key: Key) -> None:
            if key in visiting_indexes:
                cycle = visiting[visiting_indexes[key] :] + [key]
                labels = [self._key_label(item) for item in cycle]
                rotations = [
                    tuple(labels[index:-1] + labels[:index] + [labels[index]])
                    for index in range(len(labels) - 1)
                ]
                signature = min(rotations)
                if signature not in cycle_signatures:
                    cycle_signatures.add(signature)
                    cycles.append(list(signature))
                return
            if key in visited:
                return
            visiting.append(key)
            visiting_indexes[key] = len(visiting) - 1
            for dependency in graph.get(key, ()):
                visit(dependency)
            visiting.pop()
            visiting_indexes.pop(key, None)
            visited.add(key)

        for key in graph:
            visit(key)

        report = GraphValidationReport(missing=missing, cycles=cycles)
        if raise_on_error and not report.is_valid:
            message = report.format()
            if report.missing and not report.cycles:
                raise MissingDependencyError(message, report)
            if report.cycles and not report.missing:
                error = CircularDependencyError(message)
                setattr(error, "report", report)
                raise error
            raise DependencyGraphError(message, report)
        return report

    def validate(self, *, raise_on_error: bool = True) -> GraphValidationReport:
        """Alias for :meth:`validate_graph` for composition-root setup code."""
        return self.validate_graph(raise_on_error=raise_on_error)

    def describe_graph(self) -> Dict[str, Dict[str, Any]]:
        """Return registration metadata in a structure suitable for CI output."""
        self._ensure_open()
        description: Dict[str, Dict[str, Any]] = {}
        for key, registration in self._registrations.items():
            known = registration.dependencies is not None
            dependencies = []
            if registration.dependencies is not None:
                dependencies = [
                    self._key_label(self._resolve_dependency_key(dependency))
                    for dependency, _ in registration.dependencies
                ]
            description[self._key_label(key)] = {
                "lifetime": registration.lifetime,
                "owned": registration.owns_result,
                "dependencies": dependencies,
                "dependencies_known": known,
            }
        return description

    def get(self, dependency: Type[T]) -> T:
        return cast(T, self._get(dependency))

    def get_named(self, name: str) -> Any:
        """Resolve a dependency registered with ``register_named``."""
        return self._get(name)

    def _get(self, key: Key) -> Any:
        self._ensure_open()
        registration = self._registration(key)
        scope = self._current_scope.get()
        if registration.lifetime == "scoped" and scope is not None and key in scope.values:
            return scope.values[key]
        if registration.lifetime == "singleton" and key in self._singletons:
            return self._singletons[key]
        value = registration.provider()
        if inspect.isawaitable(value):
            close = getattr(value, "close", None)
            if close is not None:
                close()
            raise GetItException("Async provider requires Container.async_get()")
        return self._publish(key, registration, value)

    async def async_get(self, dependency: Type[T]) -> T:
        return cast(T, await self._async_get(dependency))

    async def async_get_named(self, name: str) -> Any:
        """Resolve a named dependency and await its provider when needed."""
        return await self._async_get(name)

    async def _async_get(self, key: Key) -> Any:
        self._ensure_open()
        registration = self._registration(key)
        scope = self._current_scope.get()
        if registration.lifetime == "scoped" and scope is not None and key in scope.values:
            return scope.values[key]
        if registration.lifetime == "singleton":
            if key in self._singletons:
                return self._singletons[key]
            task = self._singleton_tasks.get(key)
            if task is None:
                task = asyncio.create_task(self._create_async(key, registration))
                self._singleton_tasks[key] = task
                task.add_done_callback(lambda _: self._singleton_tasks.pop(key, None))
            return await asyncio.shield(task)
        value = registration.provider()
        if inspect.isawaitable(value):
            value = await value
        return self._publish(key, registration, value)

    async def _create_async(self, dependency: Key, registration: _Registration) -> Any:
        value = registration.provider()
        if inspect.isawaitable(value):
            value = await value
        if self._closing or self._closed:
            # A provider may finish after shutdown has started. Do not publish
            # a value into a closed container, and do not leak the resource it
            # just created.
            await self._adispose_values([value])
            raise ContainerClosedError("Container is closing")
        return self._publish(dependency, registration, value)

    def _publish(self, dependency: Key, registration: _Registration, value: Any) -> Any:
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

    def _registration(self, key: Key) -> _Registration:
        if not isinstance(key, (type, str)) or (isinstance(key, str) and not key):
            raise InvalidDependencyTypeError("dependency must be a type or non-empty name")
        try:
            return self._registrations[key]
        except KeyError:
            label = key if isinstance(key, str) else key.__qualname__
            raise DependencyNotRegisteredError(f"Dependency '{label}' is not registered")

    def _resolve_dependency_key(self, dependency: Key) -> Key:
        if not isinstance(dependency, str) or dependency in self._registrations:
            return dependency
        matches = [
            key
            for key in self._registrations
            if isinstance(key, type)
            and (key.__name__ == dependency or key.__qualname__ == dependency)
        ]
        if len(matches) == 1:
            return matches[0]
        return dependency

    @staticmethod
    def _key_label(key: Key) -> str:
        return key if isinstance(key, str) else key.__qualname__

    def _ensure_open(self) -> None:
        if self._closed or self._closing:
            state = "closed" if self._closed else "closing"
            raise ContainerClosedError(f"Container is {state}")

    def _close_active_scopes_sync(self, errors: List[BaseException]) -> None:
        for scope in reversed(list(self._active_scopes)):
            if scope.closed:
                if scope in self._active_scopes:
                    self._active_scopes.remove(scope)
                continue
            scope.closed = True
            self._active_scopes.remove(scope)
            try:
                self._dispose_values(scope.created)
            except DisposalError as exc:
                errors.extend(exc.errors)

    async def _close_active_scopes_async(self, errors: List[BaseException]) -> None:
        for scope in reversed(list(self._active_scopes)):
            if scope.closed:
                if scope in self._active_scopes:
                    self._active_scopes.remove(scope)
                continue
            scope.closed = True
            self._active_scopes.remove(scope)
            try:
                await self._adispose_values(scope.created)
            except DisposalError as exc:
                errors.extend(exc.errors)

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
        if self._closing:
            current = asyncio.current_task()
            if self._close_task is not None and self._close_task is not current:
                await asyncio.shield(self._close_task)
            return

        self._closing = True
        self._close_task = asyncio.current_task()
        errors: List[BaseException] = []
        try:
            # Let in-flight singleton providers finish so a resource cannot be
            # created after shutdown and escape disposal. _create_async will
            # dispose values that finish while the container is closing.
            tasks = list(self._singleton_tasks.values())
            if tasks:
                results = await asyncio.shield(
                    asyncio.gather(*tasks, return_exceptions=True)
                )
                errors.extend(
                    result
                    for result in results
                    if isinstance(result, BaseException)
                    and not isinstance(result, asyncio.CancelledError)
                    and not isinstance(result, ContainerClosedError)
                )

            await self._close_active_scopes_async(errors)
            await self._adispose_values(
                [self._singletons[key] for key in reversed(list(self._owned_singletons))]
            )
        except DisposalError as exc:
            errors.extend(exc.errors)
        finally:
            self._closed = True
            self._closing = False
            self._close_task = None
        if errors:
            raise DisposalError("Container disposal failed", errors)

    def close(self) -> None:
        if self._closed:
            return
        self._closing = True
        errors: List[BaseException] = []
        try:
            # A synchronous close cannot await async providers. Cancel them;
            # _create_async still disposes any value that races to completion.
            for task in list(self._singleton_tasks.values()):
                task.cancel()
            self._close_active_scopes_sync(errors)
            try:
                self._dispose_values(
                    [self._singletons[key] for key in reversed(list(self._owned_singletons))]
                )
            except DisposalError as exc:
                errors.extend(exc.errors)
        finally:
            self._closed = True
            self._closing = False
        if errors:
            raise DisposalError("Container disposal failed", errors)
