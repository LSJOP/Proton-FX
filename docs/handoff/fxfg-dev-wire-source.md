# FXFG DEV 1080p window witness source correspondence

This handoff covers the *isolated DEV* proof used by the first 315-second
HELDIVERS 2 run. It is not release acceptance or a deployable product. Do
not install the archived binaries, use DEV credentials or adapt the serial
runner into a production service. This branch adds no launch hook, runtime
activation, auto-deployment or signing. The inherited datagram DEV path
and its tests remain unchanged.

## Exact historical UnixLib

`FXFGDevWinePairUnixSeqpacket.c` is copied byte-for-byte from the original
run source `dx11-owned-socket.nas6vWl7/FXFGDevWinePairUnix-seqpacket.c`
in the local QA evidence. It keeps the bounded, nonblocking private socket
and source provenance; the hardcoded socket is deliberately DEV-only.

The independently recovered historical command uses the existing Zig
0.13.0 cache, directory and source locations:

```sh
cd "$HOME"
"$ZIG" cc -target x86_64-linux-gnu -O2 -fPIC -shared -fvisibility=hidden \
  -I "$QA/proton-f2bc40c-qa/fxfg" \
  "$QA/dx11-owned-socket.nas6vWl7/FXFGDevWinePairUnix-seqpacket.c" \
  -o "$NEW_PRIVATE_DIR/fxfg_devlayer_v1.so"
```

With those same starting locations, two rebuilds matched exactly,
including original DWARF paths:
`1ffd9fa7cc7c23fc7ff72d7ab2e39707f52c50ebe5b4d4edd6fcb96ae6f21729`,
19,400 bytes. This also matches the independently measured copy in
`fxfg-1080p-pulsecheck.yGNapz7f`. Do not relabel the legacy datagram
companion as the source for this binary. The GNU target has no explicit
glibc suffix in the recovered command.

For local review on the same pinned compilers, use
`scripts/build_fxfg_dev_wire.sh /canonical/parent/new-output`. Supply
absolute `ZIG` and `LLVM_MINGW_BIN` where the pinned existing tools are
installed. It checks x86-64 container types and exports and writes source
correspondence and SHA-256 files. Two builds from the same clean worktree
and toolchain gave equal full artifacts. The UnixLib .text and .rodata
sections also matched the historical UnixLib. The normalized recipe is
**not** itself the endurance package. Its different UnixLib hash reflects
the new invocation/layout, and its deterministic PE hash differs from
the historical PE (which has a nonzero timestamp). No exact PE binary
reproduction is claimed even though the PE source is already tracked and
the build uses the matching compiler revision.

## DXMT binary held for provenance

The exact tested 5,431,296-byte x86-64 D3D11 DLL is
`dx11-native-pe.dbyi8rES/d3d11.dll`, from the original QA proof. SHA-256:
`86bf048bea199c8aa42231bf53f1758613bdb16f7554092de77def2e543a4b74`.
The eight chunks in the endurance directory reconstruct the same bytes.
The proof's separately archived `compatible-overlay/d3d11.dll` is a
*different build* (`d56250ea…`). The earlier local
`dev-dxmt-companion-link/d3d11.dll` is also different (`ebe9a20e…`);
its `stock-link-recipe.txt` cannot prove the original DLL's correspondence.

The bounded source delta is
`patches/fxfg-dev-dxmt-provenance.patch`: capture the same process's
owned HWND immediately before and after WineMetal creates its view/layer,
report a successful exact create and later retirement. A refusal never
gates normal drawing. The source in the earlier local link experiment
matches that bounded delta against the existing patched Compatible
DXMT source. Record the exact upstream archive and official FX patch
stack, the DXMT patch above, compiler/dependency receipts and output
hashes with the new build. FX 1.10.1's build tree pins 3Shain DXMT
`e94c312f5c054263acf261cfa109edf13e757587` plus its patches; the historical
handoff also identifies its patched-source fork commit `17896acc`.
Do not treat the bare archive and the patched fork as interchangeable.

Next proposed build: introduce a separate private DXMT witness variant
of the pinned `scripts/build_compatible_dxmt.py` x86-64 PE path; apply
only that bounded patch to an isolated source copy and enable
`FXFG_DEV_DXMT_PROVENANCE` explicitly for the DXMT target, with source
locked to the selected companion ABI. Keep a stock control with the
macro absent, verify the complete ABI/import contract and include the
source/notice material. The old link recipe may guide a targeted
rebuild, but do not edit its cached source or bless a binary mismatch.
If the new artifact differs, use that exact artifact in the existing
standalone create/release witness, then in the final-package 1080p
acceptance; do not reuse the old 315-second render evidence as proof of
the new Guest runtime's integration.

## Product boundary

The DEV runtime check amounts to an owned Guest launch, same-user
kernel peer credentials plus live process identity, the exact mapped
DXMT backing inode plus approved digest, independent foreground scope,
and a joined native WMTR layer lifecycle. Missing, changed or retired
evidence keeps stock presentation. The DEV QA runner gets Guest
evidence over its isolated serial shell; the app cannot promote that
test mechanism to a trusted installed transport. Reuse the launcher's
boot-bound authenticated Guest transport and immutable compatibility
deployment, but independently prove the live Guest ownership and
one-to-one native layer join for the signed App path. Do not add a
user-required terminal procedure or change the game, EAC, FX vendor
module, prefix or saved settings. No production transport, Guest overlay
deployment, or Beta acceptance is established by this change.
