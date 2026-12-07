# 12 — v1.0.2 release adoption snapshot

**Measurement time:** 2026-12-07 22:47 UTC (2026-12-08 01:47 +03:00). The release was published at 2026-12-07 22:45:31 UTC.

## PyPI

PyPI reports `getit-python` version 1.0.2 with two files: `getit_python-1.0.2-py3-none-any.whl` and `getit_python-1.0.2.tar.gz`. The files were uploaded at 22:46:01 UTC and 22:46:02 UTC. The PyPI JSON API reports `Requires-Python: >=3.8` [1].

The PyPI Stats recent endpoint currently reports package-level downloads of **1 in the last day, 4 in the last week, and 13 in the last month** [2]. These values cover the package across all versions and cannot be attributed specifically to 1.0.2.

The overall history currently ends on 2026-12-06, before this release. Its historical totals are **1,680 with mirrors** and **493 without mirrors**, or **2,173 combined traffic records**. These are download events, not unique installations or users [3].

PyPI does not provide a trustworthy public per-version download breakdown through the APIs used here. Therefore this report does not claim that the last-day download was caused by v1.0.2.

## GitHub repository and release

The v1.0.2 GitHub Release is published from `improvement/production-readiness` [4]. Current repository counters are:

- Stars: **0**
- Forks: **1**
- Watchers: **0**
- Subscribers: **0**
- Open issues: **0**
- Contributors returned by the GitHub API: **2**
- All-state pull requests returned by the API: **5**

GitHub Insights traffic endpoints were available to the authenticated account. Their current 14-day window ends on 2026-12-06, before the release:

- Views: **0 total**, **0 unique**.
- Clones: **4 total**, **4 unique**. Non-zero daily records were one clone on 2026-11-29, 2026-12-04, 2026-12-05, and 2026-12-06 [5].

There is no post-release GitHub traffic observation yet. The counters above must not be presented as v1.0.2 adoption or unique users.

## Interpretation

**VERIFIED:** v1.0.2 is present on PyPI, the GitHub Release is published, and the release workflow completed successfully using OIDC Trusted Publishing. **NOT VERIFIED:** version-specific PyPI downloads, unique users, active installations, post-release GitHub views, or causal adoption attributable to v1.0.2.

A later snapshot should repeat the same endpoints after the GitHub traffic window rolls forward. For honest comparison, preserve this measurement timestamp and report package-level PyPI downloads separately from GitHub counters.

## References

[1]: https://pypi.org/pypi/getit-python/1.0.2/json "PyPI JSON metadata for getit-python 1.0.2"
[2]: https://pypistats.org/api/packages/getit-python/recent "Recent package-level PyPI downloads for getit-python"
[3]: https://pypistats.org/api/packages/getit-python/overall "Overall PyPI download history for getit-python"
[4]: https://github.com/AzizAl-Soufi/get_it/releases/tag/v1.0.2 "GitHub Release v1.0.2"
[5]: https://api.github.com/repos/AzizAl-Soufi/get_it/traffic/clones "GitHub repository clone traffic"
