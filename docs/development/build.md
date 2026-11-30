# Native DXMT build

The [FX v1.9.17 release](https://github.com/fxgl/steamac/releases/tag/v1.9.17) and the installed signed 1.9.17 test layer provide the Overlay installer and x86-64 DXMT payloads. The Native client build uses the same FX release commit as the Host Executor. BUILD is independent of Level 00. Keep the resulting payload out of a real Guest until Level 00 passes.

On Apple Silicon macOS, use Xcode with the Metal toolchain, Rosetta, Homebrew's meson, ninja, cmake, pkgconf and zstd, and a Docker Linux ARM64 runtime. Leave enough disk space and wait for normal host memory pressure before building.

```sh
python3 scripts/build_native_dxmt.py --preflight
python3 scripts/build_native_dxmt.py
```

The runner uses the FX commit in the [source manifest](../../manifests/upstreams.json) and calls the upstream `fetch pe-arm64ec client-arm64 payload-arm64ec` sequence. The FX checkout, its download and compiler caches, and the assembled payload remain under local BUILD storage. Upstream verifies the DXMT source, headers, LLVM-MinGW and Wine 11.2 linker inputs, and runs its Linux client test against an ntdll stand-in. The signed installed FX Host Executor remains the runtime candidate.

Each run keeps a private build log and LLVM inspection output. A successful receipt includes host tool versions, the FX source lock and the SHA-256 of the four PE DLLs and AArch64 WineMetal Unix library. The checks cover PE hybrid metadata, ARM64X fixups, key Direct3D exports, ELF machine and type, WineMetal call-table symbols and the glibc version ceiling. Inspect the PE import tables and ELF needed libraries against the actual installed Valve Proton ARM64 depot and its Runtime before installing. The upstream container has a pinned base image but installs Debian toolchain packages from its configured APT repository, so bit-for-bit reproducibility depends on recording and locking those resolved package versions.

Use the tested upstream targets and sources before considering changes. Verify Steam tool selection, actual loaded modules, WMTR protocol behavior and Metal presentation separately. See the [runtime acceptance criteria](../testing/acceptance.md).
