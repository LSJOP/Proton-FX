"""Build the launcher input from immutable Compatible bytes and this checkout.

Native app and update signing belong to the launcher. Never execute an input
blob, package a prior receipt, or label a retained binary with a new source.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
LOCK = "Compatible/release.json"
DEPLOY = "Guest/compatibility.json"
DISPATCH = "Guest/dispatch.pyz"
HOST = "libwmtr_host.dylib"
HEX = re.compile(r"[0-9a-f]{64}")
COMMIT = re.compile(r"[0-9a-f]{40}")
GUEST_FILES = {"x86_64-windows/d3d11.dll", "x86_64-unix/winepulse.so",
               "x86_64-windows/fxfg_window_v1.dll", "x86_64-unix/fxfg_window_v1.so"}
RENDERER = {"x86_64-windows/" + name + ".dll" for name in ("d3d10core", "d3d11", "dxgi", "winemetal")}
RENDERER.add("x86_64-unix/winemetal.so")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def git(*arguments):
    return subprocess.check_output(["git", "--no-replace-objects", *arguments], cwd=ROOT)


def canonical(data):
    return (json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n").encode()


def compatible_lock():
    return json.loads((ROOT / "manifests/fxfg-compatible-beta1.json").read_bytes())


def delivery_lock():
    return json.loads((ROOT / "manifests/compatible-beta-delivery.json").read_bytes())


def validate_locks(pin, lock, release_bytes):
    require(set(pin) == {"schema", "dataCommit", "guestSource", "files"} and pin["schema"] == 1
            and COMMIT.fullmatch(pin["dataCommit"]) and COMMIT.fullmatch(pin["guestSource"]),
            "Invalid delivery binding")
    files = pin["files"]
    require(len(files) == 34 and len({s.lower() for s in files}) == len(files)
            and all(HEX.fullmatch(h) for h in files.values()), "Invalid input inventory")
    release = json.loads(release_bytes)
    require(files.get(LOCK) == sha256(release_bytes).hexdigest() and release["schema"] == 1
            and release["profile"] == "tail1121" and release["compatibleVersion"] == lock["version"]
            and release["inventory"] == lock["installedInventorySHA256"] and HEX.fullmatch(release["inventory"])
            and COMMIT.fullmatch(release["coreSource"]) and COMMIT.fullmatch(release["environmentCommit"]),
            "Release lock differs from Compatible source")
    guest = lock["guest"]
    # Beta.16 adds a plain Compatible installation path, with an independent
    # publisher layer. The legacy Host and installed tool stay byte-identical.
    plain = release.get("plainHost")
    require(isinstance(plain, dict) and plain.get("fxVersion") == plain.get("fxBuild") == "1.14.0"
            and plain.get("fxGitCommit") == "ccc8749936"
            and plain.get("officialWMTRSHA256") == "64735b404391bb558d62c54462eedbb772fc625fd0377be700f39d5ab42494c6"
            and plain.get("layerSHA256") == "075cfd4d81108d2e081ecd7981bdd8ebde6240ba4c42b1d164f03511eed8a7fe",
            "Invalid plain Compatible host")
    require((release["componentVersion"], guest["componentVersion"]) == ("0.1.0-beta.5", "0.1.0-beta.2")
            and files.get(DEPLOY) == "38f824aa5da6aa0992ab72e138117db48461ce8ee8038e74696662f27e5760d5"
            and guest["baseTool"] == "proton-fx-compatible-reclaim"
            and guest["schema"] == guest["windowProtocol"] == 1 and guest["wineMetalSlots"] == 147
            and set(guest["files"]) == GUEST_FILES and set(lock["layer"]) == RENDERER,
            "Unexpected Guest runtime or renderer")
    expected = {HOST: files.get(HOST), "FXFGInputs.metallib": files.get("FXFGInputs.metallib"),
                DISPATCH: files.get(DISPATCH), DEPLOY: sha256(canonical(guest)).hexdigest(),
                "Compatible/installer.tar.gz": release["installerSHA256"]}
    expected.update({"Guest/" + name: digest for name, digest in guest["files"].items()})
    expected.update({"Compatible/renderer/" + name: item["source"] for name, item in lock["layer"].items()})
    require(expected == release["pins"] and all(files.get(k) == h and h for k, h in expected.items())
            and guest["wineMetalPESHA256"] == expected["Compatible/renderer/x86_64-windows/winemetal.dll"]
            and guest["wineMetalELFSHA256"] == expected["Compatible/renderer/x86_64-unix/winemetal.so"],
            "Inconsistent release, renderer or Guest hashes")
    notices = set(files) - expected.keys() - {LOCK, "FG-Metal-LICENSE.txt", "FG-Metal-SOURCE.md"}
    require(len(notices) == 17 and "Notices/Corresponding-Source.md" in notices
            and all(re.fullmatch(r"Notices/[A-Za-z0-9_.+-]+\.(txt|md)", s) for s in notices),
            "Unexpected package file or missing notices")
    return release


def verify_sources(pin, release):
    head = git("rev-parse", "HEAD").decode().strip()
    require(COMMIT.fullmatch(head) and head == os.getenv("GITHUB_SHA", head), "Wrong source checkout")
    core, env, guest = release["coreSource"], release["environmentCommit"], pin["guestSource"]
    for a, b in ((core, env), (env, head), (guest, head)):
        git("merge-base", "--is-ancestor", a, b)
    # The Guest entry is independently rebuilt below. Do not silently pair
    # changed compiled code with a retained binary or its source notice.
    git("diff", "--quiet", core, "--", "fxfg", "patches/wmtr-fxfg-host.patch",
        "scripts/build_fxfg_host.sh", "scripts/build_fxfg_inputs.sh", ":(exclude,glob)**/*.md")
    git("diff", "--quiet", guest, "--", "patches", "manifests/fxfg-release.json",
        "manifests/fxfg-compatible-beta1.json", "scripts/assemble_compatible.py")
    return head


def verify_binary(name, data):
    if name == HOST:
        valid = data[:8] == bytes.fromhex("cffaedfe0c000001") and data[12:16] == b"\x06\0\0\0"
    elif name.endswith(".dll"):
        offset = int.from_bytes(data[60:64], "little")
        valid = (data[:2] == b"MZ" and offset >= 64 and data[offset:offset+6] == b"PE\0\0\x64\x86"
                 and data[offset+24:offset+26] == b"\x0b\x02")
    elif name.endswith(".so"):
        valid = data[:7] == b"\x7fELF\x02\x01\x01" and data[16:20] == b"\x03\0\x3e\0"
    elif name.endswith(".metallib"):
        # Check each embedded AIR deployment target against minimumMacOS.
        # A newer local SDK can otherwise raise the floor silently.
        targets = re.findall(rb"air64(?:_v[0-9]+)?-apple-macosx([0-9]+[.][0-9]+(?:[.][0-9]+)?)", data)
        valid = data[:4] == b"MTLB" and targets and all(
            tuple(map(int, target.split(b"."))) <= (26, 0, 0) for target in targets)
    else:
        return
    require(valid, "Invalid architecture or file type: " + name)


def read_payload(pin):
    # Full CI checkout includes the isolated data branch. Read the exact
    # commit's blobs, not a mutable branch, working tree or previous artifact.
    ref = pin["dataCommit"]
    require(git("cat-file", "-t", ref) == b"commit\n", "Missing immutable input commit")
    blobs = {}
    for row in git("ls-tree", "-rzl", ref).split(b"\0")[:-1]:
        header, path = row.decode().split("\t", 1)
        mode, kind, oid, size = header.split()
        name = path.removeprefix("payload/")
        require(path == "payload/" + name and name in pin["files"] and name not in blobs
                and mode == ("100755" if name == HOST else "100644") and kind == "blob"
                and 0 < int(size) <= 16 << 20, "Unexpected data tree entry: " + path)
        data = git("cat-file", "blob", oid)
        require(len(data) == int(size) and sha256(data).hexdigest() == pin["files"][name],
                "Input hash mismatch: " + name)
        verify_binary(name, data)
        blobs[name] = data
    require(blobs.keys() == pin["files"].keys(), "Missing package files")
    return blobs


def manifest(source, release, guest, payload):
    runtime = {k: v for k, v in guest.items() if k != "files"}
    runtime["deploymentManifestSHA256"] = release["pins"][DEPLOY]
    return {
        "schema": 1, "sourceCommit": source, "version": release["componentVersion"], "channel": "beta",
        "architecture": "arm64", "minimumMacOS": "26.0", "controlSchema": 1, "wmtrABI": 1,
        "graphicsMode": "dx11-dxmt", "protonMode": guest["baseTool"], "guestRuntime": runtime,
        "renderExtent": {"width": 1920, "height": 1080},
        **{k: release[k] for k in ("fxVersion", "fxBuild", "fxGitCommit", "officialWMTRSHA256")},
        "files": [dict(path=k, bytes=len(v), sha256=sha256(v).hexdigest()) for k, v in sorted(payload.items())],
    }


def package(out):
    pin, lock = delivery_lock(), compatible_lock()
    raw = (ROOT / "manifests/fxfg-release.json").read_bytes()
    release = validate_locks(pin, lock, raw)
    source = verify_sources(pin, release)
    payload = read_payload(pin)
    require(payload[LOCK] == raw and payload[DEPLOY] == canonical(lock["guest"]), "Lock bytes changed")
    require(not os.path.lexists(out), "Output exists")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        dispatch = Path(temp) / "dispatch.pyz"
        subprocess.run([sys.executable, "-B", ROOT / "scripts/build_fxfg_entry.py", dispatch, "--release"],
                       cwd=ROOT, check=True)
        require(dispatch.read_bytes() == payload[DISPATCH], "Dispatcher differs from checkout")
        stage = Path(temp) / "export"
        for name, content in payload.items():
            path = stage / "payload" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
            if name == HOST:
                path.chmod(0o755)
        (stage / "manifest.json").write_bytes(canonical(manifest(source, release, lock["guest"], payload)))
        stage.rename(out)
    print("Verified Compatible", lock["version"], "with FXFG", release["componentVersion"], "at", source)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    package(parser.parse_args().out)
