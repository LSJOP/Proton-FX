# Roadmap

The first internal tag freezes the gameplay-tested Compatible candidate. Wine optimization, FEX translation and progressive ARM migration proceed independently. The internal v0.2.0 milestone integrates the two gameplay-verified Wine changes. Subsequent versions can promote independently verified runtime changes.

Work can proceed in parallel. Levels and phases track evidence for the relevant changes and the target release.

| Phase | Evidence |
| --- | --- |
| 01 | Verified local handoff and historical evidence index |
| Host binding | Dedicated FX apps, disk paths and offline sessions verified. Post-move production SSH and the Finder/Dock and updater behavior for DEV remain open. |
| 02 | Historical DX11 CoW baseline and authenticated DEV-NATIVE isolation observed. Compatible verified EAC, bridge movement, menus, Guest playback, ordinary window close and Steam relaunch. |
| 03 | Official PE/ELF build and local payload assembly passed. Live ABI validation remains in Phase 04. |
| 04 | Native readback, 180 successful Presents, actual Metal presentation with guest focus, and Steam per-title selection observed in DEV-NATIVE. |
| 05 | Use the verified x86_64 DX11 gameplay route as the starting point. Check official Steam and EAC, bridge interaction and audio, exit and relevant resource metrics after component changes. |
| 06 | Prioritize gameplay compatibility. Proton-JE reached the bridge. The Native launch returned EAC 206 and remains a graphics research route for this title. |
| 07 | Physical duplex audio, two-way voice and completed multiplayer matches |
| 08 | GE thread reclamation retained EAC and bridge gameplay on the playable Wine base. A patched relaunch closed normally and released Metal allocations. Short matched control and patched samples show flatter Guest virtual-size growth. Direct reclaim traces and a longer resident-memory comparison remain open. The newer JE syscall-dispatch regression is a separate experiment. |
| Wine page protections | The lazy metadata module built reproducibly and reached the bridge with the historical RF binary. The two Wine patches are integrated in v0.2.0. Track longer-run physical memory and the intermittent close behavior. |
| Wine Server view index | Official Steam and EAC passed in both indexed launches. The alternating bridge comparison showed similar frame times and a small server CPU difference. Keep the paired server available for high-map-count workloads. |
| Wine CPU and memory accounting | Continue from the active NTSYNC path and measured server IPC activity. The XInput rescan reached a disposable controller through Guest hotplug. Disconnected polling gains and full game acceptance remain open. The opt-in VMA probe attributes page-protection RSS separately from FEX JIT. |
| 09 | Progressively migrate independent components or ABI-coupled groups from the playable route. The host Metal stack, Guest and RF FEX host code are already ARM64. Keep Wine architecture changes separate from the reclamation patch. |
| FEX | The upstream L1 syscall-return backport passed a synthetic comparison on ARM64 CI and offline FX Guest with matched portable builds. The upstream single-step guard passed the targeted ARM64 CI probe. Profile applicable game workloads before adopting the translator. RF game acceptance and the newer JE native-syscall retry are separate checks. |
| Upstream FEX build | Two upstream Steam-enabled build jobs produced identical binaries. DEV smoke and TSO passed. Official Steam gameplay stopped at EAC 210. Keep the gameplay-tested RF rollback and run the L1 game comparison after a rebuilt control reaches the bridge. |
| FEX game control | Both portable builds reached EAC 301 and stalled at the same Wine SIGSYS site. Recover a gameplay-equivalent RF control before comparing L1 frame times. The on-demand rpmalloc implementation is already in the tested source family. |
| Standalone Compatible | Preserve the two gameplay-tested Wine patches, RF and DXMT while verifying clean installation, Steam menu discovery, isolated runtime loads and rollback. Offline launcher staging and the mapping worker passed. Complete the live App-to-Guest verification separately. |
| 10 | Audit long-term runtime upgrades and component redistribution before public release. |


For v0.3.2, prioritize FEX JIT lowering, the verified Wine timed-wait candidate, actual Wine Server request mix, and DX11/DXMT and WMTR submission costs. Use an isolated Native graphics or CPU workload for architecture comparisons and retain the official game boundary. Official Steam, EAC, bridge and normal exit verification govern Compatible promotion. Dedicated memory, Swap, ColorSync and exit-stall investigations are paused. Keep the Wine Server view index and XInput experiments archived until workload evidence supports further testing.
