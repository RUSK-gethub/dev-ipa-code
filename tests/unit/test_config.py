from __future__ import annotations

from pathlib import Path

import pytest
from dsap.config import (
    CONFIG_FILENAME,
    ProjectConfig,
    find_project_root,
    load_config,
    load_project,
)
from dsap.core.errors import ConfigError, ProjectNotFoundError

VALID_CONFIG = """\
[project]
name = "MyApp"
bundle_id = "com.example.myapp"
version = "1.2.3"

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
"""


def write_config(root: Path, text: str) -> Path:
    path = root / CONFIG_FILENAME
    path.write_text(text, encoding="utf-8")
    return path


def test_load_valid_config(tmp_path: Path) -> None:
    path = write_config(tmp_path, VALID_CONFIG)
    config = load_config(path)

    assert config.project.name == "MyApp"
    assert config.project.bundle_id == "com.example.myapp"
    assert config.project.version == "1.2.3"
    assert config.target.platform == "ios"
    assert config.target.minimum_version == "17.0"
    assert config.build.output == "dist"
    assert config.languages.enabled == ["swift", "c", "cpp", "objc"]


def test_defaults_are_applied(tmp_path: Path) -> None:
    path = write_config(
        tmp_path,
        """\
[project]
name = "Minimal"
bundle_id = "com.example.minimal"
""",
    )
    config = load_config(path)

    assert config.project.version == "0.1.0"
    assert config.target.minimum_version == "17.0"
    assert config.build.configuration == "release"
    assert config.languages.enabled == ["swift", "c", "cpp", "objc"]
    assert config.resources.directory == "Resources"
    assert config.compiler.strict is True
    assert config.logging.level == "INFO"


def test_logging_level_is_normalised(tmp_path: Path) -> None:
    text = VALID_CONFIG.replace('level = "INFO"', 'level = "debug"')
    config = load_config(write_config(tmp_path, text))
    assert config.logging.level == "DEBUG"


@pytest.mark.parametrize(
    "replacement",
    [
        ('bundle_id = "com.example.myapp"', 'bundle_id = "not a bundle id"'),
        ('version = "1.2.3"', 'version = "1.2"'),
        ('minimum_version = "17.0"', 'minimum_version = "seventeen"'),
        ('output = "dist"', 'output = "../outside"'),
        ('output = "dist"', 'output = "C:\\\\absolute"'),
        ('directory = "Resources"', 'directory = "..\\\\outside"'),
        ('configuration = "release"', 'configuration = "fast"'),
        ('platform = "ios"', 'platform = "android"'),
        ('enabled = ["swift", "c", "cpp", "objc"]', 'enabled = ["swift", "swift"]'),
    ],
)
def test_invalid_values_are_rejected(tmp_path: Path, replacement: str) -> None:
    old, new = replacement
    text = VALID_CONFIG.replace(old, new)
    path = write_config(tmp_path, text)

    with pytest.raises(ConfigError):
        load_config(path)


def test_unknown_keys_are_rejected(tmp_path: Path) -> None:
    text = VALID_CONFIG + "\nunknown_key = true\n"
    path = write_config(tmp_path, text)

    with pytest.raises(ConfigError):
        load_config(path)


def test_invalid_toml_reports_config_error(tmp_path: Path) -> None:
    path = write_config(tmp_path, "[project\nname =")
    with pytest.raises(ConfigError):
        load_config(path)


def test_find_project_root_walks_up(tmp_path: Path) -> None:
    write_config(tmp_path, VALID_CONFIG)
    nested = tmp_path / "a" / "b" / "c"
    nested.mkdir(parents=True)

    assert find_project_root(nested) == tmp_path.resolve()


def test_load_project_returns_root_and_config(tmp_path: Path) -> None:
    write_config(tmp_path, VALID_CONFIG)
    nested = tmp_path / "nested"
    nested.mkdir()

    project = load_project(nested)

    assert project.root == tmp_path.resolve()
    assert project.config.project.name == "MyApp"
    assert project.config_path == tmp_path.resolve() / CONFIG_FILENAME


def test_load_project_missing_raises(tmp_path: Path) -> None:
    with pytest.raises(ProjectNotFoundError):
        load_project(tmp_path)


def test_project_config_model_can_be_constructed() -> None:
    config = ProjectConfig.model_validate(
        {
            "project": {"name": "X", "bundle_id": "com.example.x"},
        }
    )
    assert config.project.name == "X"


LINKER_CONFIG = """\
[project]
name = "Linked"
bundle_id = "com.example.linked"

[linker]
frameworks = ["UIKit", "Foundation.framework"]
libraries = ["z", "libsqlite3.tbd", "c++"]
framework_search_paths = ["Frameworks"]
library_search_paths = ["Libs", "Vendor/Libs"]
"""


def test_linker_config_is_normalised(tmp_path: Path) -> None:
    config = load_config(write_config(tmp_path, LINKER_CONFIG))

    assert config.linker.frameworks == ["UIKit", "Foundation"]
    assert config.linker.libraries == ["z", "sqlite3", "c++"]
    assert config.linker.framework_search_paths == ["Frameworks"]
    assert config.linker.library_search_paths == ["Libs", "Vendor/Libs"]


@pytest.mark.parametrize(
    "linker_block",
    [
        '[linker]\nframeworks = ["UIKit", "uikit"]\n',
        '[linker]\nlibraries = ["z", "Z"]\n',
        '[linker]\nframeworks = ["../UIKit"]\n',
        '[linker]\nlibraries = ["-Wl,-rpath"]\n',
        '[linker]\nframeworks = [""]\n',
        '[linker]\nframework_search_paths = ["../Frameworks"]\n',
        '[linker]\nlibrary_search_paths = ["C:\\\\Libs"]\n',
        '[linker]\nlibrary_search_paths = ["."]\n',
    ],
)
def test_linker_config_rejects_invalid_values(tmp_path: Path, linker_block: str) -> None:
    text = LINKER_CONFIG.split("[linker]")[0] + linker_block

    with pytest.raises(ConfigError):
        load_config(write_config(tmp_path, text))


def test_linker_config_rejects_unknown_keys(tmp_path: Path) -> None:
    text = LINKER_CONFIG + 'flags = ["-ObjC"]\n'

    with pytest.raises(ConfigError):
        load_config(write_config(tmp_path, text))
