"""Locate, read, and validate ``dsap.toml``."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path

from pydantic import ValidationError

from dsap.config.models import ProjectConfig
from dsap.core.errors import ConfigError, ProjectNotFoundError

CONFIG_FILENAME = "dsap.toml"


@dataclass(frozen=True)
class LoadedProject:
    root: Path
    config_path: Path
    config: ProjectConfig


def find_project_root(start: Path | None = None) -> Path | None:
    """Walk up from *start* looking for ``dsap.toml``."""

    current = (start if start is not None else Path.cwd()).resolve()
    if current.is_file():
        current = current.parent

    for candidate in (current, *current.parents):
        if (candidate / CONFIG_FILENAME).is_file():
            return candidate
    return None


def _format_validation_error(error: ValidationError, config_path: Path) -> str:
    lines = [f"Invalid project configuration: {config_path}"]
    for item in error.errors():
        location = ".".join(str(part) for part in item["loc"])
        lines.append(f"  - {location}: {item['msg']}")
    return "\n".join(lines)


def load_config(config_path: Path) -> ProjectConfig:
    """Parse and validate a single configuration file."""

    try:
        text = config_path.read_text(encoding="utf-8-sig")
    except OSError as exc:
        raise ConfigError(
            f"Could not read {config_path}: {exc}",
            hint="Check that the file exists and is readable.",
        ) from exc

    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(
            f"Invalid TOML in {config_path}: {exc}",
            hint="Fix the TOML syntax and try again.",
        ) from exc

    try:
        return ProjectConfig.model_validate(data)
    except ValidationError as exc:
        raise ConfigError(
            _format_validation_error(exc, config_path),
            hint="See docs/project-format.md for the supported keys.",
        ) from exc


def load_project(start: Path | None = None) -> LoadedProject:
    """Find the nearest project and return its validated configuration."""

    root = find_project_root(start)
    if root is None:
        location = (start if start is not None else Path.cwd()).resolve()
        raise ProjectNotFoundError(
            f"No {CONFIG_FILENAME} found from {location} upward.",
            hint="Run 'dsap init NAME' to create a project, or run this command inside one.",
        )

    config_path = root / CONFIG_FILENAME
    return LoadedProject(root=root, config_path=config_path, config=load_config(config_path))
