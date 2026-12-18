"""Public exports for the GetIt service locator and application container."""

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

__version__ = "1.2.0"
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
