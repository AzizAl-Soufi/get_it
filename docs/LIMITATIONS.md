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

- `register_auto()` uses annotated constructor parameters and synchronous `get()` calls. Its constructor plan is cached when registration occurs. Classes with async constructor dependencies need an explicit async provider.
- Autowiring does not inspect arbitrary factory functions, dataclasses, protocols, or unannotated required parameters.
- `validate_graph()` checks missing and circular dependencies declared by `register_auto()`. With `raise_on_error=False` it returns all findings in a `GraphValidationReport`; providers registered with `register()` or `register_named()` are opaque callables and cannot be inspected for dependencies.
- `describe_graph()` reports registration metadata and marks opaque providers with `dependencies_known=False`; it does not infer their implementation details.
- Named registrations use exact string keys. The container does not provide aliases, wildcard lookup, or automatic name-to-type conversion.
- The container does not infer a dependency graph for arbitrary provider callables. A recursive provider chain hidden inside such a callable fails while it is being resolved.
- Providers are called by the container, but the objects they return must provide their own thread safety.
- Only singleton and scoped values registered or created with `owned=True` are closed by the container. Transient values cannot be owned automatically because the container cannot know when their caller is finished; register them with `owned=False` and close them explicitly, or use a scoped lifetime. Externally managed values remain the caller's responsibility.
- `close()`/`aclose()` transition the container to a closing state, reject new resolutions, close active scopes, and handle singleton providers already in flight. A provider that finishes after shutdown starts is disposed instead of being published.
- There is no transaction or rollback mechanism for a group of registrations.

## FastAPI integration limitations

The optional FastAPI module contains three helpers. `GetItFastAPI` closes the application-owned container during lifespan shutdown, `depends()` resolves one dependency through `async_get()`, and `add_request_scope_middleware()` creates one task-local scope around each HTTP request.

It does not, by default:

- register routes, middleware, or application state;
- manage database sessions or transactions;
- convert a global `GetIt` registry into a request-scoped container.

Use `add_request_scope_middleware(app, container)` when every HTTP request should have one task-local scope. Without that middleware, open `container.scope()` explicitly in a generator dependency. The complete patterns are in [FASTAPI.md](FASTAPI.md).

## Supported Python versions

The project declares Python `>=3.8` and tests Python 3.8 through 3.13 in CI. Python 3.14 is not part of the supported matrix until it is tested there.
