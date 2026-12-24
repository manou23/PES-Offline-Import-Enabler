#!/usr/bin/env python3
"""Read-only inventory and conservative validation of PES 2021 Option Files.

Accepts a WEPES directory or ZIP. Never extracts or modifies input files.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any

TED_MAGIC = bytes.fromhex("18 00 01 00 50 00 00 00 94 39 00 00 74 27 00 00")
TED_HEADER_SIZE = 0x50
TED_KEY_OFFSET = 0x30
TED_KEY_SIZE = 0x20
MAX_ENTRIES = 20_000
MAX_ENTRY_SIZE = 256 * 1024 * 1024
MAX_TOTAL_SIZE = 1024 * 1024 * 1024
MAX_COMPRESSION_RATIO = 1_000
CHUNK_SIZE = 1024 * 1024
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".bmp"}
KNOWN_SUFFIXES = {".ted", ".ced"} | IMAGE_SUFFIXES


def classify(name: str) -> str:
    suffix = PurePosixPath(name).suffix.lower()
    if suffix == ".ted":
        return "team_export"
    if suffix == ".ced":
        return "competition_export"
    if suffix in IMAGE_SUFFIXES:
        return "image_asset"
    return "other"


def validate_ted(data: bytes) -> dict[str, Any]:
    result: dict[str, Any] = {
        "header_valid": False,
        "header_size": TED_HEADER_SIZE,
        "file_size": len(data),
        "key_present": False,
        "notes": [],
    }
    if len(data) < TED_HEADER_SIZE:
        result["notes"].append("File is shorter than the documented 0x50-byte PES 2021 TED header.")
        return result
    result["header_valid"] = data[:len(TED_MAGIC)] == TED_MAGIC
    if not result["header_valid"]:
        result["notes"].append("Header does not match the documented PES 2021 TED identifier.")
    key = data[TED_KEY_OFFSET:TED_KEY_OFFSET + TED_KEY_SIZE]
    result["key_present"] = len(key) == TED_KEY_SIZE and any(key)
    if not result["key_present"]:
        result["notes"].append("The documented 32-byte key region is empty or incomplete.")
    result["notes"].append(
        "Header inspection only; no decryption, semantic validation, or PS4 compatibility is claimed."
    )
    return result


def safe_archive_name(name: str) -> bool:
    normalized = name.replace("\\", "/")
    parts = PurePosixPath(normalized).parts
    drive_path = bool(re.match(r"^[A-Za-z]:", normalized))
    return not (
        normalized.startswith("/")
        or drive_path
        or ".." in parts
        or any(part in ("", ".") for part in parts)
    )


def inspect_zip(path: Path) -> dict[str, Any]:
    report: dict[str, Any] = {
        "source": str(path), "source_type": "zip", "valid": False,
        "entries": [], "counts": {}, "warnings": [],
    }
    try:
        with zipfile.ZipFile(path, "r") as archive:
            members = archive.infolist()
            if len(members) > MAX_ENTRIES:
                report["warnings"].append(f"Entry count exceeds safety limit ({MAX_ENTRIES}).")
                return report
            total = sum(m.file_size for m in members if not m.is_dir())
            if total > MAX_TOTAL_SIZE:
                report["warnings"].append("Declared uncompressed size exceeds 1 GiB safety limit.")
                return report
            counts = {"team_export": 0, "competition_export": 0, "image_asset": 0, "other": 0}
            seen: dict[str, int] = {}
            for member in members:
                name = member.filename
                kind = classify(name)
                item: dict[str, Any] = {
                    "path": name, "size": member.file_size,
                    "compressed_size": member.compress_size,
                    "type": kind, "directory": member.is_dir(),
                    "safe_path": safe_archive_name(name),
                }
                if not member.is_dir():
                    counts[kind] += 1
                    base = PurePosixPath(name.replace("\\", "/")).name.casefold()
                    seen[base] = seen.get(base, 0) + 1
                    if not item["safe_path"]:
                        report["warnings"].append(f"Unsafe path (not extracted): {name}")
                    elif member.file_size > MAX_ENTRY_SIZE:
                        report["warnings"].append(f"Entry exceeds 256 MiB safety limit: {name}")
                    elif member.file_size and member.compress_size == 0:
                        report["warnings"].append(f"Suspicious zero compressed size: {name}")
                    elif member.compress_size and member.file_size / member.compress_size > MAX_COMPRESSION_RATIO:
                        report["warnings"].append(f"Compression ratio exceeds safety limit: {name}")
                    elif item["safe_path"]:
                        digest = hashlib.sha256()
                        read_size = 0
                        try:
                            with archive.open(member, "r") as stream:
                                while True:
                                    chunk = stream.read(CHUNK_SIZE)
                                    if not chunk:
                                        break
                                    read_size += len(chunk)
                                    if read_size > MAX_ENTRY_SIZE:
                                        raise ValueError("stream exceeded per-entry safety limit")
                                    digest.update(chunk)
                            item["sha256"] = digest.hexdigest()
                            if read_size != member.file_size:
                                report["warnings"].append(f"Size mismatch while reading: {name}")
                            if kind == "team_export":
                                with archive.open(member, "r") as stream:
                                    header = stream.read(TED_HEADER_SIZE)
                                item["ted_validation"] = validate_ted(header if len(header) == TED_HEADER_SIZE else header)
                        except (OSError, RuntimeError, zipfile.BadZipFile, ValueError) as exc:
                            report["warnings"].append(f"Could not verify {name}: {exc}")
                report["entries"].append(item)
            report["counts"] = counts
            duplicates = sorted(name for name, count in seen.items() if count > 1)
            if duplicates:
                report["warnings"].append("Duplicate basenames: " + ", ".join(duplicates))
            report["valid"] = not any("Could not verify" in w or "exceeds safety limit" in w for w in report["warnings"])
    except (OSError, zipfile.BadZipFile, RuntimeError) as exc:
        report["warnings"].append(f"Could not inspect ZIP: {exc}")
    return report


def inspect_directory(root: Path) -> dict[str, Any]:
    report: dict[str, Any] = {
        "source": str(root), "source_type": "directory", "valid": False,
        "entries": [], "counts": {"team_export": 0, "competition_export": 0, "image_asset": 0, "other": 0},
        "warnings": [],
    }
    if not root.is_dir():
        report["warnings"].append("Input is not a directory.")
        return report
    for current, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = [d for d in dirs if not (Path(current) / d).is_symlink()]
        for filename in files:
            path = Path(current) / filename
            if path.is_symlink():
                report["warnings"].append(f"Skipped symbolic link: {path.relative_to(root)}")
                continue
            rel = path.relative_to(root).as_posix()
            kind = classify(rel)
            size = path.stat().st_size
            item: dict[str, Any] = {"path": rel, "size": size, "type": kind}
            report["counts"][kind] += 1
            if kind == "team_export":
                with path.open("rb") as stream:
                    item["ted_validation"] = validate_ted(stream.read(TED_HEADER_SIZE))
            digest = hashlib.sha256()
            with path.open("rb") as stream:
                for chunk in iter(lambda: stream.read(CHUNK_SIZE), b""):
                    digest.update(chunk)
            item["sha256"] = digest.hexdigest()
            report["entries"].append(item)
    report["valid"] = True
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only PES Option File inventory (WEPES folder or ZIP)")
    parser.add_argument("source", help="Path to a WEPES folder or ZIP archive")
    parser.add_argument("--json", dest="json_path", help="Write the report as JSON")
    args = parser.parse_args()
    source = Path(args.source)
    report = inspect_zip(source) if source.is_file() else inspect_directory(source)
    print(f"Input valid: {report['valid']}")
    print("Counts: " + ", ".join(f"{k}={v}" for k, v in report["counts"].items()))
    for item in report["entries"]:
        if item["type"] != "other":
            print(f"{item['type']}: {item['path']} ({item['size']} bytes)")
            if "ted_validation" in item:
                print(f"  TED header valid: {item['ted_validation']['header_valid']}")
    for warning in report["warnings"]:
        print("WARNING: " + warning, file=sys.stderr)
    if args.json_path:
        Path(args.json_path).write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0 if report["valid"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
