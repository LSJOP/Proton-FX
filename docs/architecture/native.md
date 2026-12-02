# Compatibility and graphics architecture

**Proton-FX Compatible** uses the existing Proton-JE, RF FEX and x86_64 DXMT toolchain for HELLDIVERS 2. **Proton-FX Native** uses Valve Proton ARM64, ARM64EC FEX, ARM64X DXMT and AArch64 WineMetal. These names describe development routes.

Steam in an ARM64 FX SteamOS guest selects Valve Proton ARM64 and the FX ARM64EC Overlay. ARM64 Wine executes directly in the guest. FEX translates x86_64 game code. D3D11/DXGI enter via DXMT ARM64X PE, then AArch64 WineMetal uses WMTR to reach the FX Host Executor and Metal. DX12 follows VKD3D-Proton and the FX Vulkan path. Prove module architecture and rendering per run.

Keep the stock Steam tool intact and isolate each compatibility tool and prefix. Prefer FX's official payload and minimal integration changes.

## Component inventory and migration order

The table uses the signed FX 1.9.17 host files, an authenticated offline DEV inventory on 2026-12-02, prior Compatible Steam launches and the checked Native payload. Installed files and runtime evidence are identified separately.

| Component | Compatible architecture and dependency | Native option and expected value |
| --- | --- | --- |
| macOS FX worker, WMTR Host Executor and Metal | ARM64 Mach-O. The signed WMTR dylib links Metal, MetalFX and QuartzCore. Both routes use the same native host side through guest transport. | Already native. Isolate device allocation and presentation costs when profiling. |
| SteamOS Guest | AArch64 kernel and userland. Live Steam, steamwebhelper and PipeWire process executables are AArch64 ELF. The installed Gamescope executable is AArch64 ELF. | Already native and shared by both routes. Independent upstream native guest services do not need migration. |
| Steam Linux Runtime and Proton launcher | Runtime 4 begins with shell and pressure-vessel orchestration. Compatible supplies the x86-64 ELF loader and glibc for Wine through FEX. Proton-JE's `proton` entry point is Python. | ARM64 Runtime 4 uses its AArch64 ELF loader for native Wine. Native orchestration is separable from the x86-64 ELF userland, which must remain available while running x86-64 Wine. A launcher script swap has low expected gameplay value. |
| RF FEX | FEXCompatTool, FEX and FEXServer are AArch64 ELF. FEX dynarec translates the x86-64 application and Wine Unix code. Its ELF dependencies include native glibc and libstdc++. | Translator host code is already native. Upstream translator improvements can be tested independently under the same x86-64 ABI. Wine's ARM64EC FEX path uses the native Wine process and matching PE support. Profiling is needed to measure either route's CPU cost. |
| Wine Unix loader, ntdll and wineserver | x86-64 ELF. The Unix `ntdll.so` depends on libc and libgcc_s, uses the Wine server protocol and hosts native Unix modules. | Migrate loader, ntdll, the matching Wine server protocol, runtime libraries and FEX integration as a compatible set. Making Wine Unix native can remove its translation cost. The current Linux EAC client blocks this set for HELLDIVERS 2. |
| Wine PE and Wine Unix library calls | AMD64 PE `ntdll.dll` and x86-64 Wine PE components enter the Unix host through the matching Wine ABI. Game and launcher are AMD64 PE. | Pure Windows-side DLLs can be considered independently when an upstream AMD64-compatible ABI and loading path are available. Wine core PE and paired Unix libraries require the upstream ARM64EC stack. No independent ARM PE substitution is currently verified on the playable stack. |
| DXMT D3D11 and DXGI | AMD64 PE overlay imports `winemetal.dll`. The stock JE tool also contains Wine and x86 DXVK files. File presence alone does not prove which backend ran. | The verified Native graphics stack combines ARM64X DXMT with the matching ARM64/ARM64EC WineMetal PE and AArch64 Wine Unix module. Prior Native readback and window presentation demonstrate this group in isolation. CPU savings in the game remain open. |
| WineMetal | AMD64 PE shim and x86-64 ELF `winemetal.so`. The ELF depends on x86-64 glibc and loader. WMTR crosses the guest boundary to native host Metal. | Move the PE shim and matching Unix library with Wine and DXMT. AArch64 ELF cannot be loaded into the x86-64 Wine Unix process. This is the main graphics ABI constraint on progressive migration. |
| HELLDIVERS 2 and its security runtime | Game and official launcher are AMD64 PE. Valve's installed EAC bridge provides i386 and x86-64 ELF. The game's Linux EAC client uses x86-64. | Keep these binaries on their supported architecture. Changing only DXMT does not fix the Wine/EAC process boundary. Native gameplay requires upstream support. |

