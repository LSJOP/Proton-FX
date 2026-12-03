# Native DXMT build

Use the [bound DEV FX and disk](../environment/isolation.md) for runtime work. The installed signed FX 1.9.17 test layer provides the Overlay installer and x86-64 DXMT payloads. The Native client build uses the same FX release commit as the Host Executor. Builds are independent of Guest validation. Install into the bound DEV Guest once the target paths are isolated. [FX v1.9.17 release](https://github.com/fxgl/steamac/releases/tag/v1.9.17)

The private GitHub Actions workflows split the build across Linux ARM64 and macOS ARM64. Linux runs the official `fetch client-arm64` target in the pinned ARM64 Debian container. macOS runs `python3 scripts/build_native_dxmt.py --pe-only` using Xcode. The PE workflow runs automatically on source-lock changes and is available on demand for recipe changes. Reuse existing artifacts when their inputs and the components under test are unchanged.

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

Static checks run on the maintained branches and pull requests. Component or probe source changes on `dev/core` trigger the corresponding workflow. For CI recipe changes or a new upstream control input, dispatch the affected workflow once. Merges into `main` run static checks. Workflow concurrency cancels superseded work on the same ref.

Wine Unix, Wine Server and x86-64 PE builds use the pinned Steam Runtime SDK on Linux x86-64. FEX and WineMetal use Linux ARM64. The official Native DXMT ARM64EC and ARM64X PE recipe uses Apple Silicon macOS. FEX dispatch experiments share compiler cache entries when the compiler and inputs match. Native PE caches Homebrew downloads. The Wine runtime probes cache the pinned JE archive and accept existing server, VProt and XInput run IDs. Component builds retain artifacts for 30 days and the runtime probe evidence for 14 days.

Use macOS for representative FX, Steam and Metal runtime measurements. Use the [validation scopes](../testing/acceptance.md) to select the required evidence and reuse results for unchanged inputs.

## Compatible and project versions

The root [VERSION](../../VERSION) defines the shared SemVer. Major versions signal major architecture changes or a stable product milestone. Minor versions carry core improvements, substantial component updates or verified ARM migrations. Patch versions cover fixes. The optional SemVer prerelease suffix identifies alpha, beta and release candidates. Bump it when an independent milestone has evidence. Use the generated `git_tag` and project version for internal Git tags and any future release record.

The [Compatible source and component record](../../manifests/compatible.json) identifies the tested JE and Wine, FX, DXMT, WineMetal, Steam Runtime and RF translator. The RF binary and Compatible graphics provenance have limits noted in the record. Keep these external dependencies in DEV. The build artifact pins SDK and source identity and contains the patched x86-64 Unix module and its control. The version tool creates `build-manifest.json` and `SHA256SUMS`. A new internal version tag matching `VERSION` triggers private Compatible packaging in the static-check workflow. The package pulls the locked successful Wine build by run ID, checks its receipt and module SHA-256, includes the patch sources and Wine license, and emits the archive and its checksum. CI retains the package for 90 days. A manual package check uses the selected commit and an artifact name ending in `-check`. Preserve verified packages under ignored local storage for long-term rollback. When a CI build receipt has expired, use a preserved verified build with `scripts/package_compatible.py`.

For a DEV install, copy `scripts/dev_steam.py`, `scripts/protonfx_version.py`, `scripts/manage_compatible.py`, `scripts/manage_native_overlay.py`, `manifests/compatible.json` and `VERSION` into one private tools directory. Use the bound offline Guest and stop its Steam session during app registration.

- Compatible uses the existing `proton-fx-compatible-reclaim` ID and `-proton-fx-reclaim` Prefix suffix. Run `python3 manage_compatible.py install --boot-id BOOT_ID --module PATCHED_NTDLL`. For an installed byte-identical candidate, omit `--module` to adopt the existing files. `check` verifies the installed module and registration. A later version can supply its separately verified module and updated source lock.
- Use Steam's Compatibility menu to return to `proton-je-11.0-20261014-3-dxmt-local`. `disable` moves Compatible outside Steam discovery and `enable` restores the same verified tool. The Prefix stays on DEV. Neither operation changes the application mapping automatically.
- Native retains `proton_fx_native_experimental` and `-proton-fx-native`. Use `python3 manage_native_overlay.py label --boot-id BOOT_ID` to refresh an existing verified installation's label. The existing install and integrity-check operations also use the project label.

## Upstream FEX Steam control

The private [ARM64 workflow](../../.github/workflows/fex-upstream-control.yml) builds the official FEX-2611.1 commit with Steam integration, Clang 19 and an ARMv8-A generic target. It builds FEX, FEXServer, FEXCompatTool, FEXServerManager and FEXGetConfig, then checks a static x86-64 smoke executable. It records upstream Git and submodule identities, resolved package versions, CMake settings and ELF ABI information. The default manual run builds once. Select the reproducibility option for two fresh builds and a SHA-256 comparison. Ubuntu package resolution can change between runs. A paired result establishes repeatability for the inputs captured by those jobs.

This is a Steam integration control for an authorized compatibility test. The historical game-tested RF build also includes downstream source changes and uses a different build environment. Preserve that binary as the rollback. The public RF source-family lab used Clang 18.1.3 and Steam integration disabled. Its pre-bridge stall leaves the cause among several differing inputs.

For TSO, run [probe_guest_tso.py](../../scripts/probe_guest_tso.py) as native Python in the bound offline AArch64 Guest. It reads the default model, requests TSO in a disposable thread and reads back that thread and its child. Exit status checks that the caller's model was preserved. Inspect the JSON return values and errno for capability. Verify FEX startup separately during an ordinary non-game workload, since kernel capability alone establishes no per-process policy.
