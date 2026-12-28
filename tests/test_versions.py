import ast
import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from odoo_scaffolder import __main__ as cli


class OdooVersionTests(unittest.TestCase):
    def test_version_selection_and_manifest(self):
        for index, version in enumerate(("20.0", "19.0", "18.0", "17.0")):
            with self.subTest(version=version):
                keys = "\x1b[C" * index + "\r"  # Right arrows followed by Enter.
                with patch.object(cli, "getch", side_effect=keys), redirect_stdout(io.StringIO()):
                    selected = cli.prompt_odoo_version()
                self.assertEqual(selected, version)

                config = {
                    "module_name": "sample_module",
                    "category": "Base",
                    "odoo_version": selected,
                }
                manifest = ast.literal_eval(cli.create_manifest(config))
                self.assertEqual(manifest["version"], f"{version}.1.0.0")
