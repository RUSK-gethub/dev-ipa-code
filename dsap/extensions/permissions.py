"""Extension permission declarations and runtime checks."""

from __future__ import annotations

from enum import StrEnum

from dsap.extensions.errors import ExtensionPermissionError


class Permission(StrEnum):
    """Permissions an extension can declare in ``extension.json``."""

    FILES = "files"
    PROCESS = "process"
    NETWORK = "network"
    UI = "ui"
    BUILD = "build"


PERMISSION_LABELS: dict[Permission, str] = {
    Permission.FILES: "project file access",
    Permission.PROCESS: "external process execution",
    Permission.NETWORK: "network access",
    Permission.UI: "GUI status messages",
    Permission.BUILD: "build analysis and execution",
}


def describe_permissions(permissions: tuple[Permission, ...] | frozenset[Permission]) -> str:
    """Return a readable, stable permission summary."""

    if not permissions:
        return "none"
    ordered = [permission for permission in Permission if permission in permissions]
    return ", ".join(PERMISSION_LABELS[permission] for permission in ordered)


def require_permission(
    extension_id: str,
    permissions: frozenset[Permission],
    permission: Permission,
) -> None:
    """Raise when *permission* was not declared by the extension."""

    if permission in permissions:
        return
    raise ExtensionPermissionError(
        f"Extension {extension_id!r} called a {permission.value!r} API without "
        "declaring that permission.",
        hint=(
            f"Add {permission.value!r} to the permissions array in extension.json "
            "only when the extension genuinely needs it."
        ),
    )


__all__ = [
    "PERMISSION_LABELS",
    "Permission",
    "describe_permissions",
    "require_permission",
]
