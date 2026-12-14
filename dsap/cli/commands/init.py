"""``dsap init`` - create a minimal project scaffold."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from pydantic import ValidationError

from dsap import __version__
from dsap.config.models import ProjectConfig
from dsap.core.console import Console
from dsap.core.errors import UsageError
from dsap.sdk.stub import sample_main_source

_DIRECTORY_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")

_PROJECT_GITIGNORE = """/dist/
/build/
/.venv/
__pycache__/
*.py[cod]
"""

_PROJECT_README = """# {name}

Created with Dev ipa code (`dsap`) v{version}.

> Status: project scaffold, build analysis, compilation, linking, app-bundle
> assembly, and unsigned IPA packaging. Code signing, provisioning, and device
> install are not implemented yet.

## Layout

- `dsap.toml` - project configuration
- `Sources/main.m` - SDK-free "Hello" sample using manual reference counting
- `Resources/` - add app resources here

## Next steps

```powershell
dsap doctor
dsap build --analyze
dsap build
```

The `doctor` command reports the local toolchain. `build --analyze` inventories
sources and plans compiler dispatch without executing a compiler. When LLVM
(clang and ld64.lld) is installed but no iPhoneOS SDK is available, `dsap build`
uses generated TBD stubs and minimal headers to compile, link, assemble an
unsigned `.app`, and package a structurally validated unsigned IPA. When an
iPhoneOS SDK is available it is used instead. Code signing, provisioning,
notarization, and device installation are not available in v{version}. The
unsigned IPA is not installable on a device until it is signed separately.
"""


def default_bundle_id(name: str) -> str:
    slug = re.sub(r"[^a-z0-9-]+", "-", name.lower()).strip("-")
    if not slug:
        slug = "app"
    if not slug[0].isalpha():
        slug = f"app-{slug}"
    return f"com.example.{slug[:63]}"


def _toml_string(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def render_config(config: ProjectConfig) -> str:
    languages = ", ".join(_toml_string(language) for language in config.languages.enabled)
    return f"""[project]
name = {_toml_string(config.project.name)}
bundle_id = {_toml_string(config.project.bundle_id)}
version = {_toml_string(config.project.version)}

[target]
platform = {_toml_string(config.target.platform)}
minimum_version = {_toml_string(config.target.minimum_version)}

[build]
configuration = {_toml_string(config.build.configuration)}
output = {_toml_string(config.build.output)}

[languages]
enabled = [{languages}]

[resources]
directory = {_toml_string(config.resources.directory)}

[compiler]
strict = {str(config.compiler.strict).lower()}

[logging]
level = {_toml_string(config.logging.level)}
"""


def _display_path(path: Path) -> str:
    try:
        return str(path.relative_to(Path.cwd()))
    except ValueError:
        return str(path)


def run(args: argparse.Namespace, console: Console) -> int:
    name: str = args.name
    if name in {".", ".."} or not _DIRECTORY_NAME_RE.fullmatch(name):
        raise UsageError(
            f"Invalid project directory name: {name!r}",
            hint=(
                "Use letters, digits, dots, hyphens, or underscores, starting with a "
                "letter or digit. Create nested directories separately."
            ),
        )

    bundle_id = args.bundle_id or default_bundle_id(name)
    payload = {
        "project": {
            "name": name,
            "bundle_id": bundle_id,
            "version": "0.1.0",
        },
        "target": {
            "platform": "ios",
            "minimum_version": "17.0",
        },
        "build": {
            "configuration": "release",
            "output": "dist",
        },
        "languages": {
            "enabled": ["swift", "c", "cpp", "objc"],
        },
        "resources": {
            "directory": "Resources",
        },
        "compiler": {
            "strict": True,
        },
        "logging": {
            "level": "INFO",
        },
    }

    try:
        config = ProjectConfig.model_validate(payload)
    except ValidationError as exc:
        first = exc.errors()[0]
        location = ".".join(str(part) for part in first["loc"])
        raise UsageError(
            f"Invalid project settings: {location}: {first['msg']}",
        ) from exc

    target = (Path.cwd() / name).resolve()
    if target.exists():
        if not target.is_dir():
            raise UsageError(
                f"Target already exists and is not a directory: {target}",
                hint="Choose a different project name.",
            )
        if any(target.iterdir()):
            raise UsageError(
                f"Target directory is not empty: {target}",
                hint="dsap init never overwrites existing files. Choose a new name.",
            )

    target.mkdir(parents=True, exist_ok=True)
    sources = target / "Sources"
    resources = target / config.resources.directory
    sources.mkdir(parents=True, exist_ok=True)
    resources.mkdir(parents=True, exist_ok=True)

    files = {
        target / "dsap.toml": render_config(config),
        target / ".gitignore": _PROJECT_GITIGNORE,
        target / "README.md": _PROJECT_README.format(name=name, version=__version__),
        sources / "main.m": sample_main_source(),
        sources / ".gitkeep": "",
        resources / ".gitkeep": "",
    }
    for path, content in files.items():
        path.write_text(content, encoding="utf-8", newline="\n")

    console.success(f"Created project: {_display_path(target)}")
    console.blank()
    console.detail("dsap.toml")
    console.detail("Sources/")
    console.detail(f"{config.resources.directory}/")
    console.detail("README.md")
    console.detail(".gitignore")
    console.blank()
    console.heading("Next steps")
    console.detail(f"cd {name}")
    console.detail("dsap doctor")
    return 0
