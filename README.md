# getit-python

`getit-python` provides two dependency-registration APIs:

- `GetIt` is the original process-wide registry. It is synchronous and keeps the existing decorator-based API.
- `Container` is application-owned. It supports async providers, task-local scopes, and explicit cleanup.

The core package has no runtime dependencies. FastAPI helpers are available through the optional `fastapi` extra.

## Install

```bash
python -m pip install getit-python
```

The distribution is named `getit-python`; the import package is `get_it`.

## The `GetIt` API

Decorators register classes by type. A singleton is created at decoration time, a lazy singleton is created on first lookup, and a factory creates a new object for each lookup.

```python
from get_it import GetIt, factory, lazy_singleton, singleton


@singleton
class AppConfig:
    debug = False


@lazy_singleton
class Settings:
    def __init__(self):
        self.environment = "production"


@factory
class RequestContext:
    def __init__(self):
        self.values = {}


settings = GetIt.get(Settings)
first = GetIt.get(RequestContext)
second = GetIt.get(RequestContext)

assert settings.environment == "production"
assert first is not second
```

Runtime registration is also available:

```python
class Logger:
    pass


GetIt.register_singleton(Logger())
logger = GetIt.get(Logger)
```

Use `GetIt.reset()` in test teardown when a test modifies the global registry. Registering the same type again replaces the previous registration and emits `DependencyOverrideWarning`. A circular dependency raises `CircularDependencyError` with the detected path.

`GetIt.get(ServiceType)` is the preferred lookup form. The call and dot-notation forms remain available for compatibility, but dot notation depends on the registered class name:

```python
service = GetIt.get(ServiceType)
service = GetIt(ServiceType)
service = GetIt().ServiceType
```

## The `Container` API

Create a container at the application composition root when the dependency graph should belong to the application rather than to a process-wide registry.

```python
from get_it import Container


class RequestContext:
    pass


class Handler:
    pass


container = Container()
container.register_scoped(RequestContext, RequestContext)
container.register_transient(Handler, Handler, owned=False)

with container.scope("request"):
    context = container.get(RequestContext)
    assert context is container.get(RequestContext)

first = container.get(Handler)
second = container.get(Handler)
assert first is not second
```

The registration helpers map to these lifetimes:

| Method | Lifetime | Provider calls |
| --- | --- | --- |
| `register_singleton(instance)` | Singleton | The instance already exists |
| `register(..., lifetime="singleton")` | Singleton | Once, on first lookup |
| `register_scoped(...)` | Scoped | Once per active scope |
| `register_transient(...)` | Transient | Every lookup |

Container also supports named registrations when a type is not the right key:

```python
container.register_named("primary_database", create_database)
database = container.get_named("primary_database")
```

For simple synchronous classes, `register_auto` resolves annotated constructor parameters from the same container:

```python
class Repository:
    pass


class Service:
    def __init__(self, repository: Repository):
        self.repository = repository


container.register_singleton(Repository(), owned=False)
container.register_auto(Service, owned=False)
service = container.get(Service)
```

Autowiring is limited to annotated synchronous constructors. Its constructor plan is inspected when `register_auto` is called, not on every lookup. Use `container.validate_graph()` after registration to catch missing required bindings and cycles between autowired classes. Use `container.validate_graph(raise_on_error=False)` in CI when a structured `GraphValidationReport` is more useful than the first exception. `container.describe_graph()` returns registration metadata for diagnostics. Use an explicit provider for async construction or more involved setup.

Providers may be synchronous or asynchronous. Use `async_get` for an async provider:

```python
import asyncio

from get_it import Container


class Client:
    pass


async def create_client():
    return Client()


async def main():
    container = Container()
    container.register(Client, create_client)
    client = await container.async_get(Client)
    assert isinstance(client, Client)


asyncio.run(main())
```

Set `owned=True` when the container should close a singleton or scoped value during `close()` or `aclose()`. Transient values cannot be owned automatically because their usage lifetime is not known; use `owned=False` (the default) and close them explicitly, or register the resource as scoped. Scope values are disposed when the scope exits, and any still-open scopes are also disposed when the container closes. Cleanup runs in reverse creation order; if more than one disposer fails, `DisposalError` contains the errors. Shutdown rejects new resolutions and waits for in-flight async singleton providers before completing.

The optional FastAPI integration provides lifespan and dependency helpers:

```bash
python -m pip install "getit-python[fastapi]"
```

See [docs/FASTAPI.md](docs/FASTAPI.md) for FastAPI examples and [docs/MIGRATION.md](docs/MIGRATION.md) for guidance when moving from `GetIt` to `Container`.

## Scope and limitations

The legacy `GetIt` registry remains process-wide and does not provide named registrations, constructor injection, request scopes, or resource ownership. `Container` provides the application-owned alternatives, but it still does not inspect arbitrary factories, create request scopes automatically in FastAPI, manage transactions, or close values that were not registered as owned. See [docs/LIMITATIONS.md](docs/LIMITATIONS.md) for the full list.

## Benchmark

Run the local resolution benchmark with:

```bash
python benchmarks/resolve_overhead.py
```

It compares the legacy singleton and factory lookups with `Container` singleton, scoped, transient, named, and constructor-autowired lookups. Set `BENCHMARK_NUMBER` or `BENCHMARK_REPEAT` to change the sample size. Results depend on the interpreter and machine, so use the script to compare changes on the same setup rather than as a cross-machine performance claim.

Profile the cached autowiring path with the standard-library profiler:

```bash
PROFILE_NUMBER=10000 python benchmarks/profile_autowiring.py
```

The recorded v1.3.0 run is documented in [docs/PROFILE_V1.3.0.md](docs/PROFILE_V1.3.0.md).

## Development

```bash
python -m pip install -e ".[dev]"
python -m pytest
ruff check .
mypy get_it
python -m build
python -m twine check dist/*
pip-audit --local
```

CI tests Python 3.8 through 3.13 and also runs linting, type checking, packaging validation, and dependency auditing.

## License

MIT; see [LICENSE](LICENSE).
