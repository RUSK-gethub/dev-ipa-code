Dev ipa code $version - portable distribution
================================================

This archive contains a frozen copy of the dsap CLI and GUI. It does not need a
Python installation and it does not modify PATH or the registry.

Requirements
------------
- Windows 10 or Windows 11 (64-bit)
- .NET Framework 4.x for the windowed launcher (included with supported Windows
  versions)
- An iPhoneOS SDK and compatible compilers only for compilation/linking
- No Apple SDK is required for project analysis or structural IPA inspection

Start the GUI
-------------
Double-click Dev-ipa-code.exe, or run:

    Dev-ipa-code.exe

Start the CLI
-------------
Open PowerShell or Command Prompt in this directory and run:

    .\dsap.exe --version
    .\dsap.exe doctor
    .\dsap.exe build --analyze

Data locations
--------------
The portable build still keeps user data outside the extracted directory:
- GUI settings: %APPDATA%\dev-ipa-code\gui-settings.json
- extensions:   %APPDATA%\dev-ipa-code\extensions

Set DSAP_GUI_SETTINGS or DSAP_EXTENSIONS_DIR before launching to redirect them.

Limits
------
This is an unsigned, non-installed distribution. It does not provide code
signing, provisioning, notarization, App Store validation, or device install.
Builds produce an unsigned IPA, not an installable app. Build pipeline,
compiler, linker, extension-provided, and terminal output is not translated.

License and notices
-------------------
Dev ipa code is GPL-3.0-only. See LICENSE and THIRD_PARTY_NOTICES.md. Full
third-party license texts are under THIRD_PARTY_LICENSES/.
