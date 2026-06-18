"""
ARCHITECTURE AND ENHANCEMENT DOCUMENTATION

This document outlines the staff-level enhancements made to the GetIt service locator
and dependency injection framework.

## QUALITY IMPROVEMENTS

### 1. Exception Handling System
- Custom exception hierarchy for precise error classification
- GetItException as base for all GetIt-related errors
- DependencyNotRegisteredError: Clear distinction from registration issues
- InvalidDependencyTypeError: Type validation errors
- DependencyOverrideWarning: Registration overwrite notifications

Benefits:
  - Callers can catch specific exceptions for targeted handling
  - Error diagnostics are more precise and actionable
  - Enables rich error categorization in monitoring systems

### 2. Comprehensive Type Hints
- Full type annotations on all methods and functions
- Proper use of @overload for polymorphic call signatures
- TypeVar usage for maintaining type safety through transformations
- Optional types explicitly declared
- Return type annotations on all methods

Benefits:
  - IDE autocomplete and type checking (mypy, pyright)
  - Reduced runtime errors from type mismatches
  - Self-documenting code
  - Better static analysis support

### 3. Enhanced Documentation
- Module-level docstring with architecture overview
- Per-method docstrings following Google/NumPy style
- Inline comments explaining non-obvious patterns:
  - Double-checked locking mechanism
  - Thread safety guarantees
  - Memory management strategy
- Extensive examples demonstrating each pattern
- Warning sections for common pitfalls
- Performance notes and trade-offs

Benefits:
  - Onboarding new developers is faster
  - Complex patterns (DCL, metaclass) are explained
  - Consumers understand lifecycle implications
  - Reduces support burden

### 4. Logging and Observability
- Structured logging at appropriate levels:
  - INFO: Decorator registrations, major lifecycle events
  - DEBUG: Resolution operations, initialization details
- Logging statements include qualified class names
- Enables production debugging without code instrumentation

Benefits:
  - Non-intrusive observability
  - Aids in understanding dependency resolution flow
  - Helps identify circular dependencies or missing registrations
  - Production debugging without code changes

### 5. Input Validation
- Type checking on all registration operations
- Early error detection with descriptive messages
- Prevention of invalid states (None singletons, non-callable factories)
- Validation helper function: _validate_target_class()

Benefits:
  - Catches configuration errors at registration time, not resolution time
  - Clear error messages guide developers to correct usage
  - Prevents silent failures
  - Reduces debugging time

### 6. Thread Safety Enhancements
- Changed from threading.Lock to threading.RLock (reentrant lock)
  - Allows re-acquisition by same thread (safer for complex call chains)
  - Prevents deadlocks in nested operations
- Double-checked locking pattern documented and explained
- Guarantees single instantiation of lazy singletons under concurrent load
- Memory barriers ensure visibility of writes across threads

Benefits:
  - Safer in complex inheritance scenarios
  - No deadlocks in nested registrations
  - Concrete thread safety guarantees
  - Performance maintained (reads don't require locks)

### 7. Better Error Messages
- Descriptive error messages with context
- Lists available types when resolution fails
- Includes expected vs. actual type information
- Qualified names used for clarity (module.Class vs Class)

Benefits:
  - Developers quickly identify what's wrong
  - Troubleshooting is faster
  - Error messages are actionable, not cryptic

### 8. Code Organization and Helpers
- _get_available_types(): Centralized formatting for error messages
- _validate_target_class(): Single source of validation logic
- Metaclass._get_registry_snapshot(): Debugging aid for state inspection
- Clear separation of concerns between metaclass and instance

Benefits:
  - Reduced code duplication
  - Easier to maintain (single point of change)
  - Better testability
  - Debugging utilities built-in

### 9. Performance Documentation
- Explicit notes on performance characteristics
- __getattr__ linear search complexity documented
- Recommendations to use explicit type resolution in hot paths
- Memory optimization strategies explained

Benefits:
  - Developers make informed choices
  - Avoids surprising performance issues
  - Enables efficient monitoring and profiling

### 10. Lifecycle Documentation
- Clear lifecycle diagrams for each registration type in docstrings
- Detailed explanation of when instantiation occurs
- Memory lifetime guarantees
- Thread safety implications per lifecycle

Benefits:
  - Correct decorator selection for use case
  - Understanding of startup vs. runtime implications
  - Informed decisions about server startup performance

### 11. Registry Inspection
- _get_registry_snapshot() returns state structure
- Enables testing and debugging without internal access
- Snapshot format: {singletons, lazy_singletons, factories}

Benefits:
  - Test fixtures can verify correct registrations
  - Debugging utilities don't require internal knowledge
  - Monitoring systems can inspect container state

### 12. Naming Consistency
- All aliases provided (Singleton, LazySingleton, Factory)
- Consistent parameter naming across methods
- Consistent return type conventions
- Clear public vs. private distinction (underscore prefix)

Benefits:
  - Familiar API regardless of naming preference
  - Clear API boundaries
  - Reduces cognitive load

## ARCHITECTURAL PATTERNS

### Double-Checked Locking
Located in _resolve() for lazy singleton initialization:
1. First check: No lock (fast path for cached singletons)
2. Acquire lock if lazy singleton found
3. Second check: Verify still in _lazy_singletons (another thread may have initialized)
4. If present, pop factory and initialize
5. Cache result, release lock

Why: Minimizes lock contention while ensuring single instantiation

### Metaclass Delegation
- Metaclass holds all state and core logic
- Instance methods delegate to metaclass
- Enables both class-level and instance-level API

Benefits: Flexible API without code duplication

### Factory Lifecycle
1. Registration: Store factory function reference
2. Resolution: Invoke factory, store/return result
3. Cleanup: For lazy singletons, factory is popped after use

Why: Minimizes memory footprint after initialization

### Separation of Concerns
- _GetItMeta: Core state management and resolution
- GetIt: Public API proxy
- Decorators: Registration helpers
- Helpers: Reusable functions for validation and formatting

## TESTING CONSIDERATIONS

The implementation supports comprehensive testing:

1. GetIt.reset() for test isolation
2. Register mocks/stubs for dependency injection
3. _get_registry_snapshot() for verifying registrations
4. Specific exception types for testing error conditions

Example Test:

    @pytest.fixture
    def clean_di():
        GetIt.reset()
        yield
        GetIt.reset()

    def test_lazy_singleton_initialization(clean_di):
        call_count = 0

        def factory():
            nonlocal call_count
            call_count += 1
            return Service()

        GetIt.register_lazy_singleton(Service, factory)
        
        # First call
        s1 = GetIt.get(Service)
        assert call_count == 1
        
        # Second call - should not increment
        s2 = GetIt.get(Service)
        assert call_count == 1
        assert s1 is s2

## MIGRATION GUIDE

If upgrading from previous version:

1. Exception Handling:
   - Catch DependencyNotRegisteredError instead of ValueError
   - Catch InvalidDependencyTypeError instead of generic Exception

2. Type Hints:
   - Use provided type hints in type checkers
   - No API changes, just additional type safety

3. Logging:
   - Enable logging to observe resolution operations
   - No configuration required, uses standard logging module

4. All existing code remains compatible - this is a backward-compatible enhancement

## PERFORMANCE CHARACTERISTICS

Operation               Time Complexity    Notes
-------------------------------------------
get(singleton)         O(1)               Direct dict lookup
get(factory)          O(1) + factory      Creates new instance
get(lazy, first)      O(1) + factory      First call; uses lock
get(lazy, cached)     O(1)               Cached after first call
__getattr__           O(n) + resolution   Linear search by name
register_*            O(1)               All registrations O(1)

For latency-sensitive operations, prefer explicit type-based resolution
(GetIt.get(Type)) over dot-notation (__getattr__).

## FUTURE ENHANCEMENTS

Potential improvements for future versions:
1. Scoped instances (per-request, per-transaction)
2. Instance interception/middleware support
3. Circular dependency detection
4. Dependency graph visualization
5. Async factory support
6. Property injection in addition to constructor injection
"""
