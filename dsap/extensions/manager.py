"""Extension discovery, installation, lifecycle, and state management."""

from __future__ import annotations

import contextlib
import logging
import os
import shutil
import tempfile
import time
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Literal
from uuid import uuid4

from dsap.core.fs import is_reparse_point
from dsap.extensions.archive import extract_extension_archive
from dsap.extensions.context import ExtensionContext
from dsap.extensions.errors import (
    ExtensionError,
    ExtensionInstallError,
    ExtensionManifestError,
    ExtensionNotFoundError,
    ExtensionStateError,
)
from dsap.extensions.loader import (
    LoadedExtensionModule,
    discover_extension_directories,
    load_extension_module,
    unload_extension_module,
)
from dsap.extensions.manifest import ExtensionManifest, validate_extension_directory
from dsap.extensions.paths import default_extensions_dir
from dsap.extensions.permissions import Permission, describe_permissions
from dsap.extensions.state import ExtensionStateStore, state_path

logger = logging.getLogger(__name__)

ExtensionStatus = Literal["enabled", "disabled", "error"]

_IGNORED_COPY_NAMES = frozenset({".git", "__pycache__", ".DS_Store"})


@dataclass(frozen=True, slots=True)
class ExtensionRecord:
    """One discovered extension and its current state."""

    directory: Path
    manifest: ExtensionManifest | None
    status: ExtensionStatus
    loaded: bool = False
    error: str | None = None

    @property
    def id(self) -> str:
        return self.manifest.id if self.manifest is not None else self.directory.name

    @property
    def name(self) -> str:
        return self.manifest.name if self.manifest is not None else self.directory.name

    @property
    def permissions(self) -> tuple[Permission, ...]:
        return self.manifest.permissions if self.manifest is not None else ()

    def to_dict(self) -> dict[str, object]:
        payload: dict[str, object] = {
            "id": self.id,
            "name": self.name,
            "directory": str(self.directory),
            "status": self.status,
            "loaded": self.loaded,
            "error": self.error,
        }
        if self.manifest is not None:
            payload.update(self.manifest.to_dict())
            payload["permissions_description"] = describe_permissions(self.manifest.permissions)
        else:
            payload.update(
                {
                    "version": None,
                    "author": None,
                    "description": None,
                    "main": None,
                    "api_version": None,
                    "license": None,
                    "permissions": [],
                    "permissions_description": "none",
                }
            )
        return payload


@dataclass(slots=True)
class _LoadedExtension:
    record: ExtensionRecord
    context: ExtensionContext
    module: LoadedExtensionModule


def _format_exception(exc: BaseException) -> str:
    message = str(exc).strip()
    return f"{type(exc).__name__}: {message}" if message else type(exc).__name__


def _remove_path(path: Path) -> None:
    if not path.exists():
        return
    if path.is_dir() and not is_reparse_point(path):
        shutil.rmtree(path)
    else:
        path.unlink(missing_ok=True)


def _replace_path(source: Path, destination: Path) -> None:
    """Atomically replace *destination*, retrying transient Windows locks."""

    last_error: OSError | None = None
    for attempt in range(5):
        try:
            os.replace(source, destination)
            return
        except OSError as exc:
            last_error = exc
            if attempt == 4:
                break
            time.sleep(0.05 * (attempt + 1))
    assert last_error is not None
    raise last_error


