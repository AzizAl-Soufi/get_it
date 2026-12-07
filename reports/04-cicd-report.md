# 04 — CI/CD report

**Status: IMPLEMENTED, NOT RUN on GitHub.** Added `.github/workflows/quality.yml` with least-privilege read-only contents permission. It runs tests across Python 3.8–3.13, Ruff, mypy, build/twine validation, and pip-audit. Actions are pinned to immutable commit SHAs for checkout, setup-python, and upload-artifact.

Trusted Publishing was not configured. GitHub branch protection, required checks, CodeQL, Scorecard, and release permissions require repository-owner access and are **NOT VERIFIED / BLOCKED**. The workflow does not publish artifacts.
