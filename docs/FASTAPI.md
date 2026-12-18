# FastAPI integration

Install the optional integration first:

```bash
python -m pip install "getit-python[fastapi]"
```

The integration contains two small helpers:

- `GetItFastAPI` closes the application-owned container at the end of the FastAPI lifespan.
- `depends(container, Type)` creates a FastAPI dependency that calls `container.async_get(Type)`.

## Application lifespan

Create the container once and attach it to the application lifespan. Mark a provider as `owned=True` when the container should close the returned resource during shutdown.

```python
from contextlib import asynccontextmanager

from fastapi import FastAPI

from get_it import Container
from get_it.integrations.fastapi import GetItFastAPI


class Database:
    async def aclose(self):
        print("database closed")


async def create_database():
    return Database()


container = Container()
container.register(Database, create_database, owned=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with GetItFastAPI(container):
        yield


app = FastAPI(lifespan=lifespan)
```

`GetItFastAPI` calls `container.aclose()` after the lifespan exits. It does not create request scopes or register providers for you.

## Injecting a service into a route

Use `depends` with FastAPI's `Depends`. The same singleton is returned for each request in this example.

```python
from fastapi import Depends, FastAPI

from get_it import Container
from get_it.integrations.fastapi import depends


class HealthService:
    def status(self) -> str:
        return "ok"


container = Container()
container.register(HealthService, HealthService, owned=False)
app = FastAPI()


@app.get("/health")
async def health(service: HealthService = Depends(depends(container, HealthService))):
    return {"status": service.status()}
```

The dependency is asynchronous because it uses `async_get`. FastAPI awaits it before calling the route handler.

## Request-scoped values

`GetItFastAPI` does not create a scope for every request. If a route needs request-local state, define a generator dependency that opens and closes a scope around the request.

```python
from typing import AsyncIterator

from fastapi import Depends, FastAPI

from get_it import Container


class RequestContext:
    def __init__(self, request_id: str = "generated"):
        self.request_id = request_id


container = Container()
container.register_scoped(RequestContext, RequestContext)
app = FastAPI()


async def request_context() -> AsyncIterator[RequestContext]:
    async with container.scope("request"):
        yield await container.async_get(RequestContext)


@app.get("/request-id")
async def request_id(context: RequestContext = Depends(request_context)):
    return {"request_id": context.request_id}
```

The scope is task-local. Two concurrent requests receive different `RequestContext` objects, and the scope is disposed when the dependency finishes.

## Ownership and cleanup

Register externally managed clients with `owned=False`, which is the default for `register_singleton`. Use `owned=True` only when this container is responsible for closing the value.

`Container.aclose()` prefers `aclose()` and falls back to `close()`. Cleanup errors are collected and raised as `DisposalError` after all owned values have been attempted.

For the general container API and migration notes, see [README.md](../README.md) and [MIGRATION.md](MIGRATION.md).
