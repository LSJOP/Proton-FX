# Project status

## Current runtime · 2026-12-01

- DEV-NATIVE used the original project CoW clone, authenticated serial access and the signed FX 1.9.17 layer. FX opened the bound DEV inode, the Guest had its own writable home, and BASELINE retained its immutable flag and original metadata.
- The pinned experimental tool loaded AArch64 Wine, ARM64EC FEX, ARM64X DXMT and AArch64 WineMetal through ARM64 Steam Runtime 4. Existing GPU readback and tool disable/reinstall evidence remain applicable.
- The upstream triangle probe completed 180 successful DXGI Presents and exited 0. The direct launch yielded zero positive Metal presentation timestamps. With the probe focused in Gamescope, the signed Host Executor recorded 174 positive timestamps in 180 callbacks.
- Steam discovered and loaded `proton_fx_native_experimental`. The HELLDIVERS 2 compatibility menu showed Proton-FX alongside Valve Proton and Proton-JE. DEV Steam logged selection of Proton-FX and restoration of the historical Proton-JE mapping. The window probe used isolated compatdata.
- HELLDIVERS 2 build 26568081 passed the official EAC check on the historical Proton-JE + x86_64 DXMT route, rendered its opening and exited through the normal Steam launch lifecycle. DEV exposed unmuted game audio streams. A current bridge capture and audible playback are unverified.
- The same build selected the Native tool with a separate prefix and reused the existing game settings. The protected launcher downloaded its EAC Linux module successfully and returned 206 during Wine module mapping. No game renderer or bridge evidence was reached. The attempted Valve EAC Runtime installation did not produce a local receipt. This matches the symptom in [FX issue #36](https://github.com/fxgl/steamac/issues/36).
- The per-title Cloud toggle was effective in the historical run. Steam resumed sync after restart and downloaded one file to DEV before the Native run. No successful upload of a save was observed. Global Steam Cloud and FX statistics sharing were disabled for DEV after this run.
- DEV was returned to its historical Proton-JE mapping and launch options. The installed Native tool, test prefix and private recovery copies remain available.

## Current static

Levels 00–06 are evidence records. DEV preflight validates disk and signed FX identity. Resource decisions use live host conditions. Native source builds and static CI run independently of Guest and release acceptance. The source locks, build recipes and window patch reuse upstream components.

## Historical and open

Phase 01 is archived and checksum-verified. The historical FX 1.9.17 DX11 image and its Proton-JE/DXMT configuration supplied the source for BASELINE and DEV-NATIVE. Prior bridge gameplay remains historical evidence. The Native bridge and matched performance measurements are open.

See the [Level 00 evidence](docs/environment/level-00.md), [Native build and offline boot](docs/research/native-payload-20261201.md), [runtime evidence](docs/testing/acceptance.md) and [roadmap](ROADMAP.md).
