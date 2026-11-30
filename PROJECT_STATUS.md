# Project status

Phase 01 is archived and checksum-verified. Phase 02 identified the historical FX 1.9.17 DX11 image and created distinct BASELINE and DEV-NATIVE APFS clones. The source remains in place. DEV-NATIVE retains the historical configuration at clone time. DEV-NATIVE passed a bounded offline boot and orderly filesystem unmount. Level 00 still requires authenticated SSH, account/cloud handling and the remaining isolation and recovery evidence.

FX Latest remains v1.9.17. Fresh inspection of the signed DEV layer found the official ARM64EC Overlay and only x86_64 DXMT payloads. The first Native candidate is Valve Proton ARM64 with the official FX ARM64EC Overlay and matching DXMT payload. The official AArch64 WineMetal client built on GitHub ARM64 Linux and passed its ntdll stand-in test. The macOS 15 ARM64 job built and verified all four ARM64X DLLs, and the official FX target assembled all five payload components locally. The experimental Steam tool has passed fixture validation. Native module loading and HELLDIVERS 2 gameplay remain unverified.

See the [Native build and offline boot record](docs/research/native-payload-20261201.md), [storage](docs/environment/storage.md), [Level 00](docs/environment/level-00.md), [build](docs/development/build.md) and [roadmap](ROADMAP.md).
