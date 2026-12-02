# Proton-FX

面向运行 FX Steam Launcher 的 Apple Silicon Mac 的独立 Steam 兼容工具。Compatible 和 Native 共用 [VERSION](VERSION) 的项目版本号。

**Compatible** 是基于 Proton-JE、RF FEX、x86-64 DXMT 及 Wine 线程栈回收补丁的研发候选。它已在 DEV 通过《HELLDIVERS 2》官方反作弊验证、进入舰桥并正常退出。原版 Proton-JE 保留为稳定回退版本。长时间运行的物理内存和 Swap 收益仍待验证。本轮重建的 FEX 对照版与 L1 补丁版均通过 EAC，随后在进入舰桥前停滞。v0.1.0 继续使用已通过游戏验证的 RF 二进制。

**Native Experimental** 保留 Valve Proton ARM64、Wine ARM64EC、FEX、ARM64X DXMT 和 AArch64 WineMetal。GPU 读回和 Metal 窗口呈现已通过验证。《HELLDIVERS 2》在此路线仍遇到 EAC 206。

项目标签和构建记录供内部研发使用。参见[构建与安装](docs/development/build.md)、[组件架构](docs/architecture/native.md)、[实机证据](docs/testing/acceptance.md)、[项目状态](PROJECT_STATUS.md)和[上游许可](THIRD_PARTY_NOTICES.md)。[English](README.md)
