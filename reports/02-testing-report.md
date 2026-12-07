# 02 — Testing and reliability

**Status: TESTED.** The suite increased from 30 to **34 tests**, all passing on CPython 3.12.3. Coverage remained **84.44% combined line/branch coverage** with branch coverage enabled. The new tests cover the previously hidden concurrent waiter failure, retry after lazy initialization failure, circular resolution, and public override warnings.

The supported test matrix is declared as Python 3.8–3.13 in CI. Only Python 3.12 was executed in this sandbox; other interpreters are **NOT VERIFIED locally**. Async tests were not added because async functionality is not implemented and should not be introduced only to increase feature count.

The previous suite’s unhandled thread exceptions are gone after the fix. Coverage output is generated locally as `coverage.json` and is ignored by Git.
