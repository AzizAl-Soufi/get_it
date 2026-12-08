# Architectural decisions

## ADR-001 — Preserve the synchronous public API

Existing registrations and `GetIt` resolution remain synchronous and backward compatible. Async behavior will use explicit async methods rather than returning coroutines from `get()`.

## ADR-002 — Separate ownership from registration

Registering an existing instance does not imply that the container owns it. Disposal must be opt-in or attached to a provider-created resource, preventing accidental closure of externally managed clients.

## ADR-003 — Core remains framework-independent

FastAPI support belongs in an optional integration module and extra. The core must not import FastAPI or depend on ASGI lifecycle details.
