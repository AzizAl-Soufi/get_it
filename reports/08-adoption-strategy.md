# 08 — Adoption strategy

**Status: VERIFIED research, IMPLEMENTED roadmap.** Comparable projects show that a tiny registry is competing with materially broader DI systems. Dependency Injector documents providers, overrides, configuration, wiring, async support, integrations, and mypy support [1]. Dishka’s comparison emphasizes scopes, async support, finalization, concurrency, auto-wiring, and zero-global design [2].

The credible differentiation for getit-python is not feature-count parity. It is a small, dependency-free, synchronous service locator with predictable lifecycles, explicit type lookup, low migration cost, and strong failure diagnostics. The project should target small services, scripts, and teams that consciously want a global registry, while clearly directing scoped or async applications to richer alternatives.

Recommended roadmap: first stabilize the current API and release process; next add documented benchmarks and a supported compatibility matrix; then consider one carefully designed capability such as context-managed temporary overrides. Do not add async, scopes, or auto-wiring until a concrete user need and compatibility design exist.

Practical adoption work: publish one small FastAPI and one Flask sample application as external examples, write a comparison post focused on trade-offs rather than superiority, add issue labels and good-first-issue tasks, and announce only verified changes. Do not manufacture downloads, stars, contributors, testimonials, or external usage.

## References

[1]: https://python-dependency-injector.ets-labs.org/ "Dependency Injector documentation"
[2]: https://dishka.readthedocs.io/en/stable/alternatives.html "Dishka alternatives and feature comparison"
