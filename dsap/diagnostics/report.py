"""Structured diagnostic report assembly."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from dsap import (
    __license_id__,
    __license_name__,
    __product_name__,
    __project_name__,
    __readme_url__,
    __repository_url__,
    __version__,
)
from dsap.config import LoadedProject
from dsap.diagnostics.environment import CheckResult, summarise


def build_report(
    checks: list[CheckResult],
    project: LoadedProject | None,
    project_error: str | None = None,
) -> dict[str, Any]:
    project_data: dict[str, Any] | None = None
    if project is not None:
        project_data = {
            "root": str(project.root),
            "config_path": str(project.config_path),
            "config": project.config.model_dump(mode="json"),
        }

    return {
        "product": {
            "name": __project_name__,
            "description": __product_name__,
            "version": __version__,
            "repository": __repository_url__,
            "readme": __readme_url__,
            "license": {
                "id": __license_id__,
                "name": __license_name__,
            },
        },
        "generated_at": datetime.now(UTC).isoformat(),
        "project": project_data,
        "project_error": project_error,
        "environment": [check.to_dict() for check in checks],
        "summary": summarise(checks),
    }
