# Extension Security

## Status: design only

The extension runtime is not implemented in v0.9. This page records security
requirements for the future implementation; it is not a description of existing
enforcement.

## Threat areas

- arbitrary file access
- external process execution
- network access
- UI injection or spoofing
- build pipeline manipulation
- supply-chain compromise
- malicious updates
- secrets exposure

## Required controls

1. Manifest declares every permission.
2. The loader validates IDs, versions, API versions, entry points, and paths.
3. Extensions are disabled by default and require explicit trust.
4. File access is scoped to declared project or extension directories.
5. Process execution uses argument lists, timeouts, and captured output.
6. Network access is declared and visible.
7. UI changes are constrained by an API rather than arbitrary widget replacement.
8. Extension code and dependencies have license and source reviews.
9. Failures are isolated from the core build process where practical.
10. Logs avoid secrets and clearly identify the extension responsible.

## Non-goals

- Running untrusted code with full user privileges by default
- Silent auto-updates without integrity checks
- Bypassing Apple signing or platform security controls
