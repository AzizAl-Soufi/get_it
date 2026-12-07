# 05 — Developer experience

**Status: IMPLEMENTED.** README and EXAMPLES now document only implemented behavior: three synchronous lifecycles, explicit type resolution, reset, override warnings, retryable lazy initialization, and circular-dependency diagnostics. Examples were added under `examples/` for a basic application and test replacement. Flask/FastAPI snippets are clearly labeled as application patterns, not official adapters.

The primary recommendation is `GetIt.get(ServiceType)`. Dot notation and polymorphic call syntax remain for backward compatibility but are described as less explicit. The documentation now states that the project has no scopes, async factories, finalization, named registrations, or auto-wiring.
