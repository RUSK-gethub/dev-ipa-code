"""Structural IPA validation.

The validator checks the ZIP layout and the generated application metadata.  It
does not verify code signatures, provisioning profiles, entitlements, or Apple
distribution requirements.
"""

from __future__ import annotations

import plistlib
import stat
import zipfile
import zlib
from pathlib import Path
from typing import Any
from xml.parsers.expat import ExpatError

from dsap.build.models import BuildDiagnostic, Severity
from dsap.build.target import MINIMUM_IOS_VERSION
from dsap.bundle.info_plist import validate_info_plist
from dsap.core.errors import HashError
from dsap.hash import hash_file
from dsap.validator.models import IpaValidationResult

_PKGINFO = b"APPL????"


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
        stage="validate",
    )


def _safe_entry_name(name: str) -> bool:
    if not name or "\x00" in name or name.startswith("/") or "\\" in name:
        return False
    parts = name.split("/")
    if any(part in {"", ".", ".."} for part in parts):
        return False
    return ":" not in parts[0]


def _is_symlink(info: zipfile.ZipInfo) -> bool:
    mode = (info.external_attr >> 16) & 0xFFFF
    return stat.S_ISLNK(mode)


def _string_value(payload: dict[str, Any], key: str) -> str | None:
    value = payload.get(key)
    return value if isinstance(value, str) else None


def _load_plist(
    archive: zipfile.ZipFile,
    name: str,
    diagnostics: list[BuildDiagnostic],
) -> dict[str, Any] | None:
    try:
        data = archive.read(name)
    except KeyError:
        return None
    except (OSError, RuntimeError, NotImplementedError, zipfile.BadZipFile, zlib.error) as exc:
        diagnostics.append(
            _diagnostic(
                "error",
                "ipa.info-plist-unreadable",
                f"Could not read {name}: {exc}",
            )
        )
        return None
    try:
        payload = plistlib.loads(data)
    except (plistlib.InvalidFileException, ExpatError, ValueError, TypeError) as exc:
        diagnostics.append(
            _diagnostic(
                "error",
                "ipa.info-plist-invalid",
                f"{name} is not a valid property list: {exc}",
            )
        )
        return None
    if not isinstance(payload, dict):
        diagnostics.append(
            _diagnostic(
                "error",
                "ipa.info-plist-invalid",
                f"{name} must contain a dictionary at the root.",
            )
        )
        return None
    return payload


def _hash_ipa(path: Path, diagnostics: list[BuildDiagnostic]) -> str | None:
    try:
        return hash_file(path, ("sha256",)).get("sha256")
    except (OSError, ValueError, HashError) as exc:
        diagnostics.append(
            _diagnostic(
                "warning",
                "ipa.hash-failed",
                f"Could not compute the IPA SHA-256: {exc}",
            )
        )
        return None


