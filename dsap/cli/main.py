"""``dsap`` command-line entry point and argument parser."""

from __future__ import annotations

import argparse
import logging
import sys
import traceback
from collections.abc import Callable, Sequence

from dsap import (
    __cli_name__,
    __license_id__,
    __license_name__,
    __product_name__,
    __project_name__,
    __readme_url__,
    __repository_url__,
    __version__,
)
from dsap.cli.commands import (
    build_cmd,
    clean,
    credits,
    doctor,
    extensions_cmd,
    gui,
    hash_cmd,
    init,
    inspect_cmd,
    languages,
    report,
    stubs,
    update_cmd,
)
from dsap.core.console import Console
from dsap.core.errors import DsapError
from dsap.core.exit_codes import ExitCode
from dsap.hash import SUPPORTED_ALGORITHMS

CommandHandler = Callable[[argparse.Namespace, Console], int]

_VERSION_TEXT = (
    f"{__project_name__} {__version__}\n"
    f"{__product_name__}\n"
    f"Repository: {__repository_url__}\n"
    f"License: {__license_name__} ({__license_id__})"
)

_EPILOG = f"""examples:
  dsap init MyApp
  dsap doctor
  dsap build --analyze
  dsap inspect .\\dist\\MyApp.ipa
  dsap languages
  dsap hash .\\dist\\MyApp.ipa
  dsap hash .\\dist\\MyApp.ipa --checksums .\\dist\\checksums.txt
  dsap hash verify .\\dist\\MyApp.ipa --algorithm sha256 --value EXPECTED_HASH
  dsap extensions list
  dsap update --check
  dsap credits
  dsap gui

project:
  {__repository_url__}
  {__readme_url__}
"""

