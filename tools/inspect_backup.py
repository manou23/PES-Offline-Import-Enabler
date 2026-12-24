#!/usr/bin/env python3
"""Read-only inventory tool for Apollo-exported ZIP backups.

It never extracts files or modifies the source archive.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import zipfile
from pathlib import PurePosixPath
from typing import Any

INTERESTING_NAMES = {
    "EDIT00000000",
    "SYSTEM00000000",
    "PARAM.PFD",
}
INTERESTING_SUFFIXES = {".ted", ".ced", ".png", ".jpg", ".jpeg", ".bin", ".cpk"}


def sha256_stream(archive: zipfile.ZipFile, member: zipfile.ZipInfo) -> str:
    digest = hashlib.sha256()
    with archive.open(member, "r") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inspect(path: str) -> dict[str, Any]:
    result: dict[str, Any] = {
        "archive": path,
        "valid_zip": False,
        "entries": [],
        "interesting_files": [],
        "warnings": [],
    }
    try:
        with zipfile.ZipFile(path, "r") as archive:
            bad_member = archive.testzip()
            if bad_member:
                result["warnings"].append(f"CRC check failed: {bad_member}")
            result["valid_zip"] = bad_member is None
            for member in archive.infolist():
                # Treat member names as untrusted input; never extract them.
                normalized = member.filename.replace("\\", "/")
                parts = PurePosixPath(normalized).parts
                unsafe = normalized.startswith("/") or ".." in parts
                suffix = PurePosixPath(normalized).suffix.lower()
                base = PurePosixPath(normalized).name
                item = {
                    "path": member.filename,
                    "size": member.file_size,
                    "compressed_size": member.compress_size,
                    "is_directory": member.is_dir(),
                    "unsafe_path": unsafe,
                }
                if not member.is_dir() and not unsafe:
                    item["sha256"] = sha256_stream(archive, member)
                result["entries"].append(item)
                if base.upper() in INTERESTING_NAMES or suffix in INTERESTING_SUFFIXES:
                    result["interesting_files"].append(item)
                if unsafe:
                    result["warnings"].append(f"Unsafe archive path (not extracted): {member.filename}")
    except (OSError, zipfile.BadZipFile, RuntimeError) as exc:
        result["warnings"].append(f"Could not inspect archive: {exc}")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only inventory of an Apollo ZIP backup")
    parser.add_argument("archive", help="Path to Apollo-exported ZIP")
    parser.add_argument("--json", dest="json_path", help="Write full report to this path")
    args = parser.parse_args()

    report = inspect(args.archive)
    print(f"Archive valid: {report['valid_zip']}")
    print(f"Files/directories: {len(report['entries'])}")
    print("Relevant files:")
    if report["interesting_files"]:
        for item in report["interesting_files"]:
            print(f"  {item['path']}  ({item['size']} bytes)")
    else:
        print("  No known PES save/Option File extensions found.")
    for warning in report["warnings"]:
        print(f"WARNING: {warning}", file=sys.stderr)

    if args.json_path:
        with open(args.json_path, "w", encoding="utf-8") as output:
            json.dump(report, output, indent=2, ensure_ascii=False)
            output.write("\n")
    return 0 if report["valid_zip"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
