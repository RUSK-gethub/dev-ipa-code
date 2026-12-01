# Build System

## Status: not implemented

`dsap build` is a CLI stub. It parses `--target` and `--configuration`, then
returns exit code 3 with a "not implemented in v0.1.0" message. No compilation,
linking, app bundle, IPA package, or build report is produced.

## Planned pipeline

```text
SOURCE CODE
    |
PROJECT ANALYZER
    |
LANGUAGE DETECTOR
    |
DEPENDENCY RESOLVER
    |
COMPILER DISPATCHER
    |
COMPILATION
    |
LINKER
    |
APP BUILDER
    |
RESOURCE PROCESSOR
    |
IPA PACKAGER
    |
IPA VALIDATOR
    |
BUILD REPORT
```

## Planned stage responsibilities

| Stage | Responsibility |
|---|---|
| Project analyzer | read `dsap.toml`, detect sources, confirm target |
| Language detector | map extensions/configuration to adapters |
| Dependency resolver | check required tools and versions |
| Compiler dispatcher | select adapter, build arguments, run with timeout, capture logs |
| Linker | manage objects/libraries and invoke a compatible linker |
| App builder | create bundle layout and process `Info.plist` |
| Resource processor | copy and validate resources |
| IPA packager | create `Payload/*.app` and ZIP as `.ipa` |
| IPA validator | inspect ZIP, Payload, Info.plist, required files, metadata |
| Build report | structured logs, diagnostics, artifacts, exit status |

## Non-negotiable boundaries

- Do not claim an IPA is installable on a normal iPhone when signing and Apple
  requirements are not satisfied.
- Do not bypass code signing, sandboxing, or distribution controls.
- Validation must not report success for checks it cannot perform.
- Compiler detection alone is not build support.
- GUI and CLI must call the same build service, not separate implementations.
