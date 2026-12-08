"""Check that project GitHub links match the canonical repository metadata.

The check is offline.  It validates the links stored in ``dsap``, project
metadata, key documentation files, and the scanned documentation tree.  It does
not prove that a GitHub page or release exists.
"""

from __future__ import annotations

import re
import sys
from collections.abc import Iterator
from pathlib import Path

import dsap

CANONICAL_OWNER = "RUSK-gethub"
CANONICAL_REPOSITORY = "dev-ipa-code"
REPOSITORY_URL = f"https://github.com/{CANONICAL_OWNER}/{CANONICAL_REPOSITORY}"
README_URL = f"{REPOSITORY_URL}/blob/main/README.md"
ISSUES_URL = f"{REPOSITORY_URL}/issues"
SECURITY_URL = f"{REPOSITORY_URL}/security"

_PROJECT_URL = re.compile(
    r"https?://(?:www\.)?github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)",
    re.IGNORECASE,
)
_TEXT_SUFFIXES = {".in", ".md", ".py", ".toml", ".txt", ".yaml", ".yml"}
_SKIP_DIRECTORIES = {
    ".git",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".venv",
    "build",
    "dist",
    "node_modules",
    "release",
    "THIRD_PARTY_LICENSES",
}
_SKIP_FILES = {"About.txt", "opencode.json"}
_SCAN_FILES = (
    "CHANGELOG.md",
    "CONTRIBUTING.md",
    "README.md",
    "SECURITY.md",
    "THIRD_PARTY_NOTICES.md",
    "pyproject.toml",
)
_SCAN_DIRECTORIES = (".github", "docs", "dsap", "extensions", "ide", "installer", "scripts")


def check_metadata() -> list[str]:
    """Compare the public package metadata with the canonical values."""

    issues: list[str] = []
    expected = {
        "__github_display_name__": "RUSK",
        "__repository_owner__": CANONICAL_OWNER,
        "__repository_name__": CANONICAL_REPOSITORY,
        "__repository_url__": REPOSITORY_URL,
        "__readme_url__": README_URL,
    }
    for attribute, value in expected.items():
        actual = getattr(dsap, attribute, None)
        if actual != value:
            issues.append(f"dsap.{attribute}: expected {value!r}, found {actual!r}")
    return issues


def iter_text_files(root: Path) -> Iterator[Path]:
    """Yield project-owned text files that may contain GitHub links."""

    seen: set[Path] = set()

    for name in _SCAN_FILES:
        path = root / name
        if path.is_file():
            seen.add(path.resolve())
            yield path

    for name in _SCAN_DIRECTORIES:
        directory = root / name
        if not directory.is_dir():
            continue
        for path in sorted(directory.rglob("*"), key=lambda item: item.as_posix().casefold()):
            if not path.is_file() or path.suffix.lower() not in _TEXT_SUFFIXES:
                continue
            if any(part in _SKIP_DIRECTORIES for part in path.relative_to(root).parts):
                continue
            if path.name in _SKIP_FILES:
                continue
            resolved = path.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            yield path


def scan_project_urls(text: str) -> list[tuple[int, str]]:
    """Return line-numbered issues for non-canonical project URLs."""

    issues: list[tuple[int, str]] = []
    for line_number, line in enumerate(text.splitlines(), 1):
        for match in _PROJECT_URL.finditer(line):
            owner = match.group(1)
            repository = match.group(2).rstrip(".,;:)")
            if repository.endswith(".git"):
                repository = repository[:-4]

            if repository.casefold() == CANONICAL_REPOSITORY.casefold():
                if owner != CANONICAL_OWNER:
                    issues.append((line_number, f"non-canonical owner: {match.group(0)}"))
                elif repository != CANONICAL_REPOSITORY:
                    issues.append((line_number, f"non-canonical repository: {match.group(0)}"))
            elif owner == CANONICAL_OWNER and repository.casefold().startswith("dev-ipa"):
                issues.append((line_number, f"non-canonical repository: {match.group(0)}"))
    return issues


def _read_text(path: Path, issues: list[str]) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        issues.append(f"{path}: could not be read ({exc})")
        return None


def check_repository_files(root: Path) -> list[str]:
    """Check required files for canonical repository links."""

    issues: list[str] = []

    pyproject = _read_text(root / "pyproject.toml", issues)
    if pyproject is not None:
        for key, url in (
            ("Homepage", REPOSITORY_URL),
            ("Repository", REPOSITORY_URL),
            ("README", README_URL),
            ("Issues", ISSUES_URL),
        ):
            if f'{key} = "{url}"' not in pyproject:
                issues.append(f"pyproject.toml: {key} URL is missing or not canonical")

    security = _read_text(root / "SECURITY.md", issues)
    if security is not None and SECURITY_URL not in security:
        issues.append("SECURITY.md: canonical security URL is missing")

    installation = _read_text(root / "docs" / "installation.md", issues)
    if installation is not None and f"git clone {REPOSITORY_URL}.git" not in installation:
        issues.append("docs/installation.md: canonical clone URL is missing")

    notices = _read_text(root / "THIRD_PARTY_NOTICES.md", issues)
    if notices is not None and ISSUES_URL not in notices:
        issues.append("THIRD_PARTY_NOTICES.md: canonical issues URL is missing")

    integration = _read_text(root / "docs" / "github-integration.md", issues)
    if integration is not None:
        if REPOSITORY_URL not in integration:
            issues.append("docs/github-integration.md: canonical repository URL is missing")
        if README_URL not in integration:
            issues.append("docs/github-integration.md: canonical README URL is missing")

    return issues


def check_repository(root: Path) -> list[str]:
    """Return all metadata, file, and scanned-link issues."""

    issues = check_metadata()
    issues.extend(check_repository_files(root))

    for path in iter_text_files(root):
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            issues.append(f"{path}: could not be read ({exc})")
            continue
        relative = path.relative_to(root)
        for line_number, message in scan_project_urls(text):
            issues.append(f"{relative}:{line_number}: {message}")

    return issues


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    issues = check_repository(root)
    if issues:
        for issue in issues:
            print(f"[FAIL] {issue}")
        return 1
    print("[OK] GitHub repository links and metadata are consistent")
    return 0


if __name__ == "__main__":
    sys.exit(main())
