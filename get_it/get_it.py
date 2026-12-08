"""
Service Locator and Dependency Injection Container.

This module provides a robust, thread-safe dependency injection framework
suitable for production WSGI/ASGI applications. It supports multiple lifecycle
management strategies: eager singletons, lazy singletons, and factory patterns.

The implementation uses a metaclass architecture to eliminate circular imports
and provide clean dot-notation access for resolved dependencies. All operations
are protected by lock mechanisms to guarantee thread safety under concurrent load.

Key Features:
- Thread-safe singleton caching with per-registration initialization state
- Lazy initialization outside the global registry lock
- Flexible declarative and imperative registration patterns
- Full type hint support for IDE autocomplete and static analysis
- Zero circular import overhead through runtime resolution

Example:
    Basic registration and resolution:

        from get_it import GetIt, LazySingleton

        @LazySingleton
        class DatabaseService:
            def __init__(self):
                self.connected = False

            def connect(self):
                self.connected = True

        # Resolution via dot-notation
        service: DatabaseService = GetIt().DatabaseService
        service.connect()

        # Resolution via type lookup
        service = GetIt().get(DatabaseService)

Thread Safety:
    Registry mutations and publication are protected by an RLock. Lazy factories
    run outside that global lock; concurrent resolutions wait on a per-registration
    condition and receive the one published instance.
"""

from __future__ import annotations

import inspect
import logging
import threading
import warnings
from typing import Any, Callable, Dict, List, Optional, Type, TypeVar, cast, overload

T = TypeVar("T")
_logger = logging.getLogger(__name__)


class _LazyInitialization:
    """Track one in-flight lazy initialization and its waiters."""

    def __init__(self, factory: Callable[..., Any], lock: threading.RLock) -> None:
        self.factory = factory
        self.condition = threading.Condition(lock)
        self.owner_thread_id = threading.get_ident()
        self.error: Optional[BaseException] = None
        self.cancelled = False


class GetItException(Exception):
    """Base exception for all GetIt-related errors."""
    pass


class DependencyNotRegisteredError(GetItException):
    """Raised when attempting to resolve a dependency that has not been registered."""
    pass


class InvalidDependencyTypeError(GetItException):
    """Raised when an invalid type is provided for registration or resolution."""
    pass


class DependencyOverrideWarning(UserWarning):
    """Warning issued when a dependency registration is overwritten."""


class CircularDependencyError(GetItException):
    """Raised when resolving a dependency recursively reaches the same type."""

    pass


class AsyncDependencyError(GetItException):
    """Raised when an async provider is used through synchronous resolution."""

    pass


