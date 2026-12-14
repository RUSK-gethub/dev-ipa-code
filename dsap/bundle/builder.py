"""App Bundle Builder: generate Info.plist and assemble a .app directory."""

from __future__ import annotations

import shutil
from pathlib import Path

from dsap.build.models import BuildDiagnostic, ProjectAnalysis
from dsap.bundle.info_plist import (
    build_info_plist,
    load_info_plist,
    serialise_info_plist,
    validate_info_plist,
)
from dsap.bundle.models import BundlePlan, BundlePlanStatus, BundleResult
from dsap.bundle.resources import copy_resources, plan_resources
from dsap.compilers.toolchain import sanitize_identifier
from dsap.core.errors import DsapError
from dsap.core.fs import is_reparse_point, require_within
from dsap.sdk.stub import launch_screen_storyboard


class AppBundleBuilder:
    """Plan and assemble a basic ``.app`` directory.

    Assembly requires a linked executable.  Planning can be performed before a
    linker is available so Info.plist and resource problems are visible in the
    analysis report without writing a misleading bundle.
    """

    def __init__(self, analysis: ProjectAnalysis) -> None:
        self.analysis = analysis
        self.project_root = analysis.project.root
        self.config = analysis.project.config
        self.executable_name = sanitize_identifier(self.config.project.name)

    def _bundle_path(self) -> Path:
        return (
            self.project_root
            / "build"
            / "app"
            / self.analysis.configuration
            / f"{self.executable_name}.app"
        )

    def plan(self, *, executable_path: Path | None = None) -> BundlePlan:
        """Validate generated metadata and resources without writing the bundle."""

        bundle_path = self._bundle_path()
        info_plist = build_info_plist(
            self.config,
            self.analysis.target,
            executable_name=self.executable_name,
        )
        diagnostics: list[BuildDiagnostic] = list(
            validate_info_plist(
                info_plist,
                expected_bundle_id=self.config.project.bundle_id,
                expected_version=self.config.project.version,
                expected_minimum_version=self.analysis.target.version,
                expected_executable=self.executable_name,
            )
        )
        resources = plan_resources(self.project_root / self.config.resources.directory)
        diagnostics.extend(resources.diagnostics)

        executable: Path | None = None
        if executable_path is not None:
            try:
                candidate = executable_path.resolve()
            except OSError:
                candidate = executable_path.absolute()
            if not candidate.is_file():
                diagnostics.append(
                    BuildDiagnostic(
                        severity="error",
                        code="bundle.executable-missing",
                        message=f"Linked executable not found: {executable_path}",
                        hint="Link the project successfully before assembling the app bundle.",
                        stage="bundle",
                    )
                )
            elif candidate.stat().st_size <= 0:
                diagnostics.append(
                    BuildDiagnostic(
                        severity="error",
                        code="bundle.executable-empty",
                        message=f"Linked executable is empty: {executable_path}",
                        hint="Re-run linking and inspect the linker output.",
                        stage="bundle",
                    )
                )
            else:
                executable = candidate

        errors = any(item.severity == "error" for item in diagnostics)
        status: BundlePlanStatus
        if errors:
            status = "blocked"
        elif executable is None:
            status = "planned"
        else:
            status = "ready"

        return BundlePlan(
            status=status,
            bundle_path=bundle_path,
            executable_name=self.executable_name,
            executable_path=executable,
            info_plist=info_plist,
            resources=resources,
            diagnostics=tuple(diagnostics),
        )

    def assemble(self, plan: BundlePlan) -> BundleResult:
        """Write the app bundle from a ready plan and verify its basic layout."""

        if plan.errors:
            return BundleResult(
                status="failed",
                bundle_path=plan.bundle_path,
                info_plist_path=plan.info_plist_path,
                executable_path=plan.executable_path,
                resource_count=plan.resources.file_count,
                error="App bundle plan has validation errors; nothing was assembled.",
            )
        if plan.executable_path is None:
            return BundleResult(
                status="failed",
                bundle_path=plan.bundle_path,
                info_plist_path=plan.info_plist_path,
                resource_count=plan.resources.file_count,
                error=(
                    "A linked executable is required before an app bundle can be assembled. "
                    "No bundle was created."
                ),
            )

        try:
            bundle_path = require_within(
                plan.bundle_path,
                self.project_root,
                label="app bundle",
            )
        except DsapError as exc:
            return BundleResult(
                status="failed",
                bundle_path=plan.bundle_path,
                info_plist_path=plan.info_plist_path,
                resource_count=plan.resources.file_count,
                error=exc.message,
            )

        if is_reparse_point(bundle_path):
            return BundleResult(
                status="failed",
                bundle_path=bundle_path,
                info_plist_path=plan.info_plist_path,
                resource_count=plan.resources.file_count,
                error=f"Refusing to replace a reparse point at {bundle_path}",
            )

        diagnostics: list[BuildDiagnostic] = []
        try:
            if bundle_path.exists():
                if not bundle_path.is_dir():
                    return BundleResult(
                        status="failed",
                        bundle_path=bundle_path,
                        info_plist_path=plan.info_plist_path,
                        resource_count=plan.resources.file_count,
                        error=f"App bundle path exists and is not a directory: {bundle_path}",
                    )
                shutil.rmtree(bundle_path)
            bundle_path.mkdir(parents=True, exist_ok=False)

            bundled_executable = bundle_path / plan.executable_name
            shutil.copy2(plan.executable_path, bundled_executable)
            info_plist_path = bundle_path / "Info.plist"
            info_plist_path.write_bytes(serialise_info_plist(plan.info_plist))
            (bundle_path / "PkgInfo").write_bytes(b"APPL????")
            (bundle_path / "LaunchScreen.storyboard").write_text(
                launch_screen_storyboard(),
                encoding="utf-8",
                newline="\n",
            )
        except OSError as exc:
            return BundleResult(
                status="failed",
                bundle_path=bundle_path,
                info_plist_path=bundle_path / "Info.plist",
                executable_path=plan.executable_path,
                resource_count=plan.resources.file_count,
                error=f"Could not assemble app bundle: {exc}",
            )

        diagnostics.extend(copy_resources(plan.resources, bundle_path))

        try:
            written_plist = load_info_plist(info_plist_path)
            diagnostics.extend(
                validate_info_plist(
                    written_plist,
                    expected_bundle_id=self.config.project.bundle_id,
                    expected_version=self.config.project.version,
                    expected_minimum_version=self.analysis.target.version,
                    expected_executable=self.executable_name,
                )
            )
        except DsapError as exc:
            diagnostics.append(
                BuildDiagnostic(
                    severity="error",
                    code="bundle.info-plist-invalid",
                    message=exc.message,
                    hint=exc.hint,
                    stage="bundle",
                )
            )

        bundled_executable = bundle_path / plan.executable_name
        if not bundled_executable.is_file() or bundled_executable.stat().st_size <= 0:
            diagnostics.append(
                BuildDiagnostic(
                    severity="error",
                    code="bundle.executable-missing",
                    message=f"Assembled app bundle has no executable: {bundled_executable}",
                    hint="Linking or copying failed. Inspect the bundle and retry.",
                    stage="bundle",
                )
            )

        for entry in plan.resources.entries:
            destination = bundle_path / entry.destination
            if not destination.is_file() or destination.stat().st_size != entry.size:
                diagnostics.append(
                    BuildDiagnostic(
                        severity="error",
                        code="bundle.resource-missing",
                        message=f"Resource was not assembled correctly: {destination}",
                        hint="The source may have changed during the build. Retry.",
                        stage="bundle",
                    )
                )

        if not (bundle_path / "PkgInfo").is_file():
            diagnostics.append(
                BuildDiagnostic(
                    severity="error",
                    code="bundle.pkginfo-missing",
                    message="Assembled app bundle has no PkgInfo file.",
                    hint="This is an internal consistency error; report it as a bug.",
                    stage="bundle",
                )
            )

        launch_screen_name = plan.info_plist.get("UILaunchStoryboardName")
        if isinstance(launch_screen_name, str):
            launch_path = bundle_path / f"{launch_screen_name}.storyboard"
            if not launch_path.is_file() or launch_path.stat().st_size <= 0:
                diagnostics.append(
                    BuildDiagnostic(
                        severity="error",
                        code="bundle.launch-screen-missing",
                        message=(
                            "Info.plist references UILaunchStoryboardName "
                            f"{launch_screen_name!r}, but {launch_path.name} is missing."
                        ),
                        hint="Re-run bundle assembly so the generated storyboard is written.",
                        stage="bundle",
                    )
                )

        errors = tuple(item for item in diagnostics if item.severity == "error")
        if errors:
            return BundleResult(
                status="failed",
                bundle_path=bundle_path,
                info_plist_path=info_plist_path,
                executable_path=bundled_executable,
                resource_count=plan.resources.file_count,
                diagnostics=tuple(diagnostics),
                error=f"App bundle validation failed with {len(errors)} error(s).",
            )

        return BundleResult(
            status="ok",
            bundle_path=bundle_path,
            info_plist_path=info_plist_path,
            executable_path=bundled_executable,
            resource_count=plan.resources.file_count,
            diagnostics=tuple(diagnostics),
        )
