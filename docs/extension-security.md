# Extension Security

## Status: API guards implemented in v0.10.0; no OS sandbox

Phase 10 implements manifest validation, safe path handling, explicit
enablement, API-level permission checks, and failure isolation. It does **not**
implement an operating-system sandbox, a separate process, capability isolation,
extension signature verification, or a trusted extension registry.

Treat every extension as code that runs with your user account's privileges once
you enable it. Review the source of an extension before enabling it.

## Implemented controls

1. **Strict manifest validation.** Required fields, ID and semantic-version
   formats, API version `1`, license token format, permission enum values, and
   unknown-field rejection.
2. **Safe paths.** Extension directories, manifests, and entry points must not be
   symlinks or junctions. The resolved entry point must stay inside the extension
   directory. Traversal, absolute paths, backslashes, drive letters, alternate
   data streams, Windows-reserved names, and Windows-unsafe trailing characters
   are rejected.
3. **Disabled by default.** Installing an extension does not execute it.
   Activation requires explicit `enable` or a previously persisted enabled state
   loaded by the GUI.
4. **API-level permission checks.** Every `context.files`, `context.process`,
   `context.network`, `context.ui`, and `context.build` call checks the manifest
   permission at call time.
5. **Project-scoped file access.** File APIs reject absolute paths, `..`, and
   symlink/junction escapes. Writes are atomic.
6. **Shell-free process execution.** Extensions pass an argument list; a single
   command string is rejected. Commands run with `shell=False`, a timeout,
   captured output truncated to a limit, and a project-scoped working directory.
7. **Network restrictions.** Only absolute HTTP/HTTPS URLs, with a timeout and a
   response-size limit.
8. **Constrained UI API.** Extensions can send a short Status Bar message. They
   cannot replace arbitrary widgets, register panels, or spoof other application
   chrome through the API.
9. **Failure isolation.** Import, activation, and deactivation exceptions are
   recorded per extension. One failing extension does not prevent other
   extensions or the CLI/GUI from continuing.
10. **Safe installation and removal.** Local directory copies and ZIP extraction
    reject reparse points and unsafe archive entries. Removal is limited to an
    immediate child of the extensions root.
11. **State persistence.** `state.json` is written atomically; a missing or
    malformed state file falls back to the disabled state instead of executing
    anything.
12. **No silent updates.** v0.10 has no URL installation, registry, or automatic
    update mechanism.

## Explicit limitations

The API guard is not a security boundary against malicious code. An enabled
extension can use the Python standard library and operating-system APIs directly
to read files, start processes, or open network connections without calling
`ExtensionContext`. It can also run arbitrary code during import or activation.

There is no:

- process, container, or virtual-machine isolation
- restricted Python interpreter or import allowlist
- filesystem or network sandbox
- extension signature or publisher verification
- permission prompt beyond the declared permission list shown in the CLI/GUI
- automatic malware, source, or license review
- guarantee that an extension's dependencies are safe or compatible
- guarantee that `deactivate()` runs if the process is killed or crashes

## Threat areas and current posture

| Threat | Current posture |
|---|---|
| Arbitrary file access | API calls are project-scoped and path-checked; direct standard-library access is not blocked |
| External process execution | API calls are shell-free, time-limited, and project-scoped; direct subprocess use is not blocked |
| Network access | API calls are HTTP/HTTPS-only with limits; direct sockets and libraries are not blocked |
| UI injection or spoofing | API exposes only Status Bar messages; arbitrary widget access is not blocked |
| Build pipeline manipulation | API uses the shared build core; an enabled extension can call the core or other code directly |
| Supply-chain compromise | No signature verification or registry; users must review source and dependencies |
| Malicious updates | No automatic updates in v0.10 |
| Secrets exposure | Extensions run with the user's environment and filesystem access; do not enable unreviewed code near secrets |

## Operating guidance

- Install only from sources you trust.
- Read `extension.json` and every Python file before enabling an extension.
- Check the declared permissions and treat them as disclosure, not enforcement
  against arbitrary code.
- Use a separate Windows account or virtual machine for experiments with
  untrusted extensions.
- Keep backups of projects before enabling extensions with the `files`
  permission.
- Do not grant `process`, `network`, or `files` permissions to extensions that do
  not need them; the declarations make review easier even though they are not an
  OS sandbox.
- Report suspected vulnerabilities through the process in `SECURITY.md`.

## Non-goals

- Running untrusted code with full user privileges by default
- Bypassing Apple signing or platform security controls
- Silent auto-updates without integrity checks
- Claiming that API permission checks are equivalent to an OS sandbox
