"""Info.plist generation and structural validation.

The generated plist contains the keys required for a basic iOS application
bundle.  Validation checks structure and consistency with ``dsap.toml``; it
does not claim that Apple's packaging, signing, or installation checks passed.
"""

from __future__ import annotations

import plistlib
import re
from pathlib import Path
from typing import Any

from dsap.build.models import BuildDiagnostic
from dsap.build.target import MINIMUM_IOS_VERSION, BuildTarget, version_tuple
from dsap.config import ProjectConfig
from dsap.core.errors import DsapError

_ORIENTATIONS = frozenset(
    {
        "UIInterfaceOrientationPortrait",
        "UIInterfaceOrientationPortraitUpsideDown",
        "UIInterfaceOrientationLandscapeLeft",
        "UIInterfaceOrientationLandscapeRight",
    }
)
_EXECUTABLE_RE = re.compile(r"^[A-Za-z0-9_.-]+$")
_VERSION_RE = re.compile(r"^\d+(?:\.\d+){0,2}$")
_NUMERIC_VERSION_RE = re.compile(r"^\d+(?:\.\d+)*")


def bundle_version(version: str) -> str:
    """Return the numeric part used by Apple bundle version keys.

    ``dsap.toml`` allows pre-release suffixes such as ``1.2.3-beta``.  Apple's
    ``CFBundleShortVersionString`` and ``CFBundleVersion`` are numeric, so the
    generated plist keeps only the leading dotted numbers.
    """

    match = _NUMERIC_VERSION_RE.match(version.strip())
    if match is None:
        return "1"
    return match.group(0)


def build_info_plist(
    config: ProjectConfig,
    target: BuildTarget,
    *,
    executable_name: str,
) -> dict[str, Any]:
    """Build a deterministic, basic iOS application Info.plist payload."""

    project = config.project
    version = bundle_version(project.version)
    return {
        "CFBundleDevelopmentRegion": "en",
        "CFBundleDisplayName": project.name,
        "CFBundleExecutable": executable_name,
        "CFBundleIdentifier": project.bundle_id,
        "CFBundleInfoDictionaryVersion": "6.0",
        "CFBundleName": project.name,
        "CFBundlePackageType": "APPL",
        "CFBundleShortVersionString": version,
        "CFBundleSupportedPlatforms": ["iPhoneOS"],
        "CFBundleVersion": version,
        "LSRequiresIPhoneOS": True,
        "MinimumOSVersion": target.version,
        "UIApplicationSupportsIndirectInputEvents": True,
        "UILaunchStoryboardName": "LaunchScreen",
        "UIRequiresFullScreen": True,
        "UIRequiredDeviceCapabilities": ["arm64"],
        "UIDeviceFamily": [1, 2],
        "UISupportedInterfaceOrientations": [
            "UIInterfaceOrientationPortrait",
            "UIInterfaceOrientationLandscapeLeft",
            "UIInterfaceOrientationLandscapeRight",
        ],
        "UISupportedInterfaceOrientations~ipad": [
            "UIInterfaceOrientationPortrait",
            "UIInterfaceOrientationPortraitUpsideDown",
            "UIInterfaceOrientationLandscapeLeft",
            "UIInterfaceOrientationLandscapeRight",
        ],
    }


def serialise_info_plist(payload: dict[str, Any]) -> bytes:
    """Serialise a plist payload as deterministic XML."""

    return plistlib.dumps(payload, fmt=plistlib.FMT_XML, sort_keys=True)


def load_info_plist(path: Path) -> dict[str, Any]:
    """Load a plist from disk, raising ``DsapError`` on malformed input."""

    try:
        with path.open("rb") as handle:
            payload = plistlib.load(handle)
    except (OSError, plistlib.InvalidFileException, ValueError) as exc:
        raise DsapError(
            f"Could not read Info.plist at {path}: {exc}",
            hint="The file must be a valid property list.",
        ) from exc
    if not isinstance(payload, dict):
        raise DsapError(
            f"Info.plist at {path} must contain a dictionary at the root.",
            hint="Use a standard Apple property list with string keys.",
        )
    return payload


def _error(code: str, message: str, hint: str | None = None) -> BuildDiagnostic:
    return BuildDiagnostic(
        severity="error",
        code=code,
        message=message,
        hint=hint,
        stage="bundle",
    )


def _get(
    payload: dict[str, Any],
    key: str,
    expected_type: type[Any] | tuple[type[Any], ...],
    diagnostics: list[BuildDiagnostic],
) -> Any | None:
    if key not in payload:
        diagnostics.append(_error("bundle.plist-key-missing", f"Info.plist is missing {key}."))
        return None
    value = payload[key]
    if not isinstance(value, expected_type):
        diagnostics.append(
            _error(
                "bundle.plist-key-type",
                f"Info.plist key {key} has an invalid type; expected {expected_type}.",
            )
        )
        return None
    return value


