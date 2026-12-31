#!/usr/bin/env python3
"""Check the stored opaque .logs files against a recorded inventory."""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path


NAME_PATTERN = re.compile(r"[0-9a-f]{32}\.logs\Z")
HASH_PATTERN = re.compile(r"[0-9a-f]{64}\Z")
ROOT = Path(__file__).resolve().parent


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(64 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--directory",
        type=Path,
        default=ROOT,
        help="directory containing the .logs files (default: this repository)",
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=ROOT / "logs-manifest.json",
        help="inventory to check against (default: logs-manifest.json)",
    )
    args = parser.parse_args()

    try:
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        print(f"Cannot read manifest: {error}", file=sys.stderr)
        return 2

    if not args.directory.is_dir():
        print(f"Not a directory: {args.directory}", file=sys.stderr)
        return 2
    if not isinstance(manifest, dict) or manifest.get("version") != 1:
        print("Manifest must have version 1", file=sys.stderr)
        return 2
    expected = manifest.get("files")
    if not isinstance(expected, dict):
        print("Manifest files must be an object", file=sys.stderr)
        return 2

    errors = []
    actual = {path.name: path for path in args.directory.glob("*.logs")}
    for name in sorted(expected.keys() - actual.keys()):
        errors.append(f"missing: {name}")
    for name in sorted(actual.keys() - expected.keys()):
        errors.append(f"unlisted: {name}")

    for name, record in sorted(expected.items()):
        if not NAME_PATTERN.fullmatch(name):
            errors.append(f"invalid filename in manifest: {name}")
            continue
        if (
            not isinstance(record, dict)
            or type(record.get("size")) is not int
            or record["size"] < 0
            or not isinstance(record.get("sha256"), str)
            or not HASH_PATTERN.fullmatch(record["sha256"])
        ):
            errors.append(f"invalid manifest entry: {name}")
            continue
        path = actual.get(name)
        if path is None:
            continue
        if path.is_symlink() or not path.is_file():
            errors.append(f"not a regular file: {name}")
            continue
        try:
            size = path.stat().st_size
            digest = sha256(path)
        except OSError as error:
            errors.append(f"cannot read {name}: {error}")
            continue
        if size != record["size"]:
            errors.append(f"size mismatch: {name} (expected {record['size']}, found {size})")
        if digest != record["sha256"]:
            errors.append(f"SHA-256 mismatch: {name}")

    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        print(f"Verification failed with {len(errors)} issue(s)", file=sys.stderr)
        return 1
    print(f"OK: verified {len(expected)} opaque .logs files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
