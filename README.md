# Odoo Scaffolder

[![PyPI version](https://badge.fury.io/py/odoo-scaffolder.svg)](https://badge.fury.io/py/odoo-scaffolder)
[![Python versions](https://img.shields.io/pypi/pyversions/odoo-scaffolder.svg)](https://pypi.org/project/odoo-scaffolder/)
[![Development Status](https://img.shields.io/badge/status-beta-orange.svg)](https://github.com/a-abuzahra/odoo-scaffolder)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Downloads](https://img.shields.io/pepy/dt/odoo-scaffolder)](https://pepy.tech/project/odoo-scaffolder)
[![GitHub stars](https://img.shields.io/github/stars/a-abuzahra/odoo-scaffolder.svg)](https://github.com/a-abuzahra/odoo-scaffolder/stargazers)

Create an Odoo module in the current directory. Inspired by `create-next-app`, the CLI offers a short interactive setup and a one-command shortcut. It supports Odoo 20.0, 19.0, 18.0 and 17.0.

## Install

```bash
python -m pip install odoo-scaffolder
```

The scaffolder runs on Python 3.7+ with no runtime dependencies. Category icons are bundled, so module creation works offline.

## Quick start

```bash
# Choose a name and options interactively
odoo-scaffolder

# Skip the name prompt
odoo-scaffolder sale_order_approval

# Create a module immediately with the recommended defaults
odoo-scaffolder my_module -y
```

Use a lowercase letter first, followed by lowercase letters, digits or underscores. The destination must be new. Existing files, directories and symlinks are left untouched.

`-y` (or `--yes`) requires a module name and always uses **Odoo 20.0** and **Base**. It skips all prompts and ignores saved preferences, so you can use it in scripts. Run `odoo-scaffolder --help` for usage or `odoo-scaffolder --version` for the package version.

## Interactive setup

1. Choose whether to use the recommended defaults.
2. Pick an Odoo version with ← →. The first run starts at 20.0. Later runs start at your last successful interactive selection.
3. Use ↑ ↓ to choose Base, Accounting, Human Resources, Supply Chain, Sales, POS, Services or Website. Press Enter to set the manifest category and icon.
4. If you chose **No** to defaults, use ↑ ↓ to move through one checklist, Space to toggle items and Enter to create the module.

Press Ctrl+C during setup to cancel. The version preference is stored in `~/.cache/odoo-scaffolder/last-version` or under `$XDG_CACHE_HOME` when set. Set `NO_COLOR=1` to disable colors.

## Generated files

The recommended defaults include tests, a security CSV header, a category icon and a pre-commit configuration.

```text
my_module/
├── __init__.py
├── __manifest__.py
├── models/
│   └── __init__.py
├── views/
├── security/
│   └── ir.model.access.csv
├── tests/
│   └── __init__.py
├── static/
│   └── description/
│       └── icon.png
└── .pre-commit-config.yaml
```

The checklist also offers `demo/`, `reports/`, `controllers/`, `wizards/`, `data/` and `static/src/`. Models and views are always included. The pre-commit file configures Ruff, isort, Black, Pylint and ESLint. Installing hooks is optional and separate.

The manifest follows Odoo PS conventions, including `PSAE/<category>`, author `Odoo PS`, license `OEEL-1`, dependency `base` and an empty `task_ids` list. Review these values for your project. Add file paths to the manifest as you populate the security CSV, views and data files.

## Development

See the [development and release guide](https://github.com/a-abuzahra/odoo-scaffolder/blob/main/QUICKSTART.md) for source installation, tests and packaging.

## License

The scaffolder is distributed under the MIT license.

## Author

Ammar Abu Zahra
