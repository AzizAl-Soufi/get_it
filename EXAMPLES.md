# Examples

The executable examples are in [`examples/basic.py`](examples/basic.py) and [`examples/testing.py`](examples/testing.py).

## Flask and FastAPI

GetIt can be called from Flask or FastAPI application code because it has no framework dependency. The project does not ship official adapters, lifecycle hooks, request scopes, or framework plugins. Register services during application startup and resolve them inside handlers. Do not register services per request, and use the framework's own request context for request-local state.

```python
# FastAPI handler pattern; FastAPI is an application dependency.
from fastapi import FastAPI
from get_it import GetIt

app = FastAPI()

@app.get("/health")
async def health() -> dict[str, str]:
    service = GetIt.get(HealthService)
    return {"status": service.status()}
```

For Flask, use the equivalent synchronous route calling `GetIt.get(ServiceType)`. These are integration patterns, not tested first-party integrations.

## Background workers

Register process-wide clients during worker startup and use `@factory` for short-lived mutable objects. Call `GetIt.reset()` in test teardown. `reset()` is not a substitute for worker shutdown or resource finalization because this release has no disposal protocol.

## Error handling

Missing registrations raise `DependencyNotRegisteredError`. Invalid types or factories raise `InvalidDependencyTypeError`. Recursive lazy resolution raises `CircularDependencyError` with the detected path. Override registrations emit `DependencyOverrideWarning`.
