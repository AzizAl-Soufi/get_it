# Architecture

## Scope and contract

GetIt is a synchronous, process-global service locator. The implementation intentionally favors a small standard-library-only registry over constructor auto-wiring or framework-specific integration. It supports three registration policies:

- **Singleton:** an already-created instance stored by its concrete runtime type.
- **Lazy singleton:** a callable stored by a Python type and invoked on first resolution; the result is cached.
- **Factory:** a callable invoked for every resolution; results are not cached.

The recommended public API is `GetIt.get(ServiceType)`. The class-call, instance-call, and class-name dot-notation forms are compatibility conveniences.

## Implementation

`_GetItMeta` owns the registry maps, a reentrant lock, and the locator instance. `GetIt` is a thin instance-level proxy. Decorators register classes without wrapping or replacing the original class.

Registry selection and lazy initialization occur while holding the reentrant lock. This prevents another thread from observing a removed lazy factory before its instance is published. Factory invocation is also performed under the lock to preserve deterministic registry/reset semantics; this is a deliberate simplicity trade-off and should be benchmarked before optimization.

A thread-local resolution stack detects recursive resolution and raises `CircularDependencyError` with the cycle path. If a lazy factory raises, its registration is restored so a later call can retry. `GetIt.reset()` clears all maps but does not call disposal methods because no disposal protocol exists.

## Threading and lifecycle boundaries

Registration, reset, singleton resolution, and lazy initialization are protected by the registry lock. Factories are fresh by contract, but the objects they create are responsible for their own internal thread safety. The registry is global to the Python process and has no request, task, transaction, or nested scopes.

The library has no async API, resource finalization, named registrations, dependency graph compiler, or automatic constructor injection. These are intentionally documented as future product decisions rather than current capabilities.

## Testing contract

Tests should call `GetIt.reset()` before and after each isolated case. The suite covers registration, resolution, all lifecycles, overrides, errors, circular dependencies, failed initialization retry, concurrent lazy resolution, reset behavior, aliases, and integration patterns.

## Compatibility policy

The package declares Python `>=3.8` and currently tests Python 3.8–3.13. Python 3.14 is not claimed until it is added to the CI matrix and verified. The build requirement is bounded as `setuptools>=65.0,<77.0`: the lower bound provides the supported build features, while the upper bound keeps the legacy-compatible license metadata valid for Python 3.8 build environments during the setuptools metadata transition.
