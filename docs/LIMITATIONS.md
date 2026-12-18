# Scope and limitations

The package has two APIs with different responsibilities. `GetIt` is the legacy process-wide registry. `Container` is the application-owned API for scopes, async providers, named values, and cleanup.

## `GetIt` limitations

The legacy API remains deliberately small and synchronous:

- It stores registrations in one process-wide registry.
- It does not create request, task, or nested scopes.
- It does not resolve string names or named registrations.
- It does not inspect constructors or inject constructor arguments.
- It does not own resources and `reset()` does not call `close()` or `aclose()`.
- It does not await async providers. Resolving one raises `AsyncDependencyError`.

Use `Container` instead of extending the global registry when an application needs any of these boundaries.

## `Container` limitations

`Container` covers the application-owned cases, but it does not try to be a full dependency-injection framework:

- `register_auto()` uses annotated constructor parameters and synchronous `get()` calls. Classes with async constructor dependencies need an explicit async provider.
- Autowiring does not inspect arbitrary factory functions, dataclasses, protocols, or unannotated required parameters.
- Named registrations use exact string keys. The container does not provide aliases, wildcard lookup, or automatic name-to-type conversion.
- The container does not build or validate a dependency graph before resolution. A recursive provider chain fails while it is being resolved.
- Providers are called by the container, but the objects they return must provide their own thread safety.
- Only values registered or created with `owned=True` are closed by the container. Externally managed values remain the caller's responsibility.
- There is no transaction or rollback mechanism for a group of registrations.

## FastAPI integration limitations

The optional FastAPI module contains two helpers. `GetItFastAPI` closes the application-owned container during lifespan shutdown, and `depends()` resolves one dependency through `async_get()`.

It does not:

- create a scope for every request automatically;
- register routes, middleware, or application state;
- manage database sessions or transactions;
- convert a global `GetIt` registry into a request-scoped container.

For request-local values, open `container.scope()` in a generator dependency. The complete pattern is in [FASTAPI.md](FASTAPI.md).

## Supported Python versions

The project declares Python `>=3.8` and tests Python 3.8 through 3.13 in CI. Python 3.14 is not part of the supported matrix until it is tested there.
