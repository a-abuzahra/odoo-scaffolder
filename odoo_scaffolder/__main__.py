"""Interactive and unattended Odoo module scaffolding."""

import argparse
import os
import re
import shutil
import sys
from pathlib import Path
from time import perf_counter

from . import __version__

ODOO_VERSIONS = ("20.0", "19.0", "18.0", "17.0")
CATEGORY_ICONS = {
    "Base": "Base.png",
    "Accounting": "Accounting.png",
    "HR": "HR.png",
    "Inventory": "Inventory & Procurment.png",
    "Sales": "Sales.png",
    "PoS": "POS.png",
    "Manufacturing": "Manufacturing.png",
    "Services": "Services.png",
    "Website": "Website.png",
}

# The checklist and both quick paths share the same defaults.
FEATURES = {
    "include_tests": ("Tests", True),
    "include_security": ("Security", True),
    "include_demo": ("Demo data", False),
    "include_reports": ("Reports", False),
    "include_controllers": ("Controllers", False),
    "include_wizards": ("Wizards", False),
    "include_data": ("Data", False),
    "include_src": ("Static assets", False),
    "include_icon": ("Module icon", True),
    "add_precommit": ("Pre-commit", True),
}


def version_cache():
    root = os.environ.get("XDG_CACHE_HOME") or "~/.cache"
    return Path(root).expanduser() / "odoo-scaffolder" / "last-version"


def last_version():
    try:
        version = version_cache().read_text(encoding="utf-8").strip()
    except (OSError, UnicodeError, RuntimeError):
        return ODOO_VERSIONS[0]
    return version if version in ODOO_VERSIONS else ODOO_VERSIONS[0]


def remember_version(version):
    try:
        path = version_cache()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(version + "\n", encoding="utf-8")
    except (OSError, RuntimeError):
        pass  # A read-only home directory should not prevent scaffolding.


def style(text, code):
    if not sys.stdout.isatty() or "NO_COLOR" in os.environ:
        return text
    return f"\033[{code}m{text}\033[0m"


def getch():
    if os.name == "nt":
        import msvcrt

        key = msvcrt.getwch()
        if key in ("\x00", "\xe0"):
            return {"H": "up", "P": "down", "K": "left", "M": "right"}.get(msvcrt.getwch())
        return key

    import termios
    import tty

    fd = sys.stdin.fileno()
    settings = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd, termios.TCSANOW)
        return sys.stdin.read(1)
    finally:
        termios.tcsetattr(fd, termios.TCSANOW, settings)


def read_key():
    key = getch()
    if key == "\x1b" and getch() in ("[", "O"):
        return {"A": "up", "B": "down", "C": "right", "D": "left"}.get(getch())
    if key in ("\r", "\n"):
        return "enter"
    if key in ("", "\x03", "\x04"):
        raise KeyboardInterrupt
    return key


def validate_module_name(name):
    if not name:
        return False, "Module name cannot be empty."
    if not re.fullmatch(r"[a-z][a-z0-9_]*", name):
        return (
            False,
            "Start with a lowercase letter and use only lowercase letters, numbers and underscores.",
        )
    return True, ""


def prompt_module_name():
    while True:
        name = input(style("? ", "36") + style("What is your module name? ", "1")).strip()
        valid, error = validate_module_name(name)
        if valid:
            return name
        print(style(error, "31"))


def select(question, options, *, index=0, horizontal=False, checked=None):
    """Render a single choice or a checklist with the same navigation."""
    multi = checked is not None
    width, height = shutil.get_terminal_size()
    horizontal = horizontal and sum(map(len, options)) + 5 * len(options) < width
    hint = "← → select" if horizontal else "↑ ↓ move"
    if multi:
        hint += "   Space toggle"
    hint += "   Enter continue"
    print(style("? ", "36") + style(question, "1"))
    while True:
        if horizontal:
            labels = [
                style(f"[{label}]", "1;36") if i == index else label for i, label in enumerate(options)
            ]
            rows = ["  " + " / ".join(labels)]
        else:
            visible = min(len(options), max(1, height - 3))
            start = max(0, index - visible + 1)
            rows = []
            for i in range(start, start + visible):
                mark = ("[x] " if checked[i] else "[ ] ") if multi else ""
                row = ("❯ " if i == index else "  ") + mark + options[i]
                row = row[: max(1, width - 1)]
                rows.append(style(row, "1;36") if i == index else row)
        rows.append(style(hint[: max(1, width - 1)], "2"))
        print("\n".join(rows), flush=True)
        key = read_key()
        # Erase only the rows belonging to the picker.
        sys.stdout.write(f"\033[{len(rows)}F\033[J")
        if key == "enter":
            break
        if key in ("left", "up"):
            index = (index - 1) % len(options)
        elif key in ("right", "down"):
            index = (index + 1) % len(options)
        elif key == " " and multi:
            checked[index] = not checked[index]

    if multi:
        selected = [label for label, enabled in zip(options, checked) if enabled]
        answer = ", ".join(selected) or "None"
    else:
        answer = options[index]
    question_rows = (len(question) + 1) // max(width, 1) + 1
    sys.stdout.write(f"\033[{question_rows}F\033[J")
    print(style("✔ ", "32") + question + " " + style(answer, "36"))
    return checked if multi else answer


def prompt_odoo_version(default=ODOO_VERSIONS[0]):
    return select(
        "Which Odoo version?", ODOO_VERSIONS, index=ODOO_VERSIONS.index(default), horizontal=True
    )


