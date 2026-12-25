from __future__ import annotations

import struct
import tempfile
import unittest
import zipfile
from pathlib import Path

from tools.compare_save_archives import compare_archives, _parse_sfo


def make_sfo() -> bytes:
    keys = [b"TITLE_ID\0", b"SAVEDATA_DIRECTORY\0", b"ACCOUNT_ID\0"]
    key_blob = b"".join(keys)
    value_blob = b"CUSA18740\0EDIT00000000\0" + b"\x11" * 8
    entries = []
    key_pos = 0
    value_pos = 0
    for key, value in zip(keys, [b"CUSA18740\0", b"EDIT00000000\0", b"\x11" * 8]):
        fmt = 0x0204 if key != b"ACCOUNT_ID\0" else 0x0004
        entries.append(struct.pack("<HHIII", key_pos, fmt, len(value), len(value), value_pos))
        key_pos += len(key)
        value_pos += len(value)
    header = struct.pack("<4sIIII", b"\x00PSF", 0x00000101, 20 + 16 * len(keys),
                         20 + 16 * len(keys) + len(key_blob), len(keys))
    return header + b"".join(entries) + key_blob + value_blob


class CompareSaveArchivesTests(unittest.TestCase):
    def test_compares_data_hashes_without_extraction(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            left = Path(tmp) / "left.zip"
            right = Path(tmp) / "right.zip"
            for path, payload in ((left, b"payload A"), (right, b"payload B")):
                with zipfile.ZipFile(path, "w") as archive:
                    archive.writestr("save/data.bin", payload)
            report = compare_archives(str(left), str(right))
            self.assertTrue(report["left"]["valid_zip"])
            self.assertTrue(report["right"]["valid_zip"])
            self.assertEqual(report["comparison"]["changed"][0]["path"], "save/data.bin")
            self.assertTrue(report["read_only"])

    def test_param_sfo_redacts_account_id_and_reads_title(self) -> None:
        report = _parse_sfo(make_sfo())
        self.assertTrue(report["valid"])
        self.assertEqual(report["fields"]["TITLE_ID"], "CUSA18740")
        self.assertEqual(report["fields"]["SAVEDATA_DIRECTORY"], "EDIT00000000")
        self.assertEqual(report["fields"]["ACCOUNT_ID"], "present (redacted)")

    def test_unsafe_paths_are_not_reported_as_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            left = Path(tmp) / "left.zip"
            right = Path(tmp) / "right.zip"
            for path in (left, right):
                with zipfile.ZipFile(path, "w") as archive:
                    archive.writestr("../outside.txt", "do not extract")
                    archive.writestr("save/data.bin", b"safe")
            report = compare_archives(str(left), str(right))
            self.assertNotIn("../outside.txt", report["left"]["entries"])
            self.assertTrue(any("Unsafe path" in warning for warning in report["left"]["warnings"]))


if __name__ == "__main__":
    unittest.main()
