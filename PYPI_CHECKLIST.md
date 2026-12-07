# Release checklist

This checklist describes a future owner-approved release. It is not evidence that a release has been published.

- [ ] Run the GitHub Actions matrix for every claimed Python version.
- [ ] Run `python -m pytest --cov=get_it`.
- [ ] Run `ruff check .` and `mypy get_it`.
- [ ] Run `python -m build` and `python -m twine check dist/*`.
- [ ] Install the wheel in a clean environment and import `get_it`.
- [ ] Run `pip-audit --local`.
- [ ] Reconcile repository and PyPI versions.
- [ ] Obtain explicit owner approval before any PyPI upload or GitHub release.
