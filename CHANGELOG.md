# Changelog

All notable changes are documented here. The project follows Semantic Versioning.

## [1.1.0] - 2026-12-18

### Added

- Added `Container.register_scoped()` for one value per active scope.
- Added `Container.register_transient()` as an explicit name for per-resolution providers.
- Promoted the async and scoped `Container` API from the release candidate to the stable release.

## [Unreleased]

- Expanded the local resolution benchmark to compare legacy `GetIt` and `Container` singleton, scoped, and transient lookups.

## [1.1.0] - 2026-12-18

### Added

- Application-owned `Container` with singleton, scoped, and transient lifetimes.
- Async provider resolution and task-local `ContextVar` scopes.
- Explicit ownership-aware sync/async cleanup and `DisposalError` reporting.
- Optional FastAPI lifespan and dependency helpers.
- Migration guidance and a reproducible resolution benchmark.

### Changed

- Synchronous legacy resolution rejects async providers with `AsyncDependencyError`.

### Fixed

- Fixed a concurrent lazy-singleton publication race.
- Added retry-safe lazy initialization after factory failures.
- Run lazy and factory callables outside the global registry lock while preserving
  single lazy publication for concurrent waiters.
- Prevent stale lazy results from overwriting a reset or re-registration.
- Protect dot-notation and available-type diagnostics with registry snapshots.
- Detect cross-thread lazy dependency cycles before they deadlock.
- Propagate factory failures to current waiters and cancel lazy waiters on reset.
- Add repeated registration/reset and concurrency stress coverage.
- Added `CircularDependencyError` with a detected resolution path.
- Made registration overrides emit `DependencyOverrideWarning`.

### Changed

- Added CI, packaging validation, security guidance, and implementation-accurate examples.
- Standardized development tooling on Ruff, mypy, pytest, build/twine, and pip-audit.
- Standardized the tested support matrix at Python 3.8–3.13.

## [1.0.0] - 2026-06-18

Initial public release of the synchronous `getit-python` service locator.

Supported public behavior in this release:

- `singleton`, `lazy_singleton`, and `factory` decorators, including their aliases.
- `GetIt.register_singleton(instance)`.
- `GetIt.register_lazy_singleton(Type, factory)`.
- `GetIt.register_factory(Type, factory)`.
- Type-based resolution through `GetIt.get(Type)`, `GetIt(Type)`, and `GetIt()(Type)`.
- Name-based dot notation such as `GetIt().Service`, matching registered Python class names.
- `GetIt.reset()` and `_get_registry_snapshot()`.
- Custom exceptions and `py.typed` package metadata.

This release does not provide string-name resolution, async factories, scopes, named registrations, constructor auto-wiring, disposal hooks, or official framework adapters.