def validate_info_plist(
    payload: dict[str, Any],
    *,
    expected_bundle_id: str,
    expected_version: str,
    expected_minimum_version: str,
    expected_executable: str,
) -> tuple[BuildDiagnostic, ...]:
    """Validate required keys and consistency with the project configuration."""

    diagnostics: list[BuildDiagnostic] = []

    bundle_id = _get(payload, "CFBundleIdentifier", str, diagnostics)
    if bundle_id is not None and bundle_id != expected_bundle_id:
        diagnostics.append(
            _error(
                "bundle.plist-bundle-id",
                f"Info.plist CFBundleIdentifier is {bundle_id!r}, expected {expected_bundle_id!r}.",
            )
        )

    executable = _get(payload, "CFBundleExecutable", str, diagnostics)
    if executable is not None and (
        not executable
        or executable in {".", ".."}
        or not _EXECUTABLE_RE.fullmatch(executable)
        or executable != expected_executable
    ):
        diagnostics.append(
            _error(
                "bundle.plist-executable",
                f"Info.plist CFBundleExecutable is invalid or does not match "
                f"{expected_executable!r}.",
                "Use a single file name without path separators.",
            )
        )

    package_type = _get(payload, "CFBundlePackageType", str, diagnostics)
    if package_type is not None and package_type != "APPL":
        diagnostics.append(
            _error("bundle.plist-package-type", "CFBundlePackageType must be 'APPL'.")
        )

    info_version = _get(payload, "CFBundleInfoDictionaryVersion", str, diagnostics)
    if info_version is not None and info_version != "6.0":
        diagnostics.append(
            _error(
                "bundle.plist-info-version",
                "CFBundleInfoDictionaryVersion must be '6.0'.",
            )
        )

    expected_bundle_version = bundle_version(expected_version)
    short_version = _get(payload, "CFBundleShortVersionString", str, diagnostics)
    if short_version is not None and (
        not _VERSION_RE.fullmatch(short_version) or short_version != expected_bundle_version
    ):
        diagnostics.append(
            _error(
                "bundle.plist-version",
                f"CFBundleShortVersionString is {short_version!r}, expected "
                f"{expected_bundle_version!r} in numeric form.",
            )
        )

    build_version = _get(payload, "CFBundleVersion", str, diagnostics)
    if build_version is not None and not _VERSION_RE.fullmatch(build_version):
        diagnostics.append(
            _error(
                "bundle.plist-build-version",
                "CFBundleVersion must contain one to three dot-separated numbers.",
            )
        )

    minimum = _get(payload, "MinimumOSVersion", str, diagnostics)
    if minimum is not None:
        if minimum != expected_minimum_version:
            diagnostics.append(
                _error(
                    "bundle.plist-minimum-version",
                    f"MinimumOSVersion is {minimum!r}, expected {expected_minimum_version!r}.",
                )
            )
        try:
            if version_tuple(minimum) < version_tuple(MINIMUM_IOS_VERSION):
                diagnostics.append(
                    _error(
                        "bundle.plist-minimum-too-low",
                        f"MinimumOSVersion {minimum!r} is below iOS 17.0.",
                    )
                )
        except DsapError:
            diagnostics.append(
                _error(
                    "bundle.plist-minimum-version",
                    f"MinimumOSVersion {minimum!r} is not a valid iOS version.",
                )
            )

    requires_ios = _get(payload, "LSRequiresIPhoneOS", bool, diagnostics)
    if requires_ios is not None and requires_ios is not True:
        diagnostics.append(_error("bundle.plist-requires-ios", "LSRequiresIPhoneOS must be true."))

    supported = _get(payload, "CFBundleSupportedPlatforms", list, diagnostics)
    if supported is not None and "iPhoneOS" not in supported:
        diagnostics.append(
            _error(
                "bundle.plist-platforms",
                "CFBundleSupportedPlatforms must include 'iPhoneOS'.",
            )
        )

    capabilities = _get(payload, "UIRequiredDeviceCapabilities", list, diagnostics)
    if capabilities is not None and "arm64" not in capabilities:
        diagnostics.append(
            _error(
                "bundle.plist-capabilities",
                "UIRequiredDeviceCapabilities must include 'arm64'.",
            )
        )

    families = _get(payload, "UIDeviceFamily", list, diagnostics)
    if families is not None and (
        not families or any(type(item) is not int or item not in {1, 2} for item in families)
    ):
        diagnostics.append(
            _error(
                "bundle.plist-device-family",
                "UIDeviceFamily must be a non-empty list containing only 1 (iPhone) "
                "and/or 2 (iPad) as integers.",
            )
        )

    orientations = _get(payload, "UISupportedInterfaceOrientations", list, diagnostics)
    if orientations is not None and (
        not orientations
        or any(not isinstance(item, str) or item not in _ORIENTATIONS for item in orientations)
    ):
        diagnostics.append(
            _error(
                "bundle.plist-orientations",
                "UISupportedInterfaceOrientations contains an unknown orientation.",
            )
        )

    name = _get(payload, "CFBundleName", str, diagnostics)
    if name is not None and not name.strip():
        diagnostics.append(_error("bundle.plist-name", "CFBundleName must not be blank."))

    launch_name = _get(payload, "UILaunchStoryboardName", str, diagnostics)
    if launch_name is not None and (
        not launch_name.strip()
        or "/" in launch_name
        or "\\" in launch_name
        or launch_name.endswith(".storyboard")
    ):
        diagnostics.append(
            _error(
                "bundle.plist-launch-storyboard",
                "UILaunchStoryboardName must be a storyboard base name without an extension.",
                "The generated bundle contains LaunchScreen.storyboard.",
            )
        )

    return tuple(diagnostics)
