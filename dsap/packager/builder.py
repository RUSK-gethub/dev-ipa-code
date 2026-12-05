"""IPA packager: create an unsigned IPA from an assembled ``.app`` bundle.

The packager writes a standard ``Payload/<App>.app`` ZIP archive.  It then runs
the structural validator on the produced file.  It never signs the archive,
creates a provisioning profile, notarizes it, or installs it on a device.
"""

from __future__ import annotations

import contextlib
import os
import shutil
import stat
import tempfile
import time
import zipfile
from pathlib import Path

from dsap.build.models import BuildDiagnostic, ProjectAnalysis, Severity
from dsap.bundle.info_plist import load_info_plist, validate_info_plist
from dsap.compilers.toolchain import sanitize_identifier
from dsap.core.errors import DsapError
from dsap.core.fs import is_reparse_point, require_within
from dsap.packager.models import IpaPlan, IpaPlanStatus, IpaResult
from dsap.validator import validate_ipa

_PKGINFO = b"APPL????"
_EXECUTABLE_MODE = 0o755
_FILE_MODE = 0o644


def _diagnostic(
    severity: Severity,
    code: str,
    message: str,
    hint: str | None = None,
) -> BuildDiagnostic:
    return BuildDiagnostic(
        severity=severity,
        code=code,
        message=message,
        hint=hint,
        stage="package",
    )


def _string_value(payload: dict[str, object], key: str) -> str | None:
    value = payload.get(key)
    return value if isinstance(value, str) else None


def _is_single_name(value: str) -> bool:
    return bool(value) and value not in {".", ".."} and Path(value).name == value


def _zip_timestamp(timestamp: float) -> tuple[int, int, int, int, int, int]:
    try:
        parts = time.localtime(timestamp)[:6]
    except (OSError, OverflowError, ValueError):
        return (1980, 1, 1, 0, 0, 0)
    year, month, day, hour, minute, second = parts
    if year < 1980:
        return (1980, 1, 1, 0, 0, 0)
    if year > 2107:
        return (2107, 12, 31, 23, 59, 58)
    return (year, month, day, hour, minute, second)


def _safe_relative_path(path: Path) -> bool:
    parts = path.parts
    return bool(parts) and all(part not in {"", ".", ".."} for part in parts)


def _collect_bundle_files(
    bundle_path: Path,
) -> tuple[tuple[tuple[Path, Path], ...], tuple[BuildDiagnostic, ...]]:
    """Return ``(source, relative_path)`` pairs and walk diagnostics."""

    files: list[tuple[Path, Path]] = []
    diagnostics: list[BuildDiagnostic] = []

    def on_error(error: OSError) -> None:
        diagnostics.append(
            _diagnostic(
                "error",
                "ipa.bundle-scan-failed",
                f"Could not scan the app bundle at {error.filename or bundle_path}: {error}",
                "Check file and directory permissions, then retry.",
            )
        )

    for current_dir, dirnames, filenames in os.walk(
        bundle_path,
        topdown=True,
        followlinks=False,
        onerror=on_error,
    ):
        current_path = Path(current_dir)
        kept_dirs: list[str] = []
        for name in sorted(dirnames):
            candidate = current_path / name
            if is_reparse_point(candidate):
                diagnostics.append(
                    _diagnostic(
                        "error",
                        "ipa.bundle-link",
                        f"App bundle contains a linked directory: {candidate}",
                        "dsap refuses to package symbolic links or junctions.",
                    )
                )
                continue
            kept_dirs.append(name)
        dirnames[:] = kept_dirs

        for name in sorted(filenames):
            source = current_path / name
            relative = source.relative_to(bundle_path)
            if not _safe_relative_path(relative):
                diagnostics.append(
                    _diagnostic(
                        "error",
                        "ipa.bundle-unsafe-path",
                        f"App bundle contains an unsafe relative path: {relative}",
                    )
                )
                continue
            if is_reparse_point(source):
                diagnostics.append(
                    _diagnostic(
                        "error",
                        "ipa.bundle-link",
                        f"App bundle contains a linked file: {source}",
                        "dsap refuses to package symbolic links or junctions.",
                    )
                )
                continue
            files.append((source, relative))

    files.sort(key=lambda item: item[1].as_posix())
    return tuple(files), tuple(diagnostics)


