# Proton-FX

面向运行 FX Steam Launcher 的 Apple Silicon Mac 的独立 Steam 兼容工具。Compatible 和 Native 共用 [VERSION](VERSION) 的项目版本号。

**Compatible v0.3.0** 使用锁定的 JE 原始归档、RF FEX、FX 层的 DXMT 与 WineMetal，以及已验证的 Wine 模块，独立注册为 Steam 兼容工具，并为《绝地潜兵 2》（553850）自动启用 DX11。此前 v0.2.0 的实机和性能结果对应旧安装方式。

**Compatible v0.2.0** 在 Proton-JE 上集成 Wine 线程栈回收与页保护表按需分配，并使用已经验证的历史 RF FEX 和 x86-64 DXMT。在 DEV 中通过《HELLDIVERS 2》官方 EAC，验证了舰桥移动、菜单、音频、正常退出与重复启动。v0.1.0 Compatible 和原版 Proton-JE 可用于回退。长时间游戏的内存和 Swap 影响仍待验证。

**Native Experimental** 保留 Valve Proton ARM64、Wine ARM64EC、FEX、ARM64X DXMT 和 AArch64 WineMetal。GPU 读回和 Metal 窗口呈现已通过验证。《HELLDIVERS 2》在此路线仍遇到 EAC 206。

项目标签和构建记录供内部研发使用。参见[构建与安装](docs/development/build.md)、[组件架构](docs/architecture/native.md)、[实机证据](docs/testing/acceptance.md)、[项目状态](PROJECT_STATUS.md)和[上游许可](THIRD_PARTY_NOTICES.md)。[English](README.md)

### 下载与集成

- [Compatible Stable 下载](https://github.com/LSJOP/Proton-FX/releases/latest) 提供 v0.3.1 签名安装包及对应源码。
- [绝地潜兵2 FX启动器](https://github.com/LSJOP/helldivers2-fx-launcher) 接入 Compatible。参见[启动器接口](docs/integration/launcher-integration.md)和[第三方声明](THIRD_PARTY_NOTICES.md)。
