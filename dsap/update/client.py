"""Network helpers for release checks and downloads with injectable openers."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Any, Protocol

from dsap import __version__
from dsap.update.errors import UpdateError

DEFAULT_TIMEOUT = 15.0
DOWNLOAD_TIMEOUT = 120.0
CHUNK_SIZE = 256 * 1024


class Opener(Protocol):
    def __call__(self, request: Any, *, timeout: float = ...) -> Any: ...


def _headers(url: str) -> dict[str, str]:
    headers = {
        "User-Agent": f"dev-ipa-code/{__version__}",
        "Accept": "application/octet-stream,application/json;q=0.9,*/*;q=0.8",
    }
    if "api.github.com" in url:
        headers["Accept"] = "application/vnd.github+json"
    return headers


def _default_opener(request: Any, *, timeout: float = DEFAULT_TIMEOUT) -> Any:
    return urllib.request.urlopen(request, timeout=timeout)  # noqa: S310 - fixed HTTPS API


def _build_request(url: str) -> urllib.request.Request:
    if not url.lower().startswith(("https://", "http://")):
        raise UpdateError(f"Refusing to fetch a non-HTTP URL: {url}")
    return urllib.request.Request(url, headers=_headers(url))


def _open(opener: Opener | None, url: str, timeout: float) -> Any:
    request = _build_request(url)
    selected: Opener = opener if opener is not None else _default_opener
    try:
        return selected(request, timeout=timeout)
    except urllib.error.HTTPError as exc:
        raise UpdateError(
            f"GitHub returned HTTP {exc.code} for {url}",
            hint="Check network access and whether a release has been published.",
        ) from exc
    except urllib.error.URLError as exc:
        raise UpdateError(
            f"Could not reach {url}: {exc.reason}",
            hint="Check the network connection and proxy settings.",
        ) from exc
    except OSError as exc:
        raise UpdateError(f"Could not reach {url}: {exc}") from exc


def fetch_json(
    url: str,
    *,
    opener: Opener | None = None,
    timeout: float = DEFAULT_TIMEOUT,
) -> object:
    """Fetch and decode a JSON document."""

    with _open(opener, url, timeout) as response:
        try:
            raw = response.read()
        except OSError as exc:
            raise UpdateError(f"Could not read {url}: {exc}") from exc
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise UpdateError(f"Invalid JSON from {url}: {exc}") from exc


def fetch_text(
    url: str,
    *,
    opener: Opener | None = None,
    timeout: float = DEFAULT_TIMEOUT,
) -> str:
    """Fetch a UTF-8 text document such as ``checksums.txt``."""

    with _open(opener, url, timeout) as response:
        try:
            raw: bytes = response.read()
        except OSError as exc:
            raise UpdateError(f"Could not read {url}: {exc}") from exc
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise UpdateError(f"Invalid UTF-8 from {url}: {exc}") from exc


def download_file(
    url: str,
    destination: Path,
    *,
    opener: Opener | None = None,
    timeout: float = DOWNLOAD_TIMEOUT,
    progress: Callable[[int, int | None], None] | None = None,
) -> Path:
    """Stream *url* into *destination* atomically via a ``.part`` file."""

    target = Path(destination)
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".part")
    try:
        with _open(opener, url, timeout) as response:
            length_header = response.headers.get("Content-Length") if response.headers else None
            total = int(length_header) if length_header and length_header.isdigit() else None
            processed = 0
            with partial.open("wb") as handle:
                while chunk := response.read(CHUNK_SIZE):
                    handle.write(chunk)
                    processed += len(chunk)
                    if progress is not None:
                        progress(processed, total)
        os.replace(partial, target)
    except UpdateError:
        partial.unlink(missing_ok=True)
        raise
    except OSError as exc:
        partial.unlink(missing_ok=True)
        raise UpdateError(f"Could not download {url}: {exc}") from exc
    return target


__all__ = ["fetch_json", "fetch_text", "download_file"]
