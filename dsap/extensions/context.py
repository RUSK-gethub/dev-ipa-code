"""The API object passed to extension ``activate`` functions.

Every operation is checked against the permissions declared in the manifest at
call time.  This is an API-level guard, not an operating-system sandbox: an
extension runs in the same Python process and can bypass these helpers by using
the standard library directly.
"""

from __future__ import annotations

import contextlib
import os
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING
from uuid import uuid4

from dsap.core.errors import CleanError
from dsap.core.fs import is_reparse_point, require_within
from dsap.extensions.errors import ExtensionContextError
from dsap.extensions.permissions import Permission, require_permission

if TYPE_CHECKING:
    from dsap.build import BuildRun, ProjectAnalysis
    from dsap.config import LoadedProject

_MAX_UI_MESSAGE_LENGTH = 500
_MAX_PROCESS_OUTPUT = 64 * 1024
_MAX_NETWORK_BYTES = 1_000_000
_WINDOWS_RESERVED_NAMES = frozenset(
    {
        "con",
        "prn",
        "aux",
        "nul",
        *(f"com{index}" for index in range(1, 10)),
        *(f"lpt{index}" for index in range(1, 10)),
    }
)


@dataclass(frozen=True, slots=True)
class ProcessResult:
    """Captured result of one extension-initiated process."""

    returncode: int
    stdout: str
    stderr: str


@dataclass(frozen=True, slots=True)
class NetworkResponse:
    """Captured result of one extension-initiated HTTP(S) request."""

    url: str
    status: int
    text: str
    headers: tuple[tuple[str, str], ...]


def _safe_path(root: Path, relative_path: str, *, label: str) -> Path:
    path = Path(relative_path)
    if not relative_path or path.is_absolute() or path.drive or path.anchor:
        raise ExtensionContextError(
            f"{label} must be a relative path inside the extension scope: {relative_path!r}",
        )
    if any(part == ".." for part in path.parts):
        raise ExtensionContextError(
            f"{label} must not contain '..': {relative_path!r}",
        )
    if ":" in relative_path:
        raise ExtensionContextError(
            f"{label} must not contain a drive letter or alternate data stream: {relative_path!r}",
        )
    if any(character < " " or character == "\x7f" for character in relative_path):
        raise ExtensionContextError(
            f"{label} must not contain control characters: {relative_path!r}",
        )
    for segment in path.parts:
        if segment.endswith((" ", ".")):
            raise ExtensionContextError(
                f"{label} must not contain Windows-unsafe path segments: {relative_path!r}",
            )
        if segment.split(".", 1)[0].lower() in _WINDOWS_RESERVED_NAMES:
            raise ExtensionContextError(
                f"{label} must not contain Windows-reserved names: {relative_path!r}",
            )
    if path == Path("."):
        return root

    current = root
    for part in path.parts:
        current = current / part
        if is_reparse_point(current):
            raise ExtensionContextError(
                f"Refusing {label} through a symlink or junction: {current}",
            )

    try:
        return require_within(current, root, label=label)
    except CleanError as exc:
        raise ExtensionContextError(
            f"{label} escapes the allowed directory: {relative_path!r}",
        ) from exc


