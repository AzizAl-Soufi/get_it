# 09 — Adoption metrics

**Measurement date: 2026-12-07. Status: VERIFIED for the cited API responses; metrics are not unique users.** PyPI’s own statistics page distinguishes first-party datasets from third-party services [1]. The bounded download totals below were calculated from the pypistats overall history API, which reports mirror-inclusive and mirror-exclusive categories [2].

- PyPI package: `getit-python`; latest JSON metadata version observed: 1.0.1 [3].
- PyPI downloads, 30-day window 2026-11-08 through 2026-12-07: **142 total** (130 `with_mirrors`, 12 `without_mirrors`).
- PyPI downloads, 90-day window 2026-09-09 through 2026-12-07: **417 total** (369 `with_mirrors`, 48 `without_mirrors`).
- PyPI historical total in returned API history through 2026-12-06: **2,173** (1,680 `with_mirrors` plus 493 `without_mirrors`). This is download traffic, not users.
- GitHub: **0 stars, 0 forks, 0 open issues, 1 contributor, 0 releases, 0 pull requests** [4].
- External dependency evidence: not measured; no trustworthy dependent-project evidence was found in this audit.
- OpenSSF Scorecard: unavailable / not run for this repository.

The 30-day and 90-day figures are third-party API measurements and may include mirrors, automation, and repeated downloads. They must not be presented as active installations or unique users.

## References

[1]: https://pypi.org/stats/ "PyPI statistics"
[2]: https://pypistats.org/api/packages/getit-python/overall "PyPIStats overall download history for getit-python"
[3]: https://pypi.org/pypi/getit-python/json "PyPI JSON metadata for getit-python"
[4]: https://api.github.com/repos/AzizAl-Soufi/get_it "GitHub API repository metadata for get_it"
