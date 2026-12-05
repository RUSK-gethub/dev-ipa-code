# Integrated Terminal Guide

## Status: not implemented

The integrated terminal is planned for Phase 9. v0.5 has no terminal widget,
shell session manager, or GUI.

## Planned support

- PowerShell
- Windows PowerShell
- cmd.exe
- future shells
- multiple tabs
- working-directory management
- command history
- restart and close
- copy/paste
- project-root startup
- `dsap` CLI integration

## Safety rules

- Do not execute external commands automatically without user intent.
- Start shells with an explicit executable and working directory.
- Do not pass untrusted text through a shell.
- Keep terminal output and command history local unless the user exports it.
- Do not hide spawned processes or leave orphaned sessions.

Until implemented and tested, documentation must describe the terminal as
planned only.
