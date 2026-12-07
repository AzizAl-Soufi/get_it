# 10 — Release readiness

**Assessment: NOT READY for an owner-approved public release from this branch.** The local code and regression suite are improved, and the new lazy-initialization concurrency checks pass. The materially different PyPI 1.0.1 artifact lineage still needs owner reconciliation, and this branch needs its own cross-version CI run before release consideration.

## Checklist

- [x] 41 local tests pass on CPython 3.12.3.
- [x] Coverage is 88.92% combined line/branch coverage.
- [x] Cross-thread cycle, failure fan-out, reset cancellation, and registration/reset stress tests pass.
- [x] Hardening subset passes 20 consecutive repeated runs.
- [x] Ruff configuration and CI workflow added.
- [x] Mypy reports no code errors with the configured checker.
- [x] Source and wheel distributions build.
- [x] `twine check` passes.
- [x] Local pip-audit reports no known vulnerabilities.
- [ ] Run this branch's CI on every claimed Python version.
- [x] Install and import from the built wheel in a clean environment.
- [ ] Reconcile the materially different PyPI 1.0.1 artifact lineage with the repository version 1.0.0.
- [ ] Owner reviews API/lifecycle changes and chooses a release version.
- [ ] Owner configures branch protection and optional trusted publishing.
- [ ] Owner explicitly approves any release or PyPI upload.

No release, tag, push, settings change, or PyPI upload was performed.
