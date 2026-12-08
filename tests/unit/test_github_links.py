from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parents[2]


def _load_script(name: str) -> ModuleType:
    path = ROOT / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


links = _load_script("check_github_links")


def _write(root: Path, relative: str, text: str) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _write_canonical_files(root: Path) -> None:
    _write(
        root,
        "pyproject.toml",
        (
            "[project.urls]\n"
            f'Homepage = "{links.REPOSITORY_URL}"\n'
            f'Repository = "{links.REPOSITORY_URL}"\n'
            f'README = "{links.README_URL}"\n'
            f'Issues = "{links.ISSUES_URL}"\n'
        ),
    )
    _write(root, "SECURITY.md", f"Report privately: {links.SECURITY_URL}\n")
    _write(root, "docs/installation.md", f"git clone {links.REPOSITORY_URL}.git\n")
    _write(root, "THIRD_PARTY_NOTICES.md", f"Report issues at {links.ISSUES_URL}\n")
    _write(
        root,
        "docs/github-integration.md",
        f"{links.REPOSITORY_URL}\n{links.README_URL}\n",
    )


def test_metadata_matches_canonical_values() -> None:
    assert links.check_metadata() == []


def test_scan_project_urls_accepts_canonical_and_third_party_links() -> None:
    text = "\n".join(
        [
            "https://github.com/RUSK-gethub/dev-ipa-code",
            "https://github.com/RUSK-gethub/dev-ipa-code.git",
            "https://github.com/RUSK-gethub/dev-ipa-code/issues",
            "https://github.com/python/cpython",
        ]
    )
    assert links.scan_project_urls(text) == []


def test_scan_project_urls_rejects_wrong_owner() -> None:
    issues = links.scan_project_urls("https://github.com/SomeOwner/dev-ipa-code\n")
    assert len(issues) == 1
    assert issues[0][0] == 1
    assert "owner" in issues[0][1]


def test_scan_project_urls_rejects_wrong_repository() -> None:
    issues = links.scan_project_urls("https://github.com/RUSK-gethub/dev-ipa-cod\n")
    assert len(issues) == 1
    assert "repository" in issues[0][1]


def test_scan_project_urls_rejects_noncanonical_casing() -> None:
    issues = links.scan_project_urls("https://github.com/rusk-gethub/dev-ipa-code\n")
    assert len(issues) == 1
    assert "owner" in issues[0][1]


def test_scan_project_urls_allows_other_repositories_under_the_owner() -> None:
    assert links.scan_project_urls("https://github.com/RUSK-gethub/another-project\n") == []


def test_check_repository_files_accepts_canonical_files(tmp_path: Path) -> None:
    _write_canonical_files(tmp_path)
    assert links.check_repository_files(tmp_path) == []


def test_check_repository_files_rejects_missing_canonical_url(tmp_path: Path) -> None:
    _write_canonical_files(tmp_path)
    (tmp_path / "pyproject.toml").write_text("[project.urls]\n", encoding="utf-8")

    issues = links.check_repository_files(tmp_path)
    assert any("README" in issue for issue in issues)


def test_check_repository_files_reports_missing_files(tmp_path: Path) -> None:
    issues = links.check_repository_files(tmp_path)
    assert len(issues) >= 5
    assert all("could not be read" in issue for issue in issues)


def test_actual_repository_links_are_consistent() -> None:
    assert links.check_repository(ROOT) == []
