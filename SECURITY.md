# Security Policy

## Supported versions

The currently supported public release is v0.13.0. The v0.14.0 development
line is not published yet, and local v0.14.0 builds are not public releases.

## Reporting a vulnerability

Please do not open a public issue for a suspected vulnerability. Use the
repository's private security reporting flow:

- https://github.com/RUSK-gethub/dev-ipa-code/security

If private advisories are unavailable, open an issue that describes the impact
without including credentials, personal data, or a working exploit, and request
a private channel.

## Scope

Relevant areas include:

- `dsap.toml` parsing and validation
- path traversal and unsafe filesystem cleanup
- external-process invocation and argument handling
- extension loading, permission checks, and archive extraction
- structural inspection of untrusted IPA archives (does not verify signatures)
- release checksum generation, draft release automation, and CI artifact handling

## Boundaries

- Dev ipa code does not bypass Apple code signing, sandboxing, notarization, or
  device installation controls.
- A matching SHA-1 or SHA-256 checksum proves file integrity only; it does not
  prove that a download came from an authentic source.
- Extension permission checks protect the `ExtensionContext` API only. Enabled
  extensions run in the same Python process with the user's privileges and can
  use the standard library directly. This is not an OS sandbox, and it is not
  claimed to make untrusted code safe.
- The project does not promise that an IPA produced on Windows is installable or
  executable on a normal iPhone.
- The draft release workflow runs in GitHub Actions with repository write
  permission only to create the draft. A human must review and publish it. No
  signing keys or Apple credentials belong in the repository or workflow logs.

## Handling secrets

Never include Apple certificates, provisioning profiles, private keys,
passwords, or tokens in issues, pull requests, logs, or test fixtures.
