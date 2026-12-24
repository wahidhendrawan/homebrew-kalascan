#!/usr/bin/env python3
"""Bump Formula/kalascan.rb to the latest KalaScan release.

Reads the latest KalaScan release from the GitHub API, gets the sha256 of the
universal Apple Darwin archive from the release's .sha256 asset and rewrites
the formula only when the version or checksum changes.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

KALASCAN_REPO = "wahidhendrawan/KalaScan"
ASSET_NAME = "kalascan-universal-apple-darwin"
FORMULA_PATH = Path("Formula/kalascan.rb")

TAG_RE = re.compile(r"^v(\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?)$")
URL_RE = re.compile(
    r'(url "https://github\.com/wahidhendrawan/KalaScan/releases/download/v)'
    r'([^/"]+)'
    r'(/kalascan-universal-apple-darwin\.tar\.gz")'
)
SHA_RE = re.compile(r'(sha256 ")([0-9a-f]{64})(")')
SHA_LINE_RE = re.compile(r"^([0-9a-f]{64})\s+(\S+)$")
VERSION_KEY_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)")


def fail(message: str) -> None:
    print(f"error: {message}", file=sys.stderr)
    raise SystemExit(1)


def run(*args: str) -> str:
    try:
        result = subprocess.run(args, check=True, text=True, capture_output=True)
    except subprocess.CalledProcessError as exc:
        stderr = (exc.stderr or "").strip()
        fail(f"command failed: {' '.join(args)}" + (f"\n{stderr}" if stderr else ""))
    return result.stdout


def fetch_latest_release() -> dict:
    output = run("gh", "api", f"repos/{KALASCAN_REPO}/releases/latest")
    return json.loads(output)


def download_checksum(tag: str, asset_name: str) -> str:
    with tempfile.TemporaryDirectory() as tmpdir:
        run(
            "gh",
            "release",
            "download",
            tag,
            "--repo",
            KALASCAN_REPO,
            "--pattern",
            asset_name,
            "--dir",
            tmpdir,
        )
        return (Path(tmpdir) / asset_name).read_text(encoding="utf-8")


def parse_checksum(text: str, asset_name: str) -> str:
    entries = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        match = SHA_LINE_RE.match(line)
        if not match:
            fail(f"unexpected checksum line: {line!r}")
        entries.append(match.groups())
    if len(entries) != 1:
        fail(f"expected one checksum entry, found {len(entries)}")
    digest, filename = entries[0]
    if filename != asset_name:
        fail(f"checksum is for {filename!r}, expected {asset_name!r}")
    return digest


def version_key(version: str) -> tuple[int, int, int]:
    match = VERSION_KEY_RE.match(version)
    if not match:
        fail(f"cannot compare version: {version!r}")
    major, minor, patch = match.groups()
    return int(major), int(minor), int(patch)


def set_output(name: str, value: str) -> None:
    github_output = os.environ.get("GITHUB_OUTPUT")
    if github_output:
        with open(github_output, "a", encoding="utf-8") as handle:
            handle.write(f"{name}={value}\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--formula",
        type=Path,
        default=FORMULA_PATH,
        help=f"path to the formula (default: {FORMULA_PATH})",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="print the change without writing the formula",
    )
    args = parser.parse_args()

    release = fetch_latest_release()
    tag = release.get("tag_name", "")
    tag_match = TAG_RE.fullmatch(tag)
    if not tag_match:
        fail(f"latest KalaScan release has an unexpected tag: {tag!r}")
    version = tag_match.group(1)

    assets = {asset["name"]: asset for asset in release.get("assets", [])}
    asset_name = f"{ASSET_NAME}.tar.gz"
    checksum_name = f"{ASSET_NAME}.sha256"
    missing = [name for name in (asset_name, checksum_name) if name not in assets]
    if missing:
        fail(f"release {tag} is missing asset(s): {', '.join(missing)}")

    sha256 = parse_checksum(download_checksum(tag, checksum_name), asset_name)
    digest = assets[asset_name].get("digest")
    if digest and digest != f"sha256:{sha256}":
        fail(
            f"checksum asset {checksum_name} does not match the API digest of "
            f"{asset_name}: {sha256} != {digest}"
        )

    formula = args.formula.read_text(encoding="utf-8")
    url_matches = URL_RE.findall(formula)
    sha_matches = SHA_RE.findall(formula)
    if len(url_matches) != 1:
        fail(f"expected exactly one KalaScan release URL in {args.formula}")
    if len(sha_matches) != 1:
        fail(f"expected exactly one sha256 stanza in {args.formula}")

    current_url = URL_RE.search(formula)
    current_sha = SHA_RE.search(formula)
    assert current_url is not None and current_sha is not None
    current_version = current_url.group(2)
    current_digest = current_sha.group(2)

    if version_key(current_version) > version_key(version):
        print(
            f"{args.formula} is at {current_version}, newer than latest release "
            f"{tag}; leaving it untouched."
        )
        return 0

    if current_version == version and current_digest == sha256:
        print(f"{args.formula} is already at the latest release {tag}.")
        return 0

    updated = URL_RE.sub(rf"\g<1>{version}\g<3>", formula, count=1)
    updated = SHA_RE.sub(rf"\g<1>{sha256}\g<3>", updated, count=1)
    if not args.dry_run:
        args.formula.write_text(updated, encoding="utf-8")
    verb = "Would update" if args.dry_run else "Updated"
    print(f"{verb} {args.formula}: {current_version} -> {version}, sha256 {sha256}")

    set_output("changed", "true")
    set_output("version", version)
    return 0


if __name__ == "__main__":
    sys.exit(main())
