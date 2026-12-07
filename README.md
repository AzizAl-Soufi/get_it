# getit-python

`getit-python` is a small, dependency-free Python service locator with explicit type-based resolution and three lifecycle policies: eager singleton, lazy singleton, and fresh factory. It is designed for applications that want a simple registry without adopting a large framework.

The package is currently maintained as a beta-quality library. The implementation is synchronous; it does not provide async factories, request scopes, named registrations, automatic constructor wiring, resource finalization, or framework-specific integrations.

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

This library deliberately keeps a global registry and service-locator API. That is convenient for small applications and integration seams, but explicit constructor injection or a scoped container may be a better fit for larger systems, concurrent request context, or applications needing deterministic cleanup.

## License

MIT; see [LICENSE](LICENSE).
