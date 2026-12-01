# Compatibility and graphics architecture

**Proton-FX Compatible** uses the existing Proton-JE, RF FEX and x86_64 DXMT toolchain for HELLDIVERS 2. **Proton-FX Native** uses Valve Proton ARM64, ARM64EC FEX, ARM64X DXMT and AArch64 WineMetal. These names describe development routes.

Steam in an ARM64 FX SteamOS guest selects Valve Proton ARM64 and the FX ARM64EC Overlay. ARM64 Wine executes directly in the guest. FEX translates x86_64 game code. D3D11/DXGI enter via DXMT ARM64X PE, then AArch64 WineMetal uses WMTR to reach the FX Host Executor and Metal. DX12 follows VKD3D-Proton and the FX Vulkan path. Prove module architecture and rendering per run.

Keep the stock Steam tool intact and isolate each compatibility tool and prefix. Prefer FX's official payload and minimal integration changes.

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

Steam installed Valve EAC Runtime app 1826330 in DEV, build 10437216, depot 1826331. The installed bridge libraries identify as i386 and x86_64 ELF. The runtime package is available under ARM64 Steam and supplies the x86 Wine route. The installed package contains no AArch64 bridge. [Valve EAC bridge recipe](https://github.com/ValveSoftware/Proton/blob/proton-11.0-3/Makefile.in)
