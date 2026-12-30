"""Start the approved DEV client in an inherited macOS file policy, or refuse.

This guard never discovers or opens a production image. The trusted parent
supplies a private workspace, a previously recorded CoW identity, and a
verified app. Only the explicit DEV disk and the signed read-only layer can
be opened as images. A launcher must spawn FX itself, never via Launch Services.
"""
import json
import os
from pathlib import Path
import stat
import subprocess
import sys


class Refused(RuntimeError):
    pass


def require(test, reason):
    if not test:
        raise Refused(reason)


def canonical(path):
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path and
            not any(c in str(path) for c in "\n\r:"), "noncanonical DEV path")
    return path


def private_directory(path):
    s = canonical(path).lstat()
    require(stat.S_ISDIR(s.st_mode) and s.st_uid == os.getuid()
            and not s.st_mode & 0o022, "untrusted DEV directory")
    return s


def fingerprint(path):
    s = canonical(path).lstat()
    require(stat.S_ISREG(s.st_mode) and s.st_nlink == 1, "not a single regular file")
    return [s.st_dev, s.st_ino, s.st_size, s.st_birthtime, s.st_uid]


def check_disk(root, disk, receipt):
    local = canonical(root / ".local")
    device = private_directory(local).st_dev
    require(disk.is_relative_to(local) and disk.name == "steamos.img",
            "image outside the private workspace")
    require(receipt.get("path") == str(disk), "DEV path is not bound")
    require(private_directory(disk.parent).st_dev == device, "foreign disk directory")
    ident = fingerprint(disk)
    expected = [receipt.get(k) for k in ("device", "inode", "size")]
    require(all(type(x) is int for x in expected) and ident[:3] == expected and
            ident[0] == device and ident[4] == os.getuid() and ident[2] >= 4 * 1024**3,
            "wrong DEV volume, file, size or owner")
    require(disk.lstat().st_mode & 0o777 == 0o600, "non-private or read-only image")
    return ident


def check_arguments(argv, disk, layer):
    require(all(isinstance(a, str) and "\0" not in a and not a.startswith("--disk=")
                and a != "--" for a in argv), "ambiguous arguments")
    positions = [i for i, value in enumerate(argv) if value == "--disk"]
    require(len(positions) == 2 and positions[-1] + 1 < len(argv)
            and [argv[i + 1] for i in positions] == [str(disk), str(layer) + ":ro"],
            "missing, conflicting or unbound image arguments")


# Restrict the whole external volume space, not just the current production
# pathname. Keep system frameworks, drivers and normal per-user OS caches.
# Only Apple's immutable ps can query process identity outside this extra
# profile. The launcher, FX, VM worker and disk helpers all inherit it.
VOLUMES = Path("/Volumes")
# Keep the same mount and staging pattern for both writers. The profile's
# regex dialect needs six explicit character classes for the random suffix.
REPLACEMENT = rf"^{VOLUMES}/[^/]+/\.TemporaryItems/folders\.[0-9]+/TemporaryItems/NSIRD_"
SUFFIX = "[a-zA-Z0-9]" * 6
POLICY = rf"""
(version 1)
(allow default)
(deny process-exec (literal "/usr/bin/open"))
(allow process-exec (with no-sandbox) (literal "/bin/ps"))
(deny mach-lookup (global-name "com.apple.cfprefsd.agent") (global-name "com.apple.cfprefsd.daemon"))
(deny file-read-data file-write*
  (require-all
    (require-any (subpath "{VOLUMES}") (subpath (param "DATA_VOLUMES")))
    (require-not (require-any (subpath (param "APP")) (subpath (param "FX"))
      (subpath (param "HOME")) (subpath (param "LOG")) (subpath (param "TMP"))
      (subpath (param "PAYLOAD")) (subpath (param "CONTROL"))
      (subpath (param "CAPTURE")) (literal (param "DISK"))
      (require-all
        (subpath (param "ATOMIC_ROOT"))
        (regex #"{REPLACEMENT}FX Steam Launcher_{SUFFIX}(/status\.json)?$"))
      (require-all
        (subpath (param "BETA_ATOMIC_ROOT"))
        (regex #"{REPLACEMENT}FX Steam Launcher_{SUFFIX}/game-stats\.json$"))
      (require-all
        (subpath (param "BETA_ATOMIC_ROOT"))
        (regex #"{REPLACEMENT}(HELLDIVERS 2 FX Launcher Beta|绝地潜兵2 FX启动器 Beta|絕地潛兵 2 FX 啟動器 Beta)_{SUFFIX}(/(enabled|quality))?$"))))))
(deny file-read* file-write*
  (require-all
    (regex #"\.[iI][mM][gG]$")
    (require-not (literal (param "DISK"))) (require-not (literal (param "LAYER"))))
  (regex #"^/dev/r?disk[0-9]")
  (subpath (param "PREF")) (subpath (param "FXDATA"))
  (subpath (param "NATIVE")) (subpath (param "BETA"))
  (subpath (param "STABLE_ID")) (subpath (param "BETA_ID")))
(deny file-write* (literal (param "LAYER")) (subpath (param "APP"))
  (subpath (param "FX")) (subpath (param "PAYLOAD")) (subpath "/Applications"))
(deny file-write-unlink file-write-mode (literal (param "DISK")))
"""


