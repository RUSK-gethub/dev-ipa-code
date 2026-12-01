from __future__ import annotations

import itertools
import os
import re
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import pytest
from dsap.compilers import CompilerAdapter
from dsap.config import LoadedProject, load_project

REPO_ROOT = Path(__file__).resolve().parents[1]

CliRunner = Callable[..., subprocess.CompletedProcess[str]]
ProjectFactory = Callable[..., LoadedProject]
AdapterFactory = Callable[..., CompilerAdapter]

_DEFAULT_CONFIG = """\
[project]
name = "{name}"
bundle_id = "com.example.{slug}"
version = "0.1.0"

[target]
platform = "ios"
minimum_version = "{minimum_version}"

[build]
configuration = "release"
output = "dist"

[languages]
enabled = {languages}

[resources]
directory = "Resources"

[compiler]
strict = {strict}

[logging]
level = "INFO"
"""


@pytest.fixture
def run_cli() -> CliRunner:
    def _run(
        *args: str,
        cwd: Path | None = None,
    ) -> subprocess.CompletedProcess[str]:
        environment = os.environ.copy()
        environment["PYTHONIOENCODING"] = "utf-8"
        environment["NO_COLOR"] = "1"
        existing_path = environment.get("PYTHONPATH")
        environment["PYTHONPATH"] = os.pathsep.join(
            part for part in (str(REPO_ROOT), existing_path) if part
        )
        return subprocess.run(
            [sys.executable, "-m", "dsap", *args],
            cwd=str(cwd or REPO_ROOT),
            env=environment,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
            check=False,
        )

    return _run


@pytest.fixture
def project_factory(tmp_path: Path) -> ProjectFactory:
    counter = itertools.count(1)

    def _make(
        *,
        name: str | None = None,
        sources: dict[str, str] | None = None,
        minimum_version: str = "17.0",
        languages: list[str] | None = None,
        strict: bool = True,
        resources: bool = True,
        config_text: str | None = None,
    ) -> LoadedProject:
        project_name = name or f"Demo{next(counter)}"
        slug = re.sub(r"[^a-z0-9-]+", "-", project_name.lower()).strip("-") or "demo"
        root = tmp_path / project_name
        root.mkdir()
        if config_text is None:
            selected = languages or ["swift", "c", "cpp", "objc"]
            rendered = ", ".join(f'"{language}"' for language in selected)
            config_text = _DEFAULT_CONFIG.format(
                name=project_name,
                slug=slug,
                minimum_version=minimum_version,
                languages=f"[{rendered}]",
                strict=str(strict).lower(),
            )
        (root / "dsap.toml").write_text(config_text, encoding="utf-8")
        if resources:
            (root / "Resources").mkdir()
        for relative, content in (sources or {}).items():
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        return load_project(root)

    return _make


@pytest.fixture
def adapter_factory() -> AdapterFactory:
    def _make(
        adapter_id: str,
        language: str,
        executable: str | None = None,
    ) -> CompilerAdapter:
        fake_id = adapter_id
        fake_language = language
        fake_executable = Path(executable) if executable is not None else None

        class FakeAdapter(CompilerAdapter):
            adapter_id = fake_id
            display_name = f"Fake {fake_language} compiler"
            languages = (fake_language,)
            executable_names = (f"fake-{fake_language}",)

            @property
            def executable_path(self) -> Path | None:
                return fake_executable

            def adapter_name(self) -> str:
                return self.adapter_id

            def get_version(self) -> str | None:
                return "fake 1.0" if fake_executable is not None else None

        return FakeAdapter()

    return _make
