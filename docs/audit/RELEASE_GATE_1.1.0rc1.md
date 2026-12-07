# Release gate: getit-python 1.1.0rc1

Date: 2026-12-07  
Recommendation: **NO-GO pending remote CI and security audit**

Upstream: https://github.com/AzizAl-Soufi/get_it  
Personal fork: **not verified/available**  
Pull request: **not created**

| Check | Actual result | Evidence/notes |
|---|---|---|
| RC branch | Local branch created | `release/1.1.0rc1`, commit `2bcd8f3` |
| Push | Blocked | GitHub returned HTTP 403; `amralhorimy` cannot push to `AzizAl-Soufi/get_it`; the presumed fork was not accessible |
| GitHub Actions | Not run | No authorized push and `gh` CLI is unavailable; therefore no run links exist |
| Python 3.14 tests | PASS | 45 passed |
| Python 3.8–3.13 matrix | UNVERIFIED | Those interpreters are not installed locally; hosted workflow is prepared but did not execute |
| Ruff | PASS | `python -m ruff check .` |
| mypy | PASS | `python -m mypy get_it` |
| Wheel/sdist build | PASS | setuptools produced both `1.1.0rc1` artifacts |
| Twine metadata check | PASS | Both RC artifacts passed `twine check` |
| Wheel contents | PASS | Includes `Container`, `container.py`, and `integrations/fastapi.py` |
| Sdist contents | PASS | Includes the same implementation and integration files |
| Installed-artifact import | PASS | Extracted RC wheel reports version `1.1.0rc1` and imports `Container` |
| Installed-artifact tests | PASS | 45 tests passed with extracted wheel first on `PYTHONPATH` |
| FastAPI smoke test | PASS | Covered by installed-artifact test suite with FastAPI installed |
| pip-audit | UNVERIFIED | PyPI access failed through the configured proxy; no clean result is claimed |

## Python support review

The core package has no runtime dependencies, parses successfully with the
Python 3.8 grammar, and uses postponed annotations. There is no confirmed core
language incompatibility requiring a higher minimum. Python 3.8 support is
still not empirically verified in this environment. The workflow test job uses
bounded pytest packages rather than installing the entire unconstrained dev
extra on every interpreter. The optional FastAPI extra and development tools
must be resolved by CI on Python 3.8 before claiming the complete toolchain is
supported there.

## Security result

`pip-audit --local --cache-dir .pip-audit-cache` was attempted both in the
restricted environment and with network escalation. The restricted attempt
failed because the cache directory could not be created; the network-enabled
attempt failed because the proxy refused the PyPI connection. Vulnerabilities,
affected packages, and remediation status are therefore **unknown**, not zero.

## Remaining blockers

1. An authorized repository owner must push `2bcd8f3` or provide an authorized
   remote/dispatch mechanism.
2. All hosted matrix jobs must complete successfully, independently.
3. `pip-audit` must run with working PyPI access and produce a report.
4. Only after those gates pass should the RC be approved for publication.

No PyPI upload, tag, or public release was created.
