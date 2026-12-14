"""Linker Manager: collect objects, validate inputs, plan, and execute."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from dsap import __version__
from dsap.build.models import BuildDiagnostic, CompilationResult, ProjectAnalysis
from dsap.compilers.toolchain import apple_target_triple, sanitize_identifier
from dsap.core.errors import DsapError
from dsap.linker.adapter import LinkerAdapter
from dsap.linker.collector import ObjectFileCollector
from dsap.linker.dependencies import resolve_link_dependencies
from dsap.linker.models import (
    LinkContext,
    LinkPlan,
    LinkPlanStatus,
    LinkResult,
)
from dsap.linker.registry import get_linker_adapters, select_linker_adapter
from dsap.linker.stub import StubLinkerAdapter
from dsap.sdk import AppleToolchainStatus, StubToolchain, detect_apple_toolchain


class LinkerManager:
    """Build a link plan without executing it, then execute on explicit request."""

    def __init__(
        self,
        analysis: ProjectAnalysis,
        *,
        adapters: Sequence[LinkerAdapter] | None = None,
        sdk_status: AppleToolchainStatus | None = None,
        stub_toolchain: StubToolchain | None = None,
    ) -> None:
        self.analysis = analysis
        self._adapters = tuple(adapters) if adapters is not None else get_linker_adapters()
        self._sdk_status = sdk_status
        self._stub_toolchain = stub_toolchain

    def _sdk(self) -> AppleToolchainStatus:
        if self._sdk_status is None:
            self._sdk_status = detect_apple_toolchain()
        return self._sdk_status

    def _output_path(self, executable_name: str) -> Path:
        return (
            self.analysis.project.root
            / "build"
            / "link"
            / self.analysis.configuration
            / executable_name
        )

    def plan(self, compilations: Sequence[CompilationResult]) -> LinkPlan:
        """Create a link plan.  This method never starts a linker process."""

        collection = ObjectFileCollector(self.analysis.project.root).collect(compilations)
        diagnostics: list[BuildDiagnostic] = list(collection.diagnostics)
        config = self.analysis.project.config
        sdk_path = self._sdk().sdk_directory
        dependencies, dependency_diagnostics = resolve_link_dependencies(
            self.analysis.project.root,
            config.linker,
            sdk_path=sdk_path,
        )
        diagnostics.extend(dependency_diagnostics)

        languages = collection.languages
        use_stub = self._stub_toolchain is not None and sdk_path is None
        available_adapters = (
            (StubLinkerAdapter(),) if use_stub else self._adapters
        )
        adapter = select_linker_adapter(languages, available_adapters)
        target_triple = apple_target_triple(self.analysis.target.version)
        executable_name = sanitize_identifier(config.project.name)
        output_path = self._output_path(executable_name)
        context = LinkContext(
            objects=tuple(item.path for item in collection.objects),
            output_path=output_path,
            target=self.analysis.target.raw,
            target_triple=target_triple,
            configuration=self.analysis.configuration,
            sdk_path=sdk_path,
            project_root=self.analysis.project.root,
            project_name=config.project.name,
            executable_name=executable_name,
            frameworks=tuple(config.linker.frameworks),
            libraries=tuple(config.linker.libraries),
            framework_search_paths=tuple(
                self.analysis.project.root / value for value in config.linker.framework_search_paths
            ),
            library_search_paths=tuple(
                self.analysis.project.root / value for value in config.linker.library_search_paths
            ),
            stub_mode=use_stub,
            stub_libraries=(
                self._stub_toolchain.libraries if self._stub_toolchain is not None else ()
            ),
        )

        command: tuple[str, ...] = ()
        executable: str | None = None
        if adapter is None:
            if "rust" in languages:
                diagnostics.append(
                    BuildDiagnostic(
                        severity="warning",
                        code="link.rust-unsupported",
                        message=(
                            "Rust object files were produced, but Rust executable linking "
                            f"is not implemented in v{__version__}."
                        ),
                        hint=(
                            "Rust object compilation remains supported. Do not expect a "
                            "Rust app bundle from this phase."
                        ),
                        stage="link",
                    )
                )
            elif collection.objects:
                diagnostics.append(
                    BuildDiagnostic(
                        severity="error",
                        code="link.adapter-missing",
                        message=(
                            "No linker adapter is available for the collected object "
                            f"languages: {', '.join(languages) or 'unknown'}."
                        ),
                        hint="Add a supported linker adapter or use a supported language mix.",
                        stage="link",
                    )
                )
        else:
            executable = str(adapter.executable_path) if adapter.executable_path else None
            compatibility = adapter.target_compatibility_issue()
            if compatibility is not None:
                diagnostics.append(
                    BuildDiagnostic(
                        severity="error",
                        code="link.linker-unsupported",
                        message=compatibility,
                        hint=adapter.help_hint,
                        stage="link",
                    )
                )
            elif executable is None:
                diagnostics.append(
                    BuildDiagnostic(
                        severity="warning",
                        code="link.linker-missing",
                        message=(
                            f"{adapter.display_name} was not found "
                            f"(looked for: {', '.join(adapter.executable_names)})."
                        ),
                        hint=adapter.help_hint,
                        stage="link",
                    )
                )
            elif sdk_path is None and not use_stub:
                diagnostics.append(
                    BuildDiagnostic(
                        severity="warning",
                        code="link.sdk-missing",
                        message="Linking requires an iPhoneOS SDK directory.",
                        hint=(
                            "Set SDKROOT to an iPhoneOS SDK or install Apple command-line "
                            "tools. Compilation may have succeeded, but no executable is "
                            "claimed."
                        ),
                        stage="link",
                    )
                )
            else:
                issues = adapter.validate_environment(context)
                if issues:
                    diagnostics.append(
                        BuildDiagnostic(
                            severity="error",
                            code="link.environment-blocked",
                            message="; ".join(issues),
                            hint=adapter.help_hint,
                            stage="link",
                        )
                    )
                else:
                    try:
                        invocation = adapter.plan_invocation(context)
                    except DsapError as exc:
                        diagnostics.append(
                            BuildDiagnostic(
                                severity="error",
                                code="link.plan-failed",
                                message=exc.message,
                                hint=exc.hint,
                                stage="link",
                            )
                        )
                    except (OSError, ValueError) as exc:
                        diagnostics.append(
                            BuildDiagnostic(
                                severity="error",
                                code="link.plan-failed",
                                message=f"Could not prepare linker command: {exc}",
                                hint="Review the linker settings in dsap.toml.",
                                stage="link",
                            )
                        )
                    else:
                        command = invocation.command

        has_errors = any(item.severity == "error" for item in diagnostics)
        status: LinkPlanStatus = "ready" if command and not has_errors else "blocked"
        return LinkPlan(
            adapter_id=adapter.adapter_id if adapter is not None else None,
            adapter_name=adapter.display_name if adapter is not None else None,
            executable=executable,
            status=status,
            target_triple=target_triple,
            output_path=output_path,
            objects=collection.objects,
            frameworks=tuple(config.linker.frameworks),
            libraries=tuple(config.linker.libraries),
            dependencies=dependencies,
            command=command,
            diagnostics=tuple(diagnostics),
            context=context if adapter is not None else None,
        )

    def execute(self, plan: LinkPlan) -> LinkResult:
        """Execute a ready plan.  Blocked or incomplete plans are never run."""

        if plan.status != "ready" or plan.context is None or plan.adapter_id is None:
            return LinkResult(
                adapter_id=plan.adapter_id,
                status="skipped",
                output_path=plan.output_path,
                error="Link plan is not ready; no linker process was started.",
            )

        adapter = next(
            (item for item in self._adapters if item.adapter_id == plan.adapter_id),
            None,
        )
        if adapter is None and plan.adapter_id == StubLinkerAdapter.adapter_id:
            adapter = StubLinkerAdapter()
        if adapter is None:
            return LinkResult(
                adapter_id=plan.adapter_id,
                status="failed",
                output_path=plan.output_path,
                error=f"Linker adapter '{plan.adapter_id}' is not registered.",
            )

        return adapter.link(plan.context)
