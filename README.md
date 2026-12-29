# Proton-FX

An independent Steam compatibility tool for Apple Silicon Macs running FX Steam Launcher. [VERSION](VERSION) is the shared project version for Compatible and Native.

**Compatible 0.3.3 integration** uses the verified FX 1.14.0 or later layer for DXMT and WineMetal. The launcher manages the Steam tool and keeps FX in charge of presentation. The standalone Stable download remains v0.3.2. See the [launcher contract](docs/integration/launcher-integration.md).

**Native Experimental** preserves Valve Proton ARM64, Wine ARM64EC, FEX, ARM64X DXMT and AArch64 WineMetal. GPU readback and Metal window presentation passed. HELLDIVERS 2 currently stops at EAC 206 on this route.

Project tags and build records are internal. See [build and installation](docs/development/build.md), [architecture](docs/architecture/native.md), [runtime evidence](docs/testing/acceptance.md), [status](PROJECT_STATUS.md) and [third-party notices](THIRD_PARTY_NOTICES.md). [简体中文](README.zh-CN.md)

### Downloads and integration

- [Compatible Stable releases](https://github.com/LSJOP/Proton-FX/releases/latest) provides the signed v0.3.2 installer and corresponding source.
- [HELLDIVERS 2 FX Launcher](https://github.com/LSJOP/helldivers2-fx-launcher) integrates the Compatible tool. See the [launcher interface](docs/integration/launcher-integration.md) and [third-party notices](THIRD_PARTY_NOTICES.md).
