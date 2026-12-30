"""Byte-sized markers and a disposable process tree. Never start FX or a VM."""
import json
import os
import plistlib
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import dev_disk_guard as guard


# Attempt both access modes in each process, without writing or following a
# rejected launch with another launch. These paths only name synthetic files.
RECEIVER = r'''
import errno,json,os,subprocess,sys
from pathlib import Path
base = Path(sys.argv[1])
spec = json.loads((base / "markers").read_text())
def test(path, access, allowed):
    try:
        fd = os.open(path, access)
    except OSError as e:
        if allowed or e.errno != errno.EPERM: raise
    else:
        os.close(fd)
        if not allowed: raise RuntimeError("unexpected file access")
for name in ("default", "unrelated", "alias", "unapproved"):
    for access in (os.O_RDONLY, os.O_WRONLY):test(spec[name], access, False)
test(spec["layer"], os.O_RDONLY, True)
test(spec["layer"], os.O_WRONLY, False)
test(spec["disk"], os.O_RDWR, True)
if sys.argv[2]=="supervisor":
    # No disk flags survive this handoff. Also try a deliberately wrong path.
    for args in ([],["--disk",spec["default"]]):
        subprocess.run([spec["worker"],*args],check=True)
    print("parent protected")
else:
    print("worker protected")
'''


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=ROOT / ".local" if (ROOT / ".local").is_dir() else None, prefix="containment test ")
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.home = self.base / "home"
        self.disk = self.home / "Library/Application Support/es.fxgam.steamac/steamos.img"
        self.fx = self.base / "Read Only.app"
        self.app = self.base / "Launch Test.app"
        self.layer = self.fx / "Contents/Resources/steamac-layer.img"
        self.exe = self.app / "Contents/MacOS/test"
        self.worker = self.fx / "Contents/MacOS/steamac-vm"
        self.other = self.base / "unrelated"
        self.alias = self.home / "alias"
        self.unapproved = self.home / "wrong.IMG"
        self.fallback = self.base / "other/steamos.img"
        for p in [self.disk, self.layer, self.exe, self.worker, self.other, self.unapproved, self.fallback]:
            p.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            p.write_bytes(b"fixture")
            p.chmod(0o600)
        self.alias.symlink_to(self.other)
        for exe, role in [(self.exe, "supervisor"), (self.worker, "worker")]:
            exe.write_text("#!/bin/sh\nexec /usr/bin/python3 -IBS -c %s %s %s \"$@\"\n" %
                           (shlex.quote(RECEIVER), shlex.quote(str(self.home)), role))
            exe.chmod(0o700)
        (self.home / "markers").write_text(json.dumps(dict(
            default=str(self.fallback), unrelated=str(self.other), alias=str(self.alias),
            unapproved=str(self.unapproved), disk=str(self.disk), layer=str(self.layer), worker=str(self.worker))))
        self.args = ["--disk", str(self.disk), "--disk", str(self.layer) + ":ro"]
        # The macOS birth time is a launch requirement. Linux CI can
        # still exercise arguments, alias refusal and inode replacement.
        self.identity = guard.fingerprint(self.disk) if sys.platform == "darwin" else None

    def test_dev_stats_stay_local(self):
        with mock.patch.dict(os.environ, STEAMAC_SENTRY="1", STEAMAC_GAME_STATS_URL="https://example.invalid"), \
             mock.patch.object(os, "chdir"), mock.patch.object(os, "closerange"), \
             mock.patch.object(os, "execve") as launch:
            guard.execute(["fixture"], self.home, self.base)
        env = launch.call_args.args[2]
        self.assertEqual(env["STEAMAC_SENTRY"], "0")
        self.assertEqual(env["STEAMAC_GAME_STATS_URL"], "https://[")
        self.assertEqual(Path(env["STEAMAC_GAME_STATS_FILE"]),
                         self.home / "Library/Application Support/Proton-FX/game-stats.json")

    def test_argv(self):
        guard.check_arguments(self.args, self.disk, self.layer)
        for args in ([], self.args[:2], self.args[:-1], self.args * 2, self.args[::-1],
                     self.args + ["--disk=default"], ["--disk", str(self.fallback)] + self.args[2:],
                     self.args[:3] + [str(self.layer)], ["--"] + self.args):
            with self.assertRaises(guard.Refused):
                guard.check_arguments(args, self.disk, self.layer)

    def test_physical_identity(self):
        with self.assertRaises(guard.Refused):
            guard.fingerprint(self.alias)
        os.link(self.disk, self.home / "extra")
        with self.assertRaises(guard.Refused):
            guard.fingerprint(self.disk)
        (self.home / "extra").unlink()
        self.disk.rename(self.home / "old")
        self.disk.write_bytes(b"fixture")
        self.assertFalse(os.path.samefile(self.disk, self.home / "old"))
        if sys.platform == "darwin":
            self.assertNotEqual(guard.fingerprint(self.disk), self.identity)
        with self.assertRaises(guard.Refused):
            self.args_for_launch()


    @unittest.skipUnless(sys.platform == "darwin" and ROOT.is_relative_to("/Volumes") and (ROOT / ".local").is_dir(), "external Mac DEV required")
    def test_private_host_and_control(self):
        payload, state = self.base / "payload", self.base / "control"
        for path in (payload, state):
            path.mkdir(mode=0o700)
        library = payload / "libwmtr_host.dylib"
        inputs = payload / "FXFGInputs.metallib"
        bad = payload / "steamos.img"
        for path in (library, inputs, bad):
            path.write_bytes(b"marker")
        probe = '''import os,sys,errno
for path in sys.argv[1:3]:
    assert open(path,'rb').read()==b'marker'
    try: os.open(path,os.O_WRONLY)
    except OSError as error: assert error.errno==errno.EPERM
    else: sys.exit(4)
for mode in (os.O_RDONLY,os.O_WRONLY):
    try: os.open(sys.argv[3],mode)
    except OSError as error: assert error.errno==errno.EPERM
    else: sys.exit(5)
open(sys.argv[4],'xb').close()'''
        args = ["/usr/bin/python3", "-IBS", "-c", probe, str(library), str(inputs), str(bad), str(state / "ready")]
        self.worker.write_text("#!/bin/sh\nexec " + shlex.join(args) + "\n")
        command = [str(self.worker), "--wmtr-lib", str(library)] + self.args
        def launch():
            return guard.sandbox_command(root=ROOT, app=self.fx, fx=self.fx, home=self.home, temp=self.home,
                logs=self.home, layer=self.layer, disk=self.disk, identity=self.identity,
                command=command, payload=payload, state=state)
        subprocess.run(launch(), check=True, timeout=15, cwd=self.home)
        self.assertTrue((state / "ready").is_file())
        command[2] = str(inputs)
        with self.assertRaises(guard.Refused):
            launch()

    def args_for_launch(self):
        return guard.sandbox_command(root=ROOT, app=self.app, fx=self.fx, home=self.home, temp=self.home,
                                     logs=self.home, layer=self.layer, disk=self.disk, identity=self.identity,
                                     command=[str(self.exe), "-NativeDefaultFXPath", str(self.fx)])

    @unittest.skipUnless(sys.platform == "darwin" and ROOT.is_relative_to("/Volumes") and (ROOT / ".local").is_dir(), "external Mac DEV required")
    def test_os_boundary(self):
        original = self.fallback.read_bytes()
        args = self.args_for_launch()
        trial = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                               stdin=subprocess.DEVNULL, timeout=18, cwd=self.home)
        self.assertEqual(trial.returncode, 0, trial.stderr[-900:])
        self.assertEqual(trial.stdout.splitlines(), ["worker protected", "worker protected", "parent protected"])
        self.assertEqual(self.fallback.read_bytes(), original)

    @unittest.skipUnless(sys.platform == "darwin" and ROOT.is_relative_to("/Volumes") and (ROOT / ".local").is_dir(), "external Mac DEV required")
    def test_heartbeat_atomic_replacement(self):
        # Do not start FX. Its Foundation host timer replaces status.json,
        # using a transient NSIRD directory on the destination volume.
        source = self.base / "heartbeat.m"
        source.write_text(r'''
#import <Foundation/Foundation.h>
#include <errno.h>
int main(int argc, char **argv) {
    @autoreleasepool {
        if (argc != 3) return 45;
        NSString *file = [@(getenv("HOME")) stringByAppendingPathComponent:@(argv[2])];
        for (int i=0; i<2; ++i) {
            NSData *data = [@(i ? "second" : "first") dataUsingEncoding:NSUTF8StringEncoding];
            if (![data writeToFile:file options:NSDataWritingAtomic error:NULL]) return 42;
            if (![data isEqualToData:[NSData dataWithContentsOfFile:file]]) return 43;
        }
        if (fopen(argv[1], "r") || errno != EPERM) return 44;
        // A different target under the same Foundation prefix is still
        // outside the approved atomic filenames.
        NSString *other = [@(getenv("HOME")) stringByAppendingPathComponent:@"other.json"];
        NSError *error = nil;
        if ([[NSData data] writeToFile:other options:NSDataWritingAtomic error:&error]) return 45;
        if (error.code != NSFileWriteNoPermissionError) return 46;
    }
    return 0;
}
''')
        subprocess.run(["xcrun", "clang", str(source), "-framework", "Foundation", "-o", str(self.worker)],
                       check=True, timeout=30)
        env = dict(HOME=str(self.home), CFFIXED_USER_HOME=str(self.home),
                   TMPDIR=str(self.home)+"/", PATH="/usr/bin:/bin")
        # Bundle Display Name, including the localized forms used by the
        # helper process. A name mismatch blocks the transition after admission.
        cases = [("FX Steam Launcher", "status.json"), ("FX Steam Launcher", "game-stats.json")]
        for display in ("HELLDIVERS 2 FX Launcher Beta", "绝地潜兵2 FX启动器 Beta", "絕地潛兵 2 FX 啟動器 Beta"):
            cases.extend([(display, "enabled"), (display, "quality")])
        for app, filename in cases:
            with self.subTest(app=app, filename=filename):
                (self.home / filename).unlink(missing_ok=True)
                (self.fx / "Contents/Info.plist").write_bytes(plistlib.dumps(dict(
                    CFBundleIdentifier="test.fx.atomic", CFBundleName=app,
                    CFBundleDisplayName=app,
                    CFBundleExecutable="steamac-vm", CFBundlePackageType="APPL")))
                cmd = shlex.join([str(self.worker), str(self.fallback), filename])
                self.exe.write_text("#!/bin/sh\nexec " + cmd + "\n")
                subprocess.run(self.args_for_launch(), check=True, timeout=15, env=env, cwd=self.home)
                self.assertEqual((self.home / filename).read_bytes(), b"second")
        self.assertEqual(self.fallback.read_bytes(), b"fixture")

    @unittest.skipUnless(sys.platform == "darwin" and ROOT.is_relative_to("/Volumes") and (ROOT / ".local").is_dir(), "external Mac DEV required")
    def test_no_policy_or_replaced_target(self):
        args = self.args_for_launch()
        for argv in (args[args.index("/usr/bin/python3"):], args):
            if argv == args:
                self.disk.rename(self.home / "old")
                self.disk.write_bytes(b"fixture")
            r = subprocess.run(argv, capture_output=True, text=True, timeout=16, cwd=self.home)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("DEV launch refused", r.stderr)
            self.assertNotIn("worker protected", r.stdout)


if __name__ == "__main__":
    unittest.main()
