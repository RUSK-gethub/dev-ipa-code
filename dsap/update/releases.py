"""GitHub Releases metadata parsing and update checks."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from dsap import __repository_name__, __repository_owner__, __version__
from dsap.update.client import Opener, fetch_json
from dsap.update.errors import UpdateError
from dsap.update.version import is_newer, parse_version

LATEST_RELEASE_API_URL = (
    f"https://api.github.com/repos/{__repository_owner__}/{__repository_name__}/releases/latest"
)
RELEASES_PAGE_URL = f"https://github.com/{__repository_owner__}/{__repository_name__}/releases"
CHECKSUMS_ASSET_NAME = "checksums.txt"
SETUP_ASSET_NAME = "Dev-ipa-code-Setup.exe"
PORTABLE_ASSET_NAME = "Dev-ipa-code-Portable.zip"


@dataclass(frozen=True)
class ReleaseAsset:
    """One downloadable file attached to a GitHub Release."""

    name: str
    download_url: str
    size: int | None = None


@dataclass(frozen=True)
class ReleaseInfo:
    """The GitHub Release fields needed for update checks."""

    tag: str
    version: str
    name: str
    html_url: str
    published_at: str
    body: str
    assets: tuple[ReleaseAsset, ...]

    def asset(self, name: str) -> ReleaseAsset | None:
        for asset in self.assets:
            if asset.name == name:
                return asset
        return None


@dataclass(frozen=True)
class UpdateCheck:
    """Outcome of comparing the running version with the latest release."""

    current_version: str
    latest_version: str
    update_available: bool
    release: ReleaseInfo

    def to_dict(self) -> dict[str, object]:
        return {
            "current_version": self.current_version,
            "latest_version": self.latest_version,
            "update_available": self.update_available,
            "tag": self.release.tag,
            "name": self.release.name,
            "html_url": self.release.html_url,
            "published_at": self.release.published_at,
            "assets": [
                {
                    "name": asset.name,
                    "download_url": asset.download_url,
                    "size": asset.size,
                }
                for asset in self.release.assets
            ],
        }


def _require_text(payload: Mapping[str, object], key: str) -> str:
    value = payload.get(key)
    if not isinstance(value, str) or not value.strip():
        raise UpdateError(
            f"GitHub Release metadata is missing {key!r}.",
            hint="Check the API response or try again later.",
        )
    return value.strip()


def parse_release(payload: object) -> ReleaseInfo:
    """Validate and convert one GitHub release JSON object."""

    if not isinstance(payload, Mapping):
        raise UpdateError("GitHub Release metadata is not a JSON object.")
    if payload.get("draft") is True:
        raise UpdateError("The latest GitHub Release is still a draft.")
    tag = _require_text(payload, "tag_name")
    parse_version(tag)  # validate tag format early
    raw_assets = payload.get("assets")
    assets: list[ReleaseAsset] = []
    if isinstance(raw_assets, list):
        for item in raw_assets:
            if not isinstance(item, Mapping):
                continue
            name = item.get("name")
            url = item.get("browser_download_url")
            if not isinstance(name, str) or not isinstance(url, str):
                continue
            size = item.get("size")
            assets.append(
                ReleaseAsset(
                    name=name,
                    download_url=url,
                    size=size if isinstance(size, int) and not isinstance(size, bool) else None,
                )
            )
    body = payload.get("body")
    name = payload.get("name")
    html_url = payload.get("html_url")
    published_at = payload.get("published_at")
    return ReleaseInfo(
        tag=tag,
        version=tag.lstrip("vV"),
        name=name if isinstance(name, str) and name else tag,
        html_url=html_url if isinstance(html_url, str) else RELEASES_PAGE_URL,
        published_at=published_at if isinstance(published_at, str) else "",
        body=body if isinstance(body, str) else "",
        assets=tuple(assets),
    )


def check_for_update(
    current_version: str = __version__,
    *,
    opener: Opener | None = None,
    api_url: str = LATEST_RELEASE_API_URL,
    timeout: float = 15.0,
) -> UpdateCheck:
    """Fetch the latest GitHub Release and compare it with *current_version*."""

    payload = fetch_json(api_url, opener=opener, timeout=timeout)
    release = parse_release(payload)
    return UpdateCheck(
        current_version=current_version,
        latest_version=release.version,
        update_available=is_newer(release.version, current_version),
        release=release,
    )


__all__ = [
    "CHECKSUMS_ASSET_NAME",
    "LATEST_RELEASE_API_URL",
    "PORTABLE_ASSET_NAME",
    "RELEASES_PAGE_URL",
    "SETUP_ASSET_NAME",
    "ReleaseAsset",
    "ReleaseInfo",
    "UpdateCheck",
    "check_for_update",
    "parse_release",
]
