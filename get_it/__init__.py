"""
GetIt: Production-grade service locator and dependency injection container.

A thread-safe, feature-rich DI container for Python supporting singleton,
lazy singleton, and factory patterns with full type hint support.

Example:
    from get_it import GetIt, LazySingleton

    @LazySingleton
    class DatabaseService:
        def connect(self):
            print("Connecting to database...")

    # Lazy resolution - instantiated on first access
    db = GetIt.get(DatabaseService)
    db.connect()
"""

from get_it.container import Container, ContainerClosedError, DisposalError
from get_it.get_it import (
    AsyncDependencyError,
    CircularDependencyError,
    DependencyNotRegisteredError,
    DependencyOverrideWarning,
    Factory,
    GetIt,
    GetItException,
    InvalidDependencyTypeError,
    LazySingleton,
    Singleton,
    factory,
    lazy_singleton,
    lazySingleton,
    singleton,
)

__version__ = "1.1.0rc1"
__author__ = "GetIt Contributors"
__license__ = "MIT"

__all__ = [
    "GetIt",
    "singleton",
    "Singleton",
    "lazy_singleton",
    "lazySingleton",
    "LazySingleton",
    "factory",
    "Factory",
    "GetItException",
    "DependencyNotRegisteredError",
    "InvalidDependencyTypeError",
    "DependencyOverrideWarning",
    "CircularDependencyError",
    "AsyncDependencyError",
    "Container",
    "ContainerClosedError",
    "DisposalError",
]
