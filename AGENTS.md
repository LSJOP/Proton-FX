# Proton-FX development

Use four long-running branches: `main` for Stable, `dev/core` for Proton integration, `dev/fxfg` for FXFG integration and Mac GPU validation, and `dev/dot` for cloud research and independently reviewable candidates. Dot opens a PR into the relevant integration branch after comparing the exact branch diff. Dot does not merge or publish Stable. The explicitly authorized unified Compatible Beta pre-release may ship only after the exact runtime and launcher acceptance passes. Keep source locks and minimal patches in Git and project environments, builds and private evidence under .local. Keep HELLDIVERS 2 FX Launcher separate.

## FX runtime binding

Every FX-capable DEV or launcher test must follow the [mandatory DEV boundary](docs/environment/isolation.md#mandatory-dev-boundary). Enforce OS denial of the play disk throughout the process tree before any test client runs, including when every argument is lost. Require a verified private copy and direct execution. Missing or ambiguous inputs and unproven protection stop the test. Never probe the play disk or change its permissions, location, mount or FX defaults for testing.

Use `.local/FX/FX Steam Launcher - Proton.app` through `scripts/boot-dev-offline.sh` with `.local/environments/DEV-NATIVE/steamos.img`. The sibling HD2 project owns `FX/FX Steam Launcher.app` and `Images/steamos.img`. Keep the vendor signature and Bundle ID. The Proton launch sets its own preference domain, private FX home and explicit disk, renderer and network settings.

Before Guest writes, use `--verify-running` and check the authenticated Guest boot and private paths. Coordinate live VMs by checking process ownership and workload, and leave another project's running session alone. Keep BASELINE offline and immutable. DEV-LEGACY is an FX archive without a writable disk. Keep host-specific receipts, logs, app bundles, images, credentials and build output under ignored `.local`. See the [FX binding and development procedure](docs/environment/isolation.md).

## Development and validation

Start with the current section of [Project Status](PROJECT_STATUS.md), then use [Handoff](docs/handoff/README.md) for evidence and open work. Check Git status, the relevant source and latest Stable. Use existing branches and worktrees, and preserve published tags and releases.

Use the [acceptance guide](docs/testing/acceptance.md) for scoped probes and live checks, and the [build guide](docs/development/build.md#public-ci-and-release-inputs) for Stable packaging. Keep independent experiment evidence archived. Treat the historical JE route, latest Stable, current candidate and standalone Native as separate performance baselines. Use Native game comparisons after official game acceptance. Reuse matched captures, measure only affected metrics and keep probe results separate from game gains.

Protect production FX, its sessions, preferences, disks and game state, the historical source image and the immutable BASELINE. Before writing to DEV-NATIVE, establish that the authenticated Guest is running on the bound DEV disk and that the affected paths are isolated. Recheck the affected binding when the process, disk, boot or access changes. A disconnected Guest with confirmed isolation can receive components and run experiments.

Use the existing historical CoW clone. Keep writable Steam tools, runtimes, prefixes and game caches isolated. Normal shared system compiler caches are fine. Before going online, verify account authorization, Steam Cloud protection and a viable recovery path. Use the controlled launcher’s `--online` mode for an authorized networked run and match it with `--verify-running --online`. Use official Steam authorization and the game's security checks. Preserve game settings.

Prefer GitHub Actions ARM64 builds. If an ARM64 job stays queued for over 10 minutes, switch automatically to the local Mac mini. Switch immediately if GitHub reports insufficient runner capacity or cancels the job for lack of resources. No additional permission is needed. Never resubmit the same build to compete for a runner. Start the local replacement, recheck both queues, and cancel only its exact duplicate if still unstarted. Protect unrelated work and completed outputs. Never clear storage or caches for runner shortages.

Use the same frozen commit, pinned components, Release settings and architecture. Match deployment targets too. For the Route B Metal library, use `MACOSX_DEPLOYMENT_TARGET=26.0` in both environments and check the embedded AIR target against the component minimum. Reuse verified dependencies, caches and completed stages. Record local toolchain and provenance. Serialize local builds with FX and game testing. Retain the same packaging, code signature, Beta update signing, integrity checks and applicable real acceptance. A verified local artifact can ship directly under existing Beta release authorization without a second cloud build. Preserve rollback and the independent Stable trust root. Do not add FXFG signing or manual approvals.

For Actions storage errors apply the [shared maintenance policy](https://github.com/LSJOP/helldivers2-fx-launcher/blob/dev/dot/docs/development/ACTIONS_MAINTENANCE.md) automatically across both repositories. Reclaim only verified obsolete artifacts or caches after protecting unique evidence and rollback inputs. Verify the remaining inventory before resuming unfinished work.

### Standing FXFG development authorization

The repository owner authorizes independent source work, builds and GitHub
Actions, starting/stopping/restarting the bound test FX, ordinary SteamOS and
game-window operation, cold/hot launches, bridge checks, graphics/FXFG mode
changes, diagnosis, internal packaging, signing preparation and coordinated Beta delivery.
Routine decisions and these actions do not require per-step confirmation.
An unlocked console, recent input, an ordinary foreground app, expected FX
window activation, or a memory-pressure warning alone does not block testing.
Do not require an idle desktop. Pause the affected operation for an actual
workload conflict, severe resource pressure or an unsafe binding. Record the
evidence and resume condition. If an optional tool is missing, use an equivalent
check or record the gap and continue independent work.

Preserve user data, test images and the official environment. Do not interfere
with another live test, join multiplayer, change VM CPU/RAM/GPU allocation,
expose secrets, bypass EAC or system safeguards, reduce acceptance thresholds
or publish an FXFG release/change Stable without explicit authorization. Do not
let incomplete optional statistics, an unanswered handoff or a checkpoint stop
independent work. Reuse valid evidence and choose a different verifiable
implementation when the current route cannot be made to work.

Coordinate ownership with active sessions. Keep the FXFG runtime, independent
pre-bridge investigation and launcher integration evidence distinct. Reuse
matching ABI, deployment, build and game results. Test changed behavior and
unresolved risks. Reserve the sustained 1080p run for qualifying a candidate
or replacing invalidated evidence. Routine iterations need only the affected
checks. Separate Valve/Venus and DXMT compile/cache evidence. Reuse the
existing cache and prove the actual synchronous dependency before assigning
a stall to shaders. Never clear user caches or substitute historical aggregates.

At version close, update the current summary in Project Status and its existing handoff where needed. Update ROADMAP or CHANGELOG only for changes to milestones or release notes.

## FXFG Beta handoff

For launcher integration use the latest **launcher** `dev/dot` containing the released Beta.12 refactor (`35c1019`). The Proton-FX branch of the same name has its own role. Retain old launcher branches for evidence and rollback only. Keep A3 and A4 separate. Integrate proven results through the [launcher Beta contract](https://github.com/LSJOP/helldivers2-fx-launcher/blob/dev/dot/BETA_DEVELOPMENT_RULES.md), without reviving legacy launcher workflows.

See the [FXFG Beta admission guide](docs/testing/acceptance.md#fxfg-beta-core-gate).
Keep FXFG independently testable and versioned inside Proton-FX Compatible.
Distribute it through the launcher's verified cloud or local arm64 builds.
Keep native app signing, notarization where used and authenticated updates.
Bind the reviewed build source, architecture, version, ABI and complete
SHA-256 inventory. Do not create an
FXFG signer, owner intake, separate approval, download, update path or duplicate
authorization. Keep CI checks out of the player workflow. Preserve window
and process admission, active leases, safe fallback and transactional repairs.
An optional component failure must not block a verified ordinary game path.
Never replace a leased payload. Preserve Stable, published packages and rollback.
Public release always requires explicit authorization.

### One-click MetalFX acceptance

Enabling generation must select Compatible and DX11/DXMT automatically. Bind
the actual title, tool, boot and physical disk. Verify and recover the live
title Prefix and its graphics dependencies from the same bundled Compatible
package. Never pre-repair the acceptance environment or modify a running
title. Queue unsafe changes for its next launch. Preserve the original path
on disable. Display an active state only with positive generated presentation
feedback for the admitted game and current enable interval.
Before releasing, prove a cold start without warm-up on a real historical
user environment. Deployment and updater changes require an in-place upgrade
from the installed release and recovery evidence. Keep the single bundled
Compatible distribution and the separate internal FXFG runtime controls.

## Current execution-efficiency work

Prioritize FEX translated code, Wine and Wine Server CPU, DX11/DXMT submission, WineMetal/WMTR and independently compatible ARM migrations. Use actual Wine request types and affected frame or command metrics to choose changes. Pause swap, host-memory, leak and exit-stall investigations while keeping their evidence. Ignore game errors confined to a requested exit. Do not investigate, fix, repeat the run or hold a release for them. Confirm that processes and resources have actually been released before changing a deployment. Combine independently verified and ABI-compatible changes for one focused game run when practical. The mapped-view index and XInput experiments remain available if new workload evidence warrants revisiting them.

## Upstream-first development

Proton-FX is an ARM64 Windows game compatibility tool for Apple Silicon and FX. Follow the GE-Proton integration model and reuse Valve Proton ARM64, Wine/ARM64EC, FEX, FX Steam Launcher and its official ARM64EC Overlay, DXMT, WineMetal, WMTR, FX Host Executor and Steam Runtime through established interfaces. Use the historical HELLDIVERS 2 FX Launcher configuration as compatibility evidence.

Start from the Steam and EAC verified gameplay route. Migrate one independently replaceable component, or one ABI-coupled set, using upstream-supported ARM64, ARM64EC, ARM64X and x86_64 combinations. Record source, build, standalone execution, Metal presentation, game and release status for each changed ARM component. Use the loaded architecture and exclude existing FX, Linux, translator host and Metal capabilities from new migration results. Favor measured performance and stability over the proportion of native code. Keep architecture and Wine memory experiments separate. Restore DEV’s proven Steam tool after each experiment. Keep the stock tool intact.

Proton-FX Compatible tracks Proton-JE, RF FEX and x86_64 DXMT. Proton-FX Native tracks Valve Proton ARM64, the FX ARM64EC Overlay and the native DXMT payload. Preserve the existing Native build, Steam registration, separate prefix and graphics evidence. Compatible development and release validation can proceed independently of Native gameplay. Keep work focused on compatibility, performance and memory in the runtime and its components.

Adopt existing upstream implementations and fixes, official build scripts and toolchains, and proven project artifacts. Change only what reproduces a real compatibility issue. Keep patches minimal, avoid long-lived forks, and record upstream revisions and patch provenance. Reuse the hosted component builds and locked inputs described in the build guide. Prepare general fixes for upstream review where practical. Honor licenses and redistribution terms. Keep validation and documentation proportional to each change.

Use the root `VERSION` for shared Proton-FX SemVer. Keep the Steam tool IDs and Prefix paths stable as display names change. Tag verified milestones, and record upstream identities separately. The patched Compatible route is the research candidate. Keep original Proton-JE as the stable rollback.


FX Steam Launcher owns VM and Metal host services. Proton-FX owns the Steam tool and its Wine, wineserver, FEX, DX11, DXMT and WineMetal components, title profiles, component locks and upgrade checks. The 绝地潜兵2 FX启动器 owns deployment, tool selection and observable status. Keep the launcher out of Proton-FX title argument and DLL configuration. Confirm runtime results with loaded modules, and preserve the original Steam tool mapping before switching in DEV.

## Shared runtime evidence (Beta.9 and later)

Follow [the shared FX test protocol](docs/testing/FX_BENCHMARK_PROTOCOL.md). For Beta.9 compare the two complete FX 1.11.0 DX11 1080p solutions with MetalFX off; do not change the Beta.8 or Stable baseline. Keep matching conditions and one canonical evidence record, and render Markdown, CSV and JSON/JSONL from it. Record unsupported observations as N/A. An ordinary 120-second performance comparison is not a release gate.
