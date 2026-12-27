"""Stage public, reviewed FXFG bytes from a separate pinned data checkout."""
import argparse
import base64
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess

PUBLIC = "52513d198add47a845e4a6301085146d6e687a4498671b51a82a563a47bfb7da"


def require(ok):
    if not ok:
        raise ValueError("FXFG public delivery input mismatch")


def compatible_lock():
    return json.loads((Path(__file__).resolve().parents[1] / "manifests/fxfg-compatible-beta1.json").read_bytes())


def release_lock(payload, manifest, lock):
    reviewed = (Path(__file__).resolve().parents[1] / "manifests/fxfg-release.json").read_bytes()
    require((payload / "Compatible/release.json").read_bytes() == reviewed)
    release = json.loads(reviewed)
    require(release["schema"] == 1 and release["compatibleVersion"] == lock["version"]
            and release["inventory"] == lock["installedInventorySHA256"]
            and manifest["releaseIntent"] == release["intent"] and manifest["version"] == release["componentVersion"])
    for key in ("fxVersion", "fxBuild", "fxGitCommit", "officialWMTRSHA256"):
        require(manifest[key] == release[key])
    for name, digest in release["pins"].items():
        require(sha256((payload / name).read_bytes()).hexdigest() == digest)
    for name, pin in lock["layer"].items():
        require(release["pins"]["Compatible/renderer/" + name] == pin["source"])


def stage(root, out, source, approval, verifier, signed):
    require(re.fullmatch("[a-f0-9]{40}", source) and re.fullmatch("[a-f0-9]{64}", approval))
    require(root.resolve() == root and not out.exists())
    payload = root / "payload"
    for path in (root, payload, *root.rglob("*")):
        require(not path.is_symlink() and (path.is_dir() or path.is_file()))
    files = {"feed.json", "approval.json", "evidence.json", "fxfg-public.raw", "owner-receive-public.pem"}
    require(set(p.name for p in root.iterdir()) == files | {"payload"} | ({"manifest.json.sig"} if signed else set()))
    require(sha256((root / "fxfg-public.raw").read_bytes()).hexdigest() == PUBLIC)
    require(sha256((root / "approval.json").read_bytes()).hexdigest() == approval)
    feed = (root / "feed.json").read_bytes()
    lock = compatible_lock()
    manifest = json.loads(feed)["component"]
    require(manifest["sourceCommit"] == source and manifest["version"] == lock["guest"]["componentVersion"]
            and manifest["protonMode"] == "proton-fx-compatible-reclaim"
            and manifest["graphicsMode"] == "dx11-dxmt" and manifest.get("payloadBaseURL") is None
            and (payload / "Guest/dispatch.pyz").is_file())
    guest = json.dumps(lock["guest"], sort_keys=True, separators=(",", ":")).encode() + b"\n"
    receipt = payload / "Guest/compatibility.json"
    require(manifest.get("channel") == "beta" and receipt.is_file() and receipt.read_bytes() == guest)
    if (payload / "Compatible").exists():
        release_lock(payload, manifest, lock)
    else:
        require(manifest.get("fxVersion") == manifest.get("fxBuild") == lock["fxVersion"]
                and manifest.get("fxGitCommit") == lock["fxCommit"][:10]
                and manifest.get("officialWMTRSHA256") == lock["officialWMTRSHA256"])
    subprocess.run([verifier, "preflight", root/"feed.json", payload, root/"approval.json",
                    root/"evidence.json", root/"fxfg-public.raw", approval], check=True)
    if signed:
        subprocess.run([verifier, "verify", root/"feed.json", payload, root/"manifest.json.sig",
                        root/"fxfg-public.raw"], check=True)
    out.mkdir(mode=0o700)
    shutil.copytree(payload, out/"payload")
    if signed:
        receipt = dict(bytes=base64.b64encode(feed).decode(), signature=(root/"manifest.json.sig").read_text())
        (out/"receipt.json").write_text(json.dumps(receipt, separators=(",", ":")))
    else:
        for name in files:
            shutil.copyfile(root/name, out/name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("source")
    parser.add_argument("approval")
    parser.add_argument("verifier", type=Path)
    parser.add_argument("--signed", action="store_true")
    stage(**vars(parser.parse_args()))
