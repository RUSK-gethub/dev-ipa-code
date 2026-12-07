"""Discovery and in-process loading of extension modules."""

from __future__ import annotations

import hashlib
import importlib.util
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import TYPE_CHECKING

from dsap.extensions.errors import ExtensionError, ExtensionLoadError
from dsap.extensions.manifest import MANIFEST_FILENAME, ValidatedExtension

if TYPE_CHECKING:
    from dsap.extensions.context import ExtensionContext


@dataclass(frozen=True, slots=True)
class LoadedExtensionModule:
    """An imported extension module and its lifecycle callables."""

    package_name: str
    module_name: str
    module: ModuleType
    activate: Callable[[ExtensionContext], None]
    deactivate: Callable[[], None] | None


def discover_extension_directories(root: Path) -> tuple[Path, ...]:
    """Return immediate child directories that contain an ``extension.json``."""

    if not root.exists():
        return ()
    if not root.is_dir():
        raise ExtensionError(f"Extensions path is not a directory: {root}")

    try:
        entries = sorted(root.iterdir(), key=lambda item: item.name.lower())
    except OSError as exc:
        raise ExtensionError(f"Could not list the extensions directory {root}: {exc}") from exc

    directories: list[Path] = []
    for entry in entries:
        if entry.name.startswith("."):
            continue
        if not entry.is_dir():
            continue
        if (entry / MANIFEST_FILENAME).exists():
            directories.append(entry)
    return tuple(directories)


def _package_name(validated: ValidatedExtension) -> str:
    digest = hashlib.sha256(f"{validated.root}:{validated.manifest.id}".encode()).hexdigest()[:12]
    return f"_dsap_ext_{digest}"


def _remove_modules(package_name: str) -> None:
    for name in list(sys.modules):
        if name == package_name or name.startswith(f"{package_name}."):
            sys.modules.pop(name, None)


def load_extension_module(validated: ValidatedExtension) -> LoadedExtensionModule:
    """Import the extension's ``main`` file under a unique package name.

    Relative imports such as ``from .helper import value`` work because the
    entry point is loaded as a submodule of a synthetic package whose search
    path is the entry point's directory.
    """

    package_name = _package_name(validated)
    module_name = f"{package_name}.main"
    package_spec = importlib.util.spec_from_loader(package_name, loader=None, is_package=True)
    if package_spec is None:
        raise ExtensionLoadError(
            f"Could not create a package for extension {validated.manifest.id!r}."
        )

    package = importlib.util.module_from_spec(package_spec)
    package.__path__ = [str(validated.main_path.parent)]
    package.__package__ = package_name
    package.__file__ = str(validated.main_path)
    sys.modules[package_name] = package

    try:
        module_spec = importlib.util.spec_from_file_location(module_name, validated.main_path)
        if module_spec is None or module_spec.loader is None:
            raise ExtensionLoadError(
                f"Could not load extension entry point: {validated.main_path}",
            )
        module = importlib.util.module_from_spec(module_spec)
        sys.modules[module_name] = module
        module_spec.loader.exec_module(module)
    except BaseException:
        _remove_modules(package_name)
        raise

    activate = getattr(module, "activate", None)
    if not callable(activate):
        _remove_modules(package_name)
        raise ExtensionLoadError(
            f"Extension {validated.manifest.id!r} does not define a callable activate(context).",
            hint="Add 'def activate(context): ...' to the extension main file.",
        )

    deactivate = getattr(module, "deactivate", None)
    if deactivate is not None and not callable(deactivate):
        _remove_modules(package_name)
        raise ExtensionLoadError(
            f"Extension {validated.manifest.id!r} defines a non-callable deactivate.",
            hint="deactivate must be callable or omitted.",
        )

    return LoadedExtensionModule(
        package_name=package_name,
        module_name=module_name,
        module=module,
        activate=activate,
        deactivate=deactivate,
    )


def unload_extension_module(loaded: LoadedExtensionModule) -> None:
    """Call ``deactivate`` (if present) and remove the extension from ``sys.modules``."""

    try:
        if loaded.deactivate is not None:
            loaded.deactivate()
    finally:
        _remove_modules(loaded.package_name)


__all__ = [
    "LoadedExtensionModule",
    "discover_extension_directories",
    "load_extension_module",
    "unload_extension_module",
]
