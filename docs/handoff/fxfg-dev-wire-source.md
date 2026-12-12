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

### Rebuilt scoped DXMT candidate (static qualification)

`scripts/build_fxfg_dev_dxmt.sh` now runs the bounded fresh staging
recipe for review. It pins FX 1.10.1 commit
`62e3371f3ae2aaa0af12dec304e5cc14e105c345`, verifies the original
DXMT/directx/Wine/LLVM MinGW cache archives against the exact upstream
hashes, reconstructs the official patches on DXMT
`e94c312f5c054263acf261cfa109edf13e757587`, applies the single tracked
DXMT window observer, and adds only target-scoped build flags. It builds
just D3D11 plus its prerequisites, disables the PE timestamp and checks
the expected DEV companion literal. It never edits the cached inputs or
runs a Guest. No input objects from a different source tree are reused.

Compare the complete public export/ordinal surface against official D3D11
and all named WineMetal imports against the version-matched provider.
The reference is taken read-only from the signed FX 1.10.1 EROFS layer
sealed by `CodeResources`, not inferred from the running host version:
layer SHA-256 `9dfacb62667bbd10f357b76a5f56fcd083f40e4bdd85e209b9238df823a6de77`;
x86-64 WineMetal PE `8ee1d518f69cc7430e23d3ff231b43914a50fbc45d1def8eee84b1fea17dad22`;
x86-64 WineMetal ELF `4e89e2573e4dcdf2670019073bd2ada0866dc79e62a70a4383187f0b090f275e`.
The ELF's Unix-call symbol occupies 1,176 bytes (147 x86-64 slots).
ABI compatibility is a static check only. The reference bytes are never
placed in `local-candidate` and should not be redistributed from here.

**Important scope mismatch:** this official reference's D3D11 hash
`a1687994…` is not the Compatible-stock backup `e586f785…` used in the
historic endurance run. No evidence obtained its actual installed WineMetal
pair hashes. Require a new boot-bound check of that active pair and the
expected source/payload identity; do not treat the sealed FX layer as
proof that Compatible installed the same pair. Preserve the historic
`86bf048…` output and raw samples separately. The new candidate must
pass a standalone owned-window fixture and bundled 1080p acceptance, with
a non-DEV lifetime/ownership bridge, before any promotion.

Local build result: `fb0dd5dadb4f061d3a6e39ec703668d2d51d5bfa7d24e4f28d7981e88cc83c6f`; 4 public exports/ordinals exactly match; all 116 named WineMetal imports resolved in the static check. The PE timestamp is zero. No load/run or distributable package was produced.

### Beta.1 Guest companion staging contract (held)

`manifests/fxfg-beta1-guest-candidate.json` is a typed, offline candidate
inventory for the macOS-side integration. It pins an exact four-file
Guest set: rebuilt D3D11, the unchanged endurance WinePulse build from
`b9fe6e8`, and the two deterministic DEV window companion modules. Each
has fixed role, x86-64 binary format, relative staging path, sizes,
hashes and source/build provenance. These are staging identifiers, not
installation paths; in particular the existing DEV companions still
use a private fixture path and cannot be activated by this manifest.

The namespace `wineMetalReference` identifies the exact sealed FX layer
and the reference PE/ELF digests and ABI. Those files are neither
required nor allowed in the Guest candidate tree. For internal reference
review only, the verifier accepts a separate read-only tree to compare
those files. It does not read production profiles or change any
installations. It checks a fixed manifest digest, file headers and
identities, rejects symlinks/hardlinks, extras and altered bytes, and
emits a held result even when all four inputs and both vendor reference
files are valid. The known good app reference is not evidence that
the selected Compatible tool installed those bytes.

The existing App-managed transaction must eventually require a separate
production manifest with exact boot-bound Compatible payload, installed
WineMetal pair, native worker and target identity, and accepted package
and lifecycle evidence. Do not translate an offline result, a
reference-pair match, DEV transport, focus/window name, or manually
switched DLL into permission to install. This manifest cannot be
modified through the verifier or used as a signable feed. No terminal
or manual copying step belongs in the product.

Four actual candidate files passed the offline verifier with the exact
reference pair; the result still reports `mayInstallOrActivate: false`.
Five focused tests cover the held gate, pair-vs-payload separation,
same-size tamper, PE type, symlink/hardlink and manifest tamper.

### Component-owned atomic offline staging

`scripts/stage_fxfg_guest_variant.py` exercises the external payload
validation + copy + commit/restore boundary without ever writing a
Steam tool, prefix, FX app, VM or Guest. It initializes only a new
canonical `fxfg-guest-stage.*` directory, with an owner marker, a
nonblocking lock and state. Stage requires independent exact
four-file input and a separate two-file WineMetal snapshot matching
the pinned static reference. Matching these files verifies only the
on-disk snapshot bytes, not the active Guest tool or process.

The copy uses exclusive no-follow files into a private pending
directory, reverifies the exact staged bytes, then atomically
renames and syncs the tree. One atomic, synced state replacement is
the commit point. Identical input reuses the same tree without
replacing it; rollback selects nothing and retains the verified
tree. Explicit recovery preserves the last valid state and removes
only recognized pending files; tampering, foreign paths/markers,
active lock, mismatched input and unexpected interrupted metadata
are refused. It cannot install, activate or grant production trust.

Six offline transaction tests passed, including interrupted selection
and recovery, active lock, symlink and failed pair. An additional
check used the four exact candidate files and two sealed FX reference
files only as test snapshot; stage, reuse, rollback and recovery all
worked, returning deployment/production attestation false throughout.
The boot-bound live pair, real target binding and App-managed
transaction still require separate verification.
