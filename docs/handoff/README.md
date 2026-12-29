# Handoff

- [Published Beta.15](fxfg.md#beta15) · launcher `c6f9c25`, build 2026122904, FXFG 0.1.0-beta.5, payload `3ef9ba9`. Preserve the Beta.14 fallback and the failed OFF continuity check for [Beta.16](https://github.com/LSJOP/helldivers2-fx-launcher/blob/9328d0fbe043aca8026bfbf4da6ccf0233efa5db/docs/DEVELOPMENT_TASKS.md#beta16).
- [Published Beta.14](../../PROJECT_STATUS.md#launcher-beta14--fx-1121) · launcher build 2026122903, FXFG 0.1.0-beta.4, inventory `7161dc3`. #320 is retired. Use the [mandatory DEV boundary](../environment/isolation.md#mandatory-dev-boundary) before any cold launch.
- [Published Beta.13 and rollback](../../PROJECT_STATUS.md#launcher-beta13--fx-1121) · launcher `dev/dot` from `d170214`, Proton-FX payload `121401a`, [Beta.12 rollback](../../PROJECT_STATUS.md#launcher-beta12--fx-1121). A3 and A4 remain frozen. See the [Beta acceptance rules](../testing/acceptance.md#fxfg-beta-core-gate).
- [Beta.11 live evidence](../../PROJECT_STATUS.md#beta11--fx-1121--rollback) · rollback launcher `e33e00b` with the Beta.12 payload `3bac7c7`.
- [FXFG host development and historical acceptance](fxfg.md#current-delivery) covers the separate `dev/fxfg` MetalFX branch, evidence and launcher contract.

## v0.3.3 integration

- Start from the [current integration record](../../PROJECT_STATUS.md#v033-integration--2026-12-04). The checked private DEV assembly is `.local/artifacts/v033-renderer-candidate/combined`. It uses the corrected RF from `.local/artifacts/rf-vex-fixed-payload`. The [candidate stager](../../scripts/stage_compatible_candidate.py) verifies the base tool, renderer checksums and RF patch provenance before promoting a private staged copy.
- Once the host is available, verify loaded modules and run the official game on the combined candidate. Use the same VM configuration and bridge scene for the JE, v0.3.2 and candidate captures. Take the performance samples with diagnostic collection off.

- Keep the later graphics experiments from `df048cf` separate from the staged combination. Under `.local/artifacts`, verify the adjacent SHA-256 files for `dxmt-repeat-state.tar.gz` and `wmtr-flat-ring.tar.gz`. Compare repeat-state DXMT with terminal DXMT, then flat-ring x86_64 WineMetal with scalar reply, holding other components fixed. Check loaded hashes, readback, wake counts and frame tails. The AArch64 ELF uses TLSDESC unlike the existing Native client. Keep it separate pending loader validation. Evidence is in `.local/evidence/core-vex-state`. See [independent candidates](../../PROJECT_STATUS.md#independent-candidates-on-devcore).

## v0.3.2 Stable and graphics development

- Continue from the [current Project Status](../../PROJECT_STATUS.md#v032-stable-and-graphics-development--2026-12-04). v0.3.2 shipped from `477a90f` with the exact Wine timed-wait module that passed official EAC, bridge and normal exit in DEV. The signed public installer and corresponding source passed anonymous verification. The control stalled in the ship sequence. Obtain a paired control at the same VM configuration before attributing the bridge results to Wine.
- The earlier RF pair passed the offline Steam Runtime and Pressure Vessel rendering path. The v0.3.3 section identifies the corrected replacement for its optimized build.
- Reuse the checksummed DXMT payload under `.local/artifacts/dxmt-compatible-terminal`. Loaded DLL, rendered pixels and status call results are recorded under `.local/evidence/v032-core-candidates`. Game acceptance remains pending. Keep scalar-reply WineMetal independent until the Linux client has DEV evidence.

## v0.3.1 Stable

- Released from `5beab8e`. Continue on the existing `dev/core` worktree. The standalone Compatible tool and the HD2 launcher share the signed installer contract and keep their FX runtimes isolated.
- Anonymous release verification, 53 component entries on bound DEV and rollback to v0.3.0 are recorded in [Project Status](../../PROJECT_STATUS.md#v031-stable--2026-12-03).
- Keep the experimental Wine Server view index out of the default build. If the exit stall recurs, capture the scoped [wait-state evidence](../testing/acceptance.md#wine-server-exit-stall-follow-up) before changing the runtime.

The [FX runtime isolation audit](../environment/isolation.md) records the HD2 and Proton paths, component readback and remaining checks. Keep the host-specific handoff and rollback receipt local. Use HD2FXNative for the production migration acceptance and Proton-FX for the DEV Native and Compatible experiments.

## Phase 01 archive

The verified v001 archive contains 47 files including its checksum manifest. Its SHA-256 is `577dccc1288c35728b61d3343124fb2689358643f50fd240d61f489d164446e9`. The local checkout keeps the original archive and its extracted contents in ignored .local/handoff storage. Start with CODEX_BOOTSTRAP.md and EVIDENCE_INDEX.md in that copy.

The Git review admitted original summaries and public upstream locks. Raw reports, screenshots, local paths and third-party research artifacts stay in the local archive pending file-level redistribution review.

The loose source directory had a Finder metadata file outside the archive. All 47 archive members match the loose handoff contents byte for byte. The archive is the canonical copy for strict coverage checks.
