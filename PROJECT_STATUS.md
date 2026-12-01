# Project status

## Current runtime · 2026-12-01

- Proton-FX Compatible passed official EAC and reached the bridge with Proton-JE 11.0-20261014-3 twice in one VM. Direct X11 window close returned to Steam both times with no remaining game, wineserver or winedevice processes. The earlier Alt+F4 stall remains a separate close path.
- The idle bridge sample measured 70.79 FPS average and 46.04 FPS 1% low from WMTR completion intervals. Guest game virtual size grew 537.7 MiB in 55 seconds. Guest RSS grew 21.6 MiB. Host Metal allocation fell from 6,006 MiB to about 1,144 MiB after exit.
- The upstream JE 11.0-20261027b-2 candidate includes a Wine thread-stack reclamation fix. With byte-identical DXMT, the existing RF FEX and an isolated Prefix, it passed EAC and then crashed with `0xc0000005` before gameplay. The existing JE mapping was restored and reached the bridge again. The memory fix remains a candidate for a compatible Proton build.
- The compatibility-first bridge run used HELLDIVERS 2 build 26568081, the existing Proton-JE mapping and x86_64 DXMT. The official EAC bootstrapper returned 301. FX captured gameplay on the bridge before and after movement. Opening the Acquisitions Center and switching tabs worked. The Guest playback monitor measured a non-silent stereo output signal during bridge gameplay. Physical listening was unverified.
- In the previous bridge run, Alt+F4 left the game on a black closing screen with its process still alive. Steam's Stop control ended that session and returned to the library. The Steam launch wrapper exited 0.
- DEV global Steam Cloud was off after both offline and online restart. Steam logged sync disabled on launch and exit. The existing DEV mapping and game settings were used.
- Steam installed Valve EAC Runtime build 10437216 on the follow-up attempt. The install queued a Steam Linux Runtime dependency and committed depot 1826331. The installed libraries are i386 and x86_64 ELF. The previous request had no scheduler entry.
- DEV-NATIVE used the original project CoW clone, authenticated serial access and the signed FX 1.9.17 layer. FX opened the bound DEV inode, the Guest had its own writable home, and BASELINE retained its immutable flag and original metadata.
- The pinned experimental tool loaded AArch64 Wine, ARM64EC FEX, ARM64X DXMT and AArch64 WineMetal through ARM64 Steam Runtime 4. Existing GPU readback and tool disable/reinstall evidence remain applicable.
- The upstream triangle probe completed 180 successful DXGI Presents and exited 0. The direct launch yielded zero positive Metal presentation timestamps. With the probe focused in Gamescope, the signed Host Executor recorded 174 positive timestamps in 180 callbacks.
- Steam discovered and loaded `proton_fx_native_experimental`. The HELLDIVERS 2 compatibility menu showed Proton-FX alongside Valve Proton and Proton-JE. DEV Steam logged selection of Proton-FX and restoration of the historical Proton-JE mapping. The window probe used isolated compatdata.
- The first Proton-JE + x86_64 DXMT run of build 26568081 passed the official EAC check, rendered the opening and exited through the normal Steam launch lifecycle. DEV exposed unmuted game audio streams.
- The same build selected the Native tool with a separate prefix and reused the existing game settings. The protected launcher downloaded its EAC Linux module successfully and returned 206 during Wine module mapping. No game renderer or bridge evidence was reached. The attempted Valve EAC Runtime installation did not produce a local receipt. This matches the symptom in [FX issue #36](https://github.com/fxgl/steamac/issues/36).
- The per-title Cloud toggle was effective in the historical run. Steam resumed sync after restart and downloaded one file to DEV before the Native run. No successful upload of a save was observed. Global Steam Cloud and FX statistics sharing were disabled for DEV after this run.
- DEV was returned to its historical Proton-JE mapping and launch options. The installed Native tool, test prefix and private recovery copies remain available.

## Current static

Levels 00–06 are evidence records. DEV preflight validates disk and signed FX identity. Resource decisions use live host conditions. Native source builds and static CI run independently of Guest and release acceptance. The source locks, build recipes and window patch reuse upstream components.

## Historical and open

Phase 01 is archived and checksum-verified. The historical FX 1.9.17 DX11 image and its Proton-JE/DXMT configuration supplied the source for BASELINE and DEV-NATIVE. The Native bridge and matched performance measurements are open. Epic's Linux ARM64 client support and the Wine/WineMetal ABI are the limits for the proposed mixed route. See the [architecture comparison](docs/architecture/native.md).

See the [Level 00 evidence](docs/environment/level-00.md), [Native build and offline boot](docs/research/native-payload-20261201.md), [runtime evidence](docs/testing/acceptance.md) and [roadmap](ROADMAP.md).
