#!/usr/bin/env python3
"""Read-only comparison of two PES PS4 save ZIPs.

The tool does not extract, decrypt, resign, modify, or install saves. It reports
container metadata, file hashes, changed byte counts, and bounded text samples.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import stat
import struct
import sys
import zipfile
from pathlib import PurePosixPath
from typing import Any

MAX_ENTRIES = 256
MAX_MEMBER_SIZE = 512 * 1024 * 1024
MAX_TOTAL_SIZE = 1024 * 1024 * 1024
MAX_STRING_SAMPLES = 30
PRINTABLE = re.compile(rb"[\x20-\x7e]{4,}")


def _safe_member(info: zipfile.ZipInfo) -> bool:
    name = info.filename.replace("\\", "/")
    parts = PurePosixPath(name).parts
    mode = (info.external_attr >> 16) & 0xFFFF
    return not (
        name.startswith("/")
        or ".." in parts
        or "\x00" in name
        or stat.S_ISLNK(mode)
    )


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _parse_sfo(data: bytes) -> dict[str, Any]:
    """Read a small, bounded subset of PSF/PARAM.SFO fields."""
    result: dict[str, Any] = {"valid": False, "fields": {}, "warnings": []}
    if len(data) < 20 or data[:4] != b"\x00PSF":
        result["warnings"].append("PARAM.SFO magic/header is invalid.")
        return result
    key_offset, value_offset, count = struct.unpack_from("<III", data, 8)
    if count > 256 or key_offset >= len(data) or value_offset > len(data):
        result["warnings"].append("PARAM.SFO offsets or entry count are out of bounds.")
        return result
    entries_end = 20 + count * 16
    if entries_end > len(data):
        result["warnings"].append("PARAM.SFO index table is truncated.")
        return result
    wanted = {
        "TITLE_ID", "SAVEDATA_DIRECTORY", "MAINTITLE", "CATEGORY",
        "FORMAT", "SAVEDATA_BLOCKS", "ACCOUNT_ID",
    }
    for index in range(count):
        key_rel, fmt, size, max_size, value_rel = struct.unpack_from(
            "<HHIII", data, 20 + index * 16
        )
        key_pos = key_offset + key_rel
        value_pos = value_offset + value_rel
        if key_pos >= len(data) or size > MAX_MEMBER_SIZE or value_pos + size > len(data):
            result["warnings"].append("PARAM.SFO contains an out-of-bounds entry.")
            return result
        key_end = data.find(b"\0", key_pos, min(len(data), key_pos + 128))
        if key_end < 0:
            continue
        key = data[key_pos:key_end].decode("ascii", errors="replace")
        if key not in wanted:
            continue
        raw = data[value_pos:value_pos + size]
        if key == "ACCOUNT_ID":
            result["fields"][key] = "present (redacted)"
        elif fmt in (0x0204, 0x0004):
            result["fields"][key] = raw.split(b"\0", 1)[0].decode("utf-8", errors="replace")
        elif fmt == 0x0404 and len(raw) == 4:
            result["fields"][key] = struct.unpack("<I", raw)[0]
        else:
            result["fields"][key] = raw.hex()[:64]
    result["valid"] = True
    return result


def _inspect_archive(path: str) -> dict[str, Any]:
    report: dict[str, Any] = {
        "archive": path, "valid_zip": False, "entries": {},
        "save_metadata": {}, "warnings": [],
    }
    try:
        with zipfile.ZipFile(path, "r") as archive:
            infos = archive.infolist()
            if len(infos) > MAX_ENTRIES:
                report["warnings"].append(f"Archive has more than {MAX_ENTRIES} entries.")
                return report
            total = 0
            seen: set[str] = set()
            for info in infos:
                normalized = info.filename.replace("\\", "/")
                if normalized in seen:
                    report["warnings"].append(f"Duplicate archive path: {normalized}")
                    continue
                seen.add(normalized)
                if not _safe_member(info):
                    report["warnings"].append(f"Unsafe path or symlink ignored: {normalized}")
                    continue
                if info.flag_bits & 0x1:
                    report["warnings"].append(f"Encrypted ZIP member unsupported: {normalized}")
                    continue
                if info.is_dir():
                    continue
                if info.file_size > MAX_MEMBER_SIZE:
                    report["warnings"].append(f"Member exceeds size limit: {normalized}")
                    continue
                total += info.file_size
                if total > MAX_TOTAL_SIZE:
                    report["warnings"].append("Archive exceeds total uncompressed size limit.")
                    return report
                data = archive.read(info)
                item = {
                    "size": len(data),
                    "sha256": _sha256(data),
                }
                report["entries"][normalized] = item
                base = PurePosixPath(normalized).name.lower()
                if base == "param.sfo":
                    report["save_metadata"][normalized] = _parse_sfo(data)
                elif base == "data.bin":
                    strings = [m.decode("ascii", errors="replace") for m in PRINTABLE.findall(data)]
                    report["save_metadata"][normalized] = {
                        "kind": "PES EDIT payload candidate",
                        "size": len(data),
                        "sha256": item["sha256"],
                        "printable_ascii_string_count": len(strings),
                        "string_samples": strings[:MAX_STRING_SAMPLES],
                        "note": "String extraction is heuristic; it does not decode or validate the EDIT format.",
                    }
            bad = archive.testzip()
            if bad:
                report["warnings"].append(f"ZIP CRC check failed: {bad}")
            else:
                report["valid_zip"] = True
    except (OSError, zipfile.BadZipFile, RuntimeError, NotImplementedError) as exc:
        report["warnings"].append(f"Could not inspect archive: {exc}")
    return report


def _compare(left: dict[str, Any], right: dict[str, Any]) -> dict[str, Any]:
    a, b = left["entries"], right["entries"]
    common = sorted(set(a) & set(b))
    changed = [
        {"path": name, "left_sha256": a[name]["sha256"], "right_sha256": b[name]["sha256"],
         "left_size": a[name]["size"], "right_size": b[name]["size"]}
        for name in common if a[name]["sha256"] != b[name]["sha256"]
    ]
    return {
        "left_only": sorted(set(a) - set(b)),
        "right_only": sorted(set(b) - set(a)),
        "identical": [name for name in common if a[name]["sha256"] == b[name]["sha256"]],
        "changed": changed,
    }


def compare_archives(left_path: str, right_path: str) -> dict[str, Any]:
    left = _inspect_archive(left_path)
    right = _inspect_archive(right_path)
    return {
        "read_only": True,
        "left": left,
        "right": right,
        "comparison": _compare(left, right),
        "limitations": [
            "This report does not decrypt or parse PES EDIT records.",
            "Different data.bin hashes prove only that the payloads differ, not which patch is newer or better.",
            "Printable names do not prove player transfers, kits, badges, or competition updates.",
            "A valid ZIP and matching TITLE_ID do not prove Apollo/game acceptance or account compatibility.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Compare two PES PS4 save ZIPs without modifying them.")
    parser.add_argument("left", help="First Apollo/PS4 save ZIP")
    parser.add_argument("right", help="Second Apollo/PS4 save ZIP")
    parser.add_argument("--json", dest="json_path", help="Write the full report as JSON")
    args = parser.parse_args()
    report = compare_archives(args.left, args.right)
    print("Read-only comparison")
    for label, side in (("LEFT", report["left"]), ("RIGHT", report["right"])):
        print(f"{label}: ZIP valid={side['valid_zip']}, files={len(side['entries'])}")
        for path, metadata in side["save_metadata"].items():
            fields = metadata.get("fields", {})
            if fields:
                print(f"  {path}: TITLE_ID={fields.get('TITLE_ID', 'unknown')}, "
                      f"SAVEDATA_DIRECTORY={fields.get('SAVEDATA_DIRECTORY', 'unknown')}")
            elif metadata.get("kind"):
                print(f"  {path}: {metadata['size']} bytes, "
                      f"{metadata['printable_ascii_string_count']} printable strings")
    comp = report["comparison"]
    print(f"Identical files: {len(comp['identical'])}")
    print(f"Changed files: {len(comp['changed'])}")
    print(f"Left-only files: {len(comp['left_only'])}")
    print(f"Right-only files: {len(comp['right_only'])}")
    for item in comp["changed"]:
        print(f"  CHANGED {item['path']}: {item['left_size']} -> {item['right_size']} bytes")
    for warning in report["left"]["warnings"] + report["right"]["warnings"]:
        print("WARNING: " + warning, file=sys.stderr)
    if args.json_path:
        with open(args.json_path, "w", encoding="utf-8") as output:
            json.dump(report, output, indent=2, ensure_ascii=False)
            output.write("\n")
    return 0 if report["left"]["valid_zip"] and report["right"]["valid_zip"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
