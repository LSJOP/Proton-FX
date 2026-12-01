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
