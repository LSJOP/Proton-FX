# FXFG technology audit and comparison candidate

Start with the [FXFG selection rules](../../fxfg/AGENTS.md). The official provider
probe is standalone and not linked into the production WMTR worker. Use the
existing [input candidate](fxfg-input-candidate.md) as the reference for exact
frame provenance, motion direction, scale and stock fallback.

| Apple surface | Reuse and hard boundary |
|---|---|
| [MetalFX Frame Interpolation](https://developer.apple.com/documentation/metalfx/mtlfxframeinterpolatorbase) | Keep the existing encoder. Check `supportsDevice:` and actual texture-usage flags on macOS 26+. Requires the two colors, motion and depth plus meaningful camera/timing. Do not infer near/far, field of view, or reversed depth from dimensions. |
| [VideoToolbox Motion Estimation](https://developer.apple.com/documentation/videotoolbox/vtmotionestimationsession-api-collection?language=objc) | Public macOS 26 session. Read source CVPixelBuffer attributes, then submit reference/current and retain inputs through completion. An immediate failure has no callback. Availability and reference-compatible pixel format must be measured on the target; log status, actual plane layout and FourCC. |
| [Vision Optical Flow](https://developer.apple.com/documentation/vision/vngenerateopticalflowrequest) | Targeted Vision request, explicit two-channel half output and worker-only execution. Do not interpret displacement direction, origin or scale until checked with a known translated pair. |
| [Metal Compute](https://developer.apple.com/documentation/metal), [Core Video texture cache](https://developer.apple.com/documentation/corevideo/cvmetaltexturecache) and [IOSurface](https://developer.apple.com/documentation/iosurface) | Reuse eligible IOSurface CV buffers; the candidate provides a GPU blit for a BGRA surface or one Metal luma pass to an R8 surface when the only source is a private BGRA texture. No CPU readback in providers. No zero-copy guarantee and no BGRA-to-NV12 converter yet. Only explicitly supported float motion formats can be mapped via the cache helper. |
| [MetalFX Temporal Scaling](https://developer.apple.com/documentation/metalfx/mtlfxtemporalscaler) | Valuable for genuine motion/depth provenance when actually called. Existing traces did not establish this path for the sampled DX11 title. No guessed extraction from an RG16 alias. |
| [Metal Shared Event](https://developer.apple.com/documentation/metal/mtlsharedevent), [CAMetalLayer](https://developer.apple.com/documentation/quartzcore/cametallayer), [GPTK present-thread reference](https://github.com/apple/game-porting-toolkit/tree/4f42344c90be22112f46becc3fb9687f423f2f88/game-porting-skills/skills/using-metalfx-frame-interpolation) | PresentThread is reference code, not a system API. Keep providing immutable frame identities and ownership contracts; Codex owns cross-queue synchronization, drawables and dual scheduling. Do not call Apple providers on the WMTR request thread. |
| [Metal 4](https://developer.apple.com/metal/) | Probe Metal4 interpolation support separately. An available API does not imply that current Metal 3 command buffers can encode Metal 4 work. This candidate does not migrate the device/queue ABI. |

## A, B and C

**A · Scene inputs.** Keep FX/DXMT source and trace evidence. Verify stored
depth producer, consuming pass, projection and exact frame ownership before
binding. No confirmed HELLDIVERS 2 scene producer was found.

**B · Image inputs first.** `FXFGAppleMotion` provides async VideoToolbox,
worker-only Vision, and optional GPU staging. The standalone fixture uses the
same 1472×960, +24/−8 translation as the existing estimate comparison. It
reports input acceptance, raw output representation, cache mapping and
latency. These are not comparable to FG-Metal GPU timing: Apple numbers are
end-to-end callback/worker time, while prior FG-Metal numbers are GPU time.
Run this witness beside `fxfg_optical_flow` on the same Mac; calibrate signed
direction, block center and displacement units before adapting either output.
No Apple flow result feeds the live MetalFX gate yet. Image-based
approximations are not engine evidence, and no fake depth, fixed motion or
guessed camera enters the actual game path.

**C · Direct optical flow.** Keep the pinned native FG-Metal control, with
in-process GPU conversion and no screen capture. Evaluate a software/wrapper
alternative only if Apple's or MetalFX's limitations are confirmed. No
second presenter or full rewrite in scope. Apple's separate [VT low-latency image interpolation](https://developer.apple.com/documentation/videotoolbox/vtlowlatencyframeinterpolationparameters) can be evaluated without engine depth/motion if needed; it is not a successful MetalFX binding. MacLauncher's [GPU bidirectional consistency warp](https://github.com/procrastinine/maclauncher/blob/9096c1e7acee9061668efa53bf9d3ac4d365718a/src/modules/shared/reshade/native/image-pair-kernels.hpp#L53-L85) is a reference for C, not imported here.

## What to reuse from mature projects

- [FG-Metal](https://github.com/nimbold/FG-Metal) is Apache-2.0, with the reused
  AMD shader MIT-noticed. Its supervised, specific Highball/D3DMetal test
  is not generic FX/WMTR evidence. It documents gating and freeze/compatibility
  limits; reuse its proven shader and test inputs, not its presentation path.
- [MacLauncher providers](https://github.com/procrastinine/maclauncher/blob/master/docs/graphics/PROVIDERS.md)
  distinguish VT motion + constant-depth MetalFX as an approximation, Vision
  optical flow and VT frame processing as separate image routes. No constant
  depth copied. The [actual VT provider at 9096c1e](https://github.com/procrastinine/maclauncher/blob/9096c1e7acee9061668efa53bf9d3ac4d365718a/src/modules/shared/reshade/native/image-pair-generation.mm#L345-L485) demonstrates IOSurface-backed 8-bit luma, a padded 16×16 motion grid, and CPU vector filtering/upload. That last step and its 100 ms expiry are not drop-in for WMTR.
- [Launch My Games corresponding source](https://github.com/LaunchMyGames/oss-sources)
  is LGPL-2.1 Wine/DXMT integration source. It does not establish a standalone
  reusable native FG engine or a HELLDIVERS 2 input producer.
- [lsfg-metal](https://github.com/itsOwen/lsfg-metal) current source could not
  be directly confirmed. The indexed project description excludes separately
  supplied Lossless Scaling shaders from its shim license. Do not import
  that payload or claim a clean-room production substitute.
- [MetalUniversal](https://github.com/21Z121Z1/MetalUniversal/blob/main/docs/metalfx-frame-generation.md)
  demonstrates engine-supplied object motion and records its production gate
  as closed pending visual/pacing validation, not a ready FX integration.

## Handoff

`bash scripts/build_fxfg_inputs.sh "$PWD/.local/artifacts/fxfg-inputs"` builds both
ARM64 fixtures with the macOS SDK and delivers the shared shader library.
Run `fxfg_apple_motion` on Apple Silicon and compare against
`fxfg_optical_flow FXFGInputs.metallib`. Check cold/warm callback time, output
layout/direction/scale, temporal continuity, errors, viewport/HUD and memory.
Only then adapt a validated Apple-produced field. Existing CI compiles and
packages the probes but does not stand in for target GPU or game tests.
