# Proton-FX development

Use dev/core for integration and merge independently verified changes into main. Keep source locks and minimal patches in Git and project environments, builds and private evidence under .local. Keep HELLDIVERS 2 FX Launcher separate.

## FX runtime binding

Use `.local/FX/FX Steam Launcher - Proton.app` through `scripts/boot-dev-offline.sh` with `.local/environments/DEV-NATIVE/steamos.img`. The sibling HD2 project owns `FX/FX Steam Launcher.app` and `Images/steamos.img`. Keep the vendor signature and Bundle ID. The Proton launch sets its own preference domain, private FX home and explicit disk, renderer and network settings.

Before Guest writes, use `--verify-running` and check the authenticated Guest boot and private paths. Coordinate live VMs by checking process ownership and workload, and leave another project's running session alone. Keep BASELINE offline and immutable. DEV-LEGACY is an FX archive without a writable disk. Keep host-specific receipts, logs, app bundles, images, credentials and build output under ignored `.local`. See the [FX binding and development procedure](docs/environment/isolation.md).

## Development and validation

Check the current source, Git status and latest Stable before development. Use existing branches and worktrees. Preserve published tags and releases. Reuse matching verified images, components, builds, screenshots, logs and measurements. Keep independent experiments separately archived.

Choose the smallest check that can answer the change. Check documentation and comments statically, version edits for consistency and build changes through the affected pipeline. Test single components with targeted probes. For gameplay changes, normally use one successful official Steam and EAC run to the bridge. Exercise and verify normal exit when the change affects exit. Use one matched A/B for performance claims. Choose memory and stall observation lengths from the reproduced condition. Add verification when results are anomalous, variable, unattributed or leave a material risk unresolved. Historical Levels 00–06 identify evidence records. Continue independent work through local or CI failures.

Protect production FX, its sessions, preferences, disks and game state, the historical source image and the immutable BASELINE. Before writing to DEV-NATIVE, establish that the authenticated Guest is running on the bound DEV disk and that the affected paths are isolated. Recheck the affected binding when the process, disk, boot or access changes. A disconnected Guest with confirmed isolation can receive components and run experiments.

Use the existing historical CoW clone. Keep writable Steam tools, runtimes, prefixes and game caches isolated. Normal shared system compiler caches are fine. Before going online, verify account authorization, Steam Cloud protection and a viable recovery path. Use the controlled launcher’s `--online` mode for an authorized networked run and match it with `--verify-running --online`. Use official Steam authorization and the game's security checks. Preserve game settings. Judge workload size from live host conditions and avoid VM experiments that could interfere with an active user session.

Record milestone results in PROJECT_STATUS.md, ROADMAP.md and CHANGELOG.md. Distinguish current static and runtime evidence, historical evidence, upstream reports and open items.

## Upstream-first development

Proton-FX is an ARM64 Windows game compatibility tool for Apple Silicon and FX. Follow the GE-Proton integration model and reuse Valve Proton ARM64, Wine/ARM64EC, FEX, FX Steam Launcher and its official ARM64EC Overlay, DXMT, WineMetal, WMTR, FX Host Executor and Steam Runtime through established interfaces. Use the historical HELLDIVERS 2 FX Launcher configuration as compatibility evidence.

Start from the Steam and EAC verified gameplay route. Migrate one independently replaceable component, or one ABI-coupled set, using upstream-supported ARM64, ARM64EC, ARM64X and x86_64 combinations. Favor measured performance and stability over the proportion of native code. Keep architecture and Wine memory experiments separate. Validate changed gameplay paths with the official launch and restore DEV's proven Steam tool after each experiment. Keep the stock tool intact.

Proton-FX Compatible tracks Proton-JE, RF FEX and x86_64 DXMT. Proton-FX Native tracks Valve Proton ARM64, the FX ARM64EC Overlay and the native DXMT payload. Preserve the existing Native build, Steam registration, separate prefix and graphics evidence. Compatible development and release validation can proceed independently of Native gameplay. Keep work focused on compatibility, performance and memory in the runtime and its components.

Adopt existing upstream implementations and fixes, official build scripts and toolchains, and proven project artifacts. Change only what reproduces a real compatibility issue. Keep patches minimal, avoid long-lived forks, and record upstream revisions and patch provenance. Use GitHub Actions for core builds, automated probes, checksums and private packages. Use the Mac for FX, official Steam, Metal and host resource measurements. Route builds by changed component on dev/core, reuse exact artifact fingerprints and cancel superseded jobs. Dispatch expensive upstream rebuilds as needed. Main uses the same verified inputs. Reuse downloaded inputs, verified builds and prior tests until a relevant component or configuration changes. Prepare general fixes for upstream review where practical. Honor licenses and redistribution terms. Keep validation and documentation proportional to each change.

Use the root `VERSION` for shared Proton-FX SemVer. Keep the Steam tool IDs and Prefix paths stable as display names change. Tag verified milestones, and record upstream identities separately. The patched Compatible route is the research candidate. Keep original Proton-JE as the stable rollback.


FX Steam Launcher owns VM and Metal host services. Proton-FX owns the Steam tool and its Wine, wineserver, FEX, DX11, DXMT and WineMetal components, title profiles, component locks and upgrade checks. The 绝地潜兵2 FX启动器 owns deployment, tool selection and observable status. Keep the launcher out of Proton-FX title argument and DLL configuration. Confirm runtime results with loaded modules, and preserve the original Steam tool mapping before switching in DEV.
