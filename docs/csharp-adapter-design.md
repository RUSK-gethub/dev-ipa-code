# C# Adapter Design (Future)

## Status

C# is recognized by the source analyzer (`.cs`) but has **no compiler adapter**
in v0.6.0. A project containing C# sources fails analysis with
`build.language-unsupported`; `dsap build` does not attempt to compile it.

This page records the design constraints for a future adapter. It is not an
implementation and does not claim C# iOS support.

## Why this is not a simple compiler switch

The current adapters invoke a native compiler that emits Mach-O object files for
an Apple target. A C# adapter would need an ahead-of-time (AOT) path that
produces iOS-compatible native code and runtime bits. Candidate approaches have
different licensing, SDK, and toolchain requirements:

| Approach | Main issue |
|---|---|
| .NET NativeAOT | needs an Apple-compatible linker/SDK and runtime support for iOS |
| Mono/Xamarin-style AOT | requires the .NET for iOS toolchain and Apple SDK |
| Mono interpreter | not a normal App Store AOT app path; unsupported by this project |
| Custom IL-to-native backend | out of scope and difficult to validate honestly |

None of these can be implemented by pointing `csc` at an iPhone. A future
adapter must integrate the official or otherwise legally usable .NET iOS
toolchain rather than inventing a bypass.

## Proposed adapter contract

If pursued, the adapter should follow the same Phase 3 boundaries:

1. `detect()` finds the toolchain, not just `dotnet`.
2. `validate_environment()` verifies the iOS workload, SDK, linker, and target
   architecture.
3. `plan_invocation()` emits an AOT command that produces verifiable native
   artifacts, not an IL assembly renamed as iOS output.
4. `compile()` captures output and refuses success when expected artifacts are
   missing.
5. Capabilities distinguish object/AOT support from linking, signing, and
   device installation.

The adapter ID would be `csharp`, with `languages=("csharp",)`. It must not be
registered until these checks and tests exist.

## Prerequisites before implementation

- a documented, legally distributable .NET iOS build path for Windows users
- a reproducible way to validate the produced architecture and platform
- clear separation from Apple signing and provisioning
- tests that prove failure modes: missing workload, wrong architecture, missing
  SDK, and missing output
- updates to `docs/supported-languages.md`, `docs/compiler-setup.md`, and the
  build report schema

Until then, C# remains a recognized-but-unsupported source language. No C# IPA
build is available.
