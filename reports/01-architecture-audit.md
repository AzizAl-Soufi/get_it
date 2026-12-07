# 01 — Architecture audit

**Status: IMPLEMENTED and TESTED for the findings below.** The existing design is a metaclass-backed process-global registry with eager singleton, lazy singleton, and factory maps. It is intentionally a service locator, not constructor injection or a scoped container.

## Findings

- **HIGH — fixed.** `get_it/get_it.py` lazy resolution removed a factory from `_lazy_singletons` before publishing the created instance. A second thread could observe neither the lazy registration nor the singleton and raise `DependencyNotRegisteredError`. Reproduction: register a lazy service whose constructor sleeps, resolve it from ten threads, and inspect thread exceptions. Regression: `TestReliabilityRegressions.test_lazy_singleton_waiters_do_not_observe_empty_registry`.
- **MEDIUM — fixed.** Recursive dependencies previously recursed indefinitely because `RLock` permits same-thread re-entry. Resolution now tracks a thread-local stack and raises `CircularDependencyError` with the cycle path. Regression: `test_circular_dependency_is_reported`.
- **MEDIUM — fixed.** Failed lazy initialization could lose its registration because the factory was popped before invocation. The factory is restored on exception and can be retried. Regression: `test_failed_lazy_initialization_can_be_retried`.
- **LOW — fixed.** `DependencyOverrideWarning` existed but overrides were only logged. Overrides now emit the public warning type across registration methods. Regression: `test_override_emits_public_warning`.
- **MEDIUM — remaining.** The registry remains process-global and has no scopes, disposal hooks, named registrations, async factories, or constructor auto-wiring. These are product-boundary limitations, not silently added features.

The implementation now serializes registry selection and lazy initialization under the existing reentrant lock. Factory calls also occur under that lock; this favors correctness and deterministic reset semantics over maximum factory parallelism. This trade-off should be benchmarked before changing.
