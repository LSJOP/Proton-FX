# Handoff

## v0.3.2 Stable and graphics development

- Continue from the [current Project Status](../../PROJECT_STATUS.md#v032-stable-and-graphics-development--2026-12-04). v0.3.2 shipped from `477a90f` with the exact Wine timed-wait module that passed official EAC, bridge and normal exit in DEV. The signed public installer and corresponding source passed anonymous verification. The control stalled in the ship sequence. Obtain a paired control at the same VM configuration before attributing the bridge results to Wine.
- The RF Steam pair passed on [run 47199017648](https://github.com/LSJOP/Proton-FX/actions/runs/47199017648). Continue deployment and official compatibility testing separately, preserving the playable RF binary. Standalone data are under `.local/evidence/v032-render-pair` and game evidence is under `.local/evidence/v032-game`.
- Reuse the checksummed experimental DXMT compatible payload under `.local/artifacts/dxmt-compatible-terminal`. Deploy to a cloned tool with a fresh probe prefix, verify loaded DLLs and capture paired rendering and diagnostics. Keep the scalar-reply WineMetal patch independent until its Linux client has DEV evidence.

## v0.3.1 Stable

- Released from `5beab8e`. Continue on the existing `dev/core` worktree. The standalone Compatible tool and the HD2 launcher share the signed installer contract and keep their FX runtimes isolated.
- Anonymous release verification, 53 component entries on bound DEV and rollback to v0.3.0 are recorded in [Project Status](../../PROJECT_STATUS.md#v031-stable--2026-12-03).
- Keep the experimental Wine Server view index out of the default build. If the exit stall recurs, capture the scoped [wait-state evidence](../testing/acceptance.md#wine-server-exit-stall-follow-up) before changing the runtime.

The [FX runtime isolation audit](../environment/isolation.md) records the HD2 and Proton paths, component readback and remaining checks. Keep the host-specific handoff and rollback receipt local. Use HD2FXNative for the production migration acceptance and Proton-FX for the DEV Native and Compatible experiments.

## Phase 01 archive

The verified v001 archive contains 47 files including its checksum manifest. Its SHA-256 is `577dccc1288c35728b61d3343124fb2689358643f50fd240d61f489d164446e9`. The local checkout keeps the original archive and its extracted contents in ignored .local/handoff storage. Start with CODEX_BOOTSTRAP.md and EVIDENCE_INDEX.md in that copy.

The Git review admitted original summaries and public upstream locks. Raw reports, screenshots, local paths and third-party research artifacts stay in the local archive pending file-level redistribution review.

The loose source directory had a Finder metadata file outside the archive. All 47 archive members match the loose handoff contents byte for byte. The archive is the canonical copy for strict coverage checks.
