# Contributing to GetIt

Thank you for contributing. The project supports Python 3.8–3.13, and the GitHub Actions matrix is the source of truth for claimed interpreter support. Python 3.14 is not currently claimed or tested.

## Development setup

```bash
git clone https://github.com/AzizAl-Soufi/get_it.git
cd get_it
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
```

The project uses one quality-tool path: Ruff for linting and import checks, mypy for type checking, pytest/pytest-cov for tests and coverage, build/twine for distributions, and pip-audit for dependency auditing. Black, isort, flake8, and pylint are not required project tools.

```bash
.venv/bin/python -m pytest --cov=get_it --cov-report=term-missing
.venv/bin/ruff check .
.venv/bin/mypy get_it
.venv/bin/python -m build
.venv/bin/python -m twine check dist/*
.venv/bin/pip-audit --local
```

Tox is an optional local wrapper around the same commands. It declares Python 3.8–3.13 test environments and skips interpreters that are not installed locally.

## Pull requests

Add regression tests for behavior changes and update documentation when the public contract changes. Do not add claims for unimplemented features. Before opening a pull request, run the commands above and describe the actual interpreter and tool versions used.

Use focused commits and explain compatibility or lifecycle changes. Do not publish to PyPI, modify repository settings, or push to protected branches without maintainer approval.

## License

Contributions are licensed under MIT.
