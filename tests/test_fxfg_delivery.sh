#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd -P)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
cd "$work"
xcrun swiftc -warnings-as-errors "$root/scripts/fxfg_delivery.swift" -o delivery
mkdir payload
for name in libwmtr_host.dylib FXFGInputs.metallib FG-Metal-LICENSE.txt FG-Metal-SOURCE.md; do
    printf 'NOT A SHIPPING COMPONENT: %s\n' "$name" > "payload/$name"
done
./delivery inventory payload > inventory.json
cat > fixture-key.swift <<'SWIFT'
import Foundation
import CryptoKit
let key = Curve25519.Signing.PrivateKey()
try key.rawRepresentation.write(to: URL(fileURLWithPath: "fixture.private"))
try key.publicKey.rawRepresentation.write(to: URL(fileURLWithPath: "fixture.public"))
SWIFT
(umask 077; xcrun swift fixture-key.swift)
python3 - <<'PY'
import datetime as dt, hashlib, json
from pathlib import Path

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

flags = ("realGame p0Fixed targetWindow basicQuality dynamicControl "
         "safeFallback officialRestore launcherIndependent").split()
manifest = dict(schema=1, version="0.1.0-fixture.1", channel="beta", sourceCommit="a"*40,
                fxVersion="1.10.1", fxBuild="1.10.1", fxGitCommit="62e3371f3a", officialWMTRSHA256="b"*64,
                wmtrABI=1, controlSchema=1, minimumMacOS="26.0", architecture="arm64",
                protonMode="fixture", graphicsMode="dx11-dxmt", acceptance=dict.fromkeys(flags, True),
                files=json.loads(Path("inventory.json").read_bytes()))
manifest["acceptance"]["stabilitySeconds"] = 120
feed = dict(schema=1, revision=1, channel="beta", component=manifest, revoked=[],
            expires=(dt.datetime.now(dt.timezone.utc) - dt.datetime(2001, 1, 1, tzinfo=dt.timezone.utc)).total_seconds()+3600)
Path("feed.json").write_text(json.dumps(feed))
Path("evidence.txt").write_text("SYNTHETIC wire fixture; not an actual acceptance record\n")
approval = dict(feedSHA256=digest("feed.json"), evidenceSHA256=digest("evidence.txt"),
                sourceCommit=manifest["sourceCommit"], componentVersion=manifest["version"],
                signingKeySHA256=digest("fixture.public"))
Path("approval.json").write_text(json.dumps(approval))
PY
sign() { ./delivery sign feed.json payload approval.json evidence.txt fixture.public fixture.private "${1:-feed.json.sig}"; }
verify() { ./delivery verify "${1:-feed.json}" payload feed.json.sig fixture.public; }
must_fail() { if "$@" >/dev/null 2>&1; then printf 'unexpected success: %s\n' "$1" >&2; exit 1; fi; }
sign
verify
if [[ -n ${FXFG_LAUNCHER_COMPONENT_SOURCE:-} ]]; then
    mkdir launcher-check
    cat > launcher-check/main.swift <<'SWIFT'
import Foundation
func read(_ path: String) throws -> Data { try Data(contentsOf: URL(fileURLWithPath: path)) }
let signature = try Data(base64Encoded: read("feed.json.sig"))!
let feed = try FXFGComponent.verifiedFeed(read("feed.json"), signature: signature, publicKey: read("fixture.public"),
                                          channel: "beta", minimumRevision: 1)
guard let component = feed.component, component.version == "0.1.0-fixture.1", component.acceptance.passed,
      component.acceptance.stabilitySeconds == 120, component.acceptance.fiveMinutes == nil else { fatalError("wrong fixture") }
try FXFGComponent.verifyTree(URL(fileURLWithPath: "payload"), manifest: component)
print("Launcher parser independently verified the exact fixture bytes")
SWIFT
    xcrun swiftc -warnings-as-errors "$FXFG_LAUNCHER_COMPONENT_SOURCE" launcher-check/main.swift -o launcher-verify
    ./launcher-verify
