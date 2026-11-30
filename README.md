# Proton-FX

An independent Steam Compatibility Tool in development for Apple Silicon Macs running FX Steam Launcher. It targets ARM64 Wine, ARM64EC/ARM64X, FEX for x86_64 code and DXMT via AArch64 WineMetal and the FX Host Executor. Vulkan translation remains the DX12 candidate. HELLDIVERS 2 is the first acceptance title. HD2FXNative is a separate launcher and may integrate the tool in the future.

The initial repository contains research records and static checks. Native game compatibility, playback, microphones, multiplayer and performance remain unverified. Run `python3 scripts/check_project.py` and `python3 -m unittest discover -s tests` for local checks. See the [build workflow](docs/development/build.md), [runtime tests](docs/testing/acceptance.md), [architecture](docs/architecture/native.md), [status](PROJECT_STATUS.md) and [upstream notices](THIRD_PARTY_NOTICES.md).