class _GetItMeta(type):
    """
    Metaclass implementing the core service locator and DI container logic.

    Responsibilities:
    - Manage three separate storage layers (singletons, lazy singletons, factories)
    - Ensure thread-safe access with a registry lock and per-lazy conditions
    - Provide polymorphic call handling for instance initialization, registration, and resolution
    - Support attribute-based dependency resolution via __getattr__

    State Management:
    The metaclass maintains separate dictionaries to support different lifecycle strategies.
    Each type is associated with exactly one lifecycle strategy; re-registering a type
    under a different strategy will overwrite the previous registration with a warning.

    Thread Safety:
    Registry mutations and publication use the registry lock. Lazy singleton
    factories run outside that lock while waiters use a per-registration condition.
    """

    _singletons: Dict[Type[Any], Any] = {}
    _lazy_singletons: Dict[Type[Any], Callable[..., Any]] = {}
    _factories: Dict[Type[Any], Callable[..., Any]] = {}
    _lock = threading.RLock()
    _lazy_initializations: Dict[Type[Any], _LazyInitialization] = {}
    _wait_for: Dict[int, int] = {}
    _wait_for_types: Dict[int, Type[Any]] = {}
    _locator_instance: Optional[GetIt] = None
    _resolution_state = threading.local()

    @overload
    def __call__(cls) -> GetIt:
        """Initialize and return the singleton locator instance."""
        ...

    @overload
    def __call__(cls, type_to_fetch: Type[T]) -> T:
        """Resolve a registered dependency by type."""
        ...

    @overload
    def __call__(
        cls,
        type_to_fetch: Type[T],
        factory: Callable[..., T],
    ) -> None:
        """Register a lazy singleton with a factory function."""
        ...

    def __call__(cls, *args: Any, **kwargs: Any) -> Any:
        """
        Polymorphic call handler supporting three distinct modes.

        Modes:
        1. Locator Initialization: `GetIt()` returns the singleton locator instance.
        2. Resolution: `GetIt(SomeType)` retrieves the resolved dependency.
        3. Registration: `GetIt(SomeType, factory_func)` registers a lazy singleton.

        Returns:
            GetIt: The singleton locator instance (mode 1).
            Any: The resolved dependency (mode 2).
            None: After registration completion (mode 3).

        Raises:
            InvalidDependencyTypeError: If the type argument is invalid.
            DependencyNotRegisteredError: If resolution is attempted for an unregistered type.
        """
        # Mode 1: Locator initialization
        if not args and not kwargs:
            with cls._lock:
                if cls._locator_instance is None:
                    cls._locator_instance = super().__call__()
                return cls._locator_instance

        # Extract and validate arguments
        if not args:
            raise InvalidDependencyTypeError(
                "GetIt requires at least one positional argument (the type to resolve or register)."
            )

        type_to_fetch = args[0]
        if not isinstance(type_to_fetch, type):
            raise InvalidDependencyTypeError(
                f"First argument must be a type, got {type(type_to_fetch).__name__}: {type_to_fetch}"
            )

        factory = args[1] if len(args) > 1 else kwargs.get("factory")

        # Mode 3: Registration
        if factory is not None:
            if not callable(factory):
                raise InvalidDependencyTypeError(
                    f"Factory must be callable, got {type(factory).__name__}"
                )
            cls.register_lazy_singleton(type_to_fetch, factory)
            return None

        # Mode 2: Resolution
        return cls._resolve(type_to_fetch)

    def register_singleton(cls, instance: Any) -> None:
        """
        Register an already-instantiated object as a global singleton.

        The instance type is extracted from the object's runtime class.
        If a dependency of the same type is already registered, a warning is logged
        and the previous registration is overwritten.

        Args:
            instance: The pre-initialized object to register globally.

        Raises:
            InvalidDependencyTypeError: If instance is None or not an object.

        Example:
            database = DatabaseService()
            GetIt.register_singleton(database)
        """
        if instance is None:
            raise InvalidDependencyTypeError("Cannot register None as a singleton instance.")

        with cls._lock:
            instance_type = type(instance)
            if (
                instance_type in cls._singletons
                or instance_type in cls._lazy_singletons
                or instance_type in cls._factories
            ):
                warnings.warn(
                    f"Overwriting registration for type '{instance_type.__name__}'.",
                    DependencyOverrideWarning,
                    stacklevel=2,
                )

            cls._singletons[instance_type] = instance
            # Ensure the type is not registered as lazy or factory
            cls._lazy_singletons.pop(instance_type, None)
            cls._factories.pop(instance_type, None)

            _logger.debug(f"Registered singleton: {instance_type.__qualname__}")

    def register_lazy_singleton(
        cls,
        type_to_register: Type[T],
        factory: Callable[..., T],
    ) -> None:
        """
        Register a factory function to build a singleton upon first access.

        The factory is invoked exactly once during the first resolution attempt.
        Subsequent accesses return the cached instance. This pattern is ideal for
        expensive initialization (database connections, network I/O, etc.) that
        should be deferred until actually needed.

        Args:
            type_to_register: The type to associate with this lazy singleton.
            factory: A callable that returns an instance of type_to_register.

        Raises:
            InvalidDependencyTypeError: If arguments are invalid types.

        Example:
            def create_db() -> DatabaseService:
                db = DatabaseService()
                db.connect()
                return db

            GetIt.register_lazy_singleton(DatabaseService, create_db)
        """
        if not isinstance(type_to_register, type):
            raise InvalidDependencyTypeError(
                f"type_to_register must be a type, got {type(type_to_register).__name__}"
            )
        if not callable(factory):
            raise InvalidDependencyTypeError(
                f"Factory must be callable, got {type(factory).__name__}"
            )

        with cls._lock:
            if (
                type_to_register in cls._singletons
                or type_to_register in cls._lazy_singletons
                or type_to_register in cls._factories
            ):
                warnings.warn(
                    f"Overwriting registration for type '{type_to_register.__name__}'.",
                    DependencyOverrideWarning,
                    stacklevel=2,
                )
            cls._lazy_singletons[type_to_register] = factory
            # Ensure the type is not registered as singleton or factory
            cls._singletons.pop(type_to_register, None)
            cls._factories.pop(type_to_register, None)

            _logger.debug(
                f"Registered lazy singleton: {type_to_register.__qualname__} "
                f"with factory: {factory.__qualname__ if hasattr(factory, '__qualname__') else 'lambda'}"
            )

    def register_factory(
        cls,
        type_to_register: Type[T],
        factory: Callable[..., T],
    ) -> None:
        """
        Register a factory to produce a fresh instance on every resolution.

        Unlike lazy singletons, factory registrations create a new instance
        for each access request. This is suitable for stateful objects that
        should not be shared (request handlers, temporary buffers, etc.).

        Args:
            type_to_register: The type to associate with this factory.
            factory: A callable that returns a new instance of type_to_register.

        Raises:
            InvalidDependencyTypeError: If arguments are invalid types.

        Example:
            def create_request_context() -> RequestContext:
                return RequestContext()

            GetIt.register_factory(RequestContext, create_request_context)
        """
        if not isinstance(type_to_register, type):
            raise InvalidDependencyTypeError(
                f"type_to_register must be a type, got {type(type_to_register).__name__}"
            )
        if not callable(factory):
            raise InvalidDependencyTypeError(
                f"Factory must be callable, got {type(factory).__name__}"
            )

        with cls._lock:
            if (
                type_to_register in cls._singletons
                or type_to_register in cls._lazy_singletons
                or type_to_register in cls._factories
            ):
                warnings.warn(
                    f"Overwriting registration for type '{type_to_register.__name__}'.",
                    DependencyOverrideWarning,
                    stacklevel=2,
                )
            cls._factories[type_to_register] = factory
            # Ensure the type is not registered as singleton or lazy singleton
            cls._singletons.pop(type_to_register, None)
            cls._lazy_singletons.pop(type_to_register, None)

            _logger.debug(
                f"Registered factory: {type_to_register.__qualname__} "
                f"with factory: {factory.__qualname__ if hasattr(factory, '__qualname__') else 'lambda'}"
            )

    def get(cls, type_to_fetch: Type[T]) -> T:
        """
        Retrieve a registered dependency by its type.

        This is the primary public API for explicit, type-safe dependency resolution.
        It delegates to the internal _resolve method which checks singletons,
        lazy singletons, and factories in order.

        Args:
            type_to_fetch: The type of dependency to resolve.

        Returns:
            An instance of type_to_fetch.

        Raises:
            DependencyNotRegisteredError: If the type has not been registered.

        Example:
            service: DatabaseService = GetIt.get(DatabaseService)
        """
        return cls._resolve(type_to_fetch)

    def _register_wait(cls, type_to_fetch: Type[Any], owner_thread_id: int) -> None:
        """Register a wait edge and reject a cross-thread dependency cycle."""
        waiter_thread_id = threading.get_ident()
        cls._wait_for[waiter_thread_id] = owner_thread_id
        cls._wait_for_types[waiter_thread_id] = type_to_fetch

        path = [waiter_thread_id]
        current = owner_thread_id
        while True:
            if current == waiter_thread_id:
                names = [
                    cls._wait_for_types.get(thread_id, type_to_fetch).__qualname__
                    for thread_id in path
                ]
                names.append(type_to_fetch.__qualname__)
                cls._wait_for.pop(waiter_thread_id, None)
                cls._wait_for_types.pop(waiter_thread_id, None)
                raise CircularDependencyError(
                    "Cross-thread circular dependency detected: "
                    + " -> ".join(names)
                )
            if current not in cls._wait_for:
                return
            path.append(current)
            current = cls._wait_for[current]

    def _clear_wait(cls) -> None:
        """Remove the current thread's wait edge, if any."""
        waiter_thread_id = threading.get_ident()
        cls._wait_for.pop(waiter_thread_id, None)
        cls._wait_for_types.pop(waiter_thread_id, None)

    def reset(cls) -> None:
        """
        Clear all registered dependencies and reset the locator to a clean state.

        Critical for isolating unit tests. This method should be called in
        test teardown or setup to ensure no test pollution from previous tests.
        All cached instances are released and factories are purged.

        Thread Safety:
            This operation acquires the lock, clears registrations atomically, and
            wakes any lazy initializations that are waiting for publication.

        Example:
            @pytest.fixture
            def cleanup():
                yield
                GetIt.reset()
        """
        with cls._lock:
            cls._singletons.clear()
            cls._lazy_singletons.clear()
            cls._factories.clear()
            in_flight = list(cls._lazy_initializations.values())
            cls._lazy_initializations.clear()
            for initialization in in_flight:
                initialization.cancelled = True
                initialization.condition.notify_all()
            cls._wait_for.clear()
            cls._wait_for_types.clear()
            _logger.debug("GetIt container reset: all dependencies cleared")

    def _resolve(cls, type_to_fetch: Type[T]) -> T:
        """Resolve a dependency atomically and report recursive resolution clearly."""
        if not isinstance(type_to_fetch, type):
            raise InvalidDependencyTypeError(
                f"Dependency must be a type, got {type(type_to_fetch).__name__}"
            )

        resolving = getattr(cls._resolution_state, "types", None)
        if resolving is None:
            resolving = []
            cls._resolution_state.types = resolving
        if type_to_fetch in resolving:
            cycle = " -> ".join(t.__qualname__ for t in resolving + [type_to_fetch])
            raise CircularDependencyError(f"Circular dependency detected: {cycle}")

        resolving.append(type_to_fetch)
        try:
            lazy_initialization: Optional[_LazyInitialization] = None
            factory: Optional[Callable[..., Any]] = None
            while True:
                with cls._lock:
                    if type_to_fetch in cls._singletons:
                        return cast(T, cls._singletons[type_to_fetch])

                    factory = cls._lazy_singletons.get(type_to_fetch)
                    if factory is not None:
                        lazy_initialization = cls._lazy_initializations.get(type_to_fetch)
                        if lazy_initialization is not None:
                            cls._register_wait(
                                type_to_fetch,
                                lazy_initialization.owner_thread_id,
                            )
                            try:
                                lazy_initialization.condition.wait()
                            finally:
                                cls._clear_wait()
                            if lazy_initialization.error is not None:
                                raise lazy_initialization.error
                            if lazy_initialization.cancelled:
                                raise DependencyNotRegisteredError(
                                    f"Dependency '{type_to_fetch.__qualname__}' was "
                                    "cancelled by GetIt.reset()."
                                )
                            continue
                        lazy_initialization = _LazyInitialization(factory, cls._lock)
                        cls._lazy_initializations[type_to_fetch] = lazy_initialization
                        break

                    factory = cls._factories.get(type_to_fetch)
                    if factory is not None:
                        break

                    available_types = _get_available_types(cls)
                    raise DependencyNotRegisteredError(
                        f"Dependency Error: Type '{type_to_fetch.__qualname__}' is not registered. "
                        f"Available types: {available_types if available_types else 'none'}"
                    )

            assert factory is not None
            if lazy_initialization is None:
                # Factory registrations are fresh and are deliberately not cached.
                result = factory()
                if inspect.isawaitable(result):
                    close = getattr(result, "close", None)
                    if close is not None:
                        close()
                    raise AsyncDependencyError(
                        f"Provider for '{type_to_fetch.__qualname__}' is asynchronous; "
                        "synchronous GetIt.get() cannot await it."
                    )
                return cast(T, result)

            # Lazy factories run outside the registry lock.  This allows unrelated
            # singleton and factory resolutions to proceed while initialization runs.
            try:
                instance = factory()
                if inspect.isawaitable(instance):
                    close = getattr(instance, "close", None)
                    if close is not None:
                        close()
                    raise AsyncDependencyError(
                        f"Provider for '{type_to_fetch.__qualname__}' is asynchronous; "
                        "synchronous GetIt.get() cannot await it."
                    )
            except BaseException as exc:
                with cls._lock:
                    current = cls._lazy_initializations.get(type_to_fetch)
                    if current is lazy_initialization:
                        lazy_initialization.error = exc
                        cls._lazy_initializations.pop(type_to_fetch, None)
                        lazy_initialization.condition.notify_all()
                raise

            with cls._lock:
                current = cls._lazy_initializations.get(type_to_fetch)
                if current is lazy_initialization:
                    # A reset or re-registration may have changed the registry while
                    # the factory ran. Never overwrite that newer state.
                    if cls._lazy_singletons.get(type_to_fetch) is factory:
                        cls._lazy_singletons.pop(type_to_fetch, None)
                        cls._singletons[type_to_fetch] = instance
                    cls._lazy_initializations.pop(type_to_fetch, None)
                    lazy_initialization.condition.notify_all()
            return cast(T, instance)
        finally:
            resolving.pop()
            if not resolving:
                try:
                    del cls._resolution_state.types
                except AttributeError:
                    pass


    def __getattr__(cls, name: str) -> Any:
        """
        Resolve dependencies using dot-notation access.

        This enables clean, Flutter-style API: `get_it.DatabaseService`.
        The implementation performs a linear search through all registered types,
        matching by class name. This approach sacrifices some performance for
        flexibility, as it allows resolution without explicit type references.

        Args:
            name: The class name to search for.

        Returns:
            The resolved dependency instance.

        Raises:
            AttributeError: If no registered type matches the given name.

        Performance Note:
            This method is not as efficient as explicit type-based resolution.
            For performance-critical code paths, prefer GetIt.get(Type) or
            calling the instance directly.

        Example:
            service = GetIt().DatabaseService  # Searches by class name
        """
        with cls._lock:
            all_registered_types = _get_registered_types_snapshot(cls)

        for type_key in all_registered_types:
            if type_key.__name__ == name:
                return cls._resolve(type_key)

        available_types = _get_available_types(cls)
        raise AttributeError(
            f"Dependency Error: No registered type named '{name}'. "
            f"Available types: {available_types if available_types else 'none'}"
        )

    def _get_registry_snapshot(cls) -> Dict[str, List[str]]:
        """
        Return a snapshot of the current registry state.

        Useful for debugging and testing.

        Returns:
            A dictionary with keys 'singletons', 'lazy_singletons', and 'factories',
            each mapping to a list of registered type names.
        """
        with cls._lock:
            return {
                "singletons": [t.__name__ for t in cls._singletons.keys()],
                "lazy_singletons": [t.__name__ for t in cls._lazy_singletons.keys()],
                "factories": [t.__name__ for t in cls._factories.keys()],
            }