# Run again *inside* the policy before exec. Failure, a missing policy, a
# changed path, dangling target or a readable negative control stops here.
# This process never relies on argv filtering by open, a shell, or a daemon.
ENTER = r'''
import errno, json, os, stat, sys
spec = json.loads(sys.argv[1])
def reject(reason):
    sys.exit("DEV launch refused: " + reason)
for mode in (os.O_RDONLY, os.O_WRONLY):
    try:
        fd = os.open(spec["control"], mode | os.O_NOFOLLOW)
    except OSError as e:
        if e.errno != errno.EPERM:
            reject("unverified file boundary")
    else:
        os.close(fd)
        reject("file boundary missing")
for path, expected in spec["files"].items():
    info = os.lstat(path)
    if (os.path.realpath(path) != path or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
            or [info.st_dev, info.st_ino, info.st_size, info.st_birthtime, info.st_uid] != expected):
        reject("file identity changed")
if spec["preflight"]:
    print("DEV filesystem policy and bound identities verified")
    sys.exit(0)
cmd = spec["command"]
if not cmd or cmd[0] not in spec["files"]:
    reject("missing executable")
os.execve(cmd[0], cmd, dict(os.environ))
'''


def sandbox_command(*, root, app, fx, disk, layer, home, logs, temp, command,
                    identity, preflight=False, payload=None, state=None, capture=None):
    """Build the enforced exec. Called only after component and receipt checks."""
    require(sys.platform == "darwin" and root.is_relative_to(VOLUMES) and
            len(root.parts) >= 4 and canonical(root) == root, "external macOS DEV root required")
    local = root / ".local"
    # Direct FXFG clients can supply a separately verified, read-only host
    # payload and isolated control / measurement directories. The launcher
    # always uses its own sealed payload and private home.
    if any(x is not None for x in (payload, state, capture)):
        require(app == fx, "external payload not allowed for launcher")
    for d in filter(None, (home, logs, temp, payload, state, capture)):
        require(d.is_relative_to(local) and d != local and
                private_directory(d).st_dev == identity[0], "invalid private directory")
    require(disk.is_relative_to(local) and fingerprint(disk) == identity, "stale DEV binding")
    require(app.suffix == fx.suffix == ".app" and layer == fx / "Contents/Resources/steamac-layer.img",
            "invalid bundle or layer")
    executable = Path(command[0])
    require(executable.parent == app / "Contents/MacOS" and canonical(executable) == executable
            and os.access(executable, os.X_OK), "unverified launch path")
    vendor = fx / "Contents/MacOS/steamac-vm"
    files = {str(p): fingerprint(p) for p in (disk, layer, executable, vendor)}
    require(files[str(disk)] == identity and files[str(layer)][:2] != identity[:2], "image alias")
    if app == fx:
        require(executable == vendor, "not the bound FX executable")
        check_arguments(command, disk, layer)
        if payload is not None:
            host = payload / "libwmtr_host.dylib"
            require(command.count("--wmtr-lib") == 1 and
                    command[command.index("--wmtr-lib")+1:][:1] == [str(host)], "unbound WMTR host")
            files[str(host)] = fingerprint(host)
            inputs = payload / "FXFGInputs.metallib"
            if inputs.exists() or inputs.is_symlink():
                files[str(inputs)] = fingerprint(inputs)
    else:
        require(app.is_relative_to(local) and disk == home / "Library/Application Support/es.fxgam.steamac/steamos.img"
                and command.count("-NativeDefaultFXPath") == 1 and
                command[command.index("-NativeDefaultFXPath") + 1:][:1] == [str(fx)],
                "unbound launcher")
    control = canonical(root / "scripts/dev_disk_guard.py")
    require(os.access(control, os.R_OK | os.W_OK), "unavailable negative control")
    # Use the login directory from the account database, never a substituted HOME.
    import pwd
    library = Path(pwd.getpwuid(os.getuid()).pw_dir) / "Library"
    support = library / "Application Support"
    # NSDataWritingAtomic stages the heartbeat, launcher-bound game ledger and switches on the destination
    # volume. Scope these Foundation replacements to this uid.
    atomic_root = (Path(*root.parts[:3]) / ".TemporaryItems" /
                   f"folders.{os.getuid()}" / "TemporaryItems")
    if app != fx or payload is not None:
        info = private_directory(atomic_root)
        require(info.st_dev == identity[0] and not info.st_mode & 0o077, "untrusted replacement directory")
    else:
        # A stock DEV boot needs no external Foundation exception.
        atomic_root = home
    params = dict(ATOMIC_ROOT=atomic_root, BETA_ATOMIC_ROOT=atomic_root if app != fx else home,
                  DATA_VOLUMES=Path("/System") / "Volumes" / "Data" / "Volumes",
                  APP=canonical(app), FX=canonical(fx), DISK=disk, LAYER=layer, HOME=home, LOG=logs, TMP=temp,
                  PAYLOAD=payload or fx, CONTROL=state or home, CAPTURE=capture or logs,
                  PREF=library / "Preferences", FXDATA=support / "es.fxgam.steamac",
                  STABLE_ID=support / "com.lsjop.helldivers2fx.native.phase1",
                  BETA_ID=support / "com.lsjop.helldivers2fx.native.phase1.beta",
                  NATIVE=support / "Helldivers2FXLauncher", BETA=support / "Helldivers2FXLauncherBeta")
    spec = dict(control=str(control), files=files, command=command, preflight=preflight)
    args = ["/usr/bin/sandbox-exec"]
    for key, value in params.items():
        args += ["-D", f"{key}={value}"]
    return args + ["-p", POLICY, "/usr/bin/python3", "-IBS", "-c", ENTER, json.dumps(spec)]


