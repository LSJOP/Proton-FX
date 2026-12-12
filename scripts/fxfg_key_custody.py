#!/usr/bin/env python3
"""Local, interactive FXFG Ed25519 custody. No network or production automation."""
import argparse
import base64
import contextlib
import errno
import fcntl
import getpass
import hashlib
import json
import os
import plistlib
import re
import resource
import stat
import subprocess
import sys
import tempfile
import warnings
from pathlib import Path

OPENSSL = "/opt/homebrew/bin/openssl"
DISKUTIL = "/usr/sbin/diskutil"
FILENAME = "fxfg-ed25519-recovery.pkcs8.pem"
LIMIT = 16384
PRIVATE_PREFIX = bytes.fromhex("302e020100300506032b657004220420")
PUBLIC_PREFIX = bytes.fromhex("302a300506032b6570032100")
ATTACHMENT_ROOT = Path("/private/tmp")
ATTACHMENT_PREFIX = "fxfg-custody-attachment."


class Refused(Exception):
    pass


def require(check, message):
    if not check:
        raise Refused(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def diskutil(*args):
    p = subprocess.run([DISKUTIL, *args], stdin=subprocess.DEVNULL,
                       capture_output=True, check=True, timeout=10)
    return plistlib.loads(p.stdout)


def physical_store(info, whole):
    return all(store.get("Internal") is False and store.get("OSInternalMedia") is False
               for store in (info, whole)) and whole.get("VirtualOrPhysical") == "Physical"


def valid_device(info, name):
    require(isinstance(info.get(name), str) and re.fullmatch(r"disk[0-9]+(?:s[0-9]+)?", info[name]),
            "无法确认磁盘设备身份。")
    return info[name]


def media_identity(path):
    require(path.parent == Path("/Volumes") and path.is_absolute()
            and path.resolve(strict=True) == path and path.is_mount(),
            "请明确指定 /Volumes 下真实挂载的独立恢复介质根目录。")
    info = diskutil("info", "-plist", str(path))
    require(info.get("MountPoint") == str(path) and info.get("FilesystemType") == "apfs"
            and info.get("EncryptionThisVolumeProper") is True and info.get("Locked") is False
            and info.get("GlobalPermissionsEnabled") is True and info.get("Internal") is False
            and info.get("APFSSnapshot") is False and info.get("OSInternalMedia") is False,
            "介质不是已解锁、启用文件权限的外置加密 APFS 卷，或无法确证。")
    volume = valid_device(info, "DeviceIdentifier")
    state = diskutil("apfs", "list", "-plist")
    matches = [(c, v) for c in state.get("Containers", []) for v in c.get("Volumes", [])
               if v.get("DeviceIdentifier") == volume]
    require(len(matches) == 1, "无法唯一定位 APFS 加密卷。")
    container, entry = matches[0]
    require(entry.get("Encryption") is True and entry.get("Locked") is False
            and entry.get("CryptoMigrationOn") is False and not entry.get("Roles"),
            "APFS 加密状态未就绪，或该卷承担系统角色。")
    stores = container.get("PhysicalStores", [])
    require(len(stores) == 1, "恢复介质必须有且仅有一个可核对的物理存储设备。")
    store = diskutil("info", "-plist", valid_device(stores[0], "DeviceIdentifier"))
    whole = diskutil("info", "-plist", valid_device(store, "ParentWholeDisk"))
    require(physical_store(store, whole), "卷无法归属到独立的外置物理盘。")
    return volume, entry["APFSVolumeUUID"], whole["DeviceIdentifier"]


@contextlib.contextmanager
def recovery_media(path):
    first = media_identity(path)
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        actual, named = os.fstat(fd), os.lstat(path)
        require((actual.st_dev, actual.st_ino) == (named.st_dev, named.st_ino)
                and first == media_identity(path), "挂载介质在核验时发生变化。")
        yield fd
    finally:
        os.close(fd)


def attachment_root():
    root = ATTACHMENT_ROOT
    require(root.resolve(strict=True) == root, "暂存根目录不是本机指定路径。")
    info = os.lstat(root)
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == 0 and bool(info.st_mode & stat.S_ISVTX)
            and info.st_dev == Path("/private/var").stat().st_dev,
            "无法确认 Mac 本地且受 sticky bit 保护的临时卷。")
    return root, info.st_dev


