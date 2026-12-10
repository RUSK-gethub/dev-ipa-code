# Integrated Terminal Guide

## Status: implemented in v0.9.0; GUI labels localized in v0.12.1

`dsap gui` includes a line-oriented integrated terminal with PowerShell and
Command Prompt tabs. The terminal runs a real shell process in the project
directory and is intended for CLI workflows, not for full-screen interactive
programs. Application-owned terminal labels follow the GUI language setting;
commands, shell output, and CLI output are not translated.

## Requirements

- Windows
- the optional GUI extra (`PySide6`)
- PowerShell 7 (`pwsh.exe`), Windows PowerShell (`powershell.exe`), or
  `cmd.exe`

The terminal lists the shells that are actually installed. PowerShell 7 is
preferred when present. If no supported shell is found, the terminal shows a
message and does not pretend to start one.

## Open the terminal

- `Ctrl+Backtick` toggles the bottom panel with the Terminal tab selected.
- `Ctrl+J` toggles the bottom panel without changing its selected tab.
- `Terminal > New Terminal` (`Ctrl+Shift+Backtick`) opens another terminal tab
  in the shell selected in the drop-down.
- Closing the GUI stops every shell process that the terminal started.

New terminals start in the loaded project root. Outside a project they start in
the process working directory. Existing terminals keep the working directory
they were started with.

## Terminal tabs

Each tab owns one shell process. Tabs can be created, selected, moved, and
closed independently. Closing a tab stops that shell. The toolbar provides:

- **Clear** clears the transcript without stopping the shell
- **Restart** stops the shell and starts a fresh process in the same tab
- **Stop** terminates the shell process
- **Run** sends the command in the input field

The transcript merges standard output and standard error. Commands are sent to
the shell's standard input, so the terminal is line-oriented rather than a
Windows pseudo console.

## Command input and history

Type a command in the input field and press Enter. The Up and Down arrow keys
navigate the in-memory command history for that tab. History is not written to
disk and is lost when the GUI exits.

## `dsap` CLI integration

The terminal prepends the running interpreter's `Scripts` directory to `PATH`,
so `dsap` works even when the GUI was launched without activating the virtual
environment. The terminal also:

- provides a **dsap** button that inserts `dsap ` into the active input field
- provides `Terminal > Run dsap Command...` (`Ctrl+Shift+D`) for arguments such
  as `build --analyze`
- provides one-click `dsap --version` and `dsap doctor` actions

The GUI does not wrap or reimplement the CLI. Commands run exactly as typed in
the shell, and their output is shown in the terminal transcript.

## Encoding

- PowerShell is started with UTF-8 console output and is the recommended shell
  for non-ASCII command input.
- Command Prompt is started with `/U`, so internal command output is decoded as
  UTF-16LE. External programs may use their own output encoding. ASCII commands
  work normally. Non-ASCII command input to `cmd.exe` is not guaranteed because
  Windows console input code pages vary by system.
- Terminal output is decoded incrementally, so split multibyte characters are
  not corrupted at chunk boundaries.

## Safety rules

- Shells are started with an explicit executable and argument list; the GUI does
  not pass user text through a hidden `shell=True` invocation.
- Commands run only after the user presses Enter, clicks Run, or chooses a
  terminal menu action.
- Terminal output and command history stay local to the process.
- Closing the window or closing all terminals terminates the shell processes.
- The terminal does not elevate privileges, install packages, or run Apple
  signing operations.

## Limitations

- No ConPTY or Windows Terminal integration. Full-screen programs such as
  `vim`, `top`, and interactive installers are not supported.
- No persistent history, profiles, split panes, output search, or shell
  integration that tracks directory changes.
- The terminal does not run GUI build actions or a task runner; it only sends
  commands to the selected shell.
- Terminal rendering and keyboard behaviour are tested on Qt's offscreen
  platform; they are not a visual or accessibility certification.
- Code signing, provisioning, notarization, App Store validation, and device
  installation remain outside the project scope.

## Troubleshooting

### The terminal says no supported shell was found

Check that PowerShell or Command Prompt is installed and available on `PATH`.
Restart the GUI after changing `PATH`.

### The terminal says the shell is not running

Press **Restart**. The process may have exited, been stopped, or failed to
start. The transcript includes the exit code or start error.

### `dsap` is not recognized

The terminal adds the interpreter's `Scripts` directory, but a custom
installation may place the entry point elsewhere. Activate the virtual
environment in the terminal or use the full path:

```powershell
.\.venv\Scripts\dsap.exe --version
```

### A command produces garbled non-ASCII output

Use PowerShell for non-ASCII command input. `cmd.exe` output is decoded as
UTF-16LE, but its input code page depends on the system configuration.

### A full-screen program does not work

That is expected. The terminal is line-oriented and does not provide a real
console handle. Use Windows Terminal or PowerShell directly for those programs.