def _get_available_types(metaclass: _GetItMeta) -> str:
    """
    Format available registered types for error messages.

    Returns:
        A comma-separated string of registered type names, or 'none' if empty.
    """
    with metaclass._lock:
        all_types = _get_registered_types_snapshot(metaclass)
    if not all_types:
        return "none"
    return ", ".join(sorted([t.__name__ for t in all_types]))


def _get_registered_types_snapshot(metaclass: _GetItMeta) -> List[Type[Any]]:
    """Return registered types; callers should hold the registry lock."""
    return (
        list(metaclass._singletons.keys())
        + list(metaclass._lazy_singletons.keys())
        + list(metaclass._factories.keys())
    )


def _validate_target_class(target_class: Optional[Type[T]]) -> None:
    """
    Validate that a class is a proper type suitable for registration.

    Args:
        target_class: The class to validate.

    Raises:
        InvalidDependencyTypeError: If the class is invalid.
    """
    if target_class is None:
        raise InvalidDependencyTypeError("Target class cannot be None")
    if not isinstance(target_class, type):
        raise InvalidDependencyTypeError(
            f"Expected a type, got {type(target_class).__name__}: {target_class}"
        )


@overload
def singleton(target_class: Type[T]) -> Type[T]:
    """Register a class as an immediately-instantiated singleton."""
    ...


