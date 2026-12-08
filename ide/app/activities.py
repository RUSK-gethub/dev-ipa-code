"""Activity Bar entries shared by the GUI widgets.

This module deliberately has no Qt imports.  It can be imported and tested
without PySide6, and the labels stay in one place instead of being duplicated
between the Activity Bar and the Sidebar.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Activity:
    """One Activity Bar entry and its sidebar description."""

    id: str
    label: str
    short_label: str
    tooltip: str
    description: str


ACTIVITIES: tuple[Activity, ...] = (
    Activity(
        id="explorer",
        label="Explorer",
        short_label="EX",
        tooltip="Explorer",
        description=(
            "Browse project files and double-click a text file to edit it. "
            "Refresh after changing files outside the GUI."
        ),
    ),
    Activity(
        id="search",
        label="Search",
        short_label="SR",
        tooltip="Search",
        description=(
            "Search literal text across project files and replace all matches. "
            "Regular expressions are not supported."
        ),
    ),
    Activity(
        id="source_control",
        label="Source Control",
        short_label="SC",
        tooltip="Source Control",
        description=(
            "Git status and diff views are planned for a later phase. "
            "Use Git and the CLI directly for now."
        ),
    ),
    Activity(
        id="extensions",
        label="Extensions",
        short_label="XT",
        tooltip="Extensions",
        description=(
            "Install, enable, disable, and remove local extensions. Extensions "
            "run in-process with API-level permission checks, not an OS sandbox."
        ),
    ),
    Activity(
        id="build",
        label="Build",
        short_label="BLD",
        tooltip="Build",
        description=(
            "Run project analysis or the shared build pipeline, review "
            "diagnostics, and stream build progress to the Build Log. Builds "
            "still require the configured Apple-compatible toolchain and never "
            "perform code signing."
        ),
    ),
    Activity(
        id="settings",
        label="Settings",
        short_label="SET",
        tooltip="Settings",
        description=(
            "Switch between the dark and light themes and configure autosave. "
            "Changes are saved automatically."
        ),
    ),
)

ACTIVITY_BY_ID: dict[str, Activity] = {activity.id: activity for activity in ACTIVITIES}

__all__ = ["ACTIVITIES", "ACTIVITY_BY_ID", "Activity"]
