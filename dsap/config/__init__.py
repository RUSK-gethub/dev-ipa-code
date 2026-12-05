"""Project configuration loading and validation."""

from __future__ import annotations

from dsap.config.loader import (
    CONFIG_FILENAME,
    LoadedProject,
    find_project_root,
    load_config,
    load_project,
)
from dsap.config.models import (
    SUPPORTED_LANGUAGES,
    BuildSection,
    CompilerSection,
    LanguagesSection,
    LinkerSection,
    LoggingSection,
    ProjectConfig,
    ProjectSection,
    ResourcesSection,
    TargetSection,
)

__all__ = [
    "CONFIG_FILENAME",
    "SUPPORTED_LANGUAGES",
    "BuildSection",
    "CompilerSection",
    "LanguagesSection",
    "LinkerSection",
    "LoadedProject",
    "LoggingSection",
    "ProjectConfig",
    "ProjectSection",
    "ResourcesSection",
    "TargetSection",
    "find_project_root",
    "load_config",
    "load_project",
]
