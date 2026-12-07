"""Persistent enabled/disabled state for installed extensions."""

from __future__ import annotations

import contextlib
import json
import os
from dataclasses import dataclass
from pathlib import Path

from dsap.extensions.errors import ExtensionStateError

STATE_FILENAME = "state.json"
STATE_VERSION = 1


@dataclass(frozen=True, slots=True)
class ExtensionState:
    """The set of extension IDs that the user explicitly enabled."""

    enabled: frozenset[str] = frozenset()

    def to_dict(self) -> dict[str, object]:
        return {"version": STATE_VERSION, "enabled": sorted(self.enabled)}

    @classmethod
    def from_dict(cls, payload: object) -> ExtensionState:
        if not isinstance(payload, dict):
            return cls()
        if payload.get("version") != STATE_VERSION:
            return cls()
        raw = payload.get("enabled")
        if not isinstance(raw, list):
            return cls()
        enabled = {item for item in raw if isinstance(item, str) and item}
        return cls(enabled=frozenset(enabled))

    def with_extension(self, extension_id: str, *, enabled: bool) -> ExtensionState:
        values = set(self.enabled)
        if enabled:
            values.add(extension_id)
        else:
            values.discard(extension_id)
        return ExtensionState(enabled=frozenset(values))


class ExtensionStateStore:
    """Load and save :class:`ExtensionState` as JSON."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def load(self) -> ExtensionState:
        """Read state, falling back to empty state on any read problem."""

        try:
            raw = self.path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return ExtensionState()
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            return ExtensionState()
        return ExtensionState.from_dict(payload)

    def save(self, state: ExtensionState) -> None:
        """Write *state* atomically, creating the parent directory."""

        data = json.dumps(state.to_dict(), indent=2, sort_keys=True) + "\n"
        temporary = self.path.with_name(f".{self.path.name}.tmp")
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary.write_text(data, encoding="utf-8")
            os.replace(temporary, self.path)
        except OSError as exc:
            with contextlib.suppress(OSError):
                temporary.unlink(missing_ok=True)
            raise ExtensionStateError(
                f"Could not save extension state to {self.path}: {exc}",
                hint="Check the permissions of the extension directory.",
            ) from exc


def state_path(extensions_dir: Path) -> Path:
    """Return the state file path for an extension directory."""

    return extensions_dir / STATE_FILENAME


__all__ = [
    "STATE_FILENAME",
    "STATE_VERSION",
    "ExtensionState",
    "ExtensionStateStore",
    "state_path",
]
