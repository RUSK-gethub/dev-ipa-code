"""Qt-free English and Japanese text for the GUI.

The GUI keeps its translatable application-owned strings in this module instead
of spreading them through widgets.  Importing :mod:`ide.i18n` does not import
PySide6, so catalogues and formatting can be tested without a display or the
optional GUI dependency.

English is the default and the fallback for unknown languages or missing keys.
Technical output from the build pipeline, compiler and linker diagnostics,
extension-provided text, terminal output, and the ``dsap`` CLI remains in its
original language.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class LanguageOption:
    """One selectable interface language."""

    code: str
    native_name: str
    english_name: str


LANGUAGES: tuple[LanguageOption, ...] = (
    LanguageOption(code="en", native_name="English", english_name="English"),
    LanguageOption(code="ja", native_name="日本語", english_name="Japanese"),
)
LANGUAGE_CODES: tuple[str, ...] = tuple(language.code for language in LANGUAGES)
DEFAULT_LANGUAGE = "en"


def _windows_language_from_id(language_id: int) -> str:
    """Map a Win32 LANGID to a supported GUI language."""

    return "ja" if language_id & 0x3FF == 0x11 else DEFAULT_LANGUAGE


def detect_system_language() -> str:
    """Return the supported GUI language matching the operating system UI.

    Windows uses the user's UI language rather than the system locale.  Other
    platforms use the standard POSIX locale environment variables.  Unknown or
    non-Japanese languages fall back to English.
    """

    if sys.platform == "win32":
        try:
            import ctypes

            language_id = ctypes.windll.kernel32.GetUserDefaultUILanguage()
        except (AttributeError, OSError):
            return DEFAULT_LANGUAGE
        return _windows_language_from_id(int(language_id))

    for variable in ("LC_ALL", "LC_MESSAGES", "LANG"):
        value = os.environ.get(variable, "")
        if value:
            locale_name = value.split(".", 1)[0].replace("-", "_").lower()
            return "ja" if locale_name.startswith("ja") else DEFAULT_LANGUAGE
    return DEFAULT_LANGUAGE


_EN: dict[str, str] = {
    # -- menus ---------------------------------------------------------
    "menu.file": "&File",
    "menu.edit": "&Edit",
    "menu.view": "&View",
    "menu.theme": "&Theme",
    "menu.terminal": "&Terminal",
    "menu.build": "&Build",
    "menu.help": "&Help",
    "action.open_file": "&Open File...",
    "action.open_folder": "Open Folder...(&F)",
    "action.save": "&Save",
    "action.save_all": "Save &All",
    "action.close_tab": "&Close Tab",
    "action.exit": "E&xit",
    "action.undo": "&Undo",
    "action.redo": "&Redo",
    "action.cut": "Cu&t",
    "action.copy": "&Copy",
    "action.paste": "&Paste",
    "action.find": "&Find",
    "action.replace": "&Replace",
    "action.goto_line": "&Go to Line...",
    "action.complete": "&Complete",
    "action.toggle_sidebar": "Toggle &Sidebar",
    "action.toggle_inspector": "Toggle &Inspector",
    "action.toggle_terminal": "Toggle &Terminal",
    "action.toggle_bottom_panel": "Toggle &Bottom Panel",
    "action.theme_dark": "&Dark",
    "action.theme_light": "&Light",
    "action.next_tab": "&Next Tab",
    "action.previous_tab": "&Previous Tab",
    "action.new_terminal": "&New Terminal",
    "action.run_dsap_command": "Run &dsap Command...",
    "action.run_version": "Run dsap --&version",
    "action.run_doctor": "Run dsap &doctor",
    "action.clear_terminal": "&Clear Active Terminal",
    "action.stop_terminal": "&Stop Active Terminal",
    "action.close_all_terminals": "Close &All Terminals",
    "action.analyze": "&Analyze Project",
    "action.build": "&Build Project",
    "action.show_build_log": "Show Build &Log",
    "action.about": "&About",
    # -- activities ----------------------------------------------------
    "activity.explorer.label": "Explorer",
    "activity.explorer.tooltip": "Explorer",
    "activity.explorer.description": (
        "Browse project files and double-click a text file to edit it. "
        "Refresh after changing files outside the GUI."
    ),
    "activity.search.label": "Search",
    "activity.search.tooltip": "Search",
    "activity.search.description": (
        "Search literal text across project files and replace all matches. "
        "Regular expressions are not supported."
    ),
    "activity.source_control.label": "Source Control",
    "activity.source_control.tooltip": "Source Control",
    "activity.source_control.description": (
        "Git status and diff views are planned for a later phase. "
        "Use Git and the CLI directly for now."
    ),
    "activity.extensions.label": "Extensions",
    "activity.extensions.tooltip": "Extensions",
    "activity.extensions.description": (
        "Install, enable, disable, and remove local extensions. Extensions "
        "run in-process with API-level permission checks, not an OS sandbox."
    ),
    "activity.build.label": "Build",
    "activity.build.tooltip": "Build",
    "activity.build.description": (
        "Run project analysis or the shared build pipeline, review diagnostics, "
        "and stream build progress to the Build Log. Builds use the iPhoneOS SDK "
        "when available, or fall back to LLVM clang + ld64.lld with generated TBD "
        "stubs on Windows. Signing is never performed."
    ),
    "activity.settings.label": "Settings",
    "activity.settings.tooltip": "Settings",
    "activity.settings.description": (
        "Choose the interface language and theme, and configure autosave. "
        "Changes are saved automatically."
    ),
    # -- status bar ----------------------------------------------------
    "status.ready": "Ready",
    "status.ready_no_project": "Ready (no project)",
    "status.no_file": "No file",
    "status.no_file_tooltip": "No file is open in the editor",
    "status.cursor": "Ln {line}, Col {column}",
    "status.no_project": "No project",
    "status.project": "Project: {name}",
    "status.project_invalid": "Project: invalid configuration",
    "status.no_project_tooltip": "No dsap.toml found from the current directory",
    "status.project_error": "Project configuration error",
    "status.extensions": "Extensions: {message}",
    "status.open_project_before_analyzing": "Open a project before analyzing",
    "status.open_project_before_building": "Open a project before building",
    "status.build_started": "=== Build {mode} started ===\n",
    "status.unsigned_ipa_packaged": "Unsigned IPA packaged: {path}",
    "status.build_blocked": "Build blocked: {count} error(s)",
    "status.build_finished": "Build finished: {outcome}",
    "status.could_not_open": "Could not open {name}",
    "status.opened": "Opened {name}",
    "status.opened_folder": "Opened folder {name}",
    "status.opened_folder_no_project": "Opened folder {name} (no dsap.toml found)",
    "status.build_mode_sdk": "SDK build \u00b7 unsigned",
    "status.build_mode_stub": "No SDK \u00b7 stub toolchain \u00b7 unsigned",
    "status.build_mode_sdk_tooltip": "Building with the iPhoneOS SDK; unsigned output",
    "status.build_mode_stub_tooltip": "No iPhoneOS SDK found; build uses LLVM clang + ld64.lld with generated TBD stubs; unsigned output",
    "status.build_state": "Build: {state}",
    "status.build_state_idle": "Idle",
    "status.build_state_running": "Running",
    "status.build_state_running_stage": "Running ({stage})",
    "status.build_state_succeeded": "Succeeded",
    "status.build_state_failed": "Failed",
    "status.build_state_tooltip": "Current build state of the shared build pipeline",
    "status.diagnostics_counts": "Errors {errors} \u00b7 Warnings {warnings}",
    "status.diagnostics_tooltip": "Diagnostics from the last analysis or build",
    "status.encoding_newline": "{encoding} \u00b7 {newline}",
    "status.encoding_tooltip": "Encoding and newline style of the active file",
    "status.encoding_utf8": "UTF-8",
    "status.encoding_utf8_bom": "UTF-8 BOM",
    "status.newline_lf": "LF",
    "status.newline_crlf": "CRLF",
    "status.encoding_none": "-",
    "status.encoding_none_tooltip": "No file is open in the editor",
    "status.language_badge": "{language}",
    "status.language_tooltip": "Interface language: {language}",
    "status.no_file_open": "No file is open",
    "status.saved_count": "Saved {count} file(s)",
    "status.no_unsaved_changes": "No unsaved changes",
    "status.settings_not_saved": "Settings not saved: {message}",
    "status.settings_saved": "Settings saved",
    "status.autosaved_count": "Autosaved {count} file(s)",
    "status.saved_file": "Saved {name}",
    "status.could_not_save": "Could not save {name}",
    "status.reload_conflict": "Not reloaded {name}: the tab has unsaved changes",
    "status.replaced_summary": ("Replaced text in {count} file(s); reloaded {tabs} open tab(s)"),
    "status.build_running": "A build is running",
    "status.no_terminal_open": "No terminal is open",
    "status.all_terminals_closed": "All terminals closed",
    "status.language_changed": "Language changed to {language}",
    "mode.analysis": "analysis",
    "mode.build": "build",
    # -- dialogs -------------------------------------------------------
    "dialog.open_file.title": "Open File",
    "dialog.open_folder.title": "Open Folder",
    "dialog.save_build_log.title": "Save Build Log",
    "dialog.save_build_log.filter": "Log files (*.log *.txt);;All files (*)",
    "dialog.open_file.filter": (
        "Text files (*.swift *.c *.h *.cpp *.hpp *.m *.mm *.rs *.py *.toml *.json "
        "*.md *.yaml *.yml *.sh *.ps1);;All files (*)"
    ),
    "dialog.about.title": "About {project}",
    "dialog.open_file.error_title": "Could not open file",
    "dialog.save_file.error_title": "Could not save file",
    "dialog.goto_line.title": "Go to Line",
    "dialog.goto_line.label": "Line number:",
    "dialog.run_dsap.title": "Run dsap Command",
    "dialog.run_dsap.label": "Arguments (for example: build --analyze):",
    "dialog.build_in_progress.title": "Build in progress",
    "dialog.build_in_progress.text": (
        "A build or analysis is still running. Wait for it to finish before closing the window."
    ),
    "dialog.unsaved_changes.title": "Unsaved changes",
    "dialog.unsaved_changes.text": "Save changes to {name} before closing?",
    # -- welcome and about --------------------------------------------
    "welcome.header": (
        "Welcome to {project} {version}\n"
        "\n"
        "Quick start:\n"
        "  1. Open a file from the Explorer or press Ctrl+O.\n"
        "  2. Search the project from the Search activity.\n"
        "  3. Run Analyze or Build from the Build activity.\n"
        "  4. Choose English or Japanese in Settings.\n"
        "\n"
        "Windows installer and portable distribution support is included, along\n"
        "with release checksums and the shared analysis/build workflow.\n"
        "\n"
        "Implemented:\n"
        "  - code editing with syntax highlighting and line numbers\n"
        "  - project file tree\n"
        "  - project-wide search and replace\n"
        "  - multiple editor tabs with dirty tracking\n"
        "  - word-based completion (Ctrl+Space)\n"
        "  - project diagnostics and shared build execution in the Build page\n"
        "  - streaming Build Log output for analysis and builds\n"
        "  - repository link checks and SHA-256 checksum generation for releases\n"
        "  - save/autosave settings, keyboard shortcuts, and theme switching\n"
        "  - English and Japanese interface text with persisted language choice\n"
        "  - integrated terminal tabs for PowerShell and Command Prompt\n"
        "  - extension install, enable, disable, and removal from the sidebar\n"
        "  - API-level permission checks for extension file, process, network,\n"
        "    build, and status-message access\n"
        "\n"
        "Not implemented:\n"
        "  - operating-system sandboxing for extensions\n"
        "  - code signing, provisioning, notarization, App Store validation,\n"
        "    and device installation\n"
        "  - file/line compiler diagnostics that jump to source positions\n"
        "  - full-screen console programs in the line-oriented terminal\n"
        "\n"
        "Builds use the iPhoneOS SDK when available, or LLVM clang + ld64.lld\n"
        "with generated TBD stubs on Windows. A successful build produces an\n"
        "unsigned IPA, not an installable app; signing and device transfer are\n"
        "separate steps.\n"
    ),
    "welcome.project": (
        "\nProject: {name}\nBundle: {bundle}\nTarget: iOS {target}\nRoot: {root}\n"
    ),
    "welcome.project_error": "\nProject configuration error:\n{error}\n",
    "welcome.no_project": (
        "\nNo dsap.toml was found from the current directory.\n"
        "Run 'dsap init NAME' or start the GUI inside a project.\n"
    ),
    "about.text": (
        "{project} {version}\n\n"
        "Dev ipa code provides a per-user Windows installer, a portable ZIP, a\n"
        "windowed GUI launcher, and release checksums for the frozen distribution.\n"
        "The English/Japanese interface and the GitHub and checksum tooling are\n"
        "included. The GUI runs analysis or the full shared build pipeline from\n"
        "the Build page or the Build menu, and streams stage, diagnostic, and\n"
        "result messages in the Build Log tab. The GUI calls the same Qt-free core\n"
        "API as 'dsap build'; it does not duplicate build logic. Builds use the\n"
        "iPhoneOS SDK when available, or LLVM clang + ld64.lld with generated TBD\n"
        "stubs on Windows, and produce an unsigned IPA without code signing. The\n"
        "extension manager with API-level permission checks, code editing with\n"
        "syntax highlighting and\n"
        "line numbers, project search and replace, editor tabs, word completion,\n"
        "project diagnostics, autosave, keyboard shortcuts, theme switching, and\n"
        "the integrated terminal are also included.\n\n"
        "Not implemented: operating-system extension sandboxing,\n"
        "file/line compiler diagnostics that jump to source positions, code signing,\n"
        "provisioning, notarization, App Store validation, device installation, and\n"
        "full-screen console programs in the line-oriented terminal. Build\n"
        "pipeline, compiler, linker, extension-provided, and terminal output is\n"
        "not translated.\n\n"
        "License: {license_name} ({license_id})\n"
        "Repository: {repository}"
    ),
    # -- explorer ------------------------------------------------------
    "explorer.description": (
        "Browse project files. Double-click a file to edit it. Refresh after external changes."
    ),
    "explorer.refresh": "Refresh",
    "explorer.project_error": "Project configuration error:\n{error}",
    "explorer.no_project": (
        "No dsap.toml found.\nRun 'dsap init NAME' or start the GUI from a project directory."
    ),
    "explorer.project_summary": (
        "Project: {name}\nBundle: {bundle}\nTarget: iOS {target}\nRoot: {root}"
    ),
    "explorer.read_error": "Could not read project files:\n{message}",
    "explorer.refresh_tooltip": "Rescan project files and folders",
    "explorer.unsaved_tooltip": "{path} (unsaved changes)",
    # -- search --------------------------------------------------------
    "search.query_placeholder": "Search in project files",
    "search.replace_placeholder": "Replace with",
    "search.match_case": "Match case",
    "search.whole_word": "Whole word",
    "search.search": "Search",
    "search.replace_all": "Replace All",
    "search.open_project": "Open a project to search.",
    "search.enter_query_and_press": "Enter a query and press Search.",
    "search.enter_query": "Enter a search query.",
    "search.no_matches": "No matches.",
    "search.truncated": (
        "Showing the first {count} match(es) in {files} file(s); narrow the query to see more."
    ),
    "search.summary": "{count} match(es) in {files} file(s).",
    "search.result_location": "Ln {line}, Col {column}: {preview}",
    "search.confirm_title": "Replace in project",
    "search.confirm_text": (
        'Replace all occurrences of "{query}" in project files?\n\n'
        "This cannot be undone from the GUI."
    ),
    "search.replaced_with_errors": (
        "Replaced {count} occurrence(s) in {files} file(s); {errors} file(s) failed."
    ),
    "search.replaced": "Replaced {count} occurrence(s) in {files} file(s).",
    # -- build page ----------------------------------------------------
    "problems.description": (
        "Analyze the project or run the shared build pipeline. Analyze "
        "validates configuration, sources, languages, and dependencies "
        "without compiling. Build compiles, links, assembles, and packages "
        "an unsigned IPA using the iPhoneOS SDK when available, or LLVM "
        "clang + ld64.lld with generated TBD stubs on Windows. Signing is "
        "never performed."
    ),
    "problems.open_project_status": "Open a project to analyze or build.",
    "problems.open_project_analysis": "Open a project to run project analysis.",
    "problems.ready": "Ready to analyze or build.",
    "problems.refresh": "Refresh Diagnostics",
    "problems.analyze": "Analyze",
    "problems.build": "Build",
    "problems.show_log": "Build Log",
    "problems.header_severity": "Severity",
    "problems.header_code": "Code",
    "problems.header_message": "Message",
    "problems.severity.error": "Error",
    "problems.severity.warning": "Warning",
    "problems.severity.info": "Info",
    "problems.running": "Running {mode}...",
    "problems.started": "Started {mode}",
    "problems.stage": "Stage {name}: {status}",
    "problems.stage_detail": "Stage: {stage}",
    "problems.hint": "Hint: {hint}",
    "problems.build_failed": "Build failed: {message}",
    "problems.build_failed_status": "Build failed",
    "problems.no_project_loaded": "No project is loaded",
    "problems.already_running": "A build is already running",
    "problems.analysis_complete": (
        "Analysis complete: {sources} source file(s), {blockers} toolchain blocker(s)."
    ),
    "problems.build_blocked": ("Build blocked: {errors} error(s), {warnings} warning(s)."),
    "problems.not_implemented": "Build stopped at an unimplemented stage.",
    "problems.compile_complete": (
        "Compilation complete: {objects} object file(s). Linking was not attempted."
    ),
    "problems.link_complete": "Executable linked. App-bundle assembly did not complete.",
    "problems.app_bundle_complete": "App bundle assembled. No IPA was produced.",
    "problems.ipa_complete": ("Unsigned IPA packaged: {path}. Code signing was not performed."),
    "problems.build_complete": "Build completed.",
    "problems.outcome": "Build finished with outcome {outcome}.",
    "problems.message_errors": "Build finished with {count} error(s)",
    "problems.message_ipa": "Unsigned IPA packaged; signing was not performed",
    "problems.message_analysis_complete": "Build analysis complete",
    "problems.message_compiled": ("Compiled {objects} object file(s); linking was not attempted"),
    "problems.message_outcome": "Build finished: {outcome}",
    "problems.diagnostics_summary": (
        "{errors} error(s), {warnings} warning(s) from the last {mode}; {objects} object(s)."
    ),
    "problems.diagnostics_project_summary": (
        "{errors} error(s), {warnings} warning(s); {sources} source file(s), {headers} header(s)."
    ),
    "problems.no_problems": "No problems found. {summary}",
    "problems.analysis_failed": "Project analysis failed: {message}",
    "problems.error_log": "ERROR: {message}\n",
    "problems.hint_log": "Hint: {hint}\n",
    "problems.no_project_before_build": "Open a project before starting a build.",
    "problems.refresh_tooltip": "Rescan project diagnostics without building",
    "problems.analyze_tooltip": "Analyze the project without compiling (Ctrl+Shift+A)",
    "problems.build_tooltip": (
        "Build an unsigned IPA through the shared pipeline (Ctrl+B)"
    ),
    "problems.show_log_tooltip": "Show the Build Log in the bottom panel",
    "problems.progress_preparing": "Preparing...",
    "problems.progress_stage": "{mode}: {stage}",
    "problems.summary_ok": "COMPLETE",
    "problems.summary_failed": "BUILD FAILED",
    "problems.summary_failed_stage": "Failed stage: {stage}",
    "problems.summary_cause": "Cause: {cause}",
    "problems.summary_next_checks": "Next checks:",
    "problems.summary_next_check_item": "  - {item}",
    "problems.summary_unknown_stage": "unknown",
    "problems.summary_no_cause": "No error message was reported.",
    "problems.summary_check_environment": (
        "Run 'dsap doctor' to verify clang, ld64.lld, and the LLVM installation "
        "(winget install LLVM.LLVM)."
    ),
    "problems.summary_check_sdk": (
        "Install the iPhoneOS SDK or provide LLVM clang + ld64.lld for stub mode, "
        "and check the SDKROOT and DEVELOPER_DIR environment variables."
    ),
    "problems.summary_check_analyze": (
        "Fix the analysis diagnostics listed above and refresh the project."
    ),
    "problems.summary_check_compile": (
        "Read the compiler stderr above and check the source code, SDK/stub "
        "headers, and compiler diagnostics."
    ),
    "problems.summary_check_link": (
        "Read the linker stderr above, check declared frameworks/libraries and "
        "TBD stubs, and run 'dsap doctor'."
    ),
    "problems.summary_check_bundle": (
        "Review the bundle diagnostics and project resources, then build again."
    ),
    "problems.summary_check_package": (
        "Check write permissions for the dist/ output folder and the IPA "
        "packaging diagnostics, then build again."
    ),
    "problems.summary_check_validate": (
        "Inspect the IPA structure with 'dsap inspect dist/<name>.ipa' and review "
        "the validation messages."
    ),
    "problems.summary_check_generic": (
        "Review the Build Log above, run 'dsap doctor', and retry the build."
    ),
    "problems.summary_log_path": "Build log: {path}",
    # -- build log -----------------------------------------------------
    "build.stage.environment": "Environment detection",
    "build.stage.sdk": "SDK check",
    "build.stage.analyze": "analyze",
    "build.stage.detect": "detect",
    "build.stage.resolve": "resolve",
    "build.stage.dispatch": "dispatch",
    "build.stage.compile": "compile",
    "build.stage.link": "link",
    "build.stage.bundle": "bundle",
    "build.stage.package": "package",
    "build.stage.validate": "inspect",
    "build.log.started": "started: {time}",
    "build.log.finished": "finished: {time}",
    "build.log.duration": "duration: {seconds:.3f}s",
    "build.log.exit_code": "exit code: {code}",
    "build.log.stdout": "stdout:",
    "build.log.stderr": "stderr:",
    "build.log.error": "error: {message}",
    "build.log.commands": "commands:",
    "build.log.none": "none",
    # -- extensions ----------------------------------------------------
    "extensions.description": (
        "Extensions are disabled by default. Enabling one loads Python code "
        "in-process with API-level permission checks; it is not an OS sandbox."
    ),
    "extensions.select": "Select an extension to see its details.",
    "extensions.none_installed": "No extensions are installed.",
    "extensions.refresh": "Refresh",
    "extensions.install": "Install...",
    "extensions.install_zip": "Install ZIP...",
    "extensions.enable": "Enable",
    "extensions.disable": "Disable",
    "extensions.remove": "Remove",
    "extensions.directory_error": "The extensions directory could not be read.",
    "extensions.installed_count": "{count} extension(s) installed.",
    "extensions.install_hint": "Install a local directory containing extension.json.",
    "extensions.details_name": "Name: {value}",
    "extensions.details_id": "ID: {value}",
    "extensions.details_version": "Version: {value}",
    "extensions.details_author": "Author: {value}",
    "extensions.details_license": "License: {value}",
    "extensions.details_api": "API version: {value}",
    "extensions.details_permissions": "Permissions: {value}",
    "extensions.details_status": "Status: {value}",
    "extensions.details_loaded": " (loaded)",
    "extensions.details_directory": "Directory: {value}",
    "extensions.details_description": "Description: {value}",
    "extensions.details_error": "Error: {value}",
    "extensions.install_title": "Install Extension Directory",
    "extensions.install_zip_title": "Install Extension ZIP",
    "extensions.install_filter": "Extension archives (*.zip);;All files (*)",
    "extensions.install_failed": "Install failed",
    "extensions.enable_failed": "Enable failed",
    "extensions.disable_failed": "Disable failed",
    "extensions.disable_warning": "Disable warning",
    "extensions.remove_failed": "Remove failed",
    "extensions.installed_message": "Installed {id} (disabled)",
    "extensions.enabled_message": "Enabled {id}",
    "extensions.disabled_message": "Disabled {id}",
    "extensions.removed_message": "Removed {id}",
    "extensions.remove_title": "Remove Extension",
    "extensions.remove_text": ("Delete the installed extension {id}?\n\n{directory}"),
    "extensions.status.enabled": "enabled",
    "extensions.status.disabled": "disabled",
    "extensions.status.error": "error",
    "extensions.permission.none": "none",
    "extensions.permission.files": "project file access",
    "extensions.permission.process": "external process execution",
    "extensions.permission.network": "network access",
    "extensions.permission.ui": "GUI status messages",
    "extensions.permission.build": "build analysis and execution",
    # -- settings ------------------------------------------------------
    "settings.description": (
        "Changes are saved automatically. The interface language applies "
        "immediately. Autosave writes modified editor tabs after the selected "
        "interval; manual save with Ctrl+S is always available."
    ),
    "settings.theme_label": "Theme:",
    "settings.theme_dark": "Dark",
    "settings.theme_light": "Light",
    "settings.language_label": "Language:",
    "settings.autosave": "Autosave modified files",
    "settings.interval_label": "Autosave interval:",
    "settings.interval_suffix": " s",
    "settings.detail": (
        "Dev ipa code {version}\n"
        "Built-in editor: UTF-8 text up to 2 MB.\n"
        "Interface language and theme are saved for the next launch.\n"
        "Run analysis and builds from the Build page; progress is streamed to "
        "the Build Log tab."
    ),
    # -- find/replace dialog ------------------------------------------
    "find.title": "Find and Replace",
    "find.find_placeholder": "Find",
    "find.replace_placeholder": "Replace with",
    "find.find_label": "Find:",
    "find.replace_label": "Replace:",
    "find.match_case": "Match case",
    "find.whole_word": "Whole word",
    "find.find_next": "Find Next",
    "find.find_previous": "Find Previous",
    "find.replace": "Replace",
    "find.replace_all": "Replace All",
    "find.close": "Close",
    "find.open_file": "Open a file first.",
    "find.no_matches": "No matches.",
    "find.replaced": "Replaced.",
    "find.replaced_count": "Replaced {count} occurrence(s).",
    # -- editor --------------------------------------------------------
    "editor.welcome_tab": "Welcome",
    "editor.close_tab_tooltip": "Close Tab",
    # -- jump bar ------------------------------------------------------
    "jump_bar.no_project": "No Project",
    "jump_bar.invalid_project": "Invalid Project",
    "jump_bar.no_project_tooltip": "Open a project to use the jump bar",
    "jump_bar.no_file": "No File",
    "jump_bar.no_file_tooltip": "No file is open in the editor",
    "jump_bar.no_open_files": "No open files",
    # -- inspector -----------------------------------------------------
    "inspector.title": "Inspector",
    "inspector.file_section": "FILE",
    "inspector.project_section": "PROJECT",
    "inspector.path": "Path",
    "inspector.language": "Language",
    "inspector.lines": "Lines",
    "inspector.encoding": "Encoding",
    "inspector.state": "State",
    "inspector.project_name": "Name",
    "inspector.project_root": "Root",
    "inspector.no_selection": "No file selected.",
    "inspector.no_selection_detail": (
        "Select an editor tab or open a file to inspect its language, encoding, "
        "and modification state."
    ),
    "inspector.utf8": "UTF-8",
    "inspector.utf8_bom": "UTF-8 with BOM",
    "inspector.modified": "Modified",
    "inspector.saved": "Saved",
    "inspector.invalid_project": "Invalid configuration",
    "inspector.no_project": "No project",
    "inspector.close_tooltip": "Hide Inspector",
    # -- terminal ------------------------------------------------------
    "terminal.title": "TERMINAL",
    "terminal.new": "New Terminal",
    "terminal.dsap_tooltip": "Insert a dsap command into the active terminal",
    "terminal.empty": ("No terminals are open. Choose a shell and press New Terminal."),
    "terminal.no_shell": (
        "No supported shell was found. Install PowerShell or cmd.exe and restart the GUI."
    ),
    "terminal.input_placeholder": "Type a command and press Enter",
    "terminal.run": "Run",
    "terminal.clear": "Clear",
    "terminal.stop": "Stop",
    "terminal.restart": "Restart",
    "terminal.status.idle": "Stopped",
    "terminal.status.starting": "Starting...",
    "terminal.status.running": "Running",
    "terminal.status.stopped": "Stopped",
    "terminal.status.error": "Failed to start",
    "terminal.starting": "[terminal] Starting {shell}...\n",
    "terminal.starting_message": "Starting {shell} terminal",
    "terminal.not_running": "Terminal is not running",
    "terminal.stopped_message": "Terminal stopped",
    "terminal.restarting": "\n[terminal] Restarting shell...\n",
    "terminal.shell_not_running": ("[terminal] The shell is not running. Press Restart.\n"),
    "terminal.command_not_sent": "[terminal] The command could not be sent.\n",
    "terminal.cleared": "Terminal cleared",
    "terminal.banner": (
        "[terminal] {shell}\n"
        "Working directory: {cwd}\n"
        "Line-oriented terminal: commands are sent to the shell's input and "
        "merged output is shown here.\n"
        "Full-screen interactive programs that need a real console handle are "
        "not supported.\n\n"
    ),
    "terminal.process_exited": "\n[terminal] Process exited with code {code}.\n",
    "terminal.ready": "{shell} terminal ready",
    "terminal.exited": "{shell} terminal exited",
    "terminal.started_message": "Started {shell} terminal",
    "terminal.no_shell_message": "No supported shell was found",
    "terminal.closed": "Terminal closed",
    "terminal.prefilled": "Inserted dsap command prefix",
    # -- bottom panel --------------------------------------------------
    "bottom_panel.terminal_tab": "Terminal",
    "bottom_panel.problems_tab": "Problems",
    "bottom_panel.output_tab": "Output (Build Log)",
    "bottom_panel.build_log_tab": "Build Log",
    "bottom_panel.problems_tab_tooltip": "Problems detected in the project",
    "bottom_panel.output_tab_tooltip": "Build Log from analysis and builds",
    "bottom_panel.terminal_tab_tooltip": "Integrated terminal",
    "bottom_panel.problems_summary": "{errors} error(s), {warnings} warning(s)",
    "bottom_panel.problems_badge_tooltip": "Errors: {errors}, warnings: {warnings}",
    "bottom_panel.no_problems": "No problems detected in this project.",
    "bottom_panel.problems_header_severity": "Severity",
    "bottom_panel.problems_header_code": "Code",
    "bottom_panel.problems_header_message": "Message",
    "bottom_panel.copy_build_log": "Copy",
    "bottom_panel.clear_build_log": "Clear",
    "bottom_panel.save_build_log": "Save...",
    "bottom_panel.copy_build_log_tooltip": "Copy the Build Log to the clipboard",
    "bottom_panel.clear_build_log_tooltip": "Clear the Build Log",
    "bottom_panel.save_build_log_tooltip": "Save the Build Log to a file",
    "bottom_panel.saved_build_log": "Saved Build Log to {path}",
    "bottom_panel.save_build_log_failed": "Could not save the Build Log: {message}",
    "bottom_panel.hide": "Hide Panel",
    "bottom_panel.output_placeholder": (
        "The Output tab does not host a separate artifact viewer in v{version}.\n"
        "\n"
        "Build progress and results are written to the Build Log tab. Use the "
        "integrated\n"
        "terminal or the CLI for inspection and hashing:\n"
        "  dsap inspect FILE.ipa\n"
        "  dsap hash FILE.ipa\n"
    ),
    "bottom_panel.build_log_placeholder": (
        "No build has been run from the GUI.\n"
        "\n"
        "Use Build > Analyze Project or Build > Build Project, or the buttons in "
        "the Build\n"
        "page. Progress events and results appear here. Code signing is never "
        "performed.\n"
    ),
}

_JA: dict[str, str] = {
    # -- menus ---------------------------------------------------------
    "menu.file": "ファイル(&F)",
    "menu.edit": "編集(&E)",
    "menu.view": "表示(&V)",
    "menu.theme": "テーマ(&T)",
    "menu.terminal": "ターミナル(&T)",
    "menu.build": "ビルド(&B)",
    "menu.help": "ヘルプ(&H)",
    "action.open_file": "ファイルを開く(&O)...",
    "action.open_folder": "\u30d5\u30a9\u30eb\u30c0\u30fc\u3092\u958b\u304f(&F)...",
    "action.save": "保存(&S)",
    "action.save_all": "すべて保存(&A)",
    "action.close_tab": "タブを閉じる(&C)",
    "action.exit": "終了(&X)",
    "action.undo": "元に戻す(&U)",
    "action.redo": "やり直す(&R)",
    "action.cut": "切り取り(&T)",
    "action.copy": "コピー(&C)",
    "action.paste": "貼り付け(&P)",
    "action.find": "検索(&F)",
    "action.replace": "置換(&R)",
    "action.goto_line": "行へ移動(&G)...",
    "action.complete": "補完(&C)",
    "action.toggle_sidebar": "サイドバー表示(&S)",
    "action.toggle_inspector": "インスペクタ表示(&I)",
    "action.toggle_terminal": "ターミナル表示(&T)",
    "action.toggle_bottom_panel": "下部パネル表示(&B)",
    "action.theme_dark": "ダーク(&D)",
    "action.theme_light": "ライト(&L)",
    "action.next_tab": "次のタブ(&N)",
    "action.previous_tab": "前のタブ(&P)",
    "action.new_terminal": "新しいターミナル(&N)",
    "action.run_dsap_command": "dsap コマンドを実行(&D)...",
    "action.run_version": "dsap --version を実行",
    "action.run_doctor": "dsap doctor を実行",
    "action.clear_terminal": "選択中のターミナルをクリア(&C)",
    "action.stop_terminal": "選択中のターミナルを停止(&S)",
    "action.close_all_terminals": "すべてのターミナルを閉じる(&A)",
    "action.analyze": "プロジェクトを解析(&A)",
    "action.build": "プロジェクトをビルド(&B)",
    "action.show_build_log": "ビルドログを表示(&L)",
    "action.about": "バージョン情報(&A)",
    # -- activities ----------------------------------------------------
    "activity.explorer.label": "エクスプローラー",
    "activity.explorer.tooltip": "エクスプローラー",
    "activity.explorer.description": (
        "プロジェクトのファイルを表示します。テキストファイルをダブルクリックすると"
        "編集できます。GUI の外でファイルを変更した後は更新してください。"
    ),
    "activity.search.label": "検索",
    "activity.search.tooltip": "検索",
    "activity.search.description": (
        "プロジェクト内のリテラルテキストを検索し、すべての一致を置換します。"
        "正規表現には対応していません。"
    ),
    "activity.source_control.label": "ソース管理",
    "activity.source_control.tooltip": "ソース管理",
    "activity.source_control.description": (
        "Git の状態と差分表示は今後のフェーズで追加予定です。"
        "現在は Git と CLI を直接使用してください。"
    ),
    "activity.extensions.label": "拡張機能",
    "activity.extensions.tooltip": "拡張機能",
    "activity.extensions.description": (
        "ローカル拡張機能のインストール、有効化、無効化、削除を行います。"
        "拡張機能は API レベルの権限チェック付きでプロセス内実行され、"
        "OS サンドボックスではありません。"
    ),
    "activity.build.label": "ビルド",
    "activity.build.tooltip": "ビルド",
    "activity.build.description": (
        "プロジェクト解析または共有ビルドパイプラインを実行し、診断を確認して、"
        "ビルドの進行状況をビルドログに表示します。ビルドは iPhoneOS SDK が"
        "あればそれを使用し、Windows では LLVM clang + ld64.lld と生成 TBD "
        "スタブにフォールバックします。コード署名は行いません。"
    ),
    "activity.settings.label": "設定",
    "activity.settings.tooltip": "設定",
    "activity.settings.description": (
        "表示言語とテーマを選択し、自動保存を設定します。変更は自動的に保存されます。"
    ),
    # -- status bar ----------------------------------------------------
    "status.ready": "準備完了",
    "status.ready_no_project": "準備完了（プロジェクトなし）",
    "status.no_file": "ファイルなし",
    "status.no_file_tooltip": "エディタでファイルが開かれていません",
    "status.cursor": "{line} 行、{column} 列",
    "status.no_project": "プロジェクトなし",
    "status.project": "プロジェクト: {name}",
    "status.project_invalid": "プロジェクト: 設定が無効",
    "status.no_project_tooltip": "現在のディレクトリから dsap.toml が見つかりません",
    "status.project_error": "プロジェクト設定エラー",
    "status.extensions": "拡張機能: {message}",
    "status.open_project_before_analyzing": "解析する前にプロジェクトを開いてください",
    "status.open_project_before_building": "ビルドする前にプロジェクトを開いてください",
    "status.build_started": "=== {mode}開始 ===\n",
    "status.unsigned_ipa_packaged": "署名なし IPA を作成しました: {path}",
    "status.build_blocked": "ビルドを中止しました: エラー {count} 件",
    "status.build_finished": "ビルド終了: {outcome}",
    "status.could_not_open": "{name} を開けませんでした",
    "status.opened": "{name} を開きました",
    "status.opened_folder": "\u30d5\u30a9\u30eb\u30c0\u30fc {name} \u3092\u958b\u304d\u307e\u3057\u305f",
    "status.opened_folder_no_project": "フォルダー {name} を開きました（dsap.toml が見つかりません）",
    "status.build_mode_sdk": "SDKビルド・unsigned",
    "status.build_mode_stub": "SDKなし・スタブ使用・unsigned",
    "status.build_mode_sdk_tooltip": "iPhoneOS SDK でビルドします（unsigned 出力）",
    "status.build_mode_stub_tooltip": "iPhoneOS SDK がないため LLVM clang + ld64.lld と生成 TBD スタブでビルドします（unsigned 出力）",
    "status.build_state": "ビルド: {state}",
    "status.build_state_idle": "待機中",
    "status.build_state_running": "実行中",
    "status.build_state_running_stage": "実行中 ({stage})",
    "status.build_state_succeeded": "成功",
    "status.build_state_failed": "失敗",
    "status.build_state_tooltip": "共有ビルドパイプラインの現在のビルド状態",
    "status.diagnostics_counts": "エラー {errors}・警告 {warnings}",
    "status.diagnostics_tooltip": "直近の解析またはビルドの診断件数",
    "status.encoding_newline": "{encoding}・{newline}",
    "status.encoding_tooltip": "アクティブなファイルの文字コードと改行コード",
    "status.encoding_utf8": "UTF-8",
    "status.encoding_utf8_bom": "UTF-8 BOM",
    "status.newline_lf": "LF",
    "status.newline_crlf": "CRLF",
    "status.encoding_none": "-",
    "status.encoding_none_tooltip": "エディタでファイルが開かれていません",
    "status.language_badge": "{language}",
    "status.language_tooltip": "表示言語: {language}",
    "status.no_file_open": "ファイルが開かれていません",
    "status.saved_count": "{count} 個のファイルを保存しました",
    "status.no_unsaved_changes": "未保存の変更はありません",
    "status.settings_not_saved": "設定を保存できませんでした: {message}",
    "status.settings_saved": "設定を保存しました",
    "status.autosaved_count": "{count} 個のファイルを自動保存しました",
    "status.saved_file": "{name} を保存しました",
    "status.could_not_save": "{name} を保存できませんでした",
    "status.reload_conflict": ("{name} は再読み込みしていません: タブに未保存の変更があります"),
    "status.replaced_summary": (
        "{count} 個のファイルを置換し、開いている {tabs} 個のタブを再読み込みしました"
    ),
    "status.build_running": "ビルドを実行中です",
    "status.no_terminal_open": "ターミナルが開かれていません",
    "status.all_terminals_closed": "すべてのターミナルを閉じました",
    "status.language_changed": "表示言語を{language}に変更しました",
    "mode.analysis": "解析",
    "mode.build": "ビルド",
    # -- dialogs -------------------------------------------------------
    "dialog.open_file.title": "ファイルを開く",
    "dialog.open_folder.title": "\u30d5\u30a9\u30eb\u30c0\u30fc\u3092\u958b\u304f",
    "dialog.save_build_log.title": "\u30d3\u30eb\u30c9\u30ed\u30b0\u3092\u4fdd\u5b58",
    "dialog.save_build_log.filter": "\u30ed\u30b0\u30d5\u30a1\u30a4\u30eb (*.log *.txt);;\u3059\u3079\u3066\u306e\u30d5\u30a1\u30a4\u30eb (*)",
    "dialog.open_file.filter": (
        "テキストファイル (*.swift *.c *.h *.cpp *.hpp *.m *.mm *.rs *.py *.toml "
        "*.json *.md *.yaml *.yml *.sh *.ps1);;すべてのファイル (*)"
    ),
    "dialog.about.title": "{project} について",
    "dialog.open_file.error_title": "ファイルを開けません",
    "dialog.save_file.error_title": "ファイルを保存できません",
    "dialog.goto_line.title": "行へ移動",
    "dialog.goto_line.label": "行番号:",
    "dialog.run_dsap.title": "dsap コマンドを実行",
    "dialog.run_dsap.label": "引数（例: build --analyze）:",
    "dialog.build_in_progress.title": "ビルド実行中",
    "dialog.build_in_progress.text": (
        "ビルドまたは解析が実行中です。ウィンドウを閉じる前に完了を待ってください。"
    ),
    "dialog.unsaved_changes.title": "未保存の変更",
    "dialog.unsaved_changes.text": ("{name} の変更を保存してから閉じますか？"),
    # -- welcome and about --------------------------------------------
    "welcome.header": (
        "{project} {version} へようこそ\n"
        "\n"
        "クイックスタート:\n"
        "  1. エクスプローラーまたは Ctrl+O でファイルを開きます。\n"
        "  2. 「検索」アクティビティでプロジェクト内を検索します。\n"
        "  3. 「ビルド」アクティビティで解析またはビルドを実行します。\n"
        "  4. 「設定」で日本語または英語を選択できます。\n"
        "\n"
        "Windows インストーラーとポータブル配布に対応しています。リリース\n"
        "チェックサムと共有の解析/ビルドワークフローも利用できます。\n"
        "\n"
        "実装済み:\n"
        "  - 構文ハイライトと行番号付きのコード編集\n"
        "  - プロジェクトファイルツリー\n"
        "  - プロジェクト全体の検索と置換\n"
        "  - 変更状態を追跡する複数エディタタブ\n"
        "  - 単語ベースの補完（Ctrl+Space）\n"
        "  - ビルドページでのプロジェクト診断と共有ビルド実行\n"
        "  - 解析とビルドの進行状況を表示するビルドログ\n"
        "  - リポジトリリンク検査とリリース用 SHA-256 チェックサム生成\n"
        "  - 保存/自動保存設定、キーボードショートカット、テーマ切り替え\n"
        "  - 選択を保存する日本語/英語インターフェース\n"
        "  - PowerShell とコマンドプロンプトの統合ターミナルタブ\n"
        "  - サイドバーからの拡張機能のインストール、有効化、無効化、削除\n"
        "  - 拡張機能のファイル、プロセス、ネットワーク、ビルド、\n"
        "    ステータスメッセージアクセスに対する API レベルの権限チェック\n"
        "\n"
        "未実装:\n"
        "  - 拡張機能の OS サンドボックス\n"
        "  - コード署名、プロビジョニング、公証、App Store 検証、\n"
        "    実機へのインストール\n"
        "  - ソース位置へ移動できるファイル/行単位のコンパイラ診断\n"
        "  - 行指向ターミナルでの全画面コンソールプログラム\n"
        "\n"
        "ビルドには宣言されたコンパイラ、Apple 互換リンカドライバ、\n"
        "iPhoneOS SDK が必要です。成功しても未署名 IPA ができるだけで、\n"
        "インストール可能なアプリにはなりません。\n"
    ),
    "welcome.project": (
        "\nプロジェクト: {name}\nバンドル: {bundle}\nターゲット: iOS {target}\nルート: {root}\n"
    ),
    "welcome.project_error": "\nプロジェクト設定エラー:\n{error}\n",
    "welcome.no_project": (
        "\n現在のディレクトリから dsap.toml が見つかりませんでした。\n"
        "'dsap init NAME' を実行するか、プロジェクト内で GUI を起動してください。\n"
    ),
    "about.text": (
        "{project} {version}\n\n"
        "Dev ipa code は、ユーザー単位の Windows インストーラー、ポータブル ZIP、\n"
        "コンソールを表示しない GUI ランチャー、配布物のリリースチェックサムを\n"
        "提供します。日本語/英語インターフェースと GitHub 連携、チェックサム\n"
        "機能も利用できます。GUI はビルドページまたはビルドメニューから解析\n"
        "または共有ビルドパイプライン全体を実行し、ステージ、診断、結果を\n"
        "ビルドログタブに表示します。GUI は 'dsap build' と同じ Qt 非依存の\n"
        "コア API を呼び出し、ビルドロジックを重複実装していません。ビルドには\n"
        "設定済みのコンパイラ、Apple 互換リンカ、iPhoneOS SDK が必要で、\n"
        "コード署名なしの IPA を生成します。拡張機能マネージャー（API レベルの\n"
        "権限チェック付き）、構文ハイライトと行番号付きのコード編集、プロジェクト\n"
        "検索と置換、エディタタブ、単語補完、プロジェクト診断、自動保存、\n"
        "キーボードショートカット、テーマ切り替え、統合ターミナルも利用できます。\n\n"
        "未実装: 拡張機能の OS サンドボックス、ソース位置へ移動できるファイル/行\n"
        "単位のコンパイラ診断、コード署名、プロビジョニング、公証、App Store\n"
        "検証、実機へのインストール、行指向ターミナルでの全画面コンソール\n"
        "プログラム。ビルドパイプライン、コンパイラ、リンカ、拡張機能提供の\n"
        "テキスト、ターミナル出力は翻訳されません。\n\n"
        "ライセンス: {license_name} ({license_id})\n"
        "リポジトリ: {repository}"
    ),
    # -- explorer ------------------------------------------------------
    "explorer.description": (
        "プロジェクトのファイルを表示します。ファイルをダブルクリックすると編集できます。"
        "外部で変更した後は更新してください。"
    ),
    "explorer.refresh": "更新",
    "explorer.project_error": "プロジェクト設定エラー:\n{error}",
    "explorer.no_project": (
        "dsap.toml が見つかりません。\n"
        "'dsap init NAME' を実行するか、プロジェクトディレクトリで GUI を起動してください。"
    ),
    "explorer.project_summary": (
        "プロジェクト: {name}\nバンドル: {bundle}\nターゲット: iOS {target}\nルート: {root}"
    ),
    "explorer.read_error": "プロジェクトファイルを読み取れませんでした:\n{message}",
    "explorer.refresh_tooltip": "プロジェクトのファイルとフォルダーを再スキャンします",
    "explorer.unsaved_tooltip": "{path}（未保存の変更あり）",
    # -- search --------------------------------------------------------
    "search.query_placeholder": "プロジェクト内を検索",
    "search.replace_placeholder": "置換後の文字列",
    "search.match_case": "大文字と小文字を区別",
    "search.whole_word": "単語単位",
    "search.search": "検索",
    "search.replace_all": "すべて置換",
    "search.open_project": "検索するにはプロジェクトを開いてください。",
    "search.enter_query_and_press": "検索語を入力して「検索」を押してください。",
    "search.enter_query": "検索語を入力してください。",
    "search.no_matches": "一致する箇所はありません。",
    "search.truncated": (
        "{files} 個のファイルで最初の {count} 件の一致を表示しています。"
        "絞り込むとさらに表示できます。"
    ),
    "search.summary": "{files} 個のファイルで {count} 件一致しました。",
    "search.result_location": "{line} 行 {column} 列: {preview}",
    "search.confirm_title": "プロジェクト内を置換",
    "search.confirm_text": (
        "プロジェクトファイル内の「{query}」をすべて置換しますか？\n\nGUI からは元に戻せません。"
    ),
    "search.replaced_with_errors": (
        "{files} 個のファイルで {count} 件置換しました。{errors} 個のファイルで失敗しました。"
    ),
    "search.replaced": "{files} 個のファイルで {count} 件置換しました。",
    # -- build page ----------------------------------------------------
    "problems.description": (
        "プロジェクトを解析するか、共有ビルドパイプラインを実行します。解析は"
        "コンパイルせずに設定、ソース、言語、依存関係を検証します。ビルドは "
        "iPhoneOS SDK があればそれを使用し、ない場合は Windows 上で LLVM clang + "
        "ld64.lld と生成 TBD スタブを使って、コンパイル、リンク、.app の組み立て、"
        "署名なし IPA のパッケージ化を行います。コード署名は行いません。"
    ),
    "problems.open_project_status": "解析またはビルドするにはプロジェクトを開いてください。",
    "problems.open_project_analysis": "プロジェクト解析を実行するにはプロジェクトを開いてください。",
    "problems.ready": "解析またはビルドを実行できます。",
    "problems.refresh": "診断を更新",
    "problems.analyze": "解析",
    "problems.build": "ビルド",
    "problems.show_log": "ビルドログ",
    "problems.header_severity": "重要度",
    "problems.header_code": "コード",
    "problems.header_message": "メッセージ",
    "problems.severity.error": "エラー",
    "problems.severity.warning": "警告",
    "problems.severity.info": "情報",
    "problems.running": "{mode}を実行中...",
    "problems.started": "{mode}を開始しました",
    "problems.stage": "ステージ {name}: {status}",
    "problems.stage_detail": "ステージ: {stage}",
    "problems.hint": "ヒント: {hint}",
    "problems.build_failed": "ビルドに失敗しました: {message}",
    "problems.build_failed_status": "ビルドに失敗しました",
    "problems.no_project_loaded": "プロジェクトが読み込まれていません",
    "problems.already_running": "ビルドは既に実行中です",
    "problems.analysis_complete": (
        "解析完了: ソースファイル {sources} 件、ツールチェーン障害 {blockers} 件。"
    ),
    "problems.build_blocked": "ビルドを中止しました: エラー {errors} 件、警告 {warnings} 件。",
    "problems.not_implemented": "未実装のステージでビルドを停止しました。",
    "problems.compile_complete": (
        "コンパイル完了: オブジェクトファイル {objects} 件。リンクは実行していません。"
    ),
    "problems.link_complete": "実行ファイルをリンクしました。アプリバンドルの組み立ては完了していません。",
    "problems.app_bundle_complete": "アプリバンドルを組み立てました。IPA は生成されていません。",
    "problems.ipa_complete": ("署名なし IPA を作成しました: {path}。コード署名は行っていません。"),
    "problems.build_complete": "ビルドが完了しました。",
    "problems.outcome": "ビルド終了: 結果 {outcome}。",
    "problems.message_errors": "ビルド終了: エラー {count} 件",
    "problems.message_ipa": "署名なし IPA を作成しました。コード署名は行っていません",
    "problems.message_analysis_complete": "ビルド解析が完了しました",
    "problems.message_compiled": (
        "オブジェクトファイル {objects} 件をコンパイルしました。リンクは実行していません"
    ),
    "problems.message_outcome": "ビルド終了: {outcome}",
    "problems.diagnostics_summary": (
        "直近の{mode}: エラー {errors} 件、警告 {warnings} 件、オブジェクト {objects} 件。"
    ),
    "problems.diagnostics_project_summary": (
        "エラー {errors} 件、警告 {warnings} 件、ソースファイル {sources} 件、"
        "ヘッダー {headers} 件。"
    ),
    "problems.no_problems": "問題は見つかりませんでした。{summary}",
    "problems.analysis_failed": "プロジェクト解析に失敗しました: {message}",
    "problems.error_log": "エラー: {message}\n",
    "problems.hint_log": "ヒント: {hint}\n",
    "problems.no_project_before_build": "ビルドを開始する前にプロジェクトを開いてください。",
    "problems.refresh_tooltip": "ビルドせずにプロジェクト診断を再スキャンします",
    "problems.analyze_tooltip": "コンパイルせずにプロジェクトを解析します (Ctrl+Shift+A)",
    "problems.build_tooltip": "共有パイプラインで署名なし IPA をビルドします (Ctrl+B)",
    "problems.show_log_tooltip": "下部パネルにビルドログを表示します",
    "problems.progress_preparing": "準備中...",
    "problems.progress_stage": "{mode}: {stage}",
    "problems.summary_ok": "完了",
    "problems.summary_failed": "ビルド失敗",
    "problems.summary_failed_stage": "失敗した工程: {stage}",
    "problems.summary_cause": "原因: {cause}",
    "problems.summary_next_checks": "次に確認すること:",
    "problems.summary_next_check_item": "  - {item}",
    "problems.summary_unknown_stage": "不明",
    "problems.summary_no_cause": "エラーメッセージは報告されませんでした。",
    "problems.summary_check_environment": (
        "「dsap doctor」で clang、ld64.lld、LLVM のインストールを確認してください"
        "（winget install LLVM.LLVM）。"
    ),
    "problems.summary_check_sdk": (
        "iPhoneOS SDK を用意するか、スタブモード用に LLVM clang + ld64.lld を"
        "インストールし、環境変数 SDKROOT と DEVELOPER_DIR を確認してください。"
    ),
    "problems.summary_check_analyze": (
        "上記の解析診断を修正してプロジェクトを更新してください。"
    ),
    "problems.summary_check_compile": (
        "上記のコンパイラ stderr とソースコード、SDK/スタブのヘッダー、"
        "コンパイラ診断を確認してください。"
    ),
    "problems.summary_check_link": (
        "上記のリンカ stderr、宣言したフレームワーク/ライブラリ、TBD スタブを"
        "確認し、「dsap doctor」を実行してください。"
    ),
    "problems.summary_check_bundle": (
        "バンドル診断とプロジェクトのリソースを確認して再ビルドしてください。"
    ),
    "problems.summary_check_package": (
        "dist/ 出力フォルダーの書き込み権限と IPA パッケージング診断を確認して"
        "再ビルドしてください。"
    ),
    "problems.summary_check_validate": (
        "「dsap inspect dist/<name>.ipa」で IPA 構造を確認し、検証メッセージを"
        "見直してください。"
    ),
    "problems.summary_check_generic": (
        "上記のビルドログを確認し、「dsap doctor」を実行して再ビルドしてください。"
    ),
    "problems.summary_log_path": "ビルドログ: {path}",
    # -- build log -----------------------------------------------------
    "build.stage.environment": "環境検出",
    "build.stage.sdk": "SDK判定",
    "build.stage.analyze": "analyze",
    "build.stage.detect": "detect",
    "build.stage.resolve": "resolve",
    "build.stage.dispatch": "dispatch",
    "build.stage.compile": "compile",
    "build.stage.link": "link",
    "build.stage.bundle": "bundle",
    "build.stage.package": "package",
    "build.stage.validate": "inspect",
    "build.log.started": "開始: {time}",
    "build.log.finished": "終了: {time}",
    "build.log.duration": "所要時間: {seconds:.3f}s",
    "build.log.exit_code": "終了コード: {code}",
    "build.log.stdout": "stdout:",
    "build.log.stderr": "stderr:",
    "build.log.error": "エラー: {message}",
    "build.log.commands": "実行コマンド:",
    "build.log.none": "なし",
    # -- extensions ----------------------------------------------------
    "extensions.description": (
        "拡張機能は既定で無効です。有効化すると API レベルの権限チェック付きで"
        "Python コードがプロセス内に読み込まれます。OS サンドボックスではありません。"
    ),
    "extensions.select": "拡張機能を選択すると詳細が表示されます。",
    "extensions.none_installed": "拡張機能はインストールされていません。",
    "extensions.refresh": "更新",
    "extensions.install": "インストール...",
    "extensions.install_zip": "ZIP をインストール...",
    "extensions.enable": "有効化",
    "extensions.disable": "無効化",
    "extensions.remove": "削除",
    "extensions.directory_error": "拡張機能ディレクトリを読み取れませんでした。",
    "extensions.installed_count": "{count} 個の拡張機能がインストールされています。",
    "extensions.install_hint": "extension.json を含むローカルディレクトリをインストールしてください。",
    "extensions.details_name": "名前: {value}",
    "extensions.details_id": "ID: {value}",
    "extensions.details_version": "バージョン: {value}",
    "extensions.details_author": "作者: {value}",
    "extensions.details_license": "ライセンス: {value}",
    "extensions.details_api": "API バージョン: {value}",
    "extensions.details_permissions": "権限: {value}",
    "extensions.details_status": "状態: {value}",
    "extensions.details_loaded": "（読み込み済み）",
    "extensions.details_directory": "ディレクトリ: {value}",
    "extensions.details_description": "説明: {value}",
    "extensions.details_error": "エラー: {value}",
    "extensions.install_title": "拡張機能ディレクトリをインストール",
    "extensions.install_zip_title": "拡張機能 ZIP をインストール",
    "extensions.install_filter": "拡張機能アーカイブ (*.zip);;すべてのファイル (*)",
    "extensions.install_failed": "インストールに失敗しました",
    "extensions.enable_failed": "有効化に失敗しました",
    "extensions.disable_failed": "無効化に失敗しました",
    "extensions.disable_warning": "無効化の警告",
    "extensions.remove_failed": "削除に失敗しました",
    "extensions.installed_message": "{id} をインストールしました（無効）",
    "extensions.enabled_message": "{id} を有効化しました",
    "extensions.disabled_message": "{id} を無効化しました",
    "extensions.removed_message": "{id} を削除しました",
    "extensions.remove_title": "拡張機能を削除",
    "extensions.remove_text": "インストール済みの拡張機能 {id} を削除しますか？\n\n{directory}",
    "extensions.status.enabled": "有効",
    "extensions.status.disabled": "無効",
    "extensions.status.error": "エラー",
    "extensions.permission.none": "なし",
    "extensions.permission.files": "プロジェクトファイルへのアクセス",
    "extensions.permission.process": "外部プロセス実行",
    "extensions.permission.network": "ネットワークアクセス",
    "extensions.permission.ui": "GUI ステータスメッセージ",
    "extensions.permission.build": "ビルド解析と実行",
    # -- settings ------------------------------------------------------
    "settings.description": (
        "変更は自動的に保存されます。表示言語はすぐに反映されます。自動保存は"
        "選択した間隔で変更済みのエディタタブを保存します。Ctrl+S による手動保存は"
        "いつでも利用できます。"
    ),
    "settings.theme_label": "テーマ:",
    "settings.theme_dark": "ダーク",
    "settings.theme_light": "ライト",
    "settings.language_label": "言語:",
    "settings.autosave": "変更したファイルを自動保存",
    "settings.interval_label": "自動保存の間隔:",
    "settings.interval_suffix": " 秒",
    "settings.detail": (
        "Dev ipa code {version}\n"
        "内蔵エディタ: 最大 2 MB の UTF-8 テキスト。\n"
        "表示言語とテーマは次回起動時のために保存されます。\n"
        "解析とビルドはビルドページから実行し、進行状況はビルドログタブに表示されます。"
    ),
    # -- find/replace dialog ------------------------------------------
    "find.title": "検索と置換",
    "find.find_placeholder": "検索",
    "find.replace_placeholder": "置換後の文字列",
    "find.find_label": "検索:",
    "find.replace_label": "置換:",
    "find.match_case": "大文字と小文字を区別",
    "find.whole_word": "単語単位",
    "find.find_next": "次を検索",
    "find.find_previous": "前を検索",
    "find.replace": "置換",
    "find.replace_all": "すべて置換",
    "find.close": "閉じる",
    "find.open_file": "先にファイルを開いてください。",
    "find.no_matches": "一致する箇所はありません。",
    "find.replaced": "置換しました。",
    "find.replaced_count": "{count} 件置換しました。",
    # -- editor --------------------------------------------------------
    "editor.welcome_tab": "ようこそ",
    "editor.close_tab_tooltip": "タブを閉じる",
    # -- jump bar ------------------------------------------------------
    "jump_bar.no_project": "プロジェクトなし",
    "jump_bar.invalid_project": "無効なプロジェクト",
    "jump_bar.no_project_tooltip": "ジャンプバーを使用するにはプロジェクトを開いてください",
    "jump_bar.no_file": "ファイルなし",
    "jump_bar.no_file_tooltip": "エディタでファイルが開かれていません",
    "jump_bar.no_open_files": "開いているファイルはありません",
    # -- inspector -----------------------------------------------------
    "inspector.title": "インスペクタ",
    "inspector.file_section": "ファイル",
    "inspector.project_section": "プロジェクト",
    "inspector.path": "パス",
    "inspector.language": "言語",
    "inspector.lines": "行数",
    "inspector.encoding": "エンコーディング",
    "inspector.state": "状態",
    "inspector.project_name": "名前",
    "inspector.project_root": "ルート",
    "inspector.no_selection": "ファイルが選択されていません。",
    "inspector.no_selection_detail": (
        "エディタタブを選択するかファイルを開くと、言語、エンコーディング、変更状態を確認できます。"
    ),
    "inspector.utf8": "UTF-8",
    "inspector.utf8_bom": "UTF-8 (BOM 付き)",
    "inspector.modified": "変更あり",
    "inspector.saved": "保存済み",
    "inspector.invalid_project": "設定が無効",
    "inspector.no_project": "プロジェクトなし",
    "inspector.close_tooltip": "インスペクタを隠す",
    # -- terminal ------------------------------------------------------
    "terminal.title": "ターミナル",
    "terminal.new": "新しいターミナル",
    "terminal.dsap_tooltip": "選択中のターミナルに dsap コマンドを入力します",
    "terminal.empty": "ターミナルが開かれていません。シェルを選び、「新しいターミナル」を押してください。",
    "terminal.no_shell": (
        "対応するシェルが見つかりません。PowerShell または cmd.exe をインストールして"
        "GUI を再起動してください。"
    ),
    "terminal.input_placeholder": "コマンドを入力して Enter を押してください",
    "terminal.run": "実行",
    "terminal.clear": "クリア",
    "terminal.stop": "停止",
    "terminal.restart": "再起動",
    "terminal.status.idle": "停止中",
    "terminal.status.starting": "開始中...",
    "terminal.status.running": "実行中",
    "terminal.status.stopped": "停止中",
    "terminal.status.error": "開始に失敗",
    "terminal.starting": "[ターミナル] {shell} を開始しています...\n",
    "terminal.starting_message": "{shell} ターミナルを開始しています",
    "terminal.not_running": "ターミナルは実行されていません",
    "terminal.stopped_message": "ターミナルを停止しました",
    "terminal.restarting": "\n[ターミナル] シェルを再起動しています...\n",
    "terminal.shell_not_running": (
        "[ターミナル] シェルは実行されていません。「再起動」を押してください。\n"
    ),
    "terminal.command_not_sent": "[ターミナル] コマンドを送信できませんでした。\n",
    "terminal.cleared": "ターミナルをクリアしました",
    "terminal.banner": (
        "[ターミナル] {shell}\n"
        "作業ディレクトリ: {cwd}\n"
        "行指向ターミナル: コマンドはシェルの入力に送られ、統合された出力がここに"
        "表示されます。\n"
        "実際のコンソールハンドルを必要とする全画面対話プログラムには対応していません。\n\n"
    ),
    "terminal.process_exited": "\n[ターミナル] プロセスがコード {code} で終了しました。\n",
    "terminal.ready": "{shell} ターミナルの準備ができました",
    "terminal.exited": "{shell} ターミナルが終了しました",
    "terminal.started_message": "{shell} ターミナルを開始しました",
    "terminal.no_shell_message": "対応するシェルが見つかりません",
    "terminal.closed": "ターミナルを閉じました",
    "terminal.prefilled": "dsap コマンドの接頭辞を入力しました",
    # -- bottom panel --------------------------------------------------
    "bottom_panel.terminal_tab": "ターミナル",
    "bottom_panel.problems_tab": "問題",
    "bottom_panel.output_tab": "出力（ビルドログ）",
    "bottom_panel.build_log_tab": "ビルドログ",
    "bottom_panel.problems_tab_tooltip": "プロジェクトで検出された問題",
    "bottom_panel.output_tab_tooltip": "解析とビルドのビルドログ",
    "bottom_panel.terminal_tab_tooltip": "統合ターミナル",
    "bottom_panel.problems_summary": "エラー {errors} 件、警告 {warnings} 件",
    "bottom_panel.problems_badge_tooltip": "エラー: {errors}、警告: {warnings}",
    "bottom_panel.no_problems": "このプロジェクトで問題は検出されていません。",
    "bottom_panel.problems_header_severity": "重要度",
    "bottom_panel.problems_header_code": "コード",
    "bottom_panel.problems_header_message": "メッセージ",
    "bottom_panel.copy_build_log": "\u30b3\u30d4\u30fc",
    "bottom_panel.clear_build_log": "\u30af\u30ea\u30a2",
    "bottom_panel.save_build_log": "\u4fdd\u5b58...",
    "bottom_panel.copy_build_log_tooltip": "\u30d3\u30eb\u30c9\u30ed\u30b0\u3092\u30af\u30ea\u30c3\u30d7\u30dc\u30fc\u30c9\u306b\u30b3\u30d4\u30fc\u3057\u307e\u3059",
    "bottom_panel.clear_build_log_tooltip": "\u30d3\u30eb\u30c9\u30ed\u30b0\u3092\u30af\u30ea\u30a2\u3057\u307e\u3059",
    "bottom_panel.save_build_log_tooltip": "\u30d3\u30eb\u30c9\u30ed\u30b0\u3092\u30d5\u30a1\u30a4\u30eb\u306b\u4fdd\u5b58\u3057\u307e\u3059",
    "bottom_panel.saved_build_log": "\u30d3\u30eb\u30c9\u30ed\u30b0\u3092 {path} \u306b\u4fdd\u5b58\u3057\u307e\u3057\u305f",
    "bottom_panel.save_build_log_failed": "\u30d3\u30eb\u30c9\u30ed\u30b0\u3092\u4fdd\u5b58\u3067\u304d\u307e\u305b\u3093: {message}",
    "bottom_panel.hide": "パネルを隠す",
    "bottom_panel.output_placeholder": (
        "v{version} では出力タブに独立した成果物ビューアはありません。\n"
        "\n"
        "ビルドの進行状況と結果はビルドログタブに表示されます。検査とハッシュには\n"
        "統合ターミナルまたは CLI を使用してください:\n"
        "  dsap inspect FILE.ipa\n"
        "  dsap hash FILE.ipa\n"
    ),
    "bottom_panel.build_log_placeholder": (
        "GUI からはまだビルドが実行されていません。\n"
        "\n"
        "「ビルド > プロジェクトを解析」または「ビルド > プロジェクトをビルド」、\n"
        "あるいはビルドページのボタンを使用してください。\n"
        "進行状況と結果がここに表示されます。コード署名は行いません。\n"
    ),
}

_CATALOGUES: dict[str, dict[str, str]] = {"en": _EN, "ja": _JA}


def normalise_language(value: object) -> str:
    """Return a supported language code, falling back to English."""

    if isinstance(value, str) and value in _CATALOGUES:
        return value
    return DEFAULT_LANGUAGE


def language_option(code: object) -> LanguageOption:
    """Return the :class:`LanguageOption` for *code* or the English default."""

    normalised = normalise_language(code)
    for option in LANGUAGES:
        if option.code == normalised:
            return option
    return LANGUAGES[0]


def language_name(code: object) -> str:
    """Return the native display name for *code*."""

    return language_option(code).native_name


def stage_label(language: str, stage: str) -> str:
    """Return the localized display heading for a build pipeline stage."""

    key = f"build.stage.{stage}"
    text = tr(language, key)
    return stage if text == key else text


def tr(language: str, key: str, /, **values: object) -> str:
    """Translate *key* for *language* and format placeholders.

    Unknown languages fall back to English.  A key that is missing from the
    selected catalogue also falls back to English, and a key missing everywhere
    is returned unchanged so a defect is visible instead of replaced by a
    silently invented message.
    """

    code = normalise_language(language)
    template = _CATALOGUES[code].get(key)
    if template is None:
        template = _EN.get(key, key)
    if not values:
        return template
    try:
        return template.format(**values)
    except (KeyError, IndexError, ValueError):
        return template


def catalogue(language: str) -> dict[str, str]:
    """Return a copy of one catalogue, mainly for coverage tests."""

    code = normalise_language(language)
    return dict(_CATALOGUES[code])


def catalogue_keys(language: str = DEFAULT_LANGUAGE) -> frozenset[str]:
    """Return the translated keys in one catalogue."""

    return frozenset(catalogue(language))


__all__ = [
    "DEFAULT_LANGUAGE",
    "LANGUAGES",
    "LANGUAGE_CODES",
    "LanguageOption",
    "catalogue",
    "catalogue_keys",
    "detect_system_language",
    "language_name",
    "language_option",
    "normalise_language",
    "stage_label",
    "tr",
]
