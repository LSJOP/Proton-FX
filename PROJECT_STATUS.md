# Project status

## Current runtime · 2026-12-01

- DEV-NATIVE used the original project CoW clone, authenticated serial access and the signed FX 1.9.17 layer. FX opened the bound DEV inode, the Guest had its own writable home, and BASELINE retained its immutable flag and original metadata.
- The pinned experimental tool loaded AArch64 Wine, ARM64EC FEX, ARM64X DXMT and AArch64 WineMetal through ARM64 Steam Runtime 4. Existing GPU readback and tool disable/reinstall evidence remain applicable.
- The upstream triangle probe completed 180 successful DXGI Presents and exited 0. The direct launch yielded zero positive Metal presentation timestamps. With the probe focused in Gamescope, the signed Host Executor recorded 174 positive timestamps in 180 callbacks.
- Steam discovered and loaded `proton_fx_native_experimental`. The HELLDIVERS 2 compatibility menu showed Proton-FX alongside Valve Proton and Proton-JE. DEV Steam logged selection of Proton-FX and restoration of the historical Proton-JE mapping. The window probe used isolated compatdata.

## Current static

Levels 00–06 are evidence records. DEV preflight validates disk and signed FX identity. Resource decisions use live host conditions. Native source builds and static CI run independently of Guest and release acceptance. The source locks, build recipes and window patch reuse upstream components.

## Historical and open

Phase 01 is archived and checksum-verified. The historical FX 1.9.17 DX11 image and its Proton-JE/DXMT configuration supplied the source for BASELINE and DEV-NATIVE. The prior gameplay result is historical evidence. A current historical-baseline run, the Native HELLDIVERS 2 bridge and matched performance measurements are open.

See the [Level 00 evidence](docs/environment/level-00.md), [Native build and offline boot](docs/research/native-payload-20261201.md), [runtime evidence](docs/testing/acceptance.md) and [roadmap](ROADMAP.md).
