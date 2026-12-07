"""Shared extension system used by the CLI and the PySide6 GUI.

The package is Qt-free.  Extensions are untrusted input: manifests are
validated, entry points are kept inside the extension directory, and every
API-mediated operation checks a declared permission at call time.
"""

from __future__ import annotations

from dsap.extensions.archive import (
    MAX_ARCHIVE_BYTES,
    MAX_ARCHIVE_ENTRIES,
    MAX_EXTRACTED_BYTES,
    extract_extension_archive,
    find_archive_extension_root,
)
from dsap.extensions.context import (
    BuildAccess,
    ExtensionContext,
    FileAccess,
    NetworkAccess,
    NetworkResponse,
    ProcessAccess,
    ProcessResult,
    UiAccess,
)
from dsap.extensions.errors import (
    ExtensionContextError,
    ExtensionError,
    ExtensionInstallError,
    ExtensionLoadError,
    ExtensionManifestError,
    ExtensionNotFoundError,
    ExtensionPermissionError,
    ExtensionStateError,
)
from dsap.extensions.manager import ExtensionManager, ExtensionRecord, ExtensionStatus
from dsap.extensions.manifest import (
    MANIFEST_FILENAME,
    MAX_MANIFEST_BYTES,
    SUPPORTED_API_VERSION,
    ExtensionManifest,
    ValidatedExtension,
    load_manifest,
    validate_extension_directory,
)
from dsap.extensions.paths import default_extensions_dir
from dsap.extensions.permissions import (
    PERMISSION_LABELS,
    Permission,
    describe_permissions,
)
from dsap.extensions.state import (
    STATE_FILENAME,
    STATE_VERSION,
    ExtensionState,
    ExtensionStateStore,
    state_path,
)

__all__ = [
    "MANIFEST_FILENAME",
    "MAX_ARCHIVE_BYTES",
    "MAX_ARCHIVE_ENTRIES",
    "MAX_EXTRACTED_BYTES",
    "MAX_MANIFEST_BYTES",
    "PERMISSION_LABELS",
    "STATE_FILENAME",
    "STATE_VERSION",
    "SUPPORTED_API_VERSION",
    "BuildAccess",
    "ExtensionContext",
    "ExtensionContextError",
    "ExtensionError",
    "ExtensionInstallError",
    "ExtensionLoadError",
    "ExtensionManager",
    "ExtensionManifest",
    "ExtensionManifestError",
    "ExtensionNotFoundError",
    "ExtensionPermissionError",
    "ExtensionRecord",
    "ExtensionState",
    "ExtensionStateError",
    "ExtensionStateStore",
    "ExtensionStatus",
    "FileAccess",
    "NetworkAccess",
    "NetworkResponse",
    "Permission",
    "ProcessAccess",
    "ProcessResult",
    "UiAccess",
    "ValidatedExtension",
    "default_extensions_dir",
    "describe_permissions",
    "extract_extension_archive",
    "find_archive_extension_root",
    "load_manifest",
    "state_path",
    "validate_extension_directory",
]