@overload
def singleton() -> Callable[[Type[T]], Type[T]]:
    """Return a decorator for singleton registration."""
    ...


def singleton(target_class: Optional[Type[T]] = None) -> Any:
    """
    Decorator to register a class as a globally shared, eager-loaded singleton.

    When this decorator is applied (typically at module import time), the target
    class is instantiated immediately and cached globally. All subsequent resolution
    requests return the exact same memory reference.

    Lifecycle:
    - Instantiation: Occurs at import time (decorator evaluation)
    - Caching: The instance is cached in _singletons immediately
    - Access: Every call returns the same cached instance
    - Memory: The instance lives for the entire application lifetime

    Warning - Server Startup Blocking:
        Singleton instantiation occurs synchronously during module import.
        If the class initialization includes expensive I/O (database connections,
        HTTP requests, file I/O), this will block server startup. For deferred
        initialization, use lazy_singleton instead.

    Args:
        target_class: The class to register. If None, returns a parameterized decorator.

    Returns:
        The unmodified input class (type hints are preserved).

    Raises:
        InvalidDependencyTypeError: If target_class is not a valid type.

    Example - Implicit:
        @singleton
        class Config:
            def __init__(self):
                self.loaded = True

    Example - Explicit (parameterized):
        @singleton()
        class Config:
            pass

    Example - Runtime registration:
        GetIt.register_singleton(Config())
    """

    def wrapper(inner_class: Type[T]) -> Type[T]:
        _validate_target_class(inner_class)
        instance = inner_class()
        GetIt.register_singleton(instance)
        _logger.info(f"Registered singleton: {inner_class.__qualname__}")
        return inner_class

    if target_class is not None:
        _validate_target_class(target_class)
        return wrapper(target_class)
    return wrapper