def validate_ipa(
    path: Path,
    *,
    expected_bundle_id: str | None = None,
    expected_executable: str | None = None,
    expected_version: str | None = None,
    expected_minimum_version: str | None = None,
) -> IpaValidationResult:
    """Validate the structure of an IPA archive without extracting it.

    The function returns an invalid result instead of raising for malformed
    archives, missing files, unsafe paths, or inconsistent metadata.
    """

    diagnostics: list[BuildDiagnostic] = []
    if not path.is_file():
        diagnostics.append(
            _diagnostic(
                "error",
                "ipa.missing",
                f"IPA file not found: {path}",
                "Build or copy the IPA before inspecting it.",
            )
        )
        return IpaValidationResult(status="invalid", path=path, diagnostics=tuple(diagnostics))

    try:
        archive = zipfile.ZipFile(path, "r")
    except (OSError, zipfile.BadZipFile, ValueError) as exc:
        diagnostics.append(
            _diagnostic(
                "error",
                "ipa.not-zip",
                f"IPA is not a readable ZIP archive: {exc}",
            )
        )
        return IpaValidationResult(
            status="invalid",
            path=path,
            sha256=_hash_ipa(path, diagnostics),
            diagnostics=tuple(diagnostics),
        )

    file_entries: dict[str, zipfile.ZipInfo] = {}
    seen: set[str] = set()
    total_size = 0
    with archive:
        for info in archive.infolist():
            name = info.filename.rstrip("/") if info.is_dir() else info.filename
            if not _safe_entry_name(name):
                diagnostics.append(
                    _diagnostic(
                        "error",
                        "ipa.unsafe-path",
                        f"IPA contains an unsafe entry path: {info.filename!r}",
                        "ZIP entries must be relative and must not contain '..'.",
                    )
                )
                continue
            if info.flag_bits & 0x1:
                diagnostics.append(
                    _diagnostic(
                        "error",
                        "ipa.encrypted-entry",
                        f"IPA contains an encrypted entry: {info.filename}",
                    )
                )
                continue
            if _is_symlink(info):
                diagnostics.append(
                    _diagnostic(
                        "error",
                        "ipa.symlink-entry",
                        f"IPA contains a symbolic link entry: {info.filename}",
                        "dsap does not package symlinks.",
                    )
                )
                continue
            if info.is_dir():
                continue

            key = name.casefold()
            if key in seen:
                diagnostics.append(
                    _diagnostic(
                        "error",
                        "ipa.duplicate-entry",
                        f"IPA contains a duplicate entry (case-insensitive): {name}",
                    )
                )
                continue
            seen.add(key)
            file_entries[name] = info
            total_size += info.file_size

        app_names: set[str] = set()
        for name in file_entries:
            parts = name.split("/")
            if len(parts) < 3 or parts[0] != "Payload" or not parts[1].endswith(".app"):
                diagnostics.append(
                    _diagnostic(
                        "error",
                        "ipa.unexpected-path",
                        f"IPA entry is outside Payload/<App>.app: {name}",
                        "An IPA must contain one Payload directory with one .app bundle.",
                    )
                )
                continue
            if not parts[1][: -len(".app")]:
                diagnostics.append(
                    _diagnostic(
                        "error",
                        "ipa.unexpected-path",
                        f"IPA app bundle has an empty name: {name}",
                    )
                )
                continue
            app_names.add(parts[1])

        if not file_entries:
            diagnostics.append(
                _diagnostic("error", "ipa.empty", "IPA contains no application files.")
            )
        if len(app_names) > 1:
            diagnostics.append(
                _diagnostic(
                    "error",
                    "ipa.multiple-apps",
                    "IPA contains more than one .app bundle: " + ", ".join(sorted(app_names)),
                )
            )
        app_name = next(iter(app_names)) if len(app_names) == 1 else None

        payload: dict[str, Any] | None = None
        executable_name: str | None = None
        bundle_id: str | None = None
        version: str | None = None
        minimum: str | None = None

        if app_name is not None:
            plist_name = f"Payload/{app_name}/Info.plist"
            if plist_name not in file_entries:
                diagnostics.append(
                    _diagnostic(
                        "error",
                        "ipa.info-plist-missing",
                        f"IPA is missing {plist_name}.",
                    )
                )
            else:
                payload = _load_plist(archive, plist_name, diagnostics)
                if payload is not None:
                    executable_name = _string_value(payload, "CFBundleExecutable")
                    bundle_id = _string_value(payload, "CFBundleIdentifier")
                    version = _string_value(payload, "CFBundleShortVersionString")
                    minimum = _string_value(payload, "MinimumOSVersion")
                    diagnostics.extend(
                        validate_info_plist(
                            payload,
                            expected_bundle_id=(
                                expected_bundle_id
                                if expected_bundle_id is not None
                                else (bundle_id or "")
                            ),
                            expected_executable=(
                                expected_executable
                                if expected_executable is not None
                                else (executable_name or "")
                            ),
                            expected_version=(
                                expected_version
                                if expected_version is not None
                                else (version or "")
                            ),
                            expected_minimum_version=(
                                expected_minimum_version
                                if expected_minimum_version is not None
                                else (minimum or MINIMUM_IOS_VERSION)
                            ),
                        )
                    )

            pkginfo_name = f"Payload/{app_name}/PkgInfo"
            if pkginfo_name not in file_entries:
                diagnostics.append(
                    _diagnostic(
                        "error",
                        "ipa.pkginfo-missing",
                        f"IPA is missing {pkginfo_name}.",
                    )
                )
            else:
                try:
                    pkginfo = archive.read(pkginfo_name)
                except (
                    OSError,
                    RuntimeError,
                    NotImplementedError,
                    zipfile.BadZipFile,
                    zlib.error,
                ) as exc:
                    diagnostics.append(
                        _diagnostic(
                            "error",
                            "ipa.pkginfo-unreadable",
                            f"Could not read {pkginfo_name}: {exc}",
                        )
                    )
                else:
                    if pkginfo != _PKGINFO:
                        diagnostics.append(
                            _diagnostic(
                                "error",
                                "ipa.pkginfo-invalid",
                                f"{pkginfo_name} must contain 'APPL????'.",
                            )
                        )

            if executable_name is not None:
                executable_entry = f"Payload/{app_name}/{executable_name}"
                if executable_entry not in file_entries:
                    diagnostics.append(
                        _diagnostic(
                            "error",
                            "ipa.executable-missing",
                            f"IPA is missing the bundle executable: {executable_entry}",
                        )
                    )
                elif file_entries[executable_entry].file_size <= 0:
                    diagnostics.append(
                        _diagnostic(
                            "error",
                            "ipa.executable-empty",
                            f"IPA bundle executable is empty: {executable_entry}",
                        )
                    )

    diagnostics.append(
        _diagnostic(
            "info",
            "ipa.signature-unverified",
            "Code signature, provisioning profile, entitlements, and device "
            "installation were not verified; this is a structural check only.",
        )
    )

    errors = any(item.severity == "error" for item in diagnostics)
    return IpaValidationResult(
        status="invalid" if errors else "valid",
        path=path,
        app_name=app_name,
        executable_name=executable_name,
        bundle_id=bundle_id,
        version=version,
        minimum_ios_version=minimum,
        entry_count=len(file_entries),
        total_size=total_size,
        sha256=_hash_ipa(path, diagnostics),
        diagnostics=tuple(diagnostics),
        signature_verified=False,
    )
