"""``dsap credits`` - project and license credits."""

from __future__ import annotations

import argparse

from dsap import (
    __copyright_holder__,
    __copyright_year__,
    __github_display_name__,
    __license_id__,
    __license_name__,
    __product_name__,
    __project_name__,
    __readme_url__,
    __repository_url__,
    __version__,
)
from dsap.core.console import Console


def run(args: argparse.Namespace, console: Console) -> int:
    console.heading(__project_name__)
    console.blank()
    console.print(__product_name__)
    console.blank()
    console.print(f"Version: {__version__}")
    console.blank()
    console.print("GitHub Account:")
    console.print(__github_display_name__)
    console.blank()
    console.print("Repository:")
    console.print(__repository_url__)
    console.blank()
    console.print("README:")
    console.print(__readme_url__)
    console.blank()
    console.print("License:")
    console.print(f"{__license_name__} ({__license_id__})")
    console.blank()
    console.print("Copyright:")
    console.print(f"{__copyright_year__} {__copyright_holder__}")
    console.blank()
    console.print("Third-party notices:")
    console.print("THIRD_PARTY_NOTICES.md")
    return 0
