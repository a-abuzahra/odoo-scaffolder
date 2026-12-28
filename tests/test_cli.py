import ast
import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from odoo_scaffolder import __main__ as cli

RIGHT = "\x1b[C"
DOWN = "\x1b[B"
ENTER = "\r"


class ScaffolderTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(temp.name)
        cache = patch.dict(os.environ, XDG_CACHE_HOME=str(Path.cwd() / "cache"))
        cache.start()
        self.addCleanup(cache.stop)

    def run_cli(self, args, keys=None):
        self.out = io.StringIO()
        self.err = io.StringIO()
        interactive = keys is not None
        with redirect_stdout(self.out), redirect_stderr(self.err):
            with patch.object(sys.stdin, "isatty", return_value=interactive), patch.object(
                self.out, "isatty", return_value=interactive
            ), patch.object(cli, "getch", side_effect=keys or ""):
                return cli.main(args)

    def manifest(self, name):
        return ast.literal_eval((Path(name) / "__manifest__.py").read_text())

    def test_unattended_defaults(self):
        cli.remember_version("17.0")
        self.assertEqual(self.run_cli(["sample", "-y"]), 0)
        self.assertNotIn("\033", self.out.getvalue())
        self.assertEqual(cli.last_version(), "17.0")
        manifest = self.manifest("sample")
        self.assertEqual(manifest["version"], "20.0.1.0.0")
        self.assertEqual(manifest["category"], "PSAE/Base")
        self.assertEqual(manifest["task_ids"], [])
        self.assertNotIn("demo", manifest)
        self.assertNotIn("assets", manifest)
        self.assertEqual(
            {p.name for p in Path("sample").iterdir()},
            {
                "__init__.py",
                "__manifest__.py",
                "models",
                "views",
                "tests",
                "security",
                "static",
                ".pre-commit-config.yaml",
            },
        )
        self.assertTrue(Path("sample/security/ir.model.access.csv").is_file())
        self.assertTrue(Path("sample/static/description/icon.png").read_bytes().startswith(b"\x89PNG"))
        self.assertEqual(Path("sample/__init__.py").read_text().splitlines()[-1], "from . import models")

    def test_interactive_name_and_last_version(self):
        with patch("builtins.input", side_effect=["Bad Name", "my_module"]):
            self.assertEqual(self.run_cli([], ENTER + RIGHT + ENTER + DOWN + ENTER), 0)
        manifest = self.manifest("my_module")
        self.assertEqual(manifest["category"], "PSAE/Accounting")
        self.assertEqual(manifest["version"], "19.0.1.0.0")
        self.assertEqual(self.run_cli(["another"], ENTER * 3), 0)
        self.assertEqual(self.manifest("another")["version"], "19.0.1.0.0")

    def test_checklist_inverts_defaults(self):
        keys = RIGHT + ENTER * 3 + DOWN.join([" "] * 10) + ENTER
        self.assertEqual(self.run_cli(["custom"], keys), 0)
        module = Path("custom")
        self.assertEqual(self.manifest("custom")["demo"], [])
        self.assertEqual(self.manifest("custom")["assets"], {})
        for folder in ("data", "demo", "static/src"):
            self.assertTrue((module / folder).is_dir())
        for package in ("controllers", "wizards", "reports"):
            self.assertTrue((module / package / "__init__.py").is_file())
            self.assertIn(f"from . import {package}", (module / "__init__.py").read_text())
        for omitted in ("tests", "security", "static/description", ".pre-commit-config.yaml"):
            self.assertFalse((module / omitted).exists())

    def test_cancellation_leaves_no_module_or_preference(self):
        self.assertEqual(self.run_cli(["cancelled"], ENTER + RIGHT + ENTER + "\x03"), 130)
        self.assertFalse(Path("cancelled").exists())
        self.assertFalse(cli.version_cache().exists())

    def test_cache_unavailable_or_invalid(self):
        cli.remember_version("99.0")
        self.assertEqual(cli.last_version(), "20.0")
        with patch.object(cli, "version_cache", side_effect=PermissionError):
            self.assertEqual(self.run_cli(["sample"], ENTER * 3), 0)
            self.assertEqual(self.manifest("sample")["version"], "20.0.1.0.0")

    def test_existing_paths_are_untouched(self):
        Path("sample").mkdir()
        manifest = Path("sample/__manifest__.py")
        manifest.write_text("keep me")
        Path("file").touch()
        for name in ("sample", "file"):
            self.assertEqual(self.run_cli([name, "--yes"]), 1)
            self.assertIn("already exists", self.err.getvalue())
        with self.assertRaises(FileExistsError):
            cli.scaffold_module(cli.module_options("sample", True))
        self.assertEqual(manifest.read_text(), "keep me")
        self.assertEqual(list(Path("sample").iterdir()), [manifest])

    def test_invalid_cli_arguments(self):
        for args in (["-y"], ["../outside", "-y"], ["BadName", "-y"], ["needs_a_terminal"]):
            with self.subTest(args=args), self.assertRaises(SystemExit) as error:
                self.run_cli(args)
            self.assertEqual(error.exception.code, 2)
        self.assertEqual(list(Path.cwd().iterdir()), [])

    def test_category_picker_sets_manifest_and_icon(self):
        categories = (
            "Base",
            "Accounting",
            "Human Resources",
            "Supply Chain",
            "Sales",
            "POS",
            "Services",
            "Website",
        )
        self.assertEqual(tuple(cli.CATEGORY_ICONS), categories)
        for index, category in enumerate(categories):
            with self.subTest(category=category):
                name = f"sample_{index}"
                self.assertEqual(self.run_cli([name], ENTER * 2 + DOWN * index + ENTER), 0)
                self.assertEqual(self.manifest(name)["category"], f"PSAE/{category}")
                icon = (Path(name) / "static/description/icon.png").read_bytes()
                self.assertTrue(icon.startswith(b"\x89PNG"))
                if category == "Supply Chain":
                    expected = Path(cli.__file__).parent / "icons/Manufacturing.png"
                    self.assertEqual(icon, expected.read_bytes())
