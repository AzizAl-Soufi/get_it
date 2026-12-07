# 11 — PyPI drift and concurrency follow-up

## Verified PyPI drift

The official PyPI JSON for `getit-python` 1.0.1 reports a production/stable release and classifiers through Python 3.14. Its rendered description advertises async initialization, scoped dependencies, named registrations, weak singletons, resource cleanup, and registration-time circular-graph validation. Those claims do not match the current repository implementation.

The published 1.0.1 wheel and source distribution are materially different artifacts from the current checkout. The wheel contains `_auto_inject.py`, `_exceptions.py`, `_graph.py`, `_scope.py`, `_types.py`, and `get_it_v1_backup.py`; the current repository does not contain those modules. The artifact metadata also declares the older development toolchain including Black, isort, flake8, and pylint. This is a release-lineage and trust issue, not merely stale README text. No PyPI release was overwritten or republished.

## Implemented concurrency corrections

The current branch now executes lazy and factory callables outside the global registry lock. A per-registration condition ensures that concurrent lazy resolutions wait for the in-flight initializer instead of invoking it twice. Publication is conditional on the registration still being current, so an older result cannot overwrite a reset or re-registration.

Registry name lookups and available-type error messages now use snapshots taken under the registry lock. `reset()` clears in-flight state and wakes waiters. New regression tests cover reset during lazy initialization, re-registration during initialization, and resolution of an unrelated singleton while a slow lazy factory is running.

The hardening pass adds a lock-protected wait-for graph. It detects cycles that span multiple threads, raises `CircularDependencyError`, and prevents the two threads from waiting forever on each other. A failed lazy factory records its exception long enough for all current waiters to receive the same failure. Reset marks in-flight initializations as cancelled and wakes their waiters with `DependencyNotRegisteredError`.

## Validation

- 41 tests passed on CPython 3.12.3.
- Combined line/branch coverage: 88.92%.
- The hardening subset passed 20 consecutive repeated runs.
- Local Python 3.8, 3.9, 3.10, 3.11, and 3.13 interpreters were unavailable; the CI matrix remains the verification path for those interpreters.
- Ruff passed.
- mypy passed.
- `git diff --check` passed.
- The existing build, twine, pip-audit, and clean-wheel checks remain valid from the preceding commit; they should be rerun in CI for this concurrency change.

## Release implication

The PyPI 1.0.1 artifact should not be described as the same release line as the current GitHub `main` without owner reconciliation. The owner must choose whether to recover or document the 1.0.1 source lineage, withdraw/replace the metadata through an allowed future release process, or publish a new correctly versioned release. PyPI releases are immutable and were not changed during this work.

## References

[1]: https://pypi.org/pypi/getit-python/1.0.1/json "PyPI JSON metadata for getit-python 1.0.1"
[2]: https://pypi.org/project/getit-python/1.0.1/ "PyPI project page for getit-python 1.0.1"
[3]: https://raw.githubusercontent.com/AzizAl-Soufi/get_it/main/pyproject.toml "Current GitHub main pyproject.toml"
