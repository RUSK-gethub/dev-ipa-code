# Extensions

The extension runtime is planned for Phase 10. No extension is loaded or
executed in v0.2.

Planned layout:

```text
extensions/
    api/
    loader/
    manager/
    builtin/
```

Planned security requirements are documented in
`docs/extension-security.md`. Untrusted extensions must not run automatically,
and permissions must be explicit.
