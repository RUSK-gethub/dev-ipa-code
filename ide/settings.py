"""GUI settings persistence for theme, language, and autosave.

The settings model is Qt-free so it can be tested without PySide6.  The GUI
stores a small JSON document in the user's configuration directory; a missing,
unreadable, or malformed file falls back to defaults instead of preventing the
application from starting.
"""

from __future__ import annotations

import contextlib
import json
import os
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from dsap.core.errors import DsapError

from ide.i18n import DEFAULT_LANGUAGE, detect_system_language, normalise_language

THEMES: tuple[str, ...] = ("dark", "light")
DEFAULT_THEME = "dark"
DEFAULT_AUTOSAVE_DELAY_MS = 30_000
MIN_AUTOSAVE_DELAY_MS = 1_000
MAX_AUTOSAVE_DELAY_MS = 3_600_000


class SettingsError(DsapError):
    """GUI settings could not be saved."""


@dataclass(frozen=True, slots=True)
class GuiSettings:
    """User-adjustable GUI preferences."""

    theme: str = DEFAULT_THEME
    language: str = DEFAULT_LANGUAGE
    autosave_enabled: bool = False
    autosave_delay_ms: int = DEFAULT_AUTOSAVE_DELAY_MS

    def normalised(self) -> GuiSettings:
        """Return a copy with out-of-range or unknown values corrected."""

        theme = self.theme if self.theme in THEMES else DEFAULT_THEME
        language = normalise_language(self.language)
        delay = max(
            MIN_AUTOSAVE_DELAY_MS,
            min(MAX_AUTOSAVE_DELAY_MS, int(self.autosave_delay_ms)),
        )
        return replace(
            self,
            theme=theme,
            language=language,
            autosave_delay_ms=delay,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "theme": self.theme,
            "language": self.language,
            "autosave_enabled": self.autosave_enabled,
            "autosave_delay_ms": self.autosave_delay_ms,
        }

    @classmethod
    def from_dict(cls, payload: object) -> GuiSettings:
        """Build settings from untrusted JSON data, ignoring invalid fields."""

        if not isinstance(payload, dict):
            return cls()
        theme = payload.get("theme")
        language = payload.get("language")
        enabled = payload.get("autosave_enabled")
        delay = payload.get("autosave_delay_ms")
        settings = cls(
            theme=theme if isinstance(theme, str) else DEFAULT_THEME,
            language=language if isinstance(language, str) else DEFAULT_LANGUAGE,
            autosave_enabled=enabled if isinstance(enabled, bool) else False,
            autosave_delay_ms=(
                delay
                if isinstance(delay, int) and not isinstance(delay, bool)
                else DEFAULT_AUTOSAVE_DELAY_MS
            ),
        )
        return settings.normalised()


def default_settings_path() -> Path:
    """Return the per-user GUI settings path for the current platform."""

    override = os.environ.get("DSAP_GUI_SETTINGS")
    if override:
        return Path(override)

    if os.name == "nt":
        base = os.environ.get("APPDATA")
        if base:
            return Path(base) / "dev-ipa-code" / "gui-settings.json"

    xdg = os.environ.get("XDG_CONFIG_HOME")
    if xdg:
        return Path(xdg) / "dev-ipa-code" / "gui-settings.json"
    return Path.home() / ".config" / "dev-ipa-code" / "gui-settings.json"


class SettingsStore:
    """Load and save :class:`GuiSettings` as JSON."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path or default_settings_path()

    def load(self) -> GuiSettings:
        """Read settings, falling back to defaults on any read problem."""

        try:
            raw = self.path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return GuiSettings(language=detect_system_language())
        except (OSError, UnicodeDecodeError):
            return GuiSettings()
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            return GuiSettings()
        return GuiSettings.from_dict(payload)

    def save(self, settings: GuiSettings) -> None:
        """Write *settings* atomically, creating the parent directory."""

        payload = settings.normalised().to_dict()
        data = json.dumps(payload, indent=2, sort_keys=True) + "\n"
        temporary = self.path.with_name(f".{self.path.name}.tmp")
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary.write_text(data, encoding="utf-8")
            os.replace(temporary, self.path)
        except OSError as exc:
            with contextlib.suppress(OSError):
                temporary.unlink(missing_ok=True)
            raise SettingsError(
                f"Could not save GUI settings to {self.path}: {exc}",
                hint="Check the permissions of the user configuration directory.",
            ) from exc


__all__ = [
    "DEFAULT_AUTOSAVE_DELAY_MS",
    "DEFAULT_THEME",
    "MAX_AUTOSAVE_DELAY_MS",
    "MIN_AUTOSAVE_DELAY_MS",
    "THEMES",
    "GuiSettings",
    "SettingsError",
    "SettingsStore",
    "default_settings_path",
]