def module_options(name, unattended):
    version = ODOO_VERSIONS[0]
    category = "Base"
    enabled = [default for _, default in FEATURES.values()]
    if not unattended:
        defaults = select("Use recommended defaults?", ("Yes", "No"), horizontal=True)
        version = prompt_odoo_version(last_version())
        category = select("Which category?", list(CATEGORY_ICONS))
        if defaults == "No":
            labels = [label for label, _ in FEATURES.values()]
            enabled = select("What would you like to include?", labels, checked=enabled)
    return dict(zip(FEATURES, enabled), module_name=name, odoo_version=version, category=category)


def format_module_title(module_name):
    """Convert module_name to title case (e.g., my_module -> My Module)."""
    return " ".join(word.capitalize() for word in module_name.split("_"))


def create_manifest(config):
    """Generate __manifest__.py content."""
    module_title = format_module_title(config["module_name"])
    version = config["odoo_version"]
    category = f"PSAE/{config['category']}"

    manifest = f'''{{
    "name": "{module_title}",
    "summary": "",
    "description": """ """,
    "version": "{version}.1.0.0",
    "category": "{category}",
    "website": "https://www.odoo.com",
    "author": "Odoo PS",
    "license": "OEEL-1",
    "depends": ["base"],
    "data": [],'''

    if config.get("include_demo"):
        manifest += '\n    "demo": [],'

    if config.get("include_src"):
        manifest += '\n    "assets": {},'

    manifest += '\n    "task_ids": [],\n}'

    return manifest + "\n"


def create_init_file(imports):
    """Create __init__.py content with given imports."""
    if not imports:
        return "# -*- coding: utf-8 -*-\n"
    return "# -*- coding: utf-8 -*-\n\n" + "".join(f"from . import {imp}\n" for imp in imports)


def scaffold_module(config):
    """Reserve a new directory before writing any files."""
    name = config["module_name"]
    valid, error = validate_module_name(name)
    if not valid:
        raise ValueError(error)
    base = Path.cwd() / name
    base.mkdir()

    imports = []
    for package in ("models", "controllers", "wizards", "reports", "tests"):
        if package == "models" or config.get(f"include_{package}"):
            folder = base / package
            folder.mkdir()
            (folder / "__init__.py").write_text(create_init_file([]), encoding="utf-8")
            if package != "tests":
                imports.append(package)

    (base / "views").mkdir()
    for flag, folder in (
        ("include_data", "data"),
        ("include_demo", "demo"),
        ("include_src", "static/src"),
    ):
        if config.get(flag):
            (base / folder).mkdir(parents=True)

    if config.get("include_security"):
        (base / "security").mkdir()
        (base / "security/ir.model.access.csv").write_text(
            "id,name,model_id:id,group_id:id,perm_read,perm_write,perm_create,perm_unlink\n",
            encoding="utf-8",
        )
    if config.get("include_icon"):
        destination = base / "static/description"
        destination.mkdir(parents=True)
        icon = Path(__file__).parent / "icons" / CATEGORY_ICONS[config["category"]]
        shutil.copyfile(icon, destination / "icon.png")

    (base / "__init__.py").write_text(create_init_file(imports), encoding="utf-8")
    (base / "__manifest__.py").write_text(create_manifest(config), encoding="utf-8")
    if config.get("add_precommit"):
        create_precommit_config(base)
    return str(base)


def create_precommit_config(base_path):
    """Create .pre-commit-config.yaml file."""
    precommit_content = """repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.3.0
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format

  - repo: https://github.com/PyCQA/isort
    rev: 5.13.2
    hooks:
      - id: isort

  - repo: https://github.com/psf/black
    rev: 24.2.0
    hooks:
      - id: black

  - repo: https://github.com/PyCQA/pylint
    rev: v3.0.3
    hooks:
      - id: pylint
        args: [--disable=all, --enable=unused-import]

  - repo: https://github.com/pre-commit/mirrors-eslint
    rev: v9.0.0
    hooks:
      - id: eslint
        files: \\.(js|jsx)$
        types: [file]
"""

    (base_path / ".pre-commit-config.yaml").write_text(precommit_content, encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="odoo-scaffolder", description="Create an Odoo module in the current directory."
    )
    parser.add_argument("name", nargs="?", help="technical module name, e.g. sale_order_approval")
    parser.add_argument(
        "-y",
        "--yes",
        action="store_true",
        help=f"use Odoo {ODOO_VERSIONS[0]}, Base and recommended defaults without prompts",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)
    if args.yes and not args.name:
        parser.error("provide a module name with -y, e.g. odoo-scaffolder my_module -y")
    if args.name is not None:
        valid, error = validate_module_name(args.name)
        if not valid:
            parser.error(error)
    if not args.yes and not (sys.stdin.isatty() and sys.stdout.isatty()):
        parser.error(
            "interactive mode needs a terminal. Use odoo-scaffolder my_module -y to skip prompts."
        )

    try:
        print(style("Odoo Scaffolder", "1;36") + style(f"  v{__version__}", "2") + "\n")
        name = args.name or prompt_module_name()
        if os.path.lexists(name):
            raise FileExistsError(name)
        config = module_options(name, args.yes)
        print(f"Creating {name} for Odoo {config['odoo_version']} ({config['category']})...")
        start = perf_counter()
        path = scaffold_module(config)
        elapsed = (perf_counter() - start) * 1000
        if not args.yes:
            remember_version(config["odoo_version"])
        if sys.stdout.isatty():
            done = style("✔ ", "32")
            print(done + "Created module structure and manifest")
            if config["include_icon"]:
                print(done + "Added module icon")
            if config["add_precommit"]:
                print(done + "Added pre-commit configuration")
        print(style("Success!", "1;32") + f" Created {path} in {elapsed:.0f} ms.")
    except (KeyboardInterrupt, EOFError):
        print("\nCancelled.", file=sys.stderr)
        return 130
    except FileExistsError:
        print(f"Error: {name} already exists. Choose a different module name.", file=sys.stderr)
        return 1
    except OSError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
