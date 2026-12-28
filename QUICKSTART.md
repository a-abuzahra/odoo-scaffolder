# Development and release guide

## Run from source

From the repository root, use a virtual environment with Python 3.12 or newer for development.

```bash
python -m pip install -e .
odoo-scaffolder --version
python -m odoo_scaffolder --help
python -m unittest discover -v
```

## Build and check

Set `__version__` in `odoo_scaffolder/__init__.py`. The CLI and distribution metadata both use this value. Use a clean checkout so the distribution directory contains only the intended release.

```bash
python -m pip install build twine
python -m build
python -m twine check --strict dist/*
```

## Release to PyPI

After reviewing the changes and pushing the tested commit, publish a GitHub release with a matching tag such as `v0.2.0`. Publishing the release triggers `.github/workflows/publish.yml`. The workflow checks the tag, runs the tests, builds both distributions, validates them and exercises the installed CLI before uploading through PyPI Trusted Publishing.

Building locally leaves both artifacts in `dist/`. It does not trigger an upload.
