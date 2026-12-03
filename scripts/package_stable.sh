#!/usr/bin/env bash
set -euo pipefail

tag="${GITHUB_REF_NAME:?}"
[[ "$tag" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]]
test "$tag" = "v$(cat VERSION)"
git merge-base --is-ancestor HEAD origin/main
python3 scripts/check_project.py
python3 -m unittest discover -s tests

work=.local/build/public-release
output=.local/artifacts/public-release
mkdir -p "$work" "$output"
revision=$(jq -er .wine.commit manifests/compatible.json)
mkdir "$work/artifact"
gh release download "$tag" --repo "$GITHUB_REPOSITORY" --pattern stable-wine-build-input.tar.gz --dir "$work"
tar -xzf "$work/stable-wine-build-input.tar.gz" -C "$work/artifact"
(cd "$work/artifact" && sha256sum --strict -c SHA256SUMS)
git init -q "$work/wine"
git -C "$work/wine" fetch --depth=1 https://github.com/jegglest/wine.git "$revision"
test "$(git -C "$work/wine" rev-parse FETCH_HEAD)" = "$revision"
git -C "$work/wine" show FETCH_HEAD:COPYING.LIB > "$work/Wine-COPYING.LIB"
git -C "$work/wine" checkout -q --detach FETCH_HEAD
while IFS= read -r patch; do
  git -C "$work/wine" apply "$PWD/$patch"
done < <(jq -er '.wine.patches[].file' manifests/compatible.json)
cp "$work/artifact/source.txt" "$work/wine/Proton-FX-build-provenance.txt"
cat > "$work/wine/PROTON-FX-BUILD.md" <<'BUILD'
This directory contains the exact Wine revision with the two Compatible
patches applied. Build inside the Steam Runtime 4 SDK OCI image pinned in
Proton-FX-build-provenance.txt. For reproducible debug paths mount the source
at /work/.local/build/compatible-wine/source and use its sibling obj directory.

Run ./autogen.sh in the source tree. From the obj directory run:

    CFLAGS="-O2 -g -fwrapv -fno-strict-aliasing -mcmodel=small -march=nocona -mtune=core-avx2" ../source/configure --enable-win64 --enable-archs=x86_64,i386 --with-mingw=gcc --disable-tests
    make -j"$(nproc)" dlls/ntdll/ntdll.so
    install -s dlls/ntdll/ntdll.so ntdll.so
BUILD
tar -C "$work/wine" --exclude=.git -czf "$output/wine-source-$tag.tar.gz" .
python3 scripts/package_compatible.py --artifact "$work/artifact" --wine-license "$work/Wine-COPYING.LIB" \
  --out "$output" --tag "$tag" --repository "$GITHUB_REPOSITORY"
