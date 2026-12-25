#!/usr/bin/env python3
"""Read-only inventory tool for Apollo-exported ZIP backups.

The archive is never extracted or modified. Resource limits protect the
inspector from unexpectedly large or highly-compressed untrusted archives.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import zipfile
from pathlib import PurePosixPath
from typing import Any

INTERESTING_NAMES = {"EDIT00000000", "SYSTEM00000000", "PARAM.PFD"}
INTERESTING_SUFFIXES = {".ted", ".ced", ".png", ".jpg", ".jpeg", ".bin", ".cpk"}
MAX_ENTRIES = 20_000
MAX_ENTRY_SIZE = 256 * 1024 * 1024
MAX_TOTAL_SIZE = 1024 * 1024 * 1024
MAX_COMPRESSION_RATIO = 1_000
CHUNK_SIZE = 1024 * 1024


def is_unsafe_path(name: str) -> bool:
    normalized = name.replace("\\", "/")
    parts = PurePosixPath(normalized).parts
    drive_path = len(normalized) >= 2 and normalized[1] == ":"
    return normalized.startswith("/") or drive_path or ".." in parts


def sha256_stream(archive: zipfile.ZipFile, member: zipfile.ZipInfo) -> str:
    digest = hashlib.sha256()
    with archive.open(member, "r") as stream:
        for chunk in iter(lambda: stream.read(CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inspect(path: str) -> dict[str, Any]:
    result: dict[str, Any] = {
        "archive": path,
        "valid_zip": False,
        "inspection_complete": False,
        "entries": [],
        "interesting_files": [],
        "warnings": [],
    }
    try:
        with zipfile.ZipFile(path, "r") as archive:
            members = archive.infolist()
            if len(members) > MAX_ENTRIES:
                result["warnings"].append(
                    f"Archive has {len(members)} entries; safety limit is {MAX_ENTRIES}."
                )
                return result

            declared_total = sum(m.file_size for m in members if not m.is_dir())
            if declared_total > MAX_TOTAL_SIZE:
                result["warnings"].append(
                    f"Declared uncompressed size exceeds safety limit ({MAX_TOTAL_SIZE} bytes)."
                )
                return result

            for member in members:
                normalized = member.filename.replace("\\", "/")
                base = PurePosixPath(normalized).name
                suffix = PurePosixPath(normalized).suffix.lower()
                unsafe = is_unsafe_path(member.filename)
                item: dict[str, Any] = {
                    "path": member.filename,
                    "size": member.file_size,
                    "compressed_size": member.compress_size,
                    "is_directory": member.is_dir(),
                    "unsafe_path": unsafe,
                }

                if not member.is_dir():
                    if unsafe:
                        result["inspection_complete"] = False
                        result["warnings"].append(
                            f"Unsafe archive path (not read): {member.filename}"
                        )
                    elif member.file_size > MAX_ENTRY_SIZE:
                        result["inspection_complete"] = False
                        result["warnings"].append(
                            f"Entry exceeds per-file safety limit (not read): {member.filename}"
                        )
                    elif member.file_size and member.compress_size == 0:
                        result["inspection_complete"] = False
                        result["warnings"].append(
                            f"Suspicious zero compressed size (not read): {member.filename}"
                        )
                    elif (
                        member.compress_size
                        and member.file_size / member.compress_size > MAX_COMPRESSION_RATIO
                    ):
                        result["inspection_complete"] = False
                        result["warnings"].append(
                            f"Compression ratio exceeds safety limit (not read): {member.filename}"
                        )
                    else:
                        try:
                            item["sha256"] = sha256_stream(archive, member)
                        except (OSError, RuntimeError, zipfile.BadZipFile) as exc:
                            result["inspection_complete"] = False
                            result["warnings"].append(
                                f"Could not read {member.filename}: {exc}"
                            )

                result["entries"].append(item)
                if base.upper() in INTERESTING_NAMES or suffix in INTERESTING_SUFFIXES:
                    result["interesting_files"].append(item)

            # CRC-test only entries that passed the same safety checks above.
            # Reading each accepted entry also validates its CRC.
            read_errors = any(
                warning.startswith("Could not read") for warning in result["warnings"]
            )
            result["valid_zip"] = not read_errors
            result["inspection_complete"] = not result["warnings"] and result["valid_zip"]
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
    print(f"Inspection complete: {report['inspection_complete']}")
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
            output.write("\\n")
    return 0 if report["valid_zip"] and report["inspection_complete"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
