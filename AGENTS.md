# Proton-FX development

Use main for verified results and dev/core for integration. Keep the launcher project separate.
Never launch, stop, mount or alter production sessions, images, preferences or game state.
Before DEV writes, verify the complete Level 00 binding and repeat it whenever process, disk, SSH or boot identity changes.
Prefer an explicitly authorized, proven offline historical DEV seed under APFS CoW. Keep authorized Steam state private, verify cloud behavior before networking, and isolate writable guest tools, runtimes, prefixes and caches. Normal system compiler-cache sharing is allowed when it preserves production-specific data.
Keep source locks and minimal patches in Git. Store private evidence, VM data and builds under ignored local storage.
Use Steam's official authorization and game security checks. Stop heavy workloads when the host reports memory pressure or the user is gaming.
Label current static, current runtime, historical, upstream-reported and unknown results separately. Record reviews in PROJECT_STATUS.md and update the roadmap and changelog at each milestone.

Keep Proton-FX environment storage, builds and evidence under .local. Preserve the immutable BASELINE and use DEV-NATIVE for the historical DX11 recheck and later Native experiments. Phase 03 source builds may run independently of Level 00. Guest payload installs require Level 00.

## Upstream-first development

Use the GE-Proton integration model. Extend Valve Proton ARM64, Wine/ARM64EC, FEX, FX's official overlay, DXMT, WineMetal, WMTR and Steam Runtime through their established interfaces. Reuse the historical HD2FXNative configuration as compatibility evidence while keeping that project separate.

Adopt existing upstream implementations and fixes, official build scripts and toolchains, and proven project artifacts. Change only what reproduces a real compatibility issue. Keep patches minimal, avoid long-lived forks, and record upstream revisions and patch provenance. Use GitHub Actions for suitable builds. Reuse downloaded inputs, verified builds and prior tests until a relevant component or configuration changes. Prepare general fixes for upstream review where practical. Honor licenses and redistribution terms. Keep validation and documentation proportional to each change.
