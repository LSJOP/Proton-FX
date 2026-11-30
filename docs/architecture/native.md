# Native architecture

Steam in an ARM64 FX SteamOS guest selects Valve Proton ARM64 and the FX ARM64EC Overlay. ARM64 Wine executes directly in the guest. FEX translates x86_64 game code. D3D11/DXGI enter via DXMT ARM64X PE, then AArch64 WineMetal uses WMTR to reach the FX Host Executor and Metal. DX12 follows VKD3D-Proton and the FX Vulkan path. Prove module architecture and rendering per run.

Keep the stock Steam tool intact and isolate each compatibility tool and prefix. Prefer FX's official payload and minimal integration changes.
