#!/usr/bin/env python3
"""Read-only validator for a PES save exported as separate decrypted parts.

Expected layout follows the public PES 2016-2021 save-format description:
  encryptHeader.dat (320 bytes)
  header.dat        (208 bytes for PES 2018+)
  description.dat
  logo.png
  data.dat
  version.txt
  game.txt

This tool validates declared lengths and metadata only. It does not decrypt,
encrypt, reconstruct, resign, or install a PS4 save.
"""
from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path
from typing import Any

ENCRYPTION_HEADER_SIZE = 320
FILE_HEADER_SIZE = 208
TYPE_OFFSET = 144
VERSION_OFFSET = 176
STRING_SIZE = 32
MAX_COMPONENT_SIZE = 1024 * 1024 * 1024


def _read_c_string(data: bytes) -> str:
    return data.split(b"\0", 1)[0].decode("ascii", errors="replace").strip()


def inspect_parts(folder: Path) -> dict[str, Any]:
    report: dict[str, Any] = {
        "source": str(folder),
        "format": "PES split save parts (read-only validation)",
        "valid": False,
        "files": {},
        "warnings": [],
        "read_only": True,
    }
    if not folder.is_dir():
        report["warnings"].append("Input must be a directory containing exported save parts.")
        return report

    required = ["encryptHeader.dat", "header.dat", "description.dat", "logo.png", "data.dat"]
    missing = [name for name in required if not (folder / name).is_file()]
    if missing:
        report["warnings"].append("Missing required component(s): " + ", ".join(missing))
        return report

    for name in required:
        path = folder / name
        size = path.stat().st_size
        report["files"][name] = {"size": size}
        if size > MAX_COMPONENT_SIZE:
            report["warnings"].append(f"{name} exceeds the 1 GiB safety limit.")

    enc_size = report["files"]["encryptHeader.dat"]["size"]
    header_path = folder / "header.dat"
    header = header_path.read_bytes()
    report["header_size"] = len(header)
    if enc_size != ENCRYPTION_HEADER_SIZE:
        report["warnings"].append(
            f"encryptHeader.dat is {enc_size} bytes; expected {ENCRYPTION_HEADER_SIZE}."
        )
    if len(header) != FILE_HEADER_SIZE:
        report["warnings"].append(
            f"header.dat is {len(header)} bytes; expected {FILE_HEADER_SIZE} for PES 2018+."
        )
        return report

    data_size, logo_size, desc_size, serial_len = struct.unpack_from("<IIII", header, 64)
    file_type = _read_c_string(header[TYPE_OFFSET:TYPE_OFFSET + STRING_SIZE])
    game_version = _read_c_string(header[VERSION_OFFSET:VERSION_OFFSET + STRING_SIZE])
    declared = {
        "data.dat": data_size,
        "logo.png": logo_size,
        "description.dat": desc_size,
    }
    report["metadata"] = {
        "data_size": data_size,
        "logo_size": logo_size,
        "description_size": desc_size,
        "serial_length_utf16_units": serial_len,
        "file_type": file_type,
        "game_version": game_version,
    }

    for name, expected in declared.items():
        actual = report["files"][name]["size"]
        if actual != expected:
            report["warnings"].append(
                f"{name} size mismatch: header declares {expected}, actual file is {actual}."
            )

    serial_path = folder / "serial.dat"
    if serial_path.exists():
        serial_size = serial_path.stat().st_size
        report["files"]["serial.dat"] = {"size": serial_size}
        expected_serial_size = serial_len * 2
        if serial_size != expected_serial_size:
            report["warnings"].append(
                f"serial.dat size mismatch: expected {expected_serial_size}, actual {serial_size}."
            )
    elif serial_len:
        report["warnings"].append(
            "header.dat declares a serial string, but serial.dat is absent."
        )

    for name in ("version.txt", "game.txt"):
        path = folder / name
        if path.is_file():
            report["files"][name] = {"size": path.stat().st_size}
            try:
                report[name.removesuffix(".txt")] = path.read_text(
                    encoding="utf-8", errors="replace"
                ).strip()[:200]
            except OSError as exc:
                report["warnings"].append(f"Could not read {name}: {exc}")

    if file_type and file_type not in {"EDIT", "SYSTEM", "ML", "BL", "REPLAY"}:
        report["warnings"].append(f"Unrecognized file type label: {file_type!r}.")
    if game_version and "PES 2021" not in game_version:
        report["warnings"].append(f"Game version does not identify PES 2021: {game_version!r}.")

    report["valid"] = not report["warnings"]
    report["warnings"].append(
        "A structurally consistent split export is not proof of PS4 save authenticity, "
        "successful re-encryption, or compatibility with CUSA18740/update 1.08."
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate sizes and metadata in a split/decrypted PES save export."
    )
    parser.add_argument("folder", help="Directory containing encryptHeader.dat, header.dat, data.dat, etc.")
    parser.add_argument("--json", dest="json_path", help="Write report as JSON")
    args = parser.parse_args()
    report = inspect_parts(Path(args.folder))
    print("Structurally consistent: " + ("yes" if report["valid"] else "no"))
    metadata = report.get("metadata", {})
    if metadata:
        for key, value in metadata.items():
            print(f"{key}: {value}")
    for warning in report["warnings"]:
        print("NOTE: " + warning)
    if args.json_path:
        Path(args.json_path).write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    return 0 if report["valid"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