class FileAccess:
    """Project-scoped file helpers with path and symlink checks."""

    def __init__(self, context: ExtensionContext) -> None:
        self._context = context

    def read_text(self, relative_path: str, *, encoding: str = "utf-8") -> str:
        """Read a UTF-8 text file from the loaded project."""

        self._context._require(Permission.FILES)
        root = self._context._require_project_root()
        target = _safe_path(root, relative_path, label="file path")
        if not target.is_file():
            raise ExtensionContextError(f"Project file does not exist: {relative_path!r}")
        try:
            return target.read_text(encoding=encoding)
        except (OSError, UnicodeDecodeError) as exc:
            raise ExtensionContextError(
                f"Could not read project file {relative_path!r}: {exc}",
            ) from exc

    def write_text(
        self,
        relative_path: str,
        text: str,
        *,
        encoding: str = "utf-8",
    ) -> Path:
        """Atomically write a text file inside the loaded project."""

        self._context._require(Permission.FILES)
        root = self._context._require_project_root()
        target = _safe_path(root, relative_path, label="file path")
        if target.is_dir():
            raise ExtensionContextError(f"Project path is a directory: {relative_path!r}")
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise ExtensionContextError(
                f"Could not create the parent directory for {relative_path!r}: {exc}",
            ) from exc
        target = _safe_path(root, relative_path, label="file path")

        temporary = target.with_name(f".{target.name}.tmp-{uuid4().hex}")
        try:
            temporary.write_text(text, encoding=encoding)
            os.replace(temporary, target)
        except OSError as exc:
            with contextlib.suppress(OSError):
                temporary.unlink(missing_ok=True)
            raise ExtensionContextError(
                f"Could not write project file {relative_path!r}: {exc}",
            ) from exc
        return target

    def list_dir(self, relative_path: str = ".") -> tuple[str, ...]:
        """Return sorted entry names from a project directory."""

        self._context._require(Permission.FILES)
        root = self._context._require_project_root()
        target = _safe_path(root, relative_path, label="directory path")
        if not target.is_dir():
            raise ExtensionContextError(f"Project directory does not exist: {relative_path!r}")
        try:
            return tuple(sorted(entry.name for entry in target.iterdir()))
        except OSError as exc:
            raise ExtensionContextError(
                f"Could not list project directory {relative_path!r}: {exc}",
            ) from exc

    def read_extension_text(self, relative_path: str, *, encoding: str = "utf-8") -> str:
        """Read a text file from the extension's own directory."""

        self._context._require(Permission.FILES)
        root = self._context.extension_root
        target = _safe_path(root, relative_path, label="extension file path")
        if not target.is_file():
            raise ExtensionContextError(f"Extension file does not exist: {relative_path!r}")
        try:
            return target.read_text(encoding=encoding)
        except (OSError, UnicodeDecodeError) as exc:
            raise ExtensionContextError(
                f"Could not read extension file {relative_path!r}: {exc}",
            ) from exc

    def list_extension_dir(self, relative_path: str = ".") -> tuple[str, ...]:
        """Return sorted entry names from the extension's own directory."""

        self._context._require(Permission.FILES)
        root = self._context.extension_root
        target = _safe_path(root, relative_path, label="extension directory path")
        if not target.is_dir():
            raise ExtensionContextError(
                f"Extension directory does not exist: {relative_path!r}",
            )
        try:
            return tuple(sorted(entry.name for entry in target.iterdir()))
        except OSError as exc:
            raise ExtensionContextError(
                f"Could not list extension directory {relative_path!r}: {exc}",
            ) from exc


