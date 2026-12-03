# Handoff

## v0.3.2 development

- Continue from the [current Project Status](../../PROJECT_STATUS.md#v032-development--2026-12-04). The RF Steam pair passed on [run 47199017648](https://github.com/LSJOP/Proton-FX/actions/runs/47199017648). It still needs a deployable RF build and official validation. Use the existing `rf-steam` workflow option and preserve the playable RF binary.
- Reuse the checksummed Wine timed-wait candidate and corresponding source from run 47185824435. The candidate passed EAC, bridge and normal exit in DEV. The existing Compatible control stalled in the ship sequence. Use a playable control at the same VM configuration before attributing the bridge numbers to Wine. Standalone data are under `.local/evidence/v032-render-pair` and game evidence is under `.local/evidence/v032-game`.
- Build the experimental DXMT terminal-status patch against the pinned FX recipe and validate it in a real rendering run before integration. A profiled game bridge run remains open for Wine Server IPC.

## v0.3.1 Stable

- Released from `5beab8e`. Continue on the existing `dev/core` worktree. The standalone Compatible tool and the HD2 launcher share the signed installer contract and keep their FX runtimes isolated.
- Anonymous release verification, 53 component entries on bound DEV and rollback to v0.3.0 are recorded in [Project Status](../../PROJECT_STATUS.md#v031-stable--2026-12-03).
- Keep the experimental Wine Server view index out of the default build. If the exit stall recurs, capture the scoped [wait-state evidence](../testing/acceptance.md#wine-server-exit-stall-follow-up) before changing the runtime.

The [FX runtime isolation audit](../environment/isolation.md) records the HD2 and Proton paths, component readback and remaining checks. Keep the host-specific handoff and rollback receipt local. Use HD2FXNative for the production migration acceptance and Proton-FX for the DEV Native and Compatible experiments.

## Phase 01 archive

The verified v001 archive contains 47 files including its checksum manifest. Its SHA-256 is `577dccc1288c35728b61d3343124fb2689358643f50fd240d61f489d164446e9`. The local checkout keeps the original archive and its extracted contents in ignored .local/handoff storage. Start with CODEX_BOOTSTRAP.md and EVIDENCE_INDEX.md in that copy.

The Git review admitted original summaries and public upstream locks. Raw reports, screenshots, local paths and third-party research artifacts stay in the local archive pending file-level redistribution review.

The loose source directory had a Finder metadata file outside the archive. All 47 archive members match the loose handoff contents byte for byte. The archive is the canonical copy for strict coverage checks.
