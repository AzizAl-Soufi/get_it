# Changelog

All notable changes to the GetIt project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed

- Fixed a concurrent lazy-singleton publication race.
- Added circular dependency diagnostics and retry-safe lazy initialization failures.
- Made registration overrides emit `DependencyOverrideWarning`.

### Changed

- Added CI, packaging validation, security guidance, and accurate examples.

## [1.0.0] - 2026-06-18

### Added

- Initial public release of GetIt dependency injection library
- Metaclass-based service locator pattern for Python DI containers
- Three lifecycle management patterns:
  - `@singleton()` - Eager instantiation with single instance caching
  - `@lazy_singleton()` - Deferred instantiation with thread-safe double-checked locking
  - `@factory()` - Fresh instance creation per call
- Thread-safe registry management using RLock (reentrant locking)
- Custom exception hierarchy:
  - `GetItException` - Base exception
  - `DependencyNotRegisteredError` - Raised when dependency not found
  - `InvalidDependencyTypeError` - Raised on invalid registration
  - `DependencyOverrideWarning` - Warning when overriding existing dependency
- Four dependency resolution strategies:
  - Dot-notation access (`GetIt.Service.Repository.Database`)
  - Instance call syntax (`GetIt("Service.Repository")`)
  - Metaclass invocation (`GetIt.Service()`)
  - Explicit get method (`GetIt.get("Service.Repository")`)
- Type hints with `@overload` support for IDE autocomplete
- PEP 561 type information marker (`py.typed`)
- Comprehensive documentation:
  - README.md with quick start and integration examples
  - ARCHITECTURE.md with design patterns and performance analysis
  - EXAMPLES.md with production and testing patterns
  - CONTRIBUTING.md with development guidelines
- Full test suite (30 tests, 100% pass rate):
  - Singleton registration and caching
  - Lazy singleton deferred initialization with thread safety
  - Factory fresh instance creation
  - Dependency resolution and chaining
  - Error handling and validation
  - Thread safety verification
  - Container reset and cleanup
  - Registry introspection
  - Integration with Flask and FastAPI
- PEP 517 build system configuration
- Support for Python 3.8+

### Technical Features

- Metaclass-based state management with double-checked locking pattern
- Automatic error messages showing available registered types
- Structured logging for debugging (INFO and DEBUG levels)
- Registry snapshot for introspection (`GetIt._get_registry_snapshot()`)
- Polymorphic dependency resolution with type validation
- No external dependencies (uses only Python standard library)

### Documentation Examples

- Basic declarative registration patterns
- Dependency chains and nested resolution
- Conditional registration and resolution
- Performance optimization techniques
- Type checking with `TYPE_CHECKING` guard
- Test isolation patterns with pytest
- Parametrized testing examples
- Flask and FastAPI integration examples
- Production deployment considerations
- Anti-patterns to avoid (circular dependencies, blocking operations, hot path registration)

### Fixed

- N/A (Initial release)

### Changed

- N/A (Initial release)

### Deprecated

- N/A (Initial release)

### Removed

- N/A (Initial release)

### Security

- N/A (Initial release)

---

## Future Versions

### Planned for 1.1.0

- Module-level registration decorators for automatic discovery
- Async factory support for coroutine-based factories
- Middleware-style interceptors for dependency resolution
- Performance benchmarking tools
- Enhanced logging with structured formats

### Considered for 2.0.0

- Plugin system for extending functionality
- Context managers for scoped registration
- Named instances and aliases
- Cross-container dependencies

---

## Upgrade Guide

### Migrating to GetIt 1.0

GetIt is a brand new library - no upgrade path from previous versions.

See [CONTRIBUTING.md](CONTRIBUTING.md) for development setup and testing requirements.