_COMMON = argparse.ArgumentParser(add_help=False)
_COMMON.add_argument(
    "-v",
    "--verbose",
    action="store_true",
    default=argparse.SUPPRESS,
    help="enable debug logging",
)
_COMMON.add_argument(
    "-q",
    "--quiet",
    action="store_true",
    default=argparse.SUPPRESS,
    help="reduce output where supported",
)
_COMMON.add_argument(
    "--no-color",
    action="store_true",
    default=argparse.SUPPRESS,
    help="disable ANSI colors",
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=__cli_name__,
        description=f"{__project_name__} - {__product_name__}",
        epilog=_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        parents=[_COMMON],
    )
    parser.add_argument(
        "-V",
        "--version",
        action="version",
        version=_VERSION_TEXT,
        help="show version and project information",
    )

    subparsers = parser.add_subparsers(
        dest="command",
        title="commands",
        metavar="COMMAND",
    )

    init_parser = subparsers.add_parser(
        "init",
        parents=[_COMMON],
        help="create a new project scaffold",
        description="Create a new Dev ipa code project directory.",
    )
    init_parser.add_argument("name", help="project directory name")
    init_parser.add_argument(
        "--bundle-id",
        help="override the generated bundle identifier",
    )

    doctor_parser = subparsers.add_parser(
        "doctor",
        parents=[_COMMON],
        help="diagnose the local development environment",
    )
    doctor_parser.add_argument("--json", action="store_true", help="emit JSON")

    clean_parser = subparsers.add_parser(
        "clean",
        parents=[_COMMON],
        help="remove generated build output",
    )
    clean_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="list what would be removed without deleting anything",
    )

    build_parser = subparsers.add_parser(
        "build",
        parents=[_COMMON],
        help="analyze, compile, link, assemble, and package an app",
        description=(
            "Run build analysis and compile C, C++, Objective-C, Swift, and Rust "
            "sources to object files for the configured iOS target. When an "
            "Apple-compatible linker driver and iPhoneOS SDK are available, link "
            "an executable, assemble an unsigned .app directory, and package a "
            "structurally validated unsigned IPA under build.output. Code signing, "
            "provisioning, notarization, and device installation are not implemented. "
            "Use --analyze for a compiler-free report."
        ),
    )
    build_parser.add_argument(
        "--target",
        help="target identifier, for example ios17 or ios18.1",
    )
    build_parser.add_argument(
        "--configuration",
        choices=("debug", "release"),
        help="build configuration override",
    )
    build_parser.add_argument(
        "--analyze",
        "--dry-run",
        dest="analyze",
        action="store_true",
        help="run analysis and dispatch planning without compiling or linking",
    )
    build_parser.add_argument("--json", action="store_true", help="emit JSON")

    inspect_parser = subparsers.add_parser(
        "inspect",
        parents=[_COMMON],
        help="validate an IPA file structurally",
        description=(
            "Validate the ZIP layout, Payload/<App>.app structure, Info.plist, "
            "PkgInfo, and bundle executable of an IPA. This is a structural check; "
            "code signatures, provisioning profiles, entitlements, and Apple "
            "distribution requirements are not verified."
        ),
    )
    inspect_parser.add_argument("path", help="path to an .ipa file")
    inspect_parser.add_argument("--json", action="store_true", help="emit JSON")

    languages_parser = subparsers.add_parser(
        "languages",
        parents=[_COMMON],
        help="list language adapters and detected tools",
    )
    languages_parser.add_argument("--json", action="store_true", help="emit JSON")

    report_parser = subparsers.add_parser(
        "report",
        parents=[_COMMON],
        help="print a diagnostic report",
    )
    report_parser.add_argument("--json", action="store_true", help="emit JSON")

    subparsers.add_parser(
        "credits",
        parents=[_COMMON],
        help="show project, license, and repository credits",
    )

    hash_parser = subparsers.add_parser(
        "hash",
        parents=[_COMMON],
        help="generate or verify SHA-1 / SHA-256 hashes",
        description=(
            "Generate SHA-1 / SHA-256 hashes for one or more files, write a "
            "checksums.txt manifest, or use 'dsap hash verify FILE --value HASH' "
            "to verify a digest. A matching hash proves byte identity only; it does "
            "not prove publisher identity or Apple code-signature validity."
        ),
    )
    hash_parser.add_argument("paths", nargs="+", metavar="FILE", help="file to hash")
    hash_parser.add_argument(
        "--algorithm",
        choices=SUPPORTED_ALGORITHMS,
        default=None,
        help="hash algorithm (default: sha256)",
    )
    hash_parser.add_argument(
        "--all",
        action="store_true",
        help="generate both SHA-1 and SHA-256",
    )
    hash_parser.add_argument(
        "--value",
        metavar="EXPECTED_HASH",
        help="expected digest for 'hash verify'",
    )
    hash_parser.add_argument(
        "--checksums",
        metavar="PATH",
        help="write a 'DIGEST  FILE' checksum manifest for the hashed files",
    )
    hash_parser.add_argument(
        "--base-dir",
        metavar="DIR",
        help="make --checksums names relative to DIR",
    )
    hash_parser.add_argument("--json", action="store_true", help="emit JSON")
    hash_parser.add_argument(
        "--no-progress",
        action="store_true",
        help="disable interactive progress output",
    )

    licenses_parser = subparsers.add_parser(
        "licenses",
        parents=[_COMMON],
        help=f"license inventory commands (not implemented in v{__version__})",
    )
    licenses_sub = licenses_parser.add_subparsers(
        dest="licenses_command",
        metavar="ACTION",
    )
    for action in ("scan", "report", "check"):
        licenses_sub.add_parser(action, parents=[_COMMON])

    extensions_parser = subparsers.add_parser(
        "extensions",
        parents=[_COMMON],
        help="list and manage installed extensions",
        description=(
            "Validate, install, enable, disable, and remove local extensions. "
            "Extensions are disabled after installation and run in-process only "
            "after explicit enablement. They are not sandboxed."
        ),
    )
    extensions_sub = extensions_parser.add_subparsers(
        dest="extensions_command",
        metavar="ACTION",
    )
    extensions_list = extensions_sub.add_parser(
        "list",
        parents=[_COMMON],
        help="list installed extensions",
    )
    extensions_list.add_argument("--json", action="store_true", help="emit JSON")
    extensions_list.add_argument(
        "--root",
        metavar="DIR",
        help="override the extensions directory",
    )

    extensions_install = extensions_sub.add_parser(
        "install",
        parents=[_COMMON],
        help="install a local extension directory or ZIP archive",
    )
    extensions_install.add_argument(
        "source",
        metavar="PATH",
        help="directory or .zip archive containing extension.json",
    )
    extensions_install.add_argument(
        "--force",
        action="store_true",
        help="replace an existing installation",
    )
    extensions_install.add_argument(
        "--root",
        metavar="DIR",
        help="override the extensions directory",
    )

    for action, help_text in (
        ("enable", "enable and load an installed extension"),
        ("disable", "deactivate and disable an installed extension"),
        ("remove", "delete an installed extension directory"),
    ):
        action_parser = extensions_sub.add_parser(
            action,
            parents=[_COMMON],
            help=help_text,
        )
        action_parser.add_argument("name", metavar="ID", help="extension identifier")
        action_parser.add_argument(
            "--root",
            metavar="DIR",
            help="override the extensions directory",
        )

    update_parser = subparsers.add_parser(
        "update",
        parents=[_COMMON],
        help="check GitHub Releases for a newer version and verify downloads",
        description=(
            "Check the latest GitHub Release for a newer version, download the "
            "release asset with its checksums.txt SHA-256 digest, verify the "
            "download, and optionally apply the portable archive with a backup "
            "and rollback on failure. Automatic update checks never run without "
            "user confirmation; the download is not installed when verification "
            "fails."
        ),
    )
    update_parser.add_argument(
        "--check",
        action="store_true",
        help="only report whether a newer release exists",
    )
    update_parser.add_argument(
        "--yes",
        action="store_true",
        help="skip the confirmation prompt",
    )
    update_parser.add_argument(
        "--json",
        action="store_true",
        help="emit JSON (without --yes this only reports the available update)",
    )
    update_parser.add_argument(
        "--asset",
        choices=("auto", "installer", "portable"),
        default="auto",
        help="which release asset to download (default: auto)",
    )
    update_parser.add_argument(
        "--download-dir",
        metavar="DIR",
        help="directory where the verified download is saved",
    )
    update_parser.add_argument(
        "--install-dir",
        metavar="DIR",
        help="apply Dev-ipa-code-Portable.zip into DIR with backup and rollback",
    )
    update_parser.add_argument(
        "--run-installer",
        action="store_true",
        help="launch the verified Dev-ipa-code-Setup.exe after confirmation",
    )

    gui_parser = subparsers.add_parser(
        "gui",
        parents=[_COMMON],
        help="launch the PySide6 GUI (requires the gui extra)",
        description=(
            "Launch the PySide6 GUI. It provides a main window, Activity Bar, "
            "Sidebar, Editor Area, Bottom Panel, integrated terminal, extension "
            "management, and shared analysis/build execution with streaming build "
            "logs. Signing, provisioning, notarization, and device installation "
            "are not implemented."
        ),
    )
    gui_parser.add_argument(
        "--smoke-test",
        action="store_true",
        help="construct and close the main window without entering the event loop",
    )

    return parser


