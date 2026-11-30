# Project-local storage

| Directory | Use |
| --- | --- |
| .local/environments/BASELINE | Offline immutable historical DX11 clone |
| .local/environments/DEV-NATIVE | FX app and writable DEV image, initially retaining the historical Steam and Proton-JE state |
| .local/environments/DEV-LEGACY | Reserved existing FX copy; no VM image |
| .local/build, .local/upstream, .local/cache, .local/artifacts | Isolated toolchains, source, cache and outputs |
| .local/evidence | Private disk binding and run evidence |
| .local/handoff | Phase 01 originals |

Keep source and clone receipts private. Log neither Steam credentials nor account identifiers. Leave historical HD2 and production storage in place. Restore only to a fresh DEV path or preserve the previous DEV under a distinct path. Recheck locks, identities and isolation with the replacement before re-enabling launch. Use strict APFS clonefile instead of a copy command that silently falls back to eager copying.
