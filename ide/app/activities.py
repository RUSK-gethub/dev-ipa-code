"""Activity Bar entries shared by the GUI widgets.

This module deliberately has no Qt imports.  It can be imported and tested
without PySide6, and the labels stay in one place instead of being duplicated
between the Activity Bar and the Sidebar.  The default English tuple is kept for
existing callers; widgets that support live language switching use
:func:`activities_for` or :func:`activity_for`.
"""

from __future__ import annotations

from dataclasses import dataclass

from ide.i18n import DEFAULT_LANGUAGE, normalise_language, tr


@dataclass(frozen=True, slots=True)
class Activity:
    """One Activity Bar entry and its sidebar description."""

    id: str
    label: str
    short_label: str
    tooltip: str
    description: str
    icon: str


_ACTIVITY_SPECS: tuple[tuple[str, str, str], ...] = (
    ("explorer", "EX", "activity-explorer"),
    ("search", "SR", "activity-search"),
    ("source_control", "SC", "activity-source-control"),
    ("extensions", "XT", "activity-extensions"),
    ("build", "BLD", "activity-build"),
    ("settings", "SET", "activity-settings"),
)


def activities_for(language: str = DEFAULT_LANGUAGE) -> tuple[Activity, ...]:
    """Return Activity Bar entries translated for *language*."""

    code = normalise_language(language)
    return tuple(
        Activity(
            id=activity_id,
            label=tr(code, f"activity.{activity_id}.label"),
            short_label=short_label,
            tooltip=tr(code, f"activity.{activity_id}.tooltip"),
            description=tr(code, f"activity.{activity_id}.description"),
            icon=icon,
        )
        for activity_id, short_label, icon in _ACTIVITY_SPECS
    )


def activity_for(
    activity_id: str,
    language: str = DEFAULT_LANGUAGE,
) -> Activity | None:
    """Return one translated activity or ``None`` for an unknown id."""

    for activity in activities_for(language):
        if activity.id == activity_id:
            return activity
    return None


ACTIVITIES: tuple[Activity, ...] = activities_for(DEFAULT_LANGUAGE)
ACTIVITY_BY_ID: dict[str, Activity] = {activity.id: activity for activity in ACTIVITIES}

__all__ = [
    "ACTIVITIES",
    "ACTIVITY_BY_ID",
    "Activity",
    "activities_for",
    "activity_for",
]
