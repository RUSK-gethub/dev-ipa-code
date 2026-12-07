from __future__ import annotations

import json
import zipfile
from pathlib import Path

from dsap.cli.main import main

_PASSIVE_MAIN = "def activate(context):\n    pass\n"


def _json_output(capsys) -> dict[str, object]:
    return json.loads(capsys.readouterr().out)


def test_list_with_no_extensions_uses_the_configured_root(tmp_path: Path, capsys) -> None:
    root = tmp_path / "extensions"

    assert main(["extensions", "list", "--root", str(root), "--json"]) == 0

    payload = _json_output(capsys)
    assert payload["root"] == str(root.resolve())
    assert payload["extensions"] == []


def test_extension_lifecycle_through_the_cli(
    tmp_path: Path,
    extension_factory,
    capsys,
) -> None:
    root = tmp_path / "installed"
    source = extension_factory(main_source=_PASSIVE_MAIN)

    assert main(["extensions", "install", str(source), "--root", str(root)]) == 0
    output = capsys.readouterr().out
    assert "Installed example.hello 1.0.0 (disabled)" in output

    assert main(["extensions", "enable", "example.hello", "--root", str(root)]) == 0
    assert "Enabled example.hello" in capsys.readouterr().out

    assert main(["extensions", "list", "--root", str(root), "--json"]) == 0
    payload = _json_output(capsys)
    extensions = payload["extensions"]
    assert isinstance(extensions, list)
    assert extensions[0]["id"] == "example.hello"
    assert extensions[0]["status"] == "enabled"
    # The CLI enable command loaded the extension in its own process; a later
    # list call validates the persisted enabled state without importing code.
    assert extensions[0]["loaded"] is False
    assert extensions[0]["permissions_description"] == "none"

    assert main(["extensions", "disable", "example.hello", "--root", str(root)]) == 0
    assert "Disabled example.hello" in capsys.readouterr().out

    assert main(["extensions", "remove", "example.hello", "--root", str(root)]) == 0
    assert "Removed example.hello" in capsys.readouterr().out
    assert not (root / "example.hello").exists()


def test_install_zip_through_the_cli(
    tmp_path: Path,
    extension_factory,
    capsys,
) -> None:
    source = extension_factory(main_source=_PASSIVE_MAIN)
    archive = tmp_path / "example.zip"
    with zipfile.ZipFile(archive, "w") as package:
        for path in sorted(source.rglob("*")):
            if path.is_file():
                package.write(path, path.relative_to(source).as_posix())
    root = tmp_path / "installed"

    assert main(["extensions", "install", str(archive), "--root", str(root)]) == 0

    assert "Installed example.hello" in capsys.readouterr().out
    assert (root / "example.hello" / "main.py").is_file()


def test_enable_failure_returns_exit_code_one(
    tmp_path: Path,
    extension_factory,
    capsys,
) -> None:
    root = tmp_path / "installed"
    source = extension_factory(
        main_source="def activate(context):\n    raise RuntimeError('boom')\n"
    )
    assert main(["extensions", "install", str(source), "--root", str(root)]) == 0
    capsys.readouterr()

    assert main(["extensions", "enable", "example.hello", "--root", str(root)]) == 1

    output = capsys.readouterr()
    assert "Could not enable example.hello" in output.err
    assert "RuntimeError: boom" in output.err


def test_invalid_manifest_install_returns_error(
    tmp_path: Path,
    extension_factory,
    capsys,
) -> None:
    source = extension_factory(manifest_text="{not json")
    root = tmp_path / "installed"

    assert main(["extensions", "install", str(source), "--root", str(root)]) == 1

    output = capsys.readouterr()
    assert "not valid JSON" in output.err
    assert not (root / "example.hello").exists()


def test_missing_extension_returns_error(tmp_path: Path, capsys) -> None:
    root = tmp_path / "installed"

    assert main(["extensions", "enable", "missing.extension", "--root", str(root)]) == 1

    assert "is not installed" in capsys.readouterr().err


def test_duplicate_install_requires_force(
    tmp_path: Path,
    extension_factory,
    capsys,
) -> None:
    root = tmp_path / "installed"
    source = extension_factory(main_source=_PASSIVE_MAIN)
    assert main(["extensions", "install", str(source), "--root", str(root)]) == 0
    capsys.readouterr()

    assert main(["extensions", "install", str(source), "--root", str(root)]) == 1
    assert "already installed" in capsys.readouterr().err

    assert main(["extensions", "install", str(source), "--force", "--root", str(root)]) == 0
    assert "Installed example.hello" in capsys.readouterr().out


def test_invalid_manifest_is_listed_as_an_error(
    tmp_path: Path,
    capsys,
) -> None:
    root = tmp_path / "installed"
    broken = root / "broken"
    broken.mkdir(parents=True)
    (broken / "extension.json").write_text("{not json", encoding="utf-8")

    assert main(["extensions", "list", "--root", str(root), "--json"]) == 0

    payload = _json_output(capsys)
    extensions = payload["extensions"]
    assert isinstance(extensions, list)
    assert extensions[0]["id"] == "broken"
    assert extensions[0]["status"] == "error"
    assert "not valid JSON" in (extensions[0]["error"] or "")


def test_list_refuses_an_extensions_root_that_is_a_file(
    tmp_path: Path,
    capsys,
) -> None:
    root = tmp_path / "not-a-directory"
    root.write_text("data", encoding="utf-8")

    assert main(["extensions", "list", "--root", str(root)]) == 1

    assert "not a directory" in capsys.readouterr().err


def test_list_human_output_reports_status_and_errors(
    tmp_path: Path,
    extension_factory,
    capsys,
) -> None:
    root = tmp_path / "installed"
    source = extension_factory(
        {"id": "example.hello", "name": "Example Hello"},
        main_source=_PASSIVE_MAIN,
    )
    assert main(["extensions", "install", str(source), "--root", str(root)]) == 0
    broken = root / "broken"
    broken.mkdir()
    (broken / "extension.json").write_text("{not json", encoding="utf-8")
    capsys.readouterr()

    assert main(["extensions", "list", "--root", str(root)]) == 0

    output = capsys.readouterr()
    assert "Extensions" in output.out
    assert "example.hello" in output.out
    assert "disabled" in output.out
    assert "broken" in output.out
    assert "not valid JSON" in output.out
