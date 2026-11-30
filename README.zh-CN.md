# Proton-FX

面向 Apple Silicon Mac 和 FX Steam Launcher 的独立 Steam Compatibility Tool，处于研发阶段。Native 路线组合 ARM64 Wine、ARM64EC/ARM64X、FEX、DXMT、AArch64 WineMetal 与 FX Host Executor。DX12 以 Vulkan 路线为候选。首款验收游戏为 HELLDIVERS 2。HD2FXNative 是独立启动器，未来可对接部署和更新。

当前仓库包含研究记录及静态检查。Native 游戏、音频、麦克风、多人和性能均待实机验证。运行 `python3 scripts/check_project.py` 与 `python3 -m unittest discover -s tests` 执行本地检查。详见[架构](docs/architecture/native.md)、[构建](docs/development/build.md)、[验收](docs/testing/acceptance.md)、[状态](PROJECT_STATUS.md)及[上游声明](THIRD_PARTY_NOTICES.md)。
