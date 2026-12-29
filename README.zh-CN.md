# Proton-FX

面向运行 FX Steam Launcher 的 Apple Silicon Mac 的独立 Steam 兼容工具。Compatible 和 Native 共用 [VERSION](VERSION) 的项目版本号。

**Compatible 0.3.3 集成版**从经验证的 FX 1.14.0 或后续兼容版本的只读层获取 DXMT 和 WineMetal。启动器自动管理 Steam 工具，呈现由 FX 负责。独立 Stable 下载仍为 v0.3.2。参见[启动器接口](docs/integration/launcher-integration.md)。

**Native Experimental** 保留 Valve Proton ARM64、Wine ARM64EC、FEX、ARM64X DXMT 和 AArch64 WineMetal。GPU 读回和 Metal 窗口呈现已通过验证。《HELLDIVERS 2》在此路线仍遇到 EAC 206。

项目标签和构建记录供内部研发使用。参见[构建与安装](docs/development/build.md)、[组件架构](docs/architecture/native.md)、[实机证据](docs/testing/acceptance.md)、[项目状态](PROJECT_STATUS.md)和[上游许可](THIRD_PARTY_NOTICES.md)。[English](README.md)

### 下载与集成

- [Compatible Stable 下载](https://github.com/LSJOP/Proton-FX/releases/latest) 提供 v0.3.2 签名安装包及对应源码。
- [绝地潜兵2 FX启动器](https://github.com/LSJOP/helldivers2-fx-launcher) 接入 Compatible。参见[启动器接口](docs/integration/launcher-integration.md)和[第三方声明](THIRD_PARTY_NOTICES.md)。
