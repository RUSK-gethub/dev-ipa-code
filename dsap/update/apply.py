"""Safe portable update extraction and application with rollback."""

from __future__ import annotations

import os
import shutil
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from dsap.update.errors import UpdateApplyError, UpdateError

EXECUTABLE_NAME = "dsap.exe"


@dataclass(frozen=True)
class ApplyResult:
    """Summary of a successfully applied portable update."""

    install_dir: Path
    backup_dir: Path | None
    installed_files: tuple[Path, ...]
    updated_files: tuple[Path, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "install_dir": str(self.install_dir),
            "backup_dir": str(self.backup_dir) if self.backup_dir is not None else None,
            "installed_files": [str(path) for path in self.installed_files],
            "updated_files": [str(path) for path in self.updated_files],
        }


def _safe_member_path(name: str) -> PurePosixPath:
    if not name or name.endswith("/"):
        raise UpdateApplyError(f"Archive entry is not a file: {name!r}")
    path = PurePosixPath(name.replace("\\", "/"))
    if path.is_absolute() or ".." in path.parts or not path.parts:
        raise UpdateApplyError(f"Refusing unsafe archive entry: {name!r}")
    return path


def extract_portable(archive: Path, destination: Path) -> Path:
    """Extract *archive* safely and return the directory containing ``dsap.exe``."""

    destination.mkdir(parents=True, exist_ok=True)
    try:
        with zipfile.ZipFile(archive) as bundle:
            for info in bundle.infolist():
                if info.is_dir():
                    continue
                relative = _safe_member_path(info.filename)
                # Reject symlinks stored in the ZIP.
                if (info.external_attr >> 16) & 0o170000 == 0o120000:
                    raise UpdateApplyError(f"Refusing symlink in update archive: {info.filename!r}")
                target = destination.joinpath(*relative.parts)
                target.parent.mkdir(parents=True, exist_ok=True)
                with bundle.open(info) as source, target.open("wb") as sink:
                    shutil.copyfileobj(source, sink)
    except zipfile.BadZipFile as exc:
        raise UpdateApplyError(f"Update archive is not a valid ZIP: {archive}") from exc
    except OSError as exc:
        raise UpdateApplyError(f"Could not extract {archive}: {exc}") from exc

    for candidate in sorted(destination.rglob(EXECUTABLE_NAME)):
        if candidate.is_file() and candidate.parent != destination:
            root = candidate.parent
            break
    else:
        if (destination / EXECUTABLE_NAME).is_file():
            root = destination
        else:
            raise UpdateApplyError(
                f"Update archive does not contain {EXECUTABLE_NAME}.",
                hint="Only Dev-ipa-code-Portable.zip is supported for in-place updates.",
            )
    return root


def _install_file(source: Path, target: Path) -> None:
    """Replace *target* with *source* via a sibling temporary file."""

    temporary = target.with_name(f".{target.name}.dsap-new")
    shutil.copy2(source, temporary)
    os.replace(temporary, target)


def _collect_backup(install_dir: Path, backup_dir: Path) -> None:
    if backup_dir.exists():
        if backup_dir.is_symlink():
            raise UpdateApplyError(f"Refusing to reuse a symlinked backup path: {backup_dir}")
        shutil.rmtree(backup_dir)
    shutil.copytree(install_dir, backup_dir, symlinks=True)


def apply_portable_update(
    archive: Path,
    install_dir: Path,
    *,
    backup_dir: Path | None = None,
) -> ApplyResult:
    """Install the verified portable *archive* into *install_dir* with rollback.

    The current installation is copied to *backup_dir* first.  If any file
    replacement fails, the original directory is restored before the error is
    raised, so a failed update never leaves a half-replaced installation.
    """

    install = Path(install_dir)
    if install.exists() and not install.is_dir():
        raise UpdateApplyError(f"Install path is not a directory: {install}")
    backup = (
        Path(backup_dir)
        if backup_dir is not None
        else install.parent / f"{install.name}.update-backup"
    )
    existed_before = install.is_dir()

    with tempfile.TemporaryDirectory(prefix="dsap-update-") as scratch:
        staging = Path(scratch) / "extracted"
        payload_root = extract_portable(Path(archive), staging)
        staged_files = sorted(path for path in payload_root.rglob("*") if path.is_file())
        if not staged_files:
            raise UpdateApplyError("Update archive contains no files.")

        if existed_before:
            try:
                _collect_backup(install, backup)
            except OSError as exc:
                raise UpdateApplyError(
                    f"Could not back up the existing installation to {backup}: {exc}"
                ) from exc

        install.mkdir(parents=True, exist_ok=True)
        installed: list[Path] = []
        updated: list[Path] = []
        try:
            for source in staged_files:
                relative = source.relative_to(payload_root)
                target = install / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                existed = target.exists()
                _install_file(source, target)
                installed.append(target)
                if existed:
                    updated.append(target)
        except Exception as exc:
            try:
                if existed_before:
                    if install.exists():
                        shutil.rmtree(install)
                    shutil.copytree(backup, install, symlinks=True)
                elif install.exists():
                    shutil.rmtree(install)
            except OSError as restore_exc:
                raise UpdateApplyError(
                    f"Update failed ({exc}) and rollback also failed: {restore_exc}",
                    hint=f"Restore files manually from the backup at {backup}.",
                ) from exc
            raise UpdateError(
                f"Update failed and was rolled back: {exc}",
                hint=(
                    f"The existing installation at {install} was restored from {backup}."
                    if existed_before
                    else "No previous installation existed, so the partial directory was removed."
                ),
            ) from exc

    return ApplyResult(
        install_dir=install.resolve(),
        backup_dir=backup.resolve() if existed_before else None,
        installed_files=tuple(installed),
        updated_files=tuple(updated),
    )


__all__ = ["EXECUTABLE_NAME", "ApplyResult", "apply_portable_update", "extract_portable"]
