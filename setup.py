#!/usr/bin/env python
"""Setup script for GetIt package.

This script exists for backward compatibility. Modern Python packaging
should use pyproject.toml and pip/build for installation.
"""

from setuptools import setup, find_packages

if __name__ == "__main__":
    setup(
        name="getit-python",
        version="1.0.0",
        packages=find_packages(exclude=["tests", "test_*.py", "*.tests", "docs"]),
        python_requires=">=3.8",
    )
