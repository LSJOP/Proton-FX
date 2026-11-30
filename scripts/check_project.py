"""Validate the tracked project files without loading private evidence."""
import ast
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = {
    "AGENTS.md", "README.md", "README.zh-CN.md", "PROJECT_STATUS.md",
    "ROADMAP.md", "CHANGELOG.md", "LICENSE", "THIRD_PARTY_NOTICES.md",
    ".github/workflows/checks.yml", "manifests/upstreams.json",
}
SECRET = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|gh[pousr]_[a-zA-Z0-9]{30,}|"
    r"github_pat_[a-zA-Z0-9_]{30,}|/Volumes/|/Users/"
)


def check_manifest(manifest):
    if manifest["schema_version"] != 1 or not manifest["components"]:
        raise ValueError("invalid component manifest")
    names = set()
    for item in manifest["components"]:
        if (
            item["name"] in names
            or not re.fullmatch(r"https://github\.com/[\w.-]+/[\w.-]+", item["url"])
            or not re.fullmatch(r"[0-9a-f]{40}", item["commit"])
            or item["license_review"] not in {"pending", "historical", "approved"}
        ):
            raise ValueError(f"invalid component: {item['name']}")
        names.add(item["name"])


def main():
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    files = {name for name in tracked.decode().split("\0") if name}
    if missing := REQUIRED - files:
        raise ValueError(f"missing project files: {sorted(missing)}")
    for name in sorted(files):
        source = ROOT / name
        if source.is_symlink() or name.startswith(".local/"):
            raise ValueError(f"unexpected private file or symlink: {name}")
        content = source.read_text(encoding="utf-8")
        if source.name != "check_project.py" and SECRET.search(content):
            raise ValueError(f"possible private data: {name}")
        if source.suffix == ".py":
            ast.parse(content, filename=name)
        if source.suffix == ".json":
            check_manifest(json.loads(content))
        if source.suffix == ".md":
            for link in re.findall(r"\]\(([^)\s]+)\)", content):
                target = link.partition("#")[0]
                if target and "://" not in target:
                    relative = (source.parent / target).resolve().relative_to(ROOT)
                    if relative.as_posix() not in files:
                        raise ValueError(f"missing tracked link: {name} -> {link}")
        if source.suffix == ".sh":
            subprocess.run(["bash", "-n", source], check=True)
        if source.suffix == ".patch":
            subprocess.run(["git", "apply", "--stat", source], cwd=ROOT,
                           check=True, stdout=subprocess.DEVNULL)
    print(f"Checked {len(files)} tracked project files")


if __name__ == "__main__":
    main()
