from __future__ import annotations

from ide.diagnostics import collect_diagnostics


def test_collect_diagnostics_reports_sources_without_problems(project_factory) -> None:
    project = project_factory(sources={"Sources/main.swift": "print(1)\n"})

    result = collect_diagnostics(project)

    assert result.diagnostics == ()
    assert result.source_count == 1
    assert result.header_count == 0
    assert "0 error(s), 0 warning(s)" in result.summary


def test_collect_diagnostics_reports_missing_sources(project_factory) -> None:
    project = project_factory()

    result = collect_diagnostics(project)

    assert len(result.diagnostics) == 1
    diagnostic = result.diagnostics[0]
    assert diagnostic.severity == "error"
    assert diagnostic.code == "build.no-sources"
    assert diagnostic.stage == "analyze"
    assert result.errors == (diagnostic,)
    assert "1 error(s)" in result.summary
