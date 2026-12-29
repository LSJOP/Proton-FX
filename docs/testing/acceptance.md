# Runtime evidence and release acceptance

Match the check to the change. Documentation, comments and UI work outside the runtime path need only relevant static or interface checks. Version changes need consistency checks. Packaging and independent modules need the affected pipeline or component probe. Substantive Proton, FEX, Wine, DXMT or game-launch work needs a targeted session on the affected DEV route through official Steam and EAC. For game launch and rendering, record the actual loaded components and reach the affected playable scenario. When exit handling changes, verify process termination, resource release and recovery of controls. Game errors confined to a requested exit need no investigation or rerun and do not block acceptance or release. Keep existing evidence private. Unconfirmed termination still protects active resources. Crashes during play and failures in launcher transactions remain in scope. For performance claims, use a matched comparison. Extend captures only to resolve a reproduced stall, variability or a material evidence gap.

Exercise the affected install, upgrade, relaunch or rollback path when the installer/replacement mechanism, package format, signing, integrity or asset selection, tool identity/path/permissions or configuration migration changes materially, or when user feedback or an explicit regression risk warrants it. Match retained evidence to the component inputs and DEV conditions. Stable release asset integrity checks always apply. Historical Levels 00–06 index evidence.

Apply the [mandatory DEV boundary](../environment/isolation.md#mandatory-dev-boundary) before boot, including independent denial of read and write on parameter loss. Confirm the DEV binding and isolation for writes. Use an authenticated serial console or SSH. Before a live Steam run, confirm account authorization, a recovery path and Cloud protection in the signed-in DEV client. Cloud has re-enabled at login in prior runs. Record runtime evidence with the relevant component fingerprints.

## Starting an authorized FXFG test

Use the standing authorization in [AGENTS.md](../../AGENTS.md#standing-fxfg-development-authorization).
Before launch check the exact FX/image binding, existing processes, open disk
and required listeners; do not take over another test. Recent input and memory
pressure readings are diagnostic context, not readiness gates on their own.
Normal activation of the test FX and operation of its window are authorized.
Pause only affected work on severe pressure, unsafe identity or a real
resource or ownership conflict. Record the observation and resume condition.
Stop or restore only the owned session. A missing optional diagnostic may
leave its metric unknown while independent validation proceeds.
This is separate from proving that the game layer was actually visible and
presenting during the recorded acceptance interval.

## FXFG Beta core gate

For launcher features, fixes and optimizations, start on the latest launcher `dev/dot` containing [launcher Beta.12](https://github.com/LSJOP/helldivers2-fx-launcher/releases/tag/v1.6.1-beta.12) (`35c1019`). Preserve the existing launcher lifecycle, receipt checks and unified Compatible transactions. Retain prior tags and commits for comparison and rollback. A3 and A4 remain research until their product integrations are verified against that architecture. No Stable or main promotion follows from Beta acceptance.

Reuse evidence for matching payload hashes, interfaces, configuration and relevant runtime conditions. Recheck affected
inputs after a change. A diagnostic iteration can stop as soon as it answers
its question. Do not repeat ABI probes, installation, a cold/hot launch matrix
or a five-minute run for each edit. Always verify the active identity before
writes and the final package integrity. A changed rendering path, unproven
runtime equivalence or invalid capture needs fresh gameplay evidence.

Qualify the exact component on an eligible Mac using the owned official Steam route.

- Match AppID 553850, the live game process and its lifecycle, and one exact
  active FX native window/WMTR layer. Test correct rejection of an ambiguous or
  stale layer. Use independent authenticated evidence; window title, surface
  size and host-wide rates cannot establish a match. HWND and D-Bus are optional
  implementation paths, not product requirements.
- At 1920×1080, observe at least 120 continuous playable seconds of stable
  MetalFX 2× with normal original-frame presentation. Use positive display
  feedback on that layer to demonstrate a sustained gain over a matched OFF
  baseline. Count original and generated frames separately. The historical
  118.57 FPS result sets no threshold. Reject intervals with lost identity,
  gaps in required evidence or a sustained collapse in output.
- Verify that enabling MetalFX selects bundled Proton-FX Compatible with
  DX11/DXMT. Disabling leaves the tool selected. Switching to JE or DX12
  clears the request, and switching back leaves it off. Keep a running game
  and tool intact. Apply incompatible changes on the next explicit launch.
  Distinguish requested state from verified worker receipts. Check dynamic
  on/off on a compatible worker, camera motion, occlusion and menus,
  safe original-frame fallback and stock WMTR recovery after the game stops. Generation continues while the launcher is closed.
  Reopening restores verified state and control. Preserve vendor files, game,
  EAC and VM settings. Restore the isolated test environment. No multiplayer.
- Deliver the unified tool inside the launcher. Check CI provenance, the
  complete SHA-256 inventory, native code signature and signed Beta update.
  Test the previous release in place when deployment or updates change.
  Validate the actual historical title Prefix with no manual repair or warm-up.
  Keep ordinary launch available without an optional FXFG service.

The stage trace should keep source supply, drawable acquisition, queue/submit,
motion estimation, texture return, missed deadlines and positive presentation
feedback distinct. Scope timing evidence to the validated output; do not infer
a sustained-drop cause from a stock launch/input stop, host totals or an isolated
missed midpoint. A fixture tests code, not this admission. Full statistics
binding, durable exit FPS, min/max FPS, HUD and live FPS UI are optional. Leave
unknown fields unavailable. Confirm process and resource state independently of
any exit FPS record. Never reopen Beta.7 acceptance.

## Performance comparisons

| Baseline | Runtime |
| --- | --- |
| A | Original FX, historical playable Proton-JE and DX11/DXMT |
| B | The named Compatible Stable release |
| C | The candidate and its changed component fingerprints |
| D | Native Experimental after official game acceptance |

Use a retained run when component hashes, scene, resolution, graphics settings and relevant host conditions match. Otherwise collect the minimum matched pair. Prefer a stationary bridge window of roughly 30–60 seconds for frame-time or CPU changes. Use the observed growth or stall to choose a memory or exit window. Record average FPS, the reciprocal of mean slowest 1% frame times, P95 and P99 when the change affects rendering. Record CPU per core, Guest RSS/PSS and SwapPss, FX footprint, Metal allocation and host swap only when relevant. Align Guest and host samples by the observed event and time range. FX's compressed-memory counter belongs to the VM process and overlaps its footprint. Metal and shared-memory allocation counters can also overlap.

Attribute candidate gains against B and cumulative gains against A only when the respective comparisons are valid. Report ARM gains from an independent architecture comparison in the same game scenario. Keep historical DX12-to-DX11 gains and probe-only results out of core release gains. If a comparison is missing, record the metric as unconfirmed.

## Standalone Compatible · 2026-12-03

DEV assembled the v0.3.0 tool from the pristine JE archive and validated 53 critical files. The FX layer's five graphics inputs matched their source hashes. After repackaging around the RF FEX socket-length limit, a separate Prefix initialized D3D11 feature level 11_0 and connected to the WineMetal ring. The Steam compatibility service loaded the versioned registration.

The official Steam launcher supplied the protected executable and its existing game arguments. Steam's title options contained only diagnostic logging for the measurement. Proton-FX supplied `--use-d3d11` to the game. EAC returned 301 and the game reached the bridge, accepted the Acquisitions menu input and exited after its X11 close request. Steam logged disabled Cloud sync on both launch and exit.

| Game process mapping | SHA-256 prefix |
| --- | --- |
| Proton-FX RF FEX | `ce93cadae7b7` |
| Proton-FX Wine `ntdll.so` | `d3fe6e87c505` |
| Proton-FX WineMetal Unix client | `187eb37633f1` |
| Compatible Prefix `d3d11.dll` | `139a2752b292` |
| Compatible Prefix `dxgi.dll` | `d7d4e31b5eda` |

The actual Steam menu showed the independent Compatible entry, original Proton-JE DXMT and Native Experimental. A manual Steam switch to Proton-JE persisted in the actual AppID 553850 mapping. The launcher's Guest worker read that mapping in authenticated DEV, selected Compatible, confirmed v0.3.0, and returned to Proton-JE. The stable JE launch options were restored. The official rollback run mapped the original JE Wine and WineMetal files, returned EAC 301, reached the title screen and closed normally with Cloud disabled. DEV finished with the original JE mapping.

In an offline DEV fixture, the launcher worker deployed the staged private installer and verified all 53 critical files. Disable, enable and uninstall operated on that fixture. Cleanup confirmed the original JE mapping and the installed v0.3.0 tool in the real DEV Steam directory.

The launcher screenshots are isolated real App windows for the two planned states. The worker testing used serial with the bound DEV Guest. The App-to-Guest SSH flow, automatic package delivery to a fresh Guest, multiplayer and performance changes require separate evidence.

## Native smoke test

Stage verified payloads in DEV-NATIVE after confirming the disk, authenticated session and isolated writable paths. Use the pinned FX ARM64EC Overlay with its `STEAMAC_DXMT_DIR` option and the Steam-provided Valve Proton ARM64 depot. Keep the existing JE mapping available for the historical DX11 recheck and restoration.

Reuse the GPU readback result below while its component versions and configuration match. FX's x86-64 `d3d11_device_test.exe` covers device creation and offscreen readback. Use the triangle probe for swapchain presentation.

## Experimental tool install and rollback

After verifying the host worker and authenticated Guest via the [offline binding procedure](../environment/isolation.md), copy the assembled payload and the [versioned DEV helpers](../development/build.md#compatible-and-project-versions) into private DEV storage. As the ordinary guest user with Steam stopped, run `manage_native_overlay.py install --boot-id BOOT_ID --payload PAYLOAD_DIR` using the boot ID read from that session. Installation reuses FX staging, registers a distinct tool ID and compatdata suffix, and checks the deployed payload. Use `check` to inspect an existing installation. Restart Steam to enumerate the tool. Select the versioned `Proton-FX (…) (Native Experimental)` entry and verify the title's mapping before launching it.

To roll back, restore the previous Steam tool selection, exit Steam, then run `manage_native_overlay.py disable --boot-id BOOT_ID`. Disabling moves the experimental tool outside Steam's compatibility-tools directory. It preserves the isolated prefix and leaves the stock and historical tool trees intact. Confirm the original mapping before resuming the historical baseline.

Use the same `install` command with a newly verified payload to update components or a retained earlier payload to restore them. The FX installer stages the tool before replacing the active directory. The per-title compatdata stays separate.

## 2026-12-01 offline DEV result

The signed layer is attached explicitly as a read-only second disk. The VM has no external network device and no host share. The payload was transferred through the authenticated serial console and verified against the assembly checksums inside the Guest. With DEV Steam stopped, the experiment installed and checked the isolated Steam tool, keeping the probe prefix separate from the game.

Run the existing x86-64 probe using the installed `SteamLinuxRuntime_4-arm64/_v2-entry-point` and the experimental tool's `run` entry. Pass the Guest graphical session's X11 display and user runtime directory when starting from serial. The first attempt without a display timed out after WMTR connected. With `DISPLAY=:0` and the Guest runtime directory, a Windows command file captured the probe's own output and exit code.

Observed results include:

- AArch64 probe process ELF and actual mappings for `libarm64ecfex.so`, the isolated Prefix D3D11 PE and the installed AArch64 `winemetal.so`.
- Loader events for the x86-64 probe, ARM64EC FEX builtin, DXGI, D3D11 and WineMetal PE. The loaded overlay payload matched the verified ARM64X build.
- WMTR ring connection with 64 slots. The probe reported D3D11 device creation and `D3D11 GPU readback: passed` with exit code 0.
- The probe uses an offscreen buffer. Swapchain presentation and Steam's own tool selection still need verification. Neither the legacy nor the Native game was launched.

The real DEV tool was then disabled, removed from the compatibility-tools directory, and reinstalled from the verified payload. The probe prefix survived and the stock Proton entry point, version file and tool manifest digests were unchanged. This verifies tool-level recovery. A full disk restoration, isolated SSH transport and Steam Cloud/account acceptance remain pending.

## Window probe

The [DXVK D3D11 triangle sample](https://github.com/doitsujin/dxvk-tests/blob/257d9e47c1e6092df1f5da4ab36367769cb13f35/d3d11/d3d11_triangle.cpp) renders through a Win32 swap chain. The project patch writes the result after 180 successful Presents or on a failed Present. It retains the sample's renderer. The [ARM64 build](https://github.com/LSJOP/Proton-FX/actions/runs/46481283132) produced x86-64 PE SHA-256 `2481dacb36cd57e4a314f341c198476956c228d1a0b2dbcfcd9e55218edeafbb`, which matched the downloaded executable.

Reuse the bound offline Guest, ARM64 Runtime 4, signed 1.9.17 executor, experimental tool and independent probe prefix. Record the Present count, exit status, WMTR Host Executor drawable timestamps under `WMTR_PRESENT_TRACE=1`, and Wine, FEX and DXMT mappings. The readback log and the five-file [payload fingerprints](../research/native-payload-20261201.md) remain the baseline evidence.

On 2026-12-01 the reused probe exited 0 after 180 successful Presents. In the direct serial launch, the Host Executor logged 180 drawable callbacks and zero positive presentation timestamps. FX keeps the WMTR game layer hidden while Gamescope focuses Steam. A repeat with a temporary Gamescope ID for the probe window, on the game Xwayland display, recorded the FX focus transition and 174 positive drawable timestamps across the same 180 callbacks. The probe exited 0 and the original Gamescope focus order was restored.

For a matched Compatible and Native performance pair, build the patched [triangle sample](../../patches/dxvk-tests-bounded-present.patch) once and run the same PE in both routes with separate probe prefixes. Keep display refresh, window dimensions, HDR state, renderer settings and host environment matched. Interleave the routes after warming both. Require `present-complete frames=360`, 300 rows in `frame-samples.csv`, matching rendered surface checksums and loaded architecture readback. The CSV excludes the first 60 Presents. Readback runs after the timing window and the Present interval includes display pacing. Keep Wine Server IPC and WMTR call statistics in separate diagnostic runs.

DEV Steam registered `proton_fx_native_experimental`, loaded its manifest and resolved the ARM64 Runtime 4 command prefix. In the actual HELLDIVERS 2 compatibility menu, Valve Proton, Proton-JE and `Proton-FX Native DXMT (Experimental)` were present. Choosing Proton-FX and then restoring the historical Proton-JE produced both per-title mapping entries in Steam's compatibility log. This verified discovery and selection with the installed Steam depot. The window probe used its own compatdata.

## HELLDIVERS 2 through DEV Steam

Build 26568081 launched under the historical Proton-JE + x86_64 DXMT mapping. Easy Anti-Cheat reported in-game load success (301), the FX window rendered the opening and the Guest exposed two unmuted game audio streams. The game's launch wrapper exited 0 after an Alt+F4 request. Current bridge interaction and audible output were outside the captured evidence. The earlier bridge evidence is documented in the [HD2FXNative upstream report](https://github.com/fxgl/steamac/issues/135).

The Native launch reused two settings files in the independent suffix prefix. DEV Steam selected the experimental tool and ran the official VC redistributable and protected entry point with `--use-d3d11`. AArch64 Wine and the ARM64EC FEX builtin loaded. Easy Anti-Cheat installed its service and downloaded the Linux client module with HTTP 200. At Wine module mapping it returned 206. The protected launcher displayed the error and closed on request. The game renderer and bridge were not reached. Steam accepted the request to install Valve's EAC Runtime, but DEV Steam produced neither an active download nor a local installation receipt. The same-title upstream report remains open. The official launch and security checks were used. [FX issue #36](https://github.com/fxgl/steamac/issues/36)

Steam honored the per-title Cloud switch during the historical run. After restart it downloaded one Cloud save into isolated DEV before the Native run. The exit log showed an upload phase with no new upload observed. DEV Steam Cloud was then disabled globally. FX sent a session statistic before its DEV sharing setting was disabled. The boot script now writes that setting only in the DEV preferences domain and sends frame dumps to project evidence storage. The first legacy dump used FX's default host Logs location.

The two runs did not reach comparable scenes. FX statistics covering the Native launcher error dialog are not gameplay measurements.

### Compatibility-first bridge and Runtime follow-up

The same game build and historical Proton-JE mapping returned official EAC 301 and reached the bridge. The FX window showed the character moving toward the map table in response to movement input. The Acquisitions Center opened and responded to tab navigation. The Guest's stereo playback monitor recorded 98,304 signed 16-bit samples with peak 6,253 and RMS 2,385.4 on the bridge. This verifies a playback signal at the Guest sink. Physical listening was unverified.

After Alt+F4 the guest display stayed black and the game process remained alive. Steam's Stop control returned to the library. The game's launch wrapper exited 0 and Steam ceased tracking the game processes. The ordinary close stall remains open.

DEV global Steam Cloud stayed off across offline and online restarts. The client logged disabled sync at game launch and exit. Game settings were left as configured. The Native tool, Prefix and the historical rollback paths remain available.

After the game stopped, the official Steam Runtime installation progressed from the compatibility notice to storage confirmation and the content scheduler. The earlier attempt produced no scheduler entry. The precise reason it did not enqueue is unknown. In this run Steam spent about 80 seconds staging the older Steam Linux Runtime dependency and the EAC depot content, then committed Runtime build 10437216. The installed Unix binaries were x86 and x86_64. See the [compatibility boundary](../architecture/native.md) and [Valve runtime documentation](https://github.com/ValveSoftware/steam-runtime/blob/master/doc/reporting-steamlinuxruntime-bugs.md).

### Compatible exit and bridge measurements

Build 26568081 used the established Proton-JE 11.0-20261014-3, RF FEX and x86_64 DXMT route in the same signed FX 1.9.17 Guest. From the bound DEV Guest, `DISPLAY=:1 python3 close_compatible_window.py --boot-id BOOT_ID` sends the game window its advertised X11 close event. Use the game Xwayland display and boot ID verified for the current DEV boot. The direct close returned to Steam without using Stop. Steam's launch wrapper exited 0 and the game, wineserver and winedevice processes cleared. [Window close helper](../../scripts/close_compatible_window.py)

The idle bridge sample used 4 vCPUs, 8 GiB Guest RAM and the existing 2560×1440 game window. WMTR records Metal command completion intervals. The sampling window excluded startup, UI interactions and exit. CPU percentages use 100% per logical CPU.

| Metric | Compatible baseline |
| --- | --- |
| 60-second WMTR sample | 70.79 FPS average, 46.04 FPS 1% low |
| Frame interval p50 / p95 / p99 / max | 13.98 / 15.84 / 18.99 / 30.18 ms |
| CPU | FX VM worker 407.3%, Guest game process 317.1% |
| Guest game memory over 55 seconds | Virtual size +537.7 MiB, RSS +21.6 MiB, anonymous RSS +21.2 MiB |
| Guest available memory | 1,672 to 1,668 MiB |
| Host VM footprint and Metal allocations | Footprint 20,699 to 14,871 MiB, Metal allocation 6,006 to 1,144 MiB after closing |

The short bridge sample had no interval over 50 ms. FX reported stalls during startup and transitions. The Guest CPU sample includes the game, Wine and FEX and gives no translation-only percentage. System swap grew during the session and the host reported memory pressure. The snapshot after game exit showed much lower Metal allocations. A sustained Host leak or long-session stability was not established.

After restoring the stable JE selection in the same VM, Steam again reached EAC 301 and the bridge. A second stationary view sampled for 120 seconds returned 63.91 FPS average, 41.53 FPS 1% low and frame p95/p99 of 19.27/22.29 ms. The Host worker averaged 432.8% CPU and the Guest game averaged 353.7%. Guest game virtual size grew 1,126.6 MiB over 115 seconds, while RSS grew 34.8 MiB. The two camera views were different. The tracked close helper rejected the wrong boot ID and closed the correct window on the subsequent invocation. The game and Wine processes cleared again with Steam sync still disabled. The two successful sessions lasted 256 and 291 seconds.

The game process's virtual-size growth matches the scale of Proton-JE's reported killed-thread stack retention. The candidate used upstream Proton-JE 11.0-20261027b-2, downloaded from its release and verified by SHA-256 `8f07a2e311264017ab24ecb7b82fce10b1a5c845ceba3e303d090784b074f77a`. FX's official overlay applied five byte-identical DXMT and WineMetal components, RF FEX stayed on the existing path and Steam used an independent candidate Prefix. Official EAC returned 301, then the game hit `0xc0000005` before its first gameplay frame. This comparison changed the Proton build, which includes upstream changes beyond the stack reclamation patch. The candidate was left unselected. [Proton-JE release](https://github.com/jegglest/proton-je/releases/tag/proton-je-11.0-20261027b-2) · [Wine stack reclamation change](https://github.com/jegglest/wine/commit/e77a883bccbfbe5cac92056fd2d63b2937e204b2)

The tested FX release already contains the project's current WMTR and Metal code. FX's main branch had documentation and feed updates after that release. Its open DXMT memory report concerns resources after the VM process exits. The recorded Guest address-space growth is a separate measurement. The newer RF FEX release reports emulator and VRChat validation. Valve's newer Proton Experimental notes a HELLDIVERS 2 crash fix without evidence for this exact JE and RF FEX combination. Keep the known renderer and FEX until a specific change can be compared in this route. [FX memory issue](https://github.com/fxgl/steamac/issues/111) · [RF FEX release](https://github.com/StonkGuy/FEX/releases/tag/eac-2611.1) · [Valve changelog](https://github.com/ValveSoftware/Proton/wiki/Changelog)


## Wine Server exit-stall follow-up

The retained phase-five CI control run recorded a game main thread waiting on futex and processes still present 31 seconds after ordinary close. No exit Cloud event was recorded in that observation window. The capture cannot relate the futex to a Wine request, a specific Wine Server object or a FEX waiter. The normal v0.3.0 standalone exit remains evidence for that separate run. Keep the view index outside the default build.

On the bound DEV Guest, use [the wait-state snapshot](../../scripts/observe_compatible_exit.py) before normal close and, if the stall recurs, during the stall. Keep output in private evidence. Compare process and thread start times, wait channels and the backing mapping of any visible native futex address. The sampler uses tool mappings to recognize wineserver under FEX even when the kernel reports the executable as `exe`. The backing mapping narrows the wait to a memory region. The owner remains unknown unless additional evidence identifies it. Kernel restrictions can make syscall and other fields unavailable.

Add `--memory` for targeted snapshots of RSS, PSS and SwapPss around the same events. FEX JIT and opt-in Wine VProt labels identify those mappings only. Leave unnamed mappings unattributed. Align samples with the existing FX worker memory log and record missing measurements.
