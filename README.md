# Proton-FX

An independent Steam compatibility tool for Apple Silicon Macs running FX Steam Launcher. [VERSION](VERSION) is the shared project version for Compatible and Native.

**Compatible 0.3.3-beta.1 · HD2FXNative 1.6.1-beta.10** targets FX 1.12.1
and DX11/DXMT. Install the Beta launcher and select Proton-FX with the game
closed. It includes this signed Compatible package, supplies the pinned JE/RF
inputs and verifies the Guest tool before enabling the matching Host. Steam
Runtime 4 is required. Existing 0.3.2 installations are upgraded in place with
rollback. The archive here is the launcher's integration input, not an App
or a standalone FXFG installer. No extra component download is needed.
MetalFX defaults to off. Quality mode remains experimental.

**Compatible v0.3.0** assembles an independent versioned Steam tool from the locked JE archive, RF FEX, the FX layer’s DXMT and WineMetal, and the previously verified Wine module. It enables DX11 automatically for HELLDIVERS 2 (553850). The earlier v0.2.0 gameplay and performance results describe the legacy installation.

**Compatible v0.2.0** combines Wine thread-stack reclamation and lazy page-protection metadata allocation on Proton-JE with the gameplay-tested historical RF FEX and x86-64 DXMT. On DEV it passed official HELLDIVERS 2 EAC, reached the bridge, and supported movement, menus, audio, normal close and relaunch. The v0.1.0 Compatible overlay and original Proton-JE remain available for rollback. Long-session memory and swap effects are open.

**Native Experimental** preserves Valve Proton ARM64, Wine ARM64EC, FEX, ARM64X DXMT and AArch64 WineMetal. GPU readback and Metal window presentation passed. HELLDIVERS 2 currently stops at EAC 206 on this route.

Project tags and build records are internal. See [build and installation](docs/development/build.md), [architecture](docs/architecture/native.md), [runtime evidence](docs/testing/acceptance.md), [status](PROJECT_STATUS.md) and [third-party notices](THIRD_PARTY_NOTICES.md). [简体中文](README.zh-CN.md)

### Downloads and integration

- [Compatible Stable releases](https://github.com/LSJOP/Proton-FX/releases/latest) provides the signed v0.3.2 installer and corresponding source.
- [HELLDIVERS 2 FX Launcher](https://github.com/LSJOP/helldivers2-fx-launcher) integrates the Compatible tool. See the [launcher interface](docs/integration/launcher-integration.md) and [third-party notices](THIRD_PARTY_NOTICES.md).
