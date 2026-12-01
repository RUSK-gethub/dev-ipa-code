# Templates

v0.1 `dsap init` generates its project scaffold directly from the CLI code. This
directory is reserved for future project and extension templates.

Planned templates must:

- produce a valid `dsap.toml`
- avoid overwriting existing files
- avoid embedding secrets or machine-specific paths
- document which language/toolchain assumptions they make
- not imply that compilation, IPA packaging, or signing works before it does
