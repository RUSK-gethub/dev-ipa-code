# Getting Started

## Requirements

- Windows 10 or Windows 11
- Python 3.11 or newer
- Git (recommended, not required for `init`)
- Optional: C/C++/Objective-C/Swift/Rust compilers and an iPhoneOS SDK for
  object compilation and linking
- Optional: LLVM (`clang` + `ld64.lld`) for SDK-free unsigned builds using
  generated TBD stubs

The v0.14.0 build can analyze
projects without an Apple SDK. With LLVM `clang` + `ld64.lld` and no usable
iPhoneOS SDK, `dsap build` uses generated TBD stub declarations and minimal
headers to compile, link, assemble `.app`, and package an unsigned IPA for the
bundled sample. With an iPhoneOS SDK, compilation and linking use the SDK and
an Apple-compatible linker driver instead. Code signing, provisioning,
notarization, and device installation are not implemented; signing and device
transfer are separate steps.

The PySide6 GUI can be launched with `dsap gui` and provides an editable
multi-tab editor, file tree, search/replace, completion, project diagnostics,
themes, an integrated terminal, an extension manager, and background
analysis/build execution. It is still not a complete IDE.

## Install from source

```powershell
git clone https://github.com/RUSK-gethub/dev-ipa-code.git
cd dev-ipa-code
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev,gui]"
.\.venv\Scripts\dsap.exe --version
```

The `gui` extra installs PySide6. Omit it if you only need the CLI; the GUI then
exits with an install hint. v0.13.0 is published on GitHub Releases with a
per-user Windows installer and a portable archive. The current v0.14.0
development source adds `dsap update` and the documentation listed in
[Documentation](README.md); its Windows artifacts are built and verified locally
but not yet published. See [Installation](installation.md),
[SDK-free iOS builds on Windows](sdk-free-build.md), and
[GitHub integration](github-integration.md).

## Create a project

```powershell
dsap init MyApp
cd MyApp
dsap doctor
```

`dsap init` creates:

```text
MyApp/
    dsap.toml
    Sources/
    Resources/
    README.md
    .gitignore
```

It never overwrites an existing non-empty directory.

## Inspect the environment

```powershell
dsap doctor
dsap doctor --json
dsap languages
dsap report
```

`doctor` reports Windows, Python, Git, PowerShell, Apple toolchain availability,
the project configuration, write access, disk space, detected compilers, and
linker drivers. A found compiler or linker is not proof of iOS compatibility.

## Analyze a project

```powershell
dsap build --analyze
dsap build --analyze --json
```

Analysis inventories supported Swift, C, C++, Objective-C, Rust, and C# sources,
validates the target, checks language enablement, resolves compiler and Apple
toolchain presence, and produces a dispatch plan. It does not run a compiler,
link, package, sign, or install anything.

Plain `dsap build` checks dependencies and compiles sources to object files
under `build/objects/` when a compiler is available. With an iPhoneOS SDK and
an Apple-compatible linker driver it compiles and links against the SDK. When
no usable SDK is present but LLVM `clang` and `ld64.lld` are available, it uses
the generated TBD stub toolchain instead (`build/toolchain/stubs/`). It then
links an executable under `build/link/`, assembles an app bundle under
`build/app/` with `Info.plist`, `PkgInfo`, `LaunchScreen.storyboard`, and
resources, and packages an unsigned IPA under `build.output`. The IPA is
validated structurally; `dsap inspect` is structural only and does not verify
signatures, provisioning, or device behavior. Code signing, provisioning,
notarization, and device installation are not implemented. Without a usable
linker, the build stops at `compile-complete` and returns exit code 3.

Inspect an existing IPA without extracting it:

```powershell
dsap inspect .\dist\MyApp.ipa
dsap inspect .\dist\MyApp.ipa --json
```

## Hash a file

```powershell
dsap hash .\dist\MyApp.ipa
dsap hash .\dist\MyApp.ipa --algorithm sha1
dsap hash .\dist\MyApp.ipa --all
```

Verify a digest case-insensitively:

```powershell
dsap hash verify .\dist\MyApp.ipa --algorithm sha256 --value EXPECTED_HASH
```

A match proves integrity only, not the authenticity of the download source.

## Clean generated output

```powershell
dsap clean --dry-run
dsap clean
```

`clean` removes the configured `build.output` directory and `build/`. It refuses
paths outside the project and non-directory targets.

## Launch the GUI

```powershell
dsap gui
```

Start it inside a project to load `dsap.toml` into the Explorer, Search, Build,
and Status Bar pages. Outside a project, the window still opens and reports that
no project was found. Double-click a file in the Explorer to edit it, use
`Ctrl+F`/`Ctrl+H` for find/replace, and use the Search page for project-wide
literal search. Press `Ctrl+Backtick` to open the integrated terminal, which
starts PowerShell or Command Prompt in the project root. Use the Build page (or
`Ctrl+Shift+A` / `Ctrl+Shift+B`) to analyze or build through the same core API as
the CLI; progress streams to the Build Log tab. The Extensions page installs,
enables, disables, and removes local extensions; extensions are disabled after
installation and run in-process with explicit API permissions, not an OS
sandbox. Builds use the same compiler, linker, and SDK/stub selection as the
CLI and produce an unsigned IPA without signing. Source Control views are not
implemented. See [GUI guide](gui-guide.md),
[Integrated Terminal Guide](terminal-guide.md), and
[Extension Development](extension-development.md).

For a headless startup check:

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
dsap gui --smoke-test
```

## Current limitations

- `dsap build --analyze` is implemented; plain `dsap build` can compile, link,
  assemble an app bundle, and package an unsigned IPA when a compiler and either
  LLVM `clang` + `ld64.lld` (SDK-free stub mode) or an iPhoneOS SDK with an
  Apple-compatible linker driver are available.
- `dsap inspect` performs structural validation only. It does not verify code
  signatures, provisioning profiles, entitlements, notarization, or device
  behavior. `dsap licenses` is not implemented and returns exit code 3.
  `dsap extensions` is implemented for local directory and ZIP installation.
- `dsap gui` provides the Phase 8 IDE features, the Phase 9 integrated terminal,
  the Phase 10 Extensions page, Phase 11 GUI analysis and build execution, and
  the Phase 12 UI follow-up with English/Japanese interface text. Phase 12 adds
  GitHub link checks, release checksum automation, and release documentation.
  The first launch follows the Windows UI language when no settings file
  exists; the language selector in Settings applies immediately and is
  persisted. Builds run on the shared core API and stream to the Build Log.
  Source Control views, file/line diagnostics, and translation of technical
  build, compiler, linker, extension, or terminal output are not implemented.
- Extension permission checks cover the `ExtensionContext` API only. An enabled
  extension runs in-process with the user's privileges; there is no OS sandbox,
  registry, signature verification, or automatic update.
- Code signing, provisioning profiles, entitlements, notarization, App Store
  validation, and device installation are not implemented. Signing and device
  transfer are separate steps. Real-device behavior of a signed build is not
  verified in this repository.
- v0.13.0 is published on GitHub Releases as unsigned artifacts; the current
  v0.14.0 development build adds `dsap update` (latest release check with user
  confirmation, SHA-256 verification, and portable backup/rollback) and is not
  released yet. A tag-triggered workflow creates a draft release that a human
  must review and publish, including the SHA-256 values in the release body.
- A structurally valid unsigned IPA is not installable on a normal iPhone with
  Windows alone. Apple tooling and signing requirements still apply, and free
  Apple ID provisioning is commonly limited to 3 apps at a time and 10 App IDs
  per week (latest Apple terms unverified / 未確認).
