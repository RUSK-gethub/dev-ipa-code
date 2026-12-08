# Contributing

Dev ipa code is developed with AI as an active part of the process. Contributions
must describe AI involvement honestly and must not claim unverified work as
complete.

## Development setup (Windows)

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev,gui]"
```

Run the quality checks before opening a pull request:

```powershell
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe -m mypy
.\.venv\Scripts\python.exe scripts\check_license_ledger.py
.\.venv\Scripts\python.exe scripts\check_github_links.py
$env:QT_QPA_PLATFORM = "offscreen"
.\.venv\Scripts\python.exe -m pytest
```

To exercise the release packaging and checksum path:

```powershell
.\.venv\Scripts\python.exe -m build
.\.venv\Scripts\python.exe scripts\generate_release_checksums.py dist
.\.venv\Scripts\python.exe scripts\generate_release_checksums.py dist --verify
```

The CLI is also available through the editable install:

```powershell
.\.venv\Scripts\dsap.exe --help
```

## Rules

- Do not claim that compilation, IPA packaging, signing, or device install works
  unless it has been implemented and tested.
- Keep GUI and CLI code on shared core APIs rather than duplicating build logic.
- Do not add a dependency without recording its license and purpose.
- Do not copy code with an unknown license.
- Do not bypass Apple signing, sandboxing, or distribution controls.
- Keep public project URLs consistent with `README.md`, `pyproject.toml`, and
  repository metadata; run the link checker after changing them.
- Add tests for normal and error paths.
- Update `CHANGELOG.md` and relevant docs for user-visible changes.
- Do not create tags or publish GitHub Releases without human review. The release
  workflow creates a draft; a person must verify the assets and checksums.

## License

By contributing, you agree that your contribution is licensed under
GPL-3.0-only and can be distributed under the same terms. Preserve third-party
copyright notices.
