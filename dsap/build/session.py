"""Shared, Qt-free build execution used by the CLI and the GUI.

The CLI renders a build report after the run; the GUI runs the same service in
a background thread and consumes the progress events.  Neither front end
duplicates project loading, pipeline construction, or stage ordering.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

from dsap.build.pipeline import BuildEventSink, BuildPipeline, BuildRun
from dsap.config import load_project

if TYPE_CHECKING:
    from dsap.compilers import CompilerAdapter
    from dsap.linker import LinkerAdapter
    from dsap.sdk import AppleToolchainStatus


@dataclass(frozen=True, slots=True)
class BuildRequest:
    """Inputs for one analysis or build run.

    ``project_root`` is optional so the CLI can use the current working
    directory.  Tests and the GUI pass an explicit project root.  Adapter and
    SDK overrides exist for deterministic tests; production callers leave them
    unset so the normal component discovery runs.
    """

    project_root: Path | None = None
    analyze_only: bool = False
    target: str | None = None
    configuration: str | None = None
    adapters: tuple[CompilerAdapter, ...] | None = None
    linker_adapters: tuple[LinkerAdapter, ...] | None = None
    sdk_status: AppleToolchainStatus | None = None


class BuildRunner(Protocol):
    """Callable contract shared by the real runner and deterministic tests."""

    def __call__(
        self,
        request: BuildRequest,
        *,
        on_event: BuildEventSink | None = None,
    ) -> BuildRun: ...


def run_build(
    request: BuildRequest,
    *,
    on_event: BuildEventSink | None = None,
) -> BuildRun:
    """Load the requested project and run the shared build pipeline."""

    project = load_project(request.project_root)
    pipeline = BuildPipeline(
        project,
        target_override=request.target,
        configuration_override=request.configuration,
        adapters=request.adapters,
        linker_adapters=request.linker_adapters,
        sdk_status=request.sdk_status,
        event_sink=on_event,
    )
    return pipeline.run(analyze_only=request.analyze_only)


__all__ = ["BuildRequest", "BuildRunner", "run_build"]
