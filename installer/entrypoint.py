"""Frozen entry point for the Windows ``dsap.exe`` distribution.

PyInstaller analyzes this script.  It must stay a thin wrapper so the tested
CLI remains the single place that parses arguments and dispatches commands.
"""

from __future__ import annotations

from dsap.cli.main import entrypoint

if __name__ == "__main__":
    entrypoint()
