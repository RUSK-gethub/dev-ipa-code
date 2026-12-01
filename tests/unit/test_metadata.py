from __future__ import annotations

import dsap


def test_version_is_semver() -> None:
    parts = dsap.__version__.split(".")
    assert len(parts) == 3
    assert all(part.isdigit() for part in parts)


def test_public_project_references() -> None:
    assert dsap.__github_display_name__ == "RUSK"
    assert dsap.__repository_owner__ == "RUSK-gethub"
    assert dsap.__repository_name__ == "dev-ipa-code"
    assert dsap.__repository_url__ == "https://github.com/RUSK-gethub/dev-ipa-code"
    assert dsap.__readme_url__ == "https://github.com/RUSK-gethub/dev-ipa-code/blob/main/README.md"
    assert dsap.__license_id__ == "GPL-3.0-only"
    assert dsap.__cli_name__ == "dsap"
    assert dsap.__executable_name__ == "dsap.exe"
