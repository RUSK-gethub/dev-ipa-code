# Documentation

Dev ipa code (`dsap`) documentation.

## Implemented in v0.13.0 and the v0.14.0 development build

- [Getting started](getting-started.md)
- [Architecture](architecture.md)
- [CLI reference](cli-reference.md)
- [Build system](build-system.md) - analysis, compilation, linking, `.app` assembly, unsigned IPA packaging, and shared GUI build execution
- [SDK-free iOS builds on Windows](sdk-free-build.md) - reproducible LLVM stub build, `.tbd` stubs and required symbols, `Info.plist` keys, sample `main.m`, and verified scope
- [Project format](project-format.md)
- [Hash verification](hash-verification.md) - SHA-1 / SHA-256, verification, and checksum manifests
- [GitHub integration](github-integration.md) - canonical links, CI, release checksums, release body SHA-256 procedure, and publication limits
- [Automatic update](update.md) - `dsap update` release check, user confirmation, SHA-256 verification, portable backup/rollback, and limits (v0.14.0 development build; not in v0.13.0 artifacts)
- [Signing and install research](signing-install-research.md) - next-version research memo: zsign, pymobiledevice3/libimobiledevice, Apple ID + anisette, licenses, and password non-storage policy
- [GUI guide](gui-guide.md) - PySide6 editor: tabs, file tree, search, diagnostics, themes, English/Japanese interface, terminal, builds, and explicit limits
- [Integrated terminal guide](terminal-guide.md) - PowerShell and Command Prompt tabs, `dsap` CLI integration, encoding, and limitations
- [Extension development](extension-development.md) - manifest format, lifecycle, context API, commands, and examples
- [Extension security](extension-security.md) - implemented API guards, threat model, and explicit limits
- [Supported languages](supported-languages.md)
- [Compiler setup](compiler-setup.md)
- [C# adapter design (future)](csharp-adapter-design.md)
- [Installation](installation.md)
- [Licensing](licensing.md)
- [Third-party notices](third-party-notices.md)
- [Troubleshooting](troubleshooting.md)
- [Roadmap](roadmap.md)
- [v0.1 implementation report](implementation-report-v0.1.md)
- [v0.2 implementation report](implementation-report-v0.2.md)
- [v0.3 implementation report](implementation-report-v0.3.md)
- [v0.4 implementation report](implementation-report-v0.4.md)
- [v0.5 implementation report](implementation-report-v0.5.md)
- [v0.6 implementation report](implementation-report-v0.6.md)
- [v0.7 implementation report](implementation-report-v0.7.md)
- [v0.8 implementation report](implementation-report-v0.8.md)
- [v0.9 implementation report](implementation-report-v0.9.md)
- [v0.10 implementation report](implementation-report-v0.10.md)
- [v0.11 implementation report](implementation-report-v0.11.md)
- [v0.12 implementation report](implementation-report-v0.12.md)
- [v0.12.1 implementation report](implementation-report-v0.12.1.md)
- [v0.13.0 implementation report](implementation-report-v0.13.0.md)

These pages document implemented behavior. Commands and features listed as not
implemented remain unimplemented until a later phase is tested and documented.
