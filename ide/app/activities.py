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
            "Project information is available in this foundation. "
            "The file tree is planned for Phase 8."
        ),
    ),
    Activity(
        id="search",
        label="Search",
        short_label="SR",
        tooltip="Search",
        description="Project-wide search and replace are planned for Phase 8.",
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
        description="Extension management is planned for Phase 10.",
    ),
    Activity(
        id="build",
        label="Build",
        short_label="BLD",
        tooltip="Build",
        description=(
            "GUI build execution is not implemented in this phase. "
            "Use the tested CLI commands such as 'dsap build --analyze'."
        ),
    ),
    Activity(
        id="settings",
        label="Settings",
        short_label="SET",
        tooltip="Settings",
        description=(
            "GUI settings are planned for a later phase. "
            "The dark theme is fixed in this foundation."
        ),
    ),
)

ACTIVITY_BY_ID: dict[str, Activity] = {activity.id: activity for activity in ACTIVITIES}

__all__ = ["ACTIVITIES", "ACTIVITY_BY_ID", "Activity"]
