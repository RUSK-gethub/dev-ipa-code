from __future__ import annotations

import pytest
from dsap.compilers import (
    CompileContext,
    get_adapter,
    get_adapters,
)
from dsap.core.errors import NotImplementedFeatureError


def test_registry_contains_all_planned_adapters() -> None:
    adapters = get_adapters()
    assert [adapter.adapter_id for adapter in adapters] == [
        "c",
        "cpp",
        "objc",
        "swift",
        "rust",
    ]


def test_unknown_adapter_returns_none() -> None:
    assert get_adapter("csharp") is None


def test_capabilities_do_not_claim_ios_support() -> None:
    for adapter in get_adapters():
        capabilities = adapter.get_capabilities()
        assert capabilities.ios_ready is False
        assert "compilation" in capabilities.unsupported_features
        assert capabilities.languages


def test_missing_executable_is_reported(monkeypatch) -> None:
    monkeypatch.setattr("dsap.compilers.base.shutil.which", lambda _name: None)
    adapter = get_adapter("c")
    assert adapter is not None
    assert adapter.detect() is False
    assert adapter.get_version() is None
    issues = adapter.validate_environment()
    assert issues
    assert "not found" in issues[0]


def test_compile_is_not_implemented(tmp_path) -> None:
    adapter = get_adapter("c")
    assert adapter is not None
    context = CompileContext(
        sources=(tmp_path / "main.c",),
        output_directory=tmp_path / "build",
        target="ios17",
        configuration="release",
    )

    with pytest.raises(NotImplementedFeatureError):
        adapter.compile(context)