def execute(argv, home, temp, launcher=False, disk_id=None, dev_domain=None):
    env = {k: os.environ[k] for k in ("USER", "LOGNAME", "LANG", "SHELL", "__CF_USER_TEXT_ENCODING") if k in os.environ}
    env.update(PATH="/usr/bin:/bin:/usr/sbin:/sbin", HOME=str(home), CFFIXED_USER_HOME=str(home),
               TMPDIR=str(temp) + "/")
    if launcher:
        require(disk_id is not None, "missing launcher binding")
        env.update(HD2FX_NATIVE_TEST_ROOT=str(home / "data"),
                   HD2FX_NATIVE_TEST_REQUIRED_DISK=f"{disk_id[0]}:{disk_id[1]}")
    else:
        if dev_domain is not None:
            require(dev_domain.startswith("io.github.lsjop.protonfx.") and
                    dev_domain.removeprefix("io.github.lsjop.protonfx.").isalnum(), "invalid DEV domain")
            keys = {"WMTR_DRAWABLES", "WMTR_CALLSTATS_TRIGGER", "WMTR_CALLSTATS_POLL_MS"}
            keys.update("PROTON_FX_FXFG_" + name for name in (
                "BOUND_SESSION", "CONTROL", "FIXTURE_RATE", "IMAGE", "INPUT_LIBRARY",
                "OFFSCREEN_REAL", "SESSION_KEY", "TRACE", "TRACE_ON_ONLY", "VENDOR"))
            env.update({k: os.environ[k] for k in keys if k in os.environ})
        # GameStatsStore uses the bundled service when the override is empty.
        # A nonempty URL that Foundation rejects keeps DEV sessions local.
        env.update(STEAMAC_DEFAULTS_DOMAIN=dev_domain or "io.github.lsjop.protonfx.native",
                   STEAMAC_SENTRY="0",
                   STEAMAC_GAME_STATS_URL="https://[",
                   STEAMAC_GAME_STATS_FILE=str(home / "Library/Application Support/Proton-FX/game-stats.json"),
                   STEAMAC_STREAM_DIR=str(home / "Library/Application Support/Proton-FX/stream"))
    os.chdir(home)
    os.closerange(3, os.sysconf("SC_OPEN_MAX"))
    os.execve(argv[0], argv, env)


