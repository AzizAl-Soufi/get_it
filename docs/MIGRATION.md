# Migration guide

## Existing `GetIt` users

The legacy `GetIt` API remains synchronous and process-global. Existing
registrations, decorators, dot notation, and `reset()` continue to work.
Synchronous resolution now raises `AsyncDependencyError` when a provider returns
an awaitable; use `Container.async_get()` for async providers.

## Application-owned containers

New applications should create `Container()` at the composition root. Register
instances with `owned=True` only when the container is responsible for closing
them. Use `async with container.scope("request")` for request-local values and
`async with GetItFastAPI(container)` in a FastAPI lifespan context. FastAPI is
optional: install `getit-python[fastapi]`.

`Container.close()` and `Container.aclose()` are idempotent. Scope cleanup is
LIFO and attempts every disposer; failures are reported as `DisposalError`.
Externally supplied instances are not closed unless explicitly marked owned.
