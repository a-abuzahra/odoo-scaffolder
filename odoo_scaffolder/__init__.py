"""Create an Odoo module from the command line."""

__version__ = "0.2.0"
__author__ = "Ammar Abu Zahra"
__email__ = "ammarya12@gmail.com"

__all__ = ["main"]


def main(argv=None):
    from .__main__ import main as run

    return run(argv)