_HANDLERS: dict[str, CommandHandler] = {
    "init": init.run,
    "doctor": doctor.run,
    "clean": clean.run,
    "build": build_cmd.run,
    "inspect": inspect_cmd.run,
    "languages": languages.run,
    "report": report.run,
    "credits": credits.run,
    "hash": hash_cmd.run,
    "licenses": stubs.run,
    "extensions": extensions_cmd.run,
    "update": update_cmd.run,
    "gui": gui.run,
}


def _configure_logging(args: argparse.Namespace) -> None:
    if getattr(args, "quiet", False):
        level = logging.ERROR
    elif getattr(args, "verbose", False):
        level = logging.DEBUG
    else:
        level = logging.INFO

    logging.basicConfig(
        level=level,
        format="%(levelname)s %(name)s: %(message)s",
        stream=sys.stderr,
        force=True,
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    _configure_logging(args)

    console = Console(color=False if getattr(args, "no_color", False) else None)
    command = getattr(args, "command", None)
    if command is None:
        parser.print_help()
        return int(ExitCode.OK)

    handler = _HANDLERS.get(command)
    if handler is None:
        parser.error(f"unknown command: {command}")
        return int(ExitCode.USAGE)

    try:
        return int(handler(args, console))
    except DsapError as exc:
        console.error(exc.message)
        if exc.hint:
            console.hint(exc.hint)
        return int(exc.exit_code)
    except KeyboardInterrupt:
        console.error("Interrupted.")
        return 130
    except BrokenPipeError:
        return int(ExitCode.OK)
    except Exception as exc:  # pragma: no cover - defensive boundary
        if getattr(args, "verbose", False):
            traceback.print_exc()
        else:
            console.error(f"Unexpected error: {exc}")
            console.hint("Re-run with --verbose for a traceback.")
        return int(ExitCode.ERROR)


def entrypoint() -> None:
    raise SystemExit(main())
