# Example Hello Extension

A minimal Phase 10 extension. It declares only the `ui` permission and sends one
message to the GUI status bar when activated.

```powershell
dsap extensions install extensions\example-hello
dsap extensions enable example.hello
```

Extensions are disabled after installation. The example is loaded in-process
with the same API guards as any other extension; it is not a sandbox example.
