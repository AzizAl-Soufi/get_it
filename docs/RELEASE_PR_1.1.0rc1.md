# Pull request draft: Prepare `getit-python==1.1.0rc1`

**Target:** `AzizAl-Soufi/get_it:main`  
**Source:** personal fork branch `release/1.1.0rc1`  
**Commits:** `2bcd8f3..f91aae9` (base `90b84a3`)

## Summary

This contribution adds an application-owned `Container` API while preserving
the legacy synchronous `GetIt` API. It is prepared as a release candidate, not
as a published release.

## Changes

- Added singleton, scoped, and transient container lifetimes.
- Added async provider resolution with concurrent singleton de-duplication.
- Added `ContextVar` task-local scopes and ownership-aware cleanup.
- Added optional FastAPI lifespan/dependency helpers.
- Rejected async providers from legacy sync resolution with a clear exception.
- Added regression, concurrency, FastAPI, packaging, and artifact tests.
- Added audit reports, migration guidance, benchmark, CI workflow, and RC notes.

## Validation

- 45 tests pass on CPython 3.14.7 locally.
- Ruff and mypy pass.
- Wheel and sdist build successfully.
- Both distributions pass `twine check`.
- Extracted RC wheel imports correctly and passes the test suite.
- Python 3.8–3.13 hosted matrix is pending; those interpreters are unavailable locally.
- `pip-audit` is pending working PyPI access; no clean security result is claimed.

## Compatibility

The core package has no runtime dependencies and remains declared `>=3.8`.
Python 3.8 syntax compatibility was checked statically, but complete runtime
support must be confirmed by CI. FastAPI remains optional.

## Known limitations

- Legacy `GetIt` remains process-global and synchronous.
- Cancellation and partial-startup lifecycle cases need additional review.
- No release tag or PyPI upload is part of this PR.

## Maintainer review checklist

- [ ] Review the ownership and disposal contract.
- [ ] Confirm whether Python 3.8 remains an officially supported runtime.
- [ ] Review CI results for every matrix job.
- [ ] Review `pip-audit` output and remediation decisions.
- [ ] Confirm changelog/version/RC scope.
- [ ] Merge the PR only after all required checks pass.
- [ ] Publish/tag separately using maintainer credentials, after explicit approval.
