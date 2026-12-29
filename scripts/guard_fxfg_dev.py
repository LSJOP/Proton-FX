"""Run the FXFG bootstrap under the same inherited policy as core DEV."""
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import dev_disk_guard as guard


def main(argv):
    mode, receipt, fx, disk, home, domain, *command = argv
    guard.require(mode in ("--exec", "--preflight"), "explicit mode required")
    preflight = mode == "--preflight"
    receipt, fx, disk, home = map(Path, (receipt, fx, disk, home))
    local = ROOT / ".local"
    guard.require(fx.parent == local / "FX" and home.parent == local / "config"
                  and home.name.startswith("fx-home-"), "foreign FXFG configuration")
    guard.require(receipt.is_relative_to(local / "evidence") and receipt.name == "cow-receipt.json"
                  and guard.fingerprint(receipt)[4] == os.getuid(), "foreign receipt")
    matched = [x for x in json.loads(receipt.read_bytes())["images"] if x["path"] == str(disk)]
    guard.require(len(matched) == 1, "missing or ambiguous image")
    identity = guard.check_disk(ROOT, disk, matched[0])
    guard.require(command and command[0] == str(fx / "Contents/MacOS/steamac-vm")
                  and command.count("--wmtr-lib") == 1 and all(command.count(key) == 1 for key in (
                      "--no-ssh", "--no-share", "--no-share-library", "--no-lan-remote-play")),
                  "missing device or isolation flag")
    guard.require(command.count("--no-net") + command.count("--gvproxy") == 1, "network mode")
    if "--gvproxy" in command:
        guard.require(command[command.index("--gvproxy") + 1] == str(fx / "Contents/Resources/gvproxy"),
                      "unverified proxy")
    host = Path(command[command.index("--wmtr-lib") + 1])
    vendor = fx / "Contents/Frameworks/libwmtr_host.dylib"
    payload = None if host == vendor else host.parent
    subprocess.run(["/usr/bin/codesign", "--verify", "--strict", "-R=anchor apple generic and "
                    'certificate leaf[subject.OU] = "V25VKGTW55" and identifier "es.fxgam.steamac"', fx],
                   check=True, timeout=45)
    state = capture = None
    if payload:
        guard.require(host.is_relative_to(local / "evidence") or host.is_relative_to(local / "artifacts")
                      or host.is_relative_to(local / "build"), "unapproved host location")
        subprocess.run(["/usr/bin/codesign", "--verify", "--strict", host], check=True, timeout=15)
        if not preflight:
            state = Path(os.environ["PROTON_FX_FXFG_CONTROL"])
            guard.require(state.parent == local / "config" and state.name.startswith("fxfg")
                          and os.environ["PROTON_FX_FXFG_VENDOR"] == str(vendor), "invalid control binding")
            library = os.environ.get("PROTON_FX_FXFG_INPUT_LIBRARY")
            guard.require(not library or Path(library) == payload / "FXFGInputs.metallib", "invalid input library")
        for key in ("PROTON_FX_FXFG_TRACE", "WMTR_CALLSTATS_TRIGGER"):
            if key in os.environ:
                path = Path(os.environ[key])
                guard.require(path.parent.parent == receipt.parent and path.parent.name in ("offline", "online")
                              and not path.is_symlink() and (capture is None or capture == path.parent),
                              "invalid observation directory")
                capture = path.parent
    temp = local / "cache/tmp"
    args = guard.sandbox_command(root=ROOT, app=fx, fx=fx, disk=disk,
        layer=fx / "Contents/Resources/steamac-layer.img", home=home, temp=temp,
        logs=local / "logs", identity=identity, command=command, preflight=preflight,
        payload=payload, state=state, capture=capture)
    if not preflight:
        guard.require(domain.startswith("io.github.lsjop.protonfx.") and
                      domain.removeprefix("io.github.lsjop.protonfx.").isalnum(), "invalid domain")
        for name in ("steamac-vm", "gvproxy", "gvproxy-eim"):
            result = subprocess.run(["/usr/bin/pgrep", "-x", name], capture_output=True, timeout=8)
            guard.require(result.returncode == 1 and not result.stdout and not result.stderr,
                          "active or unverified worker")
        held = subprocess.run(["/usr/sbin/lsof", "-nPt", disk], capture_output=True, timeout=15)
        guard.require(held.returncode == 1 and not held.stdout and not held.stderr, "disk not idle")
        (home / "Library/Application Support/Proton-FX").mkdir(mode=0o700, parents=True, exist_ok=True)
        subprocess.run(["/usr/bin/defaults", "write", domain, "shareGameStats", "-bool", "false"],
                       env={"CFFIXED_USER_HOME": str(home), "HOME": str(home)}, check=True, timeout=8)
    guard.execute(args, home, temp, dev_domain=domain)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (guard.Refused, OSError, IndexError, KeyError, ValueError, subprocess.SubprocessError):
        sys.exit("DEV FXFG binding, arguments or isolation not verified")
