## Summary

Describe the change and the problem it solves.

## Status

- [ ] Implemented
- [ ] Tested (normal and error paths)
- [ ] Documentation updated
- [ ] Changelog updated
- [ ] Release/checksum and GitHub-link impact considered
- [ ] No tag or release was published without human review
- [ ] Not claiming unimplemented features as complete

## Verification

```powershell
python -m ruff check .
python -m ruff format --check .
python -m mypy
python scripts/check_license_ledger.py
python scripts/check_github_links.py
python -m pytest
```

## AI involvement

Describe how AI was used (design, implementation, tests, docs, review) and what
was verified by a human.

## Licensing

- [ ] No dependency or copied code was added without a license record
- [ ] Third-party notices were updated if needed
- [ ] No secrets, certificates, or provisioning profiles are included

## Notes and limitations

List known limitations, follow-up work, or Windows/Apple toolchain constraints.
