from __future__ import annotations

import struct
import tempfile
import unittest
import zipfile
from pathlib import Path

from tools.validate_ps4_save_zip import validate_save_zip


def make_sfo(title_id: str = "CUSA18740", save_dir: str = "EDIT00000000") -> bytes:
    pairs = [
        ("TITLE_ID", title_id.encode() + b"\\0"),
        ("SAVEDATA_DIRECTORY", save_dir.encode() + b"\\0"),
        ("MAINTITLE", b"Edit Data\\0"),
    ]
    key_blob = b"".join(key.encode() + b"\\0" for key, _ in pairs)
    value_blob = b"".join(value for _, value in pairs)
    entries = []
    key_offset = value_offset = 0
    for (key, value) in pairs:
        key_len = len(key.encode()) + 1
        entries.append(struct.pack("<HHIII", key_offset, 0x0204, len(value), len(value), value_offset))
        key_offset += key_len
        value_offset += len(value)
    index_end = 20 + 16 * len(pairs)
    header = struct.pack("<4sIIII", b"\\x00PSF", 0x00000101, index_end,
                         index_end + len(key_blob), len(pairs))
    return header + b"".join(entries) + key_blob + value_blob


class ValidatePS4SaveZipTests(unittest.TestCase):
    def _make_zip(self, path: Path, title_id: str = "CUSA18740") -> None:
        root = "14fd7d58_CUSA18740_EDIT00000000"
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr(root + "/data.bin", b"edit payload")
            archive.writestr(root + "/sce_sys/keystone", b"k" * 96)
            archive.writestr(root + "/sce_sys/param.sfo", make_sfo(title_id))

    def test_accepts_structurally_consistent_target_save(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "save.zip"
            self._make_zip(path)
            report = validate_save_zip(str(path))
            self.assertTrue(report["valid_zip"])
            self.assertTrue(report["structurally_consistent"])
            self.assertEqual(report["save_metadata"]["fields"]["TITLE_ID"], "CUSA18740")

    def test_rejects_wrong_title_id(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "save.zip"
            self._make_zip(path, "CUSA00000")
            report = validate_save_zip(str(path))
            self.assertTrue(report["valid_zip"])
            self.assertFalse(report["structurally_consistent"])
            self.assertTrue(any("TITLE_ID mismatch" in item for item in report["warnings"]))

    def test_rejects_missing_keystone(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "save.zip"
            root = "14fd7d58_CUSA18740_EDIT00000000"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr(root + "/data.bin", b"payload")
                archive.writestr(root + "/sce_sys/param.sfo", make_sfo())
            report = validate_save_zip(str(path))
            self.assertFalse(report["structurally_consistent"])
            self.assertTrue(any("Missing required" in item for item in report["warnings"]))


if __name__ == "__main__":
    unittest.main()
