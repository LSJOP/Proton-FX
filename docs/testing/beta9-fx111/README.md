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

## 续测 · c03b121 / f24bcb5

以上恢复段只描述首轮 A/B。本次继续使用隔离 DEV。原始材料保留于宿主 .local/evidence/beta9-111/{control,menu,fg} 和 Guest ~/beta9-111-backup/diag，不分发转储、账号信息或游戏文件。

### 官方 B 的兼容性阻塞

B.log（SHA-256 前缀 c5e0e8f9）中 linux64 请求在 20:57:05.304 返回 HTTP 200，05.340 Wine 模块映射失败，06.450 返回 206。日志未给出待映射文件名、errno 或 NTSTATUS，206 是上层结果。实机 Proton 11.0-3 bin-arm64 的 Wine 和 wineserver 为 AArch64 ELF，已安装 EAC Runtime v2/lib64 下 easyanticheat.so、easyanticheat_x64.so 为 x86-64，lib32 下 easyanticheat_x86.so 为 i386。这些是运行库清单，无法确定具体失败文件。

历史 ae00c20 同样在 ARM64 Wine、ARM64EC、FEX、DXMT 出现 206，早期记录还有 Runtime 缺失。744d409 记录经 JE x86-64 Wine 和 RF FEX 通过 301，2556c5a 将其用于 Compatible。未发现已修复 ARM64 映射的证据。本次官方 Rosetta 路径有 Runtime，不能套用缺包结论。不同图形栈重现相同阶段错误，优先怀疑 ARM64 Wine 与 EAC 桥接架构。仅凭 ELF 和 206 无法证明两次底层原因相同。参见 [FX #36](https://github.com/fxgl/steamac/issues/36#issuecomment-6508215754)、[注册路径](https://github.com/fxgl/steamac/blob/v1.11.0/guest/layer/usr/lib/steamac/stage-d3dmetal-tool.py#L93-L100)、[Valve 构建](https://github.com/ValveSoftware/Proton/blob/proton-11.0-3/Makefile.in#L959-L987)。暂停 B，等待上游支持或可定位的加载日志。保留独立 Prefix，未修改游戏、EAC 或验证流程。

### 退出链

|FX / 原厂 WMTR|操作|Wine PID:TID|执行访问异常 → 未处理 409（日志秒）|日志 SHA-256 前缀|
|---|---|---|---|---|
|1.10.1|关闭窗口|0154:04fc|149.461 @ 0x2dc80 → 150.462|control.log 8ef07d90|
|1.11.0|关闭窗口|0154:065c|268.199 @ 0x2dd80 → 269.180|A.log 179d26ca|
|1.11.0|菜单退出|0154:0520|201.110 @ 0x2dd80 → 202.063|stock.log 609b9b0f|

同一 DXMT 4ca25f26、WineMetal 4e89e257。三次 0xc0000005 的参数 0 为 8，参数 1 为上表地址。old.dmp 和 stock.dmp 的 ExceptionStream 也记录首次异常。可用的首次异常栈按展开顺序如下，偏移为十六进制。

    unknown → PartyWin.dll+B93D4 → +1AB940 → +1AC157
    → WINHTTP.dll+16CCB → +14638 → +1C0E7
    → ntdll+6D79A → +6C628 → kernel32+11649 → ntdll+10E0F

随后同线程 0xc0000409 @ 0x14134c031 flags 1。未取得 409 自身的完整栈和 Fast Fail 子码，不能把 flags 或前次参数当子码。优先调查 PartyWin 与 Wine WINHTTP 异步回调在退出时的生命周期。无证据判定栈溢出、音频或图形析构引起故障。旧版也复现，菜单退出未解决。原厂菜单测试约 05:33:35 游戏消失，仍见 winedevice，随后错误报告进程，05:33:46 Steam 移除 553850、外层退出码 0。未证明所有资源按正常顺序释放。可用 python3 scripts/compatible_exit_trace.py < 单轮日志 提取同线程两秒内的前序异常，依然需要核对所属进程。未屏蔽崩溃或强制结束游戏。

### 舰桥前间隔

首轮 5361 ms 内 FX 在约 2.2 和 3.7 秒记录 GPU 空闲，Guest 仍约占 3.6 核。1.10.1 同阶段 5334 ms，old.process 的 18 个采样主线程 5042 在 ntsync_schedule，渲染线程 5158 可运行，DXMT 5140/5141 等待 futex，audio_client_ma 在 poll，FAudio 等待 ntsync。FXFG 会话亦有 5526 ms。符合场景切换中暂时停止呈现的特征，尚未定位等待对象、加载或释放耗时。不能认定为单次 GPU 渲染耗时或纯统计错误。[FrameMeter](https://github.com/fxgl/steamac/blob/v1.11.0/host/launcher/Sources/steamac-vm/GameStats.swift#L274-L299) 保留最大值，超过一秒不进入直方图。上述间隔均在舰桥采样前。

### DXMT FXFG 单独对照

[Markdown](metalfx.md) · [CSV](metalfx.csv) · [JSON](metalfx.json)。同一进程、相同画质，先 OFF 再 ON，分别预热并测 120 秒。各四段 30 秒，包含前后移动和转镜，视角存在偏差。沿用 60 上限。此处 OFF 仍经 FXFG 组件，不能替代首轮原厂 A。WMTR 回执按 worker、nonce、会话及 1920×1080 前台层核验，以 updated_at 和 closed_at 对齐时钟。按帧类型与 ID 去重，再对实际呈现时间去重。最低和最高为逐秒计数，中位数为中位帧间隔的倒数，1% Low 为最慢 1% 间隔均值的倒数。

EAC 301 后 PID 4826 获准，05:17:37 开启，05:20:08 关闭，05:21:10 层解绑并撤销准入，05:21:12 游戏消失，05:21:14 Steam 移除，quit.log fddbbf4c 未见未处理异常。仅此轮正常，不能推断 FXFG 修复退出。ON 一次 present_deadline_missed，GPU 均值 88.31% → 97.78%，原始渲染下降 2.57%，原始呈现下降 1.42%，去重呈现增加 97.41%。未验证持续倍频、强制故障或启动器端到端操作。优先测量生成任务排队和呈现期限，再决定是否调整调度。

核对 Steam 工具和启动参数后，按 DEV 测试前 state.tgz 中对应 Prefix 的设置恢复三项浮点序列化漂移（恢复后 SHA-256 前缀 2f19d909）。与首轮记录 d0cc9984 不同，不声称跨轮字节一致。已关闭 DEV 并确认磁盘释放。

## 画质专项 · 2026-12-14

基于 1841fec、e92a219。复用原 116.75 FPS 对照，未重测性能。FX 1.11.0、DX11、DXMT、1920×1080、120 Hz，单人舰桥。两轮均使用 08b6446c DEV dispatcher、已安装的 Compatible 和缓存的 Guest 组件。首轮复用 CI 49150399479 的原宿主和着色器。仅采集 FX 窗口，录制像素为 1816×1050（含标题栏），另采原始 PNG。录制帧率可变，无法逐张确认生成帧身份或排除物理显示器撕裂。通过前台窗口、Guest 见证和呈现回执验证实际启停。

|项目|OFF|ON 原候选|程度|结论|
|---|---|---|---|---|
|静止|轮廓稳定|未见额外抖动|无明显异常|通过|
|人物正常移动|披风连续|普通前后移动未见持续重影|无明显异常|通过|
|快速转镜|背景连续|高反差处可见成块断裂|明显，影响游戏体验|需保留回退|
|近距离遮挡|头盔、立柱边缘连续|轮廓和背景交界反复破碎|明显，影响游戏体验|未通过|
|HUD 与文字|可读|固定 HUD 可读，未见持续双影|无明显异常|通过|
|菜单开关|正常淡入淡出|淡入阶段文字短暂不完整，关闭后未见残留|轻微，正常游戏中不明显|记录，归因未定|
|灯光与动态特效|全息台和灯带变化自然|常规视角未见异常闪烁|无明显异常|通过，快速转镜另列|
|动态启停|关闭后正常|开启后连续显示|无明显异常|通过，不能排除极短停顿|

私有目录 .local/evidence/beta9-111/quality。OFF.mov 和 ON.mov 前 6 秒静止，约 6–12 秒移动。pan.mov 前 6 秒转镜，约 6–12 秒开关菜单，对应 ON.mov 约 13–19、19–25 秒。nearOFF/nearON.mov 约 8 秒，重点查看 ON 的 0.77–0.82、3.00 秒以及独立截图 proofON-5.png。switch.mov 约 2 秒开启、8 秒关闭。首段 OFF 采集在进入转镜时输入工具缺参数，转镜和菜单另录。录屏和截图均不纳入正式性能统计。见[摘要及文件哈希](quality.json)，各片段首 6 秒以回执更新时间归组，不能换算成性能指标。

### 高变化画面回退实验

仅在 DEV 编译 FXFGInputConvert.metal 时增加 -DFXFG_BRIDGE_OCCLUSION_GUARD=1，沿用 build_fxfg_inputs.sh 的另一个内核与 metallib 链接步骤，输出至隔离目录。仅测试 worker 指向实验库 491fcf0a，未改签名缓存。1080p 下 64×64 采样点中超过 128 点相邻帧任一 RGB 通道差超过 0.075 时，经原 scene_cut 路径回退。此阈值是保守试验值，无法区分所有遮挡、移动和灯光变化。

retest/turnOFF、turnON 及 levelOFF、levelON 为两组各约 8 秒往返转镜。初次 retest/nearON 镜头移动不足，剔除。修正输入后，ON 两次在首 6 秒分别有 329、340 次回退，仅余 26、14 条生成呈现事件。抽查未见原候选同等程度破碎，但视角、速度与首轮有差异。settle.mov 停稳后恢复生成，约 3 秒手动关闭，未见黑屏。该方案牺牲转镜期间的插帧，不能认定画质问题已彻底解决，不替换原候选。下一步仅针对误回退和残余伪影校准。

两轮均核验云同步禁用并恢复设置。最终 dispatcher 的 check、arm、witness、disarm 已在 DEV 实机执行。新版启动器 Guest worker 用当前映射执行 fx_launch_layer 返回 contract_verified=true。未经过完整签名 App 的 SSH 自动部署、UI 一键切换或强制故障测试。