class ProcessAccess:
    """Shell-free external process execution for extensions."""

    def __init__(self, context: ExtensionContext) -> None:
        self._context = context

    def run(
        self,
        arguments: Sequence[str],
        *,
        cwd: str | None = None,
        timeout: float = 30.0,
        max_output_bytes: int = _MAX_PROCESS_OUTPUT,
    ) -> ProcessResult:
        """Run an executable with an argument list and captured output."""

        self._context._require(Permission.PROCESS)
        if isinstance(arguments, str):
            raise ExtensionContextError(
                "Process arguments must be a list of strings, not a single string."
            )
        values = tuple(arguments)
        if not values or any(not isinstance(value, str) or not value for value in values):
            raise ExtensionContextError("Process arguments must be a non-empty list of strings.")
        if timeout <= 0:
            raise ExtensionContextError("Process timeout must be greater than zero.")
        if max_output_bytes <= 0:
            raise ExtensionContextError("max_output_bytes must be greater than zero.")

        root = self._context._require_project_root()
        working_directory = (
            root if cwd is None else _safe_path(root, cwd, label="process working directory")
        )
        if not working_directory.is_dir():
            raise ExtensionContextError(
                f"Process working directory does not exist: {working_directory}"
            )

        try:
            completed = subprocess.run(
                list(values),
                cwd=str(working_directory),
                shell=False,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise ExtensionContextError(
                f"Process timed out after {timeout:g} seconds: {values[0]!r}",
            ) from exc
        except OSError as exc:
            raise ExtensionContextError(
                f"Could not start process {values[0]!r}: {exc}",
            ) from exc

        return ProcessResult(
            returncode=completed.returncode,
            stdout=completed.stdout[:max_output_bytes],
            stderr=completed.stderr[:max_output_bytes],
        )


class NetworkAccess:
    """HTTP(S) access for extensions, with scheme and size checks."""

    def __init__(self, context: ExtensionContext) -> None:
        self._context = context

    def get_text(
        self,
        url: str,
        *,
        timeout: float = 10.0,
        max_bytes: int = _MAX_NETWORK_BYTES,
    ) -> NetworkResponse:
        """Fetch a text response from an HTTP or HTTPS URL."""

        self._context._require(Permission.NETWORK)
        if timeout <= 0:
            raise ExtensionContextError("Network timeout must be greater than zero.")
        if max_bytes <= 0:
            raise ExtensionContextError("max_bytes must be greater than zero.")

        parsed = urllib.parse.urlsplit(url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ExtensionContextError(
                "Extension network access only supports absolute HTTP or HTTPS URLs.",
            )

        request = urllib.request.Request(
            url,
            headers={"User-Agent": "dsap-extension/1"},
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                body = response.read(max_bytes + 1)
                if len(body) > max_bytes:
                    raise ExtensionContextError(
                        f"Network response exceeded the {max_bytes}-byte limit: {url}",
                    )
                charset = response.headers.get_content_charset() or "utf-8"
                text = body.decode(charset, errors="replace")
                headers = tuple((str(name), str(value)) for name, value in response.headers.items())
                status = int(getattr(response, "status", 200))
        except ExtensionContextError:
            raise
        except (urllib.error.URLError, OSError, ValueError) as exc:
            raise ExtensionContextError(f"Network request failed for {url}: {exc}") from exc

        return NetworkResponse(url=url, status=status, text=text, headers=headers)


class UiAccess:
    """A narrow UI API: extension messages, not arbitrary widget replacement."""

    def __init__(self, context: ExtensionContext) -> None:
        self._context = context

    def show_message(self, message: str) -> None:
        """Send a short message to the GUI status bar."""

        self._context._require(Permission.UI)
        text = message.strip()
        if not text:
            raise ExtensionContextError("UI messages must not be empty.")
        self._context._emit_ui(text[:_MAX_UI_MESSAGE_LENGTH])


class BuildAccess:
    """Build analysis and execution through the shared core API."""

    def __init__(self, context: ExtensionContext) -> None:
        self._context = context

    def analyze(self) -> ProjectAnalysis:
        """Run the shared Project Analyzer for the loaded project."""

        self._context._require(Permission.BUILD)
        from dsap.build import analyze_project

        return analyze_project(self._context._load_project())

    def run(self, *, analyze_only: bool = True) -> BuildRun:
        """Run the shared build pipeline; full builds require the same permission."""

        self._context._require(Permission.BUILD)
        from dsap.build import BuildPipeline

        return BuildPipeline(self._context._load_project()).run(analyze_only=analyze_only)


class ExtensionContext:
    """The object passed to an extension's ``activate(context)`` function."""

    def __init__(
        self,
        extension_id: str,
        extension_root: Path,
        permissions: frozenset[Permission],
        *,
        project_root_provider: Callable[[], Path | None],
        ui_emitter: Callable[[str], None] | None = None,
    ) -> None:
        self.extension_id = extension_id
        self.extension_root = extension_root
        self.permissions = permissions
        self._project_root_provider = project_root_provider
        self._ui_emitter = ui_emitter
        self.files = FileAccess(self)
        self.process = ProcessAccess(self)
        self.network = NetworkAccess(self)
        self.ui = UiAccess(self)
        self.build = BuildAccess(self)

    @property
    def project_root(self) -> Path | None:
        """Return the currently loaded project root, if any."""

        return self._project_root_provider()

    def _require(self, permission: Permission) -> None:
        require_permission(self.extension_id, self.permissions, permission)

    def _require_project_root(self) -> Path:
        root = self.project_root
        if root is None:
            raise ExtensionContextError(
                "This extension API requires a loaded project, but no project is open.",
                hint="Open a project with dsap.toml before using project-scoped APIs.",
            )
        return root

    def _load_project(self) -> LoadedProject:
        root = self._require_project_root()
        from dsap.config import load_project

        return load_project(root)

    def _emit_ui(self, message: str) -> None:
        if self._ui_emitter is not None:
            self._ui_emitter(message)


__all__ = [
    "BuildAccess",
    "ExtensionContext",
    "FileAccess",
    "NetworkAccess",
    "NetworkResponse",
    "ProcessAccess",
    "ProcessResult",
    "UiAccess",
]
