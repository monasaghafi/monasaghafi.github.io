"""Copy each finished project's files (screenshots, posters, PDFs) into the portfolio.

A project counts as finished when its repository has a published GitHub
Release. For every project in tools/projects.json this script takes the
latest release and copies the listed files from it:
  - "from" is a path in the project's repository at the release tag, or
    "asset:NAME" for a file attached to the release itself;
  - "to" is the file in this repository that the portfolio uses.
Pictures are converted to the target's format (PNG -> JPG and so on).
Files that are missing in a release are skipped with a warning.

Run from the repository root (the GitHub Action does this every day):
    GITHUB_TOKEN=... python3 tools/sync_projects.py [--only owner/repo] [--tag TAG]
Only files whose content differs are written, so running it again changes
nothing until a project publishes a new release. It writes a summary for the
pull request to tools/.sync-summary.md and prints CHANGED_IMAGES=1 when a
picture changed (then tools/optimize_images.py must run).
"""
import argparse
import io
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

from PIL import Image

API = "https://api.github.com"
CONFIG = Path("tools/projects.json")
SUMMARY = Path("tools/.sync-summary.md")
IMAGE_EXT = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG", ".webp": "WEBP"}


def get(url, raw=False):
    req = urllib.request.Request(url, headers={"User-Agent": "portfolio-sync"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Accept", "application/octet-stream" if raw else "application/vnd.github+json")
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    return data if raw else json.loads(data)


def latest_release(repo, tag=None):
    path = f"releases/tags/{tag}" if tag else "releases/latest"
    try:
        return get(f"{API}/repos/{repo}/{path}")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def fetch(repo, release, src):
    if src.startswith("asset:"):
        name = src[len("asset:"):]
        for asset in release.get("assets", []):
            if asset["name"] == name:
                return get(asset["url"], raw=True)
        return None
    try:
        return get(f"{API}/repos/{repo}/contents/{src}?ref={release['tag_name']}", raw=True)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def write(data, dest):
    """Write data to dest, converting pictures to dest's format. True if the file changed."""
    dest = Path(dest)
    fmt = IMAGE_EXT.get(dest.suffix.lower())
    if fmt:
        im = Image.open(io.BytesIO(data))
        if fmt == "JPEG":
            im = im.convert("RGB")
        buf = io.BytesIO()
        im.save(buf, fmt, **({"quality": 90} if fmt in ("JPEG", "WEBP") else {}))
        data = buf.getvalue()
    if dest.exists() and dest.read_bytes() == data:
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="sync one project (owner/repo)")
    ap.add_argument("--tag", help="use this release tag instead of the latest")
    args = ap.parse_args()

    projects = json.loads(CONFIG.read_text(encoding="utf-8"))["projects"]
    lines, images = [], False
    for p in projects:
        repo = p["repo"]
        if args.only and args.only.lower() != repo.lower():
            continue
        try:
            release = latest_release(repo, args.tag if args.only else None)
        except urllib.error.HTTPError as e:
            print(f"::warning::{repo}: cannot read releases ({e.code}). Private repo? Add the PORTFOLIO_SYNC_TOKEN secret.")
            continue
        if not release:
            print(f"{repo}: no release yet, skipped")
            continue
        tag = release["tag_name"]
        changed, missing = [], []
        for f in p["files"]:
            data = fetch(repo, release, f["from"])
            if data is None:
                missing.append(f["from"])
                print(f"::warning::{repo}@{tag}: {f['from']} not found, skipped")
                continue
            if write(data, f["to"]):
                changed.append(f["to"])
                images |= Path(f["to"]).suffix.lower() in IMAGE_EXT
        print(f"{repo}@{tag}: {len(changed)} changed, {len(missing)} missing")
        if changed:
            lines.append(f"### [{repo} {tag}]({release['html_url']})")
            lines += [f"- updated `{c}`" for c in changed]
            lines += [f"- not in the release, kept as is: `{m}`" for m in missing]
            lines.append("")

    print(f"CHANGED_IMAGES={int(images)}")
    SUMMARY.write_text("\n".join(lines) or "Nothing changed.", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
