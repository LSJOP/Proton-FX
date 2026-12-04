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
mkdir "$work/artifact"
gh release download "$tag" --repo "$GITHUB_REPOSITORY" --pattern stable-wine-build-input.tar.gz --dir "$work"
tar -xzf "$work/stable-wine-build-input.tar.gz" -C "$work/artifact"
(cd "$work/artifact" && sha256sum --strict -c SHA256SUMS)
source="$work/artifact/wine-source.tar.gz"
source_hash=$(jq -er .wine.build_source_sha256 manifests/compatible.json)
printf '%s  %s\n' "$source_hash" "$source" | sha256sum --strict -c -
tar -xOzf "$source" ./COPYING.LIB > "$work/Wine-COPYING.LIB"
tar -xOzf "$source" ./Proton-FX-source.txt | cmp - "$work/artifact/source.txt"
cp "$source" "$output/wine-source-$tag.tar.gz"
python3 scripts/package_compatible.py --artifact "$work/artifact" --wine-license "$work/Wine-COPYING.LIB" \
  --out "$output" --tag "$tag" --repository "$GITHUB_REPOSITORY"