def standalone(command):
    root = Path(__file__).resolve().parents[1]
    local = root / ".local"
    disk = local / "environments/DEV-NATIVE/steamos.img"
    app = local / "FX/FX Steam Launcher - Proton.app"
    layer = app / "Contents/Resources/steamac-layer.img"
    record = canonical(local / "evidence/cow-receipt.json")
    matches = [s for s in json.loads(record.read_bytes())["images"] if s["path"] == str(disk)]
    require(len(matches) == 1, "missing or ambiguous CoW binding")
    binding = matches[0]
    # A historical copy can have been expanded. Never infer the new size
    # from the target itself. A reviewed receipt may change size only.
    resize = local / "evidence/dev-native-binding.json"
    if resize.exists() or resize.is_symlink():
        fingerprint(resize)
        updated = json.loads(resize.read_bytes())
        require(all(updated[k] == binding[k] for k in ("path", "device", "inode")) and
                updated["birth"] == disk.lstat().st_birthtime, "replacement disk")
        binding = updated
    ident = check_disk(root, disk, binding)
    home = local / "config/fx-home"
    temp = local / "cache/tmp"
    subprocess.run(["/usr/bin/codesign", "--verify", "--strict", "-R=anchor apple generic and "
                    'certificate leaf[subject.OU] = "V25VKGTW55" and identifier "es.fxgam.steamac"', app],
                   check=True, timeout=40)
    if command == ["--verify-binding"]:
        return
    require(command and command[0] in ("--exec", "--preflight"), "explicit launch mode required")
    preflight, command = command[0] == "--preflight", command[1:]
    require(command and command[0] == str(app / "Contents/MacOS/steamac-vm"), "unbound DEV executable")
    require(all(k in command for k in ("--no-share", "--no-share-library", "--no-ssh",
                                        "--no-lan-remote-play")), "missing isolation flags")
    require(("--no-net" in command) != ("--gvproxy" in command), "ambiguous network mode")
    if "--gvproxy" in command:
        i = command.index("--gvproxy")
        require(command.count("--gvproxy") == 1 and command[i+1:i+2] == [str(app / "Contents/Resources/gvproxy")],
                "unexpected network helper")
    args = sandbox_command(root=root, app=app, fx=app, disk=disk, layer=layer, home=home,
                           logs=local / "logs", temp=temp, command=command, identity=ident, preflight=preflight)
    if not preflight:
        for name in ("steamac-vm", "gvproxy", "gvproxy-eim"):
            require(subprocess.run(["/usr/bin/pgrep", "-x", name], capture_output=True).returncode == 1,
                    "active or unverified worker")
        holder = subprocess.run(["/usr/sbin/lsof", "-nPt", str(disk)], capture_output=True, timeout=15)
        require(holder.returncode == 1 and not holder.stdout and not holder.stderr, "disk not idle")
        (home / "Library/Application Support/Proton-FX").mkdir(mode=0o700, parents=True, exist_ok=True)
        subprocess.run(["/usr/bin/defaults", "write", "io.github.lsjop.protonfx.native", "shareGameStats", "-bool", "false"],
                       check=True, timeout=8)
    execute(args, home, temp)


if __name__ == "__main__":
    try:
        standalone(sys.argv[1:])
    except (OSError, Refused, KeyError, ValueError, subprocess.SubprocessError):
        sys.exit("DEV image, launch or filesystem protection could not be verified")
