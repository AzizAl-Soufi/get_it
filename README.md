# getit-python

`getit-python` is a small Python dependency-injection container. It provides type-based lookup, singleton/lazy/factory lifecycles, and an application-owned `Container` for async providers and scopes. FastAPI helpers are optional.

The package is in beta. The legacy `GetIt` API is synchronous and global. New applications can use the `Container` API for async providers, task-local scopes, and explicit resource cleanup.

## Install

```bash
python -m pip install getit-python
```

The import name is `get_it`:

```python
from get_it import GetIt, lazy_singleton

@lazy_singleton
class Settings:
    def __init__(self):
        self.environment = "production"

settings = GetIt.get(Settings)
assert settings.environment == "production"
```

## Lifecycles

Use `@singleton` for an instance created immediately, `@lazy_singleton` for an instance created on first resolution, and `@factory` for a new instance on every resolution.

```python
from get_it import GetIt, factory, singleton

@singleton
class AppConfig:
    debug = False

@factory
class RequestContext:
    def __init__(self):
        self.values = {}

first = GetIt.get(RequestContext)
second = GetIt.get(RequestContext)
assert first is not second
```

Runtime registration is also supported:

```python
class Logger:
    pass

GetIt.register_singleton(Logger())
logger = GetIt.get(Logger)
```

`GetIt.reset()` clears all registrations and is intended for test isolation. Re-registering a type replaces its prior registration and emits `DependencyOverrideWarning`. A recursive dependency chain raises `CircularDependencyError` with the detected path. Failed lazy initialization remains registered so a later resolution can retry it.

## Application-owned containers

Use `Container` when the application owns the dependency graph. The helper methods make the three lifetimes explicit:

```python
from get_it import Container

container = Container()
container.register_singleton(AppConfig(), owned=False)
container.register_scoped(RequestContext, RequestContext)
container.register_transient(Handler, Handler, owned=False)

with container.scope("request"):
    context = container.get(RequestContext)
```

`register_scoped` returns one value per active scope. `register_transient` calls its provider for every resolution. Both methods accept synchronous or asynchronous providers when used with `async_get`.

## Resolution APIs

The recommended API is `GetIt.get(ServiceType)`. `GetIt(ServiceType)`, `GetIt()(ServiceType)`, and dot notation such as `GetIt().Service` remain available for compatibility. Dot notation matches a registered class name and is less explicit; prefer type-based resolution in application code.

## Testing and development

```bash
python -m pip install -e ".[dev]"
python -m pytest
ruff check .
mypy get_it
python -m build
python -m twine check dist/*
pip-audit --local
```

The test suite includes unit, error, concurrency, reset, and circular-resolution coverage. CI runs the tests on Python 3.8 through 3.13, plus linting, typing, packaging, and dependency auditing. Python 3.14 is not claimed until it is included in the tested matrix.

## Design boundaries

The legacy global registry remains convenient for small applications. For concurrent request contexts or deterministic cleanup, use `Container`; see [docs/MIGRATION.md](docs/MIGRATION.md). The library does not perform automatic constructor injection or named registration.

## License

MIT; see [LICENSE](LICENSE).