@overload
def lazy_singleton(target_class: Type[T]) -> Type[T]:
    """Register a class as a deferred lazy singleton."""
    ...


@overload
def lazy_singleton() -> Callable[[Type[T]], Type[T]]:
    """Return a decorator for lazy singleton registration."""
    ...


def lazy_singleton(target_class: Optional[Type[T]] = None) -> Any:
    """
    Decorator to register a class as a deferred lazy singleton.

    This is the recommended lifecycle for most backend services. The class is
    registered with a factory lambda that defers instantiation until the first
    access. This is critical for avoiding startup delays in WSGI/ASGI applications.

    Lifecycle:
    - Registration: Decorator stores the type and factory lambda (no instantiation)
    - Lazy Access: Upon first resolution, the factory is invoked exactly once
    - Caching: The factory is replaced by the instance in _singletons after success
    - Subsequent Access: Returns the cached instance
    - Memory: The instance lives for the entire application lifetime

    Thread Safety:
        The first-access factory runs outside the global registry lock. If multiple
        threads resolve concurrently, exactly one invokes the factory and waiters
        receive the same cached instance after publication.

    Args:
        target_class: The class to register. If None, returns a parameterized decorator.

    Returns:
        The unmodified input class (type hints are preserved).

    Raises:
        InvalidDependencyTypeError: If target_class is not a valid type.

    Example - Implicit:
        @lazy_singleton
        class DatabaseService:
            def __init__(self):
                self.connect()

        # Instantiation deferred until first access
        db: DatabaseService = GetIt().DatabaseService

    Example - Explicit (parameterized):
        @lazy_singleton()
        class DatabaseService:
            pass

    Example - Runtime registration:
        GetIt.register_lazy_singleton(DatabaseService, lambda: DatabaseService())
    """

    def wrapper(inner_class: Type[T]) -> Type[T]:
        _validate_target_class(inner_class)
        GetIt.register_lazy_singleton(
            inner_class,
            lambda: inner_class(),
        )
        _logger.info(f"Registered lazy singleton: {inner_class.__qualname__}")
        return inner_class

    if target_class is not None:
        _validate_target_class(target_class)
        return wrapper(target_class)
    return wrapper