fi
must_fail sign
cp feed.json tampered.json
printf ' ' >> tampered.json
must_fail verify tampered.json
mv payload/libwmtr_host.dylib lib.saved
ln -s "$work/lib.saved" payload/libwmtr_host.dylib
must_fail verify
rm payload/libwmtr_host.dylib
mv lib.saved payload/libwmtr_host.dylib
printf 'modified' >> payload/libwmtr_host.dylib
must_fail verify
sed -i '' 's/modified//' payload/libwmtr_host.dylib
cp feed.json original-feed.json
cp approval.json original-approval.json
mutate_locator() {
    python3 - "$1" <<'WIRE'
import hashlib, json, sys
from pathlib import Path
p = Path("feed.json")
f = json.loads(Path("original-feed.json").read_bytes())
f["component"]["payloadBaseURL"] = sys.argv[1]
p.write_text(json.dumps(f))
a = json.loads(Path("original-approval.json").read_bytes())
a["feedSHA256"] = hashlib.sha256(p.read_bytes()).hexdigest()
Path("approval.json").write_text(json.dumps(a))
WIRE
}
commit="$(printf '%040d' 0)"
mutate_locator "https://raw.githubusercontent.com/LSJOP/Proton-FX/$commit/fxfg/0.1.0-fixture.1/"
sign pinned.sig
mutate_locator "https://raw.githubusercontent.com:8443/LSJOP/Proton-FX/$commit/fxfg/"
must_fail sign out-port.sig
mutate_locator "https://raw.githubusercontent.com/LSJOP/Proton-FX/$commit/%2E%2E/fxfg/"
must_fail sign out-escape.sig
mutate_locator "https://raw.githubusercontent.com/LSJOP/Proton-FX/$commit/../fxfg/"
must_fail sign out-dotdot.sig
mv original-feed.json feed.json
mv original-approval.json approval.json
printf 'replaced proof\n' >> evidence.txt
must_fail sign rejected.sig
[[ ! -e rejected.sig ]]
echo 'FXFG delivery CLI fixture passed (no production identity or runtime acceptance)'

# Refresh the synthetic outer inventory and approval after each mutation.
# A valid outer digest must not make an inconsistent Guest receipt acceptable.
fixture_guest() {
    python3 - "$1" <<'WIRE'
import hashlib, json, subprocess, sys
from pathlib import Path
p = Path("payload") / "Guest"
roles = ("x86_64-windows/d3d11.dll", "x86_64-unix/winepulse.so",
         "x86_64-windows/fxfg_window_v1.dll", "x86_64-unix/fxfg_window_v1.so")
def digest(b):
    return hashlib.sha256(b).hexdigest()
for role in roles:
    target = p / role
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("Synthetic byte fixture: " + role)
feed = json.loads(Path("feed.json").read_bytes())
m = feed["component"]
m["version"] = "0.1.0-beta.1"
m["renderExtent"] = dict(width=1920, height=1080)
pair = dict(schema=1, windowProtocol=1, wineMetalSlots=147, componentVersion=m["version"],
            baseTool=m["protonMode"], wineMetalPESHA256="a"*64, wineMetalELFSHA256="b"*64)
receipt = dict(pair, files={role: digest((p / role).read_bytes()) for role in roles})
if sys.argv[1] == "wrong-base":
    receipt["baseTool"] = "other"
if sys.argv[1] == "extra-role":
    receipt["files"]["../foreign"] = "c"*64
path = p / "compatibility.json"
path.write_text(json.dumps(receipt))
m["guestRuntime"] = dict(pair, deploymentManifestSHA256=digest(path.read_bytes()),
                        productionWindowEvidenceSHA256=digest(Path("evidence.txt").read_bytes()))
m["files"] = json.loads(subprocess.check_output(["./delivery", "inventory", "payload"]))
Path("paired-feed.json").write_text(json.dumps(feed))
approval = json.loads(Path("approval.json").read_bytes())
approval.update(componentVersion=m["version"], feedSHA256=digest(Path("paired-feed.json").read_bytes()),
                evidenceSHA256=digest(Path("evidence.txt").read_bytes()))
Path("paired-approval.json").write_text(json.dumps(approval))
WIRE
}
paired_preflight() {
    local digest
    digest="$(shasum -a 256 paired-approval.json | cut -d ' ' -f 1)"
    ./delivery preflight paired-feed.json payload paired-approval.json evidence.txt fixture.public "$digest"
}
fixture_guest exact
paired_preflight
fixture_guest wrong-base
must_fail paired_preflight
fixture_guest extra-role
must_fail paired_preflight
echo 'Matching Guest handoff accepted; contradictory or extra roles rejected before signing'
