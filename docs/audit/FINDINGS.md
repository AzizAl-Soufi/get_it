# Verified findings

## F-001 — No resource lifecycle or ownership model (High)

Evidence at baseline: `get_it/get_it.py:398-427` (`reset`) only clears dictionaries. The legacy API still has no disposal contract; the new application-owned `Container` provides explicit ownership and cleanup without changing that API.

## F-002 — Process-global registry prevents application/request isolation (High)

Evidence at baseline: `get_it/get_it.py:90-118` stores all legacy registrations on the metaclass. The new `Container` is application-owned and its scoped values use `ContextVar`; concurrent applications should use separate containers.

## F-003 — Async providers and cancellation are unsupported (High)

Evidence at baseline: `get_it/get_it.py:429-520` calls legacy providers synchronously. The new `Container.async_get()` explicitly awaits async providers; legacy `GetIt.get()` rejects them with `AsyncDependencyError`.

## F-004 — Reset has no disposal semantics (Medium)

Evidence: `reset()` releases references and wakes lazy waiters, but does not close already-created instances. This is correct for a registry reset but must not be advertised as application shutdown.

## F-005 — Build verification is environment-sensitive (Low)

`python -m build` could not create its isolated temporary environment due to `WinError 5` on the runner. This is not a package defect; repeat with `python -m build --no-isolation` and in CI.

## Confirmed non-findings

The existing lazy singleton implementation executes user factories outside the registry lock, publishes only if the registration remains current, wakes waiters on failure/reset, and detects cross-thread cycles. The 41-test baseline passes these cases.