@contextlib.contextmanager
def attachment_stage(path=None):
    # Unlike an owner-selected offline disk, this mode stages only the
    # encrypted file in a new Mac-only temporary directory for attachment.
    root, local_device = attachment_root()
    if path is None:
        path = Path(tempfile.mkdtemp(prefix=ATTACHMENT_PREFIX, dir=root))
    require(path.is_absolute() and path.parent == root and path.resolve(strict=True) == path
            and re.fullmatch(r"fxfg-custody-attachment\.[A-Za-z0-9_-]{8,32}", path.name),
            "拒绝非本工具生成的安全暂存路径、别名或符号链接。")
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        actual, named = os.fstat(fd), os.lstat(path)
        require(actual.st_uid == os.getuid() and stat.S_IMODE(actual.st_mode) == 0o700
                and actual.st_dev == local_device and not path.is_mount()
                and (actual.st_dev, actual.st_ino) == (named.st_dev, named.st_ino),
                "拒绝非所有者独占的 0700 本机临时目录。")
        yield path, fd
    finally:
        os.close(fd)


def read_passphrase(prompt):
    # Never fall back to the potentially echoed getpass implementation.
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        try:
            value = getpass.getpass(prompt + " (passphrase): ")
        except getpass.GetPassWarning:
            raise Refused("终端无法关闭回显；未读取口令。") from None
    require(len(value) >= 20 and value.isprintable(), "请输入至少 20 字符的独立强口令，不得含控制字符。")
    raw = value.encode("utf-8")
    require(len(raw) <= 512, "口令过长。")
    return raw


def password_tool(*args, data=None, password=None, password_option=None):
    # Pass only descriptor numbers in argv. The owner enters the password
    # directly in a no-echo TTY; neither secret is written to disk.
    if password is not None:
        require(password_option in {"-passin", "-passout"}, "内部口令参数拒绝。")
        read_fd, write_fd = os.pipe()
        try:
            try:
                os.write(write_fd, password + b"\n")
            finally:
                os.close(write_fd)
            result = subprocess.run([OPENSSL, *args, password_option, "fd:" + str(read_fd)],
                                    input=data, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                    check=False, timeout=240, pass_fds=(read_fd,))
        finally:
            os.close(read_fd)
    else:
        result = subprocess.run([OPENSSL, *args], input=data if data is not None else b"",
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                check=False, timeout=240)
    require(result.returncode == 0, "OpenSSL 操作失败、已取消或口令不匹配。")
    return result.stdout


def check_openssl():
    version = password_tool("version")
    require(re.match(rb"^OpenSSL [34]\.", version), "需要本机可信 Homebrew OpenSSL 3 或 4；不会自动安装。")


def pem_envelope(data):
    lines = data.splitlines()
    require(0 < len(data) <= LIMIT and len(lines) > 2
            and lines[0] == b"-----BEGIN ENCRYPTED PRIVATE KEY-----"
            and lines[-1] == b"-----END ENCRYPTED PRIVATE KEY-----",
            "备份不是受支持的加密 PKCS#8。")
    base64.b64decode(b"".join(lines[1:-1]), validate=True)
    return data


def public_from_der(private_der):
    require(len(private_der) == len(PRIVATE_PREFIX) + 32 and private_der.startswith(PRIVATE_PREFIX),
            "恢复内容不是规范的单个 RFC 8410 Ed25519 私钥。")
    public_der = password_tool("pkey", "-inform", "DER", "-pubout", "-outform", "DER", data=private_der)
    require(len(public_der) == len(PUBLIC_PREFIX) + 32 and public_der.startswith(PUBLIC_PREFIX),
            "不能从恢复密钥导出精确 Ed25519 公钥。")
    return public_der[len(PUBLIC_PREFIX):]


