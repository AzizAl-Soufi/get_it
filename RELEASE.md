# Release and PyPI Publication Guide

## Pre-Release Checklist

- [ ] All tests pass: `pytest test_get_it.py`
- [ ] Type checking passes: `mypy get_it/`
- [ ] Code formatting verified: `black --check get_it/ test_get_it.py`
- [ ] Import sorting verified: `isort --check-only get_it/ test_get_it.py`
- [ ] Linting passes: `flake8 get_it/` and `pylint get_it/`
- [ ] README.md is up-to-date with examples
- [ ] ARCHITECTURE.md documents current design
- [ ] EXAMPLES.md shows all use cases
- [ ] CONTRIBUTING.md is current
- [x] VERSION updated in `get_it/__init__.py` and `pyproject.toml` to `1.1.0rc1`
- [ ] pyproject.toml version matches package version
- [ ] CHANGELOG.md updated with release notes

## Local Testing

### Install in development mode:
```bash
pip install -e .
```

### Run full test suite:
```bash
pytest test_get_it.py -v
```

### Run tests with coverage:
```bash
pytest --cov=get_it --cov-report=html test_get_it.py
# View coverage at htmlcov/index.html
```

### Test across Python versions with tox:
```bash
tox
```

### Type checking:
```bash
mypy get_it/
```

### Code formatting:
```bash
black get_it/ test_get_it.py
isort get_it/ test_get_it.py
```

### Linting:
```bash
flake8 get_it/
pylint get_it/
```

## Building Distribution Packages

### 1. Install build tools:
```bash
pip install build twine
```

### 2. Build distribution packages:
```bash
python -m build
```

This creates:
- `dist/get-it-1.0.0.tar.gz` (source distribution)
- `dist/get_it-1.0.0-py3-none-any.whl` (wheel distribution)

### 3. Verify package contents:
```bash
# Check source distribution
tar -tzf dist/get-it-1.0.0.tar.gz | head -20

# Check wheel distribution
unzip -l dist/get_it-1.0.0-py3-none-any.whl | head -20
```

## Publishing to PyPI

### Option 1: Using Twine (Recommended)

#### Test PyPI (staging environment):
```bash
# Verify packages before publishing to production
twine check dist/*
twine upload --repository testpypi dist/*

# Test installation from TestPyPI:
pip install --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ get-it
```

#### Production PyPI:
```bash
# Upload to production PyPI
twine upload dist/*

# Verify upload
pip install get-it
```

### Option 2: Manual Upload

1. Go to https://pypi.org/
2. Log in to your account
3. Go to Account Settings > API tokens
4. Create a new API token with upload permissions
5. Run: `twine upload dist/* --username __token__ --password <your-token>`

## PyPI Account Setup

### Create PyPI Account:
1. Go to https://pypi.org/account/register/
2. Create account with strong password
3. Enable two-factor authentication (highly recommended)
4. Go to Account Settings > API tokens
5. Create API token for automated uploads

### Configure .pypirc (Optional):
```ini
[distutils]
index-servers =
    pypi
    testpypi

[pypi]
repository = https://upload.pypi.org/legacy/
username = __token__
password = pypi-...

[testpypi]
repository = https://test.pypi.org/legacy/
username = __token__
password = pypi-...
```

## Post-Publication Steps

### 1. Verify Package on PyPI:
```bash
# Visit: https://pypi.org/project/get-it/
# Verify metadata display correctly
```

### 2. Test Installation from PyPI:
```bash
# Create new virtual environment
python -m venv test_venv
source test_venv/bin/activate

# Install from PyPI
pip install get-it

# Test import
python -c "from get_it import GetIt, singleton; print('Success!')"
```

### 3. Create GitHub Release:
```bash
git tag -a v1.0.0 -m "Release version 1.0.0"
git push origin v1.0.0

# Then create release on GitHub web UI with changelog
```

### 4. Announce Release:
- Update project website if applicable
- Share on social media/forums
- Notify users of important features

## Troubleshooting

### "Invalid distribution"
- Run: `twine check dist/*`
- Fix any issues in long_description (README.md)
- Ensure classifiers are valid

### "File already exists"
- Package already uploaded to PyPI (immutable)
- Increment version and rebuild

### "Unauthorized (401)"
- Check PyPI credentials
- Verify API token hasn't expired
- Ensure .pypirc is correctly formatted

### "Invalid wheel"
- Verify wheel builds correctly: `unzip -t dist/*.whl`
- Check include_package_data in pyproject.toml
- Verify MANIFEST.in includes all files

## Version Management

Current version: **1.1.0rc1**

For future releases:
- Patch (1.0.1): Bug fixes only
- Minor (1.1.0): New features, backward compatible
- Major (2.0.0): Breaking changes

Update version in:
1. `get_it/__init__.py` - `__version__ = "X.X.X"`
2. `pyproject.toml` - `version = "X.X.X"`
3. Git tag - `git tag -a vX.X.X`

## References

- PyPI Help: https://pypi.org/help/
- Packaging Guide: https://packaging.python.org/
- Twine Docs: https://twine.readthedocs.io/
- setuptools: https://setuptools.pypa.io/
