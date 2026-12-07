# 10 — Release readiness

**Assessment: NOT READY for an owner-approved public release from this branch.** The local code and regression suite are improved and the build checks pass, but cross-version CI has not run here, a clean wheel-install test is not recorded, and the repository/PyPI version drift needs owner reconciliation.

## Checklist

- [x] 34 local tests pass on CPython 3.12.3.
- [x] Coverage is 84.44% combined line/branch coverage.
- [x] Ruff configuration and CI workflow added.
- [x] Mypy reports no code errors with the configured checker.
- [x] Source and wheel distributions build.
- [x] `twine check` passes.
- [x] Local pip-audit reports no known vulnerabilities.
- [ ] Run CI on every claimed Python version.
- [ ] Install and import from the built wheel in a clean environment.
- [ ] Reconcile PyPI 1.0.1 with repository version 1.0.0.
- [ ] Owner reviews API/lifecycle changes and chooses a release version.
- [ ] Owner configures branch protection and optional trusted publishing.
- [ ] Owner explicitly approves any release or PyPI upload.

No release, tag, push, settings change, or PyPI upload was performed.
