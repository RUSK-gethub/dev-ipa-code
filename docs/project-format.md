# Project Format (`dsap.toml`)

Every project has a `dsap.toml` at its root. Commands search upward from the
current directory for the nearest file.

The loader rejects unknown keys, wrong types, invalid ranges, duplicate
languages, and unsafe paths. Invalid configuration returns exit code 2.

## Example

```toml
[project]
name = "MyApp"
bundle_id = "com.example.myapp"
version = "1.0.0"

[target]
platform = "ios"
minimum_version = "17.0"

[build]
configuration = "release"
output = "dist"

[languages]
enabled = ["swift", "c", "cpp", "objc"]

[resources]
directory = "Resources"

[compiler]
strict = true

[linker]
frameworks = ["UIKit", "Foundation"]
libraries = ["z"]
framework_search_paths = ["Frameworks"]
library_search_paths = ["Libs"]

[logging]
level = "INFO"
```

## Sections

### `[project]` (required)

| Key | Type | Rules |
|---|---|---|
| `name` | string | 1-128 characters, not blank |
| `bundle_id` | string | letters, digits, and hyphens separated by at least one dot; e.g. `com.example.app` |
| `version` | string | `MAJOR.MINOR.PATCH`, optional `-prerelease` / `+build` |

### `[target]`

| Key | Type | Default | Rules |
|---|---|---|---|
| `platform` | string | `ios` | only `ios` |
| `minimum_version` | string | `17.0` | numeric form such as `17.0` or `17.1.2` |

### `[build]`

| Key | Type | Default | Rules |
|---|---|---|---|
| `configuration` | string | `release` | `debug` or `release` |
| `output` | string | `dist` | relative path inside the project, no `..`, no drive/root |

The output directory receives the packaged unsigned IPA after a successful
build, for example `dist/MyApp.ipa`. It is not created until packaging runs.

### `[languages]`

| Key | Type | Default |
|---|---|---|
| `enabled` | array of strings | `["swift", "c", "cpp", "objc"]` |

Allowed values: `swift`, `c`, `cpp`, `objc`, `rust`, `csharp`. At least one is
required; duplicates are rejected. `csharp` is reserved for future support.

### `[resources]`

| Key | Type | Default | Rules |
|---|---|---|---|
| `directory` | string | `Resources` | relative path inside the project, no `..` |

### `[compiler]`

| Key | Type | Default |
|---|---|---|
| `strict` | boolean | `true` |

### `[linker]`

| Key | Type | Default | Rules |
|---|---|---|---|
| `frameworks` | array of strings | `[]` | framework names such as `UIKit`; a trailing `.framework` is removed; no paths, flags, or duplicates |
| `libraries` | array of strings | `[]` | library names such as `z` or `c++`; `lib` and `.tbd`/`.dylib`/`.a` are removed; no paths, flags, or duplicates |
| `framework_search_paths` | array of strings | `[]` | relative paths inside the project, no `..` |
| `library_search_paths` | array of strings | `[]` | relative paths inside the project, no `..` |

Declared frameworks and libraries are validated against the configured search
paths and the detected iPhoneOS SDK. With an SDK present, a missing dependency
blocks linking. Without an SDK, the dependency cannot be verified and is
reported as a warning; linking does not start.

Search paths are project-relative. For example, `Frameworks` resolves to
`<project>/Frameworks` and is passed to the linker as `-F`; `Libs` is passed as
`-L`.

### `[logging]`

| Key | Type | Default | Rules |
|---|---|---|---|
| `level` | string | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR`, or `CRITICAL` (case-insensitive input) |

## Missing optional sections

Only `[project]` is required. Missing optional sections use the defaults shown
above. Unknown sections and keys are errors, which catches typos instead of
silently ignoring them.

## Path safety

`build.output` and `resources.directory` are checked as Windows paths. Absolute
paths, drive letters, UNC paths, `..` segments, and a bare `.` are rejected.
`dsap clean` performs a second resolved-path check before deleting anything.
