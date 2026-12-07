# Architecture

## Scope and contract

GetIt is a synchronous, process-global service locator. The implementation intentionally favors a small standard-library-only registry over constructor auto-wiring or framework-specific integration. It supports three registration policies:

- **Singleton:** an already-created instance stored by its concrete runtime type.
- **Lazy singleton:** a callable stored by a Python type and invoked on first resolution; the result is cached.
- **Factory:** a callable invoked for every resolution; results are not cached.

The recommended public API is `GetIt.get(ServiceType)`. The class-call, instance-call, and class-name dot-notation forms are compatibility conveniences.

## Implementation

`_GetItMeta` owns the registry maps, a reentrant lock, and the locator instance. `GetIt` is a thin instance-level proxy. Decorators register classes without wrapping or replacing the original class.

Registry selection and publication occur while holding the reentrant lock, but factory invocation does not. Each in-flight lazy registration has a condition that lets other threads wait without blocking unrelated singleton or factory resolutions. The result is published only if that registration is still current when the factory returns.

A thread-local resolution stack detects recursive resolution within one thread. A lock-protected wait-for graph extends this to cross-thread lazy initialization: when threads wait on each other, GetIt raises `CircularDependencyError` instead of deadlocking. If a lazy factory raises, its registration remains retryable and all current waiters receive the same failure. If `reset()` or re-registration occurs while a factory runs, the older result is returned to its initiating caller but is not republished over the newer registry state. `GetIt.reset()` clears all maps, cancels and wakes lazy waiters, and does not call disposal methods because no disposal protocol exists.

## Threading and lifecycle boundaries

Registration, reset, registry snapshots, singleton publication, and lazy state transitions are protected by the registry lock. Lazy and factory callables execute outside the global lock, so unrelated resolutions can proceed; the objects they create remain responsible for their own internal thread safety. The registry is global to the Python process and has no request, task, transaction, or nested scopes.

The library has no async API, resource finalization, named registrations, dependency graph compiler, or automatic constructor injection. These are intentionally documented as future product decisions rather than current capabilities.

## Testing contract

Tests should call `GetIt.reset()` before and after each isolated case. The suite covers registration, resolution, all lifecycles, overrides, errors, circular dependencies, failed initialization retry, concurrent lazy resolution, reset behavior, aliases, and integration patterns.

## Compatibility policy

The package declares Python `>=3.8` and currently tests Python 3.8–3.13. Python 3.14 is not claimed until it is added to the CI matrix and verified. The build requirement is bounded as `setuptools>=65.0,<77.0`: the lower bound provides the supported build features, while the upper bound keeps the legacy-compatible license metadata valid for Python 3.8 build environments during the setuptools metadata transition.
