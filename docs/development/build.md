# Native DXMT build

For launcher integration, follow [Stable development](../../AGENTS.md#stable-development) and [CI and artifact reuse](#ci-and-artifact-reuse). Build only necessary components for FX 1.14.0 or later. Historical Native recipes are retained for provenance. They do not require routine builds or testing against unsupported FX releases.

## Historical Native recipe

Use the [bound DEV FX and disk](../environment/isolation.md) for runtime work. The recorded signed FX 1.9.17 test layer provided the Overlay installer and x86-64 DXMT payloads. The Native client build uses the same FX release commit as the Host Executor. Builds are independent of Guest validation. Install into the bound DEV Guest once the target paths are isolated. [FX v1.9.17 release](https://github.com/fxgl/steamac/releases/tag/v1.9.17)

The private GitHub Actions workflows split the build across Linux ARM64 and macOS ARM64. Linux runs the official `fetch client-arm64` target in the pinned ARM64 Debian container. macOS runs `python3 scripts/build_native_dxmt.py --pe-only` using Xcode. The PE recipe was triggered by source-lock changes or an explicit dispatch for recipe changes. Reuse existing artifacts when their inputs and the components under test are unchanged.

On Apple Silicon macOS, use Xcode with the Metal toolchain, Rosetta, and Homebrew's meson, ninja, cmake, pkgconf and zstd. The complete build also uses a Docker Linux ARM64 runtime. Assess local build capacity from live host conditions.

```sh
python3 scripts/build_native_dxmt.py --preflight
python3 scripts/build_native_dxmt.py
```

The runner uses the FX commit in the [source manifest](../../manifests/upstreams.json) and calls the upstream `fetch pe-arm64ec client-arm64 payload-arm64ec` sequence. The FX checkout, its download and compiler caches, and the assembled payload remain under local BUILD storage. Upstream verifies the DXMT source, headers, LLVM-MinGW and Wine 11.2 linker inputs, and runs its Linux client test against an ntdll stand-in. The signed installed FX Host Executor remains the runtime candidate.

Each run keeps a private build log and LLVM inspection output. A successful receipt includes host tool versions, the FX source lock and the SHA-256 of the four PE DLLs and AArch64 WineMetal Unix library. The checks cover PE hybrid metadata, ARM64X fixups, key Direct3D exports, ELF machine and type, WineMetal call-table symbols and the glibc version ceiling. Inspect the PE import tables and ELF needed libraries against the actual installed Valve Proton ARM64 depot and its Runtime before installing. The upstream container has a pinned base image but installs Debian toolchain packages from its configured APT repository, so bit-for-bit reproducibility depends on recording and locking those resolved package versions.

Use the tested upstream targets and sources before considering changes. Verify Steam tool selection, actual loaded modules, WMTR protocol behavior and Metal presentation separately. See the [runtime acceptance criteria](../testing/acceptance.md).

## WineMetal client evidence

The [Linux ARM64 build](https://github.com/LSJOP/Proton-FX/actions/runs/46471247469) built and ran the upstream `wmtr_ntdll_test`. The downloaded ELF shared object is AArch64. It exports `__wine_unix_call_funcs` and `wmtr_debug_ping`, needs `libc.so.6` and `ld-linux-aarch64.so.1`, and requires GLIBC_2.17. Its SHA-256 is `748315e78f4ea0249a219af7b5557504cdf4524c3f61d0906fe6444e91019cc3`.

The signed FX 1.9.17 Host Executor is arm64 Mach-O. Its `wmtr_host_abi_version` implementation returns 1, and its SHA-256 is `e5cfc48ac8a8dd71b809ad6d709f14c2ee38a89ba40a774d5ca9947086b866f4`. The client uses the pinned release's WMTR wire version 2. These are distinct ABI layers. The upstream test uses an ntdll stand-in. Host/Guest transport compatibility and presentation still require a real FX run.

The [repeat Linux build](https://github.com/LSJOP/Proton-FX/actions/runs/46471707225) produced the same WineMetal SHA-256. It also compiled the pinned FX DX11 device/readback probe as Windows x86-64 PE32+. The probe SHA-256 is `c652fa1ecf863f5034fcb32bb25fe926b15e04380aec079156d4876614ed2d50`. Both downloads passed local checksum verification.

Use `python3 scripts/assemble_native_dxmt.py PE_ARTIFACT_DIR CLIENT_ARTIFACT_DIR PAYLOAD_NAME` to verify the separate builds' FX source pins and checksums, then invoke upstream's `dxmt-payload-arm64ec` target. The result stays in local artifact storage with a new payload receipt.

The original [macOS 26 PE run](https://github.com/LSJOP/Proton-FX/actions/runs/46471319351) waited over five minutes without a runner assignment. The [macOS 15 ARM64 retry](https://github.com/LSJOP/Proton-FX/actions/runs/46472471099) acquired a runner and completed dependency preparation. Both paths use the same official FX target and source pin. A Linux-only port of this target would require matching Metal artifacts and replacing the pinned macOS Rosetta winebuild and LLVM-MinGW with verified Linux-hosted equivalents.

## CI and artifact reuse

Use existing Actions workflows and caches. Documentation and rules need only consistency checks. Do not trigger App or component builds for them. For other changes, select affected inputs, including real changes to a proposed merge result. Build one Stable candidate and sign each required artifact once. Reuse identical signed, accepted artifacts and matching successful stages. Skip parallel Beta builds and signing. Retire unused jobs, obsolete targets and duplicate compilation without discarding failure evidence or active coverage. Exclude the old FXFG payload, Presenter and dedicated tests from routine work. Retain historical release and rollback assets for both channels.

Apply the [shared Actions policy](https://github.com/LSJOP/helldivers2-fx-launcher/blob/dev/dot/docs/development/ACTIONS_MAINTENANCE.md). Switch automatically to the local Mac mini after an ARM64 job has queued for more than 10 minutes, or immediately on confirmed runner shortage. Never submit a duplicate. Preserve the exact commit, locks, toolchain requirements, architecture, deployment target, configuration, signatures and verification. Do not add separate approvals or release gates.

Wine Unix, Wine Server and x86-64 PE builds use the pinned Steam Runtime SDK on Linux x86-64. FEX and WineMetal use Linux ARM64. The official Native DXMT ARM64EC and ARM64X PE recipe uses Apple Silicon macOS. FEX dispatch experiments share compiler cache entries when the compiler and inputs match. Native PE caches Homebrew downloads. The Wine runtime probes cache the pinned JE archive and accept existing server, VProt and XInput run IDs. Component builds retain artifacts for 30 days and the runtime probe evidence for 14 days.

Use macOS for representative FX, Steam and Metal runtime measurements. Use the [validation scopes](../testing/acceptance.md) to select the required evidence and reuse results for unchanged inputs.

### CI review · 2026-12-04

Checks succeeded on both `dev/core` and `main` for the identical `75c49e4` source. That historical review identified redundant unit-test discovery for documentation and tags. Follow the scoped rules above. A change anywhere in `manifests/upstreams.json` triggers both Native DXMT jobs, and the shared FEX syscall base patch triggers both dependent labs. Review component-input detection before dropping any build. Stable already packages the retained, checksum-locked Wine input.

## Compatible and project versions

The root [VERSION](../../VERSION) defines the shared SemVer. Major versions signal major architecture changes or a stable product milestone. Minor versions carry core improvements, substantial component updates or verified ARM migrations. Patch versions cover fixes. The optional SemVer prerelease suffix identifies alpha, beta and release candidates. Bump it when an independent milestone has evidence. Use the generated `git_tag` and project version for internal Git tags and any future release record.

The [Compatible source and component record](../../manifests/compatible.json) identifies the tested JE and Wine, FX, DXMT, WineMetal, Steam Runtime and RF translator. The RF binary and Compatible graphics provenance have limits noted in the record. Keep these external dependencies in DEV. The build artifact pins SDK and source identity and contains the patched x86-64 Unix module and its control. The version tool creates `build-manifest.json` and `SHA256SUMS`. The [private packaging job](../../.github/workflows/checks.yml) runs only on an explicit `package=true` dispatch in a private repository. Keep the [public Stable tag workflow](../../.github/workflows/stable.yml) separate. Never create a release tag to run a routine check. The package pulls the locked successful Wine build by run ID, checks its receipt and module SHA-256, includes the patch sources and Wine license, and emits the archive and its checksum. CI retains the package for 90 days. A manual package check uses the selected commit and an artifact name ending in `-check`. Preserve verified packages under ignored local storage for long-term rollback. When a CI build receipt has expired, use a preserved verified build with `scripts/package_compatible.py`.

### Standalone Compatible installation

The private `proton-fx-<version>-compatible-installer.tar.gz` contains the installer, the locked Wine module, the title profile, upstream identity and license records, and SHA-256 files. Verify the archive sidecar and its extracted `SHA256SUMS` before use. Keep one cached copy of the original upstream Proton-JE archive from the component lock and an independently supplied, hash-matching RF FEX payload tree. The installer obtains the five DXMT and WineMetal inputs from the read-only signed FX layer and uses Steam Linux Runtime 4 (AppID 4183110) from Steam. Install Runtime 4 through Steam if it is missing. The private package contains no FX layer, Steam Runtime depot or RF binaries.

Authenticate the bound DEV Guest, ensure the game has exited, and stop Steam before installing or exchanging tools. Use the current Guest boot ID and absolute input paths. Outside the bound DEV environment, use the explicit `--fx-guest` option after authenticating the intended FX Guest and confirming its signed read-only layer.

```bash
python3 manage_compatible.py install --boot-id "$boot" --archive "$je_archive" --rf-fex "$rf_tree"
python3 manage_compatible.py check --boot-id "$boot"
```

The installer extracts from the verified upstream archive instead of copying an installed tool. It stages Wine and wineserver, verified RF FEX, FX's native-loader DXMT transforms and WineMetal under its own tool directory. The nested layout keeps the FX graphics watcher out of its renderer files. Start FX with D3D11 on Metal enabled so the Guest can use the host WMTR service. Start Steam and choose **Proton-FX Compatible v0.3.0** from the game's Compatibility menu. The stable tool ID is `proton-fx-compatible-reclaim`. The game's existing `-proton-fx-reclaim` Prefix remains separate. The shorter private path used by RF FEX resolves to that same Prefix. The tool passes `--use-d3d11` automatically for AppID 553850's game executable, keeps other arguments and skips Steam's prerequisite installers. Steam and the FX host keep ownership of game files and Metal services.

- To update, use the new verified installer and its locked inputs with `install`. The stage must pass integrity checks before switching the registered tool. `rollback` exchanges the active version with its immediate predecessor. Earlier retained tool trees are outside Steam discovery.
- Before retiring Compatible, restore and verify the previously recorded working mapping. The historical JE ID `proton-je-11.0-20261014-3-dxmt-local` applies only when it is the verified rollback for this target. The DEV helper `select_compatible.py --boot-id "$boot" --tool TOOL_ID` exchanges AppID 553850's mapping with Steam stopped and does not change the title's launch options.
- `disable` moves Compatible outside discovery, `enable` restores it, and `uninstall` removes the managed active or disabled installation. These commands keep the Prefix and original JE. Preserve available predecessor builds and Steam selection before cleanup.
- Native retains `proton_fx_native_experimental` and `-proton-fx-native`. Use `python3 manage_native_overlay.py label --boot-id "$boot"` to refresh an existing verified installation's label.

## Upstream FEX Steam control

The private [ARM64 workflow](../../.github/workflows/fex-upstream-control.yml) builds the official FEX-2611.1 commit with Steam integration, Clang 19 and an ARMv8-A generic target. It builds FEX, FEXServer, FEXCompatTool, FEXServerManager and FEXGetConfig, then checks a static x86-64 smoke executable. It records upstream Git and submodule identities, resolved package versions, CMake settings and ELF ABI information. The default manual run builds once. Select the reproducibility option for two fresh builds and a SHA-256 comparison. Ubuntu package resolution can change between runs. A paired result establishes repeatability for the inputs captured by those jobs.

This is a Steam integration control for an authorized compatibility test. The historical game-tested RF build also includes downstream source changes and uses a different build environment. Preserve that binary as the rollback. The public RF source-family lab used Clang 18.1.3 and Steam integration disabled. Its pre-bridge stall leaves the cause among several differing inputs.

For TSO, run [probe_guest_tso.py](../../scripts/probe_guest_tso.py) as native Python in the bound offline AArch64 Guest. It reads the default model, requests TSO in a disposable thread and reads back that thread and its child. Exit status checks that the caller's model was preserved. Inspect the JSON return values and errno for capability. Verify FEX startup separately during an ordinary non-game workload, since kernel capability alone establishes no per-process policy.


## Public CI and release inputs

Component workflows build and run in-job probes on standard hosted runners. The experimental binary upload steps require a private repository. Public logs retain the check result. A multi-artifact probe that needs historical experiment binaries uses the SHA-256 archived inputs and requires a separate publication decision before running from public artifacts.

Large component workflows run from `dev/core` for affected paths. Syncing verified inputs to `main` reuses those results. The public Compatible Wine job builds only the timed-wait candidate, reuses the pinned Proton-JE archive and the exact v0.3.1 Wine module for its control, and retains the candidate alongside its corresponding Wine source. DEV determines ARM64 FEX and game applicability before promotion.

After explicit authorization to publish a new Proton-FX Stable version, stage the validated Wine ELF, provenance, corresponding CI source archive and checksum list on the unpublished release draft. Push the matching immutable tag from main. The tag job verifies the ELF and source archive against the component lock, signs the checksums, uploads the five release assets and removes the temporary draft input before publication. The workflow verifies the published files via anonymous URLs. The release signer secret is scoped to the tag-only environment. Use the [acceptance guide](../testing/acceptance.md) to decide whether a runtime or upgrade check is needed for the affected release path.
