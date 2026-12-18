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

SmartScreen warning
-------------------
This is an unsigned build. Windows may show "Windows protected your PC" when
you start Dev-ipa-code.exe. If the SHA-256 digest matches checksums.txt in the
release directory, choose More info > Run anyway.

署名がないため、SmartScreen の警告が表示されることがあります。配布元と
checksums.txt の SHA-256 を確認したうえで、「詳細情報」→「実行」を選んで
ください。SmartScreen や Microsoft Defender は無効化しないでください。

Data locations
--------------
The portable build still keeps user data outside the extracted directory:
- GUI settings: %APPDATA%\dev-ipa-code\gui-settings.json
- extensions:   %APPDATA%\dev-ipa-code\extensions

Set DSAP_GUI_SETTINGS or DSAP_EXTENSIONS_DIR before launching to redirect them.

Verify checksums
----------------
In PowerShell, compare the archive digest with checksums.txt:

    Get-FileHash .\Dev-ipa-code-Portable.zip -Algorithm SHA256
    Get-Content .\checksums.txt

A matching digest proves integrity only; it does not prove who built the
archive. This distribution is not code-signed.

Limits
------
This is an unsigned distribution. It does not provide code signing,
provisioning, notarization, App Store validation, or device install. Signing
and device transfer are separate steps. dsap inspect is structural only and
does not verify signatures or device behavior. Builds produce an unsigned IPA,
not an installable app.

Current development builds include `dsap update` (the published v0.13.0
portable archive does not). It checks the latest GitHub Release, requires user
confirmation, verifies SHA-256 from checksums.txt, and applies the portable
update with a backup and rollback on failure. There is no silent background
update.

Build pipeline, compiler, linker, extension-provided, and terminal output is
not translated.

License and notices
-------------------
Dev ipa code is GPL-3.0-only. See LICENSE and THIRD_PARTY_NOTICES.md. Full
third-party license texts are under THIRD_PARTY_LICENSES/.
