# Proton-FX development

Use dev/core for integration and merge independently verified changes into main. Keep source locks and minimal patches in Git and project environments, builds and private evidence under .local. Keep HELLDIVERS 2 FX Launcher separate.

For launcher features, fixes and optimizations, continue from the latest launcher `dev/dot` that contains [Beta.12](https://github.com/LSJOP/helldivers2-fx-launcher/releases/tag/v1.6.1-beta.12) (`35c1019`). Keep old launcher branches for evidence and rollback only. Follow the [launcher Beta rules](https://github.com/LSJOP/helldivers2-fx-launcher/blob/dev/dot/BETA_DEVELOPMENT_RULES.md) and [FXFG handoff](https://github.com/LSJOP/Proton-FX/blob/dev/fxfg/docs/handoff/README.md). A3 and A4 remain independent until their product integrations use the new launcher workflows. The Proton-FX branches keep their existing roles.

## FX runtime binding

Every FX-capable DEV or launcher test must follow the [mandatory DEV boundary](docs/environment/isolation.md#mandatory-dev-boundary). Enforce OS denial of the play disk throughout the process tree before any test client runs, including when every argument is lost. Require a verified private copy and direct execution. Missing or ambiguous inputs and unproven protection stop the test. Never probe the play disk or change its permissions, location, mount or FX defaults for testing.

Use `.local/FX/FX Steam Launcher - Proton.app` through `scripts/boot-dev-offline.sh` with `.local/environments/DEV-NATIVE/steamos.img`. The sibling HD2 project owns `FX/FX Steam Launcher.app` and `Images/steamos.img`. Keep the vendor signature and Bundle ID. The Proton launch sets its own preference domain, private FX home and explicit disk, renderer and network settings.

Before Guest writes, use `--verify-running` and check the authenticated Guest boot and private paths. Coordinate live VMs by checking process ownership and workload, and leave another project's running session alone. Keep BASELINE offline and immutable. DEV-LEGACY is an FX archive without a writable disk. Keep host-specific receipts, logs, app bundles, images, credentials and build output under ignored `.local`. See the [FX binding and development procedure](docs/environment/isolation.md).

## Development and validation

Start with the current section of [Project Status](PROJECT_STATUS.md), then use [Handoff](docs/handoff/README.md) for evidence and open work. Check Git status, the relevant source and latest Stable. Use existing branches and worktrees, and preserve published tags and releases.

Use the [acceptance guide](docs/testing/acceptance.md) for scoped probes and live checks, and the [build guide](docs/development/build.md#public-ci-and-release-inputs) for Stable packaging. Keep independent experiment evidence archived. Treat the historical JE route, latest Stable, current candidate and standalone Native as separate performance baselines. Use Native game comparisons after official game acceptance. Reuse matched captures, measure only affected metrics and keep probe results separate from game gains.

Protect production FX, its sessions, preferences, disks and game state, the historical source image and the immutable BASELINE. Before writing to DEV-NATIVE, establish that the authenticated Guest is running on the bound DEV disk and that the affected paths are isolated. Recheck the affected binding when the process, disk, boot or access changes. A disconnected Guest with confirmed isolation can receive components and run experiments.

Use the existing historical CoW clone. Keep writable Steam tools, runtimes, prefixes and game caches isolated. Normal shared system compiler caches are fine. Before going online, verify account authorization, Steam Cloud protection and a viable recovery path. Use the controlled launcher’s `--online` mode for an authorized networked run and match it with `--verify-running --online`. Use official Steam authorization and the game's security checks. Preserve game settings. Judge workload size from live host conditions and avoid VM experiments that could interfere with an active user session.

Prefer GitHub Actions ARM64 builds. If an ARM64 job stays queued for over 10 minutes, switch automatically to the local Mac mini. Switch immediately if GitHub reports insufficient runner capacity or cancels the job for lack of resources. No additional permission is needed. Never resubmit the same build to compete for a runner. Start the local replacement, recheck both queues, and cancel only its exact duplicate if still unstarted. Protect unrelated work and completed outputs. Never clear storage or caches for runner shortages.

Use the same frozen commit, pinned components, Release settings and architecture. Match deployment targets too. For the Route B Metal library, use `MACOSX_DEPLOYMENT_TARGET=26.0` in both environments and check the embedded AIR target against the component minimum. Reuse verified dependencies, caches and completed stages. Record local toolchain and provenance. Serialize local builds with FX and game testing. Retain the same packaging, code signature, Beta update signing, integrity checks and applicable real acceptance. A verified local artifact can ship directly under existing Beta release authorization without a second cloud build. Preserve rollback and the independent Stable trust root. Do not add FXFG signing or manual approvals.

For Actions storage errors apply the [shared maintenance policy](https://github.com/LSJOP/helldivers2-fx-launcher/blob/dev/dot/docs/development/ACTIONS_MAINTENANCE.md) automatically across both repositories. Reclaim only verified obsolete artifacts or caches after protecting unique evidence and rollback inputs. Verify the remaining inventory before resuming unfinished work.

At version close, update the current summary in Project Status and its existing handoff where needed. Update ROADMAP or CHANGELOG only for changes to milestones or release notes.

## Current execution-efficiency work

Prioritize FEX translated code, Wine and Wine Server CPU, DX11/DXMT submission, WineMetal/WMTR and independently compatible ARM migrations. Use actual Wine request types and affected frame or command metrics to choose changes. Pause swap, host-memory, leak and exit-stall investigations while keeping their evidence. Ignore game errors confined to a requested exit. Do not investigate, fix, repeat the run or hold a release for them. Confirm that processes and resources have actually been released before changing a deployment. Combine independently verified and ABI-compatible changes for one focused game run when practical. The mapped-view index and XInput experiments remain available if new workload evidence warrants revisiting them.

## Upstream-first development

Proton-FX is an ARM64 Windows game compatibility tool for Apple Silicon and FX. Follow the GE-Proton integration model and reuse Valve Proton ARM64, Wine/ARM64EC, FEX, FX Steam Launcher and its official ARM64EC Overlay, DXMT, WineMetal, WMTR, FX Host Executor and Steam Runtime through established interfaces. Use the historical HELLDIVERS 2 FX Launcher configuration as compatibility evidence.

Start from the Steam and EAC verified gameplay route. Migrate one independently replaceable component, or one ABI-coupled set, using upstream-supported ARM64, ARM64EC, ARM64X and x86_64 combinations. Record source, build, standalone execution, Metal presentation, game and release status for each changed ARM component. Use the loaded architecture and exclude existing FX, Linux, translator host and Metal capabilities from new migration results. Favor measured performance and stability over the proportion of native code. Keep architecture and Wine memory experiments separate. Restore DEV’s proven Steam tool after each experiment. Keep the stock tool intact.

Proton-FX Compatible tracks Proton-JE, RF FEX and x86_64 DXMT. Proton-FX Native tracks Valve Proton ARM64, the FX ARM64EC Overlay and the native DXMT payload. Preserve the existing Native build, Steam registration, separate prefix and graphics evidence. Compatible development and release validation can proceed independently of Native gameplay. Keep work focused on compatibility, performance and memory in the runtime and its components.

Adopt existing upstream implementations and fixes, official build scripts and toolchains, and proven project artifacts. Change only what reproduces a real compatibility issue. Keep patches minimal, avoid long-lived forks, and record upstream revisions and patch provenance. Reuse the hosted component builds and locked inputs described in the build guide. Prepare general fixes for upstream review where practical. Honor licenses and redistribution terms. Keep validation and documentation proportional to each change.

Use the root `VERSION` for shared Proton-FX SemVer. Keep the Steam tool IDs and Prefix paths stable as display names change. Tag verified milestones, and record upstream identities separately. The patched Compatible route is the research candidate. Keep original Proton-JE as the stable rollback.


FX Steam Launcher owns VM and Metal host services. Proton-FX owns the Steam tool and its Wine, wineserver, FEX, DX11, DXMT and WineMetal components, title profiles, component locks and upgrade checks. The 绝地潜兵2 FX启动器 owns deployment, tool selection and observable status. Keep the launcher out of Proton-FX title argument and DLL configuration. Confirm runtime results with loaded modules, and preserve the original Steam tool mapping before switching in DEV.
