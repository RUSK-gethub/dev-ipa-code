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
