# Roadmap

## P0 — correctness and lifecycle

1. [Complete] Add explicit application-owned `Container` while preserving `GetIt` compatibility.
2. [Complete] Add ownership-aware sync/async disposal with idempotent shutdown and tests for concurrent resolution.
3. [Partial] Add deterministic async provider resolution; cancellation and partial-failure coverage remain.

## P1 — scopes and async runtime

The first scope implementation is complete: `ContextVar`-backed task isolation, token restoration, and async context management are tested. Cross-event-loop behavior, nested-scope disposal ordering, and cancellation tests remain.

## P2 — optional FastAPI

Add a separate integration extra/module only after the core scope and disposal contracts are stable. Cover lifespan, request isolation, overrides, exceptions, streaming, and background-task semantics.

## P3 — developer experience

Add graph inspection, validation, test overrides, executable examples, and reproducible benchmarks. Keep the core dependency-free.
