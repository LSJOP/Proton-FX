# Proton-FX

An independent Steam compatibility tool for Apple Silicon Macs running FX Steam Launcher. [VERSION](VERSION) is the shared project version for Compatible and Native.

**Compatible** is the development candidate based on Proton-JE, RF FEX, x86-64 DXMT and the Wine thread-stack reclamation backport. It passed the official HELLDIVERS 2 anti-cheat check, reached the bridge and closed normally on DEV. The original Proton-JE tool remains the stable rollback. Long-duration physical memory and swap effects remain open. Both rebuilt FEX candidates passed EAC and stalled before the bridge. Compatible v0.1.0 retains the gameplay-tested RF binary.

**Native Experimental** preserves Valve Proton ARM64, Wine ARM64EC, FEX, ARM64X DXMT and AArch64 WineMetal. GPU readback and Metal window presentation passed. HELLDIVERS 2 currently stops at EAC 206 on this route.

Project tags and build records are internal. See [build and installation](docs/development/build.md), [architecture](docs/architecture/native.md), [runtime evidence](docs/testing/acceptance.md), [status](PROJECT_STATUS.md) and [third-party notices](THIRD_PARTY_NOTICES.md). [简体中文](README.zh-CN.md)
