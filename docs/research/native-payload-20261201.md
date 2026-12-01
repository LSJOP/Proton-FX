# Native DXMT build and first offline boot · 2026-12-01

The PE and ELF builds use FX commit `30db882e366ec0eb0b8ca16524ff43fb26c7eb03`. The PE job ran Apple Silicon macOS 15 and Xcode 16.4. The Linux job used the official pinned ARM64 Debian client build. The host build assembled the outputs with the official `dxmt-payload-arm64ec` target, then verified all five digests.

| Component | SHA-256 |
| --- | --- |
| AArch64 WineMetal ELF | `748315e78f4ea0249a219af7b5557504cdf4524c3f61d0906fe6444e91019cc3` |
| D3D10Core PE | `4f9c0900b5bb8936bf7e8339a227f3d4f8102042cea24a0ba0aa4a52bf02e152` |
| D3D11 PE | `30c36ac017b0c6404ab8c8d07a182de2f9067f14619ff946cf43ee2fe8dd2ede` |
| DXGI PE | `5994fb10bfad520c54a4621053dd5646eabf3d44719af39a143933a391d70cc2` |
| WineMetal PE | `9240ee818d9c6e8bb3884fcc9dc19cb89e81fba3969c48d0ba12995d867efe36` |

The 2026-12-02 DEV readback matched the pinned build receipts and the inspected ARM64X/ARM64EC views. Each installed graphics DLL matched the official FX overlay transformation. Both installed views of WineMetal PE and the AArch64 Unix client matched the built payload. See the [current FX binding](../environment/isolation.md).

All four DLLs report ARM64X machine `0xA64E`, CHPE metadata and ARM64X fixups. The reports show the embedded ARM64EC view `0xA641`. Direct3D exports and Windows imports were inspected. WineMetal PE imports ntdll and the Windows CRT. The ELF dynamic ABI and signed Host Executor were examined in the [build record](../development/build.md). Actual Guest loader, WMTR handshake and Metal presentation remain open. [PE job](https://github.com/LSJOP/Proton-FX/actions/runs/46472471099) · [ELF job](https://github.com/LSJOP/Proton-FX/actions/runs/46471707225)

FX's 12 stock overlay tests passed. The real assembled payload passed install, repeated install, checksum readback and disable on a synthetic Valve directory layout. The prefix routing and tamper rejection were also exercised on a fixture.

The offline DEV boot used four vCPUs and 6 GiB. The FX process opened the expected DEV inode, and the Guest reached multi-user, mounted /home and exposed a serial login. Networking, SSH and host sharing were disabled. A graceful shutdown request led to Guest unmount and FX exit. The BASELINE inode and mtime stayed unchanged while the DEV image mtime advanced. This demonstrates observed offline isolation; separate SSH trust, Steam Cloud handling, recovery and the game baseline remain open.

A second offline start evaluated serial access. The getty prompt appeared, but the attempted terminal session did not reach password authentication. FX exited after the normal shutdown request. Swap was stable at 19,881.56 MiB around the first boot and later reached 22,215.88 MiB around the serial retry. The host reported normal pressure at the final sample, but the increased swap under the reduced VM allocation warrants deferring a heavier networked game run. No experimental payload was written to DEV.
