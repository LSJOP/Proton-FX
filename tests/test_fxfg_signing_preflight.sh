#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd -P)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
cd "$work"
xcrun swiftc -warnings-as-errors "$root/scripts/fxfg_delivery.swift" -o delivery
mkdir payload
for name in libwmtr_host.dylib FXFGInputs.metallib FG-Metal-LICENSE.txt FG-Metal-SOURCE.md; do
    printf 'synthetic bytes only: %s\n' "$name" > "payload/$name"
done
mkdir -p payload/Guest/{x86_64-windows,x86_64-unix}
for name in x86_64-windows/{d3d11,fxfg_window_v1}.dll x86_64-unix/{winepulse,fxfg_window_v1}.so; do
    printf 'synthetic Guest bytes only: %s\n' "$name" > "payload/Guest/$name"
done
python3 - <<'PY'
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import subprocess
from pathlib import Path

def write(path, data):
    Path(path).write_text(json.dumps(data), encoding="utf-8")

def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()

# RFC 8032 public test vector only. There is no private key in this test.
Path("public").write_bytes(bytes.fromhex("d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"))
Path("other-public").write_bytes(bytes.fromhex("3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c"))
Path("evidence").write_text("SYNTHETIC; not game acceptance", encoding="utf-8")
flags = ("realGame p0Fixed fiveMinutes targetWindow basicQuality dynamicControl "
         "safeFallback officialRestore launcherIndependent").split()
manifest = dict(schema=1, version="0.1.0-preflight.fixture", channel="beta", sourceCommit="a"*40,
                fxVersion="1.10.1", fxBuild="1.10.1", fxGitCommit="62e3371f3a", officialWMTRSHA256="b"*64,
                wmtrABI=1, controlSchema=1, minimumMacOS="26.0", architecture="arm64",
                protonMode="fixture", graphicsMode="dx11-dxmt", renderExtent=dict(width=1920,height=1080),
                acceptance=dict.fromkeys(flags, True))
guest_pair = dict(schema=1, windowProtocol=1, wineMetalSlots=147, componentVersion=manifest["version"],
                  baseTool=manifest["protonMode"], wineMetalPESHA256="c"*64, wineMetalELFSHA256="d"*64)
guest = Path("payload/Guest")
roles = {path.relative_to(guest).as_posix(): digest(path) for path in guest.glob("*/*")}
write(guest / "compatibility.json", dict(guest_pair, files=roles))
guest_pair.update(deploymentManifestSHA256=digest(guest / "compatibility.json"),
                  productionWindowEvidenceSHA256=digest("evidence"))
manifest["files"] = json.loads(subprocess.check_output(["./delivery", "inventory", "payload"]))
manifest["guestRuntime"] = guest_pair
expires = datetime.now(timezone.utc) + timedelta(hours=1)
feed = dict(schema=1, channel="beta", revision=2, revoked=[],
            expires=(expires-datetime(2001, 1, 1, tzinfo=timezone.utc)).total_seconds(), component=manifest)
write("feed", feed)
approval = dict(feedSHA256=digest("feed"), evidenceSHA256=digest("evidence"),
                sourceCommit=manifest["sourceCommit"], componentVersion=manifest["version"],
                signingKeySHA256=digest("public"))
write("approval", approval)
Path("approved-digest").write_text(digest("approval"), encoding="utf-8")
# New duration admission and legacy compatibility use the same protected preflight.
legacy = manifest["acceptance"].copy()
for name, claim in (
    ("two-minutes", {**legacy, "stabilitySeconds": 120}),
    ("short-duration", {**legacy, "stabilitySeconds": 119}),
    ("missing-duration", legacy),
    ("contradictory-duration", {**legacy, "stabilitySeconds": 0}),
    ("fractional-duration", {**legacy, "stabilitySeconds": 119.99}),
):
    claim = claim.copy()
    if name not in {"short-duration", "contradictory-duration", "fractional-duration"}:
        del claim["fiveMinutes"]
    manifest["acceptance"] = claim
    write(name + "-feed", feed)
    approval["feedSHA256"] = digest(name + "-feed")
    write(name + "-approval", approval)
