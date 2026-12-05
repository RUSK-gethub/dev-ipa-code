from __future__ import annotations

from ide.app.activities import ACTIVITIES, ACTIVITY_BY_ID


def test_activity_ids_are_unique_and_complete() -> None:
    ids = [activity.id for activity in ACTIVITIES]

    assert ids == [
        "explorer",
        "search",
        "source_control",
        "extensions",
        "build",
        "settings",
    ]
    assert len(ids) == len(set(ids))
    assert set(ACTIVITY_BY_ID) == set(ids)


def test_activity_labels_are_present_and_distinct() -> None:
    short_labels = [activity.short_label for activity in ACTIVITIES]

    assert len(short_labels) == len(set(short_labels))
    for activity in ACTIVITIES:
        assert activity.label
        assert activity.short_label
        assert activity.tooltip
        assert activity.description
