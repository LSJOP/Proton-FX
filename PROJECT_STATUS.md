# Project status

Phase 01 is archived and checksum-verified. Phase 02 identified the historical FX 1.9.17 DX11 image and created distinct BASELINE and DEV-NATIVE APFS clones. The source remains in place. DEV-NATIVE retains the historical configuration at clone time. Host memory pressure blocks a first boot and Level 00 has no live receipt.

FX Latest remains v1.9.17. Fresh inspection of the signed DEV layer found the official ARM64EC Overlay and only x86_64 DXMT payloads. The first Native candidate is Valve Proton ARM64 with the official FX ARM64EC Overlay and matching DXMT payload. The official AArch64 WineMetal client built on GitHub ARM64 Linux and passed its ntdll stand-in test. The split macOS ARM64 workflow builds PE independently of local Docker. The local host memory warning still blocks a DEV boot. Native module loading and HELLDIVERS 2 gameplay remain unverified.

See [storage](docs/environment/storage.md), [Level 00](docs/environment/level-00.md), [build](docs/development/build.md) and [roadmap](ROADMAP.md).
