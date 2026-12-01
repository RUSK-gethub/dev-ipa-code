"""Environment diagnostics and report assembly."""

from __future__ import annotations

from dsap.diagnostics.environment import CheckResult, collect_checks, summarise
from dsap.diagnostics.report import build_report

__all__ = ["CheckResult", "build_report", "collect_checks", "summarise"]
