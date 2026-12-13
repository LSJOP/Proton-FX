# FX 1.11.0 双方案实机记录 · 2026-12-14

**建议保留 Proton-FX + DXMT。** 它进入单人舰桥并完成了 120 秒采样，关闭窗口后却出现错误报告。SteamMac D3DMetal 在 EAC 阶段停止，无法比较游戏性能。两套方案使用不同的兼容工具，不能把差异归因于图形后端。

## 实机条件与证据

- M4 Pro、24 GiB、macOS 27.2.1。隔离 DEV、SteamOS 0.4.5、8 vCPU、10 GiB、120 Hz、游戏 27243501。直接使用签名 FX worker，未运行 HD2FXNative。两边关闭 MetalFX，沿用全屏、60 FPS 上限和相同画质配置。两份设置文件 SHA-256 一致。仅通过 Steam 启动，未修改游戏或 EAC，未进行多人测试。
- 游戏渲染和屏幕设置、FX 启动参数均为 1920×1080。FX 会话报告的窗口为 1816×1022，未验证物理屏幕逐像素输出。B 仅验证了配置。
- A 采用 Proton-FX Compatible 0.3.3-beta.1。进程实际加载 DX11、DXGI 和 WineMetal，宿主加载原厂 WMTR。FX 本地会话缺少 gfx 字段，单靠启动器现有统计读取器无法认定后端。首次采集因串口脚本把读取次数当作时间上限而提前关机，已单独保留。修正为单调时钟后重新完整采样。
- B 使用 [FX 官方 GPTK](https://github.com/fxgl/steamac/releases/tag/v1.11.0)、本机 Apple 签名框架、Rosetta 和 Proton 11.0-3 ARM64。启动器的 DXMT 隔离目录不含 Proton 11。只为原厂注册脚本指定真实 DEV Steam 根目录后，Steam 加载了 SteamMac D3DMetal，使用独立的 553850-steamac-d3dmetal Prefix。日志只确认驱动查询创建 Neptune 上下文。EAC 下载 HTTP 200 后在 Wine 映射模块时返回 206。FX 将错误窗口记为已启动并统计 62.5 FPS，已排除。没有游戏性能数据，也没有证据表明 D3DMetal 渲染导致失败。

## A 的官方 WMTR 窗口

舰桥 HUD 出现后预热至少一个完整窗口。北京时间 04:52:43.661 至 04:54:43.705，连续四段，每段包含站立、前进、双向转镜和后退。资源采集从 04:52:44.19 起独立记录 120 秒。下表从 [FX 窗口数据](windows.csv) 生成。

|结束时间|秒|WMTR 平均 FPS|P50 FPS|FX 1% Low|>50 ms|>150 ms|最长 ms|
|---|---:|---:|---:|---:|---:|---:|---:|
|04:53:13.675|30|59.9|60.2|44.7|0|0|28|
|04:53:43.688|30|59.9|60.2|47.3|0|0|36|
|04:54:13.694|30|59.9|60.2|48.5|0|0|25|
|04:54:43.705|30|59.9|60.2|47.3|0|0|26|

四段平均值均为 59.9 FPS。FX 的 1% Low 取分桶 P99 的倒数。缺少逐帧时间戳，无法按[统一规范](../FX_BENCHMARK_PROTOCOL.md)重算最慢 1% 的均值、每秒极值或独立去重呈现率。下表保留这些空值。含过场的整场统计未混入舰桥数据，进入舰桥前另有一个窗口记录到 5361 ms 的最长间隔。

CPU 为 FX worker 每秒采样的多核合计，GPU 为全机 AGX 利用率。Host 为 worker 采样 RSS 峰值，不能代表虚拟机全部物理占用。Guest 为 MemTotal 减 MemAvailable，Swap 为全机增量。退出时出现 c0000409 和错误报告，未上传。Steam 包装进程返回 0，仍判定正常退出失败。

[原始结构化记录及证据哈希](trials.json) · [统一 CSV](comparison.csv)。下表由仓库导出脚本生成。原始日志和截图仅存本地。

## performance

| Metric | DXMT | D3DMetal | B − A | B vs A |
| --- | --- | --- | --- | --- |
| Original average FPS (FPS) | N/A | N/A | N/A | N/A |
| Actual presented FPS (FPS) | N/A | N/A | N/A | N/A |
| Median FPS (FPS) | N/A | N/A | N/A | N/A |
| Minimum FPS (FPS) | N/A | N/A | N/A | N/A |
| Maximum FPS (FPS) | N/A | N/A | N/A | N/A |
| 1% Low (FPS) | N/A | N/A | N/A | N/A |
| Mean frame time (ms) | N/A | N/A | N/A | N/A |
| P99 frame time (ms) | N/A | N/A | N/A | N/A |
| Longest frame time (ms) | 36 (A-launcher.log) | N/A | N/A | N/A |
| Stutters >50 ms (count) | 0 (A-launcher.log) | N/A | N/A | N/A |
| Stutters >150 ms (count) | 0 (A-launcher.log) | N/A | N/A | N/A |
| Stutters >50 ms per minute (count/min) | N/A | N/A | N/A | N/A |
| Stutters >150 ms per minute (count/min) | N/A | N/A | N/A | N/A |
| CPU mean (%) | 405.2675 (A-resources.jsonl) | N/A | N/A | N/A |
| GPU mean (%) | 88.7917 (A-resources.jsonl) | N/A | N/A | N/A |
| Host peak memory (GiB) | 3.4957 (A-resources.jsonl) | N/A | N/A | N/A |
| Guest peak memory (GiB) | 5.3707 (A-mem) | N/A | N/A | N/A |
| Swap delta (GiB) | 0.2131 (A-resources.jsonl) | N/A | N/A | N/A |
| Valid duration (s) | 120 (A-resources.jsonl) | N/A | N/A | N/A |

## Compatibility

| Check | DXMT | D3DMetal |
| --- | --- | --- |
| steam_launch | passed (A.log, mapped DX11 modules) | partial (official tool dispatched, separate prefix) |
| eac | passed (A.log, 301) | failed (B.log, HTTP 200 then Wine mapping error 206) |
| bridge | passed (A-0.png) | blocked (B5.png) |
| movement | passed (A-2-move.png) | not tested |
| camera | passed (A-2-turn.png) | not tested |
| menus | passed (A-menu.png) | not tested |
| scene_change | passed (exterior to bridge) | not tested |
| rendering | passed (A-0.png through A-end.png) | blocked (only driver query contexts confirmed) |
| audio | partial (stereo stream present, no verified signal) | not tested |
| stability | partial (120 s completed, exception after close) | not tested |
| normal_exit | failed (A-return.png, c0000409 after WM_DELETE_WINDOW) | not applicable (launch error dismissed) |
| fallback | partial (DXMT modules verified, FX store omitted gfx) | not tested (no game process) |

## 恢复与后续

Steam Cloud 在两次启动和退出时均禁用。已恢复并核验 Proton-FX 映射和启动参数，原设置哈希未变。已关闭 DEV。保留独立 Prefix 和备份。先复核 DXMT 游戏内退出与窗口关闭的差异，并跟踪官方 Proton ARM64 的 EAC 兼容性。B 能通过官方校验进入舰桥后再补同条件采样。FX 1.11.0 的 WMTR 哈希与 1.10.1 不同，旧 MetalFX 组件未获新版本运行验证。本轮未启用插帧，未发布。
