# 00 — Baseline audit

**Status: VERIFIED at 2026-12-07.** The checkout is one commit (`78b06eb`), on `main`, with no tags, no GitHub Actions workflows, one implementation module, one 30-test file, and no runtime dependencies. The repository declares Python `>=3.8`; the local interpreter used for baseline execution was CPython 3.12.3.

The baseline suite reported **30 passed, 9 pytest thread-exception warnings**, and **89% line coverage**. The warnings were not benign: worker threads raised `DependencyNotRegisteredError` during concurrent lazy-singleton initialization even though the test process exited 0. Baseline build and `twine check` succeeded, but setuptools emitted deprecation warnings for table-form license metadata and license classifiers. Baseline Ruff reported 78 findings; mypy reported 32 code/type errors with the installed current checker; pip-audit reported no known vulnerabilities.

PyPI metadata reports `getit-python` 1.0.1 while this repository is 1.0.0. That release drift is **VERIFIED**, not reconciled or overwritten. GitHub API baseline: 0 stars, 0 forks, 0 open issues, 1 contributor, 0 releases, and 0 pull requests.
