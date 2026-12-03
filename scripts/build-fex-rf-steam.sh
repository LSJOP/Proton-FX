#!/usr/bin/env bash
# Build a matched RF source-family control and CPU-patched Steam runtime pair.
set -euo pipefail

root=$(cd "$(dirname "$0")/.." && pwd -P)
lab="$root/.local/build/fex-rf-steam"
source_dir="$lab/source"
out="$root/.local/artifacts/fex-rf-steam"
mkdir -p "$source_dir" "$out"
if [[ -e "$source_dir/.git" ]] || [[ -e "$out/control" || -e "$out/candidate" ]]; then
    printf 'Use a fresh FEX Steam pair build directory.\n' >&2
    exit 1
fi

revision=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["fex"]["source_family"])' \
    "$root/manifests/compatible.json")
patches=(
    "$root/patches/fex-syscall-l1.patch"
    "$root/patches/fex-syscall-l1-trap-flag.patch"
    "$root/patches/fex-shufps-single-source.patch"
    "$root/patches/fex-vshufps-identity.patch"
)
git -C "$source_dir" init -q
git -C "$source_dir" fetch --depth 1 https://github.com/StonkGuy/FEX.git "$revision"
git -C "$source_dir" checkout --detach "$revision"
mapfile -t modules < <(git -C "$source_dir" config -f .gitmodules --get-regexp '\.path$' |
    awk '$2 !~ /^External\/fex-/{print $2}')
git -C "$source_dir" submodule update --init --recursive --jobs 4 -- "${modules[@]}"
targets=(FEX FEXServer FEXCompatTool FEXServerManager FEXGetConfig)

cat > "$lab/smoke.S" <<'ASM'
.global _start
.text
_start:
    mov $39, %eax
    syscall
    test %eax, %eax
    setle %dil
    movzbl %dil, %edi
    mov $60, %eax
    syscall
ASM
clang-19 --target=x86_64-linux-gnu -fuse-ld=lld-19 -static -nostdlib "$lab/smoke.S" -o "$lab/smoke"
clang-19 --target=x86_64-linux-gnu -fuse-ld=lld-19 -static -nostdlib \
    "$root/tests/fex_vshufps_identity.S" -o "$lab/vshufps-identity"
state=$(mktemp -d)
trap 'rm -rf "$state"' EXIT

for flavor in control candidate; do
    source_hash="$revision"
    if [[ "$flavor" == candidate ]]; then
        for patch in "${patches[@]}"; do
            git -C "$source_dir" apply --unidiff-zero "$patch"
        done
        # Keep the translator cache identity tied to the actual source tree.
        git -C "$source_dir" add -u
        source_hash=$(git -C "$source_dir" write-tree)
    fi
    dest="$out/$flavor"
    mkdir -p "$dest/usr/bin" "$state/$flavor"
    cmake -S "$source_dir" -B "$lab/build" -G Ninja -DCMAKE_BUILD_TYPE=Release \
        -DCMAKE_C_COMPILER=clang-19 -DCMAKE_CXX_COMPILER=clang++-19 -DUSE_LINKER=lld-19 \
        -DCMAKE_C_COMPILER_LAUNCHER=ccache -DCMAKE_CXX_COMPILER_LAUNCHER=ccache \
        -DCMAKE_CXX_SCAN_FOR_MODULES=OFF -DBUILD_STEAM_SUPPORT=ON \
        -DBUILD_TESTING=OFF -DBUILD_FEX_LINUX_TESTS=OFF -DBUILD_THUNKS=OFF -DBUILD_FEXCONFIG=OFF \
        -DENABLE_LTO=OFF -DENABLE_ASSERTIONS=OFF -DTUNE_ARCH=armv8-a -DTUNE_CPU=none \
        -DOVERRIDE_HASH="$source_hash" -DOVERRIDE_VERSION="Proton-FX-RF-$flavor"
    cmake --build "$lab/build" --target "${targets[@]}" -j"$(nproc)" \
        > "$lab/$flavor-build.log" 2>&1 || { tail -90 "$lab/$flavor-build.log"; exit 1; }
    cp "$lab/build/Bin/"{FEX,FEXServer,FEXServerManager,FEXGetConfig} "$dest/usr/bin/"
    cp "$lab/build/Bin/FEXCompatTool" "$source_dir/LICENSE" "$dest/"
    cp "$source_dir/Source/Steam/"{emulator.json,ConfigTemplate.json} "$dest/"
    cp "$lab/build/Source/Steam/VERSIONS.txt" "$dest/"
    {
        printf 'Base commit %s\nBuilt identity %s\n' "$revision" "$source_hash"
        git -C "$source_dir" submodule status --recursive
        clang-19 --version
        if [[ "$flavor" == candidate ]]; then
            (cd "$root" && sha256sum "${patches[@]#"$root/"}")
        fi
    } > "$dest/source.txt"
    (
        cd "$dest"
        sha256sum LICENSE FEXCompatTool emulator.json ConfigTemplate.json VERSIONS.txt source.txt usr/bin/* > SHA256SUMS
        sha256sum -c SHA256SUMS
    )
    env XDG_RUNTIME_DIR="$state/$flavor" FEX_APP_DATA_LOCATION="$state/$flavor" \
        FEX_DISKCACHE=0 timeout 30 "$dest/usr/bin/FEX" "$lab/smoke"
    env XDG_RUNTIME_DIR="$state/$flavor" FEX_APP_DATA_LOCATION="$state/$flavor" \
        FEX_DISKCACHE=0 timeout 30 "$dest/usr/bin/FEX" "$lab/vshufps-identity"
    printf 'VSHUFPS identity and upper-lane checks passed (%s)\n' "$flavor"
done
! cmp -s "$out/control/usr/bin/FEX" "$out/candidate/usr/bin/FEX"
