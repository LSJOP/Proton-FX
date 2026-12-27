#!/usr/bin/env python3
"""Read-only canonical Actions archive intake for the protected FXFG signer."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
import ssl
import stat
import struct
import sys
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, HTTPSHandler, Request, build_opener
import zipfile

REPO = "LSJOP/Proton-FX"
API = f"https://api.github.com/repos/{REPO}"
WORKFLOW = ".github/workflows/checks.yml"
ARTIFACT = "fxfg-accepted-signing-inputs"
ARCHIVE_LIMIT = 512 * 1024**2
FILE_LIMIT = 256 * 1024**2
TOTAL_LIMIT = 512 * 1024**2
METADATA = {
    "feed.json": 2 * 1024**2, "approval.json": 64 * 1024,
    "evidence.json": 16 * 1024**2, "fxfg-public.raw": 32, "owner-receive-public.pem": 8192,
}
RULES = {"schema", "runId", "runAttempt", "artifactId", "workflowId", "archiveSHA256",
         "sourceCommit", "approvalSHA256", "ownerReceiveKeySHA256"}


class Refused(Exception):
    pass


def need(value, msg):
    if not value:
        raise Refused(msg)


def no_duplicates(items):
    row = {}
    for key, value in items:
        need(key not in row, "duplicate JSON key")
        row[key] = value
    return row


def parse(data):
    return json.loads(data, object_pairs_hook=no_duplicates, parse_constant=lambda _: reject())


def reject():
    raise Refused("non-JSON value")


def hex_string(value, count):
    return type(value) is str and re.fullmatch(r"[0-9a-f]{%d}" % count, value) is not None


def review(data, reviewed_hash):
    need(len(data) <= 8192 and hex_string(reviewed_hash, 64) and
         sha256(data).hexdigest() == reviewed_hash, "missing or mismatched independently reviewed intake SHA-256")
    offer = parse(data)
    need(type(offer) is dict and set(offer) == RULES, "unknown or incomplete intake fields")
    need(type(offer["schema"]) is int and offer["schema"] == 1, "unsupported intake schema")
    need(all(type(offer[field]) is int and 0 < offer[field] < 2**63
             for field in ("runId", "runAttempt", "artifactId", "workflowId")), "invalid immutable IDs")
    need(hex_string(offer["sourceCommit"], 40) and
         all(hex_string(offer[field], 64) for field in ("archiveSHA256", "approvalSHA256", "ownerReceiveKeySHA256")),
         "invalid exact source or digest")
    return offer


def provenance(offer, run, artifact):
    need(run.get("id") == offer["runId"] and run.get("run_attempt") == offer["runAttempt"] and
         run.get("workflow_id") == offer["workflowId"] and run.get("head_sha") == offer["sourceCommit"] and
         run.get("head_repository", {}).get("full_name") == REPO and
         run.get("repository", {}).get("full_name") == REPO and
         run.get("path") == WORKFLOW and run.get("head_branch") == "dev/fxfg" and
         run.get("event") == "push" and run.get("status") == "completed" and run.get("conclusion") == "success",
         "artifact build run is not the reviewed successful first-party run")
    expected = artifact.get("workflow_run", {})
    times = run.get("run_started_at"), artifact.get("created_at"), run.get("updated_at")
    need(all(type(value) is str and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", value)
             for value in times) and times[0] <= times[1] <= times[2], "artifact is outside the exact run attempt")
    need(artifact.get("id") == offer["artifactId"] and artifact.get("name") == ARTIFACT and
         artifact.get("expired") is False and artifact.get("digest") == "sha256:" + offer["archiveSHA256"] and
         type(artifact.get("size_in_bytes")) is int and 0 < artifact["size_in_bytes"] <= ARCHIVE_LIMIT and
         expected.get("id") == offer["runId"] and expected.get("head_sha") == offer["sourceCommit"] and
         expected.get("head_branch") == "dev/fxfg", "artifact is not the reviewed immutable archive")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        return None


OPENER = build_opener(NoRedirect, HTTPSHandler(context=ssl.create_default_context()))


def api_req(path, token):
    return Request(API + path, headers={"Authorization": "Bearer " + token,
                   "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"})


def metadata(path, token):
    with OPENER.open(api_req(path, token), timeout=20) as response:
        need(response.status == 200, "unexpected metadata status")
        data = response.read(1024**2 + 1)
        need(len(data) <= 1024**2, "metadata exceeds bound")
        return parse(data)


def valid_blob_url(location):
    url = urlsplit(location)
    host = url.hostname or ""
    return (url.scheme == "https" and url.port is None and url.username is None and
            url.password is None and not url.fragment and bool(url.path and url.query) and
            re.fullmatch(r"[a-z0-9-]+\.blob\.core\.windows\.net", host) is not None)


def download(offer, artifact, token, archive):
    try:
        with OPENER.open(api_req(f"/actions/artifacts/{offer['artifactId']}/zip", token), timeout=20):
            raise Refused("expected short-lived canonical archive redirect")
    except HTTPError as error:
        need(error.code == 302, "archive endpoint rejected")
        location = error.headers.get("Location", "")
        error.close()
    need(valid_blob_url(location), "unknown archive storage origin")
    # A fresh unauthenticated request. Never forward GH_TOKEN or follow any
    # subsequent redirect, and never log the temporary signed URL.
    with OPENER.open(Request(location), timeout=45) as response, archive.open("xb") as output:
        need(response.status == 200, "archive download rejected")
        h, size = sha256(), 0
        while chunk := response.read(1024 * 1024):
            size += len(chunk)
            need(size <= artifact["size_in_bytes"] <= ARCHIVE_LIMIT, "archive exceeds announced bound")
            h.update(chunk)
            output.write(chunk)
        need(size == artifact["size_in_bytes"] and h.hexdigest() == offer["archiveSHA256"],
             "archive size or SHA-256 mismatch")


def clean_path(name):
    return (len(name) < 256 and len(name.split("/")) <= 12 and
            all(re.fullmatch(r"[A-Za-z0-9_.-]{1,96}", p) and p not in (".", "..")
                for p in name.split("/")))


def check_central_directory(archive):
    # Bound the size and count before zipfile allocates metadata objects.
    # These small approved inputs have no reason to use multi-disk or ZIP64.
    with archive.open("rb") as source:
        size = source.seek(0, os.SEEK_END)
        need(22 <= size <= ARCHIVE_LIMIT, "ZIP length outside supported limits")
        source.seek(max(0, size - 65557))
        tail = source.read()
    at = tail.rfind(b"PK\x05\x06")
    need(at >= 0 and len(tail)-at >= 22, "ZIP central directory not recognized")
    disk, central_disk, disk_entries, entries, central_size, offset, comment = struct.unpack_from("<HHHHIIH", tail, at+4)
    need(disk == central_disk == 0 and 0 < disk_entries == entries <= 512 and
         0 < central_size <= 512 * 1024 and offset + central_size == size - len(tail) + at and
         comment == len(tail) - at - 22, "ZIP central directory outside supported limits")


def extract(offer, archive, destination):
    check_central_directory(archive)
    with zipfile.ZipFile(archive) as z:
        entries, dirs, seen, total = {}, set(), set(), 0
        infos = z.infolist()
        need(len(infos) <= 512, "too many archive entries")
        for item in infos:
            name = item.orig_filename.removesuffix("/") if item.is_dir() else item.orig_filename
            need(clean_path(name) and name.lower() not in seen, "unsafe or case-colliding archive entry")
            seen.add(name.lower())
            kind = stat.S_IFMT(item.external_attr >> 16)
            need(not item.flag_bits & 1 and item.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED) and
                 kind in (0, stat.S_IFDIR if item.is_dir() else stat.S_IFREG),
                 "archive contains link, special, encrypted or unsupported entry")
            if item.is_dir():
                dirs.add(name)
                continue
            cap = METADATA.get(name, FILE_LIMIT if name.startswith("payload/") else 0)
            need(0 < item.file_size <= cap and total + item.file_size <= TOTAL_LIMIT,
                 "unexpected entry or expanded size over limit")
            total += item.file_size
            entries[name] = item
        need(set(METADATA) <= set(entries), "required signing inputs missing")
        feed = parse(z.read(entries["feed.json"]))
        manifest = feed.get("component", {})
        need(type(manifest) is dict and manifest.get("sourceCommit") == offer["sourceCommit"] and
             manifest.get("version") == "0.1.0-beta.2", "wrong approved source or reviewed Beta version")
        inventory = manifest.get("files", [])
        need(type(inventory) is list and 0 < len(inventory) <= 128, "invalid payload inventory length")
        files = {}
        for line in inventory:
            need(type(line) is dict and set(line) == {"path", "sha256", "bytes"} and
                 type(line["path"]) is str and clean_path(line["path"]) and hex_string(line["sha256"], 64) and
                 type(line["bytes"]) is int and 0 < line["bytes"] <= FILE_LIMIT, "invalid signed inventory row")
            path = "payload/" + line["path"]
            need(path not in files, "duplicate signed path")
            files[path] = line
        need(set(entries) == set(METADATA) | set(files), "archive differs from reviewed inventory")
        parents = {str(parent) for path in entries for parent in PurePosixPath(path).parents} - {"."}
        need(dirs <= parents and not set(entries) & parents, "unexpected or conflicting archive directory")
        for name in ("approval.json", "owner-receive-public.pem"):
            expected_sha = offer["approvalSHA256" if name == "approval.json" else "ownerReceiveKeySHA256"]
            need(sha256(z.read(entries[name])).hexdigest() == expected_sha, "independently reviewed approval or receiver digest differs")
        need(entries["fxfg-public.raw"].file_size == 32, "invalid raw FXFG public key")
        # Never use ZipFile.extract. No archive mode or codec controls output
        # paths/permissions. Destination must not exist in a private runner dir.
        destination.mkdir(mode=0o700)
        for name, item in entries.items():
            path = destination / name
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            expected = files.get(name, {}).get("bytes", item.file_size)
            need(expected == item.file_size, "payload member size differs")
            h, size = sha256(), 0
            with z.open(item) as source, path.open("xb") as out:
                while chunk := source.read(1024**2):
                    size += len(chunk)
                    need(size <= expected, "expanded member exceeds bound")
                    h.update(chunk)
                    out.write(chunk)
            need(size == expected and (name not in files or
                 h.hexdigest() == files[name]["sha256"]), "expanded member digest differs")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("review", type=Path)
    parser.add_argument("work", type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    with args.review.open("rb") as descriptor:
        offer = review(descriptor.read(8193), os.getenv("FXFG_REVIEW_SHA256", ""))
    token = os.getenv("GH_TOKEN", "")
    need(token and args.work.is_absolute(), "no scoped repository token or private work directory")
    args.work.mkdir(mode=0o700)
    run = metadata(f"/actions/runs/{offer['runId']}/attempts/{offer['runAttempt']}", token)
    artifact = metadata(f"/actions/artifacts/{offer['artifactId']}", token)
    provenance(offer, run, artifact)
    archive = args.work / "reviewed.zip"
    download(offer, artifact, token, archive)
    extract(offer, archive, args.work / "input")
    for name, field in (("approved-approval-sha256", "approvalSHA256"),
                        ("approved-receiver-sha256", "ownerReceiveKeySHA256")):
        with (args.work / name).open("x", encoding="ascii") as out:
            out.write(offer[field] + "\n")
    print("Exact reviewed FXFG archive accepted; no executable inputs run.")


if __name__ == "__main__":
    try:
        main()
    except Refused as error:
        print("FXFG signing intake refused: " + str(error), file=sys.stderr)
        sys.exit(1)
    except Exception:
        # Avoid leaking signed blob URLs, token-bearing exceptions or contents.
        print("FXFG signing intake refused: invalid, inaccessible or unavailable input.", file=sys.stderr)
        sys.exit(1)