def read_backup(directory):
    fd = os.open(FILENAME, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
    with os.fdopen(fd, "rb") as handle:
        item = os.fstat(handle.fileno())
        require(stat.S_ISREG(item.st_mode) and stat.S_IMODE(item.st_mode) == 0o600
                and item.st_uid == os.getuid() and item.st_nlink == 1 and 0 < item.st_size <= LIMIT,
                "备份不是当前用户独占的 0600 普通文件。")
        data = handle.read(LIMIT + 1)
        require(len(data) == item.st_size, "备份在读取时发生变化。")
    return pem_envelope(data)


def persist_backup(directory, encrypted):
    # Exclusive creation: no replacement, following symlinks or plaintext.
    fd = os.open(FILENAME, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                 0o600, dir_fd=directory)
    with os.fdopen(fd, "wb") as handle:
        require(handle.write(pem_envelope(encrypted)) == len(encrypted), "加密备份写入不完整。")
        handle.flush()
        os.fsync(handle.fileno())
    os.fsync(directory)


def persist_public_receipt(directory, public, ciphertext_sha):
    """Attachment relay reads this metadata, never the password or private key."""
    require(len(public) == 32 and re.fullmatch(r"[a-f0-9]{64}", ciphertext_sha),
            "公开恢复记录的格式无效。")
    receipt = {
        "schema": 1,
        "algorithm": "Ed25519",
        "public_key_base64": base64.b64encode(public).decode("ascii"),
        "public_sha256": sha(public),
        "ciphertext_sha256": ciphertext_sha,
    }
    fd = os.open("public-recovery-receipt.json", os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                 0o600, dir_fd=directory)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump(receipt, handle, sort_keys=True)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.fsync(directory)


def recover(encrypted, expected_public_sha):
    private_der = password_tool("pkcs8", "-inform", "PEM", "-outform", "DER",
                                data=pem_envelope(encrypted), password=read_passphrase("再次输入恢复口令"),
                                password_option="-passin")
    public = public_from_der(private_der)
    require(sha(public) == expected_public_sha, "解密得到的公钥指纹不符合独立记录。")
    return private_der[len(PRIVATE_PREFIX):], public


def create(directory):
    # Refuse existing files before generating anything, still use O_EXCL
    # during persistence to prevent replacement races.
    try:
        os.stat(FILENAME, dir_fd=directory, follow_symlinks=False)
    except FileNotFoundError:
        pass
    else:
        raise Refused("已有此名备份，不覆盖，也不生成第二把密钥。")
    private_der = password_tool("genpkey", "-algorithm", "ED25519", "-outform", "DER")
    public = public_from_der(private_der)
    password = read_passphrase("输入独立强口令")
    require(password == read_passphrase("确认独立强口令"), "两次口令不一致。")
    encrypted = pem_envelope(password_tool("pkcs8", "-topk8", "-inform", "DER", "-outform", "PEM",
                                           "-v2", "aes-256-cbc", "-v2prf", "hmacWithSHA256",
                                           "-iter", "600000", "-saltlen", "16", data=private_der,
                                           password=password, password_option="-passout"))
    del password
    # First exercise password and fingerprint before writing the backup.
    print("请重新输入口令执行恢复试验。", file=sys.stderr, flush=True)
    private_recovered, restored_public = recover(encrypted, sha(public))
    require(private_recovered == private_der[len(PRIVATE_PREFIX):] and restored_public == public,
            "恢复所得私钥与原始密钥不一致。")
    persist_backup(directory, encrypted)
    stored = read_backup(directory)
    require(stored == encrypted, "介质重新读取的密文与刚验证的密文不一致；请勿启用。")
    return public, sha(stored)


def anonymous_pipe(fd):
    if not stat.S_ISFIFO(os.fstat(fd).st_mode) or not hasattr(fcntl, "F_GETPATH"):
        return False
    try:
        fcntl.fcntl(fd, fcntl.F_GETPATH, b"\0" * 1024)
    except OSError as exc:
        # Darwin F_GETPATH reports EBADF for anonymous pipes. Reject
        # pathname-capable FIFO descriptors and all unrecognized behavior.
        return exc.errno == errno.EBADF
    return False


def main():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["create", "check", "emit-for-sealed-transfer",
                                             "attachment-create", "attachment-check",
                                             "attachment-emit-for-sealed-transfer"])
    parser.add_argument("target", type=Path, nargs="?")
    parser.add_argument("--expected-public-sha256")
    parser.add_argument("--expected-ciphertext-sha256")
    args = parser.parse_args()
    attachment = args.operation.startswith("attachment-")
    operation = args.operation.removeprefix("attachment-")
    if attachment and operation == "create":
        require(args.target is None, "附件模式只使用新建的 Mac 本机临时目录，不接受自选路径。")
    else:
        require(args.target is not None, "需要明确的恢复介质或生成后的附件暂存路径。")
    require(sys.platform == "darwin" and sys.stdin.isatty() and sys.stderr.isatty()
            and os.tcgetpgrp(sys.stdin.fileno()) == os.getpgrp(),
            "请由所有者在本机前台终端运行（不支持聊天、CI 或重定向口令）。")
    with open("/dev/tty", "rb") as tty:
        require(os.isatty(tty.fileno()), "没有可供所有者秘密输入的本机终端。")
    if operation == "emit-for-sealed-transfer":
        require(anonymous_pipe(sys.stdout.fileno()), "私钥仅可经匿名管道交付，拒绝打印或写文件。")
        print("只有审阅过接收命令且签名托管已批准时，输入 TRANSFER：", file=sys.stderr, flush=True)
        require(input() == "TRANSFER",
                "所有者未确认管道接收方。")
    else:
        require(sys.stdout.isatty(), "请在终端查看安全的公钥及指纹输出。")
    if operation != "create":
        for value in (args.expected_public_sha256, args.expected_ciphertext_sha256):
            require(value and re.fullmatch(r"[a-f0-9]{64}", value), "需要独立记录中的两个 SHA-256 值。")
    check_openssl()
    if operation == "create":
        if attachment:
            require(input("仅准备经验证的密文附件，随后由所有者保存到离线介质；输入 ATTACH：") == "ATTACH",
                    "所有者未确认密文附件模式。")
        else:
            require(input("确认这是所有者批准的独立恢复介质，输入 CREATE：") == "CREATE", "所有者未确认介质。")
    staged_path = None
    with contextlib.ExitStack() as stack:
        if attachment:
            staged_path, directory = stack.enter_context(attachment_stage(args.target))
        else:
            directory = stack.enter_context(recovery_media(args.target))
        if operation == "create":
            public, ciphertext_sha = create(directory)
            if attachment:
                persist_public_receipt(directory, public, ciphertext_sha)
        else:
            encrypted = read_backup(directory)
            ciphertext_sha = sha(encrypted)
            require(ciphertext_sha == args.expected_ciphertext_sha256, "已保存密文的 SHA-256 不符合独立记录。")
            raw, public = recover(encrypted, args.expected_public_sha256)
            if operation == "emit-for-sealed-transfer":
                # Only payload on stdout; no newline or log metadata.
                sys.stdout.buffer.write(base64.b64encode(raw))
                sys.stdout.buffer.flush()
                return
    print("恢复验证通过；以下值不是私钥或口令。")
    print("public_key_base64=" + base64.b64encode(public).decode("ascii"))
    print("public_sha256=" + sha(public))
    print("ciphertext_sha256=" + ciphertext_sha)
    if staged_path is not None:
        print("ciphertext_attachment=" + str(staged_path / FILENAME))


if __name__ == "__main__":
    try:
        main()
    except Refused as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(1)
    except (OSError, ValueError, KeyError, EOFError, subprocess.SubprocessError, plistlib.InvalidFileException, KeyboardInterrupt):
        print("操作已拒绝或未完整核验；不要启用签名。如有加密残件，本工具不会删除或覆盖。", file=sys.stderr)
        raise SystemExit(1)