@overload
def factory(target_class: Type[T]) -> Type[T]:
    """Register a class as a factory for fresh instances."""
    ...


@overload
def factory() -> Callable[[Type[T]], Type[T]]:
    """Return a decorator for factory registration."""
    ...


def factory(target_class: Optional[Type[T]] = None) -> Any:
    """
    Decorator to register a class as a factory for fresh instances.

    Each resolution request creates and returns a brand-new instance. This is
    ideal for stateful objects with request-scoped lifetimes, such as HTTP
    request handlers, temporary buffers, or transaction contexts.

    Lifecycle:
    - Registration: Decorator stores the type and factory lambda
    - Access: Each call to GetIt(Type) or get_it.get(Type) invokes the factory
    - Instantiation: A new instance is created and returned immediately
    - Memory: No caching; instances are eligible for garbage collection after use

    Args:
        target_class: The class to register. If None, returns a parameterized decorator.

    Returns:
        The unmodified input class (type hints are preserved).

    Raises:
        InvalidDependencyTypeError: If target_class is not a valid type.

    Example - Implicit:
        @factory
        class RequestContext:
            def __init__(self):
                self.data = {}

        # Each call creates a new instance
        ctx1: RequestContext = GetIt().RequestContext
        ctx2: RequestContext = GetIt().RequestContext
        assert ctx1 is not ctx2  # Different instances

    Example - Explicit (parameterized):
        @factory()
        class RequestContext:
            pass

    Example - Runtime registration:
        GetIt.register_factory(RequestContext, lambda: RequestContext())
    """

    def wrapper(inner_class: Type[T]) -> Type[T]:
        _validate_target_class(inner_class)
        GetIt.register_factory(
            inner_class,
            lambda: inner_class(),
        )
        _logger.info(f"Registered factory: {inner_class.__qualname__}")
        return inner_class

    if target_class is not None:
        _validate_target_class(target_class)
        return wrapper(target_class)
    return wrapper