manifest["acceptance"] = legacy
del manifest["renderExtent"]
write("missing-extent-feed", feed)
approval["feedSHA256"] = digest("missing-extent-feed")
write("missing-extent-approval", approval)
manifest["renderExtent"] = dict(width=2560, height=1440)
write("bad-extent-feed", feed)
approval["feedSHA256"] = digest("bad-extent-feed")
write("bad-extent-approval", approval)
manifest["renderExtent"] = dict(width=1920,height=1080)
del manifest["guestRuntime"]
write("missing-guest-feed", feed)
approval["feedSHA256"] = digest("missing-guest-feed")
write("missing-guest-approval", approval)
manifest["guestRuntime"] = {**guest_pair, "productionWindowEvidenceSHA256": "e"*64}
write("bad-guest-evidence-feed", feed)
approval["feedSHA256"] = digest("bad-guest-evidence-feed")
write("bad-guest-evidence-approval", approval)
manifest["guestRuntime"] = guest_pair
manifest["acceptance"]["launcherIndependent"] = False
write("incomplete-feed", feed)
approval["feedSHA256"] = digest("incomplete-feed")
write("incomplete-approval", approval)
PY
approved="$(cat approved-digest)"
preflight() { ./delivery preflight "${1:-feed}" payload "${2:-approval}" "${3:-evidence}" "${4:-public}" "${5:-$approved}"; }
denied() {
    local expected="$1"; shift
    if "$@" >denial.log 2>&1; then echo "unexpected success: $*" >&2; exit 1; fi
    grep -Fq "$expected" denial.log
}
preflight
digest_for() { shasum -a 256 "$1-approval" | awk '{print $1}'; }
preflight two-minutes-feed two-minutes-approval evidence public "$(digest_for two-minutes)"
for name in short-duration missing-duration contradictory-duration; do
    denied 'incompatible, revoked or not accepted' preflight "$name-feed" "$name-approval" evidence public "$(digest_for "$name")"
done
if preflight fractional-duration-feed fractional-duration-approval evidence public "$(digest_for fractional-duration)" >denial.log 2>&1; then
    echo "unexpected success for non-integral duration" >&2
    exit 1
fi
denied 'independently authorized SHA-256' preflight feed approval evidence public bad
cp approval substituted-approval; printf ' ' >> substituted-approval
denied 'independently authorized SHA-256' preflight feed substituted-approval
denied 'does not match feed, evidence or trusted key' preflight feed approval evidence other-public
cp feed substituted-feed; printf ' ' >> substituted-feed
denied 'does not match feed, evidence or trusted key' preflight substituted-feed
cp evidence tampered-evidence; printf 'x' >> tampered-evidence
denied 'does not match feed, evidence or trusted key' preflight feed approval tampered-evidence
incomplete_digest="$(shasum -a 256 incomplete-approval | awk '{print $1}')"
denied 'incompatible, revoked or not accepted' preflight incomplete-feed incomplete-approval evidence public "$incomplete_digest"
for name in missing-extent bad-extent; do
    extent_digest="$(shasum -a 256 "$name-approval" | awk '{print $1}')"
    denied 'renderExtent must be exactly 1920x1080' preflight "$name-feed" "$name-approval" evidence public "$extent_digest"
done
guest_missing_digest="$(shasum -a 256 missing-guest-approval | awk '{print $1}')"
denied 'missing signed production Guest pair' preflight missing-guest-feed missing-guest-approval evidence public "$guest_missing_digest"
guest_bad_digest="$(shasum -a 256 bad-guest-evidence-approval | awk '{print $1}')"
denied 'production Guest window evidence differs' preflight bad-guest-evidence-feed bad-guest-evidence-approval evidence public "$guest_bad_digest"
denied 'independently authorized SHA-256' ./delivery sign-approved feed payload substituted-approval evidence public "$approved" absent-private signature
[[ ! -e signature ]]
printf 'unexpected' > payload/extra
denied 'payload differs from exact signed inventory' preflight
rm payload/extra
mv payload/libwmtr_host.dylib dumped
ln -s "$work/dumped" payload/libwmtr_host.dylib
denied 'links and special files not allowed' preflight
[[ ! -e signature ]]
echo 'FXFG signing preflight fixtures passed (public inputs only; no private key used)'
