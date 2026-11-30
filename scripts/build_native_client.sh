#!/usr/bin/env bash
# Run the official Linux ARM64 client target on an ARM64 Docker host.
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $(uname -s) == Linux && $(uname -m) == aarch64 ]]
pin=$(python3 -c 'import json; print(next(x["commit"] for x in json.load(open("manifests/upstreams.json"))["components"] if x["name"] == "FX Steam Launcher"))')
source_dir=".local/build/client-fx-$pin"
artifact=".local/artifacts/native-winemetal-client"
mkdir -p "$source_dir" "$artifact"
git -C "$source_dir" init -q
git -C "$source_dir" fetch --no-tags --depth=1 https://github.com/fxgl/steamac.git "$pin"
git -C "$source_dir" checkout --detach "$pin"
[[ $(git -C "$source_dir" rev-parse HEAD) == "$pin" ]]
JOBS=2 bash "$source_dir/host/dxmt/build.sh" fetch client-arm64 2>&1 | tee "$artifact/build.log"
cp "$source_dir/wmtr/build/aarch64-linux/winemetal.so" "$artifact/"
# Compile FX's upstream x86-64 DX11 device/readback probe on the same ARM64 worker.
client_image=$(sed -n 's/^CLIENT_ARM64_IMAGE=//p' "$source_dir/host/dxmt/build.sh")
docker run --rm --platform linux/arm64 \
    -v "$PWD/$source_dir/wmtr/tests:/source:ro" \
    -v "$PWD/$artifact:/artifact" "$client_image" sh -euc '
        apt-get update -qq
        apt-get install -y -qq --no-install-recommends gcc-mingw-w64-x86-64-posix >/dev/null
        dpkg-query -W gcc-mingw-w64-x86-64-posix > /artifact/probe-toolchain.txt
        x86_64-w64-mingw32-gcc -Wall -Wextra /source/d3d11_device_test.c \
            -ld3d11 -ldxgi -o /artifact/d3d11_device_test.exe
    '

printf '%s\n' "$pin" > "$artifact/fx-commit.txt"
docker version > "$artifact/docker-version.txt"
(
    cd "$artifact"
    readelf -h -d -Ws -V winemetal.so > elf-inspection.txt
    grep -Eq 'Machine:[[:space:]]+AArch64' elf-inspection.txt
    grep -Eq 'Type:[[:space:]]+DYN' elf-inspection.txt
    nm -D --defined-only winemetal.so > exports.txt
    grep -Eq '[[:space:]]__wine_unix_call_funcs$' exports.txt
    grep -Eq '[[:space:]]wmtr_debug_ping$' exports.txt
    if grep -Eo 'GLIBC_(ABI_[A-Z0-9_]+|[0-9]+(\.[0-9]+)+)' elf-inspection.txt |
        grep -Ev '^GLIBC_2\.([0-9]|[12][0-9]|3[01])(\.[0-9]+)?$'; then
        echo "GLIBC dependency exceeds compatibility ceiling" >&2
        exit 1
    fi
    sha256sum winemetal.so d3d11_device_test.exe > SHA256SUMS
    cat SHA256SUMS
)