class ExtensionManager:
    """Own installed extensions and their in-process lifecycle.

    Extensions are disabled by default.  ``list_extensions`` only validates
    manifests; extension code is imported only by ``enable``, ``load_enabled``,
    or the GUI's explicit startup load.
    """

    def __init__(
        self,
        extensions_dir: Path | None = None,
        *,
        project_root: Path | None = None,
        state_store: ExtensionStateStore | None = None,
    ) -> None:
        root = extensions_dir if extensions_dir is not None else default_extensions_dir()
        self.root = root.expanduser().resolve()
        self._state_store = state_store or ExtensionStateStore(state_path(self.root))
        self._state = self._state_store.load()
        self._project_root = project_root.resolve() if project_root is not None else None
        self._records: list[ExtensionRecord] = []
        self._loaded: dict[str, _LoadedExtension] = {}
        self._ui_listeners: list[Callable[[str, str], None]] = []
        self._discovery_error: str | None = None
        self.refresh()

    @property
    def project_root(self) -> Path | None:
        return self._project_root

    @property
    def records(self) -> tuple[ExtensionRecord, ...]:
        return tuple(self._records)

    @property
    def enabled_ids(self) -> frozenset[str]:
        return self._state.enabled

    @property
    def discovery_error(self) -> str | None:
        """Return the last directory-discovery error, if any."""

        return self._discovery_error

    def set_project_root(self, project_root: Path | None) -> None:
        """Update the project root seen by loaded extension contexts."""

        self._project_root = project_root.resolve() if project_root is not None else None

    def add_ui_listener(self, listener: Callable[[str, str], None]) -> Callable[[], None]:
        """Subscribe to extension UI messages; return an unsubscribe function."""

        self._ui_listeners.append(listener)

        def _unsubscribe() -> None:
            with contextlib.suppress(ValueError):
                self._ui_listeners.remove(listener)

        return _unsubscribe

    def refresh(self) -> tuple[ExtensionRecord, ...]:
        """Re-discover installed extensions without importing any code."""

        try:
            records = self._discover_records()
        except ExtensionError as exc:
            self._discovery_error = exc.message
            records = []
        else:
            self._discovery_error = None
        valid_ids = {
            record.id
            for record in records
            if record.manifest is not None and record.status != "error"
        }
        for extension_id in list(self._loaded):
            if extension_id not in valid_ids:
                self._unload_record(extension_id)
        self._records = [replace(record, loaded=record.id in self._loaded) for record in records]
        return tuple(self._records)

    def list_extensions(self) -> tuple[ExtensionRecord, ...]:
        """Return a refreshed list of installed extensions."""

        return self.refresh()

    def get(self, extension_id: str) -> ExtensionRecord:
        """Return one extension record or raise :class:`ExtensionNotFoundError`."""

        return self._find(extension_id)

    def install(self, source: Path, *, force: bool = False) -> ExtensionRecord:
        """Validate and copy a local extension directory or ZIP into the install root."""

        source = source.expanduser().resolve()
        if is_reparse_point(source):
            raise ExtensionInstallError(
                f"Refusing to install an extension through a symlink or junction: {source}",
            )
        if not source.exists():
            raise ExtensionInstallError(f"Extension source was not found: {source}")

        with contextlib.ExitStack() as stack:
            if source.is_dir():
                if source.is_relative_to(self.root):
                    raise ExtensionInstallError(
                        "Refusing to install an extension from inside the extensions directory.",
                        hint="Install from a separate development directory.",
                    )
                staging_root = source
            elif source.is_file() and source.suffix.lower() == ".zip":
                extraction = Path(
                    stack.enter_context(
                        tempfile.TemporaryDirectory(prefix="dsap-extension-archive-")
                    )
                )
                staging_root = extract_extension_archive(source, extraction)
            elif source.is_file():
                raise ExtensionInstallError(
                    f"Extension source must be a directory or .zip archive: {source}",
                )
            else:
                raise ExtensionInstallError(
                    f"Extension source is not a regular file or directory: {source}",
                )

            validated = validate_extension_directory(staging_root)
            manifest = validated.manifest
            destination = self.root / manifest.id
            if destination.exists():
                if is_reparse_point(destination):
                    raise ExtensionInstallError(
                        f"Refusing to replace a symlink or junction: {destination}",
                    )
                if not destination.is_dir():
                    raise ExtensionInstallError(
                        f"Extension destination exists and is not a directory: {destination}",
                    )
                if not force:
                    raise ExtensionInstallError(
                        f"Extension {manifest.id!r} is already installed at {destination}.",
                        hint="Use --force to replace it.",
                    )

            for record in self._records:
                if record.id == manifest.id and record.directory.resolve() != destination:
                    raise ExtensionInstallError(
                        f"Another installed extension already uses the id {manifest.id!r}.",
                    )

            try:
                self.root.mkdir(parents=True, exist_ok=True)
            except OSError as exc:
                raise ExtensionInstallError(
                    f"Could not create the extensions directory {self.root}: {exc}",
                ) from exc

            temporary = self.root / f".install-{manifest.id}-{uuid4().hex}"
            backup = self.root / f".backup-{manifest.id}-{uuid4().hex}"
            moved_old = False
            try:
                _copy_tree(staging_root, temporary)
                copied = validate_extension_directory(temporary)
                if copied.manifest.id != manifest.id:
                    raise ExtensionInstallError(
                        "The copied extension manifest changed its id during installation.",
                    )

                if destination.exists():
                    if manifest.id in self._loaded:
                        self._unload_record(manifest.id)
                    self._set_state(manifest.id, False)
                    _replace_path(destination, backup)
                    moved_old = True
                _replace_path(temporary, destination)
                if backup.exists():
                    with contextlib.suppress(OSError):
                        _remove_path(backup)
            except BaseException as exc:
                with contextlib.suppress(OSError):
                    _remove_path(temporary)
                if moved_old and backup.exists() and not destination.exists():
                    with contextlib.suppress(OSError):
                        _replace_path(backup, destination)
                if isinstance(exc, OSError):
                    raise ExtensionInstallError(
                        f"Could not install extension {manifest.id!r} into {self.root}: {exc}",
                    ) from exc
                raise

        self.refresh()
        return self._find(manifest.id)

    def enable(self, extension_id: str) -> ExtensionRecord:
        """Load and activate an extension, persisting the enabled state."""

        record = self._find(extension_id)
        return self._load(record, persist=True)

    def disable(self, extension_id: str) -> ExtensionRecord:
        """Deactivate an extension and persist the disabled state."""

        record = self._find(extension_id)
        unload_error = self._unload_record(extension_id) if extension_id in self._loaded else None
        self._set_state(extension_id, False)
        preserved_error = record.error if record.manifest is None else None
        updated = replace(
            record,
            status="disabled",
            loaded=False,
            error=unload_error or preserved_error,
        )
        self._replace_record(updated)
        return updated

    def remove(self, extension_id: str) -> None:
        """Remove an installed extension directory and its persisted state."""

        record = self._find(extension_id)
        if extension_id in self._loaded:
            self._unload_record(extension_id)
        if extension_id in self._state.enabled:
            self._set_state(extension_id, False)
        self._ensure_removable(record.directory)
        try:
            shutil.rmtree(record.directory)
        except OSError as exc:
            raise ExtensionInstallError(
                f"Could not remove extension {extension_id!r}: {exc}",
            ) from exc
        self._records = [
            item
            for item in self._records
            if not (item.id == extension_id and item.directory == record.directory)
        ]

    def load_enabled(self) -> tuple[ExtensionRecord, ...]:
        """Load every extension that was previously enabled by the user."""

        for extension_id in sorted(self._state.enabled):
            try:
                record = self._find(extension_id)
            except ExtensionNotFoundError:
                continue
            if record.manifest is not None and extension_id not in self._loaded:
                self._load(record, persist=False)
        return tuple(self._records)

    def unload_all(self) -> None:
        """Deactivate every loaded extension without changing persisted state."""

        for extension_id in list(self._loaded):
            error = self._unload_record(extension_id)
            record = next((item for item in self._records if item.id == extension_id), None)
            if record is not None:
                status: ExtensionStatus = (
                    "enabled" if extension_id in self._state.enabled else "disabled"
                )
                self._replace_record(
                    replace(
                        record,
                        status=status,
                        loaded=False,
                        error=error,
                    )
                )

    # -- internals --------------------------------------------------------

    def _discover_records(self) -> list[ExtensionRecord]:
        records: list[ExtensionRecord] = []
        for directory in discover_extension_directories(self.root):
            try:
                validated = validate_extension_directory(directory)
            except ExtensionManifestError as exc:
                records.append(
                    ExtensionRecord(
                        directory=directory.resolve(),
                        manifest=None,
                        status="error",
                        error=exc.message,
                    )
                )
                continue
            status: ExtensionStatus = (
                "enabled" if validated.manifest.id in self._state.enabled else "disabled"
            )
            records.append(
                ExtensionRecord(
                    directory=validated.root,
                    manifest=validated.manifest,
                    status=status,
                )
            )

        counts = Counter(record.id for record in records if record.manifest is not None)
        duplicates = {extension_id for extension_id, count in counts.items() if count > 1}
        if duplicates:
            records = [
                replace(
                    record,
                    status="error",
                    error=(
                        f"Duplicate extension id {record.id!r}; "
                        "remove or rename one of the installed directories."
                    ),
                )
                if record.manifest is not None and record.id in duplicates
                else record
                for record in records
            ]

        records.sort(key=lambda record: (record.id.lower(), str(record.directory).lower()))
        return records

    def _find(self, extension_id: str) -> ExtensionRecord:
        matches = [record for record in self._records if record.id == extension_id]
        if not matches:
            raise ExtensionNotFoundError(
                f"Extension {extension_id!r} is not installed.",
                hint="Run 'dsap extensions list' to see installed extension IDs.",
            )
        if len(matches) > 1:
            raise ExtensionError(
                f"Multiple installed extensions use the id {extension_id!r}.",
                hint="Remove or rename one of the duplicate extension directories.",
            )
        return matches[0]

    def _replace_record(self, record: ExtensionRecord) -> None:
        self._records = [
            record if item.id == record.id and item.directory == record.directory else item
            for item in self._records
        ]

    def _set_state(self, extension_id: str, enabled: bool) -> None:
        new_state = self._state.with_extension(extension_id, enabled=enabled)
        if new_state == self._state:
            return
        self._state_store.save(new_state)
        self._state = new_state

    def _load(self, record: ExtensionRecord, *, persist: bool) -> ExtensionRecord:
        extension_id = record.id
        if record.manifest is None:
            return record
        if extension_id in self._loaded:
            if persist and extension_id not in self._state.enabled:
                self._set_state(extension_id, True)
            return self._loaded[extension_id].record

        loaded_module: LoadedExtensionModule | None = None
        context: ExtensionContext | None = None
        try:
            validated = validate_extension_directory(record.directory)
            if validated.manifest.id != extension_id:
                raise ExtensionManifestError(
                    f"Extension id changed from {extension_id!r} to {validated.manifest.id!r}.",
                )
            context = ExtensionContext(
                extension_id,
                validated.root,
                frozenset(validated.manifest.permissions),
                project_root_provider=lambda: self._project_root,
                ui_emitter=lambda message: self._emit_ui(extension_id, message),
            )
            loaded_module = load_extension_module(validated)
            loaded_module.activate(context)
            if persist:
                try:
                    self._set_state(extension_id, True)
                except ExtensionStateError:
                    with contextlib.suppress(BaseException):
                        unload_extension_module(loaded_module)
                    raise
        except KeyboardInterrupt:
            raise
        except BaseException as exc:
            logger.error(
                "Extension %s failed to load: %s",
                extension_id,
                _format_exception(exc),
            )
            logger.debug("Extension load failure detail", exc_info=True)
            if loaded_module is not None:
                with contextlib.suppress(BaseException):
                    unload_extension_module(loaded_module)
            updated = replace(
                record,
                status="error",
                loaded=False,
                error=_format_exception(exc),
            )
            self._replace_record(updated)
            return updated

        assert loaded_module is not None
        assert context is not None
        updated = replace(record, status="enabled", loaded=True, error=None)
        self._loaded[extension_id] = _LoadedExtension(
            record=updated,
            context=context,
            module=loaded_module,
        )
        self._replace_record(updated)
        return updated

    def _unload_record(self, extension_id: str) -> str | None:
        loaded = self._loaded.pop(extension_id, None)
        if loaded is None:
            return None
        try:
            unload_extension_module(loaded.module)
        except KeyboardInterrupt:
            raise
        except BaseException as exc:
            logger.error(
                "Extension %s failed to deactivate: %s",
                extension_id,
                _format_exception(exc),
            )
            logger.debug("Extension deactivate failure detail", exc_info=True)
            return _format_exception(exc)
        return None

    def _ensure_removable(self, directory: Path) -> None:
        resolved = directory.resolve()
        root = self.root.resolve()
        if resolved == root or not resolved.is_relative_to(root):
            raise ExtensionInstallError(
                f"Refusing to remove a path outside the extensions directory: {directory}",
            )
        if resolved.parent != root:
            raise ExtensionInstallError(
                f"Refusing to remove a nested extension path: {directory}",
            )
        if is_reparse_point(directory):
            raise ExtensionInstallError(
                f"Refusing to remove a symlink or junction: {directory}",
            )
        if not directory.is_dir():
            raise ExtensionInstallError(f"Extension directory was not found: {directory}")

    def _emit_ui(self, extension_id: str, message: str) -> None:
        for listener in tuple(self._ui_listeners):
            try:
                listener(extension_id, message)
            except Exception:  # noqa: BLE001 - listeners are isolated too
                logger.exception("Extension UI listener failed")


def _copy_tree(source: Path, destination: Path) -> None:
    destination.mkdir()
    try:
        entries = sorted(source.iterdir(), key=lambda item: item.name.lower())
    except OSError as exc:
        raise ExtensionInstallError(f"Could not read extension source {source}: {exc}") from exc

    for entry in entries:
        if entry.name in _IGNORED_COPY_NAMES:
            continue
        if entry.suffix == ".pyc":
            continue
        if is_reparse_point(entry):
            raise ExtensionInstallError(
                f"Refusing to install a symlink or junction: {entry}",
            )
        target = destination / entry.name
        if entry.is_dir():
            _copy_tree(entry, target)
        elif entry.is_file():
            try:
                shutil.copy2(entry, target)
            except OSError as exc:
                raise ExtensionInstallError(
                    f"Could not copy extension file {entry}: {exc}",
                ) from exc
        else:
            raise ExtensionInstallError(
                f"Refusing to install an unsupported filesystem entry: {entry}",
            )


__all__ = [
    "ExtensionManager",
    "ExtensionRecord",
    "ExtensionStatus",
]
