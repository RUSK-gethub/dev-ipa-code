"""GitHub Releases update checks, SHA-256 verification, and rollback-safe apply."""

from __future__ import annotations

from dsap.update.apply import ApplyResult, apply_portable_update, extract_portable
from dsap.update.checksums import (
    expected_sha256,
    parse_checksums,
    sha256_file,
    stream_sha256,
    verify_sha256,
)
from dsap.update.client import download_file, fetch_json, fetch_text
from dsap.update.errors import (
    InvalidVersionError,
    UpdateApplyError,
    UpdateError,
    UpdateVerificationError,
)
from dsap.update.releases import (
    CHECKSUMS_ASSET_NAME,
    LATEST_RELEASE_API_URL,
    PORTABLE_ASSET_NAME,
    RELEASES_PAGE_URL,
    SETUP_ASSET_NAME,
    ReleaseAsset,
    ReleaseInfo,
    UpdateCheck,
    check_for_update,
    parse_release,
)
from dsap.update.version import SemVer, compare_versions, is_newer, parse_version

__all__ = [
    "CHECKSUMS_ASSET_NAME",
    "LATEST_RELEASE_API_URL",
    "PORTABLE_ASSET_NAME",
    "RELEASES_PAGE_URL",
    "SETUP_ASSET_NAME",
    "ApplyResult",
    "InvalidVersionError",
    "ReleaseAsset",
    "ReleaseInfo",
    "SemVer",
    "UpdateApplyError",
    "UpdateCheck",
    "UpdateError",
    "UpdateVerificationError",
    "apply_portable_update",
    "check_for_update",
    "compare_versions",
    "download_file",
    "expected_sha256",
    "extract_portable",
    "fetch_json",
    "fetch_text",
    "is_newer",
    "parse_checksums",
    "parse_release",
    "parse_version",
    "sha256_file",
    "stream_sha256",
    "verify_sha256",
]
