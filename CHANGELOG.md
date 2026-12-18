# Changelog

All notable changes are documented here. The project follows Semantic Versioning.

## [Unreleased]

## [1.2.0] - 2026-12-18

### Added

- Added named registrations through `Container.register_named()`.
- Added `Container.get_named()` and `Container.async_get_named()`.
- Added `Container.register_auto()` for synchronous constructor autowiring based on type annotations.
- Added a documented scope and limitations guide in `docs/LIMITATIONS.md`.
- Expanded the local resolution benchmark to compare legacy `GetIt` and `Container` lifetimes.

### Changed

- Clarified the boundaries of `GetIt`, `Container`, and the FastAPI helpers in the README and documentation.

## [1.1.0] - 2026-12-18

### Added

- Added `Container.register_scoped()` for one value per active scope.
- Added `Container.register_transient()` as an explicit name for per-resolution providers.
- Added application-owned async providers and task-local `ContextVar` scopes.
- Added explicit ownership-aware sync/async cleanup and `DisposalError` reporting.
- Added optional FastAPI lifespan and dependency helpers.
- Added migration guidance, FastAPI examples, and a reproducible resolution benchmark.

### Changed

- Synchronous legacy resolution rejects async providers with `AsyncDependencyError`.
- Standardized the tested support matrix at Python 3.8–3.13.

### Fixed

- Fixed concurrent lazy-singleton publication and retry behavior after factory failures.
- Run lazy and factory callables outside the global registry lock while preserving one lazy result for concurrent waiters.
- Prevent stale lazy results from overwriting a reset or re-registration.
- Protect dot-notation and available-type diagnostics with registry snapshots.
- Detect cross-thread lazy dependency cycles before they deadlock.
- Propagate factory failures to current waiters and cancel lazy waiters on reset.
- Added `CircularDependencyError` with a detected resolution path.
- Made registration overrides emit `DependencyOverrideWarning`.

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

This release did not provide string-name resolution, async factories, scopes, named registrations, constructor autowiring, disposal hooks, or official framework adapters.
