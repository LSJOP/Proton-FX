# Corresponding source for bundled FXFG in HD2FXNative Beta.15

Source for the bundled binaries follows. No user data or VM image is shipped.

- **Compatible renderer.** The five unmodified DXMT / WineMetal Guest files
  under Compatible/renderer come from FX 1.10.1 (62e3371f3ae2aaa0af12dec304e5cc14e105c345).
  They are distinct from the current FX host. See the DXMT guest LGPL licenses,
  the FX notice, the immutable build sources linked below and the corresponding
  upstream source distribution at
  https://github.com/fxgl/steamac/releases/download/v1.10.1/FX-Steam-Launcher-1.10.1-gpl-sources.tar
  The installer clears the 16-byte Wine builtin marker for the three DXVK
  entry DLLs. Source and installed hashes are pinned in the release source.
- **Compatible installer.** The original Proton-FX 0.3.2 archive includes
  build instructions, notices and patches. Corresponding Wine source is at
  https://github.com/LSJOP/Proton-FX/releases/download/v0.3.2/wine-source-v0.3.2.tar.gz
  The dispatcher and assembly scripts for this distribution are at
  https://github.com/LSJOP/Proton-FX/tree/9ca3773e475f0ec994b99b4456f9b5f4fd90af83/scripts
- **Guest DXMT d3d11.dll**, SHA-256 258fc582d9ed31c609e692e1f1e7248d72eebc3b9181c81ea230f49bbfb28ff1.
  Copyright Feifan He for CodeWeavers and contributors; LGPL 2.1 or later.
  The `dxmt/` tree starts at e94c312f5c054263acf261cfa109edf13e757587
  plus FX's 62e3371f3ae2aaa0af12dec304e5cc14e105c345 patch set and includes
  the exact changed swapchain source and build definition selected for this DLL.
  Proton-FX modifications dated 2026-12-13; see the corresponding 6cd3da9 change.
  Replace the source path placeholder in the Meson definition with the absolute
  path of `recipe/`. Retain the session flag, build with
  `build-win64.txt`, `-Dbuild_unixlib=false`, the pinned Wine 8.16 import
  setup and LLVM-MinGW 20260908 UCRT (see pinned FX build archive).
  The archived relink recipe recompiles the changed translation unit in that
  tree, replaces the original object in the same linker invocation, and
  normalizes bytes 64–95 of the resulting PE. The DXMT license and
  COPYING.LIB are complete. The matching WineMetal files are in Compatible/renderer.
- **Guest WinePulse winepulse.so**, SHA-256 8b3e5335f6d62692ce8e10c6856f475b0aa94cebf2a622fb4076e9287af30bb3.
  Wine's LGPL 2.1-or-later code uses revision d360cd46d58bf6d2601dba414e0f84ad3ec0bd98
  with the Proton-FX capture-progress patch b9fe6e805a18b331ba0c05e555aa2d9ff58c531a.
  `winepulse-corresponding-source.tar.gz` is the original complete patched
  build source containing the pinned SDK build recipe and license. Proton-FX
  modified the capture path on 2026-12-12 (b9fe6e8).
- **FXFG Host libwmtr_host.dylib**, SHA-256 42b64f031258fc8981aea15a78608c1c584c5daa93f54f64a690efb88d5db197.
  Uses BSD-3-Clause WMTR source from FX 62e3371f3ae2aaa0af12dec304e5cc14e105c345
  (provided in the source archive) with the Proton-FX WMTR patch and source
  additions at 127635eec3ec4494da3af9442dc71f20f45cb4ee, built by `scripts/build_fxfg_host.sh --check`.
  The matching FXFGInputs.metallib uses 6feee1f35b7f6264d1d69ad39fcc17ecc6083676 with
  `bash scripts/build_fxfg_inputs.sh "$out" --route-b-library`.
  No FX stock dylib nor Apple framework is shipped in the FXFG payload;
  the host dispatches to the locally installed vendor library when required.
  See the FX upstream NOTICE for other source-component terms rather than
  assuming the repository's overall license applies to each component.
- **FXFG companion and dispatcher**: original Proton-FX source and lock
  records are available in the release's pinned Proton-FX source commit.
  The runtime retains the official fallback and does not redistribute
  SteamOS, the game, or Apple D3DMetal.
- **FG-Metal shader**: the bundled LICENSE and SOURCE files retain upstream
  credits, changes and immutable source information. See `notices/` for
  original applicable notices, including LLVM-MinGW.

FX's original source release and DirectX headers are also available from
https://github.com/fxgl/steamac/releases/tag/v1.10.1.

Guest and upstream build source archive: https://github.com/LSJOP/Proton-FX/archive/c358f4f3b7ac226256607bd49eefa5ca17aee169.tar.gz
