#!/usr/bin/env python3
"""Read-only validator for split/decrypted PES 2016-2021 save components.

Checks documented component sizes and selected metadata only. It does not
decrypt, encrypt, verify cryptographic hashes, reconstruct, resign, or install.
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
MAX_TOTAL_SIZE = 2 * 1024 * 1024 * 1024
KNOWN_TYPES = {"EDIT", "SYSTEM", "ML", "BL", "REPLAY"}


def _read_c_string(data: bytes) -> str:
    return data.split(b"\0", 1)[0].decode("ascii", errors="replace").strip()


def inspect_parts(folder: Path) -> dict[str, Any]:
    report: dict[str, Any] = {
        "source": str(folder), "format": "PES split save parts (read-only validation)",
        "valid": False, "files": {}, "warnings": [], "read_only": True,
    }
    if not folder.is_dir():
        report["warnings"].append("Input must be a directory containing exported save parts.")
        return report

    required = ["encryptHeader.dat", "header.dat", "description.dat", "logo.png", "data.dat"]
    paths = {name: folder / name for name in required}
    missing = [name for name, path in paths.items() if not path.is_file() or path.is_symlink()]
    if missing:
        report["warnings"].append("Missing, non-regular, or symbolic-link component(s): " + ", ".join(missing))
        return report

    for name, path in paths.items():
        size = path.stat().st_size
        report["files"][name] = {"size": size}
        if size > MAX_COMPONENT_SIZE:
            report["warnings"].append(f"{name} exceeds the 1 GiB safety limit.")
    if any(item["size"] > MAX_COMPONENT_SIZE for item in report["files"].values()):
        return report

    enc_size = report["files"]["encryptHeader.dat"]["size"]
    header_size = report["files"]["header.dat"]["size"]
    report["header_size"] = header_size
    if enc_size != ENCRYPTION_HEADER_SIZE:
        report["warnings"].append(f"encryptHeader.dat is {enc_size} bytes; expected {ENCRYPTION_HEADER_SIZE}.")
    if header_size != FILE_HEADER_SIZE:
        report["warnings"].append(f"header.dat is {header_size} bytes; expected {FILE_HEADER_SIZE} for PES 2018+.")
        return report

    header = paths["header.dat"].read_bytes()
    data_size, logo_size, desc_size, serial_len = struct.unpack_from("<IIII", header, 64)
    file_type = _read_c_string(header[TYPE_OFFSET:TYPE_OFFSET + STRING_SIZE])
    game_version = _read_c_string(header[VERSION_OFFSET:VERSION_OFFSET + STRING_SIZE])
    declared = {"data.dat": data_size, "logo.png": logo_size, "description.dat": desc_size}
    report["metadata"] = {
        "data_size": data_size, "logo_size": logo_size, "description_size": desc_size,
        "serial_length_utf16_units": serial_len, "file_type": file_type, "game_version": game_version,
    }
    for name, expected in declared.items():
        actual = report["files"][name]["size"]
        if actual != expected:
            report["warnings"].append(f"{name} size mismatch: header declares {expected}, actual file is {actual}.")

    serial_path = folder / "serial.dat"
    expected_serial_size = serial_len * 2
    if serial_path.is_symlink():
        report["warnings"].append("serial.dat must not be a symbolic link.")
    elif serial_path.is_file():
        serial_size = serial_path.stat().st_size
        report["files"]["serial.dat"] = {"size": serial_size}
        if serial_size != expected_serial_size:
            report["warnings"].append(f"serial.dat size mismatch: expected {expected_serial_size}, actual {serial_size}.")
    elif serial_len:
        report["warnings"].append("header.dat declares a serial string, but serial.dat is absent.")

    for name in ("version.txt", "game.txt"):
        path = folder / name
        if path.is_symlink():
            report["warnings"].append(f"{name} must not be a symbolic link.")
        elif path.is_file():
            size = path.stat().st_size
            report["files"][name] = {"size": size}
            if size > 4096:
                report["warnings"].append(f"{name} exceeds the 4 KiB metadata limit.")
            else:
                report[name.removesuffix(".txt")] = path.read_text(encoding="utf-8", errors="replace").strip()[:200]

    if not file_type:
        report["warnings"].append("File type label is empty.")
    elif file_type not in KNOWN_TYPES:
        report["warnings"].append(f"Unrecognized file type label: {file_type!r}.")
    if not game_version:
        report["warnings"].append("Game version label is empty.")
    elif "PES 2021" not in game_version:
        report["warnings"].append(f"Game version does not identify PES 2021: {game_version!r}.")

    reconstructed_size = ENCRYPTION_HEADER_SIZE + FILE_HEADER_SIZE + desc_size + logo_size + data_size + expected_serial_size
    report["expected_reconstructed_container_size"] = reconstructed_size
    if reconstructed_size > MAX_TOTAL_SIZE:
        report["warnings"].append("Declared reconstructed container exceeds the 2 GiB safety limit.")

    report["valid"] = not report["warnings"]
    report["warnings"].append(
        "Structural consistency only: the 64-byte header hash, encryption keys, cryptographic integrity, "
        "PS4 authenticity, and CUSA18740 compatibility are not verified."
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate sizes and metadata in split/decrypted PES save components.")
    parser.add_argument("folder", help="Directory containing encryptHeader.dat, header.dat, data.dat, etc.")
    parser.add_argument("--json", dest="json_path", help="Write report as JSON")
    args = parser.parse_args()
    report = inspect_parts(Path(args.folder))
    print("Structurally consistent: " + ("yes" if report["valid"] else "no"))
    for key, value in report.get("metadata", {}).items():
        print(f"{key}: {value}")
    if "expected_reconstructed_container_size" in report:
        print("expected_reconstructed_container_size: " + str(report["expected_reconstructed_container_size"]))
    for warning in report["warnings"]:
        print("NOTE: " + warning)
    if args.json_path:
        Path(args.json_path).write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0 if report["valid"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