# Aliases for different naming conventions
Singleton = singleton
lazySingleton = lazy_singleton
LazySingleton = lazy_singleton
Factory = factory


class GetIt(metaclass=_GetItMeta):
    """
    Service Locator and Dependency Injection Container.

    This is the primary public API for dependency injection. It acts as a proxy
    that routes all instance initialization, dependency resolution, and registration
    operations to the metaclass state. The architecture completely eliminates
    circular import problems by deferring dependency resolution to runtime.

    The implementation protects registry state with an RLock. Lazy factories run
    outside that global lock, while per-registration conditions ensure one
    initializer and consistent publication for concurrent WSGI/ASGI access.

    Public API - Class Methods:

        instance() -> GetIt:
            Get the singleton locator instance.

        get(Type[T]) -> T:
            Retrieve a dependency by explicit type.

        register_singleton(instance) -> None:
            Register a pre-instantiated object.

        register_lazy_singleton(Type[T], factory) -> None:
            Register a lazy singleton with a factory.

        register_factory(Type[T], factory) -> None:
            Register a factory for fresh instances.

        reset() -> None:
            Clear all dependencies (for testing).

    Public API - Instance Methods:
        All class methods are also available on instances for fluent API support.

    Public API - Dot-Notation:
        GetIt().ServiceName resolves by matching the class name.

    Public API - Callable:
        GetIt(ServiceType) resolves by explicit type.
        GetIt(ServiceType, factory) registers a lazy singleton.

    Architecture Notes:

    Metaclass Pattern:
        The metaclass (_GetItMeta) maintains all state (singletons, lazy singletons,
        factories) and handles call polymorphism. Class methods delegate to the
        metaclass, creating a clean separation between public API and implementation.

    Type Checking for IDE Autocomplete:
        To enable Flutter-style dot-notation with full IDE autocomplete support,
        use TYPE_CHECKING blocks to explicitly map service types. At runtime,
        __getattr__ gracefully resolves by name matching.

    Thread Safety Model:
        Registry reads and writes use RLock-protected snapshots. Lazy singleton
        initialization uses a per-registration condition and publishes only if its
        registration is still current. Reset and re-registration cannot be undone
        by an older factory result.

    Example - Complete Registration and Resolution:

        from get_it import GetIt, lazy_singleton

        @lazy_singleton
        class AuthService:
            def authenticate(self, token: str) -> bool:
                return len(token) > 0

        @lazy_singleton
        class UserRepository:
            def __init__(self):
                self.auth: AuthService = GetIt().AuthService

            def get_user(self, user_id: int):
                return {"id": user_id, "name": "Test"}

        # Resolution
        def handle_request():
            repo: UserRepository = GetIt().get(UserRepository)
            user = repo.get_user(123)
            return user

    Example - Testing with Reset:

        import pytest

        @pytest.fixture(autouse=True)
        def cleanup_di():
            yield
            GetIt.reset()

        def test_user_service():
            user_service = UserService()
            GetIt.register_singleton(user_service)
            # Test code here
    """

    def __call__(self, type_to_fetch: Type[T]) -> T:
        """
        Resolve a dependency using instance call syntax.

        Delegates to the metaclass resolution logic.

        Args:
            type_to_fetch: The type of dependency to resolve.

        Returns:
            An instance of type_to_fetch.

        Example:
            get_it = GetIt()
            service: DatabaseService = get_it(DatabaseService)
        """
        return type(self)._resolve(type_to_fetch)

    def __getattr__(self, name: str) -> Any:
        """
        Resolve dependencies using dot-notation access on instance.

        This enables clean, Flutter-style API: `get_it.DatabaseService`.

        Args:
            name: The class name to search for.

        Returns:
            The resolved dependency instance.

        Example:
            get_it = GetIt()
            service = get_it.DatabaseService
        """
        return getattr(type(self), name)


__all__ = [
    "GetIt",
    "singleton",
    "Singleton",
    "lazy_singleton",
    "lazySingleton",
    "LazySingleton",
    "factory",
    "Factory",
    "GetItException",
    "DependencyNotRegisteredError",
    "InvalidDependencyTypeError",
    "DependencyOverrideWarning",
    "CircularDependencyError",
]
