# Project status

## Launcher Beta.15 · FX 1.12.1

[Beta.15](https://github.com/LSJOP/helldivers2-fx-launcher/releases/tag/v1.6.1-beta.15) was published as a pre-release. [Build 2026122904](https://github.com/LSJOP/helldivers2-fx-launcher/commit/c6f9c251724b73a4a61f72c24f94c617867cdbde) includes FXFG 0.1.0-beta.5 and Compatible 0.3.3-beta.2 from [3ef9ba9](https://github.com/LSJOP/Proton-FX/commit/3ef9ba9bc930290d1ce937b6a92b52853ba43987). [Two Quality comparisons and an isolated cold start](docs/handoff/fxfg.md#beta15) support the local edge changes and lower median GPU cost. The OFF window confirmed passthrough but had duplicate timestamps and gaps. Preserve the unchanged Presenter and full Beta.14 rollback. [Beta.16](https://github.com/LSJOP/helldivers2-fx-launcher/blob/9328d0fbe043aca8026bfbf4da6ccf0233efa5db/docs/DEVELOPMENT_TASKS.md#beta16) tracks the remaining rendering, Presenter, scheduling, memory, stability and image quality work. A3, A4, DX12 and GPTK remain frozen.

## Launcher Beta.14 · FX 1.12.1

[Beta.14](https://github.com/LSJOP/helldivers2-fx-launcher/releases/tag/v1.6.1-beta.14) uses [4db62d3](https://github.com/LSJOP/helldivers2-fx-launcher/commit/4db62d36641ab7f587b97f53d2806e7b4efe1feb) (2026122903) and the [7161dc3 inventory](https://github.com/LSJOP/Proton-FX/actions/runs/52368851847) with FXFG 0.1.0-beta.4, Compatible 0.3.3-beta.2 and Guest 0.1.0-beta.2. Keep the payload binding at 2026122902. [Scoped results](docs/handoff/fxfg.md#current-delivery) support lower generation GPU time and less drift at stable edges. Original render rate, input latency and memory savings remain unproved. The replacement build passed a one-click bridge check under the inherited [DEV policy](docs/environment/isolation.md#mandatory-dev-boundary). #320 remains retired. Use the complete Beta.13 app to roll back.

## Launcher Beta.13 · FX 1.12.1

[Launcher Beta.13](https://github.com/LSJOP/helldivers2-fx-launcher/releases/tag/v1.6.1-beta.13) (`d170214`, build 2026122901) embeds the [121401a Compatible inventory](https://github.com/LSJOP/Proton-FX/actions/runs/52346068717). FXFG host 0.1.0-beta.3 saves one 1080p motion texture in experimental Quality mode. Compatible 0.3.3-beta.2 and the Guest receipt 0.1.0-beta.2 are unchanged. [Live acceptance and channel checks](https://github.com/LSJOP/helldivers2-fx-launcher/blob/dev/dot/docs/DEVELOPMENT_STATUS.md) cover the launcher and real display receipts. Use the full [Beta.12 app](https://github.com/LSJOP/helldivers2-fx-launcher/releases/tag/v1.6.1-beta.12) for rollback (`35c1019`, inventory `3bac7c7`).

## Launcher Beta.12 · FX 1.12.1

[launcher Beta.12](https://github.com/LSJOP/helldivers2-fx-launcher/releases/tag/v1.6.1-beta.12) (`35c1019`, build 2026122802) is the baseline for the launcher refactor and the rollback target for Beta.13. The [release verification](https://github.com/LSJOP/helldivers2-fx-launcher/actions/runs/52271962110) and the [launcher handoff](https://github.com/LSJOP/helldivers2-fx-launcher/blob/dev/dot/docs/DEVELOPMENT_STATUS.md) cover the signed Beta channel, historical cold boot, both live modes, original presentation and released resources.
It retains the Beta.11 Compatible and FXFG payload from `3bac7c7` and the existing update trust root. Continue launcher development on its latest `dev/dot`. [Beta.11](https://github.com/LSJOP/helldivers2-fx-launcher/releases/tag/v1.6.1-beta.11) (`e33e00b`) remains available for rollback.

## Beta.11 · FX 1.12.1 · rollback

Proton-FX Compatible 0.3.3-beta.2 includes FXFG 0.1.0-beta.2. [CI 52170742835](https://github.com/LSJOP/Proton-FX/actions/runs/52170742835)
assembled the locked payload at 3bac7c7 with the cold Guest dispatcher and unchanged
Host renderer. The launcher verifies and distributes the complete inventory.
The separate FXFG signer and release receipts are retired. Earlier records below
describe the released Beta.10 only.

The installed launcher repaired WineMetal in the existing title Prefix. After
9ce9fbb reproduced loss of reactivation on focus change, e32f7c5 exposed a
cold launch rejection when the same disk already had an armed DXMT transaction.
[Launcher e33e00b](https://github.com/LSJOP/helldivers2-fx-launcher/actions/runs/52235240240)
reused that exact transaction for boot only. The same machine reached the
single-player bridge from a stopped VM. The real process mapped the pinned
D3D11, DXGI and WineMetal files. Performance and experimental quality both
presented generated frames. OFF resumed original presentation, and returning
to the game restored generation on the same worker. The VM powered off cleanly.
Private evidence is in `.local/evidence/beta11-1121/unified/acceptance.json`.
The launcher subsequently shipped this candidate as [Beta.11](https://github.com/LSJOP/helldivers2-fx-launcher/releases/tag/v1.6.1-beta.11).

## Beta.10 · FX 1.12.1 · Pre-release

[Compatible 0.3.3-beta.1](https://github.com/LSJOP/Proton-FX/releases/tag/compatible-v0.3.3-beta.1)
at ca94f4c ships inside [launcher Beta.10](https://github.com/LSJOP/helldivers2-fx-launcher/releases/tag/v1.6.1-beta.10)
at cacaefc (2026122701). The core stays at 576e13f with environment 3ff62aa.
The approved input fa2c5d4 includes the installer, pinned renderer and internal
FXFG 0.1.0-beta.1. Protected run 52078360089, export 52081834911 and
[delivery CI](https://github.com/LSJOP/Proton-FX/actions/runs/52117018407)
bind the same signed bytes. Do not distribute FXFG separately.

A single-player 1080p DX11/DXMT bridge session verified the published DMG's
two modes, live status and original presentation after each switch off.
Both public archives and their inventories were checked. Keep quality experimental.
Private evidence is under beta10-1121/stage7/delivery. Stable stays at 0.3.2.

Stage 6 · tail1121 (576e13f / 3ff62aa) passed the scoped continuity check in one live bridge session. All six handoffs retained both originals. Two natural late recoveries yielded 965 ordered successor pairs. Retain the visible zero timestamps, 80 early targets with outstanding feedback and the unconfirmed post-OFF frame. Quality remains experimental. DEV shut down. Internal launcher Core e430792 passed fixture checks. The stage 7 session covers the launcher path. See .local/evidence/beta10-1121/stage6/report.md.

### Stage 5

Stage 5 · split1121 (9dd2326 / 8b5d73b) restored direct presentation in 3/3 game toggles. Original receipts 3776, 4897 and 5500 had zero display times. No natural late trigger. tail1121 (576e13f / 3ff62aa) tracks the last timed receipt and keeps recovery until a confirmed predecessor. Replay and visible-window checks passed, game handoff pending. Controlled occlusion produced zero timestamps on all 22 callbacks. The 8x8 quality experiment is synthetic-only for pans and occlusion. Freeze it and verify handoff before launcher integration. See .local/evidence/beta10-1121/stage5/report.md.

### Stage 4

Stage 4 · Game candidate 7654f4f with d584b8f (repair1121) lost the third generated successor after 10294. Seven of nine OFF transitions returned zero on the first direct original. Synthetic rotation improved after VT outlier refinement, but both game scenes still show breakup. Keep quality experimental.

Follow-up a5335b2 with c989b55 (rebase1121) passed deterministic replay of all four incidents and the visible layer fixture. Cold starts and unmonitored window runs included zero times. No game run on this revision. Check visibility, OFF receipts and recovery latency next. Preserve perf1121 and earlier bindings. Private evidence in .local/evidence/beta10-1121/stage4/report.md.

### Stage 3

Stage 3 · 616b128 with 8ea6670 (compare1121). Three natural late pairs displayed in order. All three next midpoints returned zero time, with generation recovering one pair later. Four OFF transitions lacked a positive original receipt near the boundary. Both presets still show breakup. Keep quality experimental. Replay late successors and OFF transitions before another game run. Private evidence in .local/evidence/beta10-1121/stage3/report.md.

### Stage 2


c183000 binds isolated perf1121 (c5b788c) and experimental quality1121 (99600e7). Both completed 60 s bridge diagnostics. Missing original receipts 2 / 0, deadline misses 31 / 2. Late-pair spacing remains fixture-only in the retained trace. Quality and exit remain open. See private .local/evidence/beta10-1121/report.md. Keep earlier candidates and the daily VM intact.

## FXFG Beta.10 · 1.11.1 DEV

14efae6 ran one qualified 60 s HELLDIVERS 2 bridge interval at 1080p / 120 Hz. Asynchronous setup kept the first second's observed real presentation gap below 29 ms. OFF restored 180 real and zero generated presentations in three seconds. Three generated timestamps tied their endpoints and two lacked a corresponding real timestamp. Quality, longer stability and normal game exit remain unverified. Exit is nonblocking for development. c5b788c adds trace diagnostics, compiled and fixture-tested only. See the [FXFG handoff](docs/handoff/fxfg.md#beta10-dev). No release.

## Beta.9 · FX 1.11.0 · 2026-12-14

从启动器 c03b121、Proton-FX f24bcb5 续测。[记录与规范](docs/testing/beta9-fx111/README.md)。官方 ARM64 路径 EAC 206，暂停 B。原厂 DXMT 在两版 FX 退出均出现 PartyWin / WINHTTP 执行访问异常后 409，菜单退出亦复现。FXFG DEV 同场景 120 秒 OFF / ON 去重呈现 59.14 / 116.75 FPS。尚缺签名集成、启动器联动与异常回退实机验证。未发布 Beta.9。 画质续测（1841fec / e92a219）发现近景快转块状破碎。DEV 回退有效但过于频繁，保持默认关闭。启动器 Guest 层校验已在实机通过。

## FXFG Beta.1 delivery held · 2026-12-13

Proton-FX `cec6af6` and launcher `59332c2` add Compatible 0.3.3-beta.1 through the FXFG dispatcher. [Isolated SteamOS deployment](docs/handoff/fxfg.md#delivery-compatibility) passed with the FX 1.10.1 layer and a temporary tool tree. No production signature or game launch. Resolve first-candidate admission before App acceptance. Stable v0.3.2 remains unchanged.

### Previous queue baseline

The local DEV window-binding checkpoint `2645a49` is integrated in `dev/fxfg`. A same-layer HELLDIVERS 2 bridge run on the signed FX 1.10.1 DEV image confirmed positive 1920×1080 screen feedback for real and MetalFX-generated frames. With the bounded ON trace from `e257ec8`, OFF averaged 59.90 original FPS and ON averaged 54.07 original + 26.81 generated FPS over 23.99 seconds. Roughly half of the midpoints missed their time before drawable acquisition.

Candidate `0894cfc` puts 1080p synthesis on a dedicated queue and keeps source texture ownership until the presenter copy drains. Over 20.98 seconds of consecutive one-second samples on the bound layer, it displayed 1,254 originals and 887 generated frames, or 102.04 FPS combined. Generation varied, and target admission was subsequently lost. The worker returned to originals. Five-minute 2×, basic quality under motion and menus, and the final launcher lifecycle remain open. Keep FXFG 0.1.0-beta.1 and HD2FXNative 1.6.1-beta.8 held. See the [1080p trace and takeover evidence](docs/handoff/fxfg.md#1080p-real-game-takeover--2026-12-12).

### Earlier P0 evidence

Beta.8 requires reliable target-window/output proof and five stable playable
minutes on the exact component, not complete statistics attribution or exit
FPS. Interface handoff can proceed independently; runtime admission is still
held. See the [current FXFG core gate](docs/testing/acceptance.md#fxfg-beta-core-gate).

Latest code `7a79f38` moves unbound host FPS into diagnostic `host_aggregate_fps` and returns null in game FPS fields until binding exists. The official-library DXMT control also failed to produce a valid game baseline; it reported a connected WMTR and Guest launch/runtime errors, with no accepted FXFG run. See the [updated differential evidence](docs/handoff/fxfg.md#official-route-differential-and-fps-attribution-correction--2026-12-11). Target-window admission remains unfinished; exit statistics are deferred.

The new native guard does not let an enabled preference choose a render layer.
A private owner claim can pin the independently verified worker and unique
layer with fresh OFF evidence. The worker rechecks the layer through acquire,
encode and midpoint submission, revokes on ambiguity or lost native lifetime,
and retains the original path when no claim qualifies. It needs no repeated
launcher heartbeat once accepted. The bounded `target.json` claim is owned
local IPC in the private worker directory, not authentication against another
process running as the same macOS user. A nonce, current PID and receipt
sequence reject stale or foreign workers but do not prove Guest provenance.
Keep component loading held until the real owned Guest adapter provides that
proof. An actual loss of focus retires the claim; return requires another
fresh OFF baseline. Test that click-from-launcher behavior explicitly rather
than interpreting a saved ON preference as immediate generation. Python and
native fixtures exercise the interlock; they do not establish live target
association or a fix for the P0 cause.

Runtime candidate `7ef1329` fixes a measured image-presenter ordering defect: a ready midpoint was held unsubmitted while acquiring its endpoint drawable. Frame 201 in the bounded trace had 3.47 ms remaining, but the second acquisition consumed 13.16 ms. Image mode now submits the ready midpoint first and reuses an expired or failed midpoint drawable for the original. The targeted scheduling fixture covers ordering, original fallback and draining after an unavailable endpoint. [CI](https://github.com/LSJOP/Proton-FX/actions/runs/48742498373) passed the host build/ABI, bounded trace and scheduling fixtures.

**The sustained-output P0 root cause is unresolved.** Historical `ac56406` status first loses positive displayed callbacks while host-wide Present requests still remain near 60/s. This does not establish game-specific supply or causal ownership. The short diagnostic capture proved deadline loss in the presenter but stopped before sustained decline. The single post-fix regression attempt had already stopped receiving source Presents about 35 seconds before FXFG was enabled; it generated no image frames and supplies no valid post-fix FPS or five-minute result. The late WMTR sample waited for work, without an observed Presenter acquisition stall. Window focus/visibility also affects positive feedback and was not controlled in the earlier evidence.

In a separate historical recovery capture, the first OFF interval had 2,205
stock callbacks but zero positive presentation timestamps over 20.987 seconds.
A later OFF interval had 3,426 callbacks and 2,850 positives. These are
host-wide observations with uncontrolled focus; callback delivery alone
neither proves a visible original frame nor assigns cause to FXFG or stock FX.

### Owned FX 1.10.1 bridge capture, FXFG OFF · 2026-12-12

The exact arm64 fixture from [ad9baa1 CI](https://github.com/LSJOP/Proton-FX/actions/runs/48845783063)
loaded into the signed test FX with the unchanged official WMTR executor as its
vendor backend. Official Steam launched AppID 553850 once and reached the
bridge on JE/DXMT. The authenticated game process had a selected Gamescope XID
and the expected live DXMT/WineMetal mappings; the host observed one visible
foreground native layer and positive stock presentations. The single scoped
D-Bus probe found no verified service. This is separate Guest and Host
evidence, not proof that those identities are joined; the production admission
remained closed and generated presentations stayed zero.

The triggered bounded trace classified a sustained WMTR source-submission
stall. Its 7,762 recorded pre-stall frames each had a stock source submit, GPU
completion and feedback event. The same run later had about 120 seconds with
no new native frame receipts, zero WMTR Present request rate and no receipt
loss. A shorter OFF gap also coincided with an FX watchdog report of GPU idle
while the Guest was alive. Enabled interpolation was not necessary for the
observed stop. This does not explain why work stopped reaching WMTR, exonerate
shared render code, establish the historical ON-stall cause, or provide a
valid continuous baseline or five-minute acceptance. FX reported 259 seconds
of runtime / 241 played, ended by shutdown, not normal game exit. The signed
FX supervisor performed an orderly Guest shutdown. The disk and port were
released, stock WMTR integrity checked unchanged, and temporary control and
authentication helpers were not left active.

The mapped Guest WineMetal Unix module matched the official DXMT layer bytes
and contains the optional WMTR per-process trace. The variable was absent in
this run; the stock trace has no narrow filter. Do not run unbounded trace for
performance evidence or bypass FX's supported launch controls. Investigate a
bounded create/release identity witness in an isolated DEV compatibility tool
before another title run. Test ambiguous, replaced and same-handle
cross-process cases first. Compare scoped aliases, not raw process pointers.

The previous failed retest ended at 7.95 original + 3.98 generated = 11.93 positive callbacks/s, with 724 missed deadlines, 14 motion timeout/missing results and 2 busy admissions. Those remain historical pre-fix observations; no performance improvement is claimed. Image-level generation stays default off. Both P0 sessions unloaded the temporary override and passed official signature, WMTR digest, saved configuration and closed-image restoration checks. The post-fix game required Steam orderly shutdown after ignoring standard window close.

See the [P0 investigation and evidence limits](docs/handoff/fxfg.md#sustained-output-p0-investigation--2026-12-11). Private evidence is under `.local/evidence/fxfg-p0`. Valid baseline gating and a bounded capture spanning the first sustained anomaly are still required before another regression. Five stable minutes, fast-camera quality and actual game hard cuts remain open. Eligibility to enable real frame generation remains held; Stable remains v0.3.2, with no Release or HD2FXNative changes.

### Official FX 1.10.1 WMTR bridge control · 2026-12-12

The signed stock FX worker loaded the original WMTR only (no FXFG). The
original test image, JE/DXMT route, 1920×1080 mode and 120 Hz display were
used. The recorded VM budgets matched without changes. The launcher
entry point and exact camera position differ from the custom OFF test.
Official FX reported a 6-second loading-transition gap, then reached the
visible bridge. Later, on the bridge, an active control-rate window
(3,600.5/s, 19:19:20Z) preceded a mixed window, then three complete zero
GPU-control/ring windows. The official watchdog measured 20.0 seconds idle;
official frame statistics reported a longest interval of 20,170 ms. Control
activity resumed, and a directed move visibly changed player position.
The stock scanout counters were zero even in healthy DXMT windows and were
not used as native-presentation evidence.

The same Guest process and Gamescope window survived. The main thread was
observed sleeping in poll with no CPU-tick progress during the sampled
middle of the gap; other threads continued making CPU progress. That thread
was not verified to be the render thread. Guest VirtIO-queue tracepoints were
inaccessible to the verified Guest account, no escalation was used, and its
DRM fdinfo did not expose per-process counters. No direct DXMT Present or
WineMetal submit witness was obtained in the stock control. The short
interruption therefore does not require FXFG; the data do not identify the
first stalled upstream component or establish the cause of the earlier
120-second OFF interruption or historical ON slowdown. No second complete
zero-control window was observed in the monitored 145 seconds from
19:19:49.513 to 19:22:14.747Z (30 complete control windows, around 259
seconds total game-process exposure). This is not proof it cannot recur.
The in-game exit confirmation returned the Guest to Steam and the game
process stopped, but FX attributed the tracked end to shutdown, not normal
exit. Do not count this run as a normal-exit acceptance. SteamOS completed
System Power Off; the test image and SSH-forward listener were released,
and the signed FX app, stock WMTR digest and saved launch settings were
verified unchanged. No VM resource setting was modified.

## v0.3.3 integration · 2026-12-04

The DEV candidate combines the DXMT terminal-status payload, the WMTR scalar-reply Unix client, and the corrected RF build from `3f72021`. It retains Stable v0.3.2's Wine ELF `bfa778ffa5ff…`. The private assembly under `.local/artifacts/v033-renderer-candidate/combined` passed all 53 component checks. The candidate RF is `25cadf08…` (source tree `e60c8150…`), and the x86-64 WMTR Unix library is `958e4609…`. The WMTR CI job validated the same patch. The local Clang cross-build was checked separately for its required exports and glibc ABI. [RF regression CI](https://github.com/LSJOP/Proton-FX/actions/runs/47296426115) · [WMTR CI](https://github.com/LSJOP/Proton-FX/actions/runs/47236294261)

Supersede RF `a82f1590…` and its deployed probe receipts. Its zero-context VSHUFPS patch landed in the legacy handler, where it could zero live YMM upper bits. The corrected build verifies legacy preservation and VEX upper-lane behavior. Candidate staging rejects an RF receipt tied to the old patch. The earlier offline render results below describe the earlier binary.

Reviewed GE-Proton 11-16, Proton-JE 20261027b-2, Valve Proton 11.0-3, Wine 11.23, FEX 2611.1, DXMT v0.80, Gamescope and FX 1.9.17 and their current repositories. JE directs ongoing maintenance to GE-Proton. The latest DXMT main changes around budget notification and D3D12 do not correspond to the sampled D3D11 completion path. FX's newer shader teardown and listener-stop fixes are separate lifetime and teardown candidates. This assembly retains the proven release bases. [GE-Proton](https://github.com/GloriousEggroll/proton-ge-custom/releases/tag/GE-Proton11-16) · [JE](https://github.com/jegglest/proton-je/commit/61bd9aa0c6) · [Valve Proton](https://github.com/ValveSoftware/Proton/releases/tag/proton-11.0-3) · [Wine](https://github.com/wine-mirror/wine/tree/wine-11.23) · [FEX](https://github.com/FEX-Emu/FEX/releases/tag/FEX-2611.1) · [DXMT](https://github.com/3Shain/dxmt/releases/tag/v0.80) · [Gamescope](https://github.com/ValveSoftware/gamescope/commit/1058731efb) · [FX](https://github.com/fxgl/steamac/commit/e20def66ca)

The HD2 test VM is active and macOS reported warning-level memory pressure with over 24 GiB of swap in use. The combined candidate has host-side integrity and ABI evidence. DEV game/EAC acceptance, matched JE/Stable/candidate measurements and Stable promotion remain open.

## v0.3.2 Stable and graphics development · 2026-12-04

Compatible v0.3.2 shipped from `477a90f`. The release workflow reused the exact game-verified Wine timed-wait ELF and corresponding source from run 47185824435. Anonymous download, the Ed25519 signature, signed SHA-256 manifest, and exact ELF and source fingerprints passed verification. The public installer assembled a 53-entry verified tool with locked JE, RF and signed layer graphics in a host-side offline fixture. FEX and DXMT/WMTR have separate candidate tracks. [Stable / Latest](https://github.com/LSJOP/Proton-FX/releases/tag/v0.3.2) · [Release workflow](https://github.com/LSJOP/Proton-FX/actions/runs/47235423307)

### Independent candidates on dev/core

**Retire RF candidate a82f1590.** Its zero-context identity hunk matched legacy SHUFOp, bypassing SSE upper-lane preservation and missing VSHUFOp. Commit `3f72021` anchors the patch to VEX and adds a nonzero legacy upper-lane check. [ARM64 CI](https://github.com/LSJOP/Proton-FX/actions/runs/47296426115) passed control and corrected candidate `e60c8150` with the existing L1, trap guard and matching-source shuffle changes. The private Clang/LLD 19.1.7 build uses that tree, a distinct cache identity, the historical configuration and thunks. Keep the historical playable RF. Public RF `87c57f0` with Steam integration still lacks exact downstream provenance. Prior offline Pressure Vessel rendering covers the control and retired candidate only. The replacement needs Guest and official game checks.

Graphics commit `df048cf` adds two independent patches. Apply [repeat state](patches/dxmt-repeat-state.patch) after terminal status. In the [setter fixture](tests/dxmt_repeat_state.py), 1,000 identical binds dropped from 1,000 to one pipeline invalidation and from 1,000 to one depth dirty mark. Changed stencil references, null, invalid and replacement bindings passed. Both context implementations were rebuilt with the pinned September LLVM-MinGW. The Wine builtin marker and ordered imports and exports match the prior DLL. GPU rendering remains open.

Apply [flat ring](patches/wmtr-flat-ring.patch) after scalar reply. Flat arguments go directly into the reserved ring before release publication. A single in-bounds pointer stays in place during reply copy. Multiple relocations retain the existing fallback. The signed host in-process Metal fixture passed draw, blit, compute and readback with matching call counts including 99 synchronous calls. Instrumentation found 130 avoided staging copies (1,816 bytes) and caller snapshots fell from 13 to 3 (352 to 72 bytes). The game capture includes 49,854 status reads on the affected flat path. The wire format, wake policy and submission ordering are unchanged. Check lock contention and Guest latency before combining candidates. Neither fixture measures game gains.

**Completion timing.** Subtracting consecutive host counters gives 724 first checks on each route (1,448 / 2 and 1,152 − 428). The candidate observed 296 terminal buffers and 428 still in flight, versus 320 and 404 inferred for control. Its wait predicate is unchanged. Earlier arrival after skipping a previous query is plausible. GPU scheduling and run order remain confounded. Wait totals rose from 322.193 to 350.825 ms, means from 798 to 820 µs, and executor kicks from 1,466 to 1,603. The extra aggregate wait divided by 360 Presents is 79.5 µs. It may overlap other work. The single pair cannot establish a frame regression or a causal scheduling change.

**Native and display.** The paired medians below place the Native draw delta at 8.1 µs/frame, only 2.43 ms over 300 frames against 40 ms extra process CPU. Wall intervals and multithreaded CPU cannot be subtracted to attribute ABI cost. Present pacing is similar. Valve added [ARM64X DXVK](https://github.com/ValveSoftware/Proton/commit/784ab1cef6), [ARM64X vkd3d-proton](https://github.com/ValveSoftware/Proton/commit/d5b5b7610a) and [AArch64 affinity handling](https://github.com/ValveSoftware/Proton/commit/f3157ae913). These changes do not establish DXMT or title acceptance. The captures lack matched Gamescope presentation, Guest scheduling, VirtIO fence and host GPU timestamps. Leave batching, spin budgets, compositor, kernel and device behavior unchanged pending attribution.

### Prior measurements

The existing [DXVK triangle probe](patches/dxvk-tests-bounded-present.patch) now records 300 per-frame samples after 60 warm-up Presents and times one GPU readback after the measurement. On the same signed FX 1.9.17 DEV boot at 1024×600 SDR and 120 Hz, nine interleaved runs across Compatible, Native and Compatible with the timed-wait Wine module exited normally. All three paths returned readback hash `20490a35`. Median results over three runs per path follow. Process CPU covers the Windows probe. Draw time covers updating constants and issuing the scene's draw calls. Present includes display pacing. These measurements describe the complete runtime routes on this workload, with different Wine and renderer builds.

| Route | Probe CPU / 300 frames | Draw / frame | Present / frame | GPU copy and Map | FPS / 1% low | p99 frame time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Compatible | 150 ms | 17.2 μs | 8.240 ms | 9.404 ms | 120.00 / 106.63 | 9.167 ms |
| Native Experimental | 190 ms | 25.3 μs | 8.200 ms | 10.807 ms | 119.98 / 97.99 | 9.414 ms |
| Compatible with timed waits | 150 ms | 15.5 μs | 8.250 ms | 9.898 ms | 119.99 / 107.08 | 9.018 ms |

The off-line diagnostic replay used the checksummed IPC sampler alongside the timed-wait module, with WMTR statistics enabled separately from the timing runs. `set_queue_mask` accounted for 30,594 of 95,311 cumulative Wine Server requests, alongside prefix and helper activity. On the Metal host, `nextDrawable` accumulated 2.650 s for 360 synchronous calls and `waitUntilCompleted` accumulated 195.6 ms for 375 calls. The 8,748 render encode calls accumulated 4.8 ms and 725 commits accumulated 2.5 ms. These totals include warm-up and teardown. Drawable and completion waits dominate this paced fixture. Game-scene attribution remains open.

The 12 GiB Compatible control reached EAC 301 and stalled during the ship sequence. An ordinary close left the process alive until DEV Steam stopped. The 10 GiB follow-up used the historical RF FEX and exact timed-wait Wine module `bfa778ffa5ff…`. Module readback confirmed x86-64 DXMT/WineMetal. Official Steam returned EAC 301 and reached the interactive bridge at 2560×1440. It returned to Steam after an ordinary X11 close with no game process left. The bridge sample started 14 s after the final WMTR call-statistics snapshot. Its 30.3 s had 68.54 FPS average, 54.78 FPS 1% low, 15.51/16.17 ms p95/p99 frame intervals, 420% Guest game CPU and 550% host FX worker CPU, in units of one core. The configuration difference and missing control bridge window preclude a game performance comparison. Steam Cloud stayed disabled at launch and exit. DEV restored the stock Compatible module, pre-test prefix and original JE selection.

The separate WMTR candidate-game capture spans the opening sequence and bridge entry. It recorded 5,860 `waitUntilCompleted` calls with 51.2 s aggregate host time and 49,854 synchronous status reads with 4.56 ms aggregate host method time. Those timings exclude Guest round-trip costs. The [DXMT terminal-status patch](patches/dxmt-command-buffer-terminal-status.patch) removes the duplicate status query when the first returns a terminal state. The control/candidate completion-loop test measured two queries versus one for completed and failed buffers. In-flight cases kept the wait, both queries and the resulting error handling. The new [Compatible build recipe](scripts/build_compatible_dxmt.py) produced four x86-64 Wine PE DLLs with stock-matching import/export sets. The deployable checksummed bundle pairs them with the locked FX WineMetal Unix library. DEV rendering and game performance remain open.

In authenticated offline DEV, the Compatible DXMT control and candidate each rendered 360 Presents at 1024×600, exited normally and returned the same GPU readback hash `20490a35`. The mapped candidate D3D11 file matched the transformed package, SHA-256 `3872a398…`. With matching Present, command-buffer commit and log counts, synchronous status queries fell from 1,448 to 1,152 (20.4%) and aggregate host status execution from 0.354 to 0.256 ms. GPU completion waits varied from 404 to 428. The snapshots are consecutive process-cumulative captures with the control totals subtracted from the candidate. This is a diagnostic triangle pair and does not establish changes in VM round-trip latency, GPU wait or game frame rate.

The [WMTR scalar reply patch](patches/wmtr-scalar-reply-copy.patch) skips saving the original buffer when the reply has no caller pointers to restore. Apple's Metal-backed FX fixture passed draw, blit, compute and readback in both variants through the signed Host Executor. The diagnostic pass counted 100→13 caller buffer snapshots and 1,608→352 copied bytes. The 99 host synchronous calls matched by call type. The fixture uses an in-process transport. The x86-64 Linux client passed the Wine loader and glibc checks. VM latency and game CPU changes remain open. [WineMetal CI](https://github.com/LSJOP/Proton-FX/actions/runs/47236294261)

The [matching-source SHUFPS backport](patches/fex-shufps-single-source.patch) reuses FEX's existing PSHUFD lowering for single-source float shuffles. The [ARM64 CPU job](https://github.com/LSJOP/Proton-FX/actions/runs/47190951460) compares the emitted broadcast block on the locked public RF source family with the existing guarded L1 dispatcher. Both builds passed all 256 legacy SSE selectors with matching and distinct sources. The same broadcast block, including its load, store and return path, dropped from 22 to 20 emitted ARM64 instructions. The probe kept the disk cache disabled. Game applicability and performance remain open.

The [experimental Wine Server IPC sampler](patches/wineserver-ipc-profile.patch) increments a per-request counter when `PROTON_FX_WINE_IPC=1`. It records cumulative request counts and aggregate user and kernel CPU time at five-second intervals and when the profiled server exits. Use an isolated DEV server and compare samples during the same scene. The [Wine event probe](https://github.com/LSJOP/Proton-FX/actions/runs/47191995418) passed with the profiled server selected by the locked Wine loader. It validated silence with profiling disabled, an interval snapshot and a shutdown snapshot when enabled, count reconciliation, and at least 32 event creations between snapshots. The final cumulative totals included prefix processes, with 12,536 requests, 237 `create_event` and 2,064 `close_handle`. The profiler leaves NTSYNC and request handling semantics in place.

The FX-pinned WineMetal thunks and the signed ARM64 Host Executor ran one matched in-memory Metal submission pair on Apple Silicon. Submitting and draining 512 empty command buffers took 5.331 ms wall and 15.456 ms process CPU at FX's default 100 μs host spin budget. With a zero host spin budget the same workload took 7.037 ms wall and 17.624 ms process CPU. WMTR recorded 2 vs 549 executor kicks, including setup and warm-up, for the same 513 command buffers. The in-process client uses a different wait transport from FX Guest, and this fixture measures empty submission without a rendered scene. It measures existing host behavior. Capture `WMTR_CALLSTATS` in DEV during the next game comparison to choose a DXMT/WMTR optimization based on actual calls.


The Wine timed-wait backport uses nanosleep for timed non-alertable calls and skips the preliminary yield. Relative timeouts use an unsigned magnitude to cover signed `LARGE_INTEGER` input. The [cloud probe](https://github.com/LSJOP/Proton-FX/actions/runs/47185824435) compared against v0.3.1 and passed zero, relative, absolute, expired and APC timing checks. One 30 ms non-alertable relative wait used two getrusage calls, sched_yield and pselect6 on the control and one clock_nanosleep on the v0.3.2 module.

Rechecked the phase-five memory logs against the locked FX sampler. In the indexed window, FX process compressed memory rose 464 MiB while Metal rose 2 MiB, malloc and logical Vulkan allocations were flat, and host swap grew 164 MiB. In the stalled control window compressed memory rose 1,319 MiB, Metal fell 8 MiB, malloc in use fell 1 MiB, logical Vulkan and listed shared-memory counters stayed flat, and host swap grew 1,296 MiB. Guest game PSS rose 18.9 and 50.2 MiB respectively. The host swap growth is larger than the measured Guest game, server and FEXServer PSS changes. The counters overlap and do not identify the retained allocator. The extended DEV observer associates visible futex waits with backing mappings and can measure labelled Guest VMAs in the same snapshot. [FX memory sampler](https://github.com/fxgl/steamac/blob/30db882e366ec0eb0b8ca16524ff43fb26c7eb03/host/launcher/Sources/steamac-vm/PerfStats.swift).

The FX lock compiles DXMT's macOS WineMetal implementation into the Host Executor. The [ColorSync source backport](patches/dxmt-winemetal-colorsync-release.patch) releases display profiles, fallback profiles and copied tags, including the invalid-signature path. In a host-only Apple Silicon probe using the locked source and real ColorSync APIs, both display and fallback queries returned matching color values. Each obtained five references. The control released zero and the backport released all five. A short ICC tag and a tag with the wrong signature each released their acquired reference in the backport. FX already wraps WMTR calls in a per-request autorelease pool, which covers the separate upstream AppKit autorelease case. Full Host Executor deployment, call frequency in HELLDIVERS 2 and impact on FX footprint or system swap are open. [FX build rule](https://github.com/fxgl/steamac/blob/30db882e366ec0eb0b8ca16524ff43fb26c7eb03/wmtr/Makefile) · [FX dispatcher](https://github.com/fxgl/steamac/blob/30db882e366ec0eb0b8ca16524ff43fb26c7eb03/wmtr/src/wmtr_host.m#L1119) · [DXMT fix](https://github.com/3Shain/dxmt/commit/a741a3fad14a4bc5fc899f85bfa35de8f933e74b).

Valve Proton 11.0-3, FEX 2611.1, GE-Proton11-16, FX 1.9.17 and DXMT v0.80 are still the latest stable tags checked. The preserved Native graphics route remains at standalone readback and presentation evidence. The documented x86-64 Linux EAC client boundary still applies to this game. Keep the AArch64 Wine Unix and server, ARM64EC PE, ARM64X DXMT and AArch64 WineMetal migration grouped by their [ABI constraints](docs/architecture/native.md).

## v0.3.1 Stable · 2026-12-03

Release source `5beab8e`. Start with this entry and the [current handoff](docs/handoff/README.md#v031-stable) when resuming.

Stable v0.3.1 retains the v0.3.0 Wine, RF and renderer fingerprints. It adds an ordinary Guest mapping entry point and a tag-driven Stable workflow with a signed asset manifest and corresponding Wine sources. Historical experiment outputs and logs were archived privately with provenance and SHA-256 before clearing the remote copies. The ZIP archive inventory records the originating workflow, commit, Run ID and SHA-256. The repository is public, and [v0.3.1 Stable](https://github.com/LSJOP/Proton-FX/releases/tag/v0.3.1) was published by the [tag workflow](https://github.com/LSJOP/Proton-FX/actions/runs/47126678730). Anonymous downloads and Ed25519/SHA-256 verification passed. Bound offline DEV installed the downloaded public package with the ordinary Guest interface, verified 53 component entries, and rolled back to v0.3.0. The original JE mapping was present before and after.


The internal [project version](VERSION) starts from the verified Wine thread reclamation build. Reclamation is implemented and passed official HELLDIVERS 2 validation. Compatible is the candidate for continued research. Original Proton-JE 11.0-20261014-3 remains the stable rollback. Native graphics are verified separately and Native gameplay remains experimental.

## Standalone Compatible v0.3.0 · 2026-12-03

The previous installer cloned the already overlaid Proton-JE tree and replaced `ntdll.so`. The standalone installer uses the untouched, checksum-locked upstream archive, the same two-patch Wine module, the tested stock wineserver, RF FEX and five sealed FX renderer files. It produces a nested runtime and a standard Steam registration with the previous tool ID and Prefix suffix. Steam recognized the versioned tool. The runtime owns the HELLDIVERS 2 DX11 argument, Proton Prefix population and the Pressure Vessel emulator selection. A per-Prefix short path avoids the reproduced RF FEX Unix socket length failure.

The official DEV Steam launch used a title configuration without a DX11 argument or external emulator selection. The launched game had one `--use-d3d11` argument and its process mapped the independent RF FEX, Wine `ntdll.so`, WineMetal and the dedicated Prefix's D3D11/DXGI DLLs. The component fingerprints matched the lock. EAC returned 301. The game reached the bridge, opened the Acquisitions menu on input and returned to Steam after an ordinary window-close request with Steam Cloud disabled. This was functional acceptance of the standalone runtime. DEV recorded Steam menu discovery and manual selection, followed by both mapping directions from the launcher’s Guest worker over authenticated serial. The offline launcher deployment fixture passed install, checksum verification, disable, enable and uninstall. The original JE rollback relaunched with EAC 301, loaded its Wine and WineMetal files, reached the title screen and exited normally. The phase-five performance results below retain their original inputs and scope.

## Phase five Wine Server, CPU and memory · 2026-12-03

The server comparison used the installed v0.2.0 Compatible tool and the unmodified x86-64 CI control and indexed servers from the same JE revision. The CI control has a different binary fingerprint from the vendor server shipped in v0.2.0. The four launches held the dual-patch `ntdll.so`, historical RF FEX, DXMT, WineMetal, title launch options and starting Prefix contents fixed. Each used official Steam launch and received EAC 301. The indexed server reached the 2560×1440 bridge twice. The first indexed launch responded to movement and the Acquisitions menu and produced non-silent Guest stereo playback. Both indexed launches returned to Steam with the ordinary window close in about 10 and 9 seconds. The first CI control closed in about 15 seconds. On the last control, rendering stopped near the end of the long window. The game, Wine Server and FEXServer remained after a normal close request. The game main thread was in a futex wait, with a game window still registered and the server still runnable. The blocking owner remains unknown. [Existing paired server build](https://github.com/LSJOP/Proton-FX/actions/runs/46872594184).

| Alternating order | Stationary window | FPS | 1% low | P95 / P99 frame time, ms | Game CPU, % of one core | Server CPU, % of one core |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A1 CI control | 120 s | 68.03 | 61.92 | 15.41 / 15.79 | 368.09 | 15.61 |
| B1 indexed | 120 s | 68.02 | 61.79 | 15.46 / 15.85 | 387.34 | 15.49 |
| B2 indexed | 40 s | 66.10 | 53.85 | 16.29 / 17.06 | 371.25 | 16.23 |
| A2 CI control | 40 s | 67.60 | 53.83 | 15.86 / 16.36 | 378.48 | 16.48 |

The first pair looked level toward the globe. The reversed pair looked down slightly and used the stationary portion before further camera input. Lighting and ship activity varied. All four windows had zero frame intervals above 50 ms. The server saved 0.12 and 0.25 percentage points of one core in the paired windows, while game CPU moved in opposite directions. CPU per rendered frame was similar or higher with the index. The samples did not establish a useful game improvement. Guest Wine Server RSS was about 29–30 MiB. Roughly 1–2 MiB of its PSS was swapped in later runs. The data do not establish a physical-memory saving from the index.

The first indexed run maintained 67.64 FPS, 61.10 FPS 1% low and P95/P99 15.57/15.97 ms across 600 seconds at the bridge. Guest game RSS rose 19.8 MiB and PSS 18.9 MiB. Wine Server RSS stayed at 28.62 MiB and the FEXServer PSS stayed around 0.89 MiB. FX footprint rose by about 79 MiB within this window, FX process compressed memory by 464 MiB and macOS swap by 164 MiB. After ordinary exit, the Wine processes and selected FEXServer were gone and Metal allocation fell from about 6,034 to 1,260 MiB. Host swap remained near 8.4 GiB. The final control yielded 570 seconds of frame timestamps and 600 seconds of Guest sampling. Its RSS/PSS rose by 51.2/50.2 MiB and host swap grew from 9,383 to 10,679 MiB. The incomplete frame window, differing camera angle, stalled exit and host-state drift prevent a matched ten-minute estimate of the index's memory or frame-rate effect.

A native Linux CI run reused the paired servers and the locked Proton-JE runtime. It verified successful insertions, file-name lookups on interior addresses, failed lookups after removal, reinsertion and final removal at 256, 8,192 and 20,000 simultaneous file-backed views. At 20,000, the medians for control and index were 963.3/257.2 ms to insert, 61.1/7.0 ms for 1,000 interior lookups, 332.5/26.5 ms for 1,000 remove/check/reinsert operations and 764.6/129.8 ms for final deletion. Wine Server PSS at peak increased by approximately 622 KiB, consistent with the 32-byte index entry per view. Authenticated offline DEV repeated the A/B/B/A test with historical RF and v0.2.0's dual-patch `ntdll.so`. At 20,000 mappings the corresponding medians were 2,711/2,074 ms, 80.9/49.4 ms, 342.7/179.6 ms and 1,390/774 ms. Server CPU during the high-map-count portion after insertion was 145/65 Guest clock ticks. At peak, Guest server PSS was approximately 28.8/28.5 MiB. The native CI sample shows the index storage cost more directly. [Native Linux runtime probes](https://github.com/LSJOP/Proton-FX/actions/runs/46934927236).

The existing NTSYNC path was active in the running server and game. A 20-second control snapshot measured 3.54 seconds of Wine Server CPU, of which 2.20 seconds were in the kernel, and approximately 10,119 reads and 7,632 writes per second. These are process syscall counters. A short userspace profile captured 71 samples, including translated JIT addresses without Wine function names. The captures leave request mix, lock attribution and per-handler costs open. The locked tree already implements Linux epoll, timezone-bias caching, the D3DKMT shared-object root cleanup, the `RtlWaitOnAddress` pending-alert fix and an owned NTSYNC mutex lifetime fix.

FX footprint was 27,216 MiB in the first control and 31,547 MiB in the final control. FX process compressed memory was 18,980 and 23,382 MiB and malloc in use was 1,113 and 3,396 MiB. Metal allocations remained near 6 GiB. FX's counters have overlapping categories. These symmetric-control observations show that run order and FX host state can account for a footprint difference of the earlier magnitude while the Wine module is fixed. They do not attribute all of the earlier difference to a particular allocator. The game had eight named FEX JIT mappings. A late indexed snapshot attributed approximately 214 MiB RSS to those mappings and 3.70 GiB to anonymous mappings without a more specific name.

The AArch64 build configuration of the locked Wine server advertises ARM64, i386 and optionally ARMNT. The x86-64 Unix client checks its own machine against that list during initialization. The server protocol version alone therefore cannot qualify an ARM64 server as a drop-in replacement for this x86-64 Wine client. The existing ARM64EC Native graphics route remains separate. [Server machine registration](https://github.com/jegglest/wine/blob/d360cd46d58bf6d2601dba414e0f84ad3ec0bd98/server/registry.c#L1869) · [Wine client machine check](https://github.com/jegglest/wine/blob/d360cd46d58bf6d2601dba414e0f84ad3ec0bd98/dlls/ntdll/unix/server.c#L1719).

The Wine CPU follow-up backports JE's XInput controller rescan fix to the loaded x86-64 `xinput1_4.dll`. It caches the device-interface key and checks Windows registry change notifications before repeating SetupAPI enumeration. The same pinned Wine source produced the control and candidate DLLs. The loaded game's stock XInput module was confirmed. The disconnected Linux probe returned the expected status in both builds across 120,000 calls each. Median time per 12,000 calls was 90.16 and 89.07 ms for control and candidate. Offline DEV repeat medians were 436.95 and 440.07 ms. With the candidate DLL active, a disposable Guest uinput controller changed the Windows API state from disconnected to connected and back. The candidate Steam run recorded EAC 301 and a rendered window before DEV shutdown interrupted the run. A later attempt reached Steam install-script evaluation and recorded no new game process. Official in-game acceptance, normal candidate exit and game CPU gains remain open. [JE backport](https://github.com/jegglest/wine/commit/575131f385ce36dfac83828207ad5ae7e9a3a1ba) · [Matched XInput build](https://github.com/LSJOP/Proton-FX/actions/runs/46932028151).

The FEX lab applies the upstream trap-flag guard to its syscall-return L1 optimization. It branches through the existing single-step dispatcher when TF is set. An ARMv8-A CI build delivered all five expected x86-64 trap locations in a warmed-cache regression probe. Offline DEV on RF's public-family builds observed five traps in the original dispatcher, two in the unguarded L1 build and five with the guard. This change is independent of the historical RF gameplay executable, TSO and allocator configurations. The Native graphics route keeps its prior evidence. [FEX upstream change](https://github.com/FEX-Emu/FEX/commit/26d8ec55fc7aaf7fd0e2e575c712cc17d5dca87f) · [FEX CI](https://github.com/LSJOP/Proton-FX/actions/runs/46931189467).

The separate page-protection diagnostic build uses Linux anonymous VMA names to allow direct RSS/PSS attribution from `smaps` when opted in. A native Linux probe read one named VMA at 336 KiB RSS/PSS. In offline DEV with historical RF, two named VMA ranges spanned 3,072 KiB of virtual address space and accounted for 336 KiB RSS/PSS with zero swap, before and after unmapping the test views. These values describe the probe process. The internal release remains v0.2.0 with the existing v0.1.0 and Proton-JE rollbacks. [Attribution build](https://github.com/LSJOP/Proton-FX/actions/runs/46931529944).

## v0.2.0 dual-Wine internal milestone · 2026-12-02

The existing CI artifact from run 46868331330 includes the thread reclamation patch followed by the lazy page-protection patch. DEV verified the mapped module fingerprint `d3fe6e87…`. Both groups used the same private VM, initial Prefix, RF translator and DX11 graphics components. The control ran first. Screens matched the bridge spawn facing the globe, with a small camera pitch and lighting difference. The candidate reran after a title-side anti-cheat connection error despite official bootstrapper EAC 301. The control had a transient post-bootstrap server communication error 35 and recovered on the title's own retries. The cause of the connection errors remains unverified. On the successful launches, both groups reached the bridge and the ordinary X11 window-close request returned to Steam. The candidate also moved, opened the Acquisitions menu and produced non-silent stereo Guest audio. The same binary passed the two earlier bridge launches and a normal close after relaunch. Cloud was disabled at launch and exit.

| 60 seconds at idle bridge spawn | Reclamation only | Both Wine patches |
| --- | ---: | ---: |
| Average FPS | 60.94 | 64.37 |
| 1% low FPS | 34.26 | 34.12 |
| P95 / P99 frame time, ms | 22.43 / 27.62 | 23.29 / 26.80 |
| Intervals over 50 ms | 0 | 0 |
| Mean Guest game CPU, % of one core | 374.6 | 363.7 |
| Guest game RSS, start → end, MiB | 4581.8 → 4588.4 | 4617.3 → 4622.8 |
| Guest game PSS, start → end, MiB | 4474.4 → 4480.9 | 4510.1 → 4515.2 |
| Host FX footprint during sample, MiB | 26233–26240 | 30179–30196 |
| Metal allocation during sample, MiB | 6059–6076 | 5952–5967 |
| macOS used swap during sample, MiB | 32168–32185 | 32542–32550 |

Short game samples showed similar frame tails and no large game-process regression. The single fixed-order pair does not establish a sustained benefit or the source of the higher second-run VM footprint. The module uses anonymous unlabelled VProt mappings, so this read-only sample cannot isolate their count or RSS. The earlier 79 MiB difference remains unattributed. The intermittent close stall was not reproduced on the same-scene comparison, and no exit-path patch was added. Long-session memory and swap remain open.

## Stage three Wine experiment · 2026-12-02

Backported the [WineHQ lazy page-protection metadata series](https://github.com/wine-mirror/wine/commit/571d2d4de775300a052a1a0b411aee90ec11fa4a) with the [missing-table scan follow-up](https://github.com/wine-mirror/wine/commit/a50195ea52d7) to the existing Compatible Wine and thread reclamation patch. The backport keeps JE's stack-guard update sequence and checks the allocation before updating the newly covered stack range. The experimental Unix module has hash `d3fe6e87c505b6c01024d0046d3a9806a6027cd17e09844e8637bcfe965129bb`. The independent rebuild produced the same bytes. The Wine ABI, server protocol, historical RF FEX, DXMT and WineMetal were held fixed. [Build and checksum record](https://github.com/LSJOP/Proton-FX/actions/runs/46868331330).

The baseline launch and both candidate launches returned official EAC 301. The new module was verified through the running game's mapped file, and the candidate rendered the 2560×1440 bridge, responded to movement and the Acquisitions menu, and produced a non-silent Guest stereo monitor signal. The candidate also reached the bridge on relaunch after a Steam service restart. One 45-second stationary candidate bridge window measured 62.21 FPS, 34.87 FPS 1% low, P95/P99 22.55/27.22 ms and no intervals over 50 ms. The available evidence did not establish that the baseline and candidate frame windows depict the same scene.

The first 110-second process samples around the opening-to-play transition showed baseline and candidate RSS growth of 399 and 320 MiB, PSS growth of 390 and 311 MiB, virtual-size growth of 561 and 532 MiB, and mean game CPU of 324% and 315% of one core. Input, scene and host memory pressure varied. The figures support a follow-up comparison on the same scene and do not establish the performance or physical memory benefit of the patch. In a late baseline snapshot, unnamed anonymous mappings accounted for about 3.74 GiB RSS and named JIT mappings for 267 MiB. The unnamed total has no Wine-specific attribution. At candidate close, the game initially outlived the ordinary window-close request, as it did on the baseline. Stopping DEV Steam ended the first candidate session. During that teardown, Metal allocations fell from about 5,800 to 1,297 MiB while host swap remained near 25 GiB. On the second candidate launch, the ordinary X11 window close cleared the game process and returned to Steam with Cloud disabled. The first close stall remains open. DEV restored the original Wine module and pre-test Prefix, checked the historical RF hash and returned Steam to its stock mapping. No new FEX or ARM components were deployed.

## FEX rebuild and Apple TSO · 2026-12-02

- The official FEX-2611.1 source and ARMv8-A Steam build settings are pinned in the new private CI workflow. The two fresh jobs produced identical SHA-256 fingerprints for all five binaries and identical resolved package and submodule inventories. Both ran the static x86-64 smoke program in CI. DEV also verified all five hashes, loaded the binaries with glibc 2.39 and ran the smoke program through Steam-enabled FEX with native TSO enabled. [CI run](https://github.com/LSJOP/Proton-FX/actions/runs/46849310712). The historical RF binary remains the gameplay reference.
- The authenticated online DEV used a private emulator directory with the five upstream binaries in the established Steam layout. The existing Wine reclamation module, DX11 options and Compatible Prefix were used. At 17:49 CST, Steam started the title and logged Cloud disabled at launch and exit. The selected upstream FEXServer was observed and the new official EAC log returned 210 before the bridge. After the test, DEV restored the pre-test Prefix snapshot, stock Steam mapping and historical RF path and verified the historical RF hash. The new build is reproducible for the captured CI inputs. Gameplay compatibility remains open.
- At the locked FX revision, the [architecture manual](https://github.com/fxgl/steamac/blob/30db882e366ec0eb0b8ca16524ff43fb26c7eb03/manual/architecture.md) lists Apple TSO for the Guest. Its [kernel patch](https://github.com/fxgl/steamac/blob/30db882e366ec0eb0b8ca16524ff43fb26c7eb03/guest/kernel/patches/0005-arm64-Implement-Apple-IMPDEF-TSO-memory-model-contro.patch) checks that the hypervisor permits the Apple control register to change before exposing the feature. The [upstream FEX interpreter](https://github.com/FEX-Emu/FEX/blob/4f9c1f1e36443d22d7655477e34f51b95b685bf1/Source/Tools/FEXInterpreter/FEXInterpreter.cpp) uses the native Linux memory-model prctl at runtime and keeps software ordering on the default path when the request fails. Compatible's x86-64 Wine executes through FEX, so the relevant Apple mode is the one selected on the native translator thread.
- AArch64 disassembly found the same memory-model prctl paths in the existing generic ARMv8-A control and L1 artifacts. The L1 diff loads the return RIP and cache entry, checks the key and branches to the hit or regular dispatcher. It leaves memory-model setup and TSO code generation untouched. This is a static observation. After the other FX session exited, the authenticated offline DEV kernel `7.2.9-steamac` read default model 0. The probe successfully requested TSO in a disposable thread, read model 1 in that thread and its child, and read unchanged model 0 in the caller. Historical RF and both existing ARMv8-A lab binaries successfully requested native TSO and exited zero on the same short x86-64 program. The control was retried with a fresh runtime directory after a server socket failure. Activation in the actual game and Wine processes remains open.
- The upstream allocator source still reserves with `PROT_NONE`, enables writes on commit and discards pages before restoring `PROT_NONE` on decommit. With unlimited soft and hard `RLIMIT_DATA`, the existing control ran a short probe with 11 successful 64 KiB write-enable calls, nine successful discard calls and nine successful `PROT_NONE` changes in the filtered trace. The trace includes process startup and teardown. A separate 240-million-syscall run exited zero after a 45-second sampling interval, with 40.49 seconds of child CPU time. Between seconds 5 and 40, sampled RSS was 8,848 KiB and PSS was 6,094 KiB. VmData was 2,854,768 KiB across the same samples. It establishes no long-run allocator overhead, fragmentation, JIT growth or game memory benefit.

## Internal milestone and FEX · 2026-12-02

### Paired FEX game launches on DEV

Both ARMv8-A artifacts from run 46813534849 launched through signed-in Steam on the bound DEV image with global and title Cloud disabled. Steam logged sync disabled on both launches. Separate emulator directories used the same rebuilt FEXServer and the same historical wrapper. Both launches used Compatible's game-tested Wine module, DX11 options and the same starting Prefix contents. The VM used eight CPUs and 12 GiB. The game process executable resolved to the selected FEX binary each time.

| FEX | Official EAC | Game result |
| --- | --- | --- |
| L1 patched, `426e14ff7063…` | 301 | Black screen before the bridge. At one sample RSS was 549,192 KiB and PSS was 518,739 KiB. One thread consumed about one core. 993 of the final 1,000 sampled Wine log lines repeated the same SIGSYS register/instruction pair. |
| Rebuilt control, `38b06c877a07…` | 301 | Same pre-bridge SIGSYS site in 996 of 1,000 sampled log lines. |

Neither launch produced a stationary bridge sample, movement, menu, gameplay audio or a normal exit. DEV Steam was stopped to end the stalled processes. Startup and Steam UI frame statistics have been excluded. No paired gameplay FPS, CPU, RSS/PSS, FX footprint, Metal, swap or long-session result is available. The historical RF binary, Steam mapping and launch options were checked on restoration, the pre-test Compatible Prefix snapshot was put back and the VM shut down. The paired stall blocks v0.2.0 promotion. The L1 patch's independent effect on gameplay remains unresolved.

The playable RF build receipt names the same base, local PRs 6, 7 and 20 from StonkGuy/FEX, a synthetic cache identity, Clang 19.1.7 and Steam integration enabled. The public-family CI build omits those local patches and uses the default disabled Steam integration. The original RF build tree was absent from this DEV Guest. These are candidate differences. The failing pair does not establish which difference matters. The newer JE pre-game crash remains a separate issue.

### Allocator evidence

The pinned RF source already descends from the [upstream on-demand commit](https://github.com/FEX-Emu/FEX/commit/679d6c7be602ce93d3ec8533f7e7f606cca384b4) and uses its rpmalloc submodule revision `ed227446afce6ff505b312bae1e10a3daaeeea39`. DEV's shell and Steam had unlimited soft and hard data limits. Under an explicitly imposed 16 GiB soft data limit, the existing ARMv8-A control completed a shortened x86-64 syscall workload with status zero. A Guest syscall trace recorded successful 64 KiB write-enable operations and same-address discard followed by protection removal, including 60 KiB and 4,092 KiB regions. This exercises the behavior of the existing control. The short trace does not isolate allocator CPU cost, fragmentation, long-run RSS or JIT cache growth. No additional rpmalloc patch or gain is claimed.

### Diagnostic exposure check

At baseline `62c2dc5`, the scan covered 356 Git objects reachable from local refs, including the two remote branch tips, logs from 58 GitHub Actions runs and 16 retained artifact archives. It checked the current DEV authentication value and its Base64 representation, values matching selected credential fields in private diagnostics, and common key/token signatures. Three initial log downloads required retries. No match was found in the scanned content. This is a scoped check of accessible history and artifacts. No credential rotation was triggered.

### Prior version and syscall probe

- Internal tag `v0.1.0` is `e1f42b25d65c585904b0a1de11f9b197506aad70`. Steam in the offline DEV Guest registered both versioned names using their existing IDs. Compatible's installed module matched the game-tested build. Disabling and enabling it preserved the Prefix directory and the stock JE mapping. The versioned overlay package retained its Wine license, source and artifact identity. No GitHub Release was created.
- Backported [FEX's generic syscall-return L1 lookup](https://github.com/FEX-Emu/FEX/commit/9eb5d92c0dc1b5893d9cdf838f6e7c86acb9cc35) to the pinned public RF source-family revision, with matched control and patched builds. The initial CI-native compiler target used SVE instructions unavailable in the FX Guest. Building both modules for ARMv8-A with generic CPU tuning resolved the Guest `SIGILL`. The [portable ARM64 build](https://github.com/LSJOP/Proton-FX/actions/runs/46813534849) and artifact checksum checks passed.
- In a 2,000,000-syscall static x86-64 probe, six interleaved samples gave 565.79 to 517.03 ms median wall time on the ARM64 CI runner. The same artifact pair ran in offline DEV-NATIVE with cache disabled and seccomp enabled. DEV medians changed from 366.42 to 290.63 ms wall time and 326.37 to 264.81 ms child CPU time. The patched DEV wall samples clustered around 265 and 316 ms. These measurements include process startup and cover this workload only. The game kept its deployed RF FEX binary and the patched dispatcher remains a lab result.
- Post-probe readback confirmed the original RF FEX hash, Compatible DXMT/WineMetal hashes, stock Steam mapping, and the immutable BASELINE. No new ARM graphics components were installed. The newer JE native syscall retry issue remains distinct from the tested L1 fast path.

On 2026-12-02 the dedicated Proton-FX 1.9.17 and HD2 FX 1.9.17 each booted offline on their bound disks with authenticated serial readback. DEV targets and the immutable BASELINE were checked. Native research resumed by validating the installed DXMT and WineMetal files against existing hybrid PE and ELF receipts. The last official game test on the Native route still stopped at EAC 206. See the [FX runtime isolation audit](docs/environment/isolation.md).

## Incremental ARM and Wine · 2026-12-02

- Audited the signed ARM64 FX 1.9.17 worker and WMTR host library, the authenticated DEV Guest and both installed toolchains. The Compatible game uses x86-64 Wine and DXMT with the already-native RF FEX translator, SteamOS, Steam client and Metal host. DXMT and WineMetal require the matching Wine Unix ABI. See the [component inventory](docs/architecture/native.md#component-inventory-and-migration-order).
- Recovered the previous backported module's 2026-12-01 EAC result of 301 from its isolated Prefix. On 2026-12-02 the same patched module passed EAC again and reached an interactive bridge. The game process mapped the patched x86-64 Unix `ntdll.so`, its existing x86-64 WineMetal and the DXMT DLLs. Movement, menu input and unmuted Guest playback streams were observed.
- Steam re-enabled Cloud after the offline-to-online boot and downloaded one save into DEV. Paused the dedicated DEV network proxy during that run and disabled the title and global Cloud settings from logged-in Steam. The first close stalled with transport paused and required intervention. The recorded exit sync was disabled and no upload was found.
- The rebuilt control and a second patched launch both returned EAC 301 and reached the bridge, with Cloud disabled on launch and exit. B and C used separate copies of the same starting Prefix, identical game settings and a 2560×1440 game window. The bridge camera was visually aligned to the same spawn and globe, with small remaining alignment and session differences. In the first 45 seconds, control and patched averaged 69.76 and 69.92 FPS, with 1% lows of 64.05 and 62.70 FPS. P95/P99 were 14.99/15.33 and 14.98/15.38 ms, with zero intervals above 50 ms. From second 5 through 45, Guest game virtual size changed by +378.8 and −2.0 MiB, and RSS by +12.7 and +5.8 MiB. Guest game CPU averaged 359.7% and 352.7% of one core. FX worker CPU averaged 453.3% and 449.0%. These short samples show a difference in virtual-size growth. The size of any resident-memory, CPU or frame-rate gain remains unverified.
- At the matched bridge, the FX footprint was about 23,130 MiB for the control and 24,280 MiB for the patched run, with around 6,100 MiB of Metal allocations in both. The control returned to Steam after ordinary window close and Metal allocation dropped to about 1,300 MiB. On the later patched relaunch, official EAC returned 301 again and the game reached the bridge. The ordinary window-close request returned to Steam with no game or Wine processes remaining. FX footprint fell from 22,917 to 17,409 MiB and Metal allocation fell from 6,047 to 1,295 MiB. Steam logged Cloud disabled at launch and exit on the final stock and patched runs.
- Both rebuilt modules logged the same handled access-fault sites in `NtWaitForSingleObject` and `NtWaitForKeyedEvent`. Their offsets differ by the expected code layout change, with identical faulting instructions. Both reached gameplay. This pattern is distinct from the newer JE's assertion and pre-game crash. Direct game-path instrumentation of the thread reclaim calls remains open.
- After restarting DEV and checking Cloud in the signed-in client, repeated the stock `proton-je-11.0-20261014-3-dxmt-local` launch. Its game process mapped the original Unix module, returned EAC 301, reached the bridge and exited after the ordinary window-close request. Restored that Steam mapping after the final patched run. The stock and Native installations remain available in their original locations.

## Runtime · 2026-12-01

- The isolated build backports [GE-Proton's nonblocking thread-stack reclamation and duplicate-queue fix](https://github.com/GloriousEggroll/proton-ge-custom/tree/50e528a245e02a3d32b5635b06b4558f2be4729d) to the playable JE Wine source. The same [Proton-JE probe](https://github.com/jegglest/proton-je/blob/120e4c442c3d87d4aa178586fadf58c30c7fb281/docs-je/repro/killed_thread_stacks.c) ran with stock, rebuilt unpatched and patched modules in DEV. For 200 terminated running threads, the rebuilt control retained 407 private regions and 612.2 MiB of commit. The patch left 1 region and 0.6 MiB. For 200 terminated suspended threads, the corresponding results were 406 to 152 regions and 611.7 to 229.3 MiB of commit. These snapshots measure probe allocations and working sets.
- A fresh stock JE launch reached the bridge in build 26568081. In a 20-second stationary bridge window, WMTR completion intervals gave 69.13 FPS average, 59.46 FPS 1% low, and 15.43/15.99 ms at p95/p99. The Guest process added 149.3 MiB of virtual size and 8.1 MiB of RSS between its 5- and 20-second samples. Guest game CPU averaged 290.1% of one core and the FX worker averaged 381.6% during the short sample. The stock game closed through the ordinary X11 window-close protocol.
- Steam registered and selected `proton-fx-compatible-reclaim` in DEV. That day's run ended with a black picture and gameplay remained unverified. The bootstrapper result was recovered during the next offline audit.
- Proton-FX Compatible passed official EAC and reached the bridge with Proton-JE 11.0-20261014-3 twice in one VM. Direct X11 window close returned to Steam both times with no remaining game, wineserver or winedevice processes. The earlier Alt+F4 stall remains a separate close path.
- The idle bridge sample measured 70.79 FPS average and 46.04 FPS 1% low from WMTR completion intervals. Guest game virtual size grew 537.7 MiB in 55 seconds. Guest RSS grew 21.6 MiB. Host Metal allocation fell from 6,006 MiB to about 1,144 MiB after exit.
- JE 11.0-20261027b-2 passed EAC with byte-identical DXMT, the existing RF FEX and an isolated Prefix. Its Wine log showed native syscall dispatch via `SIGSYS`, an assertion failure and then `0xc0000005` before gameplay. The [Valve Wine range](https://github.com/ValveSoftware/wine/compare/7fc704ef49c50e9702c9983a5250d5738697bb04...7b3ceaf8644bb5d57140903e12897efac69be16a) introduces Linux Syscall User Dispatch, updates its loader and signal handling, and changes synchronization. The [RF FEX upstream investigation](https://github.com/StonkGuy/eac-arm64-emulation-poc) identifies stale translator state on native syscall retry for the corresponding Proton Experimental build. The installed RF FEX binary was identical across the JE launches. A single-commit cause has yet to be isolated in DEV.
- The compatibility-first bridge run used HELLDIVERS 2 build 26568081, the existing Proton-JE mapping and x86_64 DXMT. The official EAC bootstrapper returned 301. FX captured gameplay on the bridge before and after movement. Opening the Acquisitions Center and switching tabs worked. The Guest playback monitor measured a non-silent stereo output signal during bridge gameplay. Physical listening was unverified.
- In the previous bridge run, Alt+F4 left the game on a black closing screen with its process still alive. Steam's Stop control ended that session and returned to the library. The Steam launch wrapper exited 0.
- DEV global Steam Cloud was off after both offline and online restart. Steam logged sync disabled on launch and exit. The existing DEV mapping and game settings were used.
- Steam installed Valve EAC Runtime build 10437216 on the follow-up attempt. The install queued a Steam Linux Runtime dependency and committed depot 1826331. The installed libraries are i386 and x86_64 ELF. The previous request had no scheduler entry.
- DEV-NATIVE used the original project CoW clone, authenticated serial access and the signed FX 1.9.17 layer. FX opened the bound DEV inode, the Guest had its own writable home, and BASELINE retained its immutable flag and original metadata.
- The pinned experimental tool loaded AArch64 Wine, ARM64EC FEX, ARM64X DXMT and AArch64 WineMetal through ARM64 Steam Runtime 4. Existing GPU readback and tool disable/reinstall evidence remain applicable.
- The upstream triangle probe completed 180 successful DXGI Presents and exited 0. The direct launch yielded zero positive Metal presentation timestamps. With the probe focused in Gamescope, the signed Host Executor recorded 174 positive timestamps in 180 callbacks.
- Steam discovered and loaded `proton_fx_native_experimental`. The HELLDIVERS 2 compatibility menu showed Proton-FX alongside Valve Proton and Proton-JE. DEV Steam logged selection of Proton-FX and restoration of the historical Proton-JE mapping. The window probe used isolated compatdata.
- The first Proton-JE + x86_64 DXMT run of build 26568081 passed the official EAC check, rendered the opening and exited through the normal Steam launch lifecycle. DEV exposed unmuted game audio streams.
- The same build selected the Native tool with a separate prefix and reused the existing game settings. The protected launcher downloaded its EAC Linux module successfully and returned 206 during Wine module mapping. No game renderer or bridge evidence was reached. The attempted Valve EAC Runtime installation did not produce a local receipt. This matches the symptom in [FX issue #36](https://github.com/fxgl/steamac/issues/36).
- The per-title Cloud toggle was effective in the historical run. Steam resumed sync after restart and downloaded one file to DEV before the Native run. No successful upload of a save was observed. Global Steam Cloud and FX statistics sharing were disabled for DEV after this run.
- DEV was returned to its historical Proton-JE mapping and launch options. The installed Native tool, test prefix and private recovery copies remain available.

## Current static

Levels 00–06 are evidence records. DEV preflight validates disk and signed FX identity. Resource decisions use live host conditions. Native source builds and static CI run independently of Guest and release acceptance. The source locks, build recipes and window patch reuse upstream components.

## Historical and open

Phase 01 is archived and checksum-verified. The historical FX 1.9.17 DX11 image and its Proton-JE/DXMT configuration supplied the source for BASELINE and DEV-NATIVE. Matched bridge performance remains open for the Compatible reclamation module and the Native route. Epic's Linux ARM64 client support and the Wine/WineMetal ABI are the limits for the proposed mixed route. See the [architecture comparison](docs/architecture/native.md).

See the [Level 00 evidence](docs/environment/level-00.md), [Native build and offline boot](docs/research/native-payload-20261201.md), [runtime evidence](docs/testing/acceptance.md) and [roadmap](ROADMAP.md).
