# Agent Rules

## Git Safety

Never push, tag, or publish releases. Never change git remotes. If a task seems to require it, stop and ask me.

## Testing & Execution Rules

- Never launch interactive GUI windows or attempt to take GUI screenshots during automated runs.
- Always run GUI tests headlessly (`QT_QPA_PLATFORM=offscreen`) with a strict timeout, running unit tests first and GUI tests file-by-file:
  - PowerShell example:

    ```powershell
    $env:QT_QPA_PLATFORM="offscreen"; .venv\Scripts\python.exe -m pytest tests/unit -q --tb=short
    ```

  - For `tests/gui`, wrap execution with a timeout (e.g., 30 seconds per file) so an event loop hang never blocks the session.
