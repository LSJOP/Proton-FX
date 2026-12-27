# FXFG · WMTR host MetalFX

## Beta.10 · FX 1.12.1 · Pre-release

[Compatible 0.3.3-beta.1](https://github.com/LSJOP/Proton-FX/releases/tag/compatible-v0.3.3-beta.1)
at ca94f4c ships inside [launcher Beta.10](https://github.com/LSJOP/helldivers2-fx-launcher/releases/tag/v1.6.1-beta.10)
at cacaefc (2026122701). The core stays at 576e13f with environment 3ff62aa.
The approved input fa2c5d4 includes the installer, pinned renderer and internal
FXFG 0.1.0-beta.1. Protected run 52078360089, export 52081834911 and
[delivery CI](https://github.com/LSJOP/Proton-FX/actions/runs/52117018407)
bind the same signed bytes. Update manifests/fxfg-release.json and the delivery
pin together for future releases. Do not distribute FXFG separately.

A single-player 1080p DX11/DXMT bridge session verified the published DMG's
two modes, live status and original presentation after each switch off.
Both public archives and their inventories were checked. Keep quality experimental.
Private evidence is under beta10-1121/stage7/delivery. Stable stays at 0.3.2.

2026-12-27 · An isolated offline FX 1.12.1 Guest installed into an empty Steam tools directory. The registered entry ran a Windows command under Steam Runtime 4 in a fresh Prefix. Reuse preserved the directory identity. Missing cached libraries and a damaged installed renderer were repaired. An injected verification failure after the Linux exchange restored the 0.3.2 directory and verified its original inventory. A subsequent upgrade retained that original. The historical Beta.8 tool inventory is identical (61 pins), so that path reuses the tool with a new dispatcher. The test used an isolated HOME, the existing Guest OS and matching prerequisite archives. No game, EAC or online acceptance is implied.

For a bump, review the release lock and rebuild the dispatcher with `scripts/build_fxfg_entry.py --release`. Pin the completed lock in both delivery verifiers and the launcher. Keep the packaging commit separate from the core and environment commits. The owner-approved input digest, run, artifact, public keys and protected signer review remain mandatory.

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

## Beta.10 DEV

Use the existing dev/fxfg-1111 worktree. Private evidence is in .local/evidence/beta10.zh-CN.md and beta10/diagnostics/pairs.json. Keep the signed 14efae6 payload separate from c5b788c. The original trace finished before the 60 s window. Rebind any changed host with an exact DEV manifest before live use. Capture ON timing around the first endpoint tie and measure local guard coverage before any deadline adjustment. Do not count this short run as five-minute acceptance.

## Beta.9 retained installation · 2026-12-14

[DEV bridge evidence](../testing/beta9-fx111/README.md). FX 1.11.0 6a18f3d36c uses a different vendor WMTR digest but the same ABI 1 and 147 slots. All five sealed renderer files changed. Keep the complete verified Compatible 0.3.3-beta.1 inventory. No fresh upgrade from 0.3.2. Verify the vendor library actually opened by the worker because the reused host still labels itself 1.10.1.

Use scripts/stage_beta9_fxfg.py with the extracted verified CI 49150399479 directory for the immutable cache. Build a separate dispatcher with scripts/build_fxfg_entry.py --beta9-dev OUTPUT. PROTON_FX_BETA9=fxfg selects the DEV worker with GPTK disabled and fresh control state. Keep the existing private binding and session-key procedure. The signed cache retains its original dispatcher. The game run used the precursor c6969e8b with cached Guest payload. Final dispatcher 08b6446c passed idle Guest check only. The fresh control directory change also needs integrated rehearsal. Public Beta.8 admission remains unchanged.

## Delivery compatibility

2026-12-13 · Proton-FX `cec6af6`, launcher `59332c2`, signing preflight `342b995`. The [Beta lock](../../manifests/fxfg-compatible-beta1.json) pairs the signed FX 1.10.1 layer at `62e3371f3a` with the 0.3.2 RF base. All five renderer files differ from 1.9.17. The DEV pair `fe0b3c850949` / `73bb0dbeced0` came from the private advanced renderer. The old proposed Guest expected `6d6c5bea44c3` / `187eb37633f1`. The new dispatcher uses the local official WineMetal pair `8ee1d518f69c` / `4e89e2573e4d`, normalizes the three DXMT markers and preserves the Steam ID and prefix. Native session DXMT `81c06bec6a20` resolves 116 imports, DXGI 17 and WineMetal exposes 147 slots. WinePulse uses b9fe6e8 from run 48963541762. Static ABI checks exclude live calls.

Private evidence under `.local/evidence/fxfg-compatible-beta.XthvKJXz` includes abi.json, inventory.json, linux2.log and tx3.log through tx4.log. Steam probes in other tools blocked installation. Only an identified sibling wine and ntdll pair can pass the Wine idle check. The verified offline DEV boot used a temporary HOME and copies of the 53 tracked inputs plus WinePulse. The dispatcher prepared and rechecked the 61-entry tree. The launcher layer check passed, the original was retained and a harness reverse exchange restored the receipt. No persistent Steam changes. The Stable mismatch and tampered WineMetal were rejected. The [prior game evidence](#five-minute-dev-result) uses different bytes.

### Beta.8 experimental evidence

Build 2026121321 on FX 1.10.1 bound the real 1920×1080 game window. It measured 60.50 unique actual displayed FPS across 120.26 seconds with interpolation, versus 48.54 in an 18.00-second same-scene off sample. Original rendering fell from approximately 55 to 39 FPS. These are internal candidate results; stable 2× and full final App acceptance are not claimed.

The narrowly scoped Beta.8 production receipt identifies the exact host payload and observed game/window. It records the experimental release intent instead of altering performance acceptance flags. The release must retain protected signing review, payload and compatibility checks, no component network update, and an opt-in switch. Internal test signatures cannot ship; an internal run is not a public release.

After acceptance, a canonical `dev/fxfg` push matching `FXFG_ACCEPTED_SOURCE`, `FXFG_ACCEPTED_COMMIT` and `FXFG_ACCEPTED_APPROVAL_SHA256` stages the reviewed `delivery/` tree. Keep the exact payload including reproducible `Guest/dispatch.pyz`, `feed.json`, redacted `evidence.json`, `approval.json` and the two public inputs. Bind the evidence digest in the Guest window record and approval. Bind feed, source, version and signing key in the approval. Keep private evidence outside Actions.

The protected signer's `.github/fxfg-signing/approved.json` identifies the immutable `fxfg-accepted-signing-inputs` archive. Schema 1 requires numeric `runId`, `runAttempt`, `workflowId`, `artifactId`, full `sourceCommit` and exact `archiveSHA256`, `approvalSHA256`, `ownerReceiveKeySHA256`. Use the actual successful run and archive, then independently review and pin the descriptor digest in `FXFG_OWNER_INTAKE_SHA256`. Never substitute a local payload hash or a placeholder ID.

After protected signing, dispatch on the same source with `fxfg_signed_commit` pointing at the corresponding delivery tree plus `manifest.json.sig`. Pass the successful run ID, source SHA, artifact ID and archive SHA-256 for `fxfg-beta1-signed-launcher-input` to Beta.8. The hosted handoff remains unverified.

## Guest source interruption

The 2026-12-12 investigation keeps d9306b0 and 09ef530 as the host and evidence baselines. All new game captures use the isolated 1080p DEV route. A stop also reproduced with generation disabled on this instrumented route. This rules out a requirement for active interpolation in those captures. The older ON capture has no ownership trace, and the OFF runs still include the DEV adapter. Neither a common cause for every stop nor a stock-renderer defect is proven.

### Waits in the disabled runs

Private evidence lives under `.local/evidence/fxfg-1080p-*`. Handles and thread IDs below are specific to each run.

- `waits.LUlO8QxA` and `waitedge.4I6DsvLJ` show the renderer in NTSYNC_IOC_WAIT_ANY and DXMT in Wine per-thread futex alert waits. The latter addresses are alert slots. The progressing control links RtlWakeAddressAll, NtAlertThreadByThreadId and returning encode/finish workers. See JE Wine d360cd46 `dlls/ntdll/unix/sync.c` and DXMT `dxmt_command_queue.cpp`.
- `waitsignal.BnoQ1kci/stall.txt` shows main 015c last setting event 0x274 at 176.530917. Renderer 02b8 reset it at 176.539342 and entered an infinite wait at 176.539345. No later set or wait return appears through 184.407580. Main waited on address 0x6ffff53cb528 at 176.544817, timed out after five seconds and retried. Encoder 0278 released a different semaphore (0x2f4) at 176.546972. Encode and finish reached their address waits at 176.547127 and 176.559059. No missing DXMT completion or lost kernel wake is established.
- `waitowner.nvNrvTwP` orders the same main wait (.225095) just before the renderer wait on 0x28c (.225495), then encode (.232761) and finish (.247489). Wine identified 0328 as owner of critical section 0x6ffff53cb510. The event producer stopped setting the next event while downstream work drained. The relative order of the last two producer/renderer wait entries varies.
- `lockmap.Cg5X6kd0/host-run.log` records PartyChatWorker waiting on PartyAudio at 381.801808, then 015c waiting on 0320 inside the Wwise module at 383.861623. These are timeout reports. In three snapshots, Linux TIDs 4597, 4672 (PartyAudio) and 4683 (FAudio) were in FUTEX_LOCK_PI at 0x7fffcb218420, matching the loaded winepulse.so pulse_mutex at +0x17420. The audio main loop stayed runnable as CPU ticks advanced 2541 → 2628 → 2715. Neither the exact PI owner nor the mapping of 0320 to 4597 was observed. High-volume trace `pulse.rtvz0t2J` ended with writable size 4294967295 and lost the title. It cannot prove a particular capture callback was executing at a stall.

### DEV WinePulse candidate

[b9fe6e8](https://github.com/LSJOP/Proton-FX/commit/b9fe6e8) changes only the opt-in driver build, patch and progress regression. In the pinned driver an unsuccessful or empty peek can spin indefinitely with pulse_mutex held. Reject [invalid size results](https://www.freedesktop.org/software/pulseaudio/doxygen/stream_8h.html), stop dereferencing capture attributes in trace, return on no progress and silence only the remaining bytes of an allocated packet with discontinuity marked. The original fails the bounded failure injection. The patched driver passed [component CI](https://github.com/LSJOP/Proton-FX/actions/runs/48963541762) and [source CI](https://github.com/LSJOP/Proton-FX/actions/runs/48963540937). No ntsync, futex, Metal or queue changes. No claim of audio recovery on server failure.

The loaded DEV driver SHA-256 was `8b3e5335f6d62692ce8e10c6856f475b0aa94cebf2a622fb4076e9287af30bb3`, replacing `01029934d6f53641e9a07cbe8fbff59326651e33e574c8f1752134a16ebb26b4` temporarily. This is a separate compatibility-tool candidate outside the FXFG host payload. In `pulsefix.thbvZoq0`, the first 132.25 s had 7,827 original and 7,727 additional positive presentations (117.61 FPS, including a 1.441 s first-menu gap). Foreground loss at receipt 1033 revoked admission. Guest rendering continued with generation off. In-game quit, configuration and tool restoration and disk release succeeded. No five-minute credit.

In `pulseverify.f2FrBZBI`, the 10.001 s OFF baseline gave 592 unique original presentations. The first ON interval (558–676) yielded 1,774 originals and 1,735 additional generated timestamps in 29.743 s (59.645 + 58.333 = 117.978 FPS). Receipt 677 lost host foreground with Guest focus intact. On fallback, receipts 678–1877 covered 300.001 s without a missing receipt or an empty render interval, with 10–18 render callbacks per receipt and a maximum render gap of 41.397 ms. No generated callbacks appeared after the first OFF second. All 1,200 fallback receipts were in the background. This tests source progress only. Never splice the two foreground intervals or convert the background series into displayed FPS.

`report-source.py`, `postoff-summary.txt`, `live.jsonl` and the console record retain the worker, attachment, sequence and progress checks. Guest monitor attempts timed out. A separate output-only meter restricted to the FX process measured peak 0 in background, then 0.07989 over 299,520 float samples at menu return after the long OFF interval (`audio.swift`, `audio.log`). No microphone or raw audio was stored. This confirms signal at the latter check only. It does not show continuous audio or prove an error path executed.

### Five-minute DEV result

`fxfg-1080p-pulsecheck.yGNapz7f` reused the same host, inputs and loaded driver on signed FX 1.10.1 (62e3371f3a). Low-volume WinePulse warnings and thread observations replaced full tracing. The Steam AppID 553850 bridge used 1920×1080 and a 60 FPS source cap. The first menu was opened and closed during OFF. Walking, turning, reopening the menu and walking back worked during ON. A network interruption and recovery message appeared, without a sustained rendering stop. No multiplayer. Screenshots document the scene and controls. They cannot establish the quality of every generated occlusion or HUD transition.

| Interval | Original | Additional generated | Unique displays/s |
| --- | ---: | ---: | ---: |
| OFF baseline, 10.001 s | 598 | 0 | 59.795 |
| First 300.000 s ON | 17,969 | 17,602 | 118.570 |
| Full 315.232 s ON | 18,879 | 18,512 | 118.614 |
| Settled OFF, 8.003 s | 480 | 0 | 59.978 |

`evaluate.py` checks the loaded driver, attachment, same worker and single live layer. All 1,261 ON receipts (533–1793) were visible and foreground with no loss, gaps or empty render/real intervals. Count positive display times once, prioritizing originals over three shared timestamps. The exact first five minutes filter by display time from the opening of receipt 533, excluding the end boundary. Minute rates were 118.95, 119.28, 115.55, 119.58 and 119.48. Maximum ON render/display gaps were 45.685/60.941 ms. The bounded tail has 1,545 bracketed generated samples with no ordering reversal. The first two OFF receipts still returned 15 and 1 generated callbacks. The settled sample uses 1798–1829. See `validated.txt`, `live.jsonl`, `bounded-fxfg-trace.jsonl` and `host-run.log`.

After an initial zero, the 11 subsequent output-monitor probes all had positive peaks. No stream context or update-timing failure appeared in the bounded log. No prior lock-chain symptom recurred in play. This run demonstrates DEV endurance and sampled audio, without showing that the error branch executed in game. Keep the deterministic regression separate. Do not claim stock parity or a definitive root cause.

After in-game quit confirmation, PartyAudio disappeared, Guest focus was lost and primary renderer 4528 left by Guest time 519.66. Idle secondary renderer entries and DXMT remained. The observer triggered `QA_NO_RENDER_PROGRESS` and `QA_END observer_end` before title exit was established. Steam shutdown completed restoration. This tail is outside the ON interval. The active-game watchdog counts residual thread names, so require a title lifecycle check for normal exit. The earlier `pulsefix.thbvZoq0` quit did finish before its deadline without this watchdog. All three candidate sessions restored the exact DEV settings and tool hashes and released the disk with original WMTR unchanged.

### Release boundary

The local `internal-0.1.0-beta.1` directory under the successful run contains an unsigned DEV inventory, evidence hashes, source correspondence and notices. The owner inventory and launcher 523c41b `FXFGComponent.verifyTree` agreed on all 14 files (inventory SHA-256 `6a83c199a769d60952602d3d03fdd689d863dbab15d52b834af30f6cb54460ef`). No signed receipt or installable feed was created. The host has only its build-time ad hoc code signature. The temporary driver and private DXMT witness are outside this package. Do not install this tree into production.

Preserve the exact DEV evidence. Next resolve compatibility-tool delivery and qualify the production target independently of private DEV injection. Require quality, exit and control/lifecycle with the exact package, including reopening the launcher and stock recovery. On 2026-12-12 the protected signing environment reported zero secrets, the signing and feed refs were absent and the launcher production key and feed were nil. Follow the existing [custody procedure](#isolated-custody-and-canonical-feed-not-active). No trusted update, rollback or Beta.8 release is claimed.

## 1080p midpoint submission and source stop

On 2026-12-12 [d9306b0](https://github.com/LSJOP/Proton-FX/commit/d9306b0) retained the dedicated generation queue from 0894cfc. Only the 1080p presenter may commit a completed midpoint up to 4.17 ms after its nominal target. Motion admission, original scheduling, both requested display times, foreground checks and texture ownership are unchanged. The cutoff leaves 4.17 ms before the requested original. Actual display latency still depends on the layer. [Source CI](https://github.com/LSJOP/Proton-FX/actions/runs/48957588419) is separate from game acceptance.

The previous trace showed median VT times of 1.803/1.810 ms and generation queue waits of 0.067/0.065 ms for positive/missing generated feedback. Corresponding GPU buffer medians were 5.54/5.82 ms and p95 was 6.53/7.87 ms. These include registration and protection. Missing frames entered drawable acquisition 0.63 ms late at median. In the first candidate trace, 139 post-target commits received positive timestamps strictly between the neighboring originals. The sample ended on lost focus. This proves useful late submissions, without attributing the entire cross-boot rate difference to the cutoff.

| Foreground run from enable | Unique original | Additional generated | Actual FPS |
| --- | ---: | ---: | ---: |
| 20.99 s | 1,253 | 1,222 | 117.91 |
| 99.98 s | 5,981 | 5,900 | 118.83 |
| 208.74 s through last populated receipt | 12,385 | 12,260 | 118.07 |
| 254.50 s including the stop | 12,385 | 12,260 | 96.84 |

These overlapping windows start at receipt 583. Count each positive display time once on the single owned foreground layer, prioritizing originals. The full window excludes three duplicate timestamps. Walking and opening/closing menus worked. First menu opening coincided with a 1,499.82 ms display gap and a 1,365.10 ms render gap. Reopening did not reproduce it. Motion, occlusion and generated image quality remain unaccepted.

The final trace ends with frame 18498. Both displays were positive and the loan returned successfully. Receipts 1418–1600 had no frames. The main renderer waited in ntsync and both DXMT workers in futex waits with unchanged CPU ticks across 23 samples over 44.29 s. A separate OFF-only run stopped after receipt 326 with the same wait sites and the host WMTR executor waiting. The ON stop occurred in foreground. A focus change is insufficient to explain both stops. Wait sites alone do not identify the owner. See the subsequent [Guest wait analysis](#guest-source-interruption) for the producer and object trace. Steam shutdown restored the verified DEV files, settings and disk ownership in all three runs. Normal in-game exit, five-minute play, final signed component and nonresident launcher lifecycle remain open. Launcher c9baa54 and Stable are unchanged.

Private inputs and receipts under .local/evidence are in `fxfg-1080p-phase.6bxvedic`, `fxfg-1080p-sustain.MxUITkEm` (OFF) and `fxfg-1080p-foreground.c807Lca7`. Reuse the last directory's live.jsonl, display.py, bounded-fxfg-trace.jsonl, host-run.log and screenshots. All used the same private host SHA-256 `f3c4cffbb3d76d2b24fa0010b5d96cce64be606de964246754a185f209aa31d2`.

## 1080p real-game takeover · 2026-12-12

The `dev/fxfg` fast-forward preserves the original local DEV checkpoint `2645a49`. Only 1920×1080 was exercised for this takeover. The exact DXMT-to-WMTR attachment joined the Steam AppID 553850 process, its foreground Gamescope window and the native FX layer. The isolated game configuration was temporarily set to 1080p and capped at 60 FPS. Steam Cloud was off. An Easy Anti-Cheat connection error stopped the first complete launch before bridge admission. Restarting through Steam reached the bridge without changing EAC.

| Private DEV sample | Duration | Originals | Generated | Combined FPS |
| --- | ---: | ---: | ---: | ---: |
| `e257ec8`, OFF, same camera | 10.00 s | 599 | 0 | 59.90 |
| `e257ec8`, ON | 23.99 s | 1,297 | 643 | 80.88 |
| `0894cfc`, ON, consecutive one-second samples | 20.98 s | 1,254 | 887 | 102.04 |

Counts use positive screen feedback on the authenticated layer. The third row is a different boot and its one-second bins ranged from about 81 to 119 FPS. The first ON trace counted 659 midpoints already late at the drawable stage. For frames without positive generated feedback, median CPU encode-end to MetalFX GPU start was about 8.02 ms on the same command queue as the source. The dedicated 1080p generation queue reduced its measured commit-to-GPU-start median to 0.067 ms and kept original throughput near 60 FPS. Its remaining misses were typically late when the GPU finished. The GPU work in that command buffer includes motion registration and image protection as well as MetalFX. The dedicated-queue trace put p95 midpoint drawable acquisition at 0.051 ms, and 5% of its traced midpoints were already more than 1.77 ms late at acquisition entry. The two traces support the queue change and show the remaining timing limit. They do not identify the cause of older FX source interruptions.

After the short ON window, receipt 585 showed the bound layer still visible and no longer foreground. The worker revoked admission without receipt loss, and the QA controller cleared the request. Original-only rendering resumed. A later screen showed another player had entered the ship. No multiplayer measurements were pursued. The owned Steam shutdown restored the exact game configuration and Guest compatibility files, released the disk and test port, and preserved the signed stock FX and WMTR. This teardown did not establish normal title exit.

This earlier capture predates the five-minute DEV result. Final-package quality, normal exit and continuity across launcher quit and relaunch remain pending. The private QA witness covers the DEV target. The App still needs a trusted production path to the same render scope and a formally signed package with its own update trust.

Private evidence is under the existing `.local/evidence` directory in the `fxfg-1080p-restart.*` and `fxfg-1080p-generation-queue.*` runs. See [`e257ec8` CI](https://github.com/LSJOP/Proton-FX/actions/runs/48951829762) and [`0894cfc` CI](https://github.com/LSJOP/Proton-FX/actions/runs/48953294049) for the source checks. Neither run signs or publishes a component.

Earlier Beta acceptance was **held** at runtime candidate `ac56406`. The focused retest reproduced low callback throughput and missed midpoint deadlines, so the five-minute and quality gates remain open. See the [Beta acceptance report](#image-level-beta-acceptance--2026-12-11). The earlier 119.65 FPS result remains historical evidence for `d169aad`.

`dev/fxfg` starts from Proton-FX integration commit `0132029`. Stable remains v0.3.2. FXFG builds a private ARM64 executor for the signed FX 1.9.17 worker, with the default presentation path intact. The branch provides a native MetalFX encoder, real-drawable feedback and runtime controls. A producer has yet to bind the required scene inputs to the HELLDIVERS 2 swapchain. Dual presentation is pending.

## Beta.8 release scope — 2026-12-12

Use the [current Beta core gate](../testing/acceptance.md#fxfg-beta-core-gate);
older reports below are historical. Keep the feature held until the target's
real rendered output, sustained P0 fix, five uninterrupted minutes, quality,
toggle/fallback, launcher independence and normal stock recovery all pass for
the exact package. Full statistics attribution, last-game statistics and HUD
are follow-up work; artifact/integration protocol work is not blocked. Keep
unknown FPS fields null. Do not rely on the historical 60-to-120 result to
approve a different build.

The read-only unique bus name check is bounded and only qualifies an existing
same-scope service. A refusal is not a reason to activate a service or use a
second Wine server. A fallback needs independent AppID/process and confirmed
same-worker FX native layer/lifecycle evidence; do not infer a link from
concurrent focus, title, resolution or aggregate host FPS alone.

The optional native stage trace now starts with five consecutive healthy
supply/output windows in the same control epoch, then distinguishes sustained
submission loss from low positive original feedback while submissions continue.
The trigger tolerates isolated misses and never converts a host-wide signal
into title/FPS or root-cause proof. The actual layer/queue/frame evidence must
be inspected. This is diagnostic only; it does not change presentation.
Core normal-exit verification can be performed without emitting a last-game
statistics record.

For DEV only, the exact DXMT create/release observer now has an isolated
AMD64 Wine PE/UnixLib pair and a bounded same-account Unix datagram receiver.
It compares the same WMTR create result with the Host attachment using an
ephemeral opaque tag; missing evidence, overflow, retirement or reuse leaves
original rendering in place. The paired native PE and UnixLib compile, and
the local lifecycle/HELLO fixture passes. The actual Wine loader and Steam
Runtime private descriptor handoff are unverified. The next qualification
is a non-game window in the bound Wine instance, before another title run or
changing the control from OFF. This probe is outside the shipped files.

### DEV loader transport check · 2026-12-12

The signed FX 1.10.1 offline DEV image passed the host/Guest binding checks
(no network route, SSH or virtiofs host share). An isolated transport-only
canary and the existing x86-64 PE/UnixLib pair were staged in the Guest's
private runtime tmpfs with matching SHA-256. No target window or host claim
was created, and FXFG stayed off.

Two launch boundaries were reproduced. The installed Runtime 4
`_v2-entry-point` rejects `--pass-fd` as an unrecognized option. Its bundled
native ARM64 `pressure-vessel-wrap` advertises and accepts `--pass-fd=FD`; with
the existing FEX/runtime inputs and no variable directory it stops before
Wine with `Cannot copy runtime without variable directory`. The synthetic
receiver collected zero records (launcher exit 1). This is a launcher setup
refusal, not evidence that Wine rejected the pair or that the frame path
failed. Next, qualify the FD in the native wrapper and reuse the already
prepared Runtime 4 variable directory or an existing scoped launcher
interface without duplicating the runtime. Prove Wine's real create/release
and the exact Host attachment separately. Keep the launch gate off until
then. The signed DEV worker shut down, the image was released, and the stock
WMTR digest was unchanged. Private receipts are under
`.local/evidence/fxfg-window-wire`.

### DEV paired transport confirmed; exact real window still pending

Using the verified offline DEV image and existing non-game prefix, the
official Steam Runtime entry ran the exact Wine companion from an approved
canonical fixture path. Explicit FD inheritance for only the isolated
fixture produced the authenticated synthetic create and release packets
and a normal child exit. The old harness still checked an absent stdout
banner; do not call the overall fixture passed or repeat solely for a
banner. No real DX11 window association, MetalFX, or game run is claimed.
The runtime-only workaround is not a production design requirement.

Next verify a real DX11 swapchain attach and release against the exact
native layer. Keep verified runtime facts and false starts separate. The
pre-bridge stall research uses matched camera/scene, existing caches and
first-missing-stage evidence. Vulkan first-effect behavior is not proof
for DXMT waits or seconds-long stalls. Code, compile and controlled
fixtures are never substitutes for the required real-game stability evidence.

## Beta.8 early launcher integration contract (no accepted package)

Runtime version `0.1.0-beta.1` is independent of the launcher and Proton-FX
core. Reserve the component-only tag `fxfg-v0.1.0-beta.1`; do not create a tag
or public release for this handoff. The package root contains
`libwmtr_host.dylib` and `FXFGInputs.metallib`, plus required runtime-owned
resources and license notices. Preserve the input build's
`FG-Metal-LICENSE.txt` and `FG-Metal-SOURCE.md`, and include all applicable
notices and locked-source/build correspondence identified in the repository
[third-party review](../../THIRD_PARTY_NOTICES.md) before authorizing distribution.
Inventory every delivered regular file with `path`, `sha256` and `bytes`. Reject
traversal, link entries and unexpected files. Do not package the installed FX
vendor library; the executor loads that independently from the verified
installed FX App.

### Feed wire profile and trust

Use [launcher d734cf1](https://github.com/LSJOP/helldivers2-fx-launcher/blob/d734cf1/native-app/Core/FXFGComponent.swift)
as the committed compatibility baseline. The launcher implements the Beta
schema, exact signed inventory, transactions, and worker controls with its
production trust settings still disabled. Launcher c9baa54 now validates `fxGitCommit`. Production target evidence remains open. Retain signed inventory and redirect restrictions on network installation.

| Object | Wire contract |
|---|---|
| Feed | `schema: 1`, `channel: "beta"`, integer `revision`, numeric `expires` in seconds since 2001-01-01T00:00:00Z (launcher default Swift `JSONDecoder` Date), `revoked` as an array of exact component version strings, and `component` as the selected manifest or `null`. Require an explicit expiry and a nonnegative, monotonically increasing revision; same revision is idempotent only if it has the same SHA-256 of signed feed bytes. Do not reset the monotonic floor on rollback. |
| Selected manifest | `schema: 1`, `version: "0.1.0-beta.1"` for the first component, `channel: "beta"`, full 40-hex `sourceCommit`, exact `fxVersion` / `fxBuild` / `officialWMTRSHA256`, integer `wmtrABI` / `controlSchema`, `minimumMacOS`, `architecture: "arm64"`, `protonMode`, `graphicsMode`, `acceptance` and `files`. Match the launcher's current `fxBuild` reader, exact `CFBundleVersion` (currently `1.10.1`); pin `SteamacGitCommit` and full upstream commit independently in the accepted compatibility evidence. Proposed required additive `fxGitCommit` records the exact installed `SteamacGitCommit` string (`62e3371f3a` for the observed FX App); require both plus the official WMTR SHA-256 at activation once the launcher implements this field. Do not substitute the 10-hex value for `fxBuild` against the current consumer. Use the accepted Proton/graphics identifiers as consumed by the launcher. |
| Signed acceptance | Require `realGame`, `p0Fixed`, `targetWindow`, `basicQuality`, `dynamicControl`, `safeFallback`, `officialRestore` and `launcherIndependent`. For new Beta.8 receipts record `stabilitySeconds` (whole continuous game seconds rounded down, at least 120). Legacy receipts without a duration may be read using their original `fiveMinutes` flag; do not set that flag for a two-minute run or let it override an explicit short duration. The field does not replace the underlying real-game evidence. |
| Network payload locator | Signed manifest `payloadBaseURL` points to the immutable component version directory on an independently approved HTTPS endpoint. Fetch each exact `files[].path` from that base, with bounded `bytes` and matching `sha256`; reject missing locator for network installation, escapes, and redirects outside the allowed service/path policy. This is not an archive URL or a reference to core Latest. The same files can be transported together for the internal handoff using one immutable CI artifact ID and an independently recorded archive digest. |
| Signature transport | Detached signature over the original UTF-8 feed bytes, with no JSON reserialization; the configured feed URL plus `.sig` returns base64 of the exact 64 signature bytes. Verify with an independently pinned 32-byte raw Ed25519 public key. Pin endpoint and key out of band (never bootstrap either from the feed). Persist verified bytes, signature, accepted revision and digest for later selection verification. |

Use a separately reviewed FXFG-only Ed25519 key, with a fingerprint
`SHA256(raw 32-byte public key)` in the approval/receipt. It is not the core
`proton-fx-release` SSH signer, nor an Apple code-signing identity, nor a
fixture key. No verified FXFG production key or feed is configured yet.
The launcher's production fields remain disabled; exercise only non-shipping
fixtures until counterpart verification and protected custody are in place.

#### Isolated custody and canonical feed (not active)

1. The owner repository has an empty `fxfg-signing` environment with
   owner review and an exact `fxfg-signing` branch-only rule; no tag, job or
   secret is configured. The branch has not been created. The existing
   `compatible-stable` environment and secret are not used. Before adding a
   key, scope the signer to one reviewed FXFG signing job/ref only:
   no PR/unreviewed source execution or consumption of arbitrary scripts,
   no logs or artifacts containing private bytes, read-only repository
   permissions and no feed-write credentials in the signer. Before generating
   a key, verify an owner-approved encrypted offline recovery destination and
   a recovery/rotation procedure. Never place the key in either repository or
   use generic repository secrets. An offline owner-held signer may replace
   CI custody if protected secret storage is unavailable; it must produce
   the identical raw Ed25519 signatures. Provisioning alone does not imply
   publishing or pinning the root.
2. Publish only the public key, its fingerprint, audited fixture and signed
   receipt through the agreed handoff; the launcher verifies them and pins
   the key/endpoint out-of-band. A signing job can operate with the exact
   frozen runtime package and evidence without a running launcher project.
   The launcher can integrate later from immutable handoff bytes without
   access to the key or an online runtime process. No network installation
   configuration is required to verify an internally delivered bundle.
3. The canonical HTTPS feed target for future authorized public updates is
   `https://raw.githubusercontent.com/LSJOP/Proton-FX/fxfg-feed/beta/manifest.json`
   with detached `manifest.json.sig`. The dedicated `fxfg-feed` ref does not
   exist yet and the endpoint is not suitable for enabling download today.
   Store payload files under a separate immutable version/commit path; never
   overwrite them. Verify those bytes first, then publish manifest and
   `.sig` together in one commit using a distinct constrained publisher.
   Pin feed URL and validate resolved URLs; cache/CDN reads can straddle
   revisions, so a mismatched pair fails closed and can be retried later
   without changing the current component. The public-repository raw ref and
   public asset URLs are themselves publication: do not create or push them
   prior to authorization. No change to core Latest, Stable, main or
   `dev/core` is needed. If raw immutable delivery does not support the
   payload size, agree a separate approved immutable payload backend and
   fixture before activating the feed.
4. Withdrawal uses a newer signed revision and deny-list, never a revision
   reset. If the key is compromised, disable or replace the launcher pin
   through its signed update channel or equivalent authenticated owner
   decision; do not authorize a new key from the compromised feed. A
   component rollback cannot rewrite the pinned trust root.

### Internal delivery entry points

`scripts/fxfg_delivery.swift inventory PAYLOAD` writes the precise inventory
for a prepared owner-reviewed component directory. Supply the exact launcher
schema-1 feed (without a public `payloadBaseURL` for a bundled-only delivery).
`sign FEED PAYLOAD APPROVAL EVIDENCE PINNED_PUBLIC_KEY PRIVATE_KEY SIG_OUT`
signs the original feed bytes after verifying that the payload matches its
inventoried bytes and a separately approved acceptance record matches its
feed, component, evidence and pinned signing identity. The approval JSON
must contain `evidenceSHA256`, `feedSHA256`, `sourceCommit`,
`componentVersion` and `signingKeySHA256`. Approval is an operational
responsibility of the runtime/release owners: the helper checks binding, not
the truth of gameplay evidence. Signing inputs are raw CryptoKit Ed25519
representations. Invoke signing only in the authorized isolated signer;
do not commit or archive a private key or approval credentials.
`verify FEED PAYLOAD SIG PINNED_PUBLIC_KEY` independently verifies that
same detached signature and same staged bytes. The helper does not publish
or activate anything.

The Mac fixture `bash tests/test_fxfg_delivery.sh` uses an ephemeral test-only
key. Set `FXFG_LAUNCHER_COMPONENT_SOURCE` to the absolute path to the matching
launcher's `Core/FXFGComponent.swift` for a check against its actual parser
and tree verifier. Source/fixture success is not in-game component acceptance.

Current candidate scope, not a compatibility claim: arm64, signed FX 1.10.1
(`SteamacGitCommit` prefix `62e3371f3a`, upstream commit
`62e3371f3ae2aaa0af12dec304e5cc14e105c345`), WMTR ABI 1 with 147 dispatch slots.
The observed official WMTR SHA-256 is
`aed321f587d985333e8d783c1baa5e4db2e77ee3a00ee9b251f130e05d4f9933`.
An accepted receipt must also pin FX app identity, actual macOS/device and
Proton/graphics route. A stock worker is never hot-replaced. At the next
explicit eligible start, use `--wmtr-lib <absolute-version-dir>/libwmtr_host.dylib`,
`PROTON_FX_FXFG_VENDOR` for the verified installed official library and
`PROTON_FX_FXFG_CONTROL` for a private per-worker directory. Current image
candidate flags are `PROTON_FX_FXFG_IMAGE=1`, `PROTON_FX_FXFG_OFFSCREEN_REAL=1`,
`PROTON_FX_FXFG_INPUT_LIBRARY=<absolute-version-dir>/FXFGInputs.metallib` and
`WMTR_DRAWABLES=3`; these are fixture inputs until the exact runtime passes.

### Local control, worker matching and recovery

The [existing control](#hd2fxnative-control-contract-and-rollback) accepts only
an atomic `enabled` file containing `1\n` or `0\n` in an absolute owner-only
0700 directory. Missing/invalid means off. The runtime atomically writes
schema-1 `status.json`; use exact `worker_pid`, Unix `updated_at` no older than
three seconds, `requested`, `supported`, `active`, `state`, verified vendor
dispatch details and the current fallback indication. Distinguish requested
from actually generating. A diagnostic last fallback is not a live state.

A production reattachment record must bind component version/digest, worker
PID plus start identity, FX app/build and selected image to the same private
control directory; a live game target additionally needs the verified AppID,
process/session and native layer generation from the runtime, invalidated
on replacement, resize when applicable, exit or ambiguity. These are required
semantics; exact additive target/status fields await the implementation and
shared fixture. Worker-level status alone never proves the game window; do not
use `host_aggregate_fps` for game FPS. A stock worker is never hot-replaced.
OFF and failures drain FXFG and preserve stock presents without a resident
launcher or forced restart.

Serialize version activation/pointer changes with lifecycle leases. Keep
immutable side-by-side versions outside the signed App, and keep current,
previous and bundled candidates. Verify version and file tree against the
exact signed selected manifest immediately before launch. An update can stage
while a different version is leased but must not overwrite or delete anything
leased, or hot-swap a live worker. On expiry, revocation, signature or
compatibility failure, select only an eligible candidate backed by current
trusted signed policy; otherwise use stock. Never treat a revoked current
version as a rollback candidate. Where a currently running revoked worker can
be matched exactly, request original frames safely without restarting FX.
The launcher keeps its readiness independent of update transport failure.

The final acceptance receipt is one immutable package plus its signature/key
ID, digest, source commit, build and matching core acceptance evidence. This
early interface is not such a receipt.

## Host placement and inputs

DXMT `Present1` enqueues a dedicated presentation chunk. Its presenter acquires a drawable and applies scaling, gamma or HDR conversion on the render queue. WineMetal relays this through VirtIO GPU capset 30. WMTR calls 47 and 48 enqueue presentation on the original command buffer. Call 67 acquires the drawable from the existing game `CAMetalLayer`, attached as an overlay by FX. The FX scanout renderer's spatial super resolution is a different path. Retain the overlay and its window, input and fullscreen ownership for future FXFG presentation. [FX host dispatcher](https://github.com/fxgl/steamac/blob/30db882e366ec0eb0b8ca16524ff43fb26c7eb03/wmtr/src/wmtr_host.m) · [FX loader](https://github.com/fxgl/steamac/blob/30db882e366ec0eb0b8ca16524ff43fb26c7eb03/host/libkrun/patches/0013-rutabaga_gfx-macos-wmtr-context-type-for-remoted-DXM.patch)

`--wmtr-lib` loads the external executor, and libkrun verifies ABI 1 and the required exports. The private [build helper](../../scripts/build_fxfg_host.sh) builds the pinned WMTR host dispatch and reuses the signed 1.9.17 DXMT table in the same worker. The vendor table is an internal dependency pinned to the 147-slot table of the 1.9.17 release. FX main at `f2feccfad02e` has newer host lifetime changes with the same call IDs in the reviewed files. The prototype uses the release-matched source and vendor library. The DEV boot script verifies the vendor app, dylib signature and build receipt before selecting it. The stock executable, layer and Guest tool stay in place. Initial roll-out must use the external dylib on a dedicated DEV session.

The locked WMTR source handles temporal upscaling in call 58. Its payload carries color, output, depth, motion, jitter, scale and depth convention. It lacks the camera projection and a link from the temporal output to a particular DXGI swapchain and Present. FXFG observes calls 58 and 47/48 independently. A temporal call somewhere in a VM and a successful Present are insufficient grounds for binding textures. The locked D3D11 swapchain branches to plain Present or spatial upscale. A title supplying real depth and motion to a D3D11 shader can still make no call 58 at all. The first eligible producer must deliver exact source-frame identity, color history, matching depth and motion, camera planes/FOV/aspect and render interval. An eventual cross-queue path must provide an explicit Metal dependency and an ownership guarantee for the referenced textures. [Pinned DXMT fork](https://github.com/StonkGuy/dxmt/tree/17896accb64afa6b06bf1bdbc6183f6d00a35667/src) · [MetalFX SDK API](https://developer.apple.com/documentation/metalfx/mtlfxframeinterpolatorbase)

The retained Compatible game trace in `.local/evidence/v032-game/candidate/wmtr-game.csv` reached 4,988 cumulative drawable acquisitions and Presents across the opening sequence and bridge entry, with zero calls 56 or 58. It establishes that the sampled game did not supply scene data via WineMetal’s temporal-scaler interface. It does not classify the game’s internal render resources.

For DX11 research, identify an engine-produced, stored depth texture and the pass that consumes it before considering any frame binding. Color-based motion estimation can run on the host GPU on private Metal textures. It estimates apparent pixel displacement and cannot establish scene depth, camera parameters, per-object disocclusion or a HUD-free color plane. Apple Vision can return per-pixel displacement in a pixel buffer. Direct Metal compute would keep the experiment in WMTR’s GPU texture and queue model. Evaluate a candidate against stored depth and reference motion on known scenes before combining it with the encoder. [Apple optical flow API](https://developer.apple.com/documentation/vision/vngenerateopticalflowrequest) · [Apple MetalFX presentation and scene inputs](https://developer.apple.com/videos/play/wwdc2025/211/) Missing or ambiguous scene data should keep ordinary Present eligible and report the fallback reason.

## Native encoder evidence

[FXFGInterpolator](../../fxfg/FXFGInterpolator.m) uses the classic Metal command-buffer API used by the WMTR renderer. It consumes tracked GPU textures directly, reuses one private interpolation output, rejects invalid inputs and seeds history on reset. The caller must reset history after a discontinuity or a failed command buffer and use one ordered Metal queue, including all consumption of the reused output. The SDK used here marks both frame interpolation variants available from macOS 26. Its actual device checks and `shouldResetHistory` property govern the implementation.

On an M4 Pro with macOS 27.2.1 and Metal API Validation enabled, both support checks returned true. The 1920×1080 [GPU fixture](../../tests/fxfg_gpu.m) writes a moving foreground, projected depth and current-to-previous motion on the GPU. It verified a private output whose foreground centroid was x=852 between source centers x=844 and x=860. The same witness passed when loading the exact private executor dylib and resolving its MetalFX encoder. One row is read back only for the test witness. An earlier 48 px/frame fixture returned the current endpoint. A completed GPU command alone is insufficient proof of meaningful interpolation. The fixture checks missing metadata and reset without treating the seed as generated output. Raw results are under `.local/evidence/fxfg`.

The signed DEV worker loaded both the private executor and the vendor implementation. An authenticated offline D3D11 triangle probe through Compatible v0.3.2 completed all 360 Presents. The live control moved from disabled to requested and back. With no temporal calls, it reported missing inputs, zero generated frames and positive real drawable feedback. The fastest one-second sample was approximately 120 presented frames/s, all from the 1024×600 triangle. After DEV shutdown the CLI returned `worker_unavailable`. This run verifies host loading, switching and original presentation in DEV.

An interleaved A/B/B/A offscreen benchmark timed 93 warm command buffers per run with the same 1080p color, depth and motion workload. GPU command-buffer p50 was 0.094 ms in both controls and 2.915–2.927 ms with MetalFX. P95 was 0.100–0.184 ms in control and 3.357–3.374 ms with MetalFX. This is about 2.82–2.83 ms additional median GPU work in this fixture. The test serializes command buffers and samples their GPU timestamps. Game FPS, display pacing and input latency require the completed presentation path. Raw per-buffer time series and the private benchmark are in `.local/evidence/fxfg`.

The [Apple GPTK Skill](https://github.com/apple/game-porting-toolkit/tree/4f42344c90be22112f46becc3fb9687f423f2f88/game-porting-skills/skills/using-metalfx-frame-interpolation) describes a dedicated presenter with three drawables and ordered GPU synchronization. It assumes an existing temporal input path. FXFG follows its dual-present design for the pending display work. The reference uses the temporal upscaler to make those textures available. The [FG-Metal provider](https://github.com/nimbold/FG-Metal/tree/f5a3b34657ba87cbf8e7cb09c4c197f6cf1f590d/experiments/metalfx_frame_interpolator_R93) validates history seeding and consumption of a private MetalFX result. Its synchronous completion model is unsuitable for the WMTR request thread. Its [DXMT display-link report](https://github.com/nimbold/FG-Metal/blob/f5a3b34657ba87cbf8e7cb09c4c197f6cf1f590d/docs/feasibility/dxmt-framegen-step10b4.md) documents drawable ownership and presentation feedback, with pacing still open. [MacLauncher](https://github.com/procrastinine/maclauncher/blob/fc6ef8b5ee573f0b79324e71d318935d08b424f8/website/src/content/docs/graphics/frame-generation.mdx) distinguishes explicitly bound scene inputs from image-based estimation. Its documented MetalFX image route uses VideoToolbox motion estimation, outside FXFG.

FX Steam Launcher, Apple GPTK and FG-Metal report Apache-2.0. MacLauncher reports MIT. FXFG carries original code and a patch against FX, uses the system Metal and MetalFX frameworks and loads the installed signed vendor implementation. The Git branch and CI carry no vendor binary or third-party model.

## HD2FXNative control contract and rollback

Use `bash scripts/build_fxfg_host.sh` to generate the private executor and receipt in `.local/artifacts/fxfg`. Run the existing DEV launch with `PROTON_FX_DEV_FXFG=1` to select that executor. Omit the flag on the next DEV boot to restore the signed stock executor. Both routes run the same unchanged official FX worker. Host headers and dylib compile in the existing GitHub Actions check workflow. The local GPU is required to execute the witness.

The worker reads `enabled` in a private, user-owned control directory with mode 0700. The DEV launch uses `.local/config/fxfg`. The absence of the file or atomic publication of `0\n` means off, and `1\n` requests on. [Control CLI](../../scripts/fxfg_control.py) supports `on`, `off` and `status`. Poll the atomic `status.json` from the current worker PID and use a three-second freshness window. Show the user's persisted choice from the launcher preference. Show actual runtime state from `state` and `active`; require an active runtime before showing MetalFX · 2× as running.

Schema 1 publishes `requested`, `supported`, `active`, `state`, `worker_pid` and `updated_at`. Counters include WMTR Present requests per second, actual positive real/final Metal drawable feedback and generated presentations. Request rate is a worker-level diagnostic and may include more than one layer. Metrics are null while disabled or before the first measurement interval. Current states are `disabled`, `unsupported`, `waiting_for_present`, `missing_temporal_inputs` and `missing_frame_binding`. The status appears after the first WMTR context. While unavailable, the launcher should treat the worker as inactive. The current executor always reports `active=false` and zero generated presentations. Both JE and Proton-FX Compatible use the same host ABI when routed through WMTR.

Next, bind provenance-checked scene inputs to the exact swapchain interval and give a dedicated serial presenter exclusive ownership of that layer's drawable acquisitions when active. Keep bounded offscreen source and output pools, then present the interpolation between its exact two source endpoints. Check ordering with positive `presentedTime` feedback, stop generating on a missed deadline, resize, pause or invalidated generation, and drain before returning drawable ownership to stock Present. Only after that path runs inside FX can a 1080p game comparison establish FPS, pacing, input latency, GPU/CPU and unified memory overhead, HUD artifacts, fullscreen behavior and cleanup.


## Dot candidate: strict binding and pacing fixtures

The [upstream audit](fxfg-upstream.md) identifies where the title-specific D3D11 trace should begin. The new [frame gate](../../fxfg/FXFGFrameGate.h) rejects unrelated swapchains, generations, texture allocations, unsupported motion/depth conventions and missed midpoint deadlines. The [bound MetalFX entry](../../fxfg/FXFGInterpolator.h) uses the same encoder and requires a single ordered queue, resets on discontinuities, and returns only a private output with a presentation plan. No WMTR Present is intercepted or delayed by this candidate. The synthetic GPU witness can exercise the new path with `fxfg_gpu --bound`; it is not title evidence.

The public CI candidate includes the ad-hoc-signed ARM64 executor compiled against the pinned upstream and a standalone fixture, with checksums and source commit. It does not include the vendor implementation or a trusted vendor receipt. Before DEV deployment, build/bind with `bash scripts/build_fxfg_host.sh` on the Mac using the signed FX 1.9.17 copy. Run the bound fixture, then record actual resource provenance for one controlled bridge witness. Record Steam BuildID, renderer, VM boot identity and real drawable feedback. Only after identifying an authentic producer should its packet feed this entry and a dedicated presenter take exclusive ownership of the original CAMetalLayer. Keep stock presentation if any required input is unknown. No game binary or anti-cheat changes are part of this candidate.

## FX 1.10.1 migration

PR [#1](https://github.com/LSJOP/Proton-FX/pull/1) merged at `9d8d684`. Dot's frame gate checks texture provenance, generation and queue, consecutive real-frame IDs, camera semantics and the midpoint deadline. It retains the ARM64 fixture and the fail-open contract.

The current executor uses signed FX 1.10.1 and source `62e3371f3ae2aaa0af12dec304e5cc14e105c345`. It compiles the matching host dispatcher and shader-store bridge, and resolves the installed WineMetal table from the signed vendor dylib. The public WMTR ABI remains 1, with the same 147 call slots and capset 30. The new release handles queue replacement and restores residency sets on a failed GPU queue, drops per-context DXMT shaders on teardown, and routes DXMT statistics through the official frame meter. The stock FX window still owns pacing, VRR and final presentation. SteamOS idle memory reclaim stays enabled. The official new DXMT tool wraps Proton 10.0 as a separate compatibility tool. Existing DEV tools remain available independently. [FX 1.10.0 changes](https://github.com/fxgl/steamac/releases/tag/v1.10.0) · [FX 1.10.1 exit fix](https://github.com/fxgl/steamac/releases/tag/v1.10.1)

The DEV script in this branch expects `FX Steam Launcher - FXFG 1.10.1.app` within the existing private `.local/FX` directory. It reuses the verified DEV-NATIVE disk and the signed read-only 1.10.1 layer with a dedicated host home and preferences. Keep FX 1.9.17 as archival evidence. GitHub Actions packages the ARM64 candidate for local validation. Extract the artifact privately and use `bash scripts/build_fxfg_host.sh --stage ABSOLUTE_ARTIFACT_DIRECTORY` from the matching source commit to bind its checksum to the signed vendor app. Continue selecting the custom executor through `PROTON_FX_DEV_FXFG=1`. Omit that flag to use the 1.10.1 stock executor.

`PROTON_FX_FXFG_SCENE_TRACE=1` adds a bounded diagnostic in the custom host. The trace joins actual render/compute encoders, their Metal command buffers and queues, depth and color attachments and texture views, resource use and final drawable identity. Allocation tokens come from Metal objects and parent textures. The trace records neither pixels nor shader or constant-buffer contents. Depth attachments and two-channel texture uses remain candidates until their producing and consuming passes, scene semantics and exact swapchain interval are independently established. Status additionally reports the pinned FX version and generated drawable FPS. Zero generated presentations remains the expected fallback while the producer is missing.

The upstream FG-Metal coarse-to-fine Metal estimator ran on the local M4 Pro as a motion-only experiment. At 1472×960 it exported a 184×120 RG16Float field of current-to-previous displacement in render pixels. The 100-iteration GPU sample measured p50/p95 of 1.412/1.648 ms. Mean endpoint error was 0.51 px for a 24/-8 px pan, 3.70 px for a 64/-16 px pan, and 0.10 px for a foreground moving 20 px over a static background. The estimator supplies the expected motion direction and numeric format, with one vector per 8×8 block. The current FXFG encoder needs motion and depth at one common extent. An adapter would need spatial conversion and validation near object boundaries, at scene cuts and across HUD composition. It still needs verified scene depth and projection. The experiment omits the upstream smoke stage with constant depth and adds no estimator to the game runtime. [FG-Metal estimator and benchmark source](https://github.com/nimbold/FG-Metal/tree/882dc7e8fa21d8192cfcf9ea0145bcff71dad54f/experiments/metalfx_frame_interpolator_R93/ffx-opticalflow-metal)

### FX 1.10.1 DEV evidence · 2026-12-11

The official DMG matched its release digest and the copied app passed the original team and bundle-identity signature requirement. The signed worker mapped both the private executor and vendor dylib on the authenticated offline DEV image. The ring ABI checks matched the stock library exactly (ABI 1, 12,730,368 bytes, 135,168 data offset, 8,523,776 slots offset, 65,600 bytes per slot). The local candidate hash begins `aa7283db7868`. The bound MetalFX GPU fixture loaded that exact dylib and reproduced the 1920×1080 midpoint at x=852. The offline D3D11 triangle returned 360 successful Present calls. Positive drawable feedback was absent in this run, so the successful requests provide no visible-FPS claim. DEV shut down and the control was restored to off.

Both the stock and candidate runs used the existing Compatible tool and official offline Steam invocation for build 26568081. The candidate mapped `d3d11.dll` and x86-64 `winemetal.so` and produced an existing 2560×1440 game X11 window. Steam repeatedly logged `LogonFailure No Connection`. The bridge, normal title-window close and gameplay checks are unverified. The publisher documents that there is no offline play. [Official connectivity requirement](https://www.playstation.com/en-us/games/helldivers-2/community-and-support/)

The bounded trace captured 22 host Present requests on one game layer and Metal queue. It identified two actual single-sample `Depth32Float_Stencil8` allocations at 1976×1112 used with `Store` in 92 recorded depth bindings. One stored two-channel color allocation at the same extent appeared as both `RG16Uint` and `RG16Float` views. That alias and attachment dimension alone cannot distinguish motion vectors from intermediate data. The trace has no definitive consumer of that allocation and does not establish depth direction or range, the projection, or the exact real-frame pair. The request rate is not presented FPS. The executor reported zero generated presentations. Keep the gate closed and keep the launcher's UI integration pending.

Verified evidence and the reproducible offline harness are in `.local/evidence/fxfg-v1101`. The locally exercised binary is in `.local/artifacts/fxfg-1.10.1`. The [source-based ARM64 CI artifact](https://github.com/LSJOP/Proton-FX/actions/runs/48629620699) is built from `e8f0c42` and carries the version and source receipts.

### Existing online FX instance

A one-boot `--wmtr-lib` override used the existing signed FX 1.10.1 app and its saved disk and VM settings. The stock vendor dylib matched the candidate's receipt. Steam launched AppID 553850 with DXMT, and the worker loaded FXFG's vendor dispatch table. The trial captured 22 game Present requests on one layer and queue. It reproduced the two views of one stored allocation (`RG16Uint` and `RG16Float`) at the current 1480×792 render extent, alongside 92 Depth32Float_Stencil8 attachment records at that extent. This shows the aliased resource also occurs in the existing environment at a different resolution. A motion-vector consumer, camera data and exact frame binding remain unresolved.

The FX exit summary reported 94.4 average FPS over its startup session. One enabled-request sample reported 98.38 requests/s, 97.39 positive real drawable callbacks/s and zero generated frames. The window was subsequently observed black, so these counters do not qualify playable bridge FPS. Host memory pressure reached warning and swap rose above 16 GiB. The experiment was disabled and FX was shut down through its supervisor. No multiplayer activity was requested. Private host trace and sampled status are under `.local/evidence/fxfg-live`.

### Independent drawable presentation

The ARM64 executor now links [FXFGPresenter](../../fxfg/FXFGPresenter.h). Its caller owns the layer exclusively, offers the real texture and optional MetalFX output with a producer command buffer, and retains exclusive use of their storage until completion. One accepted interval can be in flight. A serial presenter waits for successful producer completion before acquiring drawables, blits on the GPU and submits midpoint before endpoint on a single Metal queue. The layer uses three drawables. The copy is GPU-local. An unavailable or incompatible midpoint drops back to the real frame when the real drawable is usable. Failed production, a hidden or reconfigured layer, and an unusable real drawable report failure to the caller. Stock handback requires stopping offers and draining the accepted interval.

This adapts the [Apple PresentThread reference](https://github.com/apple/game-porting-toolkit/blob/main/game-porting-skills/skills/using-metalfx-frame-interpolation/references/present-thread.md) and its separate presenter, tripled drawable pool and half-interval pacing. The bounded prototype uses Metal command-buffer completion before presentation instead of Apple’s shared-event pacing threads. It uses no copied upstream implementation. The upstream FG-Metal cadence report informed the positive-feedback and exact endpoint bracket checks.

Run the GPU fixture with `--present-30` and `--present-60` on the attached 120 Hz display. The standalone Cocoa fixture uses the existing MetalFX encoder and test scene on one visible CAMetalLayer. It returned 60 real and 60 generated positive callbacks in the central 30 Hz source sample, and 120+120 in the central 60 Hz sample. Callback-count/wall-window estimates were 30.25+30.25=60.50 FPS and 60.25+60.25=120.50 FPS. Every sampled generated timestamp lay strictly between its real endpoints. Each run had one zero callback outside the central sample. The initial drawable-acquisition order (real acquired before midpoint) had three intervals without a positive ordered endpoint bracket in the 30 Hz run. Acquiring the midpoint first and preflighting both copies before submission passed the two witnessed rates. Evidence is under `.local/evidence/fxfg-present`.

The executor dispatch does not call this presenter yet. FX's live layer still uses its ordinary drawable owner. The remaining integration is an exclusive handoff from DXMT/WMTR to this presenter and back, including a stock fail-open path across resize, pause and exit. This window fixture establishes callback cadence with controlled inputs. DX11 through FX, the earlier game black screen and the prior memory-pressure behavior remain unverified for this change.

### WMTR acquired-drawable route

`7bb8daf` adds an opt-in original-frame route for WMTR calls 47/48. Set `PROTON_FX_FXFG_ACQUIRED_REAL=1` for the temporary executor and request FXFG through the existing control file. DXMT remains the sole drawable acquirer and encodes the original render work. FXFGPresenter can schedule that exact drawable on the original producer command buffer, preserving the timed versus untimed call. A decline leaves the vendor call responsible for scheduling. Disable affects the next calls and requires no queue drain because this route starts no second queue, acquires no drawables and retains no additional frame resources. The status counters distinguish accepted and declined original-frame schedules. The generated-frame activity flag remains false.

The FX 1.10.1 in-process WineMetal/WMTR DXMT fixture passed with the existing signed vendor library. Its zero-size tests kept the command buffer healthy and recovered after growing the layer. The unattached case observed one stock fallback. The targeted timed test attached the layer and recorded one accepted FXFG schedule after resize. The fixture's layer was offscreen and yielded no display FPS evidence. Inputs from `dev/dot` and full ownership transfer for the asynchronous pair remain pending. Private evidence is under `.local/evidence/fxfg-acquired`.

### FX 1.10.1 Guest DX11 window probe

Reused the installed FX test app, its saved SteamOS image and the existing Compatible runner. The signed FX worker loaded the temporary executor. The checksummed DX11 triangle ran in a disposable Guest prefix with the existing Steam tools. The requested run returned 360 successful calls and exit 0. Gamescope focused the probe's AppID and the host recorded 360 acquired-drawable schedules. No sampling window reported a positive real drawable FPS. The disabled run also returned 360 calls and exit 0 with no increase in FXFG schedules, but Gamescope reported Steam focus at the sampled instant. This establishes stock submission with the switch off. It leaves the visible-output comparison unresolved. No generated game-layer frames were submitted.

To make the next comparison diagnostic, the acquired-mode JSON now counts total drawable callbacks and positive `presentedTime` separately for acquired and stock submissions, including while the switch is off. This can distinguish missing feedback from delivered zero timestamps. These new counters were compiled after the Guest run and are not part of its evidence. The Guest run was stopped after host memory-pressure warnings and swap exceeded 20 GiB. The temporary override exited through the FX supervisor and the control file was returned to off. Logs and the two probe receipts are in `.local/evidence/fxfg-acquired`. The asynchronous presenter still needs a producer-owned offscreen output and an explicit drawable-acquisition handoff from DXMT; the real-frame experiment keeps the original DXMT acquisition path.

### 1080p probe on the existing FX window

The existing DX11 triangle rebuilt at 1920×1080 and read back its render target with hash `15708a45`. The macOS TV stayed at 3840×2160 at 120 Hz, with a 1920×1080 logical desktop. The saved FX window produced a Gamescope mode of 1816×1022 at 119.84 Hz. The actual drawable extent and scale and MetalFX spatial setting were not sampled. No game configuration was changed.

With the temporary 1.10.1 executor, an acquired-only run returned 358 positive drawable timestamps out of 360 callbacks, measuring 119.67 originals/s across those timestamps. A second probe started on stock Present, enabled the acquired route and switched back to stock within the same run. Totals across both runs were 450 acquired callbacks with 448 positive timestamps and 270 stock callbacks with 267 positive. The second run had a combined 357 positive timestamps at 120.00 originals/s. There were zero generated frames. Both probes exited 0, FX shut down, and the experiment was returned to off. Logs are under `.local/evidence/fxfg-1080`.

[MacBox GDK at 5558f45](https://github.com/0xjohnnydev/macbox-gdk/blob/5558f452863eea089135e6c44b7b48276bd9e561/tools/macos/metal-bridge.sh) uses a source texture independent of the layer, one acquisition owner, midpoint-first acquisition, and the timed Metal Present API. Its FG path clears the interpolator UI input in the reviewed section. The separate interpolation bridge can supply an optional UI texture; that does not establish a HUD-less FX source. The GPL-3.0 code was reviewed without importing it.

The [DXMT source patch](../../patches/dxmt-fxfg-present-target.patch) splits the final color render from drawable acquisition. It retains the stock wrapper, gamma and HDR pass, and existing fence encoding. It applied to the pinned FX 1.10.1 DXMT source and passed the targeted x86-64 MinGW syntax check. The presenter has a permanent stop-and-drain operation for each instance. These are interfaces for the handoff, pending a WMTR producer that supplies the offscreen texture, closes stock acquisition for that generation, and restores it after drain. The source patch and drain API were not in the live probe binary.

### Offscreen DX11 originals on the FX game layer

The opt-in `PROTON_FX_FXFG_OFFSCREEN_REAL=1` mode uses the existing WineMetal wire. At drawable acquisition WMTR lends a private render texture through a target handle with the same texture getter. The existing DXMT final pass writes into that texture, including its gamma, HDR and scaling code. WMTR consumes the token at Present and passes the texture, frame serial and original command buffer to FXFGPresenter. This avoids deploying a replacement Guest DLL. Use `WMTR_DRAWABLES=3` for the explicit experiment. The new route allows one outstanding texture loan per layer. Only the presenter acquires a CAMetalDrawable while the generation is active. The next stock acquisition waits for the loan to return after producer and presenter GPU work. If the wait times out, WMTR returns no target for that call. It does not race stock acquisition against the presenter.

The existing signed FX test app, stock DXMT and the 1080p DX11 triangle were exercised. The all-offscreen run recorded 353 positive callbacks out of 360, at 120.00 originals/s. The compiled `b0d49c6` run disabled the mode during the same probe. The offscreen route recorded 77 positive callbacks out of 80, and the stock route recorded 278 out of 280 after handback. Both measured about 120.00 originals/s from positive timestamps within their respective intervals. The probe completed 360 Presents and exited zero. The private texture used RGB10A2Unorm at the 1920×1080 drawable extent. Evidence is under `.local/evidence/fxfg-offscreen`.

This validates offscreen original delivery and the timed handback exercised by the probe. It does not exercise resizing, failed GPU submission, the generated-texture producer or the dual-frame path on the FX layer. The committed path passes nil generated output. No test files or guest components were installed permanently.

The optional host input candidate is documented in [FXFG input-only candidate](fxfg-input-candidate.md). It is not enabled in the active presentation path.

See the [official API and source-reuse audit](fxfg-official-api.md) for the Apple-provider diagnostic and technology selection order.

See [verified-input integration and remaining gates](fxfg-real-input.md) for the handoff to the current FXFGPresenter.

See the [native double-buffer and controlled FX layer handoff](fxfg-native-candidate.md) for the current integration.


## Image-level Beta acceptance · 2026-12-11

**Decision — hold launcher integration and Beta promotion.** The current runtime candidate is `ac56406`. Its [CI](https://github.com/LSJOP/Proton-FX/actions/runs/48737829294) passed portable checks, ARM64 compilation and host ABI validation. The exact CI artifact was loaded in the signed FX 1.10.1 test app on the currently selected playable SteamOS image. The existing Steam tool, DX11/DXMT, SSH identity, online session, VM resources and 4K/120 Hz display were reused.

### Changes and isolated validation

- VideoToolbox has an independent deadline fallback after the producing GPU command completes. A delayed provider cannot withhold the original indefinitely. Late completion is discarded once the interval has been delivered. Staging remains single-flight until the provider drains.
- Refused or busy image offers no longer advance the fixed presentation clock. Accepted targets are bounded to at most three 60 Hz source intervals ahead of the current host clock.
- The existing status schema now distinguishes image generation, fallback and waiting states, includes per-reason cumulative fallback counters, and records stock feedback while disabled. Unavailable positive feedback yields null displayed FPS. The existing control helper accepts the process-scoped control directory from the environment.
- `tests/fxfg_image_flight.c` passed simulated source failure, cut, timeout, delayed callback and exactly-once completion checks. These are isolated policy checks. A real GPU crash was not induced. The existing image shader policy checks remain valid because their shader inputs and thresholds were unchanged.

### Live observations

| Check | Evidence and outcome |
| --- | --- |
| Disabled bridge baseline | One status window recorded 91.71 positive original callbacks/s and 95.70 Present requests/s. Startup also exhibited missing feedback and host aggregate counts above physical refresh. Treat the baseline as a callback sample with this attribution limit. |
| Enabled candidate | Retest recorded 1,675 positive original and 1,073 generated callbacks. Its last sampled rates were 7.95 original, 3.98 generated and 11.93 total callbacks/s. This fails the expected steady generated-output behavior. |
| Fallbacks | Retest counted 724 missed presentation deadlines, 14 motion timeout/missing results and 2 busy motion admissions. Source GPU failure, encode failure and presenter command failure counters stayed zero. No Metal command-buffer fault was reported. |
| Slow/fast camera and occlusion | Initial Guest mouse injection did not reliably produce a fast camera sweep. Native mouse capture produced changed camera views and near-character occlusion. Enabled and disabled captures both showed some near-character softness. Attribution of interpolation-specific ghosting is unresolved. Fast-camera quality is not accepted. |
| HUD and menus | Text remained legible in sampled stationary and movement frames. Later menu input did not produce a timely confirmed menu transition during the throughput collapse. Animated-menu and static-protection quality acceptance is incomplete. |
| Actual hard cut | No genuine game hard cut was successfully qualified. The scene-cut counter stayed zero. The earlier GPU hard-cut fixture remains isolated evidence. |
| Dynamic control | Both sessions accepted the existing on/off control and drained on shutdown. A complete stable off/on cycle during a five-minute accepted window remains open. |
| Five-minute run | Retest was stopped after about 125 seconds under the sustained abnormal-output rule. Five continuous minutes were not accepted. |
| Exit and recovery | The first session required Steam shutdown after the game ignored ordinary close. The retest accepted normal window close, removed the game process and returned focus to Steam. Both owned FX workers exited. Official bundle signature, original WMTR digest, saved configuration, image closure and disabled controls passed restoration checks. |

The first attempt (`efc5779`) also lost stable presentation. A host sample showed the WMTR executor waiting for work, without an observed blocked FXFG presenter stack. This does not establish the owner of the game-side stop. The bounded-clock change removed a concrete scheduling flaw, but the retest reproduced the output degradation. Do not attribute the remaining stop to VideoToolbox, MetalFX, FEX, memory pressure or the game without additional owning evidence.

Private evidence is under `.local/evidence/fxfg-beta`, with the final retest under `retry`. Relevant entries include `summary.json`, `retry/summary.json`, `status.jsonl`, `retry/status.jsonl`, `stall-sample.txt`, native on/off recordings and extracted frames, `retry/exit-status.log` and `restoration.json`. Screenshots and host recordings establish sampled visible behavior, with recording overhead present in the first attempt. The retest avoided video recording.

### Host integration contract

This contract describes the development candidate. Promotion remains gated by the live failures above.

| Area | Interface |
| --- | --- |
| Compatibility | Native ARM64, macOS 26+, supported MetalFX device. Exact signed FX 1.10.1, source pin `62e3371f3ae2aaa0af12dec304e5cc14e105c345`, WMTR ABI 1 and 147-call vendor table. Image mode currently accepts 1920×1080 color input. Other extents require explicit support validation. |
| Load | Start the existing signed worker with `--wmtr-lib /absolute/path/libwmtr_host.dylib`. Set `PROTON_FX_FXFG_VENDOR` to the official app's unchanged `Contents/Frameworks/libwmtr_host.dylib`. Verify artifact source, manifest hashes, signatures and FX identity with the existing preflight. |
| Mode | Process-only `PROTON_FX_FXFG_IMAGE=1`, `PROTON_FX_FXFG_OFFSCREEN_REAL=1`, `PROTON_FX_FXFG_INPUT_LIBRARY=/absolute/path/FXFGInputs.metallib`, `WMTR_DRAWABLES=3`. Constant depth 0.5, nominal near/far 0.1/100 and 60-degree FOV are image approximations. They carry no true scene provenance. |
| Control | `PROTON_FX_FXFG_CONTROL` names an absolute, private, user-owned directory. Start its `enabled` file at exactly `0` followed by newline. Existing `scripts/fxfg_control.py on`, `off` and `status` use that same environment variable. Writes are atomic renames. Default remains off. |
| Support and activity | Schema 1 `supported` describes MetalFX device support. `requested` is the requested switch. `active` requires recent positive generated callbacks. `image_approximation_generation`, `image_fallback`, `waiting_for_present`, `unsupported` and `disabled` distinguish current observations. Global support alone does not confirm usable extent, format or shader library. |
| Rates | `real_presented_fps`, `image_generated_presented_fps` and `final_presented_fps` use positive callback counts over the sampling interval. `presentation_feedback_available=false` produces null original/final FPS. `wmtr_present_requests_per_second` is a request rate. Counters are host-wide, so integrations must preserve this attribution limit until one game stream is explicitly bound. |
| Failure reporting | `image_fallback_counts` contains cumulative `motion_busy`, `motion_timeout_or_missing`, `scene_cut`, `source_gpu_failed`, `encode_failed`, `present_failed`, `present_deadline_missed` and `unsupported_extent_or_format`. `image_last_fallback` is the last observed reason, not a guarantee that it is still active. |
| Disable and unload | Publish off, allow the outstanding source/presenter loan to drain, then stop the owned FX supervisor. Unloading the override occurs at worker exit. A subsequent ordinary launch uses the official WMTR. Saved app settings do not select the candidate. |
| Stale worker | The control helper validates schema, timestamp age and worker PID. A stale or absent status yields `worker_unavailable`. |

### Remaining acceptance work

The next investigation must identify why the real game stops delivering stable source/presentation work during these sessions and why available midpoint time is repeatedly consumed by drawable acquisition. Before more gameplay, retain exact frame admission, source GPU completion, drawable acquisition and presentation targets around the failing interval. Then repeat only the affected game scenario. Confirm single-stream FPS attribution, fast-camera and occlusion quality, animated menus, actual hard cuts/history reset and five stable minutes before offering the component for HD2FXNative integration. Stable remains v0.3.2 and no release was published.


## Sustained-output P0 investigation · 2026-12-11

**Outcome: one measured presenter defect fixed; sustained-output root cause unresolved; Beta still held.** Continue from runtime `7ef1329`, not from the older Beta runtime. The [matching CI](https://github.com/LSJOP/Proton-FX/actions/runs/48742498373) passed. No Stable integration or Release was performed.

### First abnormal stage and causal limits

Reanalysis of the old `retry/status.jsonl` moves the first symptom earlier than the last 125-second sample. Around 10 seconds after enable, host-wide Present requests remained about 59/s while generated positive feedback fell to about 30/s. Around 15 seconds, requests remained about 60/s while original feedback was about 13/s. VT misses and busy admissions were too sparse to establish accumulating motion work as the first cause. The request counter is host-wide and cannot prove that the game stream still supplied 60 frames/s.

The new default-off diagnostic uses `PROTON_FX_FXFG_TRACE=/absolute/private/path.jsonl`. Its 8,192-event memory ring records a generation/frame key, actual Metal queue identity and `CACurrentMediaTime` timestamps. Source/GPU, VT, interpolation, drawable acquisition, submission, feedback including zero timestamps and texture-loan return are correlated. It performs no pixel readback or recording. In trace mode, per-frame receipt printing is suppressed. One anomaly (or control disable after warmup) exports the bounded ring once; ordinary execution leaves the trace disabled. The rollover/inheritance/exactly-once export fixture does not execute GPU work.

The short `114a2ad` diagnostic captured 201 source frames over 3.45 seconds. It had 198 positive original feedback events and no zero original events before capture. VT submission-to-completion median/p95 was 1.83/2.11 ms, original submission-to-GPU completion median/p95 was 1.83/11.33 ms, and source-to-loan-return median/p95 was 16.50/24.93 ms. This short interval showed no persistent VT or loan accumulation.

Frame 201 provides a concrete scheduling defect: MetalFX GPU work completed, a midpoint drawable was acquired with 3.47 ms still available, then acquisition of the second drawable took 13.16 ms before the first could be submitted. Eleven captured intervals crossed their midpoint deadline during the second acquisition. This identifies a cause of individual missed generated presentations. The automatic capture stopped on that condition, before a sustained throughput collapse, so it does **not** prove this defect caused the historical P0.

Disabled-mode observations also showed positive feedback disappearing while Present requests continued, then recovering after bringing FX forward. Frontmost/visible state is therefore a confounder. The old 7.95/3.98/11.93 result remains a failed callback sample, not proof of a game-side frame-rate collapse or memory leak.

### Minimal change and isolated validation

In image mode, submit a ready midpoint before acquiring the endpoint drawable. If the acquired midpoint expires or cannot be encoded, reuse that drawable for the original instead of waiting for a second drawable and discarding the first. Preflight original extent/device/format before submission. If endpoint acquisition/copy fails after midpoint submission, drain that submitted GPU copy before returning the source loan. Keep the existing single-flight gate, original fallback, bounded clock and control interface. No original FPS limiter, provider replacement, Guest payload or game configuration change was added.

`tests/fxfg_present_order.m` exercises the production scheduling method against a finite mock drawable pool, without GPU execution. It asserts that the first commit precedes second acquisition, expired/failed interpolation reuses the first drawable for the original, and an unavailable endpoint drains submitted work. Existing CI compiles both host and standalone variants. This proves scheduling policy and build integrity, not live throughput.

### Post-fix regression and restoration

The one `7ef1329` regression attempt was invalid before its FXFG phase. Source Present requests had already stopped about 35 seconds before enable, with no image frames or image fallback counts at all. The automatic script called this a sustained decline, but its baseline had no supply and should have blocked enable. `regression/summary.json` corrects the classification to `source_stopped_before_FXFG_enable`; preserve the original automatic report as evidence of the harness error. No post-fix original/generated/final FPS can be reported. Five-minute acceptance was **not passed**.

A late host sample showed the WMTR executor waiting on a condition for work, with no observed FXFGPresenter acquisition stack. The game process remained present and Guest SSH responded. This localizes the observed stop upstream of new image-mode processing, but does not distinguish Guest rendering, Gamescope, DXMT, host execution or other causes. Host memory warning/pressure readings are contextual and establish no leak or MetalFX root cause. Do not repeat this unchanged scenario or bypass the baseline gate.

The diagnostic session closed the game normally. The regression game ignored standard window close; Steam orderly shutdown confirmed game exit. The owned FX supervisor was then stopped and temporary credential helper removed. Both sessions passed official app signature, official WMTR digest, saved disk/SSH/refresh keys, no remaining FX workers, closed selected image and disabled control checks. The temporary library is unloaded by process exit; no official component was replaced. No game/EAC/image configuration or VM resources were modified.

Private evidence: `.local/evidence/fxfg-p0/existing-timeline.txt`, `repro/{trace.jsonl,trace-analysis.txt,summary.json,foreground.jsonl,restoration.json}` and `regression/{summary.json,acceptance.json,status.jsonl,foreground.jsonl,stopped-source-sample.txt,guest-at-stop.txt,exit-status.log,restoration.json}`. Exact CI input/manifest and temporary build are retained under each session's `build` directory.

Next required evidence is a valid disabled game baseline and a bounded capture that survives ordinary isolated deadline misses and spans the first **sustained** anomaly, including stock-path source/GPU stages. Investigate the source stop before further image acceptance. Once supply is stable, perform the still-open five-minute off/on/exit regression and remaining quality checks. Launcher Beta integration stays blocked.


### Follow-up: disabled-source diagnostics and baseline gate

`0f174cc` extends the same trace to stock Present while image mode is disabled: source submission, producer GPU start/end and positive/zero presentation feedback. A per-CAMetalLayer diagnostic identity and monotonic frame sequence now survive mode changes; these identities identify layers, **not authenticated game ownership**. The ring holds 32,768 events. Ordinary single missed midpoints do not export it; the control sampler can export after three low-source intervals following five supplied intervals, and prolonged zero original feedback also triggers capture. Callback tracing uses an immutable diagnostic handle rather than retaining the producer command buffer in the drawable feedback closure. The existing Drawable scheduling fix is retained.

`scripts/fxfg_baseline.py` is a tested, fail-closed acceptance predicate: continuous fresh samples, one confirmed game stream, foreground/visible window, FXFG off, finite rendered and positive presented rates for ten seconds. It does not limit rendering. The private previous acceptance harness now refuses its old host-aggregate schema rather than enabling on an unqualified baseline. Wiring authenticated game-layer samples and lifecycle into public status is still incomplete; the helper alone is not a working game binding or completed Beta interface.

The local host compile/ABI check, ring fixture and three baseline policy tests passed. No new game run has been made for this change. Apple documents FPS/frame interval and present delay in the [Metal HUD metrics](https://developer.apple.com/documentation/xcode/understanding-metal-performance-hud-metrics). This does not establish whether the HUD accurately counts FXFG final positive presentations. Process-only `MTL_HUD_ENABLED=1` remains the first live verification route; no global preference/environment was changed. The official worker log explicitly calls its scanout performance display estimated rather than DXMT game presentation timing, so it is not accepted as final FXFG FPS. Apple HUD, game built-in FPS, official FPS and bound FXFG feedback still need comparison in a valid session. No overlay or launcher UI was added.

Outstanding: official/custom-off/enabled differential evidence; original-supply root cause; authenticated game-layer statistics and saved last-game result; actual HUD verification; five-minute stability/quality/fallback/normal-exit acceptance. Beta remains held and no deployment is authorized by these isolated checks.


HUD integration constraint confirmed from the pinned FX source: `MetalHUD.configure` in `host/launcher/Sources/steamac-vm/MetalHUD.swift` overwrites inherited `MTL_HUD_ENABLED` using the child/headless/saved-request state; passing the environment variable alone does not enable it. The same source explicitly records VM crashes with KosmicKrisp (Metal 4), even while hidden. The prior worker logs show `kk` encoders. `Presenter.swift` also applies HUD mode from the official setting to game layers. Do not treat a forced environment setting as a validated process-only HUD solution or change the existing Vulkan driver to force this acceptance. This is source compatibility evidence, not a newly reproduced GPU crash. Official monitor integration and actual final-FPS display remain open.

Follow-up CI [48744689353](https://github.com/LSJOP/Proton-FX/actions/runs/48744689353) passed host build/ABI, ring rollover, scheduling and portable tests for `0f174cc`. No new live game acceptance is claimed.


### Official-route differential and FPS attribution correction · 2026-12-11

`7a79f38` makes unbound game FPS fields null. The previous numeric original/generated/final fields aggregated host layers; they are now retained only under `host_aggregate_fps` for diagnosis. `fps_scope=unbound`, `game_stream_id=null`, `game_fps_valid=false` explicitly prevent an integration from presenting those rates as game results. Original rendering FPS stays null as well. This is a correction to attribution, **not completed game binding**; no bound-layer or exit-record producer is claimed.

Official FX differential used the selected playable image, unchanged signed app and installed original WMTR. No candidate/FXFG environment or HUD injection was loaded. Two pre-game harness defects were isolated: expecting the official WMTR mapping before lazy loading, and omitting explicit WMTR while saved `wmtr=false`. The latter boots `steamac.gfx=vulkan`; existing DXMT then reports `host offers no wmtr capset (mask 76); open_ring failed`. That run is invalid as a DXMT control, not evidence that MetalFX failed. Use the unchanged official library via temporary `--wmtr-lib` to preserve the same DXMT transport as candidate runs without changing saved settings.

The corrected official-library run booted `steamac.gfx=dxmt` and the Guest reported `wmtr: connected`. It still did not establish a stable game baseline. Sampled `helldivers2.exe` checks were absent and the UI returned to Steam. Host game tracking ended at shutdown after 74 seconds with zero played seconds. Current Steam output included invalid FEX JSON under `compatdata/0`, a Proton copy error under that prefix and Fontconfig out-of-memory messages. These messages are retained as clues, **not a proven causal chain or the sustained-output P0 root cause**. No Guest repair, prefix reset, resource change or repeated unchanged game attempt was performed. No FXFG-enabled acceptance followed this invalid baseline.

The official stats source was checked: WMTR's frame export timestamps command-buffer completion; `FrameMeter` and `GameFrames` may fall back from DXMT to scanout. Those official statistics cannot be relabeled as actual final positive presentation FPS. Apple HUD remains incompatible/unverified on the observed KosmicKrisp path; it was not enabled. No replacement overlay or installed-app patch was introduced.

Private evidence: `.local/evidence/fxfg-p0-official/{route-mismatch.json,prelaunch-supervisor.log,worker.log,restoration.json}` and `.local/evidence/fxfg-p0-official-dxmt/{supervisor.log,worker.log,guest-failure.txt,restoration.json}`. Both workers exited and official signature, WMTR digest, saved settings, closed disk, disabled controls and removed temporary SSH helper checks passed. The installed app and saved HUD/driver settings were preserved.

Still required: a usable official DXMT game baseline, then custom-off/enabled comparison; verified AppID/window/layer/lifecycle join; qualified four-rate samples and atomic exit summary; official monitor interface/actual display; five-minute quality and fallback acceptance. Beta integration remains blocked.

### Game-metric reducer and official launch parity · 2026-12-11

The failed official comparison's detached Steam URI is not the launcher's
normal already-configured entry. The launcher restores the armed, identity-bound
DX11 host profile with the installed official WMTR, waits for Steam and verifies
the existing graphics/tool route before dispatching `steam -applaunch 553850`.
The independent messages under `compatdata/0` do not identify the Helldivers
prefix or prove a cause. Reuse the already-configured path without authorizing
repair, deployment, a resource override or other Guest configuration changes.

`scripts/fxfg_session.py` is the portable reducer for verified evidence windows.
It requires explicit AppID, Guest boot/PID/start, focused XID, host worker, layer
stream and layer generation evidence; continuity, focus and visibility are not
inferred from Present traffic or texture dimensions. Its reducer feeds the
existing baseline gate with independently sourced render GPU completion and
positive actual presentation feedback after the identity check. Unknown or
ambiguous values remain null. A matched genuine process exit may atomically
publish schema 1 `last-game.json` in the existing private control directory.
Min/max are over qualified windows, and raw FX/scanout estimates do not fill
missing actual-presentation counts. Window occupancy and FPS valid seconds
remain separate from game runtime. This is tested with portable fixtures only:
the authenticated lifecycle-to-layer producer and host/launcher connection are
not yet live, so no installation or game acceptance is claimed.

#### Window identity proof-of-concept (no deployment)

The launcher Thin JE release `proton-je-11.0-20261014-3` pins the
[Wine window implementation at `d360cd46`](https://github.com/jegglest/wine/blob/d360cd46d58bf6d2601dba414e0f84ad3ec0bd98/dlls/winex11.drv/window.c).
Wine installs the actual X11 whole-window ID as `__wine_x11_whole_window` on
the Wine HWND, removes it on X window teardown, and publishes Linux `getpid()`
as X11 `_NET_WM_PID`. The latter is not the Windows window-owner PID.
FX's WMTR call 72 receives the HWND and returns the new layer; stock focus only
toggles visibility for all game layers and is not an ownership signal.

The prototype `scripts/fxfg_window_identity.c` uses only the read-only
`EnumWindows`, `GetPropW` and `GetWindowThreadProcessId` window metadata APIs
and performs no process discovery by memory inspection, no hooks and no
injection. It returns a match only for one live top-level window with the exact
given XID, and rechecks the property and PID before returning. The portable
join `scripts/fxfg_window_binding.py` requires the authenticated Gaming Mode
AppID and XID, the process's Linux PID/start, an independently verified same
Wine server witness, and one exact current WMTR HWND/layer in the chosen worker.
It rejects multiple attached layers even if one is hidden, and completes the
join only inside two consistent Guest observations bracketing the host layer
snapshot.

Cross-compiled the helper through the existing local LLVM-mingw toolchain with
strict warnings. It has **not** been deployed or run. Still needed: establish a
valid official baseline first, confirm the installed window implementation and
a suitable EAC-safe same-server observer route, and wire actual lifecycle
witness collection to the qualified reducer. None of the synthetic tests are
game ownership or game FPS evidence.

#### Stock baseline under the normal launcher (2026-12-11)

At approximately 09:09 UTC the operator confirmed reaching the bridge after
starting from the installed signed Stable v1.6.1 launcher. Process provenance
matched the Stable bundle's networking wrapper, the authorized FX 1.10.1 test
app/image, and the stock WMTR library (both the exact boot option and the
mapped library). The effective guest renderer was DXMT, and the host
recorded Venus → KosmicKrisp, a 120 Hz output and a visible 1920×1080 Metal
layer. After the operator handed over the running session, a brief movement
and opening the game menu both worked. The stock log confirmed AppID 553850
focused and began official tracking. The operator then closed the game from
its normal UI; the same FX log inode recorded AppID 553850 ending as `exit`,
and the matching official JSON row persisted at 09:17:36 UTC (618 s process
runtime, 591 s FX-tracked play). FX's own reported aggregate was 100.2 average,
101.3 median, 65.0 1% low FPS and 2.5 hitches/min. These are official statistics,
not a substitute for game-bound raw/generated/final display counters. The
sample does not include minimum/maximum FPS. Stock FX remained open and was
not stopped merely to collect the report.

The earlier standalone worker/direct Steam URI trial did not reproduce the
normal launch route; its runtime errors do not establish root cause for the
actual launcher or the custom-WMTR running-session failure. This is a functional
baseline, not a frame-rate acceptance: FX's stock scanout estimate is not
game-scoped DXMT presentedTime evidence. No original or final actual present
FPS is claimed. No diagnostic helper or experimental library was loaded,
and no Guest or official FX settings were changed. Official Metal HUD was not
enabled: FX 1.10.1 warns of VM crashes with the actually running KosmicKrisp
path even when the HUD is hidden.

The custom-disabled comparison still needs the same normal launch path with
a reversible per-process WMTR selection, not a repeated direct Steam URI.
The session reducer must remain inactive for an unbound stream.

#### Same-route custom-OFF admission checkpoint (2026-12-11)

The accepted stock baseline was not repeated. The private onsite comparator
reused the v1.6.1 Stable scoped armed DX11 plan and verified the exact
publisher-signed FX bundle, existing image/active profile and mutation
generation, unmodified stock WMTR vendor, and the ad-hoc-signed ARM64
candidate from the existing CI at 8775841. Its only process launch changes
were the explicit candidate WMTR operand plus private OFF control and
pinned original vendor environment.

A bounded clean boot of that candidate mapped the exact custom WMTR in the
authorized signed disk holder, opened the expected owned forward and showed
DXMT in the current boot log. Original vendor mapping and current PID's
ABI/OFF status were not observed before the early gate expired, so the game
was not dispatched and no custom game baseline can be accepted. The
existing WMTR source initializes the vendor table and control in context
creation; early admission is therefore potentially circular and does not
prove any problem with game startup itself. The idle test VM was restored to
powered-off stock state via its official normal SteamOS shutdown, with no
worker/forward/image holder remaining.

The next comparator splits static-OFF dispatch from mandatory live
vendor/ABI/OFF acceptance. Strict loopback image-scoped SSH, signed worker,
candidate mapping, exact boot DXMT, and an explicit private zero request
remain mandatory before Steam. Both real vendor mapping and fresh owned
worker status remain mandatory after initialization, before any declaration
of success or game-qualified admission. Never enable FG on the basis of
this transport/bootstrap evidence. The optional game-bound statistics pipeline still requires an authenticated
live GameStream and a same-session normal exit before publishing a record.

The 7954928 development producer binds only native call-72 attach/retire and
Metal completion/present feedback. It is disabled by default and emits
bounded, sequence-numbered *unqualified* receipts only on an explicitly
owned worker transport. Existing control output remains unbound and aggregate
FPS null outside diagnostics. The consumer requires independently verified
exact worker, app, HWND/layer and before/after lifetime; lost/replayed batches,
retired layers, incomplete feedback or an uncertain process exit must not
admit generation or publish a record. This patch provides no new launcher
sampling or monitor, and is not the pinned 8775841 comparator artifact.

A subsequent scoped OFF run used the same armed launch path and reached
official Steam dispatch for 553850. The signed worker held the original FX
layer and both the pinned custom WMTR and original vendor library; the worker
reported DXMT ABI 1/147. The native window displayed the game's intro, title
and ship loading screen. The bounded launcher pre-check now waits for the
exact late signed graphics-layer descriptor, without skipping it.

The runtime status exposed a separate wire-schema defect: Objective-C boxed
the integer result of a logical expression as JSON `0`, but the OFF gate
correctly requires the Boolean `false`. Explicit Boolean boxing preserves
the existing state formula; no gate has been relaxed. A round-trip test of
the production expression reproduced the failure and passed all eight input
combinations after the change. This validates the schema fix, not steady
bridge presentation, game-bound FPS or the Beta connection.

The signed 341b072 candidate was exercised through the configured official
Steam route. Live strict OFF verification passed: both mapped libraries,
worker PID, vendor ABI 1/147, and Boolean request/active false, with zero
generation. The game reached the bridge and opened its in-game menu.
This does not qualify the continuous game-present stream.

For the next owned bind, the WMTR receipt now carries a coalesced main-thread
witness from its actual NSView/NSWindow and CAMetalLayer. Only attached,
non-occluded, active key-window layers are eligible; stale, hidden or
ambiguous native batches revoke admission. The existing transport can join
that witness between two independent authenticated Guest observations. This
does not infer AppID from the host window, read a screen capture, introduce
a second window, or implement the still-required live Guest identity source.

The 341b072 game closed via the in-game confirmation and FX saved its normal
`exit` lifecycle (395 s run, 372 s tracked, FX aggregate 99.6 average and
68.4 1% low). The custom worker stayed disabled, with no generated frames.
The numbers include non-bridge portions and are not presented-FPS proof.
The official SteamOS shutdown followed game exit; the custom override was
process-local and no longer applies. Ordinary pressure warning was recorded
without stopping the run.

For the Guest half, FX's pinned progress agent reads Gamescope AppID on the
main Xwayland root, while the actual game lives on the separate :1 Xwayland.
The read-only `fxfg_guest_focus.py` deliberately takes the focus XID from :0
but validates STEAM_GAME and _NET_WM_PID on :1; it brackets both, verifies
the Steam AppID cgroup and the exact Linux process start, and exports only
scoped identity. The transport can join this typed evidence with a matching
read-only Wine XID/HWND reply only after independent same-Wine-server and
private authenticated channel verification. The x64 Window helper was built
with the verified cached LLVM-mingw toolchain, but the live joined and exit
producers have not yet been enabled or deployed. No title process is modified.

In the next 1bfc885 OFF run the verified host build produced actual original
Metal completions and positive presentedTime callbacks from the visible
bridge CAMetalLayer. AppKit foreground was observed to change with the native
FX window. This remains unqualified before the exact HWND join.

On the same owned SteamOS boot, authenticated read-only observations matched
Gamescope AppID 553850 and its XID on the game Xwayland, a live game PID/start
in the exact Steam scope, and the unique Wine listener for the same prefix
device/inode and game namespaces. The real window omits the optional
STEAM_GAME hint, so a verified absence relies on independent Steam scope
proof; a conflicting or malformed hint is still refused. The listener may
not appear in the game's exact cgroup, so a fallback considers only a
same-uid owner in the same namespaces and exact server directory with the
pinned Wine command and live owned listening socket. No privileged reads.

The SSH shell is not in the game's runtime namespaces and the game process
does not expose a usable WINELOADER/WINESERVER shortcut. Do not invoke an
arbitrary outer-shell Wine or start a second server. The same-server HWND
query needs a supported existing Steam Runtime launch path, or another
upstream-verifiable Guest-to-WMTR ownership join. The Win32 helper was not
run and no generated FPS or Beta integration is claimed.

Valve documents a per-title Steam Runtime launch service in the
[Proton Linux debugging guide](https://github.com/ValveSoftware/Proton/blob/proton_11.0/docs/DEBUGGING-LINUX.md#getting-shell-inside-of-the-steam-runtime).
The next read-only check queries the existing App553850 bus owner without
activating a service or changing Steam launch options. Only the verified
same-user service executable whose process and mount/net/user namespaces
match the exact game qualifies. This route is not assumed to be enabled
on everyone's SteamOS and has not yet been queried inside an owned live run.

The owned OFF ingestion entry now builds its measurement window from bounded
consecutive status batches instead of accepting an arbitrary duration. It
requires an independently held OFF control lease, the exact worker and ABI,
fresh game/layer ownership on both sides, and real render/presentation
callbacks. Numeric booleans, transitions, foreign workers, and callbacks
outside the batch clock bounds refuse the measurement. This entry is tested
with synthetic transport fixtures and still awaits the authenticated live
HWND witness; no new native artifact or deployment was needed.

A read-only match for the well-known per-app Steam Runtime service did not
qualify on the owned native run. Valve also documents an existing unique
D-Bus connection name. Try that route only when the named alias has no owner.
Require exactly one known launcher executable with the same UID, mount/net/user
namespaces and full Steam AppID scope as the actual game. Recheck PID, start
ticks, same owner and uniqueness between daemon snapshots. Never activate a
service or execute a helper merely because a connection name exists. This is
not live HWND, rendering or performance acceptance. The owner can feed
`python3 scripts/fxfg_guest_service_probe.py` into `python3 -I -B -`
on the existing independently authenticated, process-scoped Guest transport.
It makes one bounded attempt while the title is in playable foreground, writes
no Guest files, and returns only a categorical result. A refusal or timeout
ends that D-Bus experiment; never use it as permission to start a new service.
