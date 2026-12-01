"""Allow ``python -m dsap`` to behave like the ``dsap`` executable."""

from __future__ import annotations

from dsap.cli.main import entrypoint

if __name__ == "__main__":
    entrypoint()
