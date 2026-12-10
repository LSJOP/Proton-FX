# FXFG input-only candidate

This candidate depends on the merged frame gate and the pinned FX 1.10.1 host.
It adds an opt-in input producer. It does not change WMTR dispatch, window or
drawable ownership, dual scheduling, game files, Steam, or the default
presentation path. An unresolved game producer must continue to report
`missing_temporal_inputs` and present the original frames.

## Reuse and boundaries

- [FG-Metal optical flow](https://github.com/nimbold/FG-Metal/tree/882dc7e8fa21d8192cfcf9ea0145bcff71dad54f/experiments/metalfx_frame_interpolator_R93/ffx-opticalflow-metal): reuse the unmodified FidelityFX V5 MSL from the exact prior motion-only experiment. See the copied [provenance and licenses](../../fxfg/vendor/fg-metal/README.md). The 1472×960 1.412/1.648 ms numbers belong to the earlier estimator sample, not this adapter or an actual game.
- [Apple GPTK](https://github.com/apple/game-porting-toolkit/tree/4f42344c90be22112f46becc3fb9687f423f2f88/game-porting-skills/skills/using-metalfx-frame-interpolation) and [Apple MetalFX technical session](https://developer.apple.com/videos/play/wwdc2025/211/): keep real depth, explicit projection, motion and frame timing. GPTK assumes a temporal producer; its presentation work is not imported. No supported depth-less substitution for this MetalFX entry was established.
- [FX](https://github.com/fxgl/steamac/tree/62e3371f3ae2aaa0af12dec304e5cc14e105c345) and [DXMT](https://github.com/StonkGuy/dxmt/tree/17896accb64afa6b06bf1bdbc6183f6d00a35667/src): the existing scene trace can prove resource identity and queue ordering, but a 1480×792 or 1976×1112 depth attachment and an RG16Uint/RG16Float alias alone do not prove the required camera convention or frame membership. Do not reinterpret the alias as motion.
- [MacLauncher](https://github.com/procrastinine/maclauncher/blob/fc6ef8b5ee573f0b79324e71d318935d08b424f8/website/src/content/docs/graphics/frame-generation.mdx) documents a VideoToolbox optical-flow and constant-depth image route. Its assumed depth is not admissible here. [Launch My Games](https://github.com/LaunchMyGames/oss-sources) publishes LGPL-2.1 Wine/DXMT corresponding source; that publication does not by itself establish a reusable motion/depth producer. [MetalUniversal](https://github.com/21Z121Z1/MetalUniversal/blob/main/docs/metalfx-frame-generation.md) illustrates an engine-owned render pass producing motion, not an extractor for the existing game resources. No code from those routes was imported.

## Integration contract

1. Load `FXFGInputs.metallib` once on the existing Metal device. Construct one
   `FXFGOpticalFlow` and one `FXFGTemporalInput` per presenter/ordered queue and
   extent. Pass two shader-readable, tracked BGRA8Unorm color textures owned
   by consecutive source frames. This first candidate rejects other color
   formats, memoryless resources and unrelated command queues; it does not
   silently reinterpret HDR/sRGB or perform a screen capture.
2. Supply real, shader-readable R32Float normalized depth from the current
   projection, its actual frame stamp and camera planes/FOV/aspect. If the
   game's depth is packed depth/stencil, the producer must verify it and
   export its depth plane and convention before using this interface.
   Provide a verified axis-aligned color viewport for the full depth grid;
   crop/scale is supported, arbitrary projection or noncoincident views are
   not. No equal-size heuristic establishes registration.
3. The estimator encodes two luma pyramids and current-to-previous flow in
   color pixels, produces a private 8×8 block field, then chooses a local
   depth-consistent nearby block and scales the displacement into depth-grid
   pixel units. Depth samples are not fabricated or modified. This heuristic
   does not reconstruct occluded surfaces; it needs local quality testing
   and does not prove disocclusion or UI-safe motion.
4. Provide explicit producer evidence for continuity, jitter compatibility
   and pre-HUD/HUD-safe inputs. Unknown or cut, pause, resize, camera reset
   or unverified HUD composition means do not encode; invalidate history
   and present stock. The current module does not auto-classify scene cuts
   or identify HUD in a final composited color texture.
5. Give the output allocation token from the owner's texture pool. The
   contract validates same stream/epoch, consecutive colors, exact current
   depth stamp, timestamp and metadata, then calls the existing
   `FXFGInterpolator.encodeBoundOn`. A nil output including history seed
   does not suppress the original frame. Consume private reusable output
   on the same queue before the next encode; invalidate on command failure.
   Single-queue ordered tracked accesses only; no submission, completion
   wait, CPU readback, window creation or on-screen presentation here.

## Local witness

```sh
bash scripts/build_fxfg_inputs.sh "$PWD/.local/artifacts/fxfg-inputs"
MTL_DEBUG_LAYER=1 .local/artifacts/fxfg-inputs/fxfg_optical_flow .local/artifacts/fxfg-inputs/FXFGInputs.metallib
```

The witness uses synthetic translations (including fast pan) and reads back
only in the standalone test to check direction and render-pixel scale.
Linux contract tests cover marker, viewport, invalid metadata and frame
fallbacks. The existing Actions job builds the ARM64 witness, shader library
and host candidate; it does not execute the GPU witness. Before game wiring,
check an independently verified real color/depth/viewport/projection packet
on the same real pair. Then test actual object edges, disocclusions, HUD and
scene cuts with the isolated owner pipeline. Successful compilation and the
synthetic motion fixture establish no generated game frames or FPS.

Remaining practical blocker: match the real depth producer and validate its
normalization, projection and frame relationship. The present candidate
cannot infer that from apparent color displacement. The separate WMTR
presenter must make the final decision after checked GPU completion.
