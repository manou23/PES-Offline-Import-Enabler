#!/usr/bin/env python3
"""Read-only structural validator for PS4 PES EDIT save ZIP exports.

This checks ZIP safety, the expected PS4 save file layout, PARAM.SFO metadata,
and the requested title ID. It does NOT establish Apollo acceptance, account
ownership compatibility, cryptographic validity, or in-game loadability.
"""
from __future__ import annotations

import argparse
import json
import stat
import sys
import zipfile
from pathlib import PurePosixPath
from typing import Any

try:\n    from tools.compare_save_archives import _parse_sfo\nexcept ModuleNotFoundError:  # direct script execution from the tools directory\n    from compare_save_archives import _parse_sfo

MAX_ENTRIES = 128
MAX_MEMBER_SIZE = 512 * 1024 * 1024
MAX_TOTAL_SIZE = 1024 * 1024 * 1024
REQUIRED_SUFFIXES = {"sce_sys/param.sfo", "sce_sys/keystone", "data.bin"}


def _safe_name(info: zipfile.ZipInfo) -> bool:
    name = info.filename.replace("\\", "/")
    parts = PurePosixPath(name).parts
    mode = (info.external_attr >> 16) & 0xFFFF
    return not (
        name.startswith("/")
        or ".." in parts
        or "\\x00" in name
        or stat.S_ISLNK(mode)
    )


def validate_save_zip(path: str, expected_title_id: str = "CUSA18740") -> dict[str, Any]:
    report: dict[str, Any] = {
        "archive": path,
        "expected_title_id": expected_title_id,
        "valid_zip": False,
        "structurally_consistent": False,
        "root": None,
        "files": [],
        "save_metadata": {},
        "warnings": [],
        "limitations": [
            "Structural checks do not prove Apollo acceptance or account compatibility.",
            "No cryptographic verification, resigning, decryption, or game load test is performed.",
            "A matching TITLE_ID does not prove the installed game update or save ownership is compatible.",
        ],
    }
    try:
        with zipfile.ZipFile(path, "r") as archive:
            members = archive.infolist()
            if len(members) > MAX_ENTRIES:
                report["warnings"].append(f"Entry count exceeds limit ({MAX_ENTRIES}).")
                return report
            seen: set[str] = set()
            files: dict[str, zipfile.ZipInfo] = {}
            total = 0
            for info in members:
                name = info.filename.replace("\\\\", "/")
                if name in seen:
                    report["warnings"].append(f"Duplicate path: {name}")
                    continue
                seen.add(name)
                if not _safe_name(info):
                    report["warnings"].append(f"Unsafe path or symbolic link: {name}")
                    continue
                if info.is_dir():
                    continue
                if info.flag_bits & 0x1:
                    report["warnings"].append(f"Encrypted ZIP member unsupported: {name}")
                    continue
                if info.file_size > MAX_MEMBER_SIZE:
                    report["warnings"].append(f"Member exceeds 512 MiB limit: {name}")
                    continue
                total += info.file_size
                if total > MAX_TOTAL_SIZE:
                    report["warnings"].append("Total uncompressed size exceeds 1 GiB limit.")
                    return report
                files[name] = info
                report["files"].append({"path": name, "size": info.file_size})

            crc_bad = archive.testzip()
            if crc_bad:
                report["warnings"].append(f"ZIP CRC check failed: {crc_bad}")
                return report
            report["valid_zip"] = True

            roots = {PurePosixPath(name).parts[0] for name in files}
            if len(roots) != 1:
                report["warnings"].append("Expected exactly one top-level save directory.")
                return report
            root = next(iter(roots))
            report["root"] = root
            suffixes = {name[len(root) + 1:]: info for name, info in files.items()
                        if name.startswith(root + "/")}
            missing = sorted(REQUIRED_SUFFIXES - set(suffixes))
            if missing:
                report["warnings"].append("Missing required save component(s): " + ", ".join(missing))
                return report

            sfo_data = archive.read(suffixes["sce_sys/param.sfo"])
            sfo = _parse_sfo(sfo_data)
            report["save_metadata"] = sfo
            if not sfo["valid"]:
                report["warnings"].append("PARAM.SFO could not be parsed safely.")
                return report
            fields = sfo["fields"]
            title_id = fields.get("TITLE_ID")
            save_dir = fields.get("SAVEDATA_DIRECTORY")
            if title_id != expected_title_id:
                report["warnings"].append(
                    f"TITLE_ID mismatch: expected {expected_title_id}, found {title_id or 'missing'}."
                )
            if save_dir and not root.endswith("_" + save_dir):
                report["warnings"].append(
                    "Top-level directory name does not end with SAVEDATA_DIRECTORY from PARAM.SFO."
                )
            if not suffixes["sce_sys/keystone"].file_size:
                report["warnings"].append("sce_sys/keystone is empty.")
            if not suffixes["data.bin"].file_size:
                report["warnings"].append("data.bin is empty.")
            report["structurally_consistent"] = (
                title_id == expected_title_id
                and bool(save_dir)
                and root.endswith("_" + save_dir)
                and suffixes["sce_sys/keystone"].file_size > 0
                and suffixes["data.bin"].file_size > 0
                and not report["warnings"]
            )
    except (OSError, zipfile.BadZipFile, RuntimeError, NotImplementedError) as exc:
        report["warnings"].append(f"Could not inspect ZIP: {exc}")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate PS4 PES save ZIP structure without modifying it.")
    parser.add_argument("archive", help="PS4 save ZIP exported from Apollo or another source")
    parser.add_argument("--title-id", default="CUSA18740", help="Expected game title ID (default: CUSA18740)")
    parser.add_argument("--json", dest="json_path", help="Write full report as JSON")
    args = parser.parse_args()
    report = validate_save_zip(args.archive, args.title_id)
    print(f"ZIP integrity: {'OK' if report['valid_zip'] else 'FAILED'}")
    print(f"Structural consistency for {args.title_id}: {'yes' if report['structurally_consistent'] else 'no'}")
    if report["root"]:
        print("Save directory: " + report["root"])
    fields = report.get("save_metadata", {}).get("fields", {})
    for key in ("TITLE_ID", "SAVEDATA_DIRECTORY", "MAINTITLE", "CATEGORY", "FORMAT"):
        if key in fields:
            print(f"{key}: {fields[key]}")
    for warning in report["warnings"]:
        print("WARNING: " + warning, file=sys.stderr)
    if args.json_path:
        with open(args.json_path, "w", encoding="utf-8") as output:
            json.dump(report, output, indent=2, ensure_ascii=False)
            output.write("\\n")
    return 0 if report["structurally_consistent"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