Retain the verified x86-64 execution route and prototype changes with one component or necessary ABI set at a time. Prioritize independent translator or runtime improvements at the existing ABI. For graphics and Wine, reuse the preserved upstream Native combination when its game security boundary can be validated. Record measured bridge frame time, RSS, CPU and Metal allocation before choosing a default.

ARM64EC executes ARM instructions with x64 calling conventions and requires a host process that supports that ABI. An ARM64X PE can carry classic ARM64 and ARM64EC views selected by that process's loader. The hybrid format leaves ELF loading to Wine Unix. [Microsoft ARM64EC ABI](https://learn.microsoft.com/en-us/windows/arm/arm64ec) · [Microsoft ARM64X PE format](https://learn.microsoft.com/en-us/windows/arm/arm64x-pe)

## HELLDIVERS 2 compatibility boundary

The first target is official EAC verification and playable bridge interaction. Choose the execution architecture per game and optimize after validating compatibility.

| Route | Evidence and scope |
| --- | --- |
| AArch64 Wine + ARM64EC FEX + ARM64X DXMT + AArch64 WineMetal | Native GPU and window rendering passed in DEV. HELLDIVERS 2 build 26568081 stopped during EAC Wine mapping with error 206. |
| x86_64 Proton-JE and Wine through FEX + x86_64 DXMT and WineMetal | Existing HELLDIVERS 2 gameplay route. The ARM64 Guest and Metal Host Executor stay native. Keep this tool and prefix available as the compatibility route. |
| x86_64 Wine + ARM64X DXMT + AArch64 WineMetal | FX's ARM64EC installer requires an AArch64 Wine Unix layout. The ARM64X PE contains hybrid Windows code, while the WineMetal Unix library must still match Wine's ELF process architecture. No shipped FX overlay was found for this pairing. Both supported DXMT routes use WMTR to the native Host Executor. |

### Upstream support reviewed on 2026-12-01

The DEV EAC bootstrapper downloaded the `linux64` module before failing. The diagnosis is a host-process ABI mismatch: the game provides an x86_64 Linux client module and this route uses AArch64 Wine. Epic excludes Linux ARM64 from its Anti-Cheat Client Interface. Valve's Proton 11.0-3 build rules have separate x86_64 and AArch64 Wine Unix targets, with x86_64 and i386 targets in the public EAC bridge recipe. [Epic Anti-Cheat platform support](https://dev.epicgames.com/docs/epic-online-services/trust-and-safety/anti-cheat-interfaces/anti-cheat-interfaces) · [Valve build rules](https://github.com/ValveSoftware/Proton/blob/proton-11.0-3/Makefile.in) · [FX diagnosis](https://github.com/fxgl/steamac/issues/36#issuecomment-6508215754)

FX issue #36 is open. It contains a stock x86_64 Proton Experimental and stock FEX report of error 210 and a separate community report of EAC 301 and gameplay with a different x86_64 FEX build. These results concern Wine running as an x86_64 process. A shipped fix for the ARM64EC route was not identified in Proton 11.0-3, FEX 2611.1, FX 1.9.17, Proton-JE 11.0-20261027b-2 or GE-Proton 11-15. GE publishes separate x86_64 and AArch64 builds. [Issue #36](https://github.com/fxgl/steamac/issues/36) · [Proton](https://github.com/ValveSoftware/Proton/releases/tag/proton-11.0-3) · [FEX](https://github.com/FEX-Emu/FEX/releases/tag/FEX-2611.1) · [FX](https://github.com/fxgl/steamac/releases/tag/v1.9.17) · [Proton-JE](https://github.com/jegglest/proton-je/releases/tag/proton-je-11.0-20261027b-2) · [GE-Proton](https://github.com/GloriousEggroll/proton-ge-custom/releases/tag/GE-Proton11-15)

On 2026-12-02 FX issue #36 remained open and the latest upstream FEX release was still 2611.1. The RF FEX project reports correcting stale translated state after a syscall retry under Linux Syscall User Dispatch for the matching Proton Experimental 20261027b build. That finding concerns the x86-64 Wine route and leaves the Linux ARM64 EAC client constraint open. DEV has yet to validate the isolated translator change against the newer JE release. [RF FEX findings](https://github.com/StonkGuy/eac-arm64-emulation-poc)

Steam installed Valve EAC Runtime app 1826330 in DEV, build 10437216, depot 1826331. The installed bridge libraries identify as i386 and x86_64 ELF. The runtime package is available under ARM64 Steam and supplies the x86 Wine route. The installed package contains no AArch64 bridge. [Valve EAC bridge recipe](https://github.com/ValveSoftware/Proton/blob/proton-11.0-3/Makefile.in)
