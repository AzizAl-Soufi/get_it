# Baseline audit

## Repository state

- Repository: `get_it`, nested under the supplied workspace directory.
- Branch: `main`, clean at audit start, commit `90b84a3`.
- Package: `getit-python` 1.0.0; import package `get_it`.
- Runtime used: CPython 3.14.7 on Windows.

## Architecture verified from source

The baseline package was a dependency-free synchronous service locator implemented by a metaclass. During this upgrade, a separate dependency-free `Container` was added for application-owned async/scoped lifecycles while the legacy API remains unchanged.

Public APIs are exported from `get_it/__init__.py`: `GetIt`, the three decorators and aliases, registration/resolution exceptions, and `GetIt.reset()`. There is no constructor injection, named registration, async provider, scope, disposal, ownership tracking, or FastAPI integration in this checkout.

## Verification

| Check | Result |
|---|---|
| `python -m pytest -q` | 41 passed |
| `python -m ruff check .` | passed |
| `python -m mypy get_it` | passed |
| `python -m build` | blocked by environment permission creating isolated venv `Include` directory |

The tests contain timing-based sleeps in several concurrency cases. They cover the current synchronous contract, including lazy singleton concurrency, retry, reset, registration races, and cross-thread cycle detection.

## Packaging

`pyproject.toml` uses setuptools, requires Python >=3.8, contains the `py.typed` marker, and declares development-only tooling. FastAPI is not a dependency or optional extra. The source distribution and wheel still need a successful non-isolated build and clean-install check in this environment.

## Initial risks

The global registry is unsuitable for concurrent application/request ownership without an application-owned container or scope. There is no resource cleanup contract, so the container cannot safely manage database clients or other closeable resources. The sync API cannot safely resolve async providers. Reset is test-oriented and clears registrations without disposal. These are product gaps rather than defects in the currently documented synchronous feature set.
