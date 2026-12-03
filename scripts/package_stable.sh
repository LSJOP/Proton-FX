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
run=$(jq -er .wine.build_run manifests/compatible.json)
revision=$(jq -er .wine.commit manifests/compatible.json)
artifact=$(gh api "repos/$GITHUB_REPOSITORY/actions/runs/$run/artifacts" \
  --jq '.artifacts[] | select(.expired == false and (.name | test("^proton-fx-.*-compatible-wine$"))) | .name')
[[ -n "$artifact" && "$artifact" != *$'\n'* ]]
gh run download "$run" --repo "$GITHUB_REPOSITORY" --name "$artifact" --dir "$work/artifact"
(cd "$work/artifact" && sha256sum --strict -c SHA256SUMS)
git init -q "$work/wine"
git -C "$work/wine" fetch --depth=1 https://github.com/jegglest/wine.git "$revision"
test "$(git -C "$work/wine" rev-parse FETCH_HEAD)" = "$revision"
git -C "$work/wine" show FETCH_HEAD:COPYING.LIB > "$work/Wine-COPYING.LIB"
git -C "$work/wine" checkout -q --detach FETCH_HEAD
while IFS= read -r patch; do
  git -C "$work/wine" apply "$PWD/$patch"
done < <(jq -er '.wine.patches[].file' manifests/compatible.json)
mkdir -p "$work/wine/patches"
while IFS= read -r patch; do
  cp "$patch" "$work/wine/$patch"
done < <(jq -er '.wine.patches[].file' manifests/compatible.json)
cp .github/workflows/compatible-wine-module.yml "$work/wine/Proton-FX-build-workflow.yml"
tar -C "$work/wine" --exclude=.git -czf "$output/wine-source-$tag.tar.gz" .
python3 scripts/package_compatible.py --artifact "$work/artifact" --wine-license "$work/Wine-COPYING.LIB" \
  --out "$output" --tag "$tag" --repository "$GITHUB_REPOSITORY"
