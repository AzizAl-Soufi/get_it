# Contributing to GetIt

Thank you for your interest in contributing to GetIt! We welcome pull requests, bug reports, and feature suggestions.

## Development Setup

1. Clone the repository:
```bash
git clone https://github.com/AzizAl-Soufi/get_it.git
cd get_it
```

2. Create a virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install development dependencies:
```bash
pip install -e ".[dev]"
```

## Running Tests

```bash
# Run all tests
python3 -B test_get_it.py

# Run with coverage
pytest --cov=get_it test_get_it.py

# Run specific test class
pytest test_get_it.py::TestSingletonRegistration -v
```

## Code Quality

```bash
# Format code
black get_it/ test_get_it.py
isort get_it/ test_get_it.py

# Lint
flake8 get_it/
pylint get_it/

# Type checking
mypy get_it/
```

## Before Submitting a PR

1. Ensure all tests pass: `python3 -B test_get_it.py`
2. Format code: `black get_it/ && isort get_it/`
3. Type check: `mypy get_it/`
4. Update documentation if adding features
5. Add test cases for new functionality

## Code Style

- Follow PEP 8
- Use type hints for all function signatures
- Add docstrings to public functions and classes
- Keep lines under 100 characters

## Commit Messages

Use clear, descriptive commit messages:

```
[FEATURE] Add support for X
[BUGFIX] Fix Y behavior
[DOCS] Update README
[TEST] Add tests for Z
[REFACTOR] Improve performance of X
```

## License

By contributing, you agree that your contributions will be licensed under MIT.
