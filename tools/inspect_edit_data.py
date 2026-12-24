#!/usr/bin/env python3
"""Read-only parser for the documented PES 2021 decrypted EDIT data header.

Input must be the decrypted PES payload (often called data.dat), not the
encrypted PS4 save container. This tool never decrypts, writes, or patches data.
"""
from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path
from typing import Any

HEADER_MIN_SIZE = 0x7C
COUNT_FIELDS = {
    "players": 0x60,
    "unknown_a": 0x62,
    "teams": 0x64,
    "managers": 0x66,
    "stadiums": 0x68,
    "competitions": 0x6A,
    "undocumented_entries": 0x6C,
    "unknown_b": 0x6E,
    "team_player_tables": 0x70,
    "unknown_c": 0x72,
    "team_game_plans": 0x74,
    "unknown_d": 0x76,
    "unknown_e": 0x78,
    "unknown_f": 0x7A,
}
PLAUSIBLE_MAX = {
    "players": 20_000,
    "teams": 2_000,
    "managers": 5_000,
    "stadiums": 1_000,
    "competitions": 2_000,
    "undocumented_entries": 10_000,
    "team_player_tables": 2_000,
    "team_game_plans": 2_000,
}


def inspect_edit_data(data: bytes) -> dict[str, Any]:
    report: dict[str, Any] = {
        "input_size": len(data),
        "minimum_header_size": HEADER_MIN_SIZE,
        "header_present": len(data) >= HEADER_MIN_SIZE,
        "format": "PES 2021 decrypted EDIT data candidate",
        "counts": {},
        "warnings": [],
        "read_only": True,
    }
    if len(data) < HEADER_MIN_SIZE:
        report["warnings"].append(
            "Input is shorter than the documented 0x7C-byte EDIT header. "
            "It may be an encrypted save container or the wrong file."
        )
        report["valid_header"] = False
        return report

    for name, offset in COUNT_FIELDS.items():
        report["counts"][name] = struct.unpack_from("<H", data, offset)[0]

    invalid = []
    for name, maximum in PLAUSIBLE_MAX.items():
        value = report["counts"][name]
        if value > maximum:
            invalid.append(f"{name}={value} exceeds conservative limit {maximum}")
    if invalid:
        report["warnings"].extend(invalid)

    report["valid_header"] = not invalid
    report["warnings"].append(
        "Header fields only. This does not decrypt a PS4 save, parse player/team "
        "records, validate the complete EDIT payload, or prove game compatibility."
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Inspect the documented header of a decrypted PES 2021 EDIT payload."
    )
    parser.add_argument("file", help="Path to decrypted EDIT data (e.g. data.dat)")
    parser.add_argument("--json", dest="json_path", help="Write report as JSON")
    args = parser.parse_args()
    path = Path(args.file)
    try:
        data = path.read_bytes()
    except OSError as exc:
        parser.error(str(exc))
    report = inspect_edit_data(data)
    print("Header candidate: " + ("yes" if report["valid_header"] else "no"))
    if report["counts"]:
        for name, value in report["counts"].items():
            print(f"{name}: {value}")
    for warning in report["warnings"]:
        print("NOTE: " + warning)
    if args.json_path:
        Path(args.json_path).write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    return 0 if report["valid_header"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