class IpaPackager:
    """Plan and create an unsigned IPA from an assembled app bundle."""

    def __init__(self, analysis: ProjectAnalysis) -> None:
        self.analysis = analysis
        self.project_root = analysis.project.root
        self.config = analysis.project.config
        self.target = analysis.target
        self.executable_name = sanitize_identifier(self.config.project.name)

    def _default_bundle_path(self) -> Path:
        return (
            self.project_root
            / "build"
            / "app"
            / self.analysis.configuration
            / f"{self.executable_name}.app"
        )

    def _output_path(self, app_name: str) -> Path:
        stem = app_name[: -len(".app")] if app_name.endswith(".app") else self.executable_name
        return self.project_root / self.config.build.output / f"{stem}.ipa"

    def plan(self, bundle_path: Path | None = None) -> IpaPlan:
        """Validate a bundle and determine the IPA output path without writing."""

        requested_bundle = bundle_path if bundle_path is not None else self._default_bundle_path()
        app_name = requested_bundle.name
        output_path = self._output_path(app_name)
        diagnostics: list[BuildDiagnostic] = []

        try:
            bundle = require_within(
                requested_bundle,
                self.project_root,
                label="app bundle",
            )
        except DsapError as exc:
            diagnostics.append(
                _diagnostic(
                    "error",
                    "ipa.bundle-outside-project",
                    exc.message,
                    exc.hint,
                )
            )
            return IpaPlan(
                status="blocked",
                bundle_path=requested_bundle,
                output_path=output_path,
                app_name=app_name,
                diagnostics=tuple(diagnostics),
            )

        if not app_name.endswith(".app") or len(app_name) <= len(".app"):
            diagnostics.append(
                _diagnostic(
                    "error",
                    "ipa.bundle-name-invalid",
                    f"App bundle directory must end with '.app': {bundle}",
                    "Assemble the bundle with 'dsap build' or pass a valid .app directory.",
                )
            )

        if not bundle.is_dir():
            diagnostics.append(
                _diagnostic(
                    "error",
                    "ipa.bundle-missing",
                    f"App bundle directory not found: {bundle}",
                    "Build and assemble the app bundle before packaging an IPA.",
                )
            )
        elif is_reparse_point(bundle):
            diagnostics.append(
                _diagnostic(
                    "error",
                    "ipa.bundle-link",
                    f"App bundle path is a symbolic link or junction: {bundle}",
                    "Package a real directory inside the project.",
                )
            )

        executable_name = self.executable_name
        bundle_id: str | None = None
        version: str | None = None
        minimum_ios_version: str | None = None

        if bundle.is_dir() and not is_reparse_point(bundle):
            plist_path = bundle / "Info.plist"
            if not plist_path.is_file():
                diagnostics.append(
                    _diagnostic(
                        "error",
                        "ipa.info-plist-missing",
                        f"App bundle is missing Info.plist: {plist_path}",
                        "Reassemble the app bundle before packaging.",
                    )
                )
            else:
                try:
                    payload = load_info_plist(plist_path)
                except DsapError as exc:
                    diagnostics.append(
                        _diagnostic(
                            "error",
                            "ipa.info-plist-invalid",
                            exc.message,
                            exc.hint,
                        )
                    )
                else:
                    diagnostics.extend(
                        validate_info_plist(
                            payload,
                            expected_bundle_id=self.config.project.bundle_id,
                            expected_version=self.config.project.version,
                            expected_minimum_version=self.target.version,
                            expected_executable=self.executable_name,
                        )
                    )
                    executable_name = (
                        _string_value(payload, "CFBundleExecutable") or self.executable_name
                    )
                    bundle_id = _string_value(payload, "CFBundleIdentifier")
                    version = _string_value(payload, "CFBundleShortVersionString")
                    minimum_ios_version = _string_value(payload, "MinimumOSVersion")

            pkginfo_path = bundle / "PkgInfo"
            if not pkginfo_path.is_file():
                diagnostics.append(
                    _diagnostic(
                        "error",
                        "ipa.pkginfo-missing",
                        f"App bundle is missing PkgInfo: {pkginfo_path}",
                        "Reassemble the app bundle before packaging.",
                    )
                )
            else:
                try:
                    pkginfo = pkginfo_path.read_bytes()
                except OSError as exc:
                    diagnostics.append(
                        _diagnostic(
                            "error",
                            "ipa.pkginfo-unreadable",
                            f"Could not read {pkginfo_path}: {exc}",
                        )
                    )
                else:
                    if pkginfo != _PKGINFO:
                        diagnostics.append(
                            _diagnostic(
                                "error",
                                "ipa.pkginfo-invalid",
                                f"{pkginfo_path} must contain 'APPL????'.",
                            )
                        )

            if not _is_single_name(executable_name):
                diagnostics.append(
                    _diagnostic(
                        "error",
                        "ipa.executable-name-invalid",
                        f"Bundle executable name is not a single file name: {executable_name!r}",
                    )
                )
            else:
                executable_path = bundle / executable_name
                if not executable_path.is_file():
                    diagnostics.append(
                        _diagnostic(
                            "error",
                            "ipa.executable-missing",
                            f"App bundle executable not found: {executable_path}",
                            "Link and assemble the app bundle before packaging.",
                        )
                    )
                elif is_reparse_point(executable_path):
                    diagnostics.append(
                        _diagnostic(
                            "error",
                            "ipa.bundle-link",
                            f"App bundle executable is a link: {executable_path}",
                        )
                    )
                else:
                    try:
                        executable_size = executable_path.stat().st_size
                    except OSError as exc:
                        diagnostics.append(
                            _diagnostic(
                                "error",
                                "ipa.executable-unreadable",
                                f"Could not read {executable_path}: {exc}",
                            )
                        )
                    else:
                        if executable_size <= 0:
                            diagnostics.append(
                                _diagnostic(
                                    "error",
                                    "ipa.executable-empty",
                                    f"App bundle executable is empty: {executable_path}",
                                    "Re-run linking and inspect the linker output.",
                                )
                            )

            _, walk_diagnostics = _collect_bundle_files(bundle)
            diagnostics.extend(walk_diagnostics)

        try:
            output_path = require_within(
                output_path,
                self.project_root,
                label="IPA output",
            )
        except DsapError as exc:
            diagnostics.append(
                _diagnostic(
                    "error",
                    "ipa.output-outside-project",
                    exc.message,
                    exc.hint,
                )
            )
        else:
            output_dir = output_path.parent
            if output_dir.exists():
                if is_reparse_point(output_dir):
                    diagnostics.append(
                        _diagnostic(
                            "error",
                            "ipa.output-link",
                            f"IPA output directory is a symbolic link or junction: {output_dir}",
                            "Use a real directory inside the project.",
                        )
                    )
                elif not output_dir.is_dir():
                    diagnostics.append(
                        _diagnostic(
                            "error",
                            "ipa.output-not-directory",
                            f"IPA output path is not a directory: {output_dir}",
                            "Update build.output in dsap.toml.",
                        )
                    )
            if is_reparse_point(output_path):
                diagnostics.append(
                    _diagnostic(
                        "error",
                        "ipa.output-link",
                        f"IPA output path is a symbolic link or junction: {output_path}",
                        "Remove the link and retry.",
                    )
                )
            elif output_path.exists() and output_path.is_dir():
                diagnostics.append(
                    _diagnostic(
                        "error",
                        "ipa.output-is-directory",
                        f"IPA output path is an existing directory: {output_path}",
                        "Remove the directory or change build.output in dsap.toml.",
                    )
                )

        status: IpaPlanStatus = (
            "blocked" if any(item.severity == "error" for item in diagnostics) else "ready"
        )
        return IpaPlan(
            status=status,
            bundle_path=bundle,
            output_path=output_path,
            app_name=app_name,
            executable_name=executable_name,
            bundle_id=bundle_id,
            version=version,
            minimum_ios_version=minimum_ios_version,
            diagnostics=tuple(diagnostics),
        )

    def package(self, plan: IpaPlan) -> IpaResult:
        """Create the IPA from a ready plan and validate its structure."""

        if plan.errors:
            return IpaResult(
                status="failed",
                diagnostics=plan.diagnostics,
                error="IPA plan has validation errors; nothing was packaged.",
            )
        if plan.status != "ready":
            return IpaResult(
                status="failed",
                diagnostics=plan.diagnostics,
                error="IPA plan is not ready; nothing was packaged.",
            )

        try:
            bundle_path = require_within(
                plan.bundle_path,
                self.project_root,
                label="app bundle",
            )
            output_path = require_within(
                plan.output_path,
                self.project_root,
                label="IPA output",
            )
        except DsapError as exc:
            return IpaResult(
                status="failed",
                diagnostics=(
                    _diagnostic(
                        "error",
                        "ipa.output-outside-project",
                        exc.message,
                        exc.hint,
                    ),
                ),
                error=exc.message,
            )

        if is_reparse_point(bundle_path):
            return IpaResult(
                status="failed",
                diagnostics=(
                    _diagnostic(
                        "error",
                        "ipa.bundle-link",
                        f"App bundle path is a symbolic link or junction: {bundle_path}",
                    ),
                ),
                error="App bundle path is a link; nothing was packaged.",
            )

        output_dir = output_path.parent
        if is_reparse_point(output_path) or (output_dir.exists() and is_reparse_point(output_dir)):
            return IpaResult(
                status="failed",
                diagnostics=(
                    _diagnostic(
                        "error",
                        "ipa.output-link",
                        f"IPA output path is a symbolic link or junction: {output_path}",
                        "Remove the link and retry.",
                    ),
                ),
                error="IPA output path is a link; nothing was packaged.",
            )

        files, walk_diagnostics = _collect_bundle_files(bundle_path)
        diagnostics: list[BuildDiagnostic] = [*walk_diagnostics]
        if any(item.severity == "error" for item in diagnostics):
            return IpaResult(
                status="failed",
                diagnostics=tuple(diagnostics),
                error="App bundle could not be scanned safely; no IPA was produced.",
            )

        try:
            output_dir.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            return IpaResult(
                status="failed",
                diagnostics=(
                    _diagnostic(
                        "error",
                        "ipa.output-create-failed",
                        f"Could not create the IPA output directory {output_dir}: {exc}",
                        "Check build.output and directory permissions.",
                    ),
                ),
                error=f"Could not create the IPA output directory: {exc}",
            )

        temporary: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                prefix=f".{output_path.stem}-",
                suffix=".ipa.tmp",
                dir=output_dir,
                delete=False,
            ) as handle:
                temporary = Path(handle.name)

            with zipfile.ZipFile(
                temporary,
                "w",
                compression=zipfile.ZIP_DEFLATED,
                allowZip64=True,
            ) as archive:
                for source, relative in files:
                    archive_name = f"Payload/{plan.app_name}/{relative.as_posix()}"
                    try:
                        timestamp = source.stat().st_mtime
                    except OSError:
                        timestamp = 0.0
                    info = zipfile.ZipInfo(
                        archive_name,
                        date_time=_zip_timestamp(timestamp),
                    )
                    info.compress_type = zipfile.ZIP_DEFLATED
                    info.create_system = 3
                    mode = (
                        _EXECUTABLE_MODE
                        if relative.as_posix() == plan.executable_name
                        else _FILE_MODE
                    )
                    info.external_attr = (stat.S_IFREG | mode) << 16
                    with (
                        source.open("rb") as source_handle,
                        archive.open(info, "w") as archive_handle,
                    ):
                        shutil.copyfileobj(source_handle, archive_handle)

            os.replace(temporary, output_path)
            temporary = None
        except (OSError, RuntimeError, ValueError, zipfile.BadZipFile) as exc:
            return IpaResult(
                status="failed",
                diagnostics=(
                    _diagnostic(
                        "error",
                        "ipa.package-failed",
                        f"Could not create the IPA archive: {exc}",
                        "Check free disk space and output directory permissions.",
                    ),
                ),
                error=f"Could not create the IPA archive: {exc}",
            )
        finally:
            if temporary is not None:
                with contextlib.suppress(OSError):
                    temporary.unlink(missing_ok=True)

        validation = validate_ipa(
            output_path,
            expected_bundle_id=self.config.project.bundle_id,
            expected_executable=plan.executable_name or self.executable_name,
            expected_version=self.config.project.version,
            expected_minimum_version=self.target.version,
        )
        diagnostics.extend(validation.diagnostics)

        if not validation.valid:
            removed = True
            try:
                output_path.unlink()
            except OSError as exc:
                removed = False
                diagnostics.append(
                    _diagnostic(
                        "warning",
                        "ipa.invalid-artifact-left",
                        f"Invalid IPA could not be removed: {exc}",
                        "Delete the file manually before distributing artifacts.",
                    )
                )
            diagnostics.append(
                _diagnostic(
                    "error",
                    "ipa.validation-failed",
                    "The packaged IPA failed structural validation.",
                    "Inspect the validation diagnostics and rebuild the app bundle.",
                )
            )
            return IpaResult(
                status="failed",
                ipa_path=None if removed else output_path,
                validation=validation,
                diagnostics=tuple(diagnostics),
                error="The packaged IPA failed structural validation.",
            )

        try:
            size = output_path.stat().st_size
        except OSError as exc:
            return IpaResult(
                status="failed",
                ipa_path=output_path,
                validation=validation,
                diagnostics=tuple(diagnostics),
                error=f"Could not read the packaged IPA: {exc}",
            )

        diagnostics.append(
            _diagnostic(
                "info",
                "ipa.unsigned",
                (
                    f"Created an unsigned IPA at {output_path}. Code signing, "
                    "provisioning, notarization, and device installation were not "
                    "performed."
                ),
                "The archive is structurally valid but is not installable on a device.",
            )
        )

        return IpaResult(
            status="ok",
            ipa_path=output_path,
            size=size,
            sha256=validation.sha256,
            entry_count=validation.entry_count,
            validation=validation,
            diagnostics=tuple(diagnostics),
        )
