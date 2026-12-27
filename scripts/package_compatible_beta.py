"""Export the already signed Compatible + FXFG archive without recompressing it."""
import argparse
import base64
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import stat
import subprocess
import tempfile
import time
import zipfile

from fxfg_ci_delivery import PUBLIC, compatible_lock, release_lock, require

ROOT = Path(__file__).resolve().parents[1]
REPO = "LSJOP/Proton-FX"
KEY = bytes.fromhex("93914ed18f954ae711882109e34fe1769cbb21d6c39ec2efcae763c9a8fbf176")


def api(path):
    return subprocess.check_output(["gh", "api", "repos/" + REPO + "/actions/" + path])


def download(pin, archive):
    for run, branch, workflow, sha in (
        (pin["approvalRun"], "fxfg-signing", "fxfg-protected-sign", pin["approvalWorkflow"]),
        (pin["run"], "dev/fxfg", "checks", pin["source"]),
    ):
        meta = json.loads(api(f"runs/{run}"))
        require(meta["head_repository"]["full_name"] == REPO and meta["head_sha"] == sha
                and meta["conclusion"] == "success" and meta["head_branch"] == branch
                and meta["path"] == f".github/workflows/{workflow}.yml")
    ref = "artifacts/" + str(pin["artifact"])
    item = json.loads(api(ref))
    require(item["name"] == pin["name"] and not item["expired"]
            and item["workflow_run"]["id"] == pin["run"]
            and item["digest"] == "sha256:" + pin["sha256"]
            and 0 < item["size_in_bytes"] < 512 * 1024 * 1024)
    archive.write_bytes(api(ref + "/zip"))


def verify(pin, archive, tmp):
    require(sha256(KEY).hexdigest() == PUBLIC and sha256(archive.read_bytes()).hexdigest() == pin["sha256"])
    lock = compatible_lock()
    with zipfile.ZipFile(archive) as z:
        require(len(z.namelist()) == len(set(z.namelist())) and
                all(stat.S_IFMT(i.external_attr >> 16) in (0, stat.S_IFREG) for i in z.infolist()))
        receipt = json.loads(z.read("receipt.json"))
        feed = base64.b64decode(receipt["bytes"], validate=True)
        sig = base64.b64decode(receipt["signature"], validate=True)
        (tmp/"public.der").write_bytes(bytes.fromhex("302a300506032b6570032100") + KEY)
        (tmp/"manifest").write_bytes(feed)
        (tmp/"signature").write_bytes(sig)
        subprocess.run(["openssl", "pkeyutl", "-verify", "-pubin", "-rawin", "-keyform", "DER",
                        "-inkey", tmp/"public.der", "-sigfile", tmp/"signature", "-in", tmp/"manifest"], check=True)
        signed = json.loads(feed)
        m = signed["component"]
        require(signed["schema"] == 1 and signed["channel"] == m["channel"] == "beta"
                and signed["expires"] + 978307200 > time.time() and m["version"] not in signed["revoked"]
                and m["sourceCommit"] == pin["source"] and not m.get("payloadBaseURL")
                and m["protonMode"] == "proton-fx-compatible-reclaim" and m["graphicsMode"] == "dx11-dxmt"
                and m["version"] == lock["guest"]["componentVersion"])
        names = {"receipt.json"}
        for entry in m["files"]:
            path = entry["path"]
            require(re.fullmatch(r"[a-zA-Z0-9_.+/-]+", path)
                    and not set(path.split("/")) & {"", ".", ".."} and "payload/" + path not in names)
            name = "payload/" + path
            names.add(name)
            data = z.read(name)
            require(len(data) == entry["bytes"] and sha256(data).hexdigest() == entry["sha256"])
            (tmp/name).parent.mkdir(parents=True, exist_ok=True)
            (tmp/name).write_bytes(data)
        require(set(z.namelist()) == names)
    payload = tmp/"payload"
    release_lock(payload, m, lock)
    release = json.loads((payload/"Compatible/release.json").read_bytes())
    require(str(signed["revision"]) == release["appBuild"]
            and json.loads((payload/"Guest/compatibility.json").read_bytes()) == lock["guest"]
            and re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+-beta\.[0-9]+", lock["version"]))
    return lock["version"], feed, receipt["signature"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("--archive", type=Path, help="Previously downloaded immutable Actions ZIP")
    args = parser.parse_args()
    pin = json.loads((ROOT/"manifests/compatible-beta-delivery.json").read_bytes())
    require(re.fullmatch("[0-9a-f]{40}", pin["source"]))
    subprocess.run(["git", "merge-base", "--is-ancestor", pin["source"], "HEAD"], cwd=ROOT, check=True)
    subprocess.run(["git", "diff", "--exit-code", "--quiet", pin["source"], "HEAD", "--",
                    "fxfg", "patches", "scripts/fxfg_provision.py", "manifests/fxfg-release.json",
                    "manifests/fxfg-compatible-beta1.json"], cwd=ROOT, check=True)
    with tempfile.TemporaryDirectory() as work:
        tmp = Path(work)
        archive = args.archive or tmp/"input.zip"
        if not args.archive:
            download(pin, archive)
        version, feed, sig = verify(pin, archive, tmp)
        out = args.out
        out.mkdir(parents=True, exist_ok=False)
        shutil.copyfile(archive, out/f"proton-fx-compatible-{version}.zip")
        (out/"proton-fx-manifest.json").write_bytes(feed)
        (out/"proton-fx-manifest.json.sig").write_text(sig)
        (out/"SHA256SUMS").write_text("".join(
            f"{sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in sorted(out.iterdir())))
        print("Verified unified Proton-FX Compatible", version, "including all signed Host and Guest files")


if __name__ == "__main__":
    main()
